-- livegen.lua - in-game hackmons team generator, Lua 5.3/5.4 port of livegen.c (SPEC.md).
-- Same table blob, same seed stream, same bytes. For script-driven games (Legends: Arceus, Scarlet/Violet).
-- Usage: local LG = require("livegen"); local n, out = LG.generate(tableBlobString, requestString, seedOrNil)
--   out is a string of n * 40 bytes (member layout in livegen.h / SPEC.md); n < 0 is an error.
-- Every loop is bounded by a table count or a small constant; integers only (Lua 5.3+ 64-bit integers).
local LG = {}
local NONE, M16, M32 = 0xFF, 0xFFFF, 0xFFFFFFFF
local SP_REC, MV_REC = 28, 6
local sbyte, schar, concat = string.byte, string.char, table.concat

local function popcnt(x)
  local n = 0
  for _ = 1, 32 do n = n + (x & 1); x = x >> 1 end
  return n
end

local function jitter(key, i)
  local h = (key ~ i) & M16
  h = h ~ ((h << 7) & M16)
  h = h ~ (h >> 9)
  h = h ~ ((h << 8) & M16)
  return ((((h ~ (h >> 8)) & 0xFF) * 41) >> 8)
end

function LG.generate(T, Q, seed)
  if T:sub(1, 4) ~= "LGT1" then return -1, "" end
  local function b(o) return sbyte(T, o + 1) end
  local function w(o) local x, y = sbyte(T, o + 1, o + 2); return x | (y << 8) end
  local function d(o) local x, y, z, v = sbyte(T, o + 1, o + 4); return x | (y << 8) | (z << 16) | (v << 24) end
  local function qb(o) return sbyte(Q, o + 1) end
  local function qw(o) local x, y = sbyte(Q, o + 1, o + 2); return x | (y << 8) end

  local gen, flags, nt, iv, ev = b(4), b(5), b(6), b(7), w(8)
  local nsp, nmv, ndmg = w(10), w(12), w(14)
  local osp, omv, ochart, ose, otid, oit, oab, oex = w(16), w(18), w(20), w(22), w(24), w(26), w(28), w(30)
  local s = seed
  if s == nil then s = qb(8) | (qb(9) << 8) | (qb(10) << 16) | (qb(11) << 24) end
  s = s & M32
  if s == 0 then s = 0x6C8E9CF5 end

  local function next32()
    local x = s
    x = x ~ ((x << 13) & M32)
    x = x ~ (x >> 17)
    x = x ~ ((x << 5) & M32)
    s = x
    return x
  end
  local function rand_below(n) return (((next32() >> 16) * n) & M32) >> 16 end
  for _ = 1, 8 do next32() end -- warm-up: spreads nearby seeds apart

  local function sp(i, f) return b(osp + i * SP_REC + f) end
  local function sp16(i, f) return w(osp + i * SP_REC + f) end
  local function mv(i, f) return b(omv + i * MV_REC + f) end
  local function eff(a, dd) return b(ochart + a * nt + dd) end
  local function se(t) return d(ose + 4 * t) end
  local function tid(i) return b(otid + i) end
  local function has_type(i, t) return t ~= NONE and (sp(i, 2) == t or sp(i, 3) == t) end
  local function type_index(gid)
    if gid == NONE then return NONE end
    for i = 0, nt - 1 do if tid(i) == gid then return i end end
    return 0xFE
  end

  local mewtwo, mew = M16, M16
  if flags & 128 ~= 0 then mewtwo, mew = w(oex), w(oex + 2) end
  local used, nused = {}, 0
  local titems = {}
  local prim = {}
  for i = 0, 31 do prim[i] = 0 end
  local out, nmem = {}, 0
  local exsp, exit = {}, {}
  for i = 0, math.min(qb(6), 6) - 1 do exsp[#exsp + 1] = qw(12 + 2 * i) end
  for i = 0, math.min(qb(7), 6) - 1 do exit[#exit + 1] = qw(24 + 2 * i) end

  local function is_used(idx)
    local id = sp16(idx, 0)
    for i = 1, nused do if used[i] == idx or sp16(used[i], 0) == id then return true end end
    for i = 1, #exsp do if exsp[i] == id then return true end end
    return false
  end
  local function mark_used(idx) if nused < 18 then nused = nused + 1; used[nused] = idx end end

  local pk, pt, nomew, win, role_f, primcap, strong = 2, NONE, false, 0, NONE, false, false
  local function sel(a, t, nm, wn) pk, pt, nomew, win, role_f, primcap = a, t, nm, wn, NONE, false end
  local function in_pool(i)
    if nomew and (i == mewtwo or i == mew) then return false end
    if pk == 0 then return has_type(i, pt) end
    if pk == 1 then return not has_type(i, pt) end
    return true
  end
  local function setup_pool()
    local n, c = 0, 0
    for i = 0, nsp - 1 do
      if in_pool(i) then n = n + 1; if sp(i, 12) & 0x80 ~= 0 then c = c + 1 end end
    end
    strong = c >= 12
    return n
  end
  local function scan(want)
    local pos, k = 0, 0
    for i = 0, nsp - 1 do
      if pos >= win then break end
      if in_pool(i) and not (strong and sp(i, 12) & 0x80 == 0) then
        pos = pos + 1
        if not is_used(i) and not (role_f ~= NONE and (sp(i, 12) & 3) ~= role_f)
            and not (primcap and prim[sp(i, 2)] >= 2) then
          if k == want then return i end
          k = k + 1
        end
      end
    end
    if want == M16 then return k end
    return M16
  end
  local function pick()
    local k = scan(M16)
    if k == 0 then return M16 end
    return scan(rand_below(k))
  end

  local function build_member(spi, shown, ty, stab, mflags)
    local o = {}
    for i = 0, 39 do o[i] = 0 end
    local function put16(off, v) o[off] = v & 0xFF; o[off + 1] = (v >> 8) & 0xFF end
    local key = next32() >> 16
    local role = sp(spi, 12) & 3
    local cls = ({1, 2, 3, 4})[role + 1]
    local alt = ({0, 0, 4, 3})[role + 1]
    local status = M16
    for _, c in ipairs({cls, alt}) do
      if c == 0 then break end
      local k = 0
      for mi = ndmg, nmv - 1 do if mv(mi, 4) == c then k = k + 1 end end
      if k > 0 then
        local n = rand_below(k < 2 and k or 2)
        for mi = ndmg, nmv - 1 do
          if mv(mi, 4) == c then
            if n == 0 then status = mi; break end
            n = n - 1
          end
        end
        break
      end
    end
    local natt = status ~= M16 and 3 or 4
    local weak = 0
    for a = 0, nt - 1 do
      local up, down, immune = 0, 0, false
      for j = 1, 2 do
        if ty[j] ~= NONE then
          local c = eff(a, ty[j])
          if c == 3 then immune = true end
          if c == 1 then up = up + 1 end
          if c == 2 then down = down + 1 end
        end
      end
      if not immune and up > down then weak = weak | (1 << a) end
    end
    local chosen, nch, usedt, cov = {}, 0, 0, 0
    local function is_chosen(mi)
      for i = 1, nch do if chosen[i] == mi then return true end end
      return false
    end
    local function take(mi)
      nch = nch + 1; chosen[nch] = mi
      local t = mv(mi, 2)
      usedt = usedt | (1 << t); cov = cov | se(t)
    end
    local atk, spa = sp(spi, 5), sp(spi, 7)
    local function is_stab(t) return t == stab[1] or t == stab[2] or t == stab[3] end
    local function jv(mi)
      local stat = mv(mi, 3) == 0 and atk or spa
      local v = (mv(mi, 4) * stat) >> 1
      if is_stab(mv(mi, 2)) then v = v + (v >> 1) end
      return (v * (236 + jitter(key, mi))) >> 8
    end
    for i = 1, 3 do
      if nch >= natt then break end
      local t = stab[i]
      if t ~= NONE then
        local best, bv = M16, 0
        for mi = 0, ndmg - 1 do
          if mv(mi, 2) == t and not is_chosen(mi) then
            local v = jv(mi)
            if v > bv then best, bv = mi, v end
          end
        end
        if best ~= M16 then take(best) end
      end
    end
    while nch < natt do
      local best, bs = M16, 0
      for mi = 0, ndmg - 1 do
        local t = mv(mi, 2)
        if not is_chosen(mi) and (usedt >> t) & 1 == 0 then
          local g = se(t) & ~cov & M32
          local sc = (jv(mi) * (4 + popcnt(g) + popcnt(g & weak))) & M32
          if sc > bs then best, bs = mi, sc end
        end
      end
      if best == M16 then break end
      take(best)
    end
    while nch < natt do
      local best, bv = M16, 0
      for mi = 0, ndmg - 1 do
        if not is_chosen(mi) then
          local v = jv(mi)
          if v > bv then best, bv = mi, v end
        end
      end
      if best == M16 then break end
      take(best)
    end
    if status ~= M16 then nch = nch + 1; chosen[nch] = status end
    for mi = ndmg, nmv - 1 do
      if nch >= 4 then break end
      if not is_chosen(mi) then nch = nch + 1; chosen[nch] = mi end
    end
    local wp, ws, bw, bt = 0, 0, 0, NONE
    for i = 1, nch do
      local mi = chosen[i]
      local c = mv(mi, 3)
      if c ~= 2 then
        local wv = mv(mi, 4) * (c == 0 and atk or spa) * (is_stab(mv(mi, 2)) and 3 or 2)
        if c == 0 then if wv > wp then wp = wv end else if wv > ws then ws = wv end end
        if wv > bw then bw, bt = wv, mv(mi, 2) end
      end
    end
    local physical = wp > ws or (wp == ws and atk >= spa)
    put16(0, sp16(shown, 0)); put16(2, sp16(spi, 0))
    o[4] = tid(ty[1]); o[5] = tid(ty[2] ~= NONE and ty[2] or ty[1])
    for i = 1, 4 do put16(4 + 2 * i, i <= nch and w(omv + chosen[i] * MV_REC) or 0) end
    o[22], o[23], o[25] = role, mflags, iv
    put16(26, ev)
    o[38] = sp(shown, 13)
    o[20], o[21], o[24] = NONE, NONE, NONE
    if flags & 1 ~= 0 then
      local nh, ntl, av = b(oit), b(oit + 1), b(oit + 2)
      local avid = av ~= NONE and w(oit + 4 + 2 * av) or 0
      local lim = (qb(4) & 2 ~= 0) and 1 or 2
      local allatk = true
      for i = 1, nch do if mv(chosen[i], 3) == 2 then allatk = false end end
      local opts = {}
      local function consider(id, ok)
        if id == 0 or not ok or #opts >= 24 then return end
        for _, x in ipairs(opts) do if x == id then return end end
        for _, x in ipairs(exit) do if x == id then return end end
        local c = 0
        for _, x in ipairs(titems) do if x == id then c = c + 1 end end
        if c >= lim then return end
        opts[#opts + 1] = id
      end
      for j = 0, nh - 1 do local id = w(oit + 4 + 2 * j); consider(id, id ~= avid or allatk) end
      for i = 1, 3 do
        local t = stab[i]
        if t ~= NONE then
          local has = false
          for y = 1, nch do local mi = chosen[y]; if mv(mi, 3) ~= 2 and mv(mi, 2) == t then has = true end end
          if has then
            for y = 0, 1 do consider(w(oit + 4 + 2 * (nh + ntl) + 4 * t + 2 * y), true) end
          end
        end
      end
      for j = 0, ntl - 1 do local id = w(oit + 4 + 2 * (nh + j)); consider(id, id ~= avid or allatk) end
      if #opts > 0 then
        local id = opts[rand_below(#opts < 4 and #opts or 4) + 1]
        put16(14, id)
        if #titems < 6 then titems[#titems + 1] = id end
      end
    end
    if flags & 4 ~= 0 then
      local np, ns = b(oab), b(oab + 1)
      local n = physical and np or ns
      if n > 0 then put16(16, w(oab + 2 + 2 * ((physical and 0 or np) + rand_below(n)))) end
    elseif flags & 2 ~= 0 then
      local own, n = {}, 0
      for i = 0, 2 do own[i] = sp16(spi, 20 + 2 * i); if own[i] ~= 0 then n = n + 1 end end
      if n > 0 then put16(16, own[rand_below(n)]) end
    end
    if flags & 2 ~= 0 then
      put16(18, sp16(spi, physical and 14 or 18))
      o[20] = sp(spi, physical and 16 or 17)
    end
    if flags & 8 ~= 0 then
      local fast = sp(spi, 9) >= 70
      local hi, lo = math.max(wp, ws), math.min(wp, ws)
      local mixed = hi > 0 and lo * 5 >= hi * 3
      if mixed then
        o[21] = physical and (fast and 11 or 1) or (fast and 14 or 16)
      else
        o[21] = physical and (fast and 13 or 3) or (fast and 10 or 15)
      end
    end
    if flags & 16 ~= 0 then
      local tera
      if bt ~= NONE and role < 2 and popcnt(weak) < 4 then
        tera = bt
      else
        local scores, bs, bestt = {}, -1000, 0
        for t = 0, nt - 1 do
          local sc = 0
          for a = 0, nt - 1 do
            local c = eff(a, t)
            if c == 1 then sc = sc - 3 end
            if c >= 2 then sc = sc + 1; if (weak >> a) & 1 == 1 then sc = sc + 2 end end
          end
          if t == bt then sc = sc + 1 end
          scores[t] = sc
          if sc > bs then bs, bestt = sc, t end
        end
        local near, nsc = NONE, -1000
        for t = 0, nt - 1 do
          local own = false
          for i = 1, nch do local mi = chosen[i]; if mv(mi, 3) ~= 2 and mv(mi, 2) == t then own = true end end
          if own and scores[t] >= bs - 2 and scores[t] > nsc then near, nsc = t, scores[t] end
        end
        tera = near ~= NONE and near or bestt
      end
      o[24] = tid(tera)
    end
    if mflags & 1 ~= 0 then
      local lv = qb(5); if lv == 0 then lv = 100 end
      local fs = {4, 5, 6, 9, 7}
      for i = 1, 5 do
        local x = ((sp(spi, fs[i]) + 15) * 2 + 63) * lv
        local q = x // 100 + (i == 1 and lv + 10 or 5)
        if q > 999 then q = 999 end
        put16(26 + 2 * i, q)
      end
    end
    local bytes = {}
    for i = 0, 39 do bytes[i + 1] = schar(o[i]) end
    nmem = nmem + 1
    out[nmem] = concat(bytes)
  end

  local function own_member(idx, mflags)
    local t1, t2 = sp(idx, 2), sp(idx, 3)
    mark_used(idx)
    build_member(idx, idx, {t1, t2}, {t1, t2, NONE}, mflags)
  end

  local size = qb(3)
  if size < 1 or size > 6 then return -2, "" end
  local theme, partner = type_index(qb(1)), type_index(qb(2))
  if theme == 0xFE then return -2, "" end
  if partner == 0xFE then partner = NONE end
  local gen1d = (flags & 128 ~= 0) and (qb(4) & 1 ~= 0)

  if qb(0) == 1 then
    sel(2, NONE, false, 300); setup_pool()
    for _ = 1, size do
      local idx = pick()
      if idx == M16 then break end
      own_member(idx, 0)
    end
    return nmem, concat(out)
  end
  if theme ~= NONE then
    sel(0, theme, false, 30)
    local pool = setup_pool()
    local plan = {0, 0, 1, 1, 2, 3}
    for i = 1, size do
      role_f = plan[i]
      local ok = scan(M16) > 0
      if not ok then
        for a = 0, 3 do role_f = a; if scan(M16) > 0 then ok = true; break end end
      end
      if not ok then break end
      local idx = pick()
      own_member(idx, (gen >= 2 and pool < 6 and sp(idx, 3) ~= NONE) and 4 or 0)
    end
    role_f = NONE
    if nmem < size and gen1d then
      local j = 0
      while nmem < size and j < 6 do
        local sprite = M16
        for tier = 0, 2 do
          if sprite ~= M16 then break end
          local skip = false
          if tier == 0 then sel(0, theme, true, M16)
          elseif tier == 1 then
            if partner == NONE or partner == theme then skip = true else sel(0, partner, true, M16) end
          else sel(2, NONE, true, M16) end
          if not skip then
            strong = false
            if tier == 1 then
              local el = {}
              for x = 0, nsp - 1 do
                if in_pool(x) and not has_type(x, theme) and not is_used(x) then el[#el + 1] = x end
              end
              if #el > 0 then sprite = el[rand_below(#el) + 1] end
            else
              sprite = pick()
            end
          end
        end
        local base = (j & 1 == 1) and mew or mewtwo
        if sprite == M16 then sprite = base end
        local st1, st2 = sp(sprite, 2), sp(sprite, 3)
        local other
        if partner ~= NONE and partner ~= theme and has_type(sprite, partner) then other = partner
        elseif st1 ~= theme then other = st1
        elseif st2 ~= NONE and st2 ~= theme then other = st2
        elseif partner ~= theme then other = partner
        else other = NONE end
        mark_used(sprite)
        build_member(base, sprite, {theme, other}, {theme, other, NONE}, 1)
        j = j + 1
      end
    elseif nmem < size then
      local need = size - nmem
      sel(1, theme, false, need + 4); setup_pool()
      for _ = 1, need do
        local idx = pick()
        if idx == M16 then break end
        local t1, t2 = sp(idx, 2), sp(idx, 3)
        mark_used(idx)
        build_member(idx, idx, {t1, t2}, {theme, t1, t2}, 2)
      end
    end
    return nmem, concat(out)
  end
  local n = gen1d and (1 + rand_below(2)) or size
  if n > size then n = size end
  sel(2, NONE, gen1d, 40); setup_pool()
  for _ = 1, n do
    primcap = true
    if scan(M16) == 0 then primcap = false end
    local idx = pick()
    if idx == M16 then break end
    prim[sp(idx, 2)] = prim[sp(idx, 2)] + 1
    own_member(idx, 0)
  end
  primcap = false
  if gen1d then
    local nr = b(oex + 4)
    local riv = {}
    for x = 0, nr - 1 do riv[x + 1] = w(oex + 5 + 2 * x) end
    local usedp = 0
    for i = 1, nmem do usedp = usedp | (1 << sp(used[i], 2)) end
    local j = 0
    while nmem < size and j < 6 do
      local free = {}
      for _, x in ipairs(riv) do if not is_used(x) then free[#free + 1] = x end end
      local sprite
      if #free > 0 then sprite = free[rand_below(#free) + 1] else sprite = riv[rand_below(nr) + 1] end
      local ft = {}
      for x = 0, nt - 1 do if (usedp >> x) & 1 == 0 then ft[#ft + 1] = x end end
      local a
      if #ft > 0 then a = ft[rand_below(#ft) + 1] else a = rand_below(nt) end
      usedp = usedp | (1 << a)
      local nth = rand_below(nt - 1)
      local bb = nth < a and nth or nth + 1
      local base = (j & 1 == 1) and mew or mewtwo
      mark_used(sprite)
      build_member(base, sprite, {a, bb}, {a, bb, NONE}, 1)
      j = j + 1
    end
  end
  return nmem, concat(out)
end

return LG
