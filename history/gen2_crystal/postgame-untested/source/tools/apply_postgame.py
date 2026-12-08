import os, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.dirname(HERE)
SRC = os.path.join(WORK, 'src')


def edit(root, rel, old, new, count=1):
    p = os.path.join(root, rel)
    t = open(p).read()
    if new in t:
        return
    n = t.count(old)
    assert n == count, (rel, n, old[:60])
    t = t.replace(old, new)
    open(p, 'w').write(t)


def append_once(root, rel, marker, text):
    p = os.path.join(root, rel)
    t = open(p).read()
    if marker in t:
        return
    open(p, 'w').write(t.rstrip('\n') + '\n' + text)


def common_maps(root):
    edit(root, 'maps/VioletGym.asm',
         '\tcheckevent EVENT_GOT_TM31_MUD_SLAP\n\tiftrue .SpeechAfterTM\n',
         '\tcheckevent EVENT_GOT_TM31_MUD_SLAP\n\tiftrue .SpeechAfterTM\n\tcheckevent EVENT_BEAT_ELITE_FOUR\n\tiftrue .UnNerfGiveMudSlap\n')
    edit(root, 'maps/VioletGym.asm',
         '\tspecialphonecall SPECIALCALL_ASSISTANT\n\twritetext FalknerZephyrBadgeText\n',
         '\tspecialphonecall SPECIALCALL_ASSISTANT\n.UnNerfGiveMudSlap:\n\twritetext FalknerZephyrBadgeText\n')

    edit(root, 'maps/Route31.asm',
         '\tcheckevent EVENT_GOT_TM50_NIGHTMARE\n\tiftrue .DescribeNightmare\n',
         '\tcheckevent EVENT_GOT_TM50_NIGHTMARE\n\tiftrue .UnNerfNightmareAgain\n')
    edit(root, 'maps/Route31.asm',
         '.NoRoomForItems:\n\tclosetext\n\tend\n',
         '.NoRoomForItems:\n\tclosetext\n\tend\n\n'
         '.UnNerfNightmareAgain:\n'
         '\tcheckevent EVENT_BEAT_ELITE_FOUR\n'
         '\tiffalse .DescribeNightmare\n'
         '\tcheckevent EVENT_TEMPORARY_UNTIL_MAP_RELOAD_8\n'
         '\tiftrue .DescribeNightmare\n'
         '\tverbosegiveitem TM_NIGHTMARE\n'
         '\tiffalse .NoRoomForItems\n'
         '\tsetevent EVENT_TEMPORARY_UNTIL_MAP_RELOAD_8\n'
         '\tsjump .DescribeNightmare\n')

    edit(root, 'maps/OlivineGym.asm',
         '\twritetext Jasmine_IronTailSpeech\n\twaitbutton\n\tclosetext\n\tend\n\n'
         '.GotIronTail:\n\twritetext Jasmine_GoodLuck\n\twaitbutton\n'
         '.NoRoomForIronTail:\n\tclosetext\n\tend\n',
         '\twritetext Jasmine_IronTailSpeech\n\twaitbutton\n'
         '\tcheckevent EVENT_BEAT_ELITE_FOUR\n\tiftrue .UnNerfPsychUp\n'
         '\tclosetext\n\tend\n\n'
         '.GotIronTail:\n'
         '\tcheckevent EVENT_BEAT_ELITE_FOUR\n'
         '\tiffalse .UnNerfGoodLuck\n'
         '.UnNerfPsychUp:\n'
         '\tcheckevent EVENT_TEMPORARY_UNTIL_MAP_RELOAD_8\n'
         '\tiftrue .UnNerfGoodLuck\n'
         '\tgiveitem TM_PSYCH_UP\n'
         '\tiffalse .UnNerfPsychUpBagFull\n'
         '\twritetext Text_ReceivedTM09\n'
         '\tplaysound SFX_ITEM\n'
         '\twaitsfx\n'
         '\titemnotify\n'
         '\tsetevent EVENT_TEMPORARY_UNTIL_MAP_RELOAD_8\n'
         '.UnNerfGoodLuck:\n'
         '\twritetext Jasmine_GoodLuck\n\twaitbutton\n'
         '.NoRoomForIronTail:\n\tclosetext\n\tend\n\n'
         '.UnNerfPsychUpBagFull:\n'
         '\tpocketisfull\n'
         '\twaitbutton\n'
         '\tclosetext\n'
         '\tend\n')
    edit(root, 'maps/OlivineGym.asm', 'Text_ReceivedTM09: ; unreferenced\n', 'Text_ReceivedTM09:\n')

    edit(root, 'maps/LakeOfRage.asm',
         'RedGyarados:\n\topentext\n',
         'RedGyarados:\n\tcheckevent EVENT_BEAT_ELITE_FOUR\n\tiftrue .UnNerfRematch\n\topentext\n')
    edit(root, 'maps/LakeOfRage.asm',
         '\tappear LAKEOFRAGE_LANCE\n\tend\n',
         '\tappear LAKEOFRAGE_LANCE\n\tend\n\n'
         '.UnNerfRematch:\n'
         '\topentext\n'
         '\twritetext LakeOfRageGyaradosCryText\n'
         '\tpause 15\n'
         '\tcry GYARADOS\n'
         '\tclosetext\n'
         '\tloadwildmon GYARADOS, 30\n'
         '\tloadvar VAR_BATTLETYPE, BATTLETYPE_FORCESHINY\n'
         '\tstartbattle\n'
         '\tdisappear LAKEOFRAGE_GYARADOS\n'
         '\treloadmapafterbattle\n'
         '\tend\n')


