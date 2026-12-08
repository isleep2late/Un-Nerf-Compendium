#!/usr/bin/env python3
import argparse
import hashlib
import json
import os
import struct
import sys

H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, H)
sys.path.insert(0, os.path.join(H, "..", "exclusives-gen5"))
import gen5_postgame as G
import nds
import exclusives5 as X

SELF = 0x80
CH_SELF = 0x8054
SELF_TEXT = "Want to trade with yourself?\nYour Pokémon comes right back!"
GAMES = {
    "bw1": {"trade_ov": 21, "npcs": [202], "fts": 446, "ftc": 447},
    "bw2": {"trade_ov": 33, "npcs": [1040, 1056], "fts": 436, "ftc": 437},
}
MSG_ARC = "a/0/0/3"
CALLBACK_SIG = bytes.fromhex("f0b589b0141c039020680d1c04906668a768")
SAVE_POKE = 288
MIN_FREE = 0x180000
YESNO = 71


def u16(d, o):
    return struct.unpack_from("<H", d, o)[0]


def msg_lines(data):
    n = u16(data, 2)
    base = G.u32(data, 0xC)
    out = []
    for line in range(n):
        off, cnt, unk = struct.unpack_from("<IHH", data, base + 4 + 8 * line)
        key = (0x7C89 + line * 0x2983) & 0xFFFF
        s = []
        for i in range(cnt):
            s.append(u16(data, base + off + 2 * i) ^ key)
            key = ((key << 3) | (key >> 13)) & 0xFFFF
        out.append((s, unk))
    return out


def msg_build(data, lines):
    head = bytearray(data[:0x10])
    n = len(lines)
    struct.pack_into("<H", head, 2, n)
    table = bytearray()
    body = bytearray()
    for line, (chars, unk) in enumerate(lines):
        key = (0x7C89 + line * 0x2983) & 0xFFFF
        enc = []
        for c in chars:
            enc.append(c ^ key)
            key = ((key << 3) | (key >> 13)) & 0xFFFF
        table += struct.pack("<IHH", 4 + 8 * n + len(body), len(chars), unk)
        body += struct.pack("<%dH" % len(enc), *enc)
    sec = bytearray(struct.pack("<I", 0)) + table + body
    while len(sec) % 4:
        sec += b"\x00"
    struct.pack_into("<I", sec, 0, len(sec))
    struct.pack_into("<I", head, 4, len(sec))
    struct.pack_into("<I", head, 0xC, 0x10)
    return bytes(head) + bytes(sec)


def encode_text(t):
    return [0xFFFE if ch == "\n" else ord(ch) for ch in t] + [0xFFFF]


def add_line(rom, bank, text):
    members, fntb, ver = G.narc_parse(rom.file(MSG_ARC))
    data = members[bank]
    if u16(data, 0) != 1 or G.u32(data, 0xC) != 0x10:
        raise G.PatchError("message bank %d has an unexpected layout" % bank)
    lines = msg_lines(data)
    if msg_lines(msg_build(data, lines)) != lines:
        raise G.PatchError("message bank %d does not round-trip" % bank)
    chars = encode_text(text)
    for i, (s, _) in enumerate(lines):
        if s == chars:
            return i, None
    lines.append((chars, lines[-1][1]))
    new = msg_build(data, lines)
    if msg_lines(new) != lines:
        raise G.PatchError("message bank %d did not round-trip" % bank)
    members[bank] = new
    return len(lines) - 1, (members, fntb, ver)


def find_all(m, pat):
    out = []
    p = m.find(pat)
    while p >= 0:
        out.append(p)
        p = m.find(pat, p + 1)
    return out


