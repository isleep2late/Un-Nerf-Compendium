import importlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from swshamx import Amx, WORK
import sim
import simtest
from simtest import World, NAMES, BYHASH

ENC = {-2181130399875538470: 'Zacian', -2181162285712756589: 'Zamazenta', -715046495643569666: 'Calyrex Ice Rider', -2665893367947884410: 'Calyrex Shadow Rider'}
GIFT = {-9182814289573385288: 'Glastrier', -2713430879849103143: 'Spectrier'}
FAILS = []


class World2(World):
    mem = None

    def __init__(self, amx, version=44, result=5, alive=1, boxmons=(), partymons=(), **kw):
        super().__init__(amx, **kw)
        self.version = version
        self.result = result
        self.alive = alive
        self.boxmons = set(boxmons)
        self.partymons = list(partymons)
        self.fadewaits = 0

    def __call__(self, name, a):
        if name == 'RomGetVersion':
            return self.version
        if name == 'PokePartyGetCount':
            if a[0] == 1:
                return self.alive
            return len(self.partymons) if self.partymons else self.party
        if name == 'PokePartyGetParam':
            if a[0] >= len(self.partymons):
                return 0
            return self.partymons[a[0]][a[1]]
        if name == 'PokeBoxMonsNoExists':
            return 1 if (a[0], a[1]) in self.boxmons else 0
        if name == 'PG_WordSetRegister':
            if a[0] == 11:
                self.log.append('WordSet item %d -> buf %d' % (a[2], a[1]))
            return super().__call__(name, a)
        if name == 'SoundPlayPokeVoice':
            self.log.append('Cry %d' % a[0])
            return 0
        if name == 'CallWildBattle':
            self.log.append('CallWildBattle %s effect %d arg %d' % (ENC.get(a[0], a[0]), a[1], a[2]))
            return 0
        if name == 'GetWildBattleResult_':
            self.mem[a[0]] = self.result
            return 0
        if name == 'CallBattleLose_':
            self.log.append('CallBattleLose_')
            return 0
        if name == 'GetFnvHash64':
            return hash(sim.strat(self.amx, a[0])) & 0xFFFF
        if name == 'FadeIn_':
            self.log.append('FadeIn %d frames' % a[0])
            return 0
        if name == 'FadeWait_':
            self.fadewaits += 1
            return 1 if self.fadewaits > 2 else 0
        if name == 'SetCombinedPokemonSlot':
            self.log.append('SetCombinedPokemonSlot ' + GIFT.get(a[0], str(a[0])))
            return 0
        return super().__call__(name, a)


def scenario(modname, title, want, hook_index=0, **kw):
    mod = importlib.import_module(modname)
    amx = Amx(os.path.join(WORK, 'extract', 'sword', 'romfs', 'bin', 'script', 'amx', mod.SCRIPT + '.amx'))
    mod.apply(amx)
    amx.native_names = [BYHASH[h] for h in amx.natives]
    hooks = sorted(v for k, v in amx.labels.items() if k.split('_')[-1].startswith('hook') and not k.endswith('_offer'))
    origs = {h + 16 + amx.cell(h + 24) for h in hooks}
    w = World2(amx, **kw)
    sim.run(amx, hooks[hook_index], w, origs)
    got = [l for l in w.log if l.startswith(('CallWildBattle', 'CallBattleLose_', 'SetCombined', 'FadeIn', 'Msg', 'AddMember', 'YesNo'))]
    ok = all(any(x in l for l in got) for x in want['has']) and not any(any(x in l for l in got) for x in want.get('not', []))
    if not want['has'] and not want.get('not'):
        ok = not got
    print('--', modname, ':', title, '->', 'ok' if ok else 'MISMATCH')
    for l in w.log:
        print('   ', l)
    if not ok:
        FAILS.append(title)


