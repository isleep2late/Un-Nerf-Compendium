local L1_1, L19_1, L22_1
return function(A0_2)
  local work = A0_2:GetTriggerWork(0)
  local doctor = L19_1._FnvHash.FnvHash_Impl_._new(FnvHash64.new("area00_s01_npc_doctor"))
  local ew = Global.GetSaveSystem():EventWork()
  if work == 5 or work == 6 or work == 7 then
    local mons = 483
    if work == 6 then
      mons = 484
    elseif work == 7 then
      mons = 493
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
    local cs = L19_1._FnvHash.FnvHash_Impl_._new(FnvHash64.new("common_scr"))
    L19_1.MessageCommand.WordSetMonsName(1, mons)
    L19_1.MessageCommand.ExtraMsgLoad(cs, "script/common_scr.dat")
    L19_1.MessageCommand.ExtraMsgLoadWait(cs)
    L19_1.SoundCommand.PlayME("PLAY_ME_HA_EV_GET_POKE", false)
    L19_1.MessageCommand.SysMsgExtra(cs, L19_1._FnvHash.FnvHash_Impl_._new(FnvHash64.new("msg_common_pokeget_01")), 0, false)
    L19_1.SoundCommand.WaitME()
    L19_1.MessageCommand.MsgKeyWait()
    L19_1.MessageCommand.MsgClose()
    L19_1.MessageCommand.ExtraMsgUnload(cs)
    return A0_2:MakeEventResult(20 + work)
  end
  if work == 2 or work == 3 or work == 4 then
    local idx = work - 1
    local flag = "FEVE_SUB199_GET_KUSA"
    local obj = "area00_s01_poke_s3_kusa"
    local mons = 722
    if idx == 2 then
      flag = "FEVE_SUB199_GET_HONOO"
      obj = "area00_s01_poke_s3_honoo"
      mons = 155
    elseif idx == 3 then
      flag = "FEVE_SUB199_GET_MIZU"
      obj = "area00_s01_poke_s3_mizu"
      mons = 501
    end
    if ew:CheckEventFlag(flag) or ew:CheckEventFlag("FEVE_SUB199_0000_END") or ew:GetEventWork("WEVE_SELECTED_S3") == idx - 1 then
      return 0
    end
    if L19_1.PokemonCommand.PokeIsPlayerPartyAndBoxFull() then
      L22_1.PlannerCommandUtility.plc_FObjChrMsg_Mtn(doctor, L19_1._FnvHash.FnvHash_Impl_._new(FnvHash64.new("msg_sub199_talk_04")), L19_1.MotionType.NONE, "normal")
      return 0
    end
    L19_1.MessageCommand.ChrMsg(doctor, L19_1._FnvHash.FnvHash_Impl_._new(FnvHash64.new("msg_sub199_talk_01")))
    L19_1.MessageCommand.ContextMenuAdd(0, L19_1._FnvHash.FnvHash_Impl_._new(FnvHash64.new("msg_sub199_list_01")))
    L19_1.MessageCommand.ContextMenuAdd(1, L19_1._FnvHash.FnvHash_Impl_._new(FnvHash64.new("msg_sub199_list_02")))
    local choice = L19_1.MessageCommand.ContextMenuStart(true)
    L19_1.MessageCommand.MsgClose()
    if choice ~= 0 then
      if choice == 1 then
        L22_1.PlannerCommandUtility.plc_FObjChrMsg_Mtn(doctor, L19_1._FnvHash.FnvHash_Impl_._new(FnvHash64.new("msg_sub199_talk_03")), L19_1.MotionType.NONE, "sad")
        L19_1.FieldObjectCommand.FObjSetFacial(doctor, "normal")
      end
      return 0
    end
    ew:SetEventFlag(flag)
    local n = 0
    if ew:CheckEventFlag("FEVE_SUB199_GET_KUSA") then
      n = n + 1
    end
    if ew:CheckEventFlag("FEVE_SUB199_GET_HONOO") then
      n = n + 1
    end
    if ew:CheckEventFlag("FEVE_SUB199_GET_MIZU") then
      n = n + 1
    end
    ew:SetEventWork("WEVE_SUB199_GET_POKE_COUNT", n)
    if n >= 2 then
      ew:SetEventFlag("FEVE_SUB199_0000_END")
    end
    L22_1.PlannerCommandUtility.plc_FObjChrMsg_Mtn(doctor, L19_1._FnvHash.FnvHash_Impl_._new(FnvHash64.new("msg_sub199_talk_02")), L19_1.MotionType.NONE, "smile")
    L19_1.FieldObjectCommand.FObjSetFacial(doctor, "normal")
    local cs = L19_1._FnvHash.FnvHash_Impl_._new(FnvHash64.new("common_scr"))
    L19_1.MessageCommand.WordSetMonsName(1, mons)
    L19_1.MessageCommand.ExtraMsgLoad(cs, "script/common_scr.dat")
    L19_1.MessageCommand.ExtraMsgLoadWait(cs)
    L19_1.SoundCommand.PlayME("PLAY_ME_HA_EV_GET_POKE", false)
    L19_1.MessageCommand.SysMsgExtra(cs, L19_1._FnvHash.FnvHash_Impl_._new(FnvHash64.new("msg_common_pokeget_01")), 0, false)
    L19_1.SoundCommand.WaitME()
    L19_1.MessageCommand.MsgKeyWait()
    L19_1.MessageCommand.MsgClose()
    L19_1.MessageCommand.ExtraMsgUnload(cs)
    L19_1.FieldObjectCommand.FObjSetVisible(L19_1._FnvHash.FnvHash_Impl_._new(FnvHash64.new(obj)), false)
    return A0_2:MakeEventResult(idx + 10)
  end
  local L1_2 = work
  if L1_2 == 0 then
    L22_1.PlannerCommandUtility.plc_FadeOutB(15)
    L19_1.FieldObjectCommand.FObjSetPosAng(doctor, 60.959866, 80.419975, -108.813606, 10.029297)
    L19_1.FieldObjectCommand.FObjSetPosAng(L19_1._FnvHash.FnvHash_Impl_._new(FnvHash64.new("PlayerObject")), 59.517685, 79.928635, 71.186386, 10.034584)
    L22_1.PlannerCommandUtility.plc_easyEvCamera_Normal(L19_1._FnvHash.FnvHash_Impl_._new(FnvHash64.new("PlayerObject")), doctor, 1.3, 40, 2)
    L19_1.FieldObjectCommand.FObjEndLookAt(L19_1._FnvHash.FnvHash_Impl_._new(FnvHash64.new("PlayerObject")))
    L19_1.FieldObjectCommand.FObjEndLookAt(doctor)
    local w = 0
    while w < 1 do
      w = w + 1
      if L19_1.CommonCommand.s_scriptObjectHandle:IsSkip() then
        break
      end
      _G.coroutine.yield()
    end
    L19_1.FadeCommand.FadeIn(nil, 15)
    L19_1.FadeCommand.FadeWait()
    L19_1.FieldObjectCommand.FObjMotionPlay(doctor, L19_1.MotionType.NPC_ONE_ACTION_TALK)
    L19_1.MessageCommand.ChrMsg(doctor, L19_1._FnvHash.FnvHash_Impl_._new(FnvHash64.new("msg_sub199_talk_01")))
    L19_1.MessageCommand.ContextMenuAdd(0, L19_1._FnvHash.FnvHash_Impl_._new(FnvHash64.new("msg_sub199_list_01")))
    L19_1.MessageCommand.ContextMenuAdd(1, L19_1._FnvHash.FnvHash_Impl_._new(FnvHash64.new("msg_sub199_list_02")))
    local L3_2 = L19_1.MessageCommand.ContextMenuStart(true)
    L19_1.MessageCommand.MsgClose()
    L19_1.FieldObjectCommand.FObjMotionEnd(doctor, L19_1.MotionType.NPC_ONE_ACTION_TALK)
    L19_1.FieldObjectCommand.FObjMotionWait(doctor, L19_1.MotionType.NPC_ONE_ACTION_TALK)
    if L3_2 == 1 then
      L22_1.PlannerCommandUtility.plc_FObjChrMsg_Mtn(doctor, L19_1._FnvHash.FnvHash_Impl_._new(FnvHash64.new("msg_sub199_talk_03")), L19_1.MotionType.NONE, "sad")
      L22_1.PlannerCommandUtility.plc_FadeOutB(15)
      L19_1.FieldObjectCommand.FObjSetFacial(doctor, "normal")
      L19_1.CameraCommand.EvCameraEnd(1)
      return 0
    end
  end
  if L19_1.PokemonCommand.PokeIsPlayerPartyAndBoxFull() then
    if L1_2 == 0 then
      L22_1.PlannerCommandUtility.plc_FObjChrMsg_Mtn(doctor, L19_1._FnvHash.FnvHash_Impl_._new(FnvHash64.new("msg_sub199_talk_04")), L19_1.MotionType.NONE, "normal")
    end
    L22_1.PlannerCommandUtility.plc_FadeOutB(15)
    L19_1.FieldObjectCommand.FObjSetFacial(doctor, "normal")
    L19_1.CameraCommand.EvCameraEnd(0)
    return 0
  end
  L19_1.FieldObjectCommand.FObjSetFacial(doctor, "smile")
  if L1_2 == 1 then
    L22_1.PlannerCommandUtility.plc_FObjLookatCharaEnd(doctor, L19_1._FnvHash.FnvHash_Impl_._new(FnvHash64.new("PlayerObject")))
    L22_1.PlannerCommandUtility.plc_easyEvCamera_Normal(L19_1._FnvHash.FnvHash_Impl_._new(FnvHash64.new("PlayerObject")), doctor, 1.3, 40, 2, false)
  end
  local sel = ew:GetEventWork("WEVE_SELECTED_S3")
  local first, second = 2, 3
  if sel == 1 then
    first, second = 3, 1
  elseif sel == 2 then
    first, second = 2, 1
  end
  local flags = {"FEVE_SUB199_GET_KUSA", "FEVE_SUB199_GET_HONOO", "FEVE_SUB199_GET_MIZU"}
  local objs = {"area00_s01_poke_s3_kusa", "area00_s01_poke_s3_honoo", "area00_s01_poke_s3_mizu"}
  local monsList = {722, 155, 501}
  local pick = first
  if ew:CheckEventFlag(flags[first]) then
    pick = second
  end
  if ew:CheckEventFlag(flags[pick]) then
    ew:SetEventFlag("FEVE_SUB199_0000_END")
    L22_1.PlannerCommandUtility.plc_FadeOutB(15)
    L19_1.FieldObjectCommand.FObjSetFacial(doctor, "normal")
    L19_1.CameraCommand.EvCameraEnd(0)
    return 0
  end
  ew:SetEventFlag(flags[pick])
  local count = 0
  for i = 1, 3 do
    if ew:CheckEventFlag(flags[i]) then
      count = count + 1
    end
  end
  ew:SetEventWork("WEVE_SUB199_GET_POKE_COUNT", count)
  if L1_2 == 0 then
    L22_1.PlannerCommandUtility.plc_FObjChrMsg_Mtn(doctor, L19_1._FnvHash.FnvHash_Impl_._new(FnvHash64.new("msg_sub199_talk_02")), L19_1.MotionType.NPC_ONE_ACTION_NICE, "smile")
    L19_1.FieldObjectCommand.FObjMotionWait(doctor, L19_1.MotionType.NPC_ONE_ACTION_NICE)
  end
  local cs = L19_1._FnvHash.FnvHash_Impl_._new(FnvHash64.new("common_scr"))
  L19_1.MessageCommand.WordSetMonsName(1, monsList[pick])
  L19_1.MessageCommand.ExtraMsgLoad(cs, "script/common_scr.dat")
  L19_1.MessageCommand.ExtraMsgLoadWait(cs)
  L19_1.FieldObjectCommand.FObjResetLookAt(L19_1._FnvHash.FnvHash_Impl_._new(FnvHash64.new("PlayerObject")))
  L19_1.FieldObjectCommand.FObjEndLookAt(L19_1._FnvHash.FnvHash_Impl_._new(FnvHash64.new("PlayerObject")))
  L19_1.FieldObjectCommand.FObjSetFacial(L19_1._FnvHash.FnvHash_Impl_._new(FnvHash64.new("PlayerObject")), "unique1")
  if L1_2 == 0 then
    L22_1.PlannerCommandUtility.plc_easyEvCamera_Front(L19_1._FnvHash.FnvHash_Impl_._new(FnvHash64.new("PlayerObject")), 2, 0.9, -0.1)
  end
  L19_1.SoundCommand.PlayME("PLAY_ME_HA_EV_GET_POKE", false)
  L19_1.MessageCommand.SysMsgExtra(cs, L19_1._FnvHash.FnvHash_Impl_._new(FnvHash64.new("msg_common_pokeget_01")), 0, false)
  L19_1.SoundCommand.WaitME()
  L19_1.MessageCommand.MsgKeyWait()
  L19_1.MessageCommand.MsgClose()
  A0_2:EvCameraTerminate_Skip()
  L19_1.FieldObjectCommand.FObjSetFacial(doctor, "normal")
  L19_1.MessageCommand.ExtraMsgUnload(cs)
  L19_1.FieldObjectCommand.FObjSetVisible(L19_1._FnvHash.FnvHash_Impl_._new(FnvHash64.new(objs[pick])), false)
  if count >= 2 then
    ew:SetEventFlag("FEVE_SUB199_0000_END")
    L22_1.PlannerCommandUtility.plc_FadeOutB(15)
    L19_1.CameraCommand.EvCameraEnd(0)
  end
  return A0_2:MakeEventResult(pick)
end
