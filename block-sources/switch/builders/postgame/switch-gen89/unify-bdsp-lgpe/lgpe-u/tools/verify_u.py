import sys, os, json, struct, subprocess, tempfile
H = os.path.dirname(os.path.abspath(__file__)); Q = os.path.dirname(H)
sys.path.insert(0, os.path.join(Q, 'src'))
import lgpe_blocks as B

def read_party(b):
    out = []
    for k in range(len(b) // 0x28):
        r = b[0x28 * k:0x28 * k + 0x28]
        lv, sp, form, item = struct.unpack_from('<HHHH', r, 0x16)
        out.append((sp, lv, item, struct.unpack_from('<HHHH', r, 0x20)))
    return out

def want(party, lv):
    return [(m['species']['id'], lv, (m['item'] or {}).get('id', 0), tuple(([x['id'] for x in m['moves']] + [0] * 4)[:4])) for m in party]

def main(root):
    bad = n = 0
    for game, tid in (('lgp', '010003F003A34000'), ('lge', '0100187003A36000')):
        rf = os.path.join(root, game, 'atmosphere', 'contents', tid, 'romfs', 'bin')
        G = {l['key']: l for l in json.load(open(os.path.join(B.GYMDATA, B.JSON[game], 'gym.json')))['leaders']}
        for key, ids in B.GYM_FIRST.items():
            for i in ids:
                n += 1
                d = open(os.path.join(rf, 'trainer', 'trainer_data', f'trainer_data_{i:03d}.bin'), 'rb').read()
                p = read_party(open(os.path.join(rf, 'trainer', 'trainer_poke', f'trainer_poke_{i:03d}.bin'), 'rb').read())
                if d[3] != 6 or p != want(G[key]['team'], B.GYM_LEVEL): bad += 1; print('gym', game, key, i)
        ls = B.leaders(game)
        for k, l in enumerate(ls):
            for won in range(9):
                t, j = B.round_slot(min(won, len(B.LADDER)))
                i = B.new_id(k, t, j); r = min(won, 5)
                n += 1
                p = read_party(open(os.path.join(rf, 'trainer', 'trainer_poke', f'trainer_poke_{i:03d}.bin'), 'rb').read())
                if p != want(l['teams'][r]['party'], B.LADDER[r]): bad += 1; print('ladder', game, l['key'], won)
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as w:
            subprocess.run([B.NXTOOL, 'gfpak-unpack', os.path.join(rf, 'archive', 'script_amx.gfpak'), w], check=True, capture_output=True)
            rnd = picks = 0
            for fn in sorted(os.listdir(w)):
                if not fn.endswith('.bin'): continue
                ins = B.disasm(os.path.join(w, fn))
                if any(op == 'OP_SYSREQ_N' and arg.startswith('CallTrainerBattleCore,') for a, op, arg, f in ins):
                    rnd += sum(1 for a, op, arg, f in ins if op == 'OP_SYSREQ_N' and arg.startswith('GetPublicRand,') and any(x[1] == 'OP_ADD_P_C' and B.TRAINER_BASE <= int(x[2]) for x in ins if 0 < x[0] - a <= 16))
                    picks += sum(1 for a, op, arg, f in ins if op == 'OP_CONST_PRI' and arg.isdigit() and B.TRAINER_BASE <= int(arg) < B.TRAINER_BASE + 13 * B.NT * B.N_TEAMS)
            n += 1
            if rnd or not picks: bad += 1
            print(game, 'rematch random picks left', rnd, 'fixed picks', picks)
    print('readback checks', n, 'errors', bad)
    return 1 if bad else 0

if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))
