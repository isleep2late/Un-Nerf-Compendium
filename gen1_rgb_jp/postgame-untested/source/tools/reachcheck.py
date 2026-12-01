import sys, os
from collections import defaultdict, deque
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reachmodel as hz

GATES = [(False, False), (True, False), (False, True), (True, True)]
_cache = {}


def base(repo):
    if repo not in _cache:
        H = hz.Model(repo)
        r = H.flood()
        g = {cfg: H.cells(H.flood(cut=cfg[0], surf=cfg[1], seeds=[H.newgame])) for cfg in GATES}
        _cache[repo] = (H, r, H.cells(r), g)
    return _cache[repo]


def comps_of(cells):
    cells = set(cells); out = []
    while cells:
        s = cells.pop(); comp = [s]; st = [s]
        while st:
            p = st.pop()
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                q = (p[0] + dx, p[1] + dy)
                if q in cells:
                    cells.remove(q); comp.append(q); st.append(q)
        out.append(comp)
    return out


def bbox(cs):
    xs = [p[0] for p in cs]; ys = [p[1] for p in cs]
    return 'x%d-%d y%d-%d' % (min(xs), max(xs), min(ys), max(ys))


def strict_component(H, c, start, allowed):
    mm = H.maps[c]
    solid = {(x, y) for x, y, s, mv in mm.objs if mv == 'STAY'}
    seen = {start}; q = deque([start])
    while q:
        x, y = q.popleft()
        here = H.tiles_at(mm, x, y, base_only=True)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if (nx, ny) in seen or (nx, ny) not in allowed or (nx, ny) in solid:
                continue
            if not (0 <= nx < mm.w * 2 and 0 <= ny < mm.h * 2):
                continue
            ft = H.tiles_at(mm, nx, ny, base_only=True)
            ok = any(a in mm.coll and (mm.ts, a, b) not in H.PAIR_LAND and (mm.ts, b, a) not in H.PAIR_LAND for a in ft for b in here)
            if not ok and mm.ts in H.WATER_TS:
                ok = any(a in (0x14, 0x32, 0x48) and (mm.ts, a, b) not in H.PAIR_WATER and (mm.ts, b, a) not in H.PAIR_WATER for a in ft for b in here)
            if ok:
                seen.add((nx, ny)); q.append((nx, ny))
    return seen


def evaluate(repo, name, blocks=None, warps_add=None, warps_set=None, target=None, quiet=False, extra_seeds=(), gates=True):
    H0, r0, c0, g0 = base(repo)
    H1 = H0.patch(blocks=blocks, warps_add=warps_add, warps_set=warps_set)
    r1 = H1.flood(extra_seeds=extra_seeds)
    c1 = H1.cells(r1)
    rep = {'name': name}
    tgt_ok = None
    if target:
        tc, cells = target
        got = c1.get(tc, set()) & cells
        tgt_ok = (len(got), len(cells))
    rep['target'] = tgt_ok
    lost = {c: c0[c] - c1.get(c, set()) for c in c0 if c0[c] - c1.get(c, set())}
    rep['lost'] = {c: len(v) for c, v in lost.items()}
    retiled = []
    for c, d in (blocks or {}).items():
        mm0 = H0.maps[c]; mm1 = H1.maps[c]
        for (bx, by) in d:
            for x in (2 * bx, 2 * bx + 1):
                for y in (2 * by, 2 * by + 1):
                    if (x, y) in c0.get(c, set()) and H0.cell_tiles4(mm0, x, y) != H1.cell_tiles4(mm1, x, y):
                        retiled.append((c, x, y))
    rep['retiled_base_cells'] = retiled
    e0 = {(e[0], e[1], e[2], e[3]) for e in r0['edges']}
    e1 = {(e[0], e[1], e[2], e[3]) for e in r1['edges']}
    rep['new_edges'] = sorted(e1 - e0)
    new = {c: c1[c] - c0.get(c, set()) for c in c1 if c1[c] - c0.get(c, set())}
    rep['new_cells'] = {c: [(len(k), bbox(k), kinds(H1, c, k)) for k in comps_of(v)] for c, v in new.items()}
    gate_break = {}
    for cfg in (GATES if gates else []):
        g1 = H1.cells(H1.flood(cut=cfg[0], surf=cfg[1], seeds=[H1.newgame], extra_seeds=extra_seeds))
        extra = {}
        for c, v in g1.items():
            d = (v & c0.get(c, set())) - g0[cfg].get(c, set())
            if d:
                extra[c] = len(d)
        if extra:
            gate_break['cut=%s surf=%s' % cfg] = extra
    rep['gate_break'] = gate_break
    att = defaultdict(set)
    for c, v in new.items():
        mm = H1.maps[c]
        for (x, y) in v:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                tm, tx, ty, ft = H1.front(mm, x, y, dx, dy)
                if tm is None:
                    continue
                if (tx, ty) in c0.get(tm.const, set()):
                    att[tm.const].add((tx, ty))
        for wx, wy, dm, di in mm.warps:
            pass
    groups = []
    for c, pts in att.items():
        pts = set(pts)
        while pts:
            p = pts.pop()
            comp = strict_component(H0, c, p, c0[c])
            mem = {p} | (pts & comp)
            pts -= comp
            groups.append((c, len(mem), bbox(list(mem))))
    rep['attachments'] = groups
    traps = []
    for c, v in new.items():
        cango = set()
        for (sx, sy) in sorted(v):
            if (sx, sy) in cango:
                continue
            rr = H1.flood(seeds=[(c, sx, sy)], stop=c0)
            if rr['hit']:
                cango |= {p for p in H1.cells(rr).get(c, set()) if p in v}
                cango.add((sx, sy))
            else:
                traps.append((c, sx, sy))
    rep['traps'] = traps
    rep['ok'] = (not traps and not rep['lost'] and not retiled and not rep['new_edges'] and not gate_break and len(groups) <= 1
                 and (tgt_ok is None or tgt_ok[0] == tgt_ok[1]))
    if not quiet:
        print(fmt(rep))
    return rep, H1, r1


def kinds(H, c, cells):
    mm = H.maps[c]; k = defaultdict(int)
    for x, y in cells:
        k[H.kind(mm, x, y) or '?'] += 1
    return dict(k)


def fmt(rep):
    s = ['== %s : %s' % (rep['name'], 'PASS' if rep['ok'] else 'CHECK')]
    s.append('  target reached: %s' % (rep['target'],))
    s.append('  new cells: ' + '; '.join('%s %s' % (c, v) for c, v in rep['new_cells'].items()))
    s.append('  lost: %s  retiled base cells: %s' % (rep['lost'], rep['retiled_base_cells'][:6]))
    s.append('  new edges: %s' % (rep['new_edges'][:8],))
    s.append('  gate breaks: %s' % (rep['gate_break'],))
    s.append('  traps (no way back): %s' % (rep.get('traps'),))
    s.append('  attachments (strict components): %s' % (rep['attachments'],))
    return '\n'.join(s)
