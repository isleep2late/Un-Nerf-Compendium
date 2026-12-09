import os, sys, json, struct, hashlib, zlib, zipfile, io, argparse

HERE = os.path.dirname(os.path.abspath(__file__))
SG = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(SG, '..', '..', '..', '..', '..'))
for p in ('q7blocks/tools', 'q7blocks/src', 'swsh-mod/tools', 'caps/tools', 'w5-live-l2/tools'):
    sys.path.insert(0, os.path.join(SG, p))

GAMES = {
    'sword': dict(tid='0100ABF008968000', bid='4628A512B1D93D37EB7984406770F38F9291C09C'),
    'shield': dict(tid='01008DB008C2C000', bid='DBDDD13845ACD2BD3FEA87F717ED7FA86C34178B'),
}
ALL_BLOCKS = ['FORMEPERSIST', 'NOTOWERCLAUSE', 'DYNAMAXCANDY', 'CATCHEVERY', 'DIGLETT', 'B3', 'RETURNS', 'LEVEL255', 'EVTOTAL',
              'FACILITY255', 'FACILITYHACKMONS', 'REMATCH', 'GYMTEAMS', 'PCEVENTS', 'RECURGIFTS']
TITLES = {'FORMEPERSIST': 'Forme', 'NOTOWERCLAUSE': 'NoClause', 'DYNAMAXCANDY': 'DynaCandy', 'CATCHEVERY': 'CatchEvery',
          'LEVEL255': 'Level255', 'EVTOTAL': 'EvTotal', 'FACILITY255': 'Fac255', 'LIVECORE': 'LiveCore',
          'FACILITYHACKMONS': 'FacHackmon', 'REMATCH_HOOK': 'RematchHk', 'REMATCH_IDS': 'RematchIds', 'PCEVENTS': 'PcEvents'}
REQUIRES = {'FACILITY255': ['LEVEL255'], 'REMATCH': ['LEVEL255']}

RM_BASE = 437
RM_PER_LEADER = 40
RM_LAST = 916
LADDER = [100, 100, 150, 200, 250, 255]
AFTER = 255
LEADER_ORDER = {'sword': ['milo', 'nessa', 'kabu', 'bea', 'opal', 'gordie', 'piers', 'raihan', 'marnie', 'bede', 'hop', 'champion'],
                'shield': ['milo', 'nessa', 'kabu', 'allister', 'opal', 'melony', 'piers', 'raihan', 'marnie', 'bede', 'hop', 'champion']}
GYM_IDS = {'milo': [32], 'nessa': [36], 'kabu': [37], 'bea': [77], 'allister': [78], 'opal': [108], 'gordie': [135],
           'melony': [136], 'piers': [107], 'raihan': [144], 'marnie': [268], 'bede': [269],
           'hop': [252, 253, 254, 255, 256, 257], 'champion': [249, 250, 251]}
GYM_LEVEL = 255


def sha1(b): return hashlib.sha1(b).hexdigest()
def sha256(b): return hashlib.sha256(b).hexdigest()


def _rd(p, i):
    v, s = 0, 1
    while True:
        x = p[i]; i += 1
        v += (x & 0x7F) * s
        if x & 0x80: return v, i
        s <<= 7
        v += s


def _wr(v):
    o = bytearray()
    while True:
        x = v & 0x7F; v >>= 7
        if v == 0:
            o.append(0x80 | x); return bytes(o)
        o.append(x); v -= 1


def bps_apply(p, src):
    assert p[:4] == b'BPS1'
    i = 4
    ss, i = _rd(p, i); ts, i = _rd(p, i); ms, i = _rd(p, i); i += ms
    assert ss == len(src), (ss, len(src))
    assert struct.unpack('<I', p[-12:-8])[0] == zlib.crc32(src)
    out = bytearray(); so = to = 0; end = len(p) - 12
    while i < end:
        d, i = _rd(p, i); n = (d >> 2) + 1; a = d & 3
        if a == 0:
            out += src[len(out):len(out) + n]
        elif a == 1:
            out += p[i:i + n]; i += n
        else:
            o, i = _rd(p, i); o = (-1 if o & 1 else 1) * (o >> 1)
            if a == 2:
                so += o; out += src[so:so + n]; so += n
            else:
                to += o
                for _ in range(n): out.append(out[to]); to += 1
    assert len(out) == ts and struct.unpack('<I', p[-8:-4])[0] == zlib.crc32(out)
    return bytes(out)


