# UNC Switch Legends: Arceus 1.1.1 source: Eternal Battle Reverie blocks FACILITY255 and FACILITYHACKMONS.
# The Reverie (scripts haxe/release/event/arceuschallenge*.blua) draws each opponent from 132 challenge lists of
# event encounters named mut_<normal|hard|veryhard>_<single|multi>_<species>_<form>_<n> in
# bin/pokemon/data/poke_event_encount.bin (208 entries, 1-3 Pokemon each, levels 60-100). No REMATCH (no Gyms).
# ---------------------------------------------------------------- editable table
FACILITY_LEVEL = 255
# ----------------------------------------------------------------
import os, json
OUTJ = '/home/gyarados/AI/is2l-cloud/unc-gbjp/work/rematch/out'
PATH = 'romfs/bin/pokemon/data/poke_event_encount.bin'

def edit(ee_json, blocks):
    hack = 'FACILITYHACKMONS' in blocks
    f255 = 'FACILITY255' in blocks and 'LEVEL255' in blocks
    if not (hack or f255):
        return None
    fac = json.load(open(os.path.join(OUTJ, 'legendsarceus.facility.json')))
    teams = [f for f in fac['facilities'] if f['key'] == 'eternal_battle_reverie'][0]['teams']
    n = 0
    for e in ee_json['Table']:
        if not e['EncounterName'].startswith('mut_'):
            continue
        party = teams[n % len(teams)]['party']
        for j, p in enumerate(e['Table']):
            if hack:
                m = party[j]
                p['Species'] = m['species']['id']; p['Form'] = m['species'].get('form', 0)
                p['Gender'] = -1
                p['Nature'] = m['nature']['id']
                mv = [x['id'] for x in m['moves']] + [0] * 4
                p['Move1'], p['Move2'], p['Move3'], p['Move4'] = mv[:4]
                p['Mastered1'] = p['Mastered2'] = p['Mastered3'] = p['Mastered4'] = True
                p['HasMoveset'] = True
                p['HasGVs'] = True
                for s, k in (('HP', 'hp'), ('ATK', 'atk'), ('DEF', 'def'), ('SPA', 'spa'), ('SPD', 'spd'), ('SPE', 'spe')):
                    p['IV' + s] = m['ivs'][k]
                    p['GV' + s] = m['effort_levels'][k]
                p['NumPerfectIvs'] = 0
            if f255:
                p['Level'] = FACILITY_LEVEL
        n += 1
    return ee_json
