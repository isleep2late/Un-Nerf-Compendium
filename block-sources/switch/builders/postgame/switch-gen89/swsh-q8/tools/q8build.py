# Round 8 Sword/Shield build driver: the round 7 builder (q7blocks/tools, unchanged, imported read-only) with the
# round 8 FACILITY255 / FACILITYHACKMONS parts installed from ../src/swsh_q8_blocks.py.
# usage: q8build.py recipe <out> <BLOCK>... | layers <out> | finalize <out>
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); Q8 = os.path.dirname(HERE); W = os.path.dirname(Q8)
sys.path.insert(0, os.path.join(Q8, 'src')); sys.path.insert(0, os.path.join(W, 'q7blocks', 'tools'))
os.environ['Q7_GAMES'] = 'sword,shield'
import swsh_q8_blocks; swsh_q8_blocks.install()
import q7build as B
import swsh_returns
B.ORDER.append('RETURNS')
_rf = B.romfs_files
def romfs_files(game, blocks):
    out = _rf(game, blocks)
    if 'RETURNS' in blocks and game in ('sword', 'shield'):
        out.update(swsh_returns.returns_files(game)[0])
    return out
B.romfs_files = romfs_files
cmd, out = sys.argv[1], sys.argv[2]
if cmd == 'recipe':
    B.main(out, sys.argv[3:])
elif cmd == 'layers':
    import q7addons
    for g in ('sword', 'shield'):
        q7addons.APPLIES[g] = q7addons.APPLIES[g] + ['RETURNS']
        q7addons.PAIRS[g] = q7addons.PAIRS[g] + [('REMATCH', 'RETURNS')]
    q7addons.main(out)
elif cmd == 'finalize':
    sys.argv = [sys.argv[0], out]
    import json
    D6 = os.path.join(W, 'q7blocks', 'out-20261202-q7', 'caps-signatures.json')
    import q7finalize  # writes <out>/layers/addons/<game>/addons.json and <out>/caps-signatures.json (round 6 rows + Sword/Shield new rows)
    mine = json.load(open(os.path.join(out, 'caps-signatures.json')))
    caps6 = json.load(open(os.path.join(W, 'caps', 'caps-signatures.json')))
    new = mine[len(caps6):]
    import hashlib
    from games import GAMES
    for game in ('sword', 'shield'):
        meta = GAMES[game]
        d = os.path.join(out, 'layers', 'addons', game, 'RETURNS')
        for p in sorted(B.tree(d)):
            if p == 'SHA1SUMS': continue
            rel = p.split('/romfs/', 1)[1]
            nb = open(os.path.join(d, p), 'rb').read()
            src = swsh_returns.source(game, os.path.basename(rel)[:-4]); ob = open(src, 'rb').read()
            off = next((i for i in range(min(len(ob), len(nb))) if ob[i] != nb[i]), min(len(ob), len(nb)))
            new.append({'game': meta['name'], 'revision': f"{meta['ver']} (title {meta['tid']}, romfs LayeredFS)", 'block': 'RETURNS',
                        'where': f"romfs file {rel} (file offset; retail_hex = base b3 file when b3 has it, else retail); full file SHA-1 {hashlib.sha1(nb).hexdigest()}",
                        'offset': f'0x{off:X}', 'retail_hex': ob[off:off + 16].hex(), 'patched_hex': nb[off:off + 16].hex()})
    d6 = json.load(open(D6))
    keep = [r for r in d6 if not (r['game'] in ('Sword', 'Shield') and r['block'] in ('REMATCH', 'FACILITY255', 'FACILITYHACKMONS'))]
    json.dump(keep + new, open(os.path.join(out, 'caps-signatures.json'), 'w'), indent=1)
    print('caps-signatures:', len(d6), 'round 7 rows -', len(d6) - len(keep), 'Sword/Shield round 7 block rows +', len(new), '=', len(keep) + len(new))
