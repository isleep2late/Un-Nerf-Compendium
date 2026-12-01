import hashlib, re, sys

BAD_NAME = {0x00: "<NULL>", 0x49: "<PAGE>", 0x4B: "<_CONT>", 0x4C: "<SCROLL>", 0x4E: "<NEXT>", 0x4F: "<LINE>", 0x51: "<PARA>", 0x55: "<CONT>", 0x57: "<DONE>", 0x58: "<PROMPT>", 0x59: "<TARGET>", 0x5A: "<USER>", 0x5F: "<DEXEND>"}
STONES = {0x0A: "MOON", 0x20: "FIRE", 0x21: "THUNDER", 0x22: "WATER", 0x2F: "LEAF"}
CRY_MAX = 0x25
AUDIO_BANKS = (0x02, 0x08, 0x1F)

SAFE_LISTS = {
    "midori": [0xF8],
    "ao": [0xC0, 0xCE],
    "red": [],
    "green": [],
    "blue": [0xF8],
}

HELD_OUT = {"red": [0xC9, 0xDA, 0xFE], "green": [0xC9, 0xDA, 0xFE]}

SERIAL_BYTES = {0xFD: "serial preamble byte", 0xFE: "serial no-data byte"}

def P(s):
    out = b""
    for t in s.split():
        out += b"(.)" if t == "??" else re.escape(bytes([int(t, 16)]))
    return re.compile(out, re.S)

def one(d, pat, what):
    ms = list(P(pat).finditer(d))
    if len(ms) != 1:
        raise Exception("%s: %d matches" % (what, len(ms)))
    return ms[0]

def w(m, i):
    return m.group(i)[0] | m.group(i + 1)[0] << 8

