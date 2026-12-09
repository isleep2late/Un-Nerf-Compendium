local src = io.open(arg[1]):read("a")
src = src:gsub("^local L1_1, L19_1, L22_1\n", "local L1_1, L19_1, L22_1 = ...\n")
local works = {}
local full = false
local given = {}
local seed = 0
local bagfull = false
local bag = {}
FnvHash64 = { new = function(s) return s end }
Global = { GetSaveSystem = function() return { EventWork = function() return {
  GetEventWork = function(_, k) return works[k] or 0 end,
  SetEventWork = function(_, k, v) works[k] = v end,
  CheckEventFlag = function() return false end, SetEventFlag = function() end } end,
  Bag = function() return { IsAddItem = function(_, i, n, m) return not bagfull end,
    AddItemToLimit = function(_, i, n) bag[i] = (bag[i] or 0) + n return 0 end } end } end,
  GetFieldMessageWindowManager = function() return setmetatable({}, { __index = function() return function() end end }) end }
local nop = setmetatable({}, { __index = function() return function() return 0 end end })
local M = { _FnvHash = { FnvHash_Impl_ = { _new = function(x) return x end } },
  PokemonCommand = { PokeIsPlayerPartyAndBoxFull = function() return full end },
  MessageCommand = nop, SoundCommand = nop, FieldObjectCommand = nop,
  CommonCommand = { GetPublicRand = function(n) seed = (seed * 1103515245 + 12345) % 2147483648; return seed % n end } }
local f = assert(load(src, "body", "t"))(nil, M, nop)
local A = { GetTriggerWork = function() return 30 end, MakeEventResult = function(_, r) return r end }
local seen = {}
full = true
bagfull = true
for i = 1, 40 do
  assert(f(A) == 0)
end
assert((works.WEVE_SUB014_CLEAR_NPC_TALK or 0) == 0)
full = false
bagfull = false
local mons, itemcards = 0, 0
for i = 1, 16 do
  local before = works.WEVE_SUB014_CLEAR_NPC_TALK or 0
  local r = f(A)
  assert(works.WEVE_SUB014_CLEAR_NPC_TALK ~= before)
  if r == 0 then
    itemcards = itemcards + 1
  else
    assert(r >= 101 and r <= 111 and not seen[r], r)
    seen[r] = true
    mons = mons + 1
  end
end
assert(mons == 11 and itemcards == 5)
assert(f(A) == 0 and works.WEVE_SUB014_CLEAR_NPC_TALK == 65535)
local s = {}
for k, v in pairs(bag) do s[#s + 1] = k .. "x" .. v end
table.sort(s)
print("ok 11 Pokemon and 5 item cards, then none; mask", works.WEVE_SUB014_CLEAR_NPC_TALK, table.concat(s, " "))
