#!/usr/bin/env python3
import argparse, hashlib, json, os, re, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.dirname(HERE)
REF = os.path.join(WORK, "pokeemerald-ref")
ELF = os.path.join(REF, "pokeemerald.elf")
CLEAN = os.path.join(WORK, "base", "emerald-clean.gba")
IPS3 = os.path.join(WORK, "base", "3_Emerald_Full_Hackmons_v3.ips")
CLEAN_SHA1 = "f3ae088181bf583e55daf962a92bb46f4f1d07b7"
PREFIX = "arm-none-eabi-"
CHOICES = os.path.join(os.path.dirname(WORK), "gen3-choices")

CAVE_START = 0x08E40000
CAVE_LIMIT = 0x08E48000
EXISTING_CAVES = [(0x0837F260, 0x0837F314)]

HOOKS = {
    ".hook_cleartemp": ("ClearTempFieldEventData", 0x0809D344, 0x5C),
    ".hook_eon": ("ShouldDistributeEonTicket", 0x0813B514, 0x20),
    ".hook_mirage": ("IsMirageIslandPresent", 0x0813793C, 0x4C),
    ".hook_mgman": ("CableClub_EventScript_MysteryGiftMan", 0x08276B03, 5),
    ".hook_steven": ("GraniteCave_StevensRoom_EventScript_Steven", 0x0822DC7B, 5),
}

EXPECTED_PREIMAGE = {
    0x08276B03: bytes.fromhex("260d80f801"),
    0x0822DC7B: bytes.fromhex("6a5a0f005add220809041604801201"),
}

FUNCS = ["FlagGet", "FlagClear", "VarGet", "InitRoamer", "GetMonData2", "GetMirageRnd"]