def find_tables(d):
    T = {}
    m = one(d, "C5 E5 FA ?? ?? 3D 21 ?? ?? 06 00 4F 09 7E EA ?? ?? E1 C1 C9", "IndexToPokedex")
    T["PokedexOrder"] = (m.start() // 0x4000, w(m, 3))
    m = one(d, "3D 4F 06 00 21 ?? ?? 09 09 09 3E ??", "GetCryData")
    T["CryData"] = (m.group(3)[0], w(m, 1))
    ms = list(P("21 ?? ?? 06 00 FA ?? ?? 3D 87 CB 10 4F 09 2A 66 6F").finditer(d)) + list(P("21 ?? ?? 06 00 FA ?? ?? 3D 4F 09 09 2A 66 6F").finditer(d))
    assert len(ms) >= 1
    T["EvosMovesPointerTable"] = (ms[0].start() // 0x4000, w(ms[0], 1))
    m = one(d, "21 ?? ?? FA ?? ?? 3D 5F 16 00 19 19 2A 5F 56", "ShowPokedexData")
    T["PokedexEntryPointers"] = (m.start() // 0x4000, w(m, 1))
    m = one(d, "FA ?? ?? 3D 01 1C 00 21 ?? ?? CD ?? ?? 11 ?? ?? 01 1C 00 CD", "GetMonHeader")
    hdr = m.start()
    seg = d[hdr - 60:hdr]
    mm = re.search(rb"\xF5\x3E(.)", seg, re.S)
    T["BaseStats"] = (mm.group(1)[0], w(m, 3))
    T["GetMonHeader"] = hdr
    ms = list(P("3D 21 ?? ?? 0E ?? 06 00 CD").finditer(d))
    ms = [x for x in ms if x.group(3)[0] in (5, 10)]
    T["_namecands"] = [(x.start(), w(x, 1), x.group(3)[0]) for x in ms]
    ms = [x for x in P("2A FA ?? ?? 47 FE ?? 3E ?? 28").finditer(d)] + [x for x in P("7E EA ?? ?? FA ?? ?? 47 FE ?? 3E ?? 28").finditer(d)]
    chains = []
    for x in ms:
        q = x.start() + (4 if d[x.start()] == 0x2A else 8)
        rules = []
        while True:
            if d[q] == 0xFE and d[q + 2] == 0x3E and d[q + 4] in (0x28, 0x38):
                rules.append(("eq" if d[q + 4] == 0x28 else "lt", d[q + 1], d[q + 3]))
                q += 6
                if d[q] == 0x78:
                    q += 1
                    continue
                if d[q] == 0x3E:
                    rules.append(("else", None, d[q + 1]))
                    break
                break
            else:
                break
        if len(rules) >= 4 and rules[-1][0] == "else":
            chains.append((x.start(), rules))
    assert len(chains) == 1
    T["PicRules"] = chains[0][1]
    mb = list(P("21 ?? ?? 11 ?? ?? 01 1C 00 3E ?? CD").finditer(d[hdr:hdr + 120]))
    T["MewBaseStats"] = (mb[0].group(5)[0], w(mb[0], 1)) if mb else None
    return T

def audio_headers(d):
    out = {}
    for b in AUDIO_BANKS:
        s = b * 0x4000
        hs = set((x.group(1)[0] | x.group(1)[1] << 8) for x in re.finditer(rb"\x29\x19\x11(..)\x19", d[s:s + 0x4000], re.S))
        assert len(hs) == 1, (hex(b), hs)
        base = hs.pop()
        assert d[s + base - 0x4000:s + base - 0x4000 + 3] == b"\xff\xff\xff", hex(b)
        starts = []
        i = 1
        while i <= 0xFF:
            e = s + base - 0x4000 + 3 * i
            b0 = d[e]
            n = (b0 >> 6) + 1
            ok = i + n - 1 <= 0xFF
            for k in range(n):
                if not ok:
                    break
                c = d[e + 3 * k]
                p = d[e + 3 * k + 1] | d[e + 3 * k + 2] << 8
                if (c & 0x30) or (c & 0x0F) > 7 or (k and c >> 6) or not (0x4000 <= p < 0x8000):
                    ok = False
            if not ok:
                break
            starts.append(i)
            i += n
        out[b] = {"base": base, "starts": starts, "end": i}
    return out

def analyse(d, kind, T=None):
    if T is None:
        T = find_tables(d)
    jp = kind == "jp"
    def rom(bank, addr):
        if addr < 0x4000:
            return addr
        if addr < 0x8000:
            return bank * 0x4000 + addr - 0x4000
        return None
    def rd(bank, addr, n=1):
        out = []
        for k in range(n):
            a = rom(bank, (addr + k) & 0xFFFF)
            out.append(None if a is None else d[a])
        return out
    if jp:
        m = list(P("3D 21 ?? ?? 01 05 00 CD").finditer(d[:0x80000]))[0]
        nb = d[m.start() - 7]
        assert d[m.start() - 8] == 0x3E
        names = (nb, w(m, 1))
        NL = 5
    else:
        mm0 = T["_namecands"][0]
        NL = 10
        a = mm0[0]
        seg = d[a - 30:a]
        mm = list(re.finditer(rb"\x3E(.)\xE0\xB8", seg, re.S))
        nb = mm[-1].group(1)[0] if mm else None
        if nb is None:
            mm = list(re.finditer(rb"\x3E(.)", seg, re.S))
            nb = mm[-1].group(1)[0]
        names = (nb, mm0[1])
    gh = T["GetMonHeader"]
    ghs = d[gh - 80:gh]
    special = set()
    for sid in (0xB6, 0xB7, 0xB8):
        if bytes([0xFE, sid]) in ghs:
            special.add(sid)
    mewspecial = T.get("MewBaseStats") is not None
    ob, oa = T["PokedexOrder"]
    bb, ba = T["BaseStats"]
    cb, ca = T["CryData"]
    eb, ea = T["EvosMovesPointerTable"]
    pb, pa = T["PokedexEntryPointers"]
    nreal = 151 if not mewspecial else 150
    bad = [k for k in range(nreal) if rd(bb, ba + 28 * k)[0] != k + 1]
    assert not bad
    def picbank(i):
        for kind_, v, b in T["PicRules"]:
            if kind_ == "eq" and i == v:
                return b
            if kind_ == "lt" and i < v:
                return b
            if kind_ == "else":
                return b
    order = [rd(ob, oa + ((i - 1) & 255))[0] for i in range(256)]
    realidx = {i for i in range(1, 191) if 1 <= order[i] <= 151}
    assert len(realidx) == 151
    real_by_dex = {order[i]: i for i in realidx}
    audio = audio_headers(d)
    def evolve(p, mode, item=None):
        h = p
        steps = 0
        while steps < 64:
            steps += 1
            t = rd(eb, h)[0]
            h += 1
            if t is None:
                return ("RAM", None)
            if t == 0:
                return None
            if t == 3:
                if mode != "trade":
                    h += 2
                    continue
                lv = rd(eb, h)[0]
                h += 1
                if lv is None or 100 < lv:
                    return None
                return ("trade", rd(eb, h)[0])
            if mode == "trade":
                return None
            if t == 2:
                it = rd(eb, h)[0]
                h += 1
                if it != item:
                    h += 2
                    continue
                lv = rd(eb, h)[0]
                h += 1
                if lv is None or 100 < lv:
                    h += 1
                    continue
                return ("stone", rd(eb, h)[0])
            return None
        return ("loop", None)
    res = {}
    for i in range(256):
        if i in realidx:
            continue
        r = dict(idx=i, hex="%02X" % i)
        dex = order[i]
        r["dex"] = dex
        reasons = []
        if i == 0:
            reasons.append("index 0")
        if i == 0xFF:
            reasons.append("index $FF is the species list terminator")
        if i in SERIAL_BYTES:
            reasons.append("index $%02X is the link %s" % (i, SERIAL_BYTES[i]))
        if i in special:
            reasons.append("fossil/ghost special")
        hb = rd(bb, (ba + ((dex - 1) & 255) * 28) & 0xFFFF, 28)
        r["realheader"] = (1 <= dex <= nreal and hb[0] == dex)
        if not r["realheader"]:
            reasons.append("Pokedex number %d has no real header" % dex)
        r["real_species"] = real_by_dex.get(dex) if r["realheader"] else None
        fp = hb[11] | hb[12] << 8 if None not in hb[11:13] else None
        bp = hb[13] | hb[14] << 8 if None not in hb[13:15] else None
        pk = picbank(i)
        r["picbank"] = pk
        for lab, ptr in (("front", fp), ("back", bp)):
            v = rd(pk, ptr)[0] if ptr is not None else None
            if v is None:
                r[lab + "dim"] = None
                reasons.append("%s sprite pointer reads RAM" % lab)
                continue
            wdt, hgt = v >> 4, v & 15
            r[lab + "dim"] = (wdt, hgt)
            if not (1 <= wdt and 1 <= hgt and wdt * hgt <= 49):
                reasons.append("%s sprite %dx%d" % (lab, wdt, hgt))
        if r["realheader"] and not (1 <= hb[10] >> 4 <= 7 and 1 <= hb[10] & 15 <= 7):
            reasons.append("header sprite size %02X" % hb[10])
        cry = rd(cb, ca + ((i - 1) & 255) * 3, 3)
        r["cry"] = cry
        if cry[0] is None:
            reasons.append("cry data in RAM")
            sid = None
        else:
            sid = ((((cry[0] << 1) | (cry[0] >> 7)) & 255) + cry[0] + 0x14) & 255
        r["cry_sound_id"] = sid
        if sid is not None:
            r["cry_banks"] = {"%02X" % b: (sid in audio[b]["starts"]) for b in AUDIO_BANKS}
            if not all(r["cry_banks"].values()):
                reasons.append("cry sound ID $%02X is not a header start in audio bank(s) %s" % (sid, [k for k, v in r["cry_banks"].items() if not v]))
        n = rd(names[0], names[1] + ((i - 1) & 255) * NL, NL)
        r["namehex"] = " ".join("%02X" % x for x in n if x is not None)
        shown = []
        for x in n:
            if x == 0x50:
                break
            shown.append(x)
        badc = [BAD_NAME[x] for x in shown if x in BAD_NAME]
        if None in shown:
            reasons.append("name in RAM")
        if badc:
            reasons.append("name has text control codes %s" % badc)
        ep = rd(eb, ea + ((i - 1) & 255) * 2, 2)
        p = ep[0] | ep[1] << 8
        r["evosptr"] = "%04X" % p
        if p >= 0x8000:
            reasons.append("evos/moves pointer is RAM")
        evo = {}
        if p < 0x8000:
            for s, sn in STONES.items():
                e = evolve(p, "stone", s)
                if e:
                    evo[sn] = e
            e = evolve(p, "trade")
            if e:
                evo["TRADE"] = e
        for k, v in evo.items():
            reasons.append("%s evolution" % k)
        dp = rd(pb, pa + ((i - 1) & 255) * 2, 2)
        r["dexentry"] = "%04X" % (dp[0] | dp[1] << 8)
        r["reasons"] = reasons
        r["safe"] = not reasons
        res[i] = r
    return {"tables": T, "audio": {"%02X" % b: {"base": "%04X" % v["base"], "count": len(v["starts"]), "end_id": v["end"]} for b, v in audio.items()}, "audio_raw": audio, "glitch": res, "real_by_dex": real_by_dex}

def tables_digest(d, T):
    return {k: v for k, v in T.items() if not k.startswith("_") and k != "GetMonHeader"}

def check_game(game, clean, out):
    kind = "jp" if game in ("midori", "ao") else "en"
    Tc = find_tables(clean if kind == "en" else clean[:0x80000])
    To = find_tables(out if kind == "en" else out[:0x80000])
    assert tables_digest(clean, Tc) == tables_digest(out, To), game
    rc = analyse(clean, kind, Tc)
    ro = analyse(out, kind, To)
    rows = []
    for idx in SAFE_LISTS[game]:
        a, b = rc["glitch"][idx], ro["glitch"][idx]
        assert a["safe"] and b["safe"], (game, hex(idx), a["reasons"], b["reasons"])
        keys = ("dex", "real_species", "frontdim", "backdim", "cry", "evosptr", "namehex", "dexentry", "cry_sound_id", "cry_banks")
        assert all(a[k] == b[k] for k in keys), (game, hex(idx))
        rows.append((idx, b["real_species"], b["dex"]))
    for b in AUDIO_BANKS:
        assert rc["audio_raw"][b]["starts"] == ro["audio_raw"][b]["starts"], (game, b)
    return rows, rc, ro

def inc_lines(rows):
    L = ["UnNerfGlitchMons:"]
    for idx, real, dex in rows:
        if dex == 0:
            L.append("\tdb $%02x, $%02x, 0, $00" % (idx, real))
            continue
        L.append("\tdb $%02x, $%02x, %d, $%02x" % (idx, real, (dex - 1) // 8, 1 << ((dex - 1) % 8)))
    L.append("\tdb $ff")
    n = len(rows)
    mask = 0
    while mask + 1 < n:
        mask = mask * 2 + 1
    return L, ["DEF NUM_GLITCH_MONS EQU %d" % n, "DEF GLITCH_PICK_MASK EQU %d" % mask]

def write_inc(path, consts_path, rows):
    L, C = inc_lines(rows)
    open(path, "w").write("\n".join(L) + "\n")
    open(consts_path, "w").write("\n".join(C) + "\n")

def report(game, clean, out):
    rows, rc, ro = check_game(game, clean, out)
    lines = ["game %s" % game, "audio %s" % ro["audio"]]
    for idx in sorted(ro["glitch"]):
        r = ro["glitch"][idx]
        lines.append("%s dex=%s real=%s safe=%s cry_id=%s banks=%s front=%s back=%s reasons=%s" % (r["hex"], r["dex"], ("%02X" % r["real_species"]) if r["real_species"] is not None else None, r["safe"], ("%02X" % r["cry_sound_id"]) if r["cry_sound_id"] is not None else None, r.get("cry_banks"), r["frontdim"], r["backdim"], "; ".join(r["reasons"])))
    lines.append("listed %s" % ["%02X" % i for i in SAFE_LISTS[game]])
    lines.append("strict_safe_on_output %s" % ["%02X" % i for i in sorted(ro["glitch"]) if ro["glitch"][i]["safe"]])
    return rows, "\n".join(lines) + "\n"

if __name__ == "__main__":
    game, cp, op = sys.argv[1:4]
    rows, text = report(game, open(cp, "rb").read(), open(op, "rb").read())
    sys.stdout.write(text)
