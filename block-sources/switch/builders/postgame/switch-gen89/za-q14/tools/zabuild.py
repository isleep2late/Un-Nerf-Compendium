"""zabuild: is2l UNC blocks for Pokemon Legends: Z-A (lane R4, quant14). UNTESTED DRAFT.
  zabuild.py build <out> <BLOCK>...   one set (build_za.sh) into a NEW folder
  zabuild.py layers <out>             single add-ons, proofs over every subset, addons.json, caps-signatures.json, recipes
The growth core routine and the stub are the caps lane's (caps/tools/cave.py), placed in main's .text padding."""
import sys, os, json, hashlib, itertools, struct
HERE = os.path.dirname(os.path.abspath(__file__)); ZA = os.path.dirname(HERE); SG = os.path.dirname(ZA)
sys.path.insert(0, os.path.join(SG, 'caps', 'tools')); sys.path.insert(0, os.path.join(ZA, 'src'))
import nso, a64, apply as ipsapply, cave as C
import za_blocks as ZB
MAIN = os.path.join(SG, 'extract', 'za', 'exefs', 'main')
NAME = 'Legends: Z-A'

def sha1(b): return hashlib.sha1(b).hexdigest()
_I = {}
def image():
    if not _I:
        img, segs, bid = nso.load(MAIN)
        _I['v'] = (bytes(img), segs, bid[:0x14].hex().upper() if bid[0x14:] == bytes(12) else bid.hex().upper())
    return _I['v']

def rows(block):
    img, segs, bid = image(); out = []
    if block == 'LEVEL255':
        text_end = segs[0][1]; cave = (text_end + 0xF) & ~0xF
        core = a64.asm(C.CORE)
        out.append({'addr': cave, 'asm': 'growth core routine (caps cave.CORE)', 'retail': img[cave:cave + len(core)].hex(), 'patched': core.hex()})
        p = (cave + len(core) + 0xF) & ~0xF
        st = C.stub(ZB.GROW_READ, 0, 8, 9, cave, p)
        out.append({'addr': p, 'asm': f'stub for {ZB.GROW_READ:#x}', 'retail': img[p:p + len(st)].hex(), 'patched': st.hex()})
        if p + len(st) > segs[1][0]: raise SystemExit('cave overflow')
        if any(img[cave:p + len(st)]): raise SystemExit('cave not zero')
        bc = a64.b(ZB.GROW_READ, p)
        out.append({'addr': ZB.GROW_READ, 'asm': f'b {p:#x}', 'retail': img[ZB.GROW_READ:ZB.GROW_READ + 4].hex(), 'patched': bc.hex()})
    for a, t in ZB.CODE[block]:
        code = a64.ins(a, t)
        out.append({'addr': a, 'asm': t, 'retail': img[a:a + len(code)].hex(), 'patched': code.hex()})
    return out, bid


def pchtxt(bid, rws):
    s = f'@nsobid-{bid}\n@flag offset_shift 0x100\n\n@enabled\n'
    for r in rws: s += f'{r["addr"]:08X} {r["patched"].upper()}\n'
    return (s + '@stop\n').encode()

def ips(rws): return ipsapply.ips32([dict(r, addr=hex(r['addr'])) for r in rws])

def files(block):
    rws, bid = rows(block); f = ZB.EXEFS_FOLDER[block]
    return {f'atmosphere/exefs_patches/{f}/{bid}.ips': ips(rws),
            f'emulator/{ZB.TITLE_ID}/{f}/exefs/{bid}.pchtxt': pchtxt(bid, rws)}

def tree(S):
    T = {}
    for b in S: T.update(files(b))
    return T

def tree_sha1(T): return sha1(''.join(f'{sha1(T[p])}  {p}\n' for p in sorted(T)).encode())

def patched(T):
    img = bytearray(image()[0]); owner = {}
    for p in sorted(T):
        if not p.endswith('.ips'): continue
        d = T[p]; q = 5
        while d[q:q + 4] != b'EEOF':
            off, n = struct.unpack_from('>IH', d, q); q += 6
            for k in range(n):
                o = off - 0x100 + k
                if o in owner and owner[o] != d[q + k]: raise SystemExit(f'overlap at {o:#x}')
                owner[o] = d[q + k]
            img[off - 0x100:off - 0x100 + n] = d[q:q + n]; q += n
    return bytes(img)

def write(root, T):
    for p, d in T.items():
        q = os.path.join(root, p); os.makedirs(os.path.dirname(q), exist_ok=True); open(q, 'wb').write(d)

def sha1sums(root):
    with open(os.path.join(root, 'SHA1SUMS'), 'w') as f:
        for r, _, fs in sorted(os.walk(root)):
            for fn in sorted(fs):
                if fn == 'SHA1SUMS' and r == root: continue
                p = os.path.join(r, fn); f.write(f'{sha1(open(p, "rb").read())}  {os.path.relpath(p, root)}\n')
    return sha1(open(os.path.join(root, 'SHA1SUMS'), 'rb').read())

