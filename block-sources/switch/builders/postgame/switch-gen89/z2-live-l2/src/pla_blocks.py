# UNC Switch Legends: Arceus 1.1.1 source: Eternal Battle Reverie blocks FACILITY255 and FACILITYHACKMONS.
# The Reverie (scripts haxe/release/event/arceuschallenge*.blua) draws each opponent from 132 challenge lists of
# event encounters named mut_<normal|hard|veryhard>_<single|multi>_<species>_<form>_<n> in
# bin/pokemon/data/poke_event_encount.bin (208 entries, 1-3 Pokemon each, levels 60-100). No REMATCH (no Gyms).
# ---------------------------------------------------------------- editable table
FACILITY_LEVEL = 255
# Team source (sub-switch of FACILITYHACKMONS), set by the GEN_MODE line in ../build_q7.sh:
#   LIVE = each Reverie foe group (1-3 Pokemon, the size of the event encounter the Reverie drew) generated on the fly
#          by livegen.lua at battle start, seed from the game's CommonCommand.GetPublicRand (the Reverie's own RNG);
#   POOL = the 64 baked teams written into the 208 entries, as built in round 7.
# POOL is the default for Legends: Arceus: the Reverie starts its battle with ExecuteEventCommand("call_wild_battle",
# <encounter name>, ...) and the game reads the Pokemon from poke_event_encount.bin; no script call writes them
# (see ../README.md). The LIVE hook (live_hook below) is written and host-tested; the RomFS build stays POOL.
import os, json
GEN_MODE = os.environ.get('IS2L_GEN_MODE', 'POOL')
# ----------------------------------------------------------------
OUTJ = '/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/switch-gen89/w6-livelua/pool-out'
LIVEGEN = '/home/gyarados/AI/is2l-cloud/unc-gbjp/work/rematch/livegen-q14'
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

def live_hook(ee_json, blocks):
    """LIVE hook for the Reverie (Lua 5.3, the game's version). install(proto) wraps ArceusChallenge.ExecuteCallBattle
    (self, encounterName, rank): for a mut_* encounter it generates that entry's number of Pokemon, maps them to the
    event-encounter fields exactly as edit() maps a baked member, and hands them to IS2L_LIVE_WRITE(name, party).
    Without the writer the battle runs the entry as built (POOL)."""
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from sv_blocks import _lua_bytes
    f255 = 'FACILITY255' in blocks and 'LEVEL255' in blocks
    L = ['local ENC = {']
    for e in ee_json['Table']:
        if e['EncounterName'].startswith('mut_'):
            lv = FACILITY_LEVEL if f255 else max(p['Level'] for p in e['Table'])
            L.append('  ["%s"] = { %d, %d },' % (e['EncounterName'], len(e['Table']), lv))
    L.append('}')
    L += ['local LG = (function()'] + open(os.path.join(LIVEGEN, 'livegen.lua')).read().rstrip('\n').split('\n') + ['end)()']
    L.append('local LGT = ' + _lua_bytes(open(os.path.join(LIVEGEN, 'tables', 'legendsarceus.lgt'), 'rb').read()))
    L += [
        'local function u16(s, o)',
        '  return string.byte(s, o + 1) | (string.byte(s, o + 2) << 8)',
        'end',
        'local function seed32()',
        '  local cc = CommonCommand',
        '  if cc == nil or cc.GetPublicRand == nil then',
        '    return nil',
        '  end',
        '  return (cc.GetPublicRand(65536) << 16) | cc.GetPublicRand(65536)',
        'end',
        'function IS2L_REVERIE_PARTY(k, level, seed)',
        '  local req = string.char(0, 255, 255, k, 0, 0) .. string.rep("\\0", 30)',
        '  local n, out = LG.generate(LGT, req, seed)',
        '  if n == nil or n < 1 then',
        '    return nil',
        '  end',
        '  local party = {}',
        '  for i = 0, n - 1 do',
        '    local o = i * 40',
        '    party[i + 1] = { Species = u16(out, o), Form = string.byte(out, o + 39), Gender = -1, Level = level,',
        '      Nature = string.byte(out, o + 22), Move = { u16(out, o + 6), u16(out, o + 8), u16(out, o + 10), u16(out, o + 12) },',
        '      Mastered = true, IV = string.byte(out, o + 26), GV = u16(out, o + 26) }',
        '  end',
        '  return party',
        'end',
        'function IS2L_REVERIE_INSTALL(proto)',
        '  local orig = proto.ExecuteCallBattle',
        '  if orig == nil then',
        '    return',
        '  end',
        '  proto.ExecuteCallBattle = function(self, name, rank)',
        '    local e = ENC[name]',
        '    local w = IS2L_LIVE_WRITE',
        '    if e ~= nil and w ~= nil then',
        '      local s = seed32()',
        '      if s ~= nil then',
        '        local p = IS2L_REVERIE_PARTY(e[1], e[2], s)',
        '        if p ~= nil then',
        '          w(name, p)',
        '        end',
        '      end',
        '    end',
        '    return orig(self, name, rank)',
        '  end',
        'end',
    ]
    return '\n'.join(L) + '\n'