def run(cmd, cwd=None, inp=None, log=None):
    if log:
        log.write("$ " + (cmd if isinstance(cmd, str) else " ".join(cmd)) + "\n")
    p = subprocess.run(cmd, cwd=cwd, input=inp, shell=isinstance(cmd, str),
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if log:
        if p.stderr:
            log.write(p.stderr.decode(errors="replace"))
    if p.returncode != 0:
        sys.stderr.write(p.stderr.decode(errors="replace"))
        raise SystemExit("command failed: %s" % (cmd if isinstance(cmd, str) else " ".join(cmd)))
    return p.stdout


def sha1(b):
    return hashlib.sha1(b).hexdigest()


def read_syms():
    out = run([PREFIX + "nm", ELF]).decode()
    syms = {}
    for line in out.splitlines():
        parts = line.split()
        if len(parts) != 3:
            continue
        addr, typ, name = parts
        if not re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", name):
            continue
        syms.setdefault(name, []).append((int(addr, 16), typ))
    return syms


def write_syms_ld(syms, path, extra):
    lines = []
    for name, vals in sorted(syms.items()):
        if name.startswith("PG_"):
            continue
        addr, typ = vals[0]
        if typ in "Tt":
            continue
        if typ in "Aa" and addr > 0xFFFFFFFF:
            continue
        lines.append("%s = 0x%08X;" % (name, addr))
    for k, v in extra.items():
        lines.append("%s = 0x%08X;" % (k, v))
    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")


def unique_addr(syms, name):
    vals = syms.get(name)
    if not vals:
        raise SystemExit("symbol missing in reference ELF: " + name)
    addrs = {a for a, t in vals}
    if len(addrs) != 1:
        raise SystemExit("ambiguous symbol in reference ELF: " + name)
    return vals[0][0]


def parse_ips(data):
    if data[:5] != b"PATCH":
        raise SystemExit("bad IPS header")
    i = 5
    recs = []
    while True:
        if data[i:i + 3] == b"EOF":
            break
        off = int.from_bytes(data[i:i + 3], "big")
        size = int.from_bytes(data[i + 3:i + 5], "big")
        i += 5
        if size == 0:
            rl = int.from_bytes(data[i:i + 2], "big")
            val = data[i + 2:i + 3]
            i += 3
            recs.append((off, val * rl))
        else:
            recs.append((off, data[i:i + size]))
            i += size
    return recs


def apply_ips(rom, recs):
    rom = bytearray(rom)
    for off, chunk in recs:
        rom[off:off + len(chunk)] = chunk
    return bytes(rom)


def make_ips(a, b):
    assert len(a) == len(b)
    out = bytearray(b"PATCH")
    i = 0
    n = len(a)
    while i < n:
        if a[i] == b[i]:
            i += 1
            continue
        j = i
        while j < n and j - i < 0xFFFF:
            if a[j] != b[j]:
                j += 1
                continue
            k = j
            while k < n and k - j < 6 and a[k] == b[k]:
                k += 1
            if k < n and k - j < 6 and a[k] != b[k] and (k - i) < 0xFFFF:
                j = k
                continue
            break
        start = i
        if start == 0x454F46:
            start -= 1
        chunk = b[start:j]
        out += start.to_bytes(3, "big") + len(chunk).to_bytes(2, "big") + chunk
        i = j
    out += b"EOF"
    return bytes(out)


def section_table(elf):
    out = run([PREFIX + "readelf", "-S", "-W", elf]).decode()
    secs = {}
    for line in out.splitlines():
        m = re.match(r"\s*\[\s*\d+\]\s+(\S+)\s+(\S+)\s+([0-9a-f]+)\s+([0-9a-f]+)\s+([0-9a-f]+)", line)
        if m:
            secs[m.group(1)] = (m.group(2), int(m.group(3), 16), int(m.group(5), 16))
    return secs


def build_variant(name, mirage_always, new_placement, syms, base, clean, bdir, outdir, log):
    vdir = os.path.join(bdir, name)
    os.makedirs(vdir, exist_ok=True)
    inc = ["-I", os.path.join(REF, "include"), "-I", bdir]
    cc = [PREFIX + "gcc", "-mthumb", "-mcpu=arm7tdmi", "-O2", "-ffreestanding", "-fno-builtin",
          "-nostdlib", "-fno-common", "-Wall", "-Werror",
          "-DPG_GIFTS=%d" % (0 if os.environ.get("PG_NO_GIFTS") == "1" else 1)] + inc
    run(cc + ["-c", os.path.join(HERE, "postgame.c"), "-o", os.path.join(vdir, "postgame.o")], log=log)

    preproc = os.path.join(REF, "tools", "preproc", "preproc")
    charmap = os.path.join(REF, "charmap.txt")
    for src, obj in ((os.path.join(bdir, "flags.s"), "flags.o"), (os.path.join(HERE, "scripts.s"), "scripts.o")):
        s1 = run([preproc, src, charmap], cwd=REF, log=log)
        s2 = run([PREFIX + "cpp", "-I", "include", "-DPG_NEW_PLACEMENT=%d" % (1 if new_placement else 0), "-"], cwd=REF, inp=s1, log=log)
        s3 = run([preproc, "-ie", src, charmap], cwd=REF, inp=s2, log=log)
        run([PREFIX + "as", "-mcpu=arm7tdmi", "--defsym", "MODERN=0", "-I", REF, "-o",
             os.path.join(vdir, obj)], cwd=REF, inp=s3, log=log)

    run([PREFIX + "as", "-mcpu=arm7tdmi",
         "--defsym", "PG_MIRAGE_ALWAYS=%d" % (1 if mirage_always else 0),
         "--defsym", "PG_ADDR_FlagGet=0x%08X" % (unique_addr(syms, "FlagGet") | 1),
         "-o", os.path.join(vdir, "hooks.o"), os.path.join(HERE, "hooks.s")], log=log)

    libgcc = run([PREFIX + "gcc", "-mthumb", "-mcpu=arm7tdmi", "-print-libgcc-file-name"]).decode().strip()
    shutil.copy(os.path.join(HERE, "link.ld"), os.path.join(vdir, "link.ld"))
    shutil.copy(os.path.join(bdir, "syms.ld"), os.path.join(vdir, "syms.ld"))
    pelf = os.path.join(vdir, "postgame.elf")
    run([PREFIX + "ld", "-T", "link.ld", "-Map", "postgame.map", "-o", pelf,
         "postgame.o", "flags.o", "scripts.o", "hooks.o", libgcc], cwd=vdir, log=log)

    secs = section_table(pelf)
    if ".bss" in secs and secs[".bss"][2] != 0:
        raise SystemExit("cave code must not use RAM (.bss is not empty)")
    rom = bytearray(base)
    written = []
    wanted = [".pgcave"] + list(HOOKS.keys())
    for sec in wanted:
        if sec not in secs:
            raise SystemExit("missing section " + sec)
        _, addr, size = secs[sec]
        binp = os.path.join(vdir, sec.strip(".") + ".bin")
        run([PREFIX + "objcopy", "-O", "binary", "-j", sec, pelf, binp], log=log)
        blob = open(binp, "rb").read()
        if len(blob) != size:
            raise SystemExit("size mismatch in " + sec)
        off = addr - 0x08000000
        if sec == ".pgcave":
            if addr + size > CAVE_LIMIT:
                raise SystemExit("cave overflow")
            for lo, hi in EXISTING_CAVES:
                if not (addr + size <= lo or addr >= hi):
                    raise SystemExit("cave overlaps an existing Un-Nerf cave")
            if any(c != 0xFF for c in base[off:off + size]):
                raise SystemExit("cave region not free in base image")
        else:
            fname, faddr, fsize = HOOKS[sec]
            if unique_addr(syms, fname) != faddr:
                raise SystemExit("hook address mismatch for " + fname)
            if size > fsize:
                raise SystemExit("hook %s larger than %s" % (sec, fname))
            if base[off:off + size] != clean[off:off + size]:
                raise SystemExit("hook %s overlaps bytes changed by IPS 1-3" % sec)
            exp = EXPECTED_PREIMAGE.get(addr)
            if exp is not None and clean[off:off + len(exp)] != exp:
                raise SystemExit("pre-image mismatch at 0x%08X" % addr)
        rom[off:off + size] = blob
        written.append((sec, addr, size))
    rom = bytes(rom)

    pg_only = apply_ips(clean, [])
    pg_only = bytearray(clean)
    for sec, addr, size in written:
        off = addr - 0x08000000
        pg_only[off:off + size] = rom[off:off + size]
    pg_only = bytes(pg_only)

    ips4 = make_ips(clean, pg_only)
    union = make_ips(clean, rom)
    if apply_ips(clean, parse_ips(ips4)) != pg_only:
        raise SystemExit("IPS 4 round trip failed")
    if apply_ips(clean, parse_ips(union)) != rom:
        raise SystemExit("union IPS round trip failed")
    if apply_ips(base, parse_ips(ips4)) != rom:
        raise SystemExit("IPS 3 (and the choices IPS) then IPS 4 does not give the union result")

    tag = name
    paths = {
        "rom": os.path.join(outdir, "Emerald_UnNerf_Postgame_%s.gba" % tag),
        "ips4": os.path.join(outdir, "4_Emerald_Postgame_%s.ips" % tag),
        "union": os.path.join(outdir, "Emerald_UnNerf_Full_Hackmons_v3_plus_Postgame_%s.ips" % tag),
    }
    open(paths["rom"], "wb").write(rom)
    open(paths["ips4"], "wb").write(ips4)
    open(paths["union"], "wb").write(union)
    shutil.copy(os.path.join(vdir, "postgame.map"), os.path.join(outdir, "postgame_%s.map" % tag))
    lines = ["variant %s mirage_always=%d new_placement=%d" % (name, mirage_always, new_placement)]
    for sec, addr, size in written:
        lines.append("  %-16s 0x%08X size 0x%X" % (sec, addr, size))
    for k, p in paths.items():
        lines.append("  %-6s %s sha1 %s" % (k, os.path.basename(p), sha1(open(p, "rb").read())[:12]))
    return "\n".join(lines)


def build_choices(clean, base, bdir, outdir, log):
    sys.path.insert(0, CHOICES)
    import choices
    ch = choices.build("emerald", os.path.join(bdir, "choices"))
    with open(os.path.join(outdir, "choices-emerald.json"), "w") as f:
        json.dump(ch, f, indent=1)
        f.write("\n")
    for hsec, (fname, faddr, fsize) in HOOKS.items():
        for st in ch["sites"]:
            o = int(st["rom"], 16) + 0x08000000
            n = len(st["post"]) // 2
            if o < faddr + fsize and faddr < o + n:
                raise SystemExit("choices site %s overlaps hook %s" % (st["rom"], hsec))
    for st in ch["sites"]:
        o = int(st["rom"], 16)
        if base[o:o + len(st["pre"]) // 2] != clean[o:o + len(st["pre"]) // 2]:
            raise SystemExit("choices site %s overlaps bytes changed by IPS 1-3" % st["rom"])
    out = choices.apply(base, ch["sites"])
    c_ips = make_ips(base, out)
    u_ips = make_ips(clean, out)
    if apply_ips(base, parse_ips(c_ips)) != out or apply_ips(clean, parse_ips(u_ips)) != out:
        raise SystemExit("choices IPS round trip failed")
    if apply_ips(apply_ips(clean, parse_ips(c_ips)), parse_ips(open(IPS3, "rb").read())) != out:
        raise SystemExit("the choices IPS does not stack on IPS 3 in either order")
    paths = {"3c_Emerald_AllChoices.ips": c_ips, "Emerald_UnNerf_Full_Hackmons_v3_plus_AllChoices.ips": u_ips,
             "Emerald_UnNerf_AllChoices.gba": out}
    for n, b in paths.items():
        open(os.path.join(outdir, n), "wb").write(b)
        log.write("choices %s sha1 %s\n" % (n, sha1(b)))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(WORK, "out-q4"))
    ap.add_argument("--build", default=os.path.join(WORK, "build-q4"))
    ap.add_argument("--variants", default="main")
    args = ap.parse_args()
    bdir = args.build
    os.makedirs(bdir, exist_ok=True)
    os.makedirs(args.out, exist_ok=True)
    log = open(os.path.join(args.out, "build.log"), "w")

    clean = open(CLEAN, "rb").read()
    if sha1(clean) != CLEAN_SHA1:
        raise SystemExit("base ROM is not retail Emerald (USA/Europe)")
    if sha1(open(os.path.join(REF, "pokeemerald.gba"), "rb").read()) != CLEAN_SHA1:
        raise SystemExit("reference ELF build does not match retail")
    base = apply_ips(clean, parse_ips(open(IPS3, "rb").read()))
    if os.environ.get("PG_NO_CHOICES") != "1":
        base = build_choices(clean, base, bdir, args.out, log)

    syms = read_syms()
    resume = unique_addr(syms, "GraniteCave_StevensRoom_EventScript_Steven") + 10
    write_syms_ld(syms, os.path.join(bdir, "syms.ld"), {"PG_Steven_Resume": resume})
    with open(os.path.join(bdir, "pg_funcs.h"), "w") as f:
        for fn in FUNCS:
            f.write("#define PG_ADDR_%s 0x%08Xu\n" % (fn, unique_addr(syms, fn) | 1))
    run([sys.executable, os.path.join(HERE, "gen_tables.py"), REF,
         os.path.join(bdir, "flags.s"), os.path.join(args.out, "regen_table.tsv")], log=log)

    table = {
        "main": (True, True),
        "mirage-postgame": (False, True),
        "no-newplacement": (True, False),
    }
    report = []
    for v in args.variants.split(","):
        mirage_always, new_placement = table[v]
        report.append(build_variant(v, mirage_always, new_placement, syms, base, clean, bdir, args.out, log))
    txt = "\n".join(report)
    log.write(txt + "\nBUILD OK\n")
    log.close()
    print(txt)
    print("BUILD OK")


main()
