import sys

import simtest2
from simtest2 import scenario, FAILS, ENC
from simtest import NAMES
import p_summit


def main():
    ENC[p_summit.E_ETERNATUS] = 'Eternatus (re-battle row)'
    clear = [k for k, v in NAMES.items() if v == 'FSYS_GAME_CLEAR'][0]
    nothing = {'has': []}
    scenario('p_summit', 'not the Champion yet: nothing', nothing, answers=[True])
    scenario('p_summit', 'Champion, yes, caught', {'has': ['Ready the', 'CallWildBattle Eternatus (re-battle row) effect -1 arg 0', 'FadeIn 8'], 'not': ['CallBattleLose_']}, flags=[clear], result=5, answers=[True])
    scenario('p_summit', 'Champion, Shield, yes, caught', {'has': ['CallWildBattle Eternatus (re-battle row) effect -1 arg 0']}, flags=[clear], version=45, result=5, answers=[True])
    scenario('p_summit', 'Champion, no', {'has': ['Ready the'], 'not': ['CallWildBattle']}, flags=[clear], answers=[False])
    scenario('p_summit', 'party 6 and Boxes full: refused', {'has': ['Boxes are full'], 'not': ['CallWildBattle']}, flags=[clear], party=6, boxfull=True, answers=[True])
    scenario('p_summit', 'yes, whole party fainted', {'has': ['CallWildBattle Eternatus', 'CallBattleLose_']}, flags=[clear], result=2, alive=0, answers=[True])
    scenario('p_summit', 'yes, ran or defeated it (result 1)', {'has': ['CallWildBattle Eternatus', 'FadeIn 8'], 'not': ['CallBattleLose_']}, flags=[clear], result=1, answers=[True])
    scenario('p_summit', 'yes twice in a row (no flag written, repeatable)', {'has': ['CallWildBattle Eternatus'], 'not': ['FlagSet', 'WorkSet']}, flags=[clear], result=5, answers=[True])
    if FAILS:
        print('FAILED:', FAILS)
        sys.exit(1)
    print('all summit cases ok')


if __name__ == '__main__':
    main()
