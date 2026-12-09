import sys, os, json
H = os.path.dirname(os.path.abspath(__file__)); Q = os.path.dirname(H)
sys.path.insert(0, os.path.join(Q, '..', 'caps', 'tools')); sys.path.insert(0, os.path.join(Q, 'src')); sys.path.insert(0, H)
import a64, reloc
import l255build as L
import lgpe_evtotal as S
def build(g, src):
    img, segs, bid = L.image(g); ts = segs[0][1]
    if src is None:
        mapa = lambda a: a
    else:
        simg, ssegs, _ = L.image(src)
        def mapa(a):
            r = reloc.find(simg, ssegs[0][1], img, ts, a)
            if not isinstance(r, int): raise SystemExit(f'{g}: no unique match for {src} {a:#x}: {r}')
            return r
    rows = []
    for a, retail, t in S.EVTOTAL:
        na = mapa(a); t = t.format(m=hex(S.AV_MAX))
        assert bytes(img[na:na + 4]).hex() == retail, (g, hex(na), bytes(img[na:na + 4]).hex(), retail)
        code = a64.ins(na, t)
        rows.append({'addr': hex(na), 'asm': t, 'retail': retail, 'patched': code.hex()})
    return bid, rows
if __name__ == '__main__':
    out = os.path.join(Q, 'recipes')
    for g, src in (('lgp', None), ('lge', 'lgp')):
        bid, rows = build(g, src)
        d = os.path.join(out, g); os.makedirs(d, exist_ok=True)
        json.dump({'game': L.GAMES[g]['name'], 'build_id': bid, 'block': 'EVTOTAL', 'rows': rows}, open(os.path.join(d, 'EVTOTAL.json'), 'w'), indent=1)
        with open(os.path.join(d, 'EVTOTAL.pchtxt'), 'w') as f:
            f.write(f'@nsobid-{bid}\n@flag offset_shift 0x100\n\n@enabled\n')
            for r in rows: f.write(f'{int(r["addr"],16):08X} {r["patched"].upper()}\n')
            f.write('@stop\n')
        print(g, bid, len(rows), 'rows', [r['addr'] for r in rows])
