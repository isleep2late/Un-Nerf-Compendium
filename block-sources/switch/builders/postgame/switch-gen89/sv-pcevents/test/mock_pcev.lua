local hookfile = arg[1]
local MAGIC, N1, N2 = 0x4953324C50000000, 0x504345, 0x4953
local NONE, FULL, ACK, READY = 0xFFFF, 0xFFFE, 0xFFFD, 0xFFFC
local fails, n = 0, 0
local function check(t, ok) n = n + 1; print((ok and "ok   " or "FAIL ") .. t); if not ok then fails = fails + 1 end end
local rs = math.randomseed
local native, log, works, answer, masks, state, given, seeds
local function reset(o)
  native = o.native; log = {}; works = o.works or {}; answer = o.answer; masks = {}; state = o.state or READY; given = o.give or 5; seeds = {}
end
math.randomseed = function(a, b)
  seeds[#seeds + 1] = a
  if a == MAGIC and native then
    local op, w, v = (b >> 48) & 0xF, (b >> 32) & 0xFF, b & 0xFFFFFFFF
    local code = NONE
    if op == 1 then masks[w] = v; code = ACK elseif op == 3 then code = state elseif op == 2 then code = given; log[#log + 1] = "deliver" end
    return rs(N1 + code, N2)
  end
  return rs(a, b)
end
C10578806AC30DCA3 = { S971699EB064C6350 = { h = setmetatable({}, { __index = function(_, k) return works[k] end }) } }
c37452BA0 = { f8A7498B1 = function(k, v) works[k] = v end }
C9B54BC04DD492B6D = {
  S12FD376DC11712C8 = function(p) log[#log + 1] = "load " .. p end,
  SEC5605D9D6B5E309 = function(p) log[#log + 1] = "unload " .. p end,
  S7EE10575FE8DA205 = function(o, label, file, kind) log[#log + 1] = "ask " .. label .. " " .. file; return answer end,
  S9805E01B1172F70B = function(i, m) log[#log + 1] = "word " .. i .. " " .. m end,
  S6BD3B70E1664C014 = function(label, file) log[#log + 1] = "sys " .. label .. " " .. file end,
  S7C91080775560DF8 = function() log[#log + 1] = "close" end,
}
local function nurse(self) log[#log + 1] = "nurse" end
C3A4B7F869AB8A23C = { prototype = { FD8D5F3745B4B5174 = nurse } }
C3A4B82869AB8A755 = { prototype = setmetatable({}, { __index = C3A4B7F869AB8A23C.prototype }) }
reset({})
dofile(hookfile)
local function has(s) for _, l in ipairs(log) do if l == s then return true end end return false end
local function count(p) local c = 0 for _, l in ipairs(log) do if l:sub(1, #p) == p then c = c + 1 end end return c end
local talk = C3A4B7F869AB8A23C.prototype.FD8D5F3745B4B5174
check("the nurse method is wrapped on both classes", talk ~= nurse and rawget(C3A4B82869AB8A755.prototype, "FD8D5F3745B4B5174") ~= nil)
reset({ native = false }); talk({})
check("no module: only the nurse talks", #log == 1 and log[1] == "nurse")
check("no module: the script RNG is re-seeded away from the magic", seeds[#seeds] ~= MAGIC)
reset({ native = true, state = NONE }); talk({})
check("none remain: quiet", #log == 1)
reset({ native = true, state = FULL }); talk({})
check("boxes full: quiet, nothing delivered", #log == 1)
reset({ native = true, answer = false }); talk({})
check("No: asked, nothing delivered", count("ask ") == 1 and not has("deliver") and count("sys ") == 0)
reset({ native = true, answer = true, give = 37, works = { WEVT_IS2L_PCEV_0 = 3, WEVT_IS2L_PCEV_1 = 0x8000, WEVT_IS2L_PCEV_2 = 1 } }); talk({})
check("Yes: nurse first, then ask, deliver, name, message", log[1] == "nurse" and has("deliver") and count("word 1 ") == 1 and has("sys msg_common_pokeget_01 common_scr") and has("close"))
check("received bits sent before the query", masks[0] == 0x80000003 and masks[1] == 4 + 1 - 4)
check("card 37 marked in work 2 bit 5, old bits kept", works.WEVT_IS2L_PCEV_2 == (1 | (1 << 5)) and works.WEVT_IS2L_PCEV_0 == 3)
check("message file loaded and unloaded", count("load ") == 1 and count("unload ") == 1)
reset({ native = true, answer = true, give = NONE }); talk({})
check("deliver refused by the module: no message", has("deliver") and count("sys ") == 0)
local a = {}
for i = 1, 20 do reset({ native = true, state = NONE }); talk({}); a[math.random(0, 0xFFFFFFFF)] = true end
local k = 0 for _ in pairs(a) do k = k + 1 end
check("script RNG differs after each talk (" .. k .. "/20)", k >= 19)
print(fails == 0 and ("all " .. n .. " cases ok") or ("FAILED " .. fails)); os.exit(fails == 0 and 0 or 1)