def bps_source_crc(p):
    return struct.unpack('<I', p[-12:-8])[0]


def _run(x, i, y, j):
    n = 0
    lim = min(len(x) - i, len(y) - j)
    while n < lim:
        k = min(256, lim - n)
        if x[i + n:i + n + k] == y[j + n:j + n + k]:
            n += k
            continue
        while n < lim and x[i + n] == y[j + n]:
            n += 1
        break
    return n


def bps_make(src, dst, K=8):
    o = bytearray(b'BPS1') + _wr(len(src)) + _wr(len(dst)) + _wr(0)
    idx = {}
    for j in range(len(src) - K, -1, -1):
        idx[src[j:j + K]] = j
    n, m = len(dst), len(src)
    i, so, nxt, lit = 0, 0, -1, bytearray()

    def flush():
        nonlocal lit
        if lit:
            o.extend(_wr(((len(lit) - 1) << 2) | 1) + bytes(lit))
            lit = bytearray()

    while i < n:
        r1 = _run(src, i, dst, i) if i < m else 0
        if r1 >= K:
            flush(); o.extend(_wr(((r1 - 1) << 2) | 0)); i += r1
            continue
        j = nxt if 0 <= nxt < m and _run(src, nxt, dst, i) >= K else idx.get(bytes(dst[i:i + K]), -1)
        r2 = _run(src, j, dst, i) if j >= 0 else 0
        if r2 >= K:
            flush()
            d = j - so
            o.extend(_wr(((r2 - 1) << 2) | 2) + _wr((abs(d) << 1) | (d < 0)))
            so = j + r2; nxt = so; i += r2
            continue
        lit.append(dst[i]); i += 1
    flush()
    o += struct.pack('<I', zlib.crc32(src)) + struct.pack('<I', zlib.crc32(dst))
    o += struct.pack('<I', zlib.crc32(bytes(o)))
    p = bytes(o)
    assert bps_apply(p, src) == dst
    return p


def read_pchtxt(text):
    bid, shift, rows = None, None, []
    on = False
    for line in text.splitlines():
        s = line.strip()
        if s.startswith('@nsobid-'): bid = s[8:].upper(); continue
        if s.startswith('@flag offset_shift'): shift = int(s.split()[-1], 0); continue
        if s.startswith('@enabled'): on = True; continue
        if s.startswith('@stop'): break
        if on and len(s) >= 11 and ' ' in s:
            a, h = s.split(None, 1)
            rows.append((int(a, 16), bytes.fromhex(h.strip())))
    assert shift == 0x100, shift
    return bid, rows


def read_pack(path):
    b = open(path, 'rb').read()
    assert b[:8] == b'IS2LPAK1'
    n = struct.unpack('<I', b[8:12])[0]
    h = json.loads(b[12:12 + n]); base = 12 + n
    return {e['target']: (e['kind'], b[base + e['offset']:base + e['offset'] + e['size']]) for e in h['entries']}


def read_recipe(path, tid):
    z = zipfile.ZipFile(path)
    pre = f'atmosphere/contents/{tid}/'
    rows = json.loads(z.read(pre + 'is2l-delta/deltas.json'))['deltas']
    return [(r['target'], z.read(pre + r['patch']), r) for r in rows]


