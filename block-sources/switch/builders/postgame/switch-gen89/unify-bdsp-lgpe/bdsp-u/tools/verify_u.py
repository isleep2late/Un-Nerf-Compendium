import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import q14build as Q
BB = Q.BB
import evpatch
import UnityPy

def masterdatas(path):
    env = UnityPy.load(path)
    for o in env.objects:
        if o.type.name == 'MonoBehaviour' and o.read().name == 'TrainerTable':
            return o.read_typetree()

def party_of(pr):
    return [(pr['P%d' % k]['MonsNo'] if False else pr['P%dMonsNo' % k], pr['P%dLevel' % k], pr['P%dTokusei' % k],
             tuple(pr['P%dWaza%d' % (k, w)] for w in range(1, 5)), pr['P%dItem' % k]) for k in range(1, 7)]

def want(party, lv):
    return [(m['species']['id'], lv, m['ability']['id'], tuple(([x['id'] for x in m['moves']] + [0] * 4)[:4]),
             m['item']['id'] if m.get('item') else 0) for m in party]

def main(out):
    en = Q.trainer_enum(); bad = 0; n = 0
    for game in Q.GAMES:
        root = os.path.join(out, game, 'atmosphere', 'contents', Q.GAMES[game]['tid'], 'romfs')
        t = masterdatas(os.path.join(root, BB.RF['masterdatas']))
        TP = t['TrainerPoke']
        print(game, 'TrainerPoke rows', len(TP), TP[-1]['ID'])
        G = {L['key']: L for L in Q.gym(game)['leaders']}
        lad = {L['key']: L for L in Q.teams(game)[0]['leaders']}
        for key, labs in BB.GYM_FIRST.items():
            for lab in labs:
                n += 1
                if party_of(TP[en[lab]]) != want(G[key]['team'], BB.GYM_LEVEL): bad += 1; print('gym mismatch', game, key)
        lv = Q.tiers(True)
        for i, (key, scr, labels, tm) in enumerate(BB.LEADERS):
            for won in range(0, 9):
                c = min(won, 6)
                row = Q.rematch_ids(i, 0, 0) + (1 if c == 1 else 0) + BB.TEAMS_PER_LEADER * sum(1 for x in (2, 3, 4, 5) if c >= x)
                r = min(won, 5)
                n += 1
                if party_of(TP[row]) != want(lad[key]['teams'][r]['party'], BB.LADDER[r]): bad += 1; print('ladder mismatch', game, key, won)
        b = evpatch.Bundle(os.path.join(root, BB.RF['ev_script']))
        for i, (key, scr, labels, tm) in enumerate(BB.LEADERS):
            L = b.script(scr).listing(f'is2l_rm_pick_{key}')
            n += 1
            if any('_GET_RND' in x for x in L) or not L[0].startswith('_LDVAL(@SCWK_TEMP3'): bad += 1; print('pick', game, key, L)
        print(game, 'pick listing', b.script(BB.LEADERS[0][1]).listing('is2l_rm_pick_' + BB.LEADERS[0][0]))
    print('readback checks', n, 'errors', bad)
    return 1 if bad else 0

if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))
