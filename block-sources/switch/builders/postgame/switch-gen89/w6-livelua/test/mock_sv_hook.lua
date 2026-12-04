-- mock run of is2l_battle_hook.lua against stand-in game functions
local hookfile = arg[1]
local fails, n = 0, 0
local function check(t, ok) n = n + 1; print((ok and "ok   " or "FAIL ") .. t); if not ok then fails = fails + 1 end end
local calls, works, items, result
local function reset(r) calls = {}; works = {}; items = {}; result = r end
C10578806AC30DCA3 = { S971699EB064C6350 = { h = setmetatable({}, { __index = function(_, k) return works[k] end }) } }
c37452BA0 = { f8A7498B1 = function(k, v) works[k] = v end }
C91B01B95BE1E08A7 = { S68A52B972B3AE11E = function(i, c, o) items[#items + 1] = i end }
local function orig(name) return function(obj, trid, ...) calls[#calls + 1] = { name, trid, select(1, ...) }; return result end end
C8CD510D3A2887FE4 = { S4D805526D04B788C = orig("gym"), SD6E344187E39D60F = orig("tour"), SF2802BC05A9206B2 = orig("gen") }
math.randomseed(7)
dofile(hookfile)
local bc = C8CD510D3A2887FE4
reset(1); bc.S4D805526D04B788C("npc", "gym_kusa_leader_02", "gym_kusa_leader_02", "gym_kusa_btpos", 1)
check("gym rematch round 1 -> tier 0 team", calls[1][2]:match("^is2l_rm_brassius_0_%d$") ~= nil and calls[1][3] == "gym_kusa_leader_02")
check("win counts and gives TM020 (347)", works["WEVT_IS2L_REMATCH_brassius"] == 1 and items[1] == 347)
works["WEVT_IS2L_REMATCH_brassius"] = 2; calls = {}; items = {}
bc.S4D805526D04B788C("npc", "su2_bukatu_kusa", "su2_bukatu_kusa", "pos", 1)
check("club room rematch round 3 -> tier 1 (150)", calls[1][2]:match("^is2l_rm_brassius_1_%d$") ~= nil)
works["WEVT_IS2L_REMATCH_brassius"] = 9; calls = {}
bc.S4D805526D04B788C("npc", "gym_kusa_leader_02", "x", "pos", 1)
check("round 7+ -> top tier, counter capped", calls[1][2]:match("^is2l_rm_brassius_4_%d$") ~= nil and works["WEVT_IS2L_REMATCH_brassius"] == 9)
reset(2); bc.S4D805526D04B788C("npc", "gym_kusa_leader_02", "x", "pos", 1)
check("loss: no count, no TM", works["WEVT_IS2L_REMATCH_brassius"] == nil and #items == 0)
reset(1); bc.S4D805526D04B788C("npc", "su2_bukatu_zimen", "x", "pos", 1)
check("Rika (no TM): counted, nothing given", works["WEVT_IS2L_REMATCH_rika"] == 1 and #items == 0)
reset(1); bc.SD6E344187E39D60F("npc", "kihada_02", "env", "rival_c01_btpos", nil)
local fh = calls[1] and calls[1][2] or ""
check("tournament entrant -> hackmons team (" .. fh .. ")", (fh:match("^is2l_fh_dendra_%d$") ~= nil) or (FH_OFF == true))
check("tournament win: no rematch counter", next(works) == nil)
reset(1); bc.S4D805526D04B788C("npc", "area01_trainer", "x", "pos", 1)
check("other trainers untouched", calls[1][2] == "area01_trainer")
local seen = {}
for i = 1, 200 do reset(1); bc.SF2802BC05A9206B2(nil, "gym_mizu_leader_02"); seen[calls[1][2]] = true end
local k = 0; for _ in pairs(seen) do k = k + 1 end
check("random pick covers all 8 teams (" .. k .. ")", k == 8)
print(fails == 0 and ("all " .. n .. " cases ok") or ("FAILED " .. fails)); os.exit(fails == 0 and 0 or 1)
