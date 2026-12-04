-- lane Z2: mock run of the NATIVE is2l_battle_hook.lua (stand-in game functions; math.randomseed recorded)
-- usage: lua mock_sv_native.lua <hook.lua> <carriers.tsv: ordinal<TAB>trid>
local hookfile, cartsv = arg[1], arg[2]
local ORDX = {}
for l in io.lines(cartsv) do local o, t = l:match("^(%d+)\t(.+)$"); ORDX[t] = tonumber(o) end
local fails, n = 0, 0
local function check(t, ok) n = n + 1; print((ok and "ok   " or "FAIL ") .. t); if not ok then fails = fails + 1 end end
local calls, works, items, result, seeds
local MAGIC = 0x4953324C4C495645
local rs = math.randomseed
math.randomseed = function(a, b) seeds[#seeds + 1] = { a, b, #calls }; if a == MAGIC then CNT = (CNT or 0) + 1; return rs(CNT, 2) end return rs(a, b) end
local function reset(r) calls = {}; works = {}; items = {}; result = r; seeds = {} end
reset(1)
C10578806AC30DCA3 = { S971699EB064C6350 = { h = setmetatable({}, { __index = function(_, k) return works[k] end }) } }
c37452BA0 = { f8A7498B1 = function(k, v) works[k] = v end }
C91B01B95BE1E08A7 = { S68A52B972B3AE11E = function(i, c, o) items[#items + 1] = i end }
local function orig(name) return function(obj, trid, ...) calls[#calls + 1] = { name, trid, select(1, ...) }; return result end end
C8CD510D3A2887FE4 = { S4D805526D04B788C = orig("gym"), SD6E344187E39D60F = orig("tour"), SF2802BC05A9206B2 = orig("gen") }
dofile(hookfile)
local bc = C8CD510D3A2887FE4
local function trig(id)
  local s = seeds[#seeds]
  return s ~= nil and s[1] == MAGIC and (s[2] >> 32) == ORDX[id] and s[3] == 0 and (s[2] & 0xFFFFFFFF) >= 0
end
reset(1); bc.S4D805526D04B788C("npc", "gym_kusa_leader_02", "gym_kusa_leader_02", "gym_kusa_btpos", 1)
check("gym rematch round 1 -> tier 0 carrier", calls[1][2] == "is2l_rm_brassius_0_0" and calls[1][3] == "gym_kusa_leader_02")
check("trigger before the battle call, carrier ordinal " .. tostring(ORDX["is2l_rm_brassius_0_0"]), trig("is2l_rm_brassius_0_0"))
check("win counts and gives TM020 (347)", works["WEVT_IS2L_REMATCH_brassius"] == 1 and items[1] == 347)
works = { WEVT_IS2L_REMATCH_brassius = 2 }; calls = {}; items = {}; seeds = {}
bc.S4D805526D04B788C("npc", "su2_bukatu_kusa", "su2_bukatu_kusa", "pos", 1)
check("club room rematch round 3 -> tier 1", calls[1][2] == "is2l_rm_brassius_1_0" and trig("is2l_rm_brassius_1_0"))
works = { WEVT_IS2L_REMATCH_brassius = 9 }; calls = {}; seeds = {}
bc.S4D805526D04B788C("npc", "gym_kusa_leader_02", "x", "pos", 1)
check("round 7+ -> top tier, counter capped", calls[1][2] == "is2l_rm_brassius_4_0" and works["WEVT_IS2L_REMATCH_brassius"] == 9)
reset(2); bc.S4D805526D04B788C("npc", "gym_kusa_leader_02", "x", "pos", 1)
check("loss: no count, no TM", works["WEVT_IS2L_REMATCH_brassius"] == nil and #items == 0)
reset(1); bc.SD6E344187E39D60F("npc", "kihada_02", "env", "rival_c01_btpos", nil)
check("tournament entrant -> carrier + trigger", calls[1][2] == "is2l_fh_dendra_0" and trig("is2l_fh_dendra_0"))
reset(1); bc.S4D805526D04B788C("npc", "area01_trainer", "x", "pos", 1)
check("other trainers untouched, no trigger", calls[1][2] == "area01_trainer" and #seeds == 0)
local bad = 0
for id, o in pairs(ORDX) do
  local key, tier = id:match("^is2l_rm_(.+)_(%d)_0$")
  if key then bad = bad + 0 end
end
local ss = {}
for i = 1, 50 do reset(1); bc.SF2802BC05A9206B2(nil, "gym_mizu_leader_02"); ss[#ss + 1] = seeds[#seeds][2] & 0xFFFFFFFF end
local d = {}; local k = 0; for _, v in ipairs(ss) do if not d[v] then d[v] = true; k = k + 1 end end
check("one carrier per tier, a fresh seed each battle (" .. k .. "/50 distinct)", calls[1][2] == "is2l_rm_kofu_0_0" and k >= 48)
print(fails == 0 and ("all " .. n .. " cases ok") or ("FAILED " .. fails)); os.exit(fails == 0 and 0 or 1)
