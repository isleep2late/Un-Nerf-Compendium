import json, sys, os, hashlib

P = '/path/to/AI/is2l-cloud/unc-gbjp/work/spaceworld/postgame'
OUT = sys.argv[1] if len(sys.argv) > 1 else '/path/to/AI/is2l-cloud/results-logs/v104/draft/spaceworld-addresses.json'

BUILDS = [
    ('jp_gold_debug', 'jp/pokegold-spaceworld-debug-correctheader', 'ja', 'gold', True),
    ('jp_silver_debug', 'jp/pokesilver-spaceworld-debug-correctheader', 'ja', 'silver', True),
    ('jp_gold', 'jp/pokegold-spaceworld-correctheader', 'ja', 'gold', False),
    ('jp_silver', 'jp/pokesilver-spaceworld-correctheader', 'ja', 'silver', False),
    ('en_gold', 'en/pokegold-spaceworld-correctheader', 'en', 'gold', True),
]

WRAM = [
    'wPartyCount', 'wPartySpecies', 'wPartyMons', 'wPartyMon1DVs', 'wPartyMonOTs', 'wPartyMonNicknames',
    'wPokedexCaught', 'wPokedexSeen',
    'wBox', 'wBoxCount', 'wBoxSpecies', 'wBoxMons', 'wBoxMonOTs', 'wBoxMonNicknames', 'wBoxEnd', 'wCurBox',
    'wBattleMode', 'wLinkMode', 'wTempEnemyMonSpecies', 'wTempWildMonSpecies', 'wCurPartyLevel', 'wCurPartySpecies',
    'wEnemyMon', 'wEnemyMonSpecies', 'wEnemyMonItem', 'wEnemyMonDVs', 'wEnemyMonLevel', 'wEnemyMonHP', 'wEnemyMonCatchRate',
    'wBattleMon', 'wBattleMonDVs', 'wBattleShinyPaletteFlags', 'wBattleAnimParam', 'wBattleResult',
    'wWildMons', 'wTimeOfDay',
    'wMapGroup', 'wMapId', 'wYCoord', 'wXCoord', 'wPlayerFacing', 'wMapStatus',
    'wPlayerName', 'wPlayerID', 'wRivalName', 'wMoney', 'wNumBagItems', 'wBagItems', 'wTMsHMs', 'wEventFlags',
    'wOptions', 'wSaveFileFlags', 'wDebugFlags', 'wJoypadDisable', 'wLinkBattleRNs',
    'wGameData', 'wGameDataEnd', 'wGameData2', 'wGameData2End', 'wPokemonData', 'wPokemonDataEnd',
]
HRAM = ['hRandomAdd', 'hRandomSub', 'hRTCRandom', 'hBattleTurn', 'hJoyState', 'hJoypadDown']
SRAM = ['sOptions', 'sDebugFlags', 'sGameData', 'sGameDataEnd', 'sGameData2', 'sGameData2End', 'sPokemonData', 'sBox1', 'sBox1End', 'sBoxChecksum', 'sChecksum']
ROM = ['SetSendOutAnimParam', 'Route23_ScriptLoader', 'RouteSilentEast_ScriptLoader', 'CheckLabDoor', 'CheckShininess',
       'SilentHill_Blocks', 'Route23_Blocks', 'RouteSilentEast_Blocks', 'EvosAttacks', 'RandomSpecies_RaiEnSuiOrUnder', 'RandomUnder246',
       'CheckSaveFileValid', 'SaveCurrentBox', 'LoadPokemonDataAndBox']

EN_ALIAS = {
    'wPokedexCaught': 'wPokedexOwned', 'wPartyMonOTs': 'wPartyMonOT', 'wBox': 'wBoxListLength', 'wBoxCount': 'wBoxListLength',
    'wBoxSpecies': 'wBoxList', 'wCurPartySpecies': 'wMonDexIndex',
    'wTempEnemyMonSpecies': 'wcdd7', 'wEnemyMon': 'wcdd9', 'wEnemyMonSpecies': 'wcdd9', 'wEnemyMonItem': 'wcdda',
    'wEnemyMonDVs': 'wcddf', 'wEnemyMonLevel': 'wcde6', 'wEnemyMonHP': 'wcde9', 'wTempWildMonSpecies': 'wce01',
    'wBattleMonDVs': 'wca08', 'wBattleAnimParam': 'wca5c', 'wMoney': 'wd15d', 'wCurBox': 'wd4b6', 'wEventFlags': 'wd41a',
    'wPlayerID': 'wce73', 'wSaveFileFlags': 'wce60', 'wBoxMonOTs': 'wde63', 'wBoxMonNicknames': 'wdf17', 'wBoxEnd': 'wdfcb',
    'sOptions': 's0_a600',
}

def load_sym(path):
    m = {}
    for line in open(path, encoding='utf-8', errors='replace'):
        line = line.split(';')[0].strip()
        if not line:
            continue
        a, _, name = line.partition(' ')
        if ':' not in a:
            continue
        b, _, addr = a.partition(':')
        m.setdefault(name, (int(b, 16), int(addr, 16)))
    return m

def fmt(v):
    b, a = v
    return {'bank': b, 'addr': '0x%04X' % a}

