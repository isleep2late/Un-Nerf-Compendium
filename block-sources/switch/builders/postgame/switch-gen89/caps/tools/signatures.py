import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from games import GAMES
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out = []
for game, meta in GAMES.items():
    for blk in ('LEVEL255', 'EVTOTAL'):
        p = os.path.join(ROOT, 'recipes', game, f'{blk}.json')
        if not os.path.exists(p): continue
        j = json.load(open(p))
        for r in j['rows']:
            a = int(r['addr'], 16)
            out.append({'game': meta['name'], 'revision': f"{meta['ver']} (title {meta['tid']}, main build id {j['build_id']})", 'block': blk,
                        'where': f"exefs main NSO, decompressed image offset; IPS32 offset = offset + 0x100; running memory = main module base + offset ({r['asm']})",
                        'offset': f'0x{a:X}', 'retail_hex': r['retail'], 'patched_hex': r['patched']})
json.dump(out, open(os.path.join(ROOT, 'caps-signatures.json'), 'w'), indent=1)
from collections import Counter
print(len(out), Counter((o['game'], o['block']) for o in out))
