import os, sys, json, hashlib
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import q7build as B
from games import GAMES
OUT = sys.argv[1]
GEN_MODE = os.environ.get('IS2L_GEN_MODE', 'POOL')
def TS(game, block):
    # which team source a row belongs to (REMATCH / FACILITYHACKMONS only); LA's RomFS build is POOL in both variants
    if block not in ('REMATCH', 'FACILITYHACKMONS') and not (block.startswith('COMBINED-') and ('REMATCH' in block or 'FACILITYHACKMONS' in block)): return None
    if GEN_MODE == 'NATIVE': return 'LIVE'
    return 'POOL' if game == 'pla' else GEN_MODE
def LIVEGEN(game, name):
    if GEN_MODE != 'NATIVE' or not TS(game, name): return None
    f = json.load(open(os.path.join(B.CORE, game, 'facts.json')))
    return {'route': 'native: exefs subsdk9 module (AArch64 livegen.c + the game table) entered from hooked BLs in main (lane Z2)',
            'subsdk9_sha1': f['subsdk9_sha1'], 'table': {'pla': 'legendsarceus', 'scarlet': 'scarlet', 'violet': 'violet'}[game] + '.lgt',
            'hooks': [{'name': h['name'], 'site': hex(h['site']) if isinstance(h['site'], int) else h['site']} for h in f['hooks']],
            'seed': f['rng'], 'generator': '/home/gyarados/AI/is2l-cloud/unc-gbjp/work/rematch/livegen-q14/livegen.c (R5 move-value cache; same teams)'}
L = os.path.join(OUT, 'layers')
proofs = json.load(open(os.path.join(L, 'proofs.json')))
mani = {g['key']: g for g in json.load(open(os.path.join(B.PKG, 'manifest.json')))['games']}
MK = {'sword': 'sword', 'shield': 'shield', 'pla': 'legends-arceus', 'scarlet': 'scarlet', 'violet': 'violet'}
def mkey(game):
    for k, v in mani.items():
        if v['title_id'] == GAMES[game]['tid']: return v
