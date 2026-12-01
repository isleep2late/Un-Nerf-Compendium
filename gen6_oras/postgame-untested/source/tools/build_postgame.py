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

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import gen67_defs as D

SRC = os.path.join(WORK, "src", "gen67_postgame.s")
CLEAN = os.path.join(WORK, "code-clean")
OUT = os.path.join(WORK, "out")
BASE = 0x100000
AS = "arm-none-eabi-as"
LD = "arm-none-eabi-ld"
OBJCOPY = "arm-none-eabi-objcopy"


class Refused(Exception):
    pass


def sha1(b):
    return hashlib.sha1(b).hexdigest()


def u32(b, o):
    return struct.unpack_from("<I", b, o)[0]


def ips_apply(src, patch):
    if patch[:5] != b"PATCH":
        raise Refused("not an IPS patch")
    out = bytearray(src)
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


def word_at(code, addr):
    return u32(code, addr - BASE)


def check_sites(game, g, code):
    fb = g["flagbase"]
    a = g["set"]
    if word_at(code, a) != 0xE3510000:
        raise Refused("%s: SetEventFlag %X does not start with cmp r1,#0" % (game, a))
    body = code[a - BASE:a - BASE + 0x80]
    if bytes.fromhex("131182e1") not in body or bytes.fromhex("0010c0e5") not in body:
        raise Refused("%s: %X has no orr/strb flag write" % (game, a))
    c = g["check"]
    if word_at(code, c) != 0xE3510000 or word_at(code, c + 4) != 0xE92D4010:
        raise Refused("%s: CheckEventFlag %X does not start with cmp r1,#0; push {r4,lr}" % (game, c))
    if bytes.fromhex("120110e1") not in code[c - BASE:c - BASE + 0x90]:
        raise Refused("%s: %X has no tst bit test" % (game, c))
    for addr in (a, c):
        seg = code[addr - BASE:addr - BASE + 0x30]
        if fb == 0x2F4:
            if bytes.fromhex("bd0f8032") not in seg:
                raise Refused("%s: %X does not add the 0x2F4 flag base" % (game, addr))
        else:
            if bytes.fromhex("010b8032") not in seg or bytes.fromhex("f50f8032") not in seg:
                raise Refused("%s: %X does not add the 0x7D4 flag base" % (game, addr))
        lim = struct.pack("<I", encode_cmp_r1(g["limit"]))
        if lim not in seg:
            raise Refused("%s: %X does not compare with the flag limit %X" % (game, addr, g["limit"]))
    w = g["work"]
    if w is not None:
        if code[w - BASE:w - BASE + 16] != bytes.fromhex("10402de90240a0e1012941e2fa0f52e3"):
            raise Refused("%s: SetEventWork %X does not match" % (game, w))


def encode_cmp_r1(v):
    for rot in range(16):
        imm = ((v << (2 * rot)) | (v >> (32 - 2 * rot))) & 0xFFFFFFFF if rot else v
        if imm < 256:
            return 0xE3510000 | (rot << 8) | imm
    raise Refused("%X is not an ARM immediate" % v)


def b_insn(at, target):
    off = target - (at + 8)
    if off % 4 or not -(1 << 25) <= off < (1 << 25):
        raise Refused("branch %X -> %X out of range" % (at, target))
    return struct.pack("<I", 0xEA000000 | ((off >> 2) & 0xFFFFFF))


def lists_inc(game, g):
    lines = []
    fl = D.flag_list(game)
    tl = D.true_list(game)
    wl = D.work_list(game)
    for fid, *_ in fl + tl:
        if not 0 < fid < g["limit"]:
            raise Refused("%s: flag %d is outside the saved flag range" % (game, fid))
    lines.append("pg_false:")
    for fid, name, *_ in fl:
        lines.append("    .hword %d" % fid)
    lines.append("    .hword 0")
    if tl:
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
    return "\n".join(lines) + "\n", fl, tl, wl


