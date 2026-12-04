-- runs the LA Reverie LIVE hook under stock Lua 5.3.6 with a stand-in ArceusChallenge prototype and CommonCommand
local hookfile, casefile = arg[1], arg[2]
local halves = {}
CommonCommand = { GetPublicRand = function(n) assert(n == 65536); return table.remove(halves, 1) end }
local got, called
IS2L_LIVE_WRITE = function(name, party) got = party end
dofile(hookfile)
local proto = { ExecuteCallBattle = function(self, name, rank) called = name; return true end }
IS2L_REVERIE_INSTALL(proto)
for line in io.lines(casefile) do
  local name, seed = line:match("^(%S+) (%d+)$")
  seed = tonumber(seed); halves = { seed >> 16, seed & 0xFFFF }; got = nil; called = nil
  proto:ExecuteCallBattle(name, 5)
  local out = { name, seed, called }
  for _, m in ipairs(got or {}) do
    out[#out + 1] = table.concat({ m.Species, m.Form, m.Gender, m.Level, m.Nature, m.Move[1], m.Move[2], m.Move[3], m.Move[4],
      tostring(m.Mastered), m.IV, m.GV }, ",")
  end
  print(table.concat(out, " "))
end