def gate_rows(img, rws):
    for r in rws:
        a = r['addr']
        if img[a:a + len(r['retail']) // 2].hex() != r['retail']: raise SystemExit(f'retail bytes {a:#x}')

def cmd_build(out, blocks):
    if os.path.exists(out): raise SystemExit('refusing existing folder ' + out)
    S = [b for b in ZB.ORDER if b in blocks]
    T = tree(S); write(out, T)
    img = image()[0]
    for b in S: gate_rows(img, rows(b)[0])
    g = {'game': NAME, 'title_id': ZB.TITLE_ID, 'main_build_id': image()[2], 'blocks': S, 'tree_sha1': tree_sha1(T),
         'clean_main_sha1': sha1(img), 'patched_main_sha1': sha1(patched(T)), 'files': {p: sha1(d) for p, d in sorted(T.items())}}
    json.dump(g, open(os.path.join(out, 'gate.json'), 'w'), indent=1)
    print(json.dumps({k: g[k] for k in ('blocks', 'tree_sha1', 'patched_main_sha1')})); sha1sums(out)

def cmd_layers(out):
    if os.path.exists(out): raise SystemExit('refusing existing folder ' + out)
    img, segs, bid = image()
    for b in ZB.ORDER:
        rws, _ = rows(b); gate_rows(img, rws)
        d = os.path.join(out, 'recipes', 'za'); os.makedirs(d, exist_ok=True)
        json.dump({'game': NAME, 'revision': ZB.REV, 'build_id': bid, 'block': b, 'rows': [dict(r, addr=hex(r['addr'])) for r in rws]},
                  open(os.path.join(d, f'{b}.json'), 'w'), indent=1)
        open(os.path.join(d, f'{b}.pchtxt'), 'wb').write(pchtxt(bid, rws))
    adir = os.path.join(out, 'layers', 'za'); addons = []; sigs = []
    for b in ZB.ORDER:
        T = files(b); dd = os.path.join(adir, b); write(dd, T); s = sha1sums(dd)
        addons.append({'block': b, 'kind': 'single add-on', 'folder': f'layers/za/{b}', 'files': sorted(T), 'sha1': s,
                       'sha1_note': 'SHA-1 of the folder SHA1SUMS file', 'requires': ZB.REQUIRES.get(b, []), 'conflicts': [], 'conflicts_note': ''})
        for r in rows(b)[0]:
            sigs.append({'game': NAME, 'revision': f'{ZB.REV} (title {ZB.TITLE_ID}, main build id {bid})', 'block': b,
                         'where': f'exefs main NSO, decompressed image offset; IPS32 offset = offset + 0x100; running memory = main module base + offset ({r["asm"]})',
                         'offset': '0x%X' % r['addr'], 'retail_hex': r['retail'], 'patched_hex': r['patched']})
    proofs = []
    for n in range(1, len(ZB.ORDER) + 1):
        for S in itertools.combinations(ZB.ORDER, n):
            OT = {}
            for b in S: OT.update(read_tree(os.path.join(adir, b)))
            ST = tree(S)
            ok = {p: sha1(d) for p, d in OT.items()} == {p: sha1(d) for p, d in ST.items()}
            rr = sum((rows(b)[0] for b in S), [])
            via = bytes(ipsapply.apply(img, [dict(r, addr=hex(r['addr'])) for r in rr], check=True))
            pm = patched(ST)
            if not ok or via != pm: raise SystemExit(f'proof failed {S}')
            proofs.append({'set': list(S), 'layered_tree_sha1': tree_sha1(OT), 'source_tree_sha1': tree_sha1(ST), 'patched_main_sha1': sha1(pm),
                           'rows_applied_equal_ips': True, 'match': True})
    ST = tree(ZB.ORDER); write(os.path.join(out, 'all-blocks-recipe', 'za'), ST)
    meta = {'game': NAME, 'title_id': ZB.TITLE_ID, 'revision': ZB.REV, 'main_build_id': bid, 'base_build': 'retail (no Compendium base patch for this game)',
            'clean_main_sha1': sha1(img), 'all_blocks_build': 'all-blocks-recipe/za', 'addons': addons, 'proofs': proofs,
            'install_note': 'Atmosphere: copy atmosphere/ to the SD root. Emulators: the emulator/<title id>/<folder> as a mod folder. 1.0.0 and 1.0.1 share this main, so the patch loads on both.'}
    json.dump(meta, open(os.path.join(adir, 'addons.json'), 'w'), indent=1)
    json.dump(sigs, open(os.path.join(out, 'caps-signatures.json'), 'w'), indent=1)
    print(json.dumps({'proofs': len(proofs), 'rows': {b: len(rows(b)[0]) for b in ZB.ORDER}, 'sigs': len(sigs)}))
    print('SHA1SUMS', sha1sums(out))

def read_tree(d):
    T = {}
    for r, _, fs in os.walk(d):
        for f in fs:
            p = os.path.join(r, f); rel = os.path.relpath(p, d)
            if rel != 'SHA1SUMS': T[rel] = open(p, 'rb').read()
    return T

if __name__ == '__main__':
    c = sys.argv[1]
    if c == 'build': cmd_build(sys.argv[2], sys.argv[3:])
    elif c == 'layers': cmd_layers(sys.argv[2])
