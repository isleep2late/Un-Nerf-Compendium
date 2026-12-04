-- runs the LIVE hook against stand-in game functions; reads cases "kind trid counter seed" from arg[2];
-- prints the carrier id and the party IS2L_LIVE_WRITE received, one line per battle.
local hookfile, casefile = arg[1], arg[2]
local works, NEXT = {}, 0
C10578806AC30DCA3 = { S971699EB064C6350 = { h = setmetatable({}, { __index = function(_, k) return works[k] end }) } }
c37452BA0 = { f8A7498B1 = function(k, v) works[k] = v end }
C91B01B95BE1E08A7 = { S68A52B972B3AE11E = function() end }
local called
local function orig(obj, trid) called = trid; return 2 end
C8CD510D3A2887FE4 = { S4D805526D04B788C = orig, SD6E344187E39D60F = orig, SF2802BC05A9206B2 = orig }
math.random = function(a, b) if b ~= nil then assert(a == 0 and b == 0xFFFFFFFF); return NEXT end return 1 end
local got
IS2L_LIVE_WRITE = function(carrier, party) got = { carrier, party } end
dofile(hookfile)
local bc = C8CD510D3A2887FE4
for line in io.lines(casefile) do
  local kind, trid, c, seed = line:match("^(%S+) (%S+) (%d+) (%d+)$")
  works = {}
  got = nil; NEXT = tonumber(seed)
  local counter = tonumber(c)
  -- the rematch counter is keyed by the leader, looked up through the hook's own table (set below by name)
  setmetatable(works, { __index = function(_, k) if k:find("^WEVT_IS2L_REMATCH_") then return counter end end })
  local f = (kind == "fh") and bc.SD6E344187E39D60F or bc.S4D805526D04B788C
  f("npc", trid, "env", "pos", 1)
  local out = { kind, trid, c, seed, got and got[1] or "-", called }
  if got then
    for _, m in ipairs(got[2]) do
      out[#out + 1] = table.concat({ m.DevId, m.FormId, m.Item, m.Level, m.Waza[1], m.Waza[2], m.Waza[3], m.Waza[4],
        m.GemType, m.Seikaku, m.Tokusei, m.Talent, m.Effort }, ",")
    end
  end
  print(table.concat(out, " "))
end
