#!/usr/bin/env python3
import argparse
import hashlib
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import gen67_defs as D

SRC = os.path.join(WORK, "src-q7", "gen67_postgame.s")
CLEAN = os.path.join(WORK, "code-clean")
INPUTS = os.path.join(WORK, "code-q2")
HACK_CFG = "/home/gyarados/AI/is2l-cloud/v104-draft/hack-unnerf/tools/ctr"
BASE = 0x100000
AS = "arm-none-eabi-as"
LD = "arm-none-eabi-ld"
OBJCOPY = "arm-none-eabi-objcopy"
QR_TAIL = bytes.fromhex("031021e0020020e0010090e10100a0030000a0131eff2fe1")
QR_PATCH = bytes.fromhex("0100a0e31eff2fe1")
WPTR_SIG = bytes.fromhex("70402de90050a0e1010941e25e0f50e30140a0e1")


class Refused(Exception):
    pass


def sha1(b):
    return hashlib.sha1(b).hexdigest()


def crc(b):
    return zlib.crc32(b) & 0xFFFFFFFF


def u32(b, o):
    return struct.unpack_from("<I", b, o)[0]


def ips_records(patch):
    if patch[:5] != b"PATCH":
        raise Refused("not an IPS patch")
    recs = []
    i = 5
    while True:
        if patch[i:i + 3] == b"EOF":
            break
        off = int.from_bytes(patch[i:i + 3], "big")
        size = int.from_bytes(patch[i + 3:i + 5], "big")
        i += 5
        if size == 0:
            n = int.from_bytes(patch[i:i + 2], "big")
            data = patch[i + 2:i + 3] * n
            i += 3
        else:
            data = patch[i:i + size]
            i += size
        recs.append((off, data))
    return recs


def ips_apply(src, patch):
    out = bytearray(src)
    for off, data in ips_records(patch):
        end = off + len(data)
        if end > len(out):
            out.extend(b"\0" * (end - len(out)))
        out[off:end] = data
    return bytes(out)


def ips_make(src, dst):
    if len(src) != len(dst):
        raise Refused("IPS here needs equal sizes")
    recs = []
    i = 0
    n = len(src)
    while i < n:
        if src[i] == dst[i]:
            i += 1
            continue
        j = i
        while j < n and j - i < 0xFFFF:
            if dst[j] != src[j]:
                j += 1
                continue
            k = j
            while k < n and k - j < 6 and dst[k] == src[k]:
                k += 1
            if k < n and k - j < 6 and dst[k] != src[k] and k - i < 0xFFFF:
                j = k
                continue
            break
        start = i
        if start == 0x454F46:
            start -= 1
        recs.append((start, dst[start:j]))
        i = j
    out = bytearray(b"PATCH")
    for off, data in recs:
        if off > 0xFFFFFF:
            raise Refused("offset %X is beyond IPS range" % off)
        out += off.to_bytes(3, "big") + len(data).to_bytes(2, "big") + data
    out += b"EOF"
    if ips_apply(src, bytes(out)) != dst:
        raise Refused("IPS round trip failed")
    return bytes(out)


def bps_crcs(path):
    b = open(path, "rb").read()
    if b[:4] != b"BPS1":
        raise Refused("%s is not a BPS patch" % path)
    return u32(b, len(b) - 12), u32(b, len(b) - 8)


def word_at(code, addr):
    return u32(code, addr - BASE)


def encode_cmp_r1(v):
    for rot in range(16):
        imm = ((v << (2 * rot)) | (v >> (32 - 2 * rot))) & 0xFFFFFFFF if rot else v
        if imm < 256:
            return 0xE3510000 | (rot << 8) | imm
    raise Refused("%X is not an ARM immediate" % v)


