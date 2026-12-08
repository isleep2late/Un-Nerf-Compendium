# addons.json per game/variant + caps-signatures.json rows for the Let's Go blocks. UNTESTED DRAFT (is2l quant8 R8d).
import sys, os, json, hashlib
H = os.path.dirname(os.path.abspath(__file__)); Q = os.path.dirname(H)
sys.path.insert(0, H); import l255build
OUT = os.path.join(Q, sys.argv[1]); EXT = os.path.join(Q, '..', 'extract')
HACKNAME = 'Pokemon Lets Go Polished Pikachu + Enhanced Eevee (LayeredFS mod, Nov 2018) [Un-Nerf]'
def sha1(b): return hashlib.sha1(b).hexdigest()
rows = []
for g, meta in l255build.GAMES.items():
    j = json.load(open(os.path.join(Q, 'recipes', g, 'LEVEL255.json')))
    for r in j['rows']:
        rows.append({'game': meta['name'], 'revision': f"{meta['ver']} (title {meta['tid']}, main build id {j['build_id']})", 'block': 'LEVEL255',
                     'where': f"exefs main NSO, decompressed image offset; IPS32 offset = offset + 0x100; running memory = main module base + offset ({r['asm']})",
                     'offset': '0x%X' % int(r['addr'], 16), 'retail_hex': r['retail'], 'patched_hex': r['patched']})
for variant in ('retail', 'hack'):
    V = os.path.join(OUT, variant); gate = json.load(open(os.path.join(V, 'gate.json')))
    for g, meta in l255build.GAMES.items():
        gg = gate['games'][g]; ldir = os.path.join(V, 'layers', g)
        names = sorted(os.listdir(ldir), key=lambda n: (n.startswith('COMBINED'), n))
        combos = [n[len('COMBINED-'):] for n in names if n.startswith('COMBINED-')]
        addons = []
        for n in names:
            files = [l.split('  ', 1)[1].strip() for l in open(os.path.join(ldir, n, 'SHA1SUMS'))]
            blk = n[len('COMBINED-'):] if n.startswith('COMBINED-') else n
            addons.append({'block': blk, 'kind': 'combined layer' if n.startswith('COMBINED-') else 'single add-on',
                'folder': f'{variant}/layers/{g}/{n}', 'files': files, 'sha1': sha1(open(os.path.join(ldir, n, 'SHA1SUMS'), 'rb').read()),
                'sha1_note': 'SHA-1 of the folder SHA1SUMS file',
                'requires': ['LEVEL255'] if False else [],
                'conflicts': [c for c in combos if blk in c.split('+') and c != blk] if not n.startswith('COMBINED-') else [],
                'conflicts_note': 'a listed set shares bytes with this add-on; when all of them are on, also install COMBINED-<set>' if not n.startswith('COMBINED-') else 'install when every block of the set is on, after the single add-ons'})
            if variant == 'retail' or n.startswith('COMBINED-') or blk != 'LEVEL255':
                pass
            for f in files:
                if not f.startswith('atmosphere/contents/'): continue
                rel = f.split('/romfs/', 1)[1]
                keep = rel.endswith('.gfpak') or rel.endswith('trainer_id_hash_table.tbl') or rel in ('bin/message/English/common/trname.dat', 'bin/message/English/common/trname.tbl') \
                    or (rel.startswith('bin/trainer/trainer_data/') or rel.startswith('bin/trainer/trainer_poke/')) and (rel.endswith('_602.bin') or rel.endswith('_610.bin'))
                if not keep: continue
                new = open(os.path.join(ldir, n, f), 'rb').read()
                rp = os.path.join(EXT, g, 'romfs', rel); old = open(rp, 'rb').read() if os.path.exists(rp) else b''
                off = next((i for i in range(min(len(old), len(new))) if old[i] != new[i]), min(len(old), len(new)))
                rows.append({'game': meta['name'], 'revision': f"{meta['ver']} (title {meta['tid']}, romfs LayeredFS)" + ('' if variant == 'retail' else ', hack-lgpe-polished-enhanced'),
                    'block': blk if not n.startswith('COMBINED-') else 'COMBINED-' + blk,
                    'where': f"romfs file {rel} (file offset; retail_hex empty = file absent in retail); full file SHA-1 {sha1(new)}",
                    'offset': '0x%X' % off, 'retail_hex': old[off:off+16].hex(), 'patched_hex': new[off:off+16].hex()})
        doc = {'game': meta['name'], 'title_id': meta['tid'], 'revision': meta['ver'], 'main_build_id': gg['build_id'],
               'variant': variant if variant == 'retail' else 'hack: ' + HACKNAME,
               'base_build': gg['base'], 'base_build_sha1': gg['base_tree_sha1'], 'base_build_sha1_note': 'tree SHA-1 (sorted "sha1  path" lines) of the hack folder atmosphere/contents/<tid>; null = retail game, nothing installed',
               'all_blocks_build': f'{variant}/all-blocks/{g}', 'not_applicable': {'EVTOTAL': "Let's Go has Awakening Values (max 200 each, no total), not EVs",
               'FACILITY255': 'no battle facility in Let\'s Go', 'FACILITYHACKMONS': 'no battle facility in Let\'s Go'},
               'addons': addons, 'proofs': gg['proofs'], 'real_copies': gg['real_copies']}
        d = os.path.join(V, 'layers', 'addons', g); os.makedirs(d, exist_ok=True)
        json.dump(doc, open(os.path.join(d, 'addons.json'), 'w'), indent=1)
# dedupe rows (retail and hack share most files)
seen = set(); out = []
for r in rows:
    k = json.dumps(r, sort_keys=True)
    if k not in seen: seen.add(k); out.append(r)
json.dump(out, open(os.path.join(OUT, 'caps-signatures.json'), 'w'), indent=1)
from collections import Counter
print(len(out), Counter((r['game'], r['block']) for r in out))
