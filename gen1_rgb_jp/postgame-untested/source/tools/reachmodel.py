import re, os, glob, copy
from collections import deque, defaultdict


def _rd(R, p):
    with open(os.path.join(R, p), encoding='utf-8', errors='replace') as f:
        return f.read()


def _num(s):
    s = s.strip()
    return int(s[1:], 16) if s.startswith('$') else int(s)


def _strip_debug(t):
    out, skip = [], 0
    for line in t.splitlines():
        if re.match(r'\s*IF DEF\(_DEBUG\)', line):
            skip += 1; continue
        if skip and re.match(r'\s*ENDC', line):
            skip -= 1; continue
        if skip and re.match(r'\s*ELSE', line):
            continue
        if not skip:
            out.append(line)
    return '\n'.join(out)


class MapD:
    pass


class Model:
    def __init__(self, R):
        self.R = R
        rd = lambda p: _rd(R, p)
        consts = []
        for m in re.finditer(r'^\s*map_const\s+(\w+),\s*(\d+),\s*(\d+)', rd('constants/map_constants.asm'), re.M):
            consts.append((m.group(1), int(m.group(2)), int(m.group(3))))
        self.csize = {c[0]: (c[1], c[2]) for c in consts}
        ts_names = re.findall(r'^\s*const\s+(\w+)', rd('constants/tileset_constants.asm'), re.M)
        hdr = {}
        for p in sorted(glob.glob(os.path.join(R, 'data/maps/headers/*.asm'))):
            t = open(p).read()
            m = re.search(r'map_header\s+(\w+),\s*(\w+),\s*(\w+)', t)
            if not m:
                continue
            name, const, ts = m.groups()
            conns = [(d, tn, tc, _num(off)) for d, tn, tc, off in
                     re.findall(r'connection\s+(\w+),\s*(\w+),\s*(\w+),\s*(-?\$?\w+)', t)]
            if const in hdr and 'Copy' in name:
                continue
            if const in hdr and 'Copy' not in hdr[const]['name']:
                continue
            hdr[const] = dict(name=name, ts=ts, conns=conns)
        self.hdr = hdr
        blkfile, pending = {}, []
        for line in rd('maps.asm').splitlines():
            for m in re.finditer(r'(\w+)_Blocks:', line):
                pending.append(m.group(1))
            m = re.search(r'INCBIN\s+"(maps/[^"]+)"', line)
            if m:
                for n in pending:
                    blkfile[n] = m.group(1)
                pending = []
        self.blkfile = blkfile
        bst, pend = {}, []
        for line in rd('gfx/tilesets.asm').splitlines():
            for m in re.finditer(r'(\w+)_Block::', line):
                pend.append(m.group(1))
            m = re.search(r'INCBIN\s+"(gfx/blocksets/[^"]+)"', line)
            if m:
                data = open(os.path.join(R, m.group(1)), 'rb').read()
                for n in pend:
                    bst[n] = data
                pend = []
        coll, pend = {}, []
        for line in rd('data/tilesets/collision_tile_ids.asm').splitlines():
            for m in re.finditer(r'(\w+)_Coll::', line):
                pend.append(m.group(1))
            m = re.match(r'\s*coll_tiles\s*(.*)', line)
            if m and pend:
                ids = [_num(x) for x in m.group(1).split(';')[0].split(',') if x.strip()]
                for n in pend:
                    coll[n] = set(ids)
                pend = []
        th = rd('data/tilesets/tileset_headers.asm')
        ts_label, ts_grass = {}, {}
        for i, m in enumerate(re.finditer(r'^\s*tileset\s+(\w+),\s*([^,]+),\s*([^,]+),\s*([^,]+),\s*([^,]+),', th, re.M)):
            ts_label[ts_names[i]] = m.group(1)
            g = m.group(5).strip()
            ts_grass[ts_names[i]] = None if g == '-1' else _num(g)
        self.ts_grass = ts_grass

        def pairs(sec):
            t = rd('data/tilesets/pair_collision_tile_ids.asm')
            t = t.split(sec + '::')[1].split('-1')[0]
            return {(ts, _num(a), _num(b)) for ts, a, b in re.findall(r'db\s+(\w+),\s*(\$\w+),\s*(\$\w+)', t)}
        self.PAIR_LAND = pairs('TilePairCollisionsLand')
        self.PAIR_WATER = pairs('TilePairCollisionsWater')
        wt = rd('data/tilesets/water_tilesets.asm').split('ShoreTiles')[0]
        self.WATER_TS = set(re.findall(r'db\s+(\w+)', wt)) - {'-1'}
        self.LEDGES = []
        for d, a, b in re.findall(r'db\s+SPRITE_FACING_(\w+),\s*(\$\w+),\s*(\$\w+)', rd('data/tilesets/ledge_tiles.asm')):
            self.LEDGES.append((d, _num(a), _num(b)))
        self.CUT = [(_num(a), _num(b)) for a, b in re.findall(r'db\s+(\$\w+),\s*(\$\w+)', rd('data/tilesets/cut_tree_blocks.asm'))]
        obj = {}
        for const, h in hdr.items():
            p = os.path.join(R, 'data/maps/objects', h['name'] + '.asm')
            if not os.path.exists(p):
                continue
            t = _strip_debug(open(p).read())
            mb = re.search(r'db\s+\$(\w+)\s*;\s*border block', t) or re.search(r'_Object:\s*\n\s*db\s+\$(\w+)', t)
            border = int(mb.group(1), 16)
            warps = [(int(x), int(y), dm, int(di)) for x, y, dm, di in
                     re.findall(r'warp_event\s+(\d+),\s*(\d+),\s*(\w+),\s*(\d+)', t)]
            objs = [(int(a), int(b), s, mv) for a, b, s, mv in re.findall(r'object_event\s+(\d+),\s*(\d+),\s*(\w+),\s*(\w+)', t)]
            bgs = [(int(a), int(b), tx) for a, b, tx in re.findall(r'bg_event\s+(\d+),\s*(\d+),\s*(\w+)', t)]
            obj[const] = dict(border=border, warps=warps, objs=objs, bgs=bgs)
        swaps = defaultdict(list)
        name2const = {h['name']: c for c, h in hdr.items()}
        for p in glob.glob(os.path.join(R, 'scripts/*.asm')):
            nm = os.path.basename(p)[:-4]
            c = name2const.get(nm)
            if not c:
                continue
            lines = open(p).read().splitlines()
            for i, l in enumerate(lines):
                if 'wNewTileBlockID' not in l:
                    continue
                win = lines[max(0, i - 8): i + 8]
                vals = [int(v, 16) for w in win for v in re.findall(r'ld\s+a,\s*\$(\w+)', w)]
                vals += [int(v, 16) for w in win for v in re.findall(r'ld\s+b,\s*\$(\w+)', w)]
                coords = [(int(x), int(y)) for w in win for y, x in re.findall(r'lb\s+bc,\s*(\d+),\s*(\d+)', w)]
                for v in vals:
                    for x, y in coords:
                        swaps[c].append((x, y, v))
            t = '\n'.join(lines)
            for blk in re.findall(r'GateCoordinates:(.*?)db -1', t, re.S):
                for x, y in re.findall(r'dbmapcoord\s+(\d+),\s*(\d+)', blk):
                    for v in (0x0e, 0x5f, 0x54):
                        swaps[c].append((int(x), int(y), v))
        cq = 'engine/events/hidden_events/cinnabar_gym_quiz.asm'
        if os.path.exists(os.path.join(R, cq)):
            for x, y, b in re.findall(r'gym_gate_coord\s+(\d+),\s*(\d+),\s*(\w+)', rd(cq)):
                swaps['CINNABAR_GYM'].append((int(x), int(y), 0x0e))
        self.swaps = swaps
        ck = 'data/events/card_key_maps.asm'
        self.SILPH = set(re.findall(r'db\s+(SILPH_CO_\w+)', rd(ck))) if os.path.exists(os.path.join(R, ck)) else set()
        elev = {}
        for p in glob.glob(os.path.join(R, 'scripts/*Elevator.asm')):
            nm = os.path.basename(p)[:-4]
            c = name2const.get(nm)
            t = open(p).read()
            m = re.search(r'WarpMaps:(.*?)\.End', t, re.S)
            if c and m:
                elev[c] = [(int(n), mp) for n, mp in re.findall(r'db\s+(\d+),\s*(\w+)', m.group(1))]
        self.elev = elev
        dw = rd('data/maps/special_warps.asm')
        dcoords = re.findall(r'fly_warp\s+(\w+),\s*(\d+),\s*(\d+)', dw.split('DungeonWarpData:')[1].split('MACRO special_warp_spec')[0].split('FlyWarpDataPtr')[0])
        HOLE_SRC = {'SEAFOAM_ISLANDS_B1F': 'SEAFOAM_ISLANDS_1F', 'SEAFOAM_ISLANDS_B2F': 'SEAFOAM_ISLANDS_B1F',
                    'SEAFOAM_ISLANDS_B3F': 'SEAFOAM_ISLANDS_B2F', 'SEAFOAM_ISLANDS_B4F': 'SEAFOAM_ISLANDS_B3F',
                    'VICTORY_ROAD_2F': 'VICTORY_ROAD_3F', 'POKEMON_MANSION_1F': 'POKEMON_MANSION_2F',
                    'POKEMON_MANSION_2F': 'POKEMON_MANSION_3F'}
        self.holes = defaultdict(list)
        for (dm, x, y) in dcoords:
            self.holes[HOLE_SRC.get(dm, dm)].append((dm, int(x), int(y)))
        self.flys = [(m_, int(x), int(y)) for m_, x, y in re.findall(r'^\.\w+:\s*fly_warp\s+(\w+),\s*(\d+),\s*(\d+)', dw, re.M)]
        m = re.search(r'NewGameWarp:\s*special_warp_spec\s+(\w+),\s*(\d+),\s*(\d+)', dw)
        self.newgame = (m.group(1), int(m.group(2)), int(m.group(3))) if m else ('REDS_HOUSE_2F', 3, 6)
        maps = {}
        for const, h in hdr.items():
            if const not in self.csize or h['name'] not in blkfile or const not in obj:
                continue
            w, hh = self.csize[const]
            data = open(os.path.join(R, blkfile[h['name']]), 'rb').read()
            if len(data) < w * hh:
                data = data + bytes([obj[const]['border']]) * (w * hh - len(data))
            mm = MapD()
            mm.const = const; mm.name = h['name']; mm.w = w; mm.h = hh; mm.ts = h['ts']
            mm.blocks = list(data[:w * hh])
            lab = ts_label[h['ts']]
            mm.bst = bst[lab]; mm.coll = coll[lab]
            mm.border = obj[const]['border']
            mm.warps = list(obj[const]['warps'])
            mm.objs = obj[const]['objs']; mm.bgs = obj[const]['bgs']
            mm.conns = h['conns']
            maps[const] = mm
        self.maps = maps
        self._build_var()

    def _build_var(self):
        for const, mm in self.maps.items():
            var = defaultdict(set)
            for i, b in enumerate(mm.blocks):
                var[i].add(b)
                for a, nb in self.CUT:
                    if b == a:
                        var[i].add(nb)
            for x, y, v in self.swaps.get(const, []):
                if 0 <= x < mm.w and 0 <= y < mm.h:
                    var[y * mm.w + x].add(v)
            if const in self.SILPH:
                for i, b in list(enumerate(mm.blocks)):
                    tiles = mm.bst[b * 16:b * 16 + 16]
                    if 0x18 in tiles or 0x24 in tiles or (const == 'SILPH_CO_11F' and 0x5e in tiles):
                        var[i].add(0x03 if const == 'SILPH_CO_11F' else 0x0e)
            for i in var:
                var[i] = {b for b in var[i] if b * 16 + 16 <= len(mm.bst)}
            mm.var = var

    def clone(self):
        n = copy.copy(self)
        n.maps = {c: copy.copy(mm) for c, mm in self.maps.items()}
        for mm in n.maps.values():
            mm.blocks = list(mm.blocks); mm.warps = list(mm.warps)
        return n

    def patch(self, blocks=None, warps_add=None, warps_set=None):
        n = self.clone()
        for c, d in (blocks or {}).items():
            mm = n.maps[c]
            for (bx, by), v in d.items():
                assert 0 <= bx < mm.w and 0 <= by < mm.h, (c, bx, by)
                mm.blocks[by * mm.w + bx] = v
        for c, ws in (warps_add or {}).items():
            n.maps[c].warps.extend(ws)
        for c, d in (warps_set or {}).items():
            for i, w in d.items():
                n.maps[c].warps[i] = w
        n._build_var()
        return n

    def tiles_at(self, mm, x, y, corner='ll', base_only=False):
        bx, by = x // 2, y // 2
        if 0 <= x < mm.w * 2 and 0 <= y < mm.h * 2:
            bl = {mm.blocks[by * mm.w + bx]} if base_only else mm.var[by * mm.w + bx]
        else:
            bl = {mm.border}
        r = 2 * (y % 2) + 1
        c = 2 * (x % 2) + (1 if corner == 'lr' else 0)
        return {mm.bst[b * 16 + r * 4 + c] for b in bl if b * 16 + 16 <= len(mm.bst)}

    def cell_tiles4(self, mm, x, y):
        b = mm.blocks[(y // 2) * mm.w + x // 2]
        r0 = 2 * (y % 2); c0 = 2 * (x % 2)
        return tuple(mm.bst[b * 16 + (r0 + i) * 4 + c0 + j] for i in (0, 1) for j in (0, 1))

    def front(self, mm, x, y, dx, dy, base_only=False):
        nx, ny = x + dx, y + dy
        if 0 <= nx < mm.w * 2 and 0 <= ny < mm.h * 2:
            return mm, nx, ny, self.tiles_at(mm, nx, ny, base_only=base_only)
        d = {(0, -1): 'north', (0, 1): 'south', (-1, 0): 'west', (1, 0): 'east'}[(dx, dy)]
        for cd, tn, tc, off in mm.conns:
            if cd != d or tc not in self.maps:
                continue
            nm = self.maps[tc]
            if d in ('north', 'south'):
                cb = nx // 2
                L = min(mm.w + 3 - off, nm.w)
                tgt = off + 3; src = 0
                if tgt < 2:
                    src = -tgt; tgt = 0
                lo = tgt - 3; hi = lo + (L - src) - 1
                if not (lo <= cb <= hi):
                    return None, nx, ny, self.tiles_at(mm, nx, ny)
                tx = nx - 2 * off
                ty = nm.h * 2 - 1 if d == 'north' else 0
            else:
                cb = ny // 2
                L = min(mm.h + 3 - off, nm.h)
                tgt = off + 3; src = 0
                if tgt < 2:
                    src = -tgt; tgt = 0
                lo = tgt - 3; hi = lo + (L - src) - 1
                if not (lo <= cb <= hi):
                    return None, nx, ny, self.tiles_at(mm, nx, ny)
                ty = ny - 2 * off
                tx = nm.w * 2 - 1 if d == 'west' else 0
            if 0 <= tx < nm.w * 2 and 0 <= ty < nm.h * 2:
                return nm, tx, ty, self.tiles_at(nm, tx, ty, base_only=base_only)
            return None, nx, ny, set()
        return None, nx, ny, self.tiles_at(mm, nx, ny)

    def flood(self, cut=True, surf=True, seeds=None, npc_solid=False, base_only=False, extra_seeds=(), stop=None):
        maps = self.maps
        reached = defaultdict(set)
        Q = deque()
        edges = []
        entrants = defaultdict(set)
        for c, mm in maps.items():
            for (_, _, dm, _) in mm.warps:
                if dm != 'LAST_MAP':
                    entrants[dm].add(c)
        hit = []
        solid = defaultdict(set)
        if npc_solid:
            for c, mm in maps.items():
                for x, y, s, mv in mm.objs:
                    if mv == 'STAY':
                        solid[c].add((x, y))

        def push(c, x, y, s):
            if c not in maps:
                return
            if (x, y) in solid[c]:
                return
            if (x, y, s) in reached[c]:
                return
            reached[c].add((x, y, s)); Q.append((c, x, y, s))
            if stop is not None and (x, y) in stop.get(c, ()):
                hit.append((c, x, y))

        def warp_dest(c, wi):
            mm = maps[c]
            x, y, dm, di = mm.warps[wi]
            out = []
            for t in (entrants[c] if dm == 'LAST_MAP' else [dm]):
                if t in maps and 1 <= di <= len(maps[t].warps):
                    tx, ty, _, _ = maps[t].warps[di - 1]
                    out.append((t, tx, ty))
            return out

        def on_cell(c, x, y, s):
            mm = maps[c]
            for wi, (wx, wy, dm, di) in enumerate(mm.warps):
                if (wx, wy) == (x, y):
                    for t, tx, ty in warp_dest(c, wi):
                        push(t, tx, ty, False)
            push(c, x, y, s)

        if seeds is None:
            push(*self.newgame, False)
            for m_, x, y in self.flys:
                push(m_, x, y, False)
        else:
            for s in seeds:
                push(*s, False)
        for s in extra_seeds:
            push(*s, False)
        bo = base_only or not cut
        DIRS = {'UP': (0, -1), 'DOWN': (0, 1), 'LEFT': (-1, 0), 'RIGHT': (1, 0)}

        def run():
            while Q:
                if hit:
                    return
                c, x, y, s = Q.popleft()
                mm = maps[c]
                if c in self.elev:
                    for n, mp in self.elev[c]:
                        if mp in maps:
                            for k in (n - 1, n):
                                if 1 <= k <= len(maps[mp].warps):
                                    wx, wy, _, _ = maps[mp].warps[k - 1]; push(mp, wx, wy, False)
                if c in self.holes:
                    for dm, hx, hy in self.holes[c]:
                        push(dm, hx, hy, False)
                here = self.tiles_at(mm, x, y, base_only=bo)
                for dname, (dx, dy) in DIRS.items():
                    tm, tx, ty, ft = self.front(mm, x, y, dx, dy, base_only=bo)
                    if tm is None:
                        wk = bool(ft & mm.coll)
                        sf = mm.ts in self.WATER_TS and bool(ft & {0x14, 0x32, 0x48})
                        if (not s and wk) or (s and (wk or sf)) or (not s and surf and sf):
                            edges.append((c, x, y, dname, 'surf' if s or (not wk) else 'walk'))
                        continue
                    if not s:
                        ok = any((a in tm.coll) and (mm.ts, a, b) not in self.PAIR_LAND and (mm.ts, b, a) not in self.PAIR_LAND
                                 for a in ft for b in here)
                        if ok:
                            on_cell(tm.const, tx, ty, False)
                        if mm.ts == 'OVERWORLD':
                            for ld, st, lt in self.LEDGES:
                                if ld == dname and st in here and lt in ft:
                                    jm, jx, jy, jt = self.front(tm, tx, ty, dx, dy, base_only=bo)
                                    if jm is not None:
                                        on_cell(jm.const, jx, jy, False)
                                    else:
                                        edges.append((c, x, y, dname + '-ledge', 'walk'))
                        if surf and mm.ts in self.WATER_TS:
                            okw = {0x14} if mm.ts == 'SHIP_PORT' else {0x14, 0x32, 0x48}
                            if any(a in okw and (mm.ts, a, b) not in self.PAIR_WATER and (mm.ts, b, a) not in self.PAIR_WATER
                                   for a in ft for b in here):
                                on_cell(tm.const, tx, ty, True)
                    else:
                        for a in ft:
                            if any((mm.ts, a, b) in self.PAIR_WATER or (mm.ts, b, a) in self.PAIR_WATER for b in here):
                                continue
                            if a == 0x14 or a == 0x48 or (a == 0x32 and mm.ts != 'SHIP_PORT'):
                                on_cell(tm.const, tx, ty, True)
                            elif a in tm.coll or (a == 0x32 and mm.ts == 'SHIP_PORT'):
                                on_cell(tm.const, tx, ty, False)
        run()
        if seeds is None:
            for c, x, y in [('CHAMPIONS_ROOM', 4, 2), ('HALL_OF_FAME', 5, 7)]:
                if c in maps:
                    push(c, x, y, False)
            run()
        return dict(reached=reached, edges=edges, hit=hit)

    def cells(self, r):
        return {c: {(x, y) for x, y, s in v} for c, v in r['reached'].items()}

    def kind(self, mm, x, y):
        t = self.tiles_at(mm, x, y, base_only=True)
        k = None
        if t & mm.coll:
            k = 'g'
        if mm.ts in self.WATER_TS and t & {0x14, 0x32, 0x48}:
            k = 'w'
        g = self.ts_grass[mm.ts]
        if k == 'g' and g is not None and g in self.tiles_at(mm, x, y, 'lr', base_only=True):
            k = 'G'
        return k


def draw(H, r, c, x0=None, x1=None, y0=None, y1=None, mark=None, blocks=True):
    mm = H.maps[c]
    rc = H.cells(r).get(c, set())
    x0 = 0 if x0 is None else x0; x1 = mm.w * 2 - 1 if x1 is None else x1
    y0 = 0 if y0 is None else y0; y1 = mm.h * 2 - 1 if y1 is None else min(y1, mm.h * 2 - 1)
    x1 = min(x1, mm.w * 2 - 1)
    out = ['%s %dx%d blocks, ts %s, border $%02x' % (c, mm.w, mm.h, mm.ts, mm.border)]
    out.append('     ' + ''.join(str((x // 2) % 10) if x % 2 == 0 else ' ' for x in range(x0, x1 + 1)) + '   (block x)')
    out.append('     ' + ''.join(str(x % 10) for x in range(x0, x1 + 1)))
    wp = {(w[0], w[1]) for w in mm.warps}
    for y in range(y0, y1 + 1):
        row = ''
        for x in range(x0, x1 + 1):
            k = H.kind(mm, x, y)
            if mark and (x, y) in mark:
                ch = '*'
            elif (x, y) in wp:
                ch = 'W'
            elif (x, y) in rc:
                ch = {'G': ',', 'w': '~'}.get(k, '.')
            else:
                ch = {'G': 'G', 'w': 'w', 'g': 'o'}.get(k, '#')
            row += ch
        bl = ''
        if blocks and y % 2 == 0:
            bl = '  by%2d: ' % (y // 2) + ' '.join('%02x' % mm.blocks[(y // 2) * mm.w + bx] for bx in range(x0 // 2, x1 // 2 + 1))
        out.append('%3d  %s%s' % (y, row, bl))
    return '\n'.join(out)