def check_sites(key, g, code, sites):
    fb = g["flagbase"]
    a = sites["set"]
    if word_at(code, a) != 0xE3510000:
        raise Refused("%s: SetEventFlag %X does not start with cmp r1,#0" % (key, a))
    body = code[a - BASE:a - BASE + 0x80]
    if bytes.fromhex("131182e1") not in body or bytes.fromhex("0010c0e5") not in body:
        raise Refused("%s: %X has no orr/strb flag write" % (key, a))
    c = sites["check"]
    if word_at(code, c) != 0xE3510000 or word_at(code, c + 4) != 0xE92D4010:
        raise Refused("%s: CheckEventFlag %X does not start with cmp r1,#0; push {r4,lr}" % (key, c))
    if bytes.fromhex("120110e1") not in code[c - BASE:c - BASE + 0x90]:
        raise Refused("%s: %X has no tst bit test" % (key, c))
    for addr in (a, c):
        seg = code[addr - BASE:addr - BASE + 0x30]
        if fb == 0x2F4:
            if bytes.fromhex("bd0f8032") not in seg:
                raise Refused("%s: %X does not add the 0x2F4 flag base" % (key, addr))
        else:
            if bytes.fromhex("010b8032") not in seg or bytes.fromhex("f50f8032") not in seg:
                raise Refused("%s: %X does not add the 0x7D4 flag base" % (key, addr))
        lim = struct.pack("<I", encode_cmp_r1(g["limit"]))
        if lim not in seg:
            raise Refused("%s: %X does not compare with the flag limit %X" % (key, addr, g["limit"]))
    w = sites.get("work")
    if w is not None:
        if code[w - BASE:w - BASE + 16] != bytes.fromhex("10402de90240a0e1012941e2fa0f52e3"):
            raise Refused("%s: SetEventWork %X does not match" % (key, w))
    p = sites.get("wptr")
    if p is not None:
        if code[p - BASE:p - BASE + len(WPTR_SIG)] != WPTR_SIG:
            raise Refused("%s: GetEventWorkPtr %X does not match" % (key, p))
        tail = code[p - BASE + 0x2C:p - BASE + 0x38]
        if tail != bytes.fromhex("1f0b40e2ff0f40e27080bde8"):
            raise Refused("%s: GetEventWorkPtr %X does not end with the this+4 work address" % (key, p))


def masked(code, at, n):
    out = []
    for o in range(at, at + n, 4):
        w = u32(code, o)
        if (w >> 25) & 7 == 5:
            w &= 0xFF000000
        out.append(w)
    return out


