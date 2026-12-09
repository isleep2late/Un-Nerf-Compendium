"""UNTESTED DRAFT (2026-12-03). is2l UNC blocks for Brilliant Diamond / Shining Pearl 1.3.0 (lane S1-bdsp, quant8;
ARCEUS, ROAMERS and GIFTS added by lane R4, quant14, over the same sources).

Every block is switchable: build_q8.sh lists one BLOCKS+=(NAME) line per block (on by default); comment a line
out and rebuild to drop that block. Each block is also its own LayeredFS add-on (see q8build.py).

Addresses below are Brilliant Diamond 1.3.0 main (build id 94CEAE325C205C4B9D6F7235552F28FD, decompressed image
offsets). Shining Pearl (38F59CBDA2EB9C44B72F94C4D25935A2) rows are found by the same IL2CPP method + offset
and must hold the same retail bytes, or the build stops.
"""

# ---------------------------------------------------------------------------------------------------------------
# Editable tables
# ---------------------------------------------------------------------------------------------------------------
LADDER = [100, 100, 150, 200, 250, 255]   # level by rematch round (counter = rematches won); round 7+ = LADDER[-1]
LADDER_NO_LEVEL255 = 100                  # every round when LEVEL255 is not built in
TEAMS_PER_LEADER = 8                      # rematch/out/<game>.json teams_per_leader
FIRST_NEW_TRAINER = 708                   # 707 = TrainerID.MAX, the game's "no trainer" value: kept as a dummy row
FACILITY_LEVEL = 255
EV_TOTAL = 1512                           # 6 x 252; the per-stat 252 stays retail

# Saved script works / flags past the game's own range (works end at 439 of 500 saved, flags at 1757 of 4000).
WORK_REMATCH_BASE = 470                   # 470..482: rematch counters, one per leader (LEADERS order)
FLAG_KABAN = 3901                         # Lake Verity briefcase shown (off) / gone (on)
FLAG_STARTER = {387: 3902, 390: 3903, 393: 3904}   # extra starter taken: Turtwig, Chimchar, Piplup
FLAG_LEGEND_RESPAWN = {                   # set at the Hall of Fame for a legendary caught before; cleared at its battle
    'd05r0114': 3910, 'd05r0115': 3911, 'd16r0103': 3912, 'd20r0106': 3913, 'd29r0103': 3915,
    'd30r0101': 3916, 'd18': 3917, 'd25r0106': 3918,
}
FLAG_ARCEUS_RESPAWN = 3919                # ARCEUS: set at the Hall of Fame when Arceus was caught; cleared when caught again
GIFT_WORKS = ['WK_SCENE_T03_SP_MADAM', 'WK_SCENE_T03_SP_GENTLEMAN']   # GIFTS: Floaroma Mew / Jirachi, 3 = given
GIFT_GIVEN = 3
WORK_PCEV = 484
FLAG_PCEV_BASE = 3930
PCEV_LABEL = 'ev_is2l_pcev'
PCEV_GRAPHIC = 61
PCEV_NURSE_GRAPHIC = 103
PCEV_CENTERS = 17
PCEV_SPOTS = [(14, 8), (7, 10), (5, 10), (10, 10), (6, 7), (14, 4)]
FLAG_RAMANAS_SWAP = 3960
FLAG_SPEAR_SWAP = 3961

# key (rematch/out json), script, retail trainer label(s), TM item id given by the leader's own script (x5 there)
LEADERS = [
    ('roark', 'c03gym0101', ['LEADER1_02'], 403),
    ('gardenia', 'c04gym0102', ['LEADER2_02'], 413),
    ('maylene', 'c06gym0101', ['LEADER3_02'], 382),
    ('crasher_wake', 'c07gym0101', ['LEADER4_02'], 387),
    ('fantina', 'c05gym0113', ['LEADER5_02'], 392),
    ('byron', 'c02gym0101', ['LEADER7_02'], 418),
    ('candice', 'c09gym0101', ['LEADER6_02'], 399),
    ('volkner', 'c08gym0103', ['LEADER8_02'], 384),
    ('aaron', 'c10r0103', ['BIGFOUR1_01', 'BIGFOUR1_02', 'BIGFOUR1_03'], None),
    ('bertha', 'c10r0105', ['BIGFOUR2_01', 'BIGFOUR2_02', 'BIGFOUR2_03'], None),
    ('flint', 'c10r0107', ['BIGFOUR3_01', 'BIGFOUR3_02', 'BIGFOUR3_03'], None),
    ('lucian', 'c10r0109', ['BIGFOUR4_01', 'BIGFOUR4_02', 'BIGFOUR4_03'], None),
    ('champion', 'c10r0111', ['CHAMPION_01', 'CHAMPION_02', 'CHAMPION_03'], None),
]
GYM_FIRST = {'roark': ['LEADER1_01'], 'gardenia': ['LEADER2_01'], 'maylene': ['LEADER3_01'],
             'crasher_wake': ['LEADER4_01'], 'fantina': ['LEADER5_01'], 'byron': ['LEADER7_01'],
             'candice': ['LEADER6_01'], 'volkner': ['LEADER8_01'], 'aaron': ['BIGFOUR1_01'], 'bertha': ['BIGFOUR2_01'],
             'flint': ['BIGFOUR3_01'], 'lucian': ['BIGFOUR4_01'], 'champion': ['CHAMPION_01']}