def self_trade_npc(p, member, cfg):
    m = bytes(p.members[member])
    name = "self-trade (member %d)" % member
    if struct.pack("<H", CH_SELF) in m:
        raise G.PatchError("%s: work %#x already used" % (name, CH_SELF))
    starts = []
    for q in find_all(m, struct.pack("<H", cfg["fts"])):
        if q + 6 <= len(m):
            offer, var = struct.unpack_from("<HH", m, q + 2)
            if offer < SELF and var >= 0x8000:
                starts.append((q, offer, var))
    if not starts:
        raise G.PatchError("%s: no FieldTradeStart" % name)
    done = None
    sites = []
    for q, offer, var in starts:
        a = q + 6
        mc = u16(m, a)
        ml = {61: 10, 60: 12}.get(mc)
        if ml is None or u16(m, a + ml) != 50:
            raise G.PatchError("%s: no message after the trade at 0x%X" % (name, a))
        c = a + ml + 2
        if u16(m, c) not in (62, 63) or u16(m, c + 2) != 35:
            raise G.PatchError("%s: no done flag after the trade at 0x%X" % (name, c))
        f = u16(m, c + 4)
        if done not in (None, f):
            raise G.PatchError("%s: two done flags" % name)
        done = f
        checks = [x for x in find_all(m, struct.pack("<H", cfg["ftc"])) if x < q and u16(m, x + 4) == offer
                  and u16(m, x + 6) == var]
        saves = [x for x in find_all(m, struct.pack("<HH", SAVE_POKE, var)) if q - 30 < x < q]
        if len(checks) != 1 or len(saves) != 1:
            raise G.PatchError("%s: check/save for offer %d not unique" % (name, offer))
        sites.append({"start": q, "offer": offer, "var": var, "post": (a, ml + 2), "check": checks[0],
                      "res": u16(m, checks[0] + 2), "save": saves[0]})
    chk = struct.pack("<HHHHHH", 16, done, 8, 1, 17, 1)
    at = find_all(m, chk)
    if len(at) != 1 or u16(m, at[0] + 12) != 31:
        raise G.PatchError("%s: done-flag test not unique" % name)
    first_check = min(s["check"] for s in sites)
    yes = [x for x in find_all(m, struct.pack("<HHHHHHHHHB", YESNO, 0x8010, 9, 0x8010, 8, 0, 17, 1, 31, 0xFF))
           if x < first_check]
    if not yes:
        raise G.PatchError("%s: no offer yes/no" % name)
    y = max(yes)
    msg = None
    for ml, mc in ((10, 61), (12, 60)):
        if u16(m, y - ml) == mc and u16(m, y - ml + 2) == 0x400:
            msg = bytearray(m[y - ml:y])
    if msg is None:
        raise G.PatchError("%s: no offer message before the yes/no" % name)
    cont = y + 4 + 4 + 4 + 4 + 7
    zs = G.zones_for(p.rom, member)
    hdr = G.narc_parse(p.rom.file("a/0/1/2"))[0][0]
    banks = sorted(set(u16(hdr, z * 0x30 + 0xA) for z, _ in zs))
    if len(banks) != 1:
        raise G.PatchError("%s: zones use different message banks %s" % (name, banks))
    return {"member": member, "done": done, "check_at": at[0], "yes": y, "cont": cont, "msg": bytes(msg),
            "bank": banks[0], "sites": sites}


def hook_self_trade(p, t, line):
    member = t["member"]
    m = bytes(p.members[member])
    msg = bytearray(t["msg"])
    struct.pack_into("<H", msg, 4, line)
    want = m[t["check_at"]:t["check_at"] + 12]

    def a_blk(a):
        a.WorkSetConst(CH_SELF, 0)
        a.if_flag_clear_goto(t["done"], "ch_native")
        a.raw(msg)
        a.raw(struct.pack("<HH", YESNO, 0x8010))
        a.unless_var_goto(0x8010, G.CMP_EQ, 0, "ch_native")
        a.WorkSetConst(CH_SELF, 1)
        a.VMJump(("orig", t["cont"]))
        a.label("ch_native")
        a.raw(want)
    p.ch_site(member, t["check_at"], want, a_blk, "self-trade ask")
    for s in t["sites"]:
        cw = m[s["check"]:s["check"] + 8]

        def c_blk(a, cw=cw, res=s["res"]):
            a.raw(cw)
            a.unless_var_goto(CH_SELF, G.CMP_EQ, 1, "ch_back")
            a.unless_var_goto(res, G.CMP_GE, 2, "ch_back")
            a.unless_var_goto(res, G.CMP_LE, 3, "ch_back")
            a.WorkSetConst(res, 0)
        p.ch_site(member, s["check"], cw, c_blk, "self-trade check")
        pa, pl = s["post"]
        for off, ln, to in ((s["save"], 6, "ch_back"), (pa, pl - 2, ("orig", pa + pl))):
            w = m[off:off + ln]

            def skip_blk(a, w=w, to=to):
                a.unless_var_goto(CH_SELF, G.CMP_EQ, 1, "ch_raw")
                a.VMJump(to)
                a.label("ch_raw")
                a.raw(w)
            p.ch_site(member, off, w, skip_blk, "self-trade skip")
        sw = m[s["start"]:s["start"] + 6]
        selfw = struct.pack("<HHH", u16(sw, 0), s["offer"] | SELF, s["var"])

        def s_blk(a, sw=sw, selfw=selfw):
            a.unless_var_goto(CH_SELF, G.CMP_EQ, 1, "ch_raw")
            a.raw(selfw)
            a.VMJump("ch_back")
            a.label("ch_raw")
            a.raw(sw)
        p.ch_site(member, s["start"], sw, s_blk, "self-trade start")