class Build:
    def __init__(self, game, ext, blocks):
        self.game, self.ext, self.blocks = game, ext, blocks
        g = GAMES[game]
        self.tid, self.bid = g['tid'], g['bid']
        self.sections = []
        self.romfs = {}
        self.clean = {}
        self.owner = {}
        self.new = set()
        self.extra_exefs = {}
        self.superset = []

    def retail(self, target):
        if target not in self.clean:
            p = os.path.join(self.ext, target)
            self.clean[target] = open(p, 'rb').read() if os.path.isfile(p) else None
        return self.clean[target]

    def current(self, target):
        return self.romfs[target] if target in self.romfs else self.retail(target)

    def put(self, block, target, data, chain=False):
        if target in self.romfs and not chain:
            raise SystemExit(f'{self.game}: {target} written by {self.owner[target]} and {block}')
        if self.retail(target) is None:
            self.new.add(target)
        self.romfs[target] = data
        self.owner.setdefault(target, []).append(block)

    def put_bps(self, block, target, patch):
        cur = self.current(target)
        if cur is None:
            raise SystemExit(f'{self.game}: {block} patches {target}, which the clean dump does not have')
        chain = target in self.romfs
        if chain and bps_source_crc(patch) == zlib.crc32(self.retail(target)) and target.endswith('.amx'):
            new = bps_apply(patch, self.retail(target))
            self.superset.append((self.game, target, self.owner[target][:], block, amx_superset(cur, new)))
            self.put(block, target, new, chain=True)
            return
        if chain and bps_source_crc(patch) != zlib.crc32(cur):
            raise SystemExit(f'{self.game}: {block} {target} is not built on {self.owner[target]}')
        if not chain and bps_source_crc(patch) != zlib.crc32(cur):
            raise SystemExit(f'{self.game}: {block} {target} source is not the clean file')
        self.put(block, target, bps_apply(patch, cur), chain=chain)

    def section(self, key, path_or_text):
        text = open(path_or_text).read() if os.path.isfile(path_or_text) else path_or_text
        bid, rows = read_pchtxt(text)
        assert bid == self.bid, (key, bid)
        self.sections.append((key, rows))


def amx_cells(b):
    import amxtool, tempfile
    with tempfile.NamedTemporaryFile(suffix='.amx') as f:
        f.write(b); f.flush()
        u = amxtool.unpack(f.name)
    return u['image'][:u['codesize']], u['image'][u['codesize']:]


def amx_superset(prev, new):
    pc, pd = amx_cells(prev)
    nc, nd = amx_cells(new)
    diffs = [i for i in range(0, len(pc), 8) if pc[i:i + 8] != nc[i:i + 8]]
    if len(nc) < len(pc) or nd[:len(pd)] != pd or len(diffs) > 2:
        raise SystemExit(f'not a superset: cells {diffs}')
    return ['0x%X' % i for i in diffs]


def addon_layer(game, block):
    return os.path.join(REPO, 'addons', f'{game}-1-3-1', 'layers', game, block)


def find_one(root, suffix):
    hits = []
    for d, _, fs in os.walk(root):
        hits += [os.path.join(d, f) for f in fs if f.endswith(suffix)]
    assert len(hits) == 1, (root, suffix, hits)
    return hits[0]


def b_exefs_default(B, block, mod):
    B.section(block, find_one(os.path.join(REPO, 'gen8_swsh', B.tid, mod, 'exefs'), '.pchtxt'))


def b_catchevery(B):
    b_exefs_default(B, 'CATCHEVERY', 'CatchEvery')
    B.put_bps('CATCHEVERY', 'romfs/bin/archive/field/resident/data_table.gfpak',
              open(os.path.join(REPO, 'gen8_swsh', 'catch_every', 'data_table.gfpak.bps'), 'rb').read())


def b_diglett(B):
    B.put_bps('DIGLETT', 'romfs/bin/script/amx/rigel1_sub_event_011.amx',
              open(os.path.join(REPO, 'gen8_swsh', 'take_choices', 'rigel1_sub_event_011.amx.bps'), 'rb').read())


