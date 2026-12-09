import os, sys, json, struct, argparse

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, *(['..'] * 7)))
WA8 = os.path.join(REPO, 'PKHaX', 'PKHeX.Core', 'Resources', 'legality', 'mgdb', 'wa8.pkl')
SIZE = 0x2C8
WORK = 'WEVE_SUB014_CLEAR_NPC_TALK'
EV_WORK = 30
RESULT_BASE = 100
PHASE = 12600
ADD_CMD = '0x82E032DE25CE78E0'
RESULT_META = '0x2E632ED350D2BC4D'
ENTER_META = '0x7E23ECD43CE201A1'
RUN_CMD = '0x466C5DFFFA6047DE'
C_RESULT = ('0x43C4820F12B5385C', '0xB763CBE88B6F844F')
C_PHASE = ('0x8E77D62D1E38721E', '0x34F605C97C571896')
C_WORK_NE = ('0x2557279B949C81D6', '0x88C99E99F1FC6C55')


def cards():
    d = open(WA8, 'rb').read()
    assert len(d) % SIZE == 0
    out = []
    for i in range(len(d) // SIZE):
        c = d[i * SIZE:(i + 1) * SIZE]
        if c[0x0F] != 1:
            continue
        out.append(dict(
            card=struct.unpack_from('<H', c, 0x08)[0],
            species=struct.unpack_from('<H', c, 0x238)[0], form=c[0x23A], gender=c[0x23B], level=c[0x23C],
            nature=c[0x23E], ability=c[0x23F], pidtype=c[0x240], ball=struct.unpack_from('<H', c, 0x224)[0],
            location=struct.unpack_from('<H', c, 0x222)[0], moves=list(struct.unpack_from('<4H', c, 0x228)),
            ivs=list(c[0x264:0x26A])))
    out.sort(key=lambda x: x['card'])
    assert 0 < len(out) <= 30, len(out)
    return out


def item_cards():
    d = open(WA8, 'rb').read()
    out = []
    for i in range(len(d) // SIZE):
        c = d[i * SIZE:(i + 1) * SIZE]
        if c[0x0F] != 2:
            continue
        items = []
        for k in range(6):
            it, n = struct.unpack_from('<HH', c, 0x18 + 4 * k)
            if it and n:
                items.append([it, n])
        if items:
            out.append(dict(card=struct.unpack_from('<H', c, 0x08)[0], items=items))
    out.sort(key=lambda x: x['card'])
    return out


def poke_add(c):
    ab = {0: 2, 1: 3, 2: 4, 3: 0, 4: 1}[c['ability']]
    sh = {0: 2, 1: 0, 2: 1, 3: 1, 4: 2}[c['pidtype']]
    iv = c['ivs']
    fixed = all(x <= 31 for x in iv)
    perfect = iv[0] - 0xFB if not fixed and iv[0] in (0xFC, 0xFD, 0xFE) else 0
    r = {'Field00': f'is2l_pcev_{c["card"]}', 'Species': c['species'], 'Form': c['form'],
         'Gender': -1 if c['gender'] > 2 else c['gender'], 'ShinyLock': sh, 'Level': c['level'], 'Ability': ab,
         'Nature': -1 if c['nature'] > 24 else c['nature'], 'Height': 127, 'Weight': 127, 'IsOybn': False}
    for k, m in enumerate(c['moves']):
        r[f'Move{k + 1}'] = m
        r[f'Mastered{k + 1}'] = False
    for k, s in enumerate(('HP', 'ATK', 'DEF', 'SPE', 'SPA', 'SPD')):
        r['IV' + s] = iv[k] if fixed else -1
    r['NumPerfectIvs'] = perfect
    for s in ('HP', 'ATK', 'DEF', 'SPA', 'SPD', 'SPE'):
        r['GV' + s] = 0
    r['TryInsertParty'] = 1
    r['Ball'] = c['ball']
    return r


def trigger_spec(cs, its):
    app = [{'meta': {'type': ENTER_META, 'args': ['ha_area00', 'noFade', '']},
            'conds': [{'ctype': C_PHASE[0], 'cond': C_PHASE[1], 'args': ['WPHA_STORY', str(PHASE), '']},
                      {'ctype': C_WORK_NE[0], 'cond': C_WORK_NE[1], 'args': [WORK, str((1 << (len(cs) + len(its))) - 1), '']}],
            'cmds': [{'type': RUN_CMD, 'args': ['Ev_sub199_0000', str(EV_WORK)]}]}]
    for i, c in enumerate(cs):
        app.append({'meta': {'type': RESULT_META, 'args': ['Ev_sub199_0000', '', '']},
                    'conds': [{'ctype': C_RESULT[0], 'cond': C_RESULT[1], 'args': ['[EvScriptResult]', str(RESULT_BASE + i + 1), '']}],
                    'cmds': [{'type': ADD_CMD, 'args': [f'is2l_pcev_{c["card"]}']}]})
    return {'append': app}


def lua_branch(cs, its):
    sp = ', '.join(str(c['species']) for c in cs)
    ip = ', '.join('{' + ', '.join(f'{a}, {b}' for a, b in c['items']) + '}' for c in its)
    return f'''  if work == {EV_WORK} then
    local mons = {{{sp}}}
    local items = {{{ip}}}
    local mask = ew:GetEventWork("{WORK}")
    local left = {{}}
    for i = 1, #mons + #items do
      if (mask >> (i - 1)) & 1 == 0 then
        left[#left + 1] = i
      end
    end
    if #left == 0 then
      return 0
    end
    local r = _G.math.floor(L19_1.CommonCommand.GetPublicRand(99999))
    local pick = left[(r % #left) + 1]
    if pick > #mons then
      local it = items[pick - #mons]
      local bag = Global.GetSaveSystem():Bag()
      local mw = Global.GetFieldMessageWindowManager()
      local ie = L19_1._FnvHash.FnvHash_Impl_._new(FnvHash64.new("ItemEvent"))
      L19_1.MessageCommand.ExtraMsgLoad(ie, "script/fld_item.dat")
      L19_1.MessageCommand.ExtraMsgLoadWait(ie)
      for j = 1, #it, 2 do
        if not bag:IsAddItem(it[j], it[j + 1], -1) then
          mw:WordSetItemName(0, it[j], it[j + 1])
          L19_1.MessageCommand.SysMsgExtra(ie, L19_1._FnvHash.FnvHash_Impl_._new(FnvHash64.new("msg_item_get_fail_nowait")), nil, false)
          L19_1.MessageCommand.MsgClose()
          L19_1.MessageCommand.ExtraMsgUnload(ie)
          return 0
        end
      end
      ew:SetEventWork("{WORK}", mask | (1 << (pick - 1)))
      for j = 1, #it, 2 do
        bag:AddItemToLimit(it[j], it[j + 1])
        if SoundCommand ~= nil and SoundCommand.PostEvent ~= nil then
          SoundCommand.PostEvent("PLAY_ME_HA_EV_GET_ITEM")
        end
        mw:WordSetPlayerName(0)
        mw:WordSetItemName(1, it[j], it[j + 1])
        local key = "msg_item_get_06"
        if it[j + 1] > 1 then
          mw:WordSetNumber(2, it[j + 1], 3, 0)
          key = "msg_item_get_05"
        end
        L19_1.MessageCommand.SysMsgExtra(ie, L19_1._FnvHash.FnvHash_Impl_._new(FnvHash64.new(key)), nil, false)
        L19_1.SoundCommand.WaitME()
        L19_1.MessageCommand.MsgKeyWait()
      end
      L19_1.MessageCommand.MsgClose()
      L19_1.MessageCommand.ExtraMsgUnload(ie)
      return 0
    end
    if L19_1.PokemonCommand.PokeIsPlayerPartyAndBoxFull() then
      local fe = L19_1._FnvHash.FnvHash_Impl_._new(FnvHash64.new("field_event"))
      L19_1.MessageCommand.ExtraMsgLoad(fe, "script/field_event.dat")
      L19_1.MessageCommand.ExtraMsgLoadWait(fe)
      L19_1.MessageCommand.SysMsgExtra(fe, L19_1._FnvHash.FnvHash_Impl_._new(FnvHash64.new("msg_fld_ev_boxfull_01")), 0, false)
      L19_1.MessageCommand.MsgKeyWait()
      L19_1.MessageCommand.MsgClose()
      L19_1.MessageCommand.ExtraMsgUnload(fe)
      return 0
    end
    ew:SetEventWork("{WORK}", mask | (1 << (pick - 1)))
    local cs = L19_1._FnvHash.FnvHash_Impl_._new(FnvHash64.new("common_scr"))
    L19_1.MessageCommand.WordSetMonsName(1, mons[pick])
    L19_1.MessageCommand.ExtraMsgLoad(cs, "script/common_scr.dat")
    L19_1.MessageCommand.ExtraMsgLoadWait(cs)
    L19_1.SoundCommand.PlayME("PLAY_ME_HA_EV_GET_POKE", false)
    L19_1.MessageCommand.SysMsgExtra(cs, L19_1._FnvHash.FnvHash_Impl_._new(FnvHash64.new("msg_common_pokeget_01")), 0, false)
    L19_1.SoundCommand.WaitME()
    L19_1.MessageCommand.MsgKeyWait()
    L19_1.MessageCommand.MsgClose()
    L19_1.MessageCommand.ExtraMsgUnload(cs)
    return A0_2:MakeEventResult({RESULT_BASE} + pick)
  end
'''


def body(b3_src, cs, its):
    s = open(b3_src).read()
    anchor = '  local ew = Global.GetSaveSystem():EventWork()\n'
    assert s.count(anchor) == 1
    return s.replace(anchor, anchor + lua_branch(cs, its))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--pokeadd-json', required=True)
    ap.add_argument('--b3-body', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    cs = cards()
    its = item_cards()
    assert len(cs) + len(its) <= 30
    os.makedirs(a.out, exist_ok=True)
    pa = json.load(open(a.pokeadd_json))
    names = {r['Field00'] for r in pa['Table']}
    for c in cs:
        r = poke_add(c)
        assert r['Field00'] not in names
        pa['Table'].append(r)
    json.dump(pa, open(os.path.join(a.out, 'poke_add.json'), 'w'))
    json.dump(trigger_spec(cs, its), open(os.path.join(a.out, 'sub199-pcevents.json'), 'w'), indent=1)
    open(os.path.join(a.out, 'body199.lua'), 'w').write(body(a.b3_body, cs, its))
    json.dump(cs, open(os.path.join(a.out, 'cards.json'), 'w'), indent=1)
    json.dump(its, open(os.path.join(a.out, 'item_cards.json'), 'w'), indent=1)
    for c in cs:
        print(c['card'], c['species'], c['form'], c['level'])
    for c in its:
        print(c['card'], c['items'])


if __name__ == '__main__':
    main()
