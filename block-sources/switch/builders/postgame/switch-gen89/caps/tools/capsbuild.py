import sys, os, json, hashlib, shutil, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mkrecipe, apply
from games import GAMES, BLOCK_FOLDER
PKG = os.path.join(os.path.dirname(mkrecipe.ROOT), 'package', 'b3-20261202')
PKGDIR = {'sword': 'sword', 'shield': 'shield', 'pla': 'legends-arceus', 'scarlet': 'scarlet', 'violet': 'violet'}
def sha1(b): return hashlib.sha1(b).hexdigest()
def main(out, blocks):
    if os.path.exists(out): raise SystemExit(f'refusing existing folder {out}')
    os.makedirs(out)
    gate = []
    for game, meta in GAMES.items():
        gdir = os.path.join(out, PKGDIR[game])
        subprocess.run(['cp', '-al', os.path.join(PKG, PKGDIR[game]), gdir], check=True)
        img, segs, bid = mkrecipe.image(game)
        recdir = os.path.join(mkrecipe.ROOT, 'recipes', game)
        have = [b for b in blocks if os.path.exists(os.path.join(recdir, f'{b}.json'))]
        patched = bytearray(img)
        for b in have:
            rws = json.load(open(os.path.join(recdir, f'{b}.json')))['rows']
            ips = apply.ips32(rws)
            d = os.path.join(gdir, 'atmosphere', 'exefs_patches', BLOCK_FOLDER[b]); os.makedirs(d)
            open(os.path.join(d, f'{bid}.ips'), 'wb').write(ips)
            e = os.path.join(gdir, 'emulator', meta['tid'], BLOCK_FOLDER[b], 'exefs'); os.makedirs(e)
            shutil.copyfile(os.path.join(recdir, f'{b}.pchtxt'), os.path.join(e, f'{bid}.pchtxt'))
            apply.apply(patched, rws, check=True)
            patched = apply.apply_ips32(patched, ips)
        via_rows = apply.apply(img, sum((json.load(open(os.path.join(recdir, f'{b}.json')))['rows'] for b in have), []), check=True)
        assert bytes(via_rows) == bytes(patched)
        gate.append({'game': game, 'build_id': bid, 'blocks': have, 'retail_image_sha1': sha1(bytes(img)), 'patched_image_sha1': sha1(bytes(patched)), 'changed_bytes': sum(1 for a, b in zip(img, patched) if a != b) if have else 0})
    json.dump(gate, open(os.path.join(out, 'gate.json'), 'w'), indent=1)
    with open(os.path.join(out, 'SHA1SUMS'), 'w') as f:
        for root, _, files in sorted(os.walk(out)):
            for fn in sorted(files):
                if fn == 'SHA1SUMS': continue
                p = os.path.join(root, fn)
                f.write(f'{sha1(open(p, "rb").read())}  {os.path.relpath(p, out)}\n')
    for g in gate: print(g['game'], g['blocks'], g['patched_image_sha1'], g['changed_bytes'])
if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2:])