def sig_hits(ref, ref_at, code, text_end, before, span):
    start = ref_at - BASE - before
    sig = masked(ref, start, before + span)
    first = struct.pack("<I", sig[before // 4])
    hits = []
    i = code.find(first, 0, text_end)
    while i != -1:
        if i % 4 == 0 and i >= before and masked(code, i - before, before + span) == sig:
            hits.append(i + BASE)
        i = code.find(first, i + 1, text_end)
    return hits


def locate(ref, ref_at, code, text_end, label):
    tried = []
    for before, span in ((0, 0x40), (0x20, 0x80), (0x40, 0x100), (0x80, 0x180)):
        hits = sig_hits(ref, ref_at, code, text_end, before, span)
        tried.append("%d" % len(hits))
        if ref_at in hits and len(hits) == 1:
            return ref_at, "same address, unique with %X bytes before and %X after" % (before, span)
        if len(hits) == 1:
            return hits[0], "unique with %X bytes before and %X after" % (before, span)
        if not hits:
            break
    own = sig_hits(ref, ref_at, ref, len(ref), 0, 0x40)
    hits = sig_hits(ref, ref_at, code, text_end, 0, 0x40)
    if len(own) == len(hits) and len(own) > 1:
        n = own.index(ref_at)
        return hits[n], "copy %d of %d (same order as in the 1.0 code)" % (n + 1, len(own))
    raise Refused("%s: no unique match for the %X signature (matches per window: %s)" % (label, ref_at, ", ".join(tried)))


def locate_sites(key, t, g, code, text_end):
    ref = open(os.path.join(CLEAN, t["game"] + ".code.bin"), "rb").read()
    sites = {}
    notes = {}
    for name in ("set", "check", "work"):
        if g[name] is None:
            continue
        if t["source"]["kind"] == "clean":
            sites[name] = g[name]
            notes[name] = "defs"
            continue
        at, how = locate(ref, g[name], code, text_end, "%s %s" % (key, name))
        sites[name] = at
        notes[name] = "signature from %s 1.0 %X: %s" % (t["game"], g[name], how)
    if D.wptr_list(t["game"], True):
        c = sites["check"] - BASE
        o = code.find(WPTR_SIG, c, c + 0x200)
        if o < 0 or o % 4:
            raise Refused("%s: no GetEventWorkPtr within 0x200 after CheckEventFlag" % key)
        sites["wptr"] = o + BASE
        notes["wptr"] = "first GetEventWorkPtr after CheckEventFlag"
    qr = []
    for name, const in D.qr_list(t["game"]):
        pool = struct.pack("<Q", const)
        found = []
        i = code.find(pool, 0, text_end)
        while i != -1:
            fn = i - 0x28
            if fn >= 0 and fn % 4 == 0 and code[fn + 0x10:fn + 0x28] == QR_TAIL:
                w0, w1 = u32(code, fn), u32(code, fn + 4)
                if w0 & 0xFFFFF000 == 0xE5901000 and w1 & 0xFFFFF000 == 0xE5900000 and (w1 & 0xFFF) == (w0 & 0xFFF) + 4:
                    found.append((fn + BASE, w0 & 0xFFF))
            i = code.find(pool, i + 1, text_end)
        if len(found) != 1:
            raise Refused("%s: %d QR constant checks for %s" % (key, len(found), name))
        qr.append(dict(name=name, at=found[0][0], block_offset=found[0][1], const="0x%016X" % const))
    return sites, notes, qr


def b_insn(at, target):
    off = target - (at + 8)
    if off % 4 or not -(1 << 25) <= off < (1 << 25):
        raise Refused("branch %X -> %X out of range" % (at, target))
    return struct.pack("<I", 0xEA000000 | ((off >> 2) & 0xFFFFFF))


def imm_ok(v):
    for rot in range(16):
        imm = ((v << (2 * rot)) | (v >> (32 - 2 * rot))) & 0xFFFFFFFF if rot else v
        if imm < 256:
            return True
    return False


def wptr_inc(game, pl):
    lines = []
    for wid, name, batt, v1, v2, comp in pl:
        if wid >= 0x178:
            raise Refused("%s: work %d is outside the Gen 6 work range" % (game, wid))
        for v in (wid, batt, v1, v2):
            if not imm_ok(v):
                raise Refused("%s: work %d value %d is not an ARM immediate" % (game, wid, v))
        lines += [
            "    cmp r3, #%d" % wid,
            "    bne 8f",
            "    add r12, r0, r3, lsl #1",
            "    ldrh r2, [r12, #4]",
            "    cmp r2, #%d" % v1,
        ]
        if v2 != v1:
            lines.append("    cmpne r2, #%d" % v2)
        lines += [
            "    moveq r2, #%d" % batt,
            "    strheq r2, [r12, #4]",
        ]
        if comp:
            lines.append("    moveq r2, #0")
            for c in comp:
                if c >= 0x178:
                    raise Refused("%s: companion work %d is outside the Gen 6 work range" % (game, c))
                off = 4 + 2 * c
                if off <= 0xFF:
                    lines.append("    strheq r2, [r0, #%d]" % off)
                else:
                    lines.append("    addeq r12, r0, #%d" % (2 * c))
                    lines.append("    strheq r2, [r12, #4]")
        lines += ["    b 7f", "8:"]
    return "\n".join(lines) + "\n"


def split_imm(v):
    if imm_ok(v):
        return None, v
    for a in range(1, v):
        if imm_ok(a) and imm_ok(v - a):
            return a, v - a
    raise Refused("flag %d cannot be compared with two ARM immediates" % v)


def chkclr_inc(game, cl):
    lines = []
    fl = {f[0] for f in D.flag_list(game)}
    for fid, works in cl:
        if fid not in fl:
            raise Refused("%s: clear-on-check flag %d is not on the recur list" % (game, fid))
        a, b = split_imm(fid)
        if a is None:
            lines.append("    cmp r1, #%d" % b)
        else:
            lines += ["    sub r3, r1, #%d" % a, "    cmp r3, #%d" % b]
        lines.append("    moveq r3, #0")
        for c in works:
            if c >= 0x178:
                raise Refused("%s: clear-on-check work %d is outside the Gen 6 work range" % (game, c))
            off = 4 + 2 * c
            if off <= 0xFF:
                lines.append("    strheq r3, [r0, #%d]" % off)
            else:
                lines += ["    addeq r12, r0, #%d" % (2 * c), "    strheq r3, [r12, #4]"]
    return "\n".join(lines) + "\n"


def lists_inc(game, g, with_true, optin=False):
    lines = []
    fl = D.flag_list(game)
    tl = D.true_list(game) if with_true else []
    wl = D.work_list(game)
    pl = D.wptr_list(game, optin)
    for fid, *_ in fl + D.true_list(game):
        if not 0 < fid < g["limit"]:
            raise Refused("%s: flag %d is outside the saved flag range" % (game, fid))
    lines.append("pg_false:")
    for fid, name, *_ in fl:
        lines.append("    .hword %d" % fid)
    lines.append("    .hword 0")
    if tl:
        lines.append("    .balign 4")
        lines.append("pg_true:")
        for fid, name, *_ in tl:
            lines.append("    .hword %d" % fid)
        lines.append("    .hword 0")
    if wl:
        lines.append("    .balign 2")
        lines.append("pg_works:")
        for wid, name, batt, v1, v2 in wl:
            lines.append("    .hword 0x%X, %d, %d, %d" % (0x4000 + wid, batt, v1, v2))
        lines.append("    .hword 0")
    return "\n".join(lines) + "\n", fl, tl, wl, pl


def assemble(key, g, game, cave, sites, with_true, optin=False):
    inc, fl, tl, wl, pl = lists_inc(game, g, with_true, optin)
    winc = wptr_inc(game, pl)
    cl = D.chk_clear_list(game)
    cinc = chkclr_inc(game, cl)
    tmp = tempfile.mkdtemp(prefix="pg67q7_")
    try:
        with open(os.path.join(tmp, "lists.inc"), "w") as f:
            f.write(inc)
        with open(os.path.join(tmp, "wptr.inc"), "w") as f:
            f.write(winc)
        with open(os.path.join(tmp, "chkclr.inc"), "w") as f:
            f.write(cinc)
        champ = g["champ"]
        syms = {
            "CHAMP_BYTE": g["flagbase"] + (champ >> 3),
            "CHAMP_MASK": 1 << (champ & 7),
            "HAS_TRUE": 1 if tl else 0,
            "HAS_WORK": 1 if wl else 0,
            "HAS_WPTR": 1 if pl else 0,
            "HAS_CHKCLR": 1 if cl else 0,
            "WORK_LIMIT": 0x178,
        }
        if syms["CHAMP_BYTE"] > 0xFFF:
            raise Refused("%s: champion byte offset too large" % key)
        obj = os.path.join(tmp, "c.o")
        cmd = [AS, "-march=armv6k", "-mfloat-abi=soft", "-I", tmp, "-o", obj, SRC]
        for k, v in syms.items():
            cmd[1:1] = ["--defsym", "%s=%d" % (k, v)]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode:
            raise Refused("%s: as failed: %s" % (key, r.stderr.strip()))
        elf = os.path.join(tmp, "c.elf")
        ld = [LD, "-Ttext=0x%X" % cave, "-e", "pg_set",
              "--defsym", "SET_RET=0x%X" % (sites["set"] + 4),
              "--defsym", "CHK_RET=0x%X" % (sites["check"] + 4)]
        if wl:
            ld += ["--defsym", "WORK_RET=0x%X" % (sites["work"] + 4)]
        if pl:
            ld += ["--defsym", "WPTR_RET=0x%X" % (sites["wptr"] + 4)]
        ld += ["-o", elf, obj]
        r = subprocess.run(ld, capture_output=True, text=True)
        if r.returncode:
            raise Refused("%s: ld failed: %s" % (key, r.stderr.strip()))
        binp = os.path.join(tmp, "c.bin")
        r = subprocess.run([OBJCOPY, "-O", "binary", "-j", ".text", elf, binp], capture_output=True, text=True)
        if r.returncode:
            raise Refused("%s: objcopy failed: %s" % (key, r.stderr.strip()))
        r = subprocess.run(["arm-none-eabi-nm", elf], capture_output=True, text=True)
        symtab = {}
        for line in r.stdout.splitlines():
            p = line.split()
            if len(p) == 3:
                symtab[p[2]] = int(p[0], 16)
        blob = open(binp, "rb").read()
        lst = subprocess.run(["arm-none-eabi-objdump", "-d", elf], capture_output=True, text=True).stdout
        return blob, symtab, syms, fl, tl, wl, pl, lst, inc + ("; wptr.inc\n" + winc if pl else "") + ("; chkclr.inc\n" + cinc if cl else "")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def load_base(key, t):
    if t["source"]["kind"] == "clean":
        code = open(os.path.join(CLEAN, t["game"] + ".code.bin"), "rb").read()
        meta = json.load(open(os.path.join(CLEAN, "meta.json")))[t["game"]]
        if sha1(code)[:12] != D.GAMES[t["game"]]["clean_sha1"]:
            raise Refused("%s: clean code SHA-1 %s, expected %s" % (key, sha1(code)[:12], D.GAMES[t["game"]]["clean_sha1"]))
    else:
        p = os.path.join(INPUTS, key + ".code.bin")
        if not os.path.isfile(p):
            raise Refused("%s: no extracted code (run extract_inputs.py)" % key)
        code = open(p, "rb").read()
        meta = json.load(open(os.path.join(INPUTS, "meta.json")))[key]
        want = t["source"].get("sha1")
        if want and not sha1(code).startswith(want):
            raise Refused("%s: input SHA-1 %s, expected %s" % (key, sha1(code)[:12], want))
    return code, meta


def apply_unnerf(key, t, base):
    if not t["unnerf"]:
        return base, None, "no Un-Nerf code patch exists for this code version"
    un_dir = os.path.join(D.UNNERF_ROOT, t["unnerf"])
    ips_path = os.path.join(un_dir, "exefs", "code.ips")
    un_ips = open(ips_path, "rb").read()
    un = ips_apply(base, un_ips)
    if len(un) != len(base):
        raise Refused("%s: Un-Nerf IPS changed the code size" % key)
    bps = os.path.join(un_dir, "exefs", "code.bps")
    info = dict(source=ips_path, ips_sha1=sha1(un_ips))
    if t["source"]["kind"] == "codebin":
        clean = open(os.path.join(CLEAN, t["game"] + ".code.bin"), "rb").read()
        if len(clean) != len(base):
            raise Refused("%s: hack code size differs from the clean code" % key)
        diff = [i for i in range(len(base)) if base[i] != clean[i]] if base != clean else []
        touched = set()
        for off, data in ips_records(un_ips):
            touched.update(range(off, off + len(data)))
        clash = [i for i in diff if i in touched]
        if clash:
            raise Refused("%s: the Un-Nerf code patch writes %d byte(s) the hack changed (first %X)" % (
                key, len(clash), clash[0] + BASE))
        expect_un = ips_apply(clean, un_ips)
        for i in diff:
            if un[i] != base[i] or expect_un[i] != clean[i]:
                raise Refused("%s: hack byte %X would not survive the Un-Nerf" % (key, i + BASE))
        info["check"] = "hack differs from clean in %d byte(s), none written by the Un-Nerf" % len(diff)
        info["hack_diff_bytes"] = len(diff)
        hun = t.get("hack_unnerf_code")
        if hun and os.path.isfile(hun):
            hb = open(hun, "rb").read()
            info["published_hack_unnerf_code_sha1"] = sha1(hb)
            info["published_hack_unnerf_matches"] = hb == un
    elif os.path.isfile(bps):
        sc, tc = bps_crcs(bps)
        if crc(base) != sc:
            raise Refused("%s: base CRC32 %08X is not the Un-Nerf BPS source %08X" % (key, crc(base), sc))
        if crc(un) != tc:
            raise Refused("%s: Un-Nerf IPS result CRC32 %08X is not the BPS target %08X" % (key, crc(un), tc))
        info["check"] = "BPS source and target CRC32 match (%08X -> %08X)" % (sc, tc)
    return un, info, None


def build_target(key, variant, with_true, report, out_root, build_root, optin=False):
    t = D.TARGETS[key]
    game = t["game"]
    g = D.GAMES[game]
    base, meta = load_base(key, t)
    text_end = meta["text"][1]
    un, uninfo, no_un = apply_unnerf(key, t, base)
    sites, notes, qr = locate_sites(key, t, g, base, text_end)
    check_sites(key, g, un, sites)
    patched_words = [sites[k] for k in sites] + [q["at"] for q in qr] + [q["at"] + 4 for q in qr]
    for a in patched_words:
        if un[a - BASE:a - BASE + 8] != base[a - BASE:a - BASE + 8]:
            raise Refused("%s: the Un-Nerf already patches the site %X" % (key, a))
    page_end = (text_end + 0xFFF) & ~0xFFF
    pad = un[text_end:page_end]
    used = max([i for i, b in enumerate(pad) if b] + [-1]) + 1
    cave_off = (text_end + used + 0x1F) & ~0xF
    cave = cave_off + BASE
    with_true = with_true and bool(D.true_list(game))
    blob, symtab, syms, fl, tl, wl, pl, lst, inc = assemble(key, g, game, cave, sites, with_true, optin)
    if cave_off + len(blob) > page_end:
        raise Refused("%s: cave of %d bytes at %X does not fit before the page end %X (%d free)" % (
            key, len(blob), cave, page_end + BASE, page_end - cave_off))
    if any(un[cave_off:cave_off + len(blob)]) or any(base[cave_off:cave_off + len(blob)]):
        raise Refused("%s: cave area %X is not empty" % (key, cave))
    hooks = [("SetEventFlag", sites["set"], symtab["pg_set"]), ("CheckEventFlag", sites["check"], symtab["pg_chk"])]
    if wl:
        hooks.append(("SetEventWork", sites["work"], symtab["pg_work"]))
    if pl:
        hooks.append(("GetEventWorkPtr", sites["wptr"], symtab["pg_wptr"]))

    def put(src):
        out = bytearray(src)
        out[cave_off:cave_off + len(blob)] = blob
        for name, at, target in hooks:
            out[at - BASE:at - BASE + 4] = b_insn(at, target)
        for q in qr:
            out[q["at"] - BASE:q["at"] - BASE + 8] = QR_PATCH
        return bytes(out)

    full = put(un)
    plain = put(base)
    full_ips = ips_make(base, full)
    plain_ips = ips_make(base, plain)
    feat_ips = ips_make(un, full) if uninfo else None
    tid = "00040000" + meta["tid"][8:]
    dest = os.path.join(out_root, "azahar-mods", variant, t["label"], tid)
    if os.path.isdir(dest):
        shutil.rmtree(dest)
    os.makedirs(os.path.join(dest, "exefs"))
    with open(os.path.join(dest, "exefs", "code.ips"), "wb") as f:
        f.write(full_ips)
    copied = []
    skipped_nested = []
    if uninfo and t["romfs"] == "copy":
        un_dir = os.path.join(D.UNNERF_ROOT, t["unnerf"])
        rom_src = os.path.join(un_dir, "romfs_ext")
        if os.path.isdir(rom_src):
            for root, dirs, files in os.walk(rom_src):
                for fn in sorted(files):
                    if not fn.endswith(".ips"):
                        continue
                    s = os.path.join(root, fn)
                    rel = os.path.relpath(s, un_dir)
                    d = os.path.join(dest, rel)
                    os.makedirs(os.path.dirname(d), exist_ok=True)
                    shutil.copyfile(s, d)
                    copied.append(rel)
                    if os.path.dirname(os.path.relpath(s, rom_src)):
                        skipped_nested.append(rel)
    feat_dir = os.path.join(out_root, "features", variant)
    os.makedirs(feat_dir, exist_ok=True)
    stem = "%s_%s_%s" % (key, t["label"], tid)
    feat_path = None
    if feat_ips:
        feat_path = os.path.join(feat_dir, stem + ".postgame.on-unnerf.code.ips")
        with open(feat_path, "wb") as f:
            f.write(feat_ips)
    plain_path = os.path.join(feat_dir, stem + ".postgame.on-plain.code.ips")
    with open(plain_path, "wb") as f:
        f.write(plain_ips)
    bin_dir = os.path.join(build_root, variant)
    os.makedirs(bin_dir, exist_ok=True)
    with open(os.path.join(bin_dir, key + ".code.bin"), "wb") as f:
        f.write(full)
    with open(os.path.join(bin_dir, key + ".plain.code.bin"), "wb") as f:
        f.write(plain)
    with open(os.path.join(bin_dir, key + ".lists.inc"), "w") as f:
        f.write(inc)
    with open(os.path.join(bin_dir, key + ".cave.lst"), "w") as f:
        f.write(lst)
    rec = dict(
        key=key, game=g["name"], gameKey=game, label=t["label"], title=t["title"], titleId=tid,
        codeTitleId=meta["tid"], variant=variant,
        base_code_sha1=sha1(base), base_code_size=len(base),
        unnerf=uninfo, unnerf_missing=no_un, unnerf_code_sha1=sha1(un) if uninfo else None,
        result_code_sha1=sha1(full), plain_result_code_sha1=sha1(plain),
        cave="0x%X" % cave, cave_size=len(blob), cave_free_after=page_end - cave_off - len(blob),
        hooks=[dict(function=n, at="0x%X" % a, to="0x%X" % tt, found=notes.get(
            {"SetEventFlag": "set", "CheckEventFlag": "check", "SetEventWork": "work", "GetEventWorkPtr": "wptr"}[n]))
            for n, a, tt in hooks],
        qr_checks=[dict(name=q["name"], at="0x%X" % q["at"], block_offset="0x%X" % q["block_offset"],
                        const=q["const"], patch="mov r0,#1; bx lr") for q in qr],
        champion_flag=g["champ"], champion_byte="0x%X" % syms["CHAMP_BYTE"], champion_mask="0x%X" % syms["CHAMP_MASK"],
        recur_flags=[dict(id=f[0], name=f[1]) for f in fl],
        force_true_flags=[dict(id=f[0], name=f[1]) for f in tl],
        works=[dict(id=w[0], name=w[1], battleable=w[2], rewrites=[w[3], w[4]]) for w in wl],
        work_ptr_rules=[dict(id=w[0], name=w[1], to=w[2], when=[w[3], w[4]], alsoClearWorks=list(w[5])) for w in pl],
        check_clear_rules=[dict(flag=f, clearWorks=list(w), when="the game checks the flag after the Champion") for f, w in D.chk_clear_list(game)],
        optin=optin,
        layeredfs=os.path.relpath(dest, WORK), layeredfs_code_ips=os.path.relpath(os.path.join(dest, "exefs", "code.ips"), WORK),
        layeredfs_code_ips_sha1=sha1(full_ips), romfs_ext_copied=copied,
        romfs_ext_nested_not_loaded_by_azahar=skipped_nested,
        feature_ips=os.path.relpath(feat_path, WORK) if feat_path else None,
        feature_ips_sha1=sha1(feat_ips) if feat_ips else None,
        plain_ips=os.path.relpath(plain_path, WORK), plain_ips_sha1=sha1(plain_ips),
    )
    report.append(rec)
    print("%-15s %-16s %-6s cave %X size %3d free %4d hooks %d qr %d flags %d true %d works %d wptr %d result %s ips %s" % (
        key, variant, t["label"][:6], cave, len(blob), rec["cave_free_after"], len(hooks), len(qr), len(fl), len(tl),
        len(wl), len(pl), rec["result_code_sha1"][:12], rec["layeredfs_code_ips_sha1"][:12]))
    return rec


def same_code_hacks(report, out_root, failed):
    by = {(r["key"], r["variant"]): r for r in report}
    out = []
    for name, (game, cfg) in D.SAME_CODE_HACKS.items():
        p = os.path.join(HACK_CFG, cfg)
        try:
            c = json.load(open(p))
        except OSError as e:
            failed.append("%s: %s" % (name, e))
            continue
        if c.get("code"):
            failed.append("%s: %s lists a changed code.bin; it needs its own target" % (name, cfg))
            continue
        if c.get("tid") != D.GAMES[game]["tid"]:
            failed.append("%s: title ID %s is not %s" % (name, c.get("tid"), D.GAMES[game]["tid"]))
            continue
        for (k, variant), r in by.items():
            if k != game:
                continue
            dest = os.path.join(out_root, "azahar-mods", variant, "hack-" + name, r["titleId"])
            if os.path.isdir(dest):
                shutil.rmtree(dest)
            os.makedirs(os.path.join(dest, "exefs"))
            src = os.path.join(WORK, r["layeredfs_code_ips"])
            shutil.copyfile(src, os.path.join(dest, "exefs", "code.ips"))
            rec = dict(key=name, label="hack-" + name, gameKey=game, game=r["game"], titleId=r["titleId"], variant=variant,
                       sameCodeAs=game + " v1.0", hack_config=p,
                       base_code_sha1=r["base_code_sha1"], result_code_sha1=r["result_code_sha1"],
                       plain_result_code_sha1=r["plain_result_code_sha1"],
                       layeredfs=os.path.relpath(dest, WORK),
                       layeredfs_code_ips=os.path.relpath(os.path.join(dest, "exefs", "code.ips"), WORK),
                       layeredfs_code_ips_sha1=r["layeredfs_code_ips_sha1"], romfs_ext_copied=[],
                       note="The hack ships the clean %s code, so the code patch is the %s v1.0 one. The Un-Nerf romfs_ext files are left out: the hack replaces those RomFS files." % (game, game))
            out.append(rec)
            print("%-15s %-16s same code as %s, ips %s" % (name, variant, game, rec["layeredfs_code_ips_sha1"][:12]))
    return out


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(WORK, "out-q7"))
    ap.add_argument("--build", default=os.path.join(WORK, "build-q7"))
    ap.add_argument("targets", nargs="*", default=list(D.TARGETS))
    a = ap.parse_args(argv)
    for p in (a.out, a.build):
        if os.path.isdir(p) and os.listdir(p) and os.path.abspath(p) in tuple(os.path.join(WORK, x) for x in ("out", "build", "out-q2", "build-q2", "out-q3", "build-q3", "out-q4", "build-q4", "out-q5", "build-q5", "out-q6", "build-q6")):
            raise SystemExit("refusing to overwrite the previous build in %s" % p)
    report = []
    failed = []
    for key in a.targets:
        game = D.TARGETS[key]["game"]
        variants = [("all", True, False)]
        if D.true_list(game):
            variants.append(("no-forced-events", False, False))
        if D.has_optin(game):
            variants.append(("all-optin", True, True))
        for variant, wt, oi in variants:
            try:
                build_target(key, variant, wt, report, a.out, a.build, oi)
            except Refused as e:
                failed.append("%s %s: %s" % (key, variant, e))
                print("REFUSED %s %s: %s" % (key, variant, e))
    hacks = same_code_hacks(report, a.out, failed)
    os.makedirs(a.out, exist_ok=True)
    refused_text = dict(D.WORK_PTR_REFUSED)
    pending = {fam: rows for fam, rows in D.PENDING.items()}
    with open(os.path.join(a.out, "manifest.json"), "w") as f:
        json.dump(dict(tool="gen67-postgame/3", built=report, same_code_hacks=hacks, refused=failed,
                       not_built=refused_text, pending_values=pending,
                       optin_questions=D.OPTIN_QUESTIONS, optin_answers=D.OPTIN_ANSWERS), f, indent=1)
    print("built %d, same-code hack folders %d, refused %d" % (len(report), len(hacks), len(failed)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