def bl_to(raw, base, at):
    return X.bl_dest(raw, at - base, at)


def b_uncond(src, dst):
    off = (dst - (src + 4)) >> 1
    assert -1024 <= off < 1024
    return struct.pack("<H", 0xE000 | (off & 0x7FF))


def native_self_trade(rom, game):
    ov = GAMES[game]["trade_ov"]
    raw, base = X.ov_read(rom, ov)
    hits = find_all(bytes(raw), CALLBACK_SIG)
    hits = [h for h in hits if u16(raw, h + 0x16) == 0x9005]
    assert len(hits) == 1, hits
    c = base + hits[0]
    create = bl_to(raw, base, c + 0x44)
    create_pkm = bl_to(raw, base, c + 0x58)
    debug = bl_to(raw, base, c + 0x60)
    get_pkm = bl_to(raw, base, c + 0x1C)
    add_dex = bl_to(raw, base, c + 0xCE)
    dump = bl_to(raw, base, c + 0x68)
    assert dump - debug >= 0x100
    assert bytes(raw[c + 0x40 - base:c + 0x44 - base]) == bytes.fromhex("217b0420")
    assert bytes(raw[c + 0x54 - base:c + 0x58 - base]) == bytes.fromhex("9b68301c")
    assert bytes(raw[c + 0xD2 - base:c + 0xD6 - base]) == bytes.fromhex("04202860")
    ex = bytes(raw).find(bytes.fromhex("002009b0f0bd"), c + 0x100 - base)
    assert 0 < ex - (c - base) < 0x180
    exit_ = base + ex
    refs = []
    for q in range(0, len(raw) - 3, 2):
        h1, h2 = struct.unpack_from("<HH", raw, q)
        if h1 >> 11 == 0x1E and h2 >> 11 in (0x1F, 0x1D):
            t = X.bl_dest(raw, q, base + q) if h2 >> 11 == 0x1F else None
            if t is not None and debug < t < dump:
                refs.append(hex(base + q))
    for q in range(0, len(raw) - 3, 4):
        v = struct.unpack_from("<I", raw, q)[0] & ~1
        if debug <= v < dump:
            refs.append(hex(base + q))
    assert not refs, refs
    cave = debug + 4
    code = bytearray()

    def here():
        return cave + len(code)
    c_in = here()
    code += bytes.fromhex("00b54906490e")
    code += X.bl(here(), create)
    code += bytes.fromhex("00bd")
    c_pkm = here()
    code += bytes.fromhex("207bc00901d1301c")
    code += b_uncond(here(), create_pkm)
    code += bytes.fromhex("04b5617b381c")
    code += X.bl(here(), get_pkm)
    code += bytes.fromhex("04bcdc23043bc158d150fbd100bd")
    c_after = here()
    code += bytes.fromhex("00b5")
    code += X.bl(here(), add_dex)
    code += bytes.fromhex("207bc00904d00320286001bc")
    ldr_at = here()
    code += b"\x00\x00"
    code += bytes.fromhex("004700bd")
    while here() % 4:
        code += b"\xc0\x46"
    lit = here()
    code += struct.pack("<I", exit_ | 1)
    imm = (lit - ((ldr_at + 4) & ~3)) // 4
    struct.pack_into("<H", code, ldr_at - cave, 0x4800 | imm)
    assert 4 + len(code) <= dump - debug
    p = debug - base
    raw[p:p + 4] = bytes.fromhex("7047c046")
    raw[p + 4:p + 4 + len(code)] = code
    for at, old, new in ((c + 0x44, create, c_in), (c + 0x58, create_pkm, c_pkm), (c + 0xCE, add_dex, c_after)):
        X.put(raw, base, at, X.bl(at, old), X.bl(at, new))
    X.ov_write(rom, ov, raw)
    return {"overlay": ov, "callback": hex(c), "cave": hex(cave), "cave_bytes": bytes(code).hex(),
            "debug_fn": hex(debug), "exit": hex(exit_), "create": hex(create), "create_pkm": hex(create_pkm),
            "get_pkm": hex(get_pkm), "add_dex": hex(add_dex)}


