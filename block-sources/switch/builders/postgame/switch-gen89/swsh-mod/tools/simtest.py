import importlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from swshamx import Amx, WORK, fnv1_32
import sim

KNOWN = json.load(open(os.path.join(WORK, 'swsh-amx', 'known_strings.json')))
BYHASH = {fnv1_32(s): s for s in KNOWN}
MSGS = {}
for line in open(os.path.join(WORK, 'swsh-mod', 'msgdump', 'en_all.tsv'), encoding='utf-8'):
    f = line.rstrip('\n').split('\t')
    if len(f) >= 4:
        MSGS[(f[0], int(f[1]))] = f[3]
NAMES = {}
for fn in os.listdir(os.path.join(WORK, 'swsh-mod', 'names')):
    if '_' in fn and fn.endswith('.tsv'):
        for l in open(os.path.join(WORK, 'swsh-mod', 'names', fn)):
            h, s, n, _ = l.rstrip('\n').split('\t')
            NAMES[int(s)] = n
GIFTS = {}


class World:
    def __init__(self, amx, flags=(), works=None, party=1, boxfull=False, answers=()):
        self.amx = amx
        self.flags = set(flags)
        self.works = dict(works or {})
        self.party = party
        self.boxfull = boxfull
        self.answers = list(answers)
        self.log = []
        self.loaded = None

    def __call__(self, name, a):
        if name == 'FlagGet':
            return 1 if a[0] in self.flags else 0
        if name == 'FlagSet':
            self.flags.add(a[0]); self.log.append('FlagSet ' + NAMES.get(a[0], str(a[0])))
            return 0
        if name == 'WorkGet':
            return self.works.get(a[0], 0)
        if name == 'WorkSet':
            self.works[a[0]] = a[1]; self.log.append('WorkSet %s=%d' % (NAMES.get(a[0], a[0]), a[1]))
            return 0
        if name == 'PokePartyGetCount':
            return self.party
        if name == 'PokeBoxIsFull':
            return 1 if self.boxfull else 0
        if name == 'ExtraMsgLoad':
            self.loaded = sim.strat(self.amx, a[0]); self.log.append('ExtraMsgLoad ' + self.loaded)
            return 0
        if name == 'ExtraMsgUnload':
            self.loaded = None
            return 0
        if name in ('ExtraMsgIsLoaded_', 'IsMsgWinEnd_'):
            return 1
        if name == 'MsgWin_':
            f = os.path.basename(self.loaded or '')[:-4]
            t = MSGS.get((f, a[2]))
            self.log.append('Msg [%s] %s' % (f, t[:60] if t else 'LABEL NOT IN LOADED FILE'))
            return 0
        if name == 'YesNoWin_':
            self.log.append('YesNo')
            return 0
        if name == 'TempWorkGet':
            assert a[0] == 12
            return 0 if (self.answers.pop(0) if self.answers else True) else 1
        if name == 'PokePartyAddMember':
            self.log.append('AddMember %d' % a[0])
            if self.party < 6:
                self.party += 1
            return 0
        if name == 'SoundPostEvent':
            self.log.append('Sound ' + sim.strat(self.amx, a[0]))
            return 0
        if name == 'PG_WordSetRegister':
            if a[0] == 3:
                self.log.append('WordSet species %d -> buf %d' % (a[2], a[1]))
            return 0
        return 0


def scenario(modname, title, **kw):
    mod = importlib.import_module(modname)
    amx = Amx(os.path.join(WORK, 'extract', 'sword', 'romfs', 'bin', 'script', 'amx', mod.SCRIPT + '.amx'))
    mod.apply(amx)
    amx.native_names = [BYHASH[h] for h in amx.natives]
    hook = [v for k, v in amx.labels.items() if k.endswith('_hook') or k.endswith('_mama')][0]
    orig = hook + 16 + amx.cell(hook + 24)
    w = World(amx, **kw)
    trace, _ = sim.run(amx, hook, w, {orig})
    print('--', modname, ':', title)
    for l in w.log:
        print('   ', l)
    return w


def main():
    K = lambda n: [k for k, v in NAMES.items() if v == n][0]
    first = K('SYS_WORK_FIRST_POKETYPE')
    scenario('p_starters', 'no Pokemon yet', party=0)
    scenario('p_starters', 'chose Scorbunny, says yes to both', works={first: 1}, answers=[True, True])
    scenario('p_starters', 'chose Grookey, no then yes', works={first: 0}, answers=[False, True])
    scenario('p_starters', 'chose Sobble, already took Grookey, party 6 and box full', works={first: 2}, flags=[K('FE_SYOKI_KUSA')], party=6, boxfull=True, answers=[True])
    scenario('p_starters', 'all taken', works={first: 1}, flags=[K('FE_SYOKI_KUSA'), K('FE_SYOKI_MIZU')])
    scenario('p_ioa_0080', 'before the choice', flags=[])
    scenario('p_ioa_0080', 'chose Squirtle, yes', flags=[K('FE_R1_ZENIGAME_GET')], answers=[True])
    scenario('p_ioa_0080', 'chose Bulbasaur, yes', flags=[617028240160327497], answers=[True])
    scenario('p_ioa_0080', 'both taken', flags=[617028240160327497, K('FE_R1_ZENIGAME_GET')])
    scenario('p_ioa_sub006', 'chose Bulbasaur, no', flags=[617028240160327497], answers=[False])
    scenario('p_kubfu', 'Kubfu not evolved yet', flags=[])
    scenario('p_kubfu', 'evolved, yes', flags=[K('FE_R1_EV0280_EVOLVE')], answers=[True])
    scenario('p_kubfu', 'evolved, second already taken', flags=[K('FE_R1_EV0280_EVOLVE'), K('FE_EV0905_BTL_RED')])
    scenario('p_steed', 'before the Crown event', flags=[K('FE_R2_EV0140_HAKUBA')])
    scenario('p_steed', 'Glastrier chosen, crown done, yes', flags=[K('EF_R2_CROWN_GET'), K('FE_R2_EV0140_HAKUBA')], answers=[True])
    scenario('p_steed', 'Spectrier chosen, crown done, yes', flags=[K('EF_R2_CROWN_GET')], answers=[True])
    scenario('p_steed', 'already got the other steed', flags=[K('EF_R2_CROWN_GET'), K('FE_R2_EV0030_FALSE')])
    pat = K('SYS_WORK_REDEN_OR_REDRA')
    scenario('p_regi', 'nothing chosen', works={pat: 0})
    scenario('p_regi', 'electric chosen, Regieleki caught', works={pat: 1}, flags=[K('FE_CAPTURE_REDEN')])
    scenario('p_regi', 'dragon chosen, Regidrago caught', works={pat: 2}, flags=[K('FE_CAPTURE_REDRA')])
    scenario('p_regi', 'electric chosen, not caught yet', works={pat: 1})
    scenario('p_regi', 'both caught', works={pat: 2}, flags=[K('FE_CAPTURE_REDEN'), K('FE_CAPTURE_REDRA')])


if __name__ == '__main__':
    main()