def main():
    K = lambda n: [k for k, v in NAMES.items() if v == n][0]
    scene = K('WK_SCENE_MAIN_MASTER')
    nothing = {'has': []}
    scenario('p_weald', 'scene 3180 (hero not caught yet): nothing', nothing, works={scene: 3180})
    scenario('p_weald', 'scene 1880 (story): nothing', nothing, works={scene: 1880})
    scenario('p_weald', 'Sword, scene 3190, yes, caught', {'has': ['Ready the', 'CallWildBattle Zacian effect 41 arg 0', 'FadeIn 8'], 'not': ['CallBattleLose_']}, works={scene: 3190}, version=44, result=5, answers=[True])
    scenario('p_weald', 'Shield, scene 3190, yes, caught', {'has': ['CallWildBattle Zamazenta effect 42 arg 0', 'FadeIn 8'], 'not': ['CallBattleLose_']}, works={scene: 3190}, version=45, result=5, answers=[True])
    scenario('p_weald', 'Sword, second host object, yes', {'has': ['CallWildBattle Zacian effect 41 arg 0']}, hook_index=1, works={scene: 3200}, version=44, result=5, answers=[True])
    scenario('p_weald', 'Sword, scene 3190, no', {'has': ['Ready the'], 'not': ['CallWildBattle']}, works={scene: 3190}, answers=[False])
    scenario('p_weald', 'Sword, party 6 and Boxes full: refused', {'has': ['Boxes are full'], 'not': ['CallWildBattle']}, works={scene: 3190}, party=6, boxfull=True, answers=[True])
    scenario('p_weald', 'Shield, yes, whole party fainted (result 2, none alive)', {'has': ['CallWildBattle Zamazenta', 'CallBattleLose_']}, works={scene: 3190}, version=45, result=2, alive=0, answers=[True])
    scenario('p_weald', 'Sword, yes, result 0', {'has': ['CallWildBattle Zacian', 'CallBattleLose_']}, works={scene: 3190}, result=0, answers=[True])
    scenario('p_weald', 'Sword, yes, ran or defeated it (result 1)', {'has': ['CallWildBattle Zacian', 'FadeIn 8'], 'not': ['CallBattleLose_']}, works={scene: 3190}, result=1, answers=[True])
    crown, hakuba, clear, steed2 = K('EF_R2_CROWN_GET'), K('FE_R2_EV0140_HAKUBA'), K('FSYS_GAME_CLEAR'), K('FE_R2_EV0030_FALSE')
    scenario('p_crown', 'before the Crown event: nothing', nothing, flags=[hakuba, clear])
    scenario('p_crown', 'Crown done, not Champion yet, other steed taken: nothing', nothing, flags=[crown, hakuba, steed2])
    scenario('p_crown', 'Glastrier save, Champion, other steed taken, yes, caught', {'has': ['ready your Pok', 'CallWildBattle Calyrex Ice Rider effect 66 arg 0', 'SetCombinedPokemonSlot Glastrier', 'FadeIn 8']}, flags=[crown, hakuba, clear, steed2], result=5, answers=[True])
    scenario('p_crown', 'Spectrier save, Champion, other steed taken, yes, caught', {'has': ['CallWildBattle Calyrex Shadow Rider effect 66 arg 0', 'SetCombinedPokemonSlot Spectrier']}, flags=[crown, clear, steed2], result=5, answers=[True])
    scenario('p_crown', 'Glastrier save, yes, defeated it (result 1): no fusion slot write', {'has': ['CallWildBattle Calyrex Ice Rider'], 'not': ['SetCombined', 'CallBattleLose_']}, flags=[crown, hakuba, clear, steed2], result=1, answers=[True])
    scenario('p_crown', 'fused Calyrex in the party: refused quietly', nothing, flags=[crown, hakuba, clear, steed2], partymons=[(25, 0), (898, 1)], answers=[True])
    scenario('p_crown', 'fused Calyrex in a Box: refused quietly', nothing, flags=[crown, hakuba, clear, steed2], boxmons=[(898, 2)], answers=[True])
    scenario('p_crown', 'plain Calyrex and a steed in the party: offered', {'has': ['CallWildBattle Calyrex Ice Rider']}, flags=[crown, hakuba, clear, steed2], partymons=[(898, 0), (896, 0)], answers=[True])
    scenario('p_crown', 'Calyrex offer declined', {'has': ['ready your Pok'], 'not': ['CallWildBattle']}, flags=[crown, hakuba, clear, steed2], answers=[False])
    scenario('p_crown', 'party 6 and Boxes full: refused', {'has': ['Boxes are full'], 'not': ['CallWildBattle']}, flags=[crown, hakuba, clear, steed2], partymons=[(1, 0)] * 6, boxfull=True, answers=[True])
    scenario('p_crown', 'steed offer yes, then Calyrex yes', {'has': ['AddMember', 'CallWildBattle Calyrex Ice Rider', 'SetCombinedPokemonSlot Glastrier']}, flags=[crown, hakuba, clear], result=5, answers=[True, True])
    scenario('p_crown', 'steed offer still works before the Champion', {'has': ['AddMember'], 'not': ['CallWildBattle']}, flags=[crown], answers=[True])
    if FAILS:
        print('FAILED:', FAILS)
        sys.exit(1)
    print('all recur cases ok')


if __name__ == '__main__':
    main()
