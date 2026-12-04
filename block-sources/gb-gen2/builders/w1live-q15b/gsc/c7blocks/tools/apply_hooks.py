#!/usr/bin/env python3
"""Insert the D2-gen2 block switches, WRAM labels and same-size hooks into
pokecrystal/pokegold (idempotent: refuses to run twice)."""
import os, re, shutil, sys
C7 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DONE = set()

PRISTINE = os.path.join(os.path.dirname(C7), 'c1caps')
def sub(path, old, new, count=1):
    rel = os.path.relpath(path, C7)
    s = open(os.path.join(PRISTINE, rel)).read() if rel not in DONE else open(path).read()
    DONE.add(rel)
    assert s.count(old) == count, (path, old[:60], s.count(old))
    open(path, 'w').write(s.replace(old, new))

def tree(t, crystal):
    T = f'{C7}/{t}'
    os.makedirs(f'{T}/engine/unc', exist_ok=True)
    os.makedirs(f'{T}/data/unc', exist_ok=True)
    blocks = ['rematch'] + (['facility255', 'facility_hackmons'] if crystal else [])
    for b in blocks:
        src = open(f'{C7}/src/{b}.asm').read()
        blk = ('IF DEF(_GOLD)\nINCLUDE "data/unc/rematch_gold.asm"\nELIF DEF(_SILVER)\nINCLUDE "data/unc/rematch_silver.asm"\n'
               'ELSE\nINCLUDE "data/unc/rematch_crystal.asm"\nENDC\n')
        if b == 'rematch':
            assert blk in src
            src = src.replace(blk, 'INCLUDE "data/unc/rematch_crystal.asm"\n' if crystal else
                              'IF DEF(_GOLD)\nINCLUDE "data/unc/rematch_gold.asm"\nELSE\nINCLUDE "data/unc/rematch_silver.asm"\nENDC\n')
        open(f'{T}/engine/unc/{b}.asm', 'w').write(src)
    # switches
    sw = ('DEF UNC_LEVEL255 EQU 1\n'
          '; --- round 7 blocks (lane D2-gen2): comment a line out to drop that block ---\n'
          'DEF UNC_REMATCH EQU 1\n')
    if crystal:
        sw += 'DEF UNC_FACILITY255 EQU 1\nDEF UNC_FACILITYHACKMONS EQU 1\n'
    sub(f'{T}/includes.asm', 'DEF UNC_LEVEL255 EQU 1\n', sw)
    # WRAM (labels only, same size)
    ram = f'{T}/ram/wram.asm'
    lab = ('wUNCRematchWins:: ds 32 ; REMATCH: won rematches per leader (saved)\n'
           'wUNCRematchArmed:: db\nwUNCRematchInBattle:: db\nwUNCRematchPending:: db\n'
           'wUNCRematchLevel:: db\nwUNCRematchOrigScript:: ds 3\n'
           'wUNCRematchBuffer:: ds PARTY_LENGTH * 7 + 1\n')
    if crystal:
        sub(ram, '\tds 100\n\nwEventFlags::', lab + '\tds 100 - 32 - 4 - 3 - (PARTY_LENGTH * 7 + 1)\n\nwEventFlags::')
    else:
        sub(ram, '\tds 197\n\nwEventFlags::', lab + '\tds 197 - 32 - 4 - 3 - (PARTY_LENGTH * 7 + 1)\n\nwEventFlags::')
    # TryObjectEvent.script
    sub(f'{T}/engine/overworld/events.asm',
        '.script\n\tld hl, MAPOBJECT_SCRIPT_POINTER\n\tadd hl, bc\n\tld a, [hli]\n\tld h, [hl]\n\tld l, a\n\tcall GetMapScriptsBank\n\tcall CallScript\n\tret\n',
        '.script\n\tld hl, MAPOBJECT_SCRIPT_POINTER\n\tadd hl, bc\n\tld a, [hli]\n\tld h, [hl]\n\tld l, a\n\tcall GetMapScriptsBank\nIF DEF(UNC_REMATCH)\n\tjp UNCRematchTalkStub\n\tnop\nELSE\n\tcall CallScript\n\tret\nENDC\n')
    sc = f'{T}/engine/overworld/scripting.asm'
    sub(sc, '\tcall GetScriptByte\n\tld [wOtherTrainerID], a\n\tret\n\nScript_startbattle:',
        '\tcall GetScriptByte\nIF DEF(UNC_REMATCH)\n\tjp UNCRematchLoadTrainerStub\n\tnop\nELSE\n\tld [wOtherTrainerID], a\n\tret\nENDC\n\nScript_startbattle:')
    sub(sc, '\tfarcall LoadMemScript\n.done\n\tjp Script_reloadmap\n',
        '\tfarcall LoadMemScript\n.done\nIF DEF(UNC_REMATCH)\n\tjp UNCRematchAfterBattleStub\nELSE\n\tjp Script_reloadmap\nENDC\n')
    sub(sc, 'Script_reloadmap:\n', 'IF DEF(UNC_REMATCH)\n\tEXPORT ScriptCall, Script_reloadmap ; used by the REMATCH stubs\nENDC\nScript_reloadmap:\n')
    first = '\tld a, [wInBattleTowerBattle]\n' if crystal else '\tld a, [wLinkMode]\n'
    sub(f'{T}/engine/battle/read_trainer_party.asm', 'ReadTrainerParty:\n' + first,
        'ReadTrainerParty:\nIF DEF(UNC_REMATCH)\n\tcall UNCRematchReadPartyStub\nELSE\n' + first + 'ENDC\n')
    inc = '\n\n; --- round 7 blocks (lane D2-gen2) ---\nIF DEF(UNC_REMATCH)\nINCLUDE "engine/unc/rematch.asm"\nENDC\n'
    if crystal:
        bt = f'{T}/engine/events/battle_tower/battle_tower.asm'
        sub(bt, '\tcall UnNerfBTAutoLevel\n\tnop\n\tnop\n\tnop\n\tfarcall HealParty\n\tcall ReadBTTrainerParty\n',
            'IF DEF(UNC_FACILITY255)\n\tcall UNCF255PlayerStub\nELSE\n\tcall UnNerfBTAutoLevel\nENDC\n\tnop\n\tnop\n\tnop\n\tfarcall HealParty\n'
            'IF DEF(UNC_FACILITY255)\n\tcall UNCF255OppStub\nELSE\n\tcall ReadBTTrainerParty\nENDC\n')
        sub(bt, '\tld [wScriptVar], a\n\tfarcall BattleTower_LevelCheck\n',
            '\tld [wScriptVar], a\nIF DEF(UNC_FACILITY255)\n\tcall UNCF255LevelCheckStub\n\tnop\n\tnop\n\tnop\nELSE\n\tfarcall BattleTower_LevelCheck\nENDC\n')
        sub(f'{T}/engine/events/battle_tower/unnerf_auto_level.asm', '\tadd b\n\tld [wCurPartyLevel], a\n',
            '\tadd b\n.set_level ; FACILITY255 enters here with a = 255\n\tld [wCurPartyLevel], a\n')
        sub(f'{T}/engine/events/battle_tower/load_trainer.asm', '\tcall LoadRandomBattleTowerMon\n',
            'IF DEF(UNC_FACILITYHACKMONS)\n\tcall UNCBTHStub\nELSE\n\tcall LoadRandomBattleTowerMon\nENDC\n')
        inc += 'IF DEF(UNC_FACILITY255)\nINCLUDE "engine/unc/facility255.asm"\nENDC\nIF DEF(UNC_FACILITYHACKMONS)\nINCLUDE "engine/unc/facility_hackmons.asm"\nENDC\n'
    s = open(f'{PRISTINE}/{t}/main.asm').read()
    open(f'{T}/main.asm', 'w').write(s + inc)

import json
def exports(t, games):
    tab = json.load(open(f'{C7}/tables.json'))
    seen = {}
    for g in games:
        for i in tab[g][1]:
            if i['mode'] == 0:
                seen.setdefault(i['map'], set()).update([i['label'], i['winloss']])
    for fn, labs in seen.items():
        p = f'{C7}/{t}/maps/{fn}'
        s = open(f'{PRISTINE}/{t}/maps/{fn}').read()
        open(p, 'w').write(s + '\nIF DEF(UNC_REMATCH) ; lane D2-gen2: the REMATCH table refers to these\n\tEXPORT ' + ', '.join(sorted(labs)) + '\nENDC\n')

tree('pokecrystal', True)
tree('pokegold', False)
exports('pokecrystal', ['crystal'])
exports('pokegold', ['gold', 'silver'])
print('hooks applied')
