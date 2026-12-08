# Build LEVEL255 recipe rows for lgp/lge. UNTESTED DRAFT (is2l quant8 R8d).
import sys, os, re, json, importlib, hashlib
H = os.path.dirname(os.path.abspath(__file__)); Q = os.path.dirname(H)
sys.path.insert(0, os.path.join(Q, '..', 'caps', 'tools')); sys.path.insert(0, os.path.join(Q, 'src'))
import nso, a64, reloc, cave
import lgpe_level255 as S
EXT = os.path.join(Q, '..', 'extract')
GAMES = {'lgp': {'tid': '010003F003A34000', 'name': "Let's Go Pikachu", 'ver': '1.0.2'},
         'lge': {'tid': '0100187003A36000', 'name': "Let's Go Eevee", 'ver': '1.0.2'}}
def image(g):
    img, segs, bid = nso.load(os.path.join(EXT, g, 'exefs', 'main'))
    return img, segs, bid[:0x14].hex().upper() if bid[0x14:] == bytes(12) else bid.hex().upper()
def getlevel_sites(img, ts, gl):
    import capstone
    md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM)
    import numpy as np
    w = np.frombuffer(bytes(img[:ts - ts % 4]), dtype='<u4').astype(np.int64)
    idx = np.arange(len(w)); bl = (w & 0xFC000000) == 0x94000000
    imm = w & 0x3FFFFFF; imm = np.where(imm & 0x2000000, imm - 0x4000000, imm)
    out = []
    for i in np.nonzero(bl & ((idx + imm) == gl // 4))[0]:
        for k in range(1, 4):
            a = int(i + k) * 4
            ins = next(md.disasm(bytes(img[a:a+4]), a))
            m = re.fullmatch(r'(w\d+), #0x(6[34])', ins.op_str)
            if ins.mnemonic == 'cmp' and m:
                out.append((a, f'cmp {m.group(1)}, #0x{"ff" if m.group(2)=="64" else "fe"}')); break
    return out
def build(g, src=None):
    img, segs, bid = image(g); ts = segs[0][1]
    if src is None:
        mapa = lambda a: a; gl = S.GETLEVEL
    else:
        simg, ssegs, _ = image(src)
        def mapa(a):
            r = reloc.find(simg, ssegs[0][1], img, ts, a)
            if not isinstance(r, int): raise SystemExit(f'{g}: no unique match for {src} {a:#x}: {r}')
            return r
        gl = mapa(S.GETLEVEL)
    cv = (ts + 0xF) & ~0xF
    rows = []
    items = list(S.LEVEL255) if src is None else [(mapa(a), t) for a, t in S.LEVEL255]
    items += getlevel_sites(img, ts, gl)
    for na, t in items:
        t = t.replace('@CAVE', '@' + hex(cv))
        if '@HERE+' in t: t = t.split('@HERE+')[0] + '@' + hex(na + int(t.split('@HERE+')[1], 0))
        code = a64.ins(na, t)
        rows.append({'addr': hex(na), 'asm': t, 'retail': bytes(img[na:na+4]).hex(), 'patched': code.hex()})
    code = a64.asm(cave.GROW_CAVE.format(curve_off=S.GROW_CURVE_OFF))
    assert cv + len(code) <= segs[1][0] and not any(img[cv:cv+len(code)]), 'cave not free'
    rows.append({'addr': hex(cv), 'asm': 'growth formula routine (levels 101-255)', 'retail': bytes(img[cv:cv+len(code)]).hex(), 'patched': code.hex()})
    seen = set()
    for r in rows:
        assert r['addr'] not in seen; seen.add(r['addr'])
        assert r['retail'] != r['patched'] or r['addr'] == hex(cv)
    return bid, rows
if __name__ == '__main__':
    out = os.path.join(Q, 'recipes')
    res = {}
    for g, src in (('lgp', None), ('lge', 'lgp')):
        bid, rows = build(g, src)
        d = os.path.join(out, g); os.makedirs(d, exist_ok=True)
        json.dump({'game': GAMES[g]['name'], 'build_id': bid, 'block': 'LEVEL255', 'rows': rows}, open(os.path.join(d, 'LEVEL255.json'), 'w'), indent=1)
        with open(os.path.join(d, 'LEVEL255.pchtxt'), 'w') as f:
            f.write(f'@nsobid-{bid}\n@flag offset_shift 0x100\n\n@enabled\n')
            for r in rows: f.write(f'{int(r["addr"],16):08X} {r["patched"].upper()}\n')
            f.write('@stop\n')
        print(g, bid, len(rows), 'rows')
