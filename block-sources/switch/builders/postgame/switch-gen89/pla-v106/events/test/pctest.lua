local src = io.open(arg[1]):read("a")
src = src:gsub("^local L1_1, L19_1, L22_1\n", "local L1_1, L19_1, L22_1 = ...\n")
local works = {}
local full = false
local given = {}
local seed = 0
FnvHash64 = { new = function(s) return s end }
Global = { GetSaveSystem = function() return { EventWork = function() return {
  GetEventWork = function(_, k) return works[k] or 0 end,
  SetEventWork = function(_, k, v) works[k] = v end,
  CheckEventFlag = function() return false end, SetEventFlag = function() end } end } end }
local nop = setmetatable({}, { __index = function() return function() return 0 end end })
local M = { _FnvHash = { FnvHash_Impl_ = { _new = function(x) return x end } },
  PokemonCommand = { PokeIsPlayerPartyAndBoxFull = function() return full end },
  MessageCommand = nop, SoundCommand = nop, FieldObjectCommand = nop,
  CommonCommand = { GetPublicRand = function(n) seed = (seed * 1103515245 + 12345) % 2147483648; return seed % n end } }
local f = assert(load(src, "body", "t"))(nil, M, nop)
local A = { GetTriggerWork = function() return 30 end, MakeEventResult = function(_, r) return r end }
local seen = {}
full = true
assert(f(A) == 0 and (works.WEVE_SUB014_CLEAR_NPC_TALK or 0) == 0)
full = false
for i = 1, 11 do
  local r = f(A)
  assert(r >= 101 and r <= 111 and not seen[r], r)
  seen[r] = true
end
assert(f(A) == 0)
print("ok 11 distinct results, then none; mask", works.WEVE_SUB014_CLEAR_NPC_TALK)