ref = load_sym(os.path.join(P, 'jp/pokegold-spaceworld-debug-correctheader.sym'))
doc = {
    'about': 'Space World 1997 demo [Save] [Un-Nerf] builds: memory and save facts for shiny hunting and the save editor. Generated from the linker .sym files of each build by tools/addresses.py; addresses are bank:address as the Game Boy sees them. WRAM bank is 0 (the demo is DMG/CGB single-bank WRAM in the C000-DFFF window).',
    'shiny_rule': {'text': 'A Pokemon is shiny when all four DVs are 10 or more (CheckShininess). DV bytes: byte0 = Attack<<4 | Defense, byte1 = Speed<<4 | Special.', 'byte0_min': '0xAA', 'check': '(b0>>4)>=10 && (b0&15)>=10 && (b1>>4)>=10 && (b1&15)>=10', 'max_dvs_is_shiny': True},
    'shiny_send_out_sparkle': 'Un-Nerf builds play the native shiny send-out animation (wBattleAnimParam=1) for shiny Pokemon on both sides, after the demo\'s own Sunny/Pikachu (1) and Hoothoot (2) cases.',
    'wild_dv_generation': 'LoadEnemyMon: b = BattleRandom, a = BattleRandom, wEnemyMonDVs = [a, b]. BattleRandom = Random outside link battles (hRandomAdd/hRandomSub). Trainer Pokemon get fixed DVs 9/8/8/8 (never shiny).',
    'soft_reset': 'A+B+Select+Start (home/joypad.asm), native.',
    'checksum': {'algorithm': 'cpl(sum of bytes mod 256)', 'sChecksum+0': 'sPokemonData, length wPokemonDataEnd-wPokemonData', 'sChecksum+1': 'sGameData2, length wGameData2End-wGameData2', 'sChecksum+2': 'sGameData, length wGameDataEnd-wGameData', 'sBoxChecksum': 'sBox1, length wBoxEnd-wBox (Save patch)'},
    'battery_file': {'size': 32768, 'offset_of': 'bank*0x2000 + (addr - 0xA000)', 'saved_ranges': ['0x0600-0x0E4A', '0x2000-0x23D8', '0x4000-0x4547', '0x7FFC-0x7FFF'], 'valid_flag': 'sOptions bit 0 set and all three sChecksum bytes match'},
    'structs': {},
    'maps': {'group_SILENT': 1, 'ROUTE_1': {'group': 1, 'id': 1, 'w': 15, 'h': 9}, 'ROUTE_2': {'group': 1, 'id': 2, 'w': 10, 'h': 18}, 'ROUTE_23': {'group': 1, 'id': 3, 'w': 30, 'h': 9}, 'SILENT_HILL': {'group': 1, 'id': 4, 'w': 10, 'h': 9}, 'ROUTE_23_GATE': {'group': 1, 'id': 7, 'w': 5, 'h': 4}, 'PLAYER_HOUSE_2F': {'group': 1, 'id': 9, 'w': 5, 'h': 4}, 'note': 'wMapGroup/wMapId; w/h in blocks (2x2 cells). The English tree names ROUTE_23 ROUTE_SILENT_EAST (same ids).'},
    'route23': {'open_block': 'Silent Hill block (9,3) $6B -> $01 in ROM map data', 'locked_door_cell': [55, 9], 'lock_trigger_cell': [55, 10], 'wild_levels': 'native table L27-35'},
    'builds': {},
}
for key, base, lang, ver, dbg in BUILDS:
    sym = load_sym(os.path.join(P, base + '.sym'))
    gb = os.path.join(P, base + '.gb')
    entry = {'language': lang, 'version': ver, 'debug_menu': dbg, 'rom_sha1': hashlib.sha1(open(gb, 'rb').read()).hexdigest() if os.path.exists(gb) else None,
             'wram': {}, 'hram': {}, 'sram': {}, 'rom': {}, 'missing': []}
    for group, names in (('wram', WRAM), ('hram', HRAM), ('sram', SRAM), ('rom', ROM)):
        for n in names:
            k = n
            if lang == 'en' and n in EN_ALIAS:
                k = EN_ALIAS[n]
            if k in sym:
                entry[group][n] = fmt(sym[k])
                if lang == 'en' and k != n:
                    entry[group][n]['en_label'] = k
            elif lang == 'en' and n in ref and ref[n][1] < 0xD7F6 and group in ('wram', 'hram'):
                entry[group][n] = fmt(ref[n])
                entry[group][n]['from'] = 'jp_gold_debug (same layout below 0xD7F6)'
            elif lang == 'en' and n in ref and (group == 'sram' or n in ('wBoxMons', 'wPokemonDataEnd', 'CheckShininess')):
                entry[group][n] = fmt(ref[n])
                entry[group][n]['from'] = 'jp_gold_debug (English tree has no label; same SRAM layout and same bank bytes, checked for CheckShininess)'
            elif group != 'rom' or n not in ('Route23_ScriptLoader', 'RouteSilentEast_ScriptLoader', 'RandomSpecies_RaiEnSuiOrUnder', 'RandomUnder246', 'Route23_Blocks', 'RouteSilentEast_Blocks'):
                entry['missing'].append(n)
    nick = 11 if lang == 'en' else 6
    entry['structs'] = {'party_mon_length': 48, 'box_mon_length': 32, 'party_capacity': 6, 'box_capacity': 30,
                        'dv_offset_in_mon': 0x15, 'level_offset_in_party_mon': 0x1F, 'species_offset': 0, 'item_offset': 1, 'moves_offset': 2, 'ot_id_offset': 6, 'exp_offset': 8, 'stat_exp_offset': 0x0B,
                        'pp_offset': 0x17, 'party_nickname_length': nick, 'party_ot_name_length': 6, 'box_nickname_length': 6, 'box_ot_name_length': 6}
    doc['builds'][key] = entry
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(doc, open(OUT, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print('wrote', OUT, {k: len(v['missing']) for k, v in doc['builds'].items()})