def crystal_maps(root):
    edit(root, 'maps/TinTower1F.asm',
         '\tappear TINTOWER1F_EUSINE\n.Done:\n\tendcallback\n',
         '\tappear TINTOWER1F_EUSINE\n.Done:\n\tsjump .UnNerfSuicune\n')
    edit(root, 'maps/TinTower1F.asm',
         '\tclearevent EVENT_TIN_TOWER_1F_WISE_TRIO_1\n\tsetevent EVENT_TIN_TOWER_1F_WISE_TRIO_2\n\tendcallback\n',
         '\tclearevent EVENT_TIN_TOWER_1F_WISE_TRIO_1\n\tsetevent EVENT_TIN_TOWER_1F_WISE_TRIO_2\n'
         '.UnNerfSuicune:\n'
         '\tcheckevent EVENT_BEAT_ELITE_FOUR\n'
         '\tiffalse .UnNerfSuicuneDone\n'
         '\tcheckevent EVENT_FOUGHT_SUICUNE\n'
         '\tiffalse .UnNerfSuicuneDone\n'
         '\tappear TINTOWER1F_SUICUNE\n'
         '.UnNerfSuicuneDone:\n'
         '\tendcallback\n')
    edit(root, 'maps/TinTower1F.asm',
         'OBJECTTYPE_SCRIPT, 0, ObjectEvent, EVENT_TIN_TOWER_1F_SUICUNE\n',
         'OBJECTTYPE_SCRIPT, 0, UnNerfTinTowerSuicuneScript, EVENT_TIN_TOWER_1F_SUICUNE\n')
    edit(root, 'maps/TinTower1F.asm',
         'TinTower1FSage1Script:\n',
         'UnNerfTinTowerSuicuneScript:\n'
         '\tcheckevent EVENT_FOUGHT_SUICUNE\n'
         '\tiffalse .Done\n'
         '\tcheckevent EVENT_BEAT_ELITE_FOUR\n'
         '\tiffalse .Done\n'
         '\tfaceplayer\n'
         '\tcry SUICUNE\n'
         '\tpause 20\n'
         '\tloadwildmon SUICUNE, 40\n'
         '\tloadvar VAR_BATTLETYPE, BATTLETYPE_SUICUNE\n'
         '\tstartbattle\n'
         '\tdisappear TINTOWER1F_SUICUNE\n'
         '\treloadmapafterbattle\n'
         '.Done:\n'
         '\tend\n\n'
         'TinTower1FSage1Script:\n')

    edit(root, 'maps/IlexForest.asm',
         '.DidntCatchCelebi:\n\tend\n',
         '.DidntCatchCelebi:\n'
         '\tcheckevent EVENT_BEAT_ELITE_FOUR\n'
         '\tiffalse .UnNerfCelebiDone\n'
         '\tclearevent EVENT_GOT_GS_BALL_FROM_GOLDENROD_POKEMON_CENTER\n'
         '.UnNerfCelebiDone:\n'
         '\tend\n')

    edit(root, 'engine/events/battle_tower/battle_tower.asm',
         'BattleTowerAction_GSBall:\n\tld a, BANK(sGSBallFlag)\n\tcall OpenSRAM\n\tld a, [sGSBallFlag]\n',
         'BattleTowerAction_GSBall:\n\tld a, BANK(sGSBallFlag)\n\tcall OpenSRAM\n\tcall UnNerfGSBallGate\n')

    edit(root, 'engine/overworld/warp_connection.asm',
         'HandleNewMap:\n\tcall ClearUnusedMapBuffer\n\tcall ResetMapBufferEventFlags\n',
         'HandleNewMap:\n\tcall ClearUnusedMapBuffer\n\tcall UnNerfMapEntryHook\n')

    append_once(root, 'main.asm', 'Un-Nerf Postgame', '''

SECTION "Un-Nerf Postgame Hook", ROMX, BANK[$41]

INCLUDE "engine/overworld/unnerf_postgame_hook.asm"


SECTION "Un-Nerf Postgame", ROMX

INCLUDE "engine/overworld/unnerf_postgame.asm"


SECTION "Un-Nerf GS Ball Gate", ROMX, BANK[$5c]

INCLUDE "engine/events/battle_tower/unnerf_gs_ball.asm"
''')
    shutil.copy(os.path.join(SRC, 'crystal/unnerf_gs_ball.asm'), os.path.join(root, 'engine/events/battle_tower/unnerf_gs_ball.asm'))
    shutil.copy(os.path.join(SRC, 'crystal/unnerf_roamers.asm'), os.path.join(root, 'data/events/unnerf_roamers.asm'))