def build(src, out, report, no_choices=False, no_self_trade=False):
    data = open(src, "rb").read()
    rom = G.Rom(data)
    p = G.Patcher(rom)
    p.only_choices = True
    game = p.game
    rep = {"game": rom.code, "input_sha1": hashlib.sha1(data).hexdigest()}
    if not no_choices:
        p.run_choices()
    trades = []
    lines = {}
    if not no_self_trade:
        for member in GAMES[game]["npcs"]:
            t = self_trade_npc(p, member, GAMES[game])
            trades.append(t)
        for t in trades:
            if t["bank"] not in lines:
                line, arc2 = add_line(rom, t["bank"], SELF_TEXT)
                lines[t["bank"]] = line
                if arc2:
                    members, fntb, ver = arc2
                    where = rom.replace_file(MSG_ARC, G.narc_build(members, fntb, ver, True))
                    if where[0] != "in_place":
                        raise G.PatchError("message archive does not fit in place")
            hook_self_trade(p, t, lines[t["bank"]])
    p.commit()
    if p.report["archive"]["placed"] != "in_place":
        raise G.PatchError("script archive does not fit in place")
    rep["edits"] = p.report["edits"]
    rep["self_trade"] = [{"member": t["member"], "done_flag": hex(t["done"]), "bank": t["bank"],
                          "line": lines[t["bank"]], "offers": [s["offer"] for s in t["sites"]]} for t in trades]
    tmp = out + ".tmp"
    open(tmp, "wb").write(bytes(rom.d))
    r2 = nds.Rom(tmp)
    if not no_self_trade:
        rep["native"] = native_self_trade(r2, game)
    struct.pack_into("<H", r2.data, 0x15E, nds.crc16(r2.data[:0x15E]))
    r2.save(out)
    os.remove(tmp)
    outb = open(out, "rb").read()
    rep["header"] = G.validate(outb)
    rep["output_sha1"] = hashlib.sha1(outb).hexdigest()
    rep["output_size"] = len(outb)
    limit = u16(outb, 0x90) * 0x80000 if outb[0x12] & 2 else 0
    rep["used"] = hex(G.u32(outb, 0x80))
    if limit:
        rep["free_below_dsi"] = limit - G.u32(outb, 0x80)
        if rep["free_below_dsi"] < MIN_FREE and (game == "bw2" or G.u32(outb, 0x80) > G.u32(data, 0x80)):
            raise G.PatchError("only %d bytes free below the DSi region" % rep["free_below_dsi"])
    json.dump(rep, open(report, "w"), indent=1, default=str)
    print(rom.code, rep["output_sha1"], len(outb))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("out")
    ap.add_argument("report")
    ap.add_argument("--no-choices", action="store_true")
    ap.add_argument("--no-self-trade", action="store_true")
    a = ap.parse_args()
    build(a.rom, a.out, a.report, a.no_choices, a.no_self_trade)


if __name__ == "__main__":
    main()