GYM_LEVEL = 255
GYM_LEVEL_NO_LEVEL255 = 100
TM_COUNT = 5                              # the gyms' own give is 5 of the TM

# ---------------------------------------------------------------------------------------------------------------
# ExeFS rows: (BD address, assembly). Retail bytes are read from the clean main and recorded in the recipe.
# ---------------------------------------------------------------------------------------------------------------
CODE = {
    'LEVEL255': [
        (0x24A0894, 'cmp w8, #0x100'),   # GrowTableExtensions.GetMinExp: no clamp to 100 (table now 0..255)
        (0x24A1A94, 'cmp w8, #0x100'),   # PersonalSystem.GetMinExp: same
        (0x24AD178, 'cmp w8, #0xff'),    # CalcTool.CalcLevel: loop to 255
        (0x24AD184, 'mov w8, w11'),      # CalcTool.CalcLevel: keep 256 on loop exit so the result is 255, not 0
        (0x2043FCC, 'mov w1, #0xff'),    # CoreParam.SetExp: experience clamp = level-255 minimum
        (0x20442D8, 'cmp w8, #0xff'),    # CoreParam.GetExpForNextLevel
        (0x20442DC, 'mov w8, #0xff'),
        (0x20443E0, 'mov w1, #0xff'),    # CoreParam.LevelUp: Math.Min(level+n, 255)
        (0x185CC00, 'mov w25, #0xff'),   # UIBag (Rare Candy / Exp. Candy): levels left = 255 - level
        (0x1C5A9D4, 'cmp w8, #0xff'),    # LevelUpPokemonPanel.AddExp
        (0x1C5AD80, 'cmp w8, #0xfe'),    # LevelUpPokemonPanel.LevelUp
        (0x1C5B7FC, 'cmp w0, #0xff'),    # LevelUpPokemonPanel.AddExpCoroutine
        (0x1F70510, 'mov w0, #0xff'),    # Setup.GetCaptureLevelCap
        (0x1F70588, 'mov w8, #0xff'),    # Setup.GetExpLevelCap (8 badges)
        (0x1FBCEAC, 'cmp w0, #0xfe'),    # Section_GetExp.addExp_ByFaced
        (0x1FBCFB4, 'cmp w0, #0xfe'),    # Section_GetExp.addExp_ByGakusyuSouti (Exp. Share)
        (0x1FBD18C, 'cmp w0, #0xfe'),    # Section_GetExp.checkRightsOfGettinExp
        (0x1FE2EBC, 'cmp w23, #0xfe'),   # BTL_POKEPARAM.AddExp
        (0x1FE31A4, 'mov w2, #0xff'),    # BTL_POKEPARAM.GetExpMargin
        (0x2C9F714, 'cmp w10, #0xfe'),   # EvCmd_POKE_LVUP_HOW_MANY (scripts)
        (0x1D243A8, 'mov w1, #0xff'),    # BUISituationDetail.Initialize (battle exp bar)
        (0x1D27ED0, 'mov w1, #0xff'),    # BUIStatusWindow.SetPrams (battle exp bar)
    ],
    'EVTOTAL': [
        (0x2044FD4, 'cmp w8, #0x5e9'),   # CoreParam.AdjustEffortPower: total limit 510 -> 1512
        (0x2044FE0, 'add w19, w8, #0x5e8'),
        (0x1FDDC48, 'cmp w8, #0x5e8'),   # BTL_POKEPARAM.IsEffortValue ("EVs full")
        (0x1FE3B80, 'cmp w8, #0x5e7'),   # BTL_POKEPARAM.doryoku_AddPower: full check
        (0x1FE3B90, 'sub w9, w9, #24'),  #   room left = 1512 - total (byte math: 1512 = 6*256 - 24)
        (0x1FE3B94, 'cmp w8, #0x5e8'),
        (0x185D2F8, 'mov w8, #0x5e8'),   # UIBag vitamins/feathers: room left in the total
        (0x1D98E14, 'cmp w9, #0x5e8'),   # PokemonStatusPanelAbility.Setup (summary "EVs full")
    ],
    'REMATCH': [
        # TrainerWork win / searcher flags: the save keeps 707 entries. For the new trainer ids (708+) the
        # out-of-range path returns (false for the getters) instead of throwing.
        (0x18C171C, 'mov w0, wzr'), (0x18C1720, 'b @0x18C170C'),   # SetWinFlag
        (0x18C17E8, 'mov w0, wzr'), (0x18C17EC, 'b @0x18C17D8'),   # ResetWinFlag
        (0x18C1888, 'mov w0, wzr'), (0x18C188C, 'b @0x18C187C'),   # GetWinFlag
        (0x18C19E8, 'mov w0, wzr'), (0x18C19EC, 'b @0x18C19D8'),   # SetBattleSearcher
        (0x18C1AB4, 'mov w0, wzr'), (0x18C1AB8, 'b @0x18C1AA4'),   # ReSetBattleSaercher
        (0x18C1C74, 'b @0x18C1C64'),                               # GetBattleSearcher
    ],
    'FACILITY255': [
        # EvCmd_BTWR_SUB_LOCAL_BTL_CALL: the player's own Battle Tower team keeps its level (LevelRangeType NONE)
        # instead of being dragged down to 50, so it can face the level-255 opponents.
        (0x2C9418C, 'mov w1, #2'),
    ],
    'PCEVENTS': [],
    'ROAMERS': [
        # EncountDataWork.FukkatuMvPoke (run by DendouiriWork.GameClear at every Hall of Fame entry) revives a roamer
        # slot whose EncountStatus is 2 (Kill). Status 3 (Get, set by EncountTools.OnPostBattle on a catch) now
        # revives too: skip only 0 (NoActive) and 1 (Active). Mesprit / Cresselia come back at level 50, as new.
        (0x1F09B88, 'cmp w8, #1'),
        (0x1F09B8C, 'b.ls @0x1F09B14'),
    ],
}