REQ = {'FACILITY255': ['LEVEL255']}
sig_rows = []
for game, rep in proofs.items():
    meta = GAMES[game]; m = mkey(game)
    gdir = os.path.join(L, 'addons', B.PKGDIR[game])
    img, segs, bid = B.image(game)
    addons = []
    for name in rep['singles'] + rep['combined']:
        d = os.path.join(gdir, name)
        files = sorted(p for p in B.tree(d) if p != 'SHA1SUMS')
        if name.startswith('COMBINED-'):
            blocks = name[9:].split('+')
            req = blocks; conf = []
            kind = 'combined layer: install after the single add-ons of ' + ', '.join(blocks) + ' (they share bytes)'
        else:
            blocks = [name]; req = REQ.get(name, []); kind = 'single add-on'
            conf = sorted({c[9:] for c in rep['combined'] if name in c[9:].split('+')} - {name})
        sums = open(os.path.join(d, 'SHA1SUMS')).read()
        addons.append({'block': name, 'kind': kind, 'folder': os.path.relpath(d, OUT), 'files': files,
                       'sha1': hashlib.sha1(sums.encode()).hexdigest(), 'sha1_note': 'SHA-1 of the folder SHA1SUMS file',
                       'requires': req, 'conflicts': conf,
                       'conflicts_note': 'a listed set shares bytes with this add-on; when all of them are on, also install COMBINED-<set>' if conf else ''})
        if TS(game, name): addons[-1]['team_source'] = TS(game, name)
        if LIVEGEN(game, name): addons[-1]['livegen'] = LIVEGEN(game, name)
        # signature rows for the three new blocks (single add-ons only)
        if name in ('REMATCH', 'FACILITY255', 'FACILITYHACKMONS'):
            for p in files:
                full = os.path.join(d, p)
                new = open(full, 'rb').read()
                if p.endswith('.ips') and '/is2l-unc-live' in p:
                    lr = B.live_rows(game, [name]) or {}
                    for r in lr.get(p.split('/')[2], []):
                        sig_rows.append({'game': meta['name'], 'revision': f"{meta['ver']} (title {meta['tid']}, main build id {bid})", 'block': name,
                                         'where': f"exefs main NSO, decompressed image offset; IPS32 offset = offset + 0x100 ({r['what']})",
                                         'offset': f"0x{int(r['addr'], 16):X}", 'retail_hex': r['retail'], 'patched_hex': r['patched'],
                                         'team_source': 'LIVE', 'livegen': p.split('/')[2]})
                    continue
                if p.endswith('/exefs/subsdk9') and p.startswith('atmosphere/'):
                    sig_rows.append({'game': meta['name'], 'revision': f"{meta['ver']} (title {meta['tid']}, exefs LayeredFS)", 'block': name,
                                     'where': f"exefs file subsdk9 (added module, absent in retail; text +8 = 'IS2LLIVE'); full file SHA-1 {hashlib.sha1(new).hexdigest()}",
                                     'offset': '0x108', 'retail_hex': '', 'patched_hex': new[0x108:0x110].hex(), 'team_source': 'LIVE', 'livegen': 'subsdk9'})
                    continue
                if p.endswith('.ips'):
                    rows = [r for r in B.exefs_rows(game, ['LEVEL255', name]).get(name, [])]
                    for r in rows:
                        a = int(r['addr'], 16)
                        sig_rows.append({'game': meta['name'], 'revision': f"{meta['ver']} (title {meta['tid']}, main build id {bid})", 'block': name,
                                         'where': f"exefs main NSO, decompressed image offset; IPS32 offset = offset + 0x100; running memory = main module base + offset ({r['asm']})",
                                         'offset': f'0x{a:X}', 'retail_hex': r['retail'], 'patched_hex': r['patched']})
                        if TS(game, name): sig_rows[-1]['team_source'] = TS(game, name)
                    continue
                if not p.startswith('atmosphere/contents/'): continue
                rel = p.split('/romfs/', 1)[1]
                base = os.path.join(B.PKG, B.PKGDIR[game], p)
                ret = os.path.join(B.W, 'extract', game, 'romfs', rel)
                old = open(base, 'rb').read() if os.path.exists(base) else (open(ret, 'rb').read() if os.path.exists(ret) else None)
                if old is None:
                    if '/trainer_data_' in p or '/trainer_poke_' in p:
                        if not p.endswith(('_437.bin',)): continue
                    off = 0; rh = ''; ph = new[:16].hex()
                else:
                    off = next((i for i in range(min(len(old), len(new))) if old[i] != new[i]), min(len(old), len(new)))
                    rh = old[off:off + 16].hex(); ph = new[off:off + 16].hex()
                sig_rows.append({'game': meta['name'], 'revision': f"{meta['ver']} (title {meta['tid']}, romfs LayeredFS)", 'block': name,
                                 'where': f"romfs file {rel} (file offset; retail_hex empty = file absent in retail and base b3); full file SHA-1 {hashlib.sha1(new).hexdigest()}",
                                 'offset': f'0x{off:X}', 'retail_hex': rh, 'patched_hex': ph})
                if TS(game, name): sig_rows[-1]['team_source'] = TS(game, name)
    allb = [b for b in B.ORDER if b in sum([p['set'].split('+') for p in rep['subset_proofs']], [])]
    j = {'game': meta['name'], 'title_id': meta['tid'], 'revision': meta['ver'], 'main_build_id': bid,
         'base_build': 'package/b3-20261202/' + B.PKGDIR[game], 'base_build_sha1': m['zip_sha1'], 'base_build_sha1_note': 'SHA-1 of ' + m['zip'],
         'all_blocks_build': os.path.join('all-blocks-recipe', B.PKGDIR[game]),
         'team_source': TS(game, 'REMATCH') or 'POOL',
         'team_source_note': ('LIVE (lane Z2, default): each team is generated on the fly at battle start by the AArch64 livegen in the added exefs module subsdk9 (seed: the game RNG). LA: the Reverie encounter record is rebuilt in the event-encounter map lookup. SV: the block Lua hook triggers the module through math.randomseed and the module rewrites the carrier TrData record in the loaded trdata_array.bin. POOL variant (baked teams): lane W6 out-20261202-w6-pool, unchanged.' if GEN_MODE == 'NATIVE' else 'POOL'),
         'addons': addons,
         'proofs': {'every_subset_virtual_overlay': [{k: p[k] for k in ('set', 'layers', 'match', 'any_order')} for p in rep['subset_proofs']],
                    'copies': rep['copy_proofs']}}
    json.dump(j, open(os.path.join(gdir, 'addons.json'), 'w'), indent=1)
caps = json.load(open(os.path.join(B.W, 'caps', 'caps-signatures.json')))
json.dump(caps + sig_rows, open(os.path.join(OUT, 'caps-signatures.json'), 'w'), indent=1)
from collections import Counter
print('signature rows', len(caps), '+', len(sig_rows), Counter((r['game'], r['block']) for r in sig_rows))
