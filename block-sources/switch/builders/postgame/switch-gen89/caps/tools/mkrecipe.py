import sys, os, json, hashlib, importlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nso, a64, reloc
from games import GAMES
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXT = os.path.join(os.path.dirname(ROOT), 'extract')
def image(game):
    img, segs, bid = nso.load(os.path.join(EXT, game, 'exefs', 'main'))
    return img, segs, bid[:0x14].hex().upper() if bid[0x14:] == bytes(12) else bid.hex().upper()
def resolve(spec, game, img, segs):
    ts = segs[0][1]
    if spec.get('base') and spec['base'] != game:
        bimg, bsegs, _ = image(spec['base'])
        def mapa(a):
            r = reloc.find(bimg, bsegs[0][1], img, ts, a)
            if not isinstance(r, int): raise SystemExit(f'{game}: no unique match for {spec["base"]} {a:#x}: {r}')
            return r
    else:
        mapa = lambda a: a
    cave = (ts + 0xF) & ~0xF
    out = {}
    core_addr = None
    for blk, items in spec['blocks'].items():
        if blk == 'LEVEL255' and spec.get('core'):
            import cave as C
            core = a64.asm(C.CORE)
            core_addr = cave
            rows0 = [{'addr': cave, 'asm': 'growth core routine', 'retail': bytes(img[cave:cave+len(core)]).hex(), 'patched': core.hex()}]
            p = (cave + len(core) + 0xF) & ~0xF
            for (site, d, r, l) in spec['core']:
                na = mapa(site)
                sc = C.stub(na, d, r, l, core_addr, p)
                rows0.append({'addr': p, 'asm': f'stub for {na:#x}', 'retail': bytes(img[p:p+len(sc)]).hex(), 'patched': sc.hex()})
                bc = a64.b(na, p)
                rows0.append({'addr': na, 'asm': f'b {p:#x}', 'retail': bytes(img[na:na+4]).hex(), 'patched': bc.hex()})
                p += len(sc)
            if p > segs[1][0]: raise SystemExit(f'{game}: cave overflow {p:#x} > {segs[1][0]:#x}')
            if spec.get('tailcalls'):
                for (site, pre) in spec['tailcalls']:
                    na = mapa(site)
                    code = a64.asm(pre)
                    tail = a64.b(na + len(code), core_addr)
                    allc = code + tail
                    rows0.append({'addr': na, 'asm': 'tail call into growth core', 'retail': bytes(img[na:na+len(allc)]).hex(), 'patched': allc.hex()})
        else:
            rows0 = []
        rows = rows0
        for a, text in items:
            if a == 'CAVE':
                code = a64.asm(text)
                if cave + len(code) > segs[1][0]: raise SystemExit(f'{game}: cave too large')
                rows.append({'addr': cave, 'asm': 'growth formula routine', 'retail': bytes(img[cave:cave+len(code)]).hex(), 'patched': code.hex()})
                continue
            na = mapa(a)
            t = text.replace('@CAVE', '@' + hex(cave))
            if '@HERE+' in t:
                t = t.split('@HERE+')[0] + '@' + hex(na + int(t.split('@HERE+')[1], 0))
            if '@JUMP' in t:
                tgt = mapa(spec['jumps'][t.split('@JUMP')[1].split()[0]])
                t = t.split('@JUMP')[0] + '@' + hex(tgt)
            code = a64.ins(na, t)
            rows.append({'addr': na, 'asm': t, 'retail': bytes(img[na:na+len(code)]).hex(), 'patched': code.hex()})
        out[blk] = rows
    return out
def write(game, blocks, bid, recdir):
    os.makedirs(recdir, exist_ok=True)
    for blk, rows in blocks.items():
        json.dump({'game': game, 'build_id': bid, 'block': blk, 'rows': [dict(r, addr=hex(r['addr'])) for r in rows]}, open(os.path.join(recdir, f'{blk}.json'), 'w'), indent=1)
        with open(os.path.join(recdir, f'{blk}.pchtxt'), 'w') as f:
            f.write(f'@nsobid-{bid}\n@flag offset_shift 0x100\n\n@enabled\n')
            for r in rows:
                f.write(f'{r["addr"]:08X} {r["patched"].upper()}\n')
            f.write('@stop\n')
if __name__ == '__main__':
    game, specname = sys.argv[1], sys.argv[2]
    spec = importlib.import_module(specname).spec(game)
    img, segs, bid = image(game)
    blocks = resolve(spec, game, img, segs)
    write(game, blocks, bid, os.path.join(ROOT, 'recipes', game))
    for blk, rows in blocks.items():
        print(game, blk, len(rows), 'rows', bid)