def assemble(game, g, cave, with_true):
    inc, fl, tl, wl = lists_inc(game, g)
    if not with_true:
        tl = []
        inc = inc.replace("pg_true:", "pg_true_unused:")
    tmp = tempfile.mkdtemp(prefix="pg67_")
    try:
        with open(os.path.join(tmp, "lists.inc"), "w") as f:
            f.write(inc)
        champ = g["champ"]
        syms = {
            "CHAMP_BYTE": g["flagbase"] + (champ >> 3),
            "CHAMP_MASK": 1 << (champ & 7),
            "HAS_TRUE": 1 if tl else 0,
            "HAS_WORK": 1 if wl else 0,
        }
        if syms["CHAMP_BYTE"] > 0xFFF:
            raise Refused("%s: champion byte offset too large" % game)
        obj = os.path.join(tmp, "c.o")
        cmd = [AS, "-march=armv6k", "-mfloat-abi=soft", "-I", tmp, "-o", obj, SRC]
        for k, v in syms.items():
            cmd[1:1] = ["--defsym", "%s=%d" % (k, v)]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode:
            raise Refused("%s: as failed: %s" % (game, r.stderr.strip()))
        elf = os.path.join(tmp, "c.elf")
        ld = [LD, "-Ttext=0x%X" % cave, "-e", "pg_set",
              "--defsym", "SET_RET=0x%X" % (g["set"] + 4),
              "--defsym", "CHK_RET=0x%X" % (g["check"] + 4)]
        if wl:
            ld += ["--defsym", "WORK_RET=0x%X" % (g["work"] + 4)]
        ld += ["-o", elf, obj]
        r = subprocess.run(ld, capture_output=True, text=True)
        if r.returncode:
            raise Refused("%s: ld failed: %s" % (game, r.stderr.strip()))
        binp = os.path.join(tmp, "c.bin")
        r = subprocess.run([OBJCOPY, "-O", "binary", "-j", ".text", elf, binp], capture_output=True, text=True)
        if r.returncode:
            raise Refused("%s: objcopy failed: %s" % (game, r.stderr.strip()))
        r = subprocess.run(["arm-none-eabi-nm", elf], capture_output=True, text=True)
        symtab = {}
        for line in r.stdout.splitlines():
            p = line.split()
            if len(p) == 3:
                symtab[p[2]] = int(p[0], 16)
        blob = open(binp, "rb").read()
        lst = subprocess.run(["arm-none-eabi-objdump", "-d", elf], capture_output=True, text=True).stdout
        return blob, symtab, syms, fl, tl, wl, lst, inc
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def build_game(game, variant, with_true, report):
    g = D.GAMES[game]
    clean = open(os.path.join(CLEAN, game + ".code.bin"), "rb").read()
    if sha1(clean)[:12] != g["clean_sha1"]:
        raise Refused("%s: clean code SHA-1 %s, expected %s" % (game, sha1(clean)[:12], g["clean_sha1"]))
    meta = json.load(open(os.path.join(CLEAN, "meta.json")))[game]
    un_dir = os.path.join(D.UNNERF_ROOT, g["unnerf"])
    un_ips = open(os.path.join(un_dir, "exefs", "code.ips"), "rb").read()
    un = ips_apply(clean, un_ips)
    if len(un) != len(clean):
        raise Refused("%s: Un-Nerf IPS changed the code size" % game)
    check_sites(game, g, un)
    for a in [g["set"], g["check"]] + ([g["work"]] if g["work"] else []):
        if un[a - BASE:a - BASE + 8] != clean[a - BASE:a - BASE + 8]:
            raise Refused("%s: the Un-Nerf already patches the hook site %X" % (game, a))
    text_end = meta["text"][1]
    page_end = (text_end + 0xFFF) & ~0xFFF
    pad = un[text_end:page_end]
    used = max([i for i, b in enumerate(pad) if b] + [-1]) + 1
    cave_off = (text_end + used + 0x1F) & ~0xF
    cave = cave_off + BASE
    with_true = with_true and bool(D.true_list(game))
    blob, symtab, syms, fl, tl, wl, lst, inc = assemble(game, g, cave, with_true)
    if cave_off + len(blob) > page_end:
        raise Refused("%s: cave of %d bytes at %X does not fit before the page end %X (%d free)" % (
            game, len(blob), cave, page_end + BASE, page_end - cave_off))
    if any(un[cave_off:cave_off + len(blob)]):
        raise Refused("%s: cave area %X is not empty" % (game, cave))
    out = bytearray(un)
    out[cave_off:cave_off + len(blob)] = blob
    hooks = [("SetEventFlag", g["set"], symtab["pg_set"]), ("CheckEventFlag", g["check"], symtab["pg_chk"])]
    if wl:
        hooks.append(("SetEventWork", g["work"], symtab["pg_work"]))
    for name, at, target in hooks:
        out[at - BASE:at - BASE + 4] = b_insn(at, target)
    out = bytes(out)
    full_ips = ips_make(clean, out)
    feat_ips = ips_make(un, out)
    dest = os.path.join(OUT, "azahar-mods", variant, g["tid"])
    if os.path.isdir(dest):
        shutil.rmtree(dest)
    os.makedirs(os.path.join(dest, "exefs"))
    with open(os.path.join(dest, "exefs", "code.ips"), "wb") as f:
        f.write(full_ips)
    rom_src = os.path.join(un_dir, "romfs_ext")
    copied = []
    if os.path.isdir(rom_src):
        for root, dirs, files in os.walk(rom_src):
            for fn in files:
                if not fn.endswith(".ips"):
                    continue
                s = os.path.join(root, fn)
                rel = os.path.relpath(s, un_dir)
                d = os.path.join(dest, rel)
                os.makedirs(os.path.dirname(d), exist_ok=True)
                shutil.copyfile(s, d)
                copied.append(rel)
    feat_dir = os.path.join(OUT, "features", variant)
    os.makedirs(feat_dir, exist_ok=True)
    feat_path = os.path.join(feat_dir, "%s_%s.postgame.on-unnerf.code.ips" % (game, g["tid"]))
    with open(feat_path, "wb") as f:
        f.write(feat_ips)
    bin_dir = os.path.join(WORK, "build", variant)
    os.makedirs(bin_dir, exist_ok=True)
    with open(os.path.join(bin_dir, game + ".code.bin"), "wb") as f:
        f.write(out)
    with open(os.path.join(bin_dir, game + ".lists.inc"), "w") as f:
        f.write(inc)
    with open(os.path.join(bin_dir, game + ".cave.lst"), "w") as f:
        f.write(lst)
    rec = dict(
        game=g["name"], key=game, titleId=g["tid"], variant=variant,
        clean_code_sha1=sha1(clean), unnerf_code_sha1=sha1(un), result_code_sha1=sha1(out),
        unnerf_source=os.path.join(un_dir, "exefs", "code.ips"), unnerf_ips_sha1=sha1(un_ips),
        cave="0x%X" % cave, cave_size=len(blob), cave_free_after=page_end - cave_off - len(blob),
        hooks=[dict(function=n, at="0x%X" % a, to="0x%X" % t) for n, a, t in hooks],
        champion_flag=g["champ"], champion_byte="0x%X" % syms["CHAMP_BYTE"], champion_mask="0x%X" % syms["CHAMP_MASK"],
        recur_flags=[dict(id=f[0], name=f[1]) for f in fl],
        force_true_flags=[dict(id=f[0], name=f[1]) for f in tl],
        works=[dict(id=w[0], name=w[1], battleable=w[2], rewrites=[w[3], w[4]]) for w in wl],
        layeredfs=os.path.relpath(dest, WORK), layeredfs_code_ips_sha1=sha1(full_ips), romfs_ext_copied=copied,
        feature_ips=os.path.relpath(feat_path, WORK), feature_ips_sha1=sha1(feat_ips),
    )
    report.append(rec)
    print("%-3s %-8s cave %X size %3d free %4d hooks %d flags %d true %d works %d result %s ips %s" % (
        game, variant, cave, len(blob), rec["cave_free_after"], len(hooks), len(fl), len(tl), len(wl),
        rec["result_code_sha1"][:12], rec["layeredfs_code_ips_sha1"][:12]))


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("games", nargs="*", default=list(D.GAMES))
    a = ap.parse_args(argv)
    report = []
    failed = []
    for game in a.games:
        variants = [("all", True)]
        if D.true_list(game):
            variants.append(("no-forced-events", False))
        for variant, wt in variants:
            try:
                build_game(game, variant, wt, report)
            except Refused as e:
                failed.append("%s %s: %s" % (game, variant, e))
                print("REFUSED %s %s: %s" % (game, variant, e))
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "manifest.json"), "w") as f:
        json.dump(dict(tool="gen67-postgame/1", built=report, refused=failed), f, indent=1)
    print("built %d, refused %d" % (len(report), len(failed)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