# Files each block changes (romfs paths under Data/StreamingAssets/AssetAssistant).
RF = {
    'ev_script': 'Data/StreamingAssets/AssetAssistant/Dpr/ev_script',
    'masterdatas': 'Data/StreamingAssets/AssetAssistant/Dpr/masterdatas',
    'personal': 'Data/StreamingAssets/AssetAssistant/Pml/personal_masterdatas',
    'dig': 'Data/StreamingAssets/AssetAssistant/DigFossil/dig/digfossilcontroller',
}
ROMFS = {
    'STARTERS': ['ev_script', 'masterdatas'],
    'BOTHOPTIONS': ['dig'],
    'LEGENDS': ['ev_script'],
    'REMATCH': ['ev_script', 'masterdatas'],
    'LEVEL255': ['personal'],          # and the REMATCH levels in masterdatas when REMATCH is built too
    'EVTOTAL': [],
    'FACILITY255': ['masterdatas'],
    'FACILITYHACKMONS': ['masterdatas'],
    'ARCEUS': ['ev_script'],
    'ROAMERS': [],
    'GIFTS': ['ev_script'],
    'GYMTEAMS': ['masterdatas'],
    'PCEVENTS': ['ev_script', 'masterdatas'],
    'RAMANAS': ['ev_script'],
    'SPEARPILLAR': ['ev_script'],
    'LINKEDGIFTS': ['ev_script'],
}
ORDER = ['STARTERS', 'BOTHOPTIONS', 'LEGENDS', 'REMATCH', 'LEVEL255', 'EVTOTAL', 'FACILITY255', 'FACILITYHACKMONS',
         'ARCEUS', 'ROAMERS', 'GIFTS', 'GYMTEAMS', 'PCEVENTS', 'RAMANAS', 'SPEARPILLAR', 'LINKEDGIFTS']
ORDER_Q8 = ORDER[:8]
REQUIRES = {'FACILITY255': ['LEVEL255']}
EXEFS_FOLDER = {b: 'is2l-unc-' + b.lower() for b in ORDER}


def rel_keys(fkey, S):
    """Blocks whose presence changes file fkey when the set S is built."""
    S = set(S)
    k = {b for b in S if fkey in ROMFS[b]}
    if fkey == 'masterdatas' and ('REMATCH' in S or 'GYMTEAMS' in S) and 'LEVEL255' in S:
        k.add('LEVEL255')
    return frozenset(k)


# ---------------------------------------------------------------------------------------------------------------
# Growth curves past 100 (same formulas as the Switch caps lane; Erratic holds (160-n) at 40 from 121)
# ---------------------------------------------------------------------------------------------------------------
def curve_exp(curve_level100, n):
    """Experience for level n, curve told apart by its retail level-100 value."""
    c = {1000000: 'mf', 600000: 'er', 1640000: 'fl', 1059860: 'ms', 800000: 'fa', 1250000: 'sl'}[curve_level100]
    if c == 'mf': return n ** 3
    if c == 'er': return n ** 3 * (160 - min(n, 120)) // 100
    if c == 'fl': return n ** 3 * (n // 2 + 32) // 50
    if c == 'ms': return 6 * n ** 3 // 5 - 15 * n * n + 100 * n - 140
    if c == 'fa': return 4 * n ** 3 // 5
    if c == 'sl': return 5 * n ** 3 // 4