def gold_maps(root):
    edit(root, 'maps/IlexForest.asm',
         'IlexForestShrineScript:\n\tjumptext Text_IlexForestShrine\n',
         'IlexForestShrineScript:\n'
         '\tcheckevent EVENT_BEAT_ELITE_FOUR\n'
         '\tiffalse .UnNerfShrineText\n'
         '\tcheckevent EVENT_TEMPORARY_UNTIL_MAP_RELOAD_8\n'
         '\tiftrue .UnNerfShrineText\n'
         '\topentext\n'
         '\twritetext Text_IlexForestShrine\n'
         '\twaitbutton\n'
         '\tclosetext\n'
         '\tsetevent EVENT_TEMPORARY_UNTIL_MAP_RELOAD_8\n'
         '\tspecial FadeOutMusic\n'
         '\tpause 20\n'
         '\tcry CELEBI\n'
         '\tpause 20\n'
         '\tloadwildmon CELEBI, 30\n'
         '\tstartbattle\n'
         '\treloadmapafterbattle\n'
         '\tend\n\n'
         '.UnNerfShrineText:\n'
         '\tjumptext Text_IlexForestShrine\n')

    edit(root, 'home/map.asm',
         'HandleNewMap::\n\tcall ClearUnusedMapBuffer\n\tcall ResetMapBufferEventFlags\n',
         'HandleNewMap::\n\tcall ClearUnusedMapBuffer\n\tcall UnNerfMapEntryHook\n')

    append_once(root, 'main.asm', 'Un-Nerf Postgame', '''

SECTION "Un-Nerf Postgame Hook", ROM0

INCLUDE "engine/overworld/unnerf_postgame_hook.asm"


SECTION "Un-Nerf Postgame", ROMX

INCLUDE "engine/overworld/unnerf_postgame.asm"
''')
    shutil.copy(os.path.join(SRC, 'gold/unnerf_roamers.asm'), os.path.join(root, 'data/events/unnerf_roamers.asm'))


def main():
    for game, fn in (('pokecrystal', crystal_maps), ('pokegold', gold_maps)):
        root = os.path.join(WORK, game)
        shutil.copy(os.path.join(SRC, 'common/unnerf_postgame_hook.asm'), os.path.join(root, 'engine/overworld/unnerf_postgame_hook.asm'))
        shutil.copy(os.path.join(SRC, 'common/unnerf_postgame.asm'), os.path.join(root, 'engine/overworld/unnerf_postgame.asm'))
        common_maps(root)
        fn(root)
        subprocess.check_call([sys.executable, '-I', os.path.join(HERE, 'gen_table.py'), root,
                               os.path.join(root, 'data/events/unnerf_regen_table.asm')],
                              stdout=open(os.path.join(WORK, 'regen_rows_%s.tsv' % game), 'w'))
        print('applied', game)


if __name__ == '__main__':
    main()