def b_b3(B):
    z = os.path.join(REPO, 'switch-recipes', 'b3-20261202', f'is2l-{B.game}-1.3.1-b3-20261202.recipe.zip')
    for target, patch, row in read_recipe(z, B.tid):
        B.put_bps('B3', target, patch)
        assert sha1(B.romfs[target]) == row['result_sha1'], target


def b_returns(B):
    root = os.path.join(addon_layer(B.game, 'RETURNS'), 'atmosphere', 'contents', B.tid)
    for d, _, fs in sorted(os.walk(root)):
        for f in sorted(fs):
            p = os.path.join(d, f)
            target = os.path.relpath(p, root)[:-4]
            B.put_bps('RETURNS', target, open(p, 'rb').read())


def b_simple(B, block):
    B.section(block, find_one(os.path.join(addon_layer(B.game, block), 'emulator'), '.pchtxt'))


def b_fh(B):
    lay = addon_layer(B.game, 'FACILITYHACKMONS')
    emu = os.path.join(lay, 'emulator', B.tid)
    B.section('LIVECORE', find_one(os.path.join(emu, 'is2l-unc-livegen'), '.pchtxt'))
    B.section('FACILITYHACKMONS', find_one(os.path.join(emu, 'is2l-unc-live-facility'), '.pchtxt'))
    atm = os.path.join(lay, 'atmosphere', 'contents', B.tid)
    B.extra_exefs['subsdk9'] = open(os.path.join(atm, 'exefs', 'subsdk9'), 'rb').read()
    rr = os.path.join(atm, 'romfs')
    for d, _, fs in sorted(os.walk(rr)):
        for f in sorted(fs):
            p = os.path.join(d, f)
            B.put_bps('FACILITYHACKMONS', 'romfs/' + os.path.relpath(p, rr)[:-4], open(p, 'rb').read())


def ladder(game):
    d = json.load(open(os.path.join(REPO, 'block-sources', 'shared', 'gymteams', 'data', game, 'ladder.json')))
    by = {l['key']: l for l in d['leaders']}
    out = []
    for k in LEADER_ORDER[game]:
        l = by[k]
        assert [t['level'] for t in l['teams']] == LADDER, k
        out.append(l)
    return out


def rm_id(k, r):
    return RM_BASE + k * RM_PER_LEADER + r


def rematch_amx(B, ls):
    import swsh_blocks as SB
    from swshamx import Amx
    amx = Amx(os.path.join(B.ext, 'romfs', 'bin', 'script', 'amx', 'tournament.amx'))
    calls_c9e8 = [0xAF70, 0xC6E8, 0xD8E8, 0xF858]
    for a in calls_c9e8:
        amx.expect(a, 'OP_CALL')
        assert a + amx.cell(a + 8) == 0xC9E8
    amx.expect(0xFC50, 'OP_CALL'); assert 0xFC50 + amx.cell(0xFC58) == 0x2A58
    amx.expect(0x10500, 'OP_CALL'); assert 0x10500 + amx.cell(0x10508) == 0x2918
    amx.expect(0xECB0, 'OP_CALL'); assert 0xECB0 + amx.cell(0xECB8) == 0x9AB0
    p = 'rm'
    body = f"""
{p}_c9e8:
 proc
 push_p_s 24
 push_p_c 8
 call @0xC9E8
 push_pri
 push_p_c 8
 call @{p}_map
 retn
{p}_map:
 proc
"""
    for k, l in enumerate(ls):
        for r in SB.RETAIL_IDS[l['key']]:
            body += f" load_p_s_pri 24\n eq_p_c_pri {r}\n jnz @{p}_hit{k}\n"
    body += " load_p_s_pri 24\n retn\n"
    for k, l in enumerate(ls):
        body += f"{p}_hit{k}:\n push_c {SB.WORKS[k]}\n sysreq_n WorkGet 8\n"
        for c in range(len(LADDER) - 1):
            body += f" const_p_alt {c + 1}\n jsless @{p}_r{k}_{c}\n"
        body += f" jump @{p}_r{k}_{len(LADDER) - 1}\n"
        for c in range(len(LADDER)):
            body += f"{p}_r{k}_{c}:\n const_p_pri {rm_id(k, c)}\n retn\n"
    body += f"""
{p}_battle:
 proc
 push_p_s 24
 push_c {SB.W_LAST}
 sysreq_n WorkSet 16
 push_p_s 32
 push_p_s 24
 push_p_c 16
 call @0x2A58
 retn
{p}_result:
 proc
 stack_p -8
 push_p_c 0
 call @0x2918
 stor_p_s_pri -8
 jnz @{p}_done
 push_c {SB.W_LAST}
 sysreq_n WorkGet 8
 const_p_alt {RM_BASE}
 jsless @{p}_done
"""
    for k, l in enumerate(ls):
        body += f" const_p_alt {RM_BASE + (k + 1) * RM_PER_LEADER}\n jsless @{p}_won{k}\n"
    body += f" jump @{p}_done\n"
    for k, l in enumerate(ls):
        tm = (l.get('reward') or {}).get('tm')
        body += f"""{p}_won{k}:
 push_c {SB.WORKS[k]}
 sysreq_n WorkGet 8
 const_p_alt {len(LADDER)}
 jsgeq @{p}_give{k}
 push_p_c 1
 push_c {SB.WORKS[k]}
 sysreq_n WorkAdd 16
{p}_give{k}:
"""
        if tm:
            body += f""" push_p_c 6
 push_p_c 4
 push_p_c 2
 push_p_c 0
 push_p_c 9
 push_p_c 1
 push_p_c {SB.TM_ITEM(tm)}
 push_c {SB.MSG_ITEMGET}
 push_p_c 64
 call @0x9AB0
"""
        body += f" jump @{p}_done\n"
    body += f"""{p}_done:
 push_p_c 0
 push_c {SB.W_LAST}
 sysreq_n WorkSet 16
 load_p_s_pri -8
 stack_p 8
 retn
"""
    amx.append(body)
    for a in calls_c9e8:
        amx.retarget(a, f'{p}_c9e8')
    amx.retarget(0xFC50, f'{p}_battle')
    amx.retarget(0x10500, f'{p}_result')
    return amx.build()


def b_rematch(B):
    import swsh_blocks as SB
    import swsh_msg as M
    pk = read_pack(os.path.join(REPO, 'addons', f'switch-{B.game}', 'packs', 'REMATCH.is2lpack'))
    B.section('REMATCH_HOOK', pk['exefs/is2l-unc-live-rematch.pchtxt'][1].decode())
    B.section('REMATCH_IDS', pk['exefs/is2l-unc-rematch.pchtxt'][1].decode())
    core = pk['exefs/is2l-unc-livegen.pchtxt'][1].decode()
    have = [r for k, r in B.sections if k == 'LIVECORE']
    if have:
        assert read_pchtxt(core)[1] == have[0]
    else:
        B.section('LIVECORE', core)
    assert pk['exefs/subsdk9'][1] == B.extra_exefs.get('subsdk9', pk['exefs/subsdk9'][1])
    B.extra_exefs['subsdk9'] = pk['exefs/subsdk9'][1]
    ls = ladder(B.game)
    tr = os.path.join(B.ext, 'romfs', 'bin', 'trainer')
    for k, l in enumerate(ls):
        src = SB.RETAIL_IDS[l['key']][0]
        d = bytearray(open(os.path.join(tr, 'trainer_data', f'trainer_data_{src:03d}.bin'), 'rb').read())
        d[3] = 6
        struct.pack_into('<I', d, 0xC, SB.AI_FLAGS)
        for r in range(len(LADDER)):
            i = rm_id(k, r)
            B.put('REMATCH', f'romfs/bin/trainer/trainer_data/trainer_data_{i:03d}.bin', bytes(d))
            B.put('REMATCH', f'romfs/bin/trainer/trainer_poke/trainer_poke_{i:03d}.bin',
                  b''.join(SB.mon_bytes(m, LADDER[r]) for m in l['teams'][r]['party']))
    mdir = os.path.join(B.ext, 'romfs', 'bin', 'message')
    for lang in sorted(os.listdir(mdir)):
        dat = os.path.join(mdir, lang, 'common', 'trname.dat')
        if not os.path.exists(dat):
            continue
        m = M.read_dat(open(dat, 'rb').read())
        rows = list(m['rows'])
        tbl = M.read_tbl(open(dat[:-4] + '.tbl', 'rb').read())
        maxlab = tbl[-1]
        assert maxlab[1] == 'msg_trname_max' and len(tbl) == len(rows) + 1
        labels = tbl[:-1]
        for i in range(RM_BASE, RM_LAST + 1):
            row = rows[SB.RETAIL_IDS[ls[(i - RM_BASE) // RM_PER_LEADER]['key']][0]]
            if i < len(rows):
                rows[i] = row
            else:
                rows.append(row)
                lab = 'TRNAME_IS2L_RM_%03d' % i
                labels.append((M.fnv1a64(lab), lab))
        labels.append(maxlab)
        B.put('REMATCH', f'romfs/bin/message/{lang}/common/trname.dat', M.write_dat(m, rows))
        B.put('REMATCH', f'romfs/bin/message/{lang}/common/trname.tbl', M.write_tbl(labels))
    B.put('REMATCH', 'romfs/bin/script/amx/tournament.amx', rematch_amx(B, ls))


def b_gymteams(B):
    import swsh_blocks as SB
    d = json.load(open(os.path.join(REPO, 'block-sources', 'shared', 'gymteams', 'data', B.game, 'gym.json')))
    for l in d['leaders']:
        team = l['team']
        assert len(team) == 6, l['key']
        for i in GYM_IDS[l['key']]:
            td = f'romfs/bin/trainer/trainer_data/trainer_data_{i:03d}.bin'
            tp = f'romfs/bin/trainer/trainer_poke/trainer_poke_{i:03d}.bin'
            dd = bytearray(B.retail(td))
            dd[3] = 6
            B.put('GYMTEAMS', td, bytes(dd))
            B.put('GYMTEAMS', tp, b''.join(SB.mon_bytes(m, GYM_LEVEL) for m in team))


def read_sections(text):
    out, title, rows, on = {}, None, [], False
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith('@nsobid') or s.startswith('@flag'):
            continue
        if s.startswith('@stop'):
            break
        if s.startswith('@enabled'):
            on = True
            continue
        if on and len(s) >= 11 and ' ' in s and all(c in '0123456789ABCDEFabcdef' for c in s.split()[0]):
            a, h = s.split(None, 1)
            out[title].append((int(a, 16), bytes.fromhex(h.strip())))
            continue
        title, on = s, False
        out[title] = []
    return out


def b_pcevents(B):
    d = os.path.join(REPO, 'gen8_swsh', 'pcevents')
    text = open(os.path.join(d, B.tid, 'exefs', 'pcevents.pchtxt')).read()
    assert read_pchtxt(text)[0] == B.bid
    sec = read_sections(text)
    B.sections = [(k, sec['LiveCore'] if k == 'LIVECORE' else r) for k, r in B.sections]
    if not any(k == 'LIVECORE' for k, _ in B.sections):
        B.sections.append(('LIVECORE', sec['LiveCore']))
    B.sections.append(('PCEVENTS', sec['PcEvents']))
    B.extra_exefs['subsdk9'] = open(os.path.join(d, B.tid, 'exefs', 'subsdk9'), 'rb').read()
    B.put_bps('PCEVENTS', 'romfs/bin/script/amx/pokemoncenter.amx', open(os.path.join(d, 'pokemoncenter.amx.bps'), 'rb').read())


def b_recurgifts(B):
    d = os.path.join(REPO, 'gen8_swsh', 'recur_gifts')
    for name in ('sub_event_040', 'rigel2_sub_event_017'):
        B.put_bps('RECURGIFTS', f'romfs/bin/script/amx/{name}.amx', open(os.path.join(d, name + '.amx.bps'), 'rb').read())


def merged_pchtxt(B):
    out = [f'@nsobid-{B.bid}', '@flag offset_shift 0x100', '']
    for key, rows in B.sections:
        out.append(TITLES[key])
        out.append('@enabled')
        out += [f'{a:08X} {d.hex().upper()}' for a, d in rows]
        out.append('')
    out.append('@stop')
    return '\n'.join(out) + '\n'


def check_overlap(sections):
    spans = sorted((a, a + len(d), k) for k, rows in sections for a, d in rows)
    for (a0, e0, k0), (a1, e1, k1) in zip(spans, spans[1:]):
        if a1 < e0:
            raise SystemExit(f'pchtxt overlap: {k0} {a0:#x}-{e0:#x} and {k1} {a1:#x}-{e1:#x}')
    return len(spans)


def ips32(rows):
    b = bytearray(b'IPS32')
    for off, data in sorted(rows):
        for k in range(0, len(data), 0xFFFF):
            ch = data[k:k + 0xFFFF]
            b += struct.pack('>IH', off + k + 0x100, len(ch)) + ch
    return bytes(b + b'EEOF')


def zip_bytes(entries):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name in sorted(entries):
            info = zipfile.ZipInfo(name, (2026, 12, 8, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, entries[name])
    return buf.getvalue()


STEPS = [('FORMEPERSIST', lambda B: b_exefs_default(B, 'FORMEPERSIST', 'FormePersist')),
         ('NOTOWERCLAUSE', lambda B: b_exefs_default(B, 'NOTOWERCLAUSE', 'NoTowerClause')),
         ('DYNAMAXCANDY', lambda B: b_exefs_default(B, 'DYNAMAXCANDY', 'DynamaxCandyAll')),
         ('CATCHEVERY', b_catchevery), ('DIGLETT', b_diglett), ('B3', b_b3), ('RETURNS', b_returns),
         ('LEVEL255', lambda B: b_simple(B, 'LEVEL255')), ('EVTOTAL', lambda B: b_simple(B, 'EVTOTAL')),
         ('FACILITY255', lambda B: b_simple(B, 'FACILITY255')), ('FACILITYHACKMONS', b_fh),
         ('REMATCH', b_rematch), ('GYMTEAMS', b_gymteams), ('PCEVENTS', b_pcevents), ('RECURGIFTS', b_recurgifts)]


def build(game, ext, blocks, out, recipe_dir, tag):
    import nso
    B = Build(game, ext, blocks)
    for blk in blocks:
        for need in REQUIRES.get(blk, []):
            if need not in blocks:
                raise SystemExit(f'{blk} needs {need}')
    for name, fn in STEPS:
        if name in blocks:
            fn(B)
    n = check_overlap(B.sections)
    img, segs, bidraw = nso.load(os.path.join(ext, 'exefs', 'main'))
    assert bidraw[:20].hex().upper() == B.bid
    clean_img = bytes(img)
    rows = [r for _, rs in B.sections for r in rs]
    pimg = bytearray(img)
    for a, d in rows:
        pimg[a:a + len(d)] = d
    root = os.path.join(out, B.tid)
    man = {'game': game, 'title_id': B.tid, 'build_id': B.bid, 'blocks': blocks,
           'main': {'clean_sha1': sha1(clean_img), 'result_sha1': sha1(bytes(pimg)), 'rows': n},
           'sections': [{'title': TITLES[k], 'block': k, 'rows': len(r), 'bytes': sum(len(d) for _, d in r)} for k, r in B.sections],
           'exefs': {}, 'romfs': {},
           'chained': [{'target': t, 'over': o, 'block': b, 'changed_cells': c} for _, t, o, b, c in B.superset]}
    ex = os.path.join(root, 'exefs')
    os.makedirs(ex)
    pch = merged_pchtxt(B).encode()
    open(os.path.join(ex, 'is2l-unc.pchtxt'), 'wb').write(pch)
    man['exefs']['is2l-unc.pchtxt'] = {'sha1': sha1(pch), 'sha256': sha256(pch), 'size': len(pch)}
    for name, b in sorted(B.extra_exefs.items()):
        open(os.path.join(ex, name), 'wb').write(b)
        man['exefs'][name] = {'sha1': sha1(b), 'sha256': sha256(b), 'size': len(b)}
    os.makedirs(os.path.join(root, 'ips'))
    ip = ips32(rows)
    open(os.path.join(root, 'ips', f'{B.bid}.ips'), 'wb').write(ip)
    man['ips'] = {'name': f'{B.bid}.ips', 'sha1': sha1(ip), 'sha256': sha256(ip), 'size': len(ip)}
    rec = {}
    deltas = []
    pre = f'atmosphere/contents/{B.tid}/'
    for target in sorted(B.romfs):
        data = B.romfs[target]
        row = {'blocks': B.owner[target], 'result_sha1': sha1(data), 'result_sha256': sha256(data), 'result_size': len(data)}
        if target in B.new:
            rel = target
            open_path = os.path.join(root, rel)
            os.makedirs(os.path.dirname(open_path), exist_ok=True)
            open(open_path, 'wb').write(data)
            row['kind'] = 'file'
            rec[pre + target] = data
        else:
            src = B.retail(target)
            p = bps_make(src, data)
            rel = target + '.bps'
            open_path = os.path.join(root, rel)
            os.makedirs(os.path.dirname(open_path), exist_ok=True)
            open(open_path, 'wb').write(p)
            row.update(kind='bps', source_sha1=sha1(src), source_size=len(src), source_crc32='%08x' % zlib.crc32(src),
                       patch_sha1=sha1(p))
            rec[pre + 'is2l-delta/' + rel] = p
            deltas.append({'container': None, 'patch': 'is2l-delta/' + rel, 'result_sha1': sha1(data), 'result_sha256': sha256(data),
                           'source_crc32': '%08x' % zlib.crc32(src), 'source_sha1': sha1(src), 'source_size': len(src), 'target': target})
        row['path'] = rel
        man['romfs'][target] = row
    rec[pre + 'is2l-delta/deltas.json'] = (json.dumps({'schema': 2, 'deltas': deltas}, indent=1, sort_keys=True) + '\n').encode()
    if recipe_dir:
        os.makedirs(recipe_dir, exist_ok=True)
        zb = zip_bytes(rec)
        zn = f'is2l-{game}-1.3.1-{tag}.recipe.zip'
        open(os.path.join(recipe_dir, zn), 'wb').write(zb)
        man['recipe'] = {'name': zn, 'sha1': sha1(zb), 'sha256': sha256(zb), 'size': len(zb)}
    json.dump(man, open(os.path.join(root, 'MANIFEST.json'), 'w'), indent=1, sort_keys=True)
    open(os.path.join(root, 'MANIFEST.json'), 'a').write('\n')
    return man


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--extract', required=True)
    ap.add_argument('--work', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--recipes')
    ap.add_argument('--tag', default='unify-20261208')
    ap.add_argument('--game', action='append')
    ap.add_argument('blocks', nargs='+')
    a = ap.parse_args()
    sys.path.insert(0, os.path.join(a.work, 'tools', 'scripts'))
    for b in a.blocks:
        assert b in ALL_BLOCKS, b
    if os.path.exists(a.out):
        raise SystemExit('refusing an existing out folder')
    for g in a.game or list(GAMES):
        m = build(g, os.path.join(a.extract, g), a.blocks, a.out, a.recipes, a.tag)
        print(g, 'main', m['main'], 'romfs files', len(m['romfs']), 'recipe', m.get('recipe', {}).get('sha1'))


if __name__ == '__main__':
    main()
