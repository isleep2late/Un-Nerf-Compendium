#!/usr/bin/env python3
"""Ruby/Sapphire (rev 0, USA) Un-Nerf post-game build (UNC plan 5.4).

Input: the current Un-Nerf build of each game (base/, the s8-20a-rs pipeline output).
Output: out/<id>.gba, out/<id>.postgame.ips (on the Un-Nerf ROM),
out/<id>.full.ips (on the clean dump, when the clean dump is found), out/<id>.report.json.
"""
import hashlib
import json
import os
import struct
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.dirname(HERE)
REF = os.path.join(WORK, "ref", "pokeruby")
SRC = os.path.join(WORK, "src", "postgame_cave.s")
BUILD = os.path.join(WORK, "build")
OUT = os.path.join(WORK, "out")

CAVE = 0x086C0000
CAVE_MAX = 0x1000
STEVEN_TAIL_OFFSET = 0x36
VAR_CAVE_OF_ORIGIN_B4F_STATE = 0x409B
VAR_TEMP_9 = 0x4009

CLEAN_DIR = "/path/to/AI/is2l-cloud/s8-20a-rs-work/in"

VERSIONS = {
    "ruby": {
        "id": "ruby-en-r0+unnerf+postgame",
        "define": "RUBY",
        "elf": os.path.join(REF, "pokeruby.elf"),
        "base": os.path.join(WORK, "base", "ruby-en-r0+unnerf.gba"),
        "baseSha1": "b63f54821f409c19d060f4438ea941e2b8084878",
        "clean": os.path.join(CLEAN_DIR, "Pokemon - Ruby Version (USA).gba"),
        "cleanSha1": "f28b6ffc97847e94a6c21a63cacf633ee5c8df1e",
    },
    "sapphire": {
        "id": "sapphire-en-r0+unnerf+postgame",
        "define": "SAPPHIRE",
        "elf": os.path.join(REF, "pokesapphire.elf"),
        "base": os.path.join(WORK, "base", "sapphire-en-r0+unnerf.gba"),
        "baseSha1": "a2f193b7167979973362069c7ddbc7d581da5e8b",
        "clean": os.path.join(CLEAN_DIR, "Pokemon - Sapphire Version (USA).gba"),
        "cleanSha1": "3ccbbd45f8553c36463f13b938e833f652b793e4",
    },
}


def sha1(b):
    return hashlib.sha1(b).hexdigest()


def run(cmd, **kw):
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True, **kw)


def symbols(elf):
    out = subprocess.run(["arm-none-eabi-nm", elf], check=True, capture_output=True, text=True).stdout
    syms = {}
    for line in out.splitlines():
        parts = line.split()
        if len(parts) == 3:
            syms.setdefault(parts[2], int(parts[0], 16))
    return syms


def rom_off(addr):
    assert 0x08000000 <= addr < 0x0A000000, hex(addr)
    return addr - 0x08000000


def le32(v):
    return struct.pack("<I", v)


class Patcher:
    def __init__(self, rom, clean):
        self.rom = bytearray(rom)
        self.clean = clean
        self.sites = []

    def put(self, addr, pre, post, what, check_clean=True):
        o = rom_off(addr)
        cur = bytes(self.rom[o:o + len(pre)])
        if cur != pre:
            raise SystemExit("pre-image mismatch at %s (%s): have %s want %s" % (hex(addr), what, cur.hex(), pre.hex()))
        if check_clean and self.clean is not None and self.clean[o:o + len(pre)] != pre:
            raise SystemExit("site %s (%s) is not vanilla in the clean dump" % (hex(addr), what))
        assert len(pre) == len(post)
        self.rom[o:o + len(post)] = post
        self.sites.append({"rom": hex(o), "addr": hex(addr), "pre": pre.hex(), "post": post.hex(), "what": what})


def inline_includes(path, depth=0):
    if depth > 8:
        raise SystemExit("include depth")
    out = []
    for line in open(path):
        s = line.strip()
        if s.startswith(".include ") and depth >= 0:
            name = s.split('"')[1]
            for root in (os.path.dirname(path), REF):
                cand = os.path.join(root, name)
                if os.path.exists(cand):
                    out.append(inline_includes(cand, depth + 1))
                    break
            else:
                raise SystemExit("include not found: %s" % name)
        else:
            out.append(line)
    return "".join(out)


def build_cave(ver, cfg, syms):
    bdir = os.path.join(BUILD, ver)
    os.makedirs(bdir, exist_ok=True)
    pre = os.path.join(bdir, "cave.i")
    obj = os.path.join(bdir, "cave.o")
    elf = os.path.join(bdir, "cave.elf")
    binf = os.path.join(bdir, "cave.bin")
    lds = os.path.join(bdir, "cave.ld")
    with open(lds, "w") as f:
        f.write("SECTIONS\n{\n  . = 0x%08X;\n  .cave : { *(.text.cave) *(.rodata.cave) *(.data.cave) }\n"
                "  /DISCARD/ : { *(.comment) *(.ARM.attributes) *(.text) *(.data) *(.bss) }\n}\n" % CAVE)
    flat = os.path.join(bdir, "cave.flat.s")
    with open(flat, "w") as f:
        f.write(inline_includes(SRC))
    run(["arm-none-eabi-gcc", "-E", "-P", "-x", "assembler-with-cpp", "-nostdinc", "-undef",
         "-iquote", os.path.join(REF, "include"), "-I", os.path.join(REF, "include"), "-I", REF,
         "-D", cfg["define"], "-D", "REVISION=0", "-D", "ENGLISH", "-D", "DEBUG=0", "-D", "MODERN=0",
         flat, "-o", pre])
    run(["arm-none-eabi-as", "-mcpu=arm7tdmi", "-I", REF, "--defsym", "%s=1" % cfg["define"],
         "--defsym", "REVISION=0", "--defsym", "ENGLISH=1", "--defsym", "DEBUG=0", "--defsym", "MODERN=0",
         "--defsym", "STEVEN_TAIL_OFFSET=%d" % STEVEN_TAIL_OFFSET, "-o", obj, pre])
    run(["arm-none-eabi-ld", "-T", lds, "--just-symbols=%s" % cfg["elf"], "-o", elf, obj])
    run(["arm-none-eabi-objcopy", "-O", "binary", "-j", ".cave", elf, binf])
    cave = open(binf, "rb").read()
    if len(cave) > CAVE_MAX:
        raise SystemExit("cave too large: %d" % len(cave))
    csyms = symbols(elf)
    return cave, csyms, elf


def ips(src, dst):
    assert len(src) == len(dst)
    out = bytearray(b"PATCH")
    i = 0
    n = len(dst)
    while i < n:
        if src[i] == dst[i]:
            i += 1
            continue
        j = i
        while j < n and j - i < 0xFFFF and src[j] != dst[j]:
            j += 1
        start = i
        if start == 0x454F46:
            start -= 1
        chunk = dst[start:j]
        out += struct.pack(">I", start)[1:] + struct.pack(">H", len(chunk)) + chunk
        i = j
    out += b"EOF"
    return bytes(out)


def ips_apply(src, patch):
    rom = bytearray(src)
    assert patch[:5] == b"PATCH"
    p = 5
    while patch[p:p + 3] != b"EOF":
        off = int.from_bytes(patch[p:p + 3], "big")
        size = int.from_bytes(patch[p + 3:p + 5], "big")
        p += 5
        if size == 0:
            rl = int.from_bytes(patch[p:p + 2], "big")
            rom[off:off + rl] = patch[p + 2:p + 3] * rl
            p += 3
        else:
            rom[off:off + size] = patch[p:p + size]
            p += size
    return bytes(rom)


def build(ver):
    cfg = VERSIONS[ver]
    base = open(cfg["base"], "rb").read()
    if sha1(base) != cfg["baseSha1"]:
        raise SystemExit("%s: base is not the Un-Nerf build %s" % (ver, cfg["baseSha1"]))
    clean = None
    if os.path.exists(cfg["clean"]):
        clean = open(cfg["clean"], "rb").read()
        if sha1(clean) != cfg["cleanSha1"]:
            raise SystemExit("%s: clean dump SHA-1 mismatch" % ver)
    syms = symbols(cfg["elf"])
    cave, csyms, cave_elf = build_cave(ver, cfg, syms)
    S = lambda n: syms[n]
    C = lambda n: csyms[n]
    P = Patcher(base, clean)

    o = rom_off(CAVE)
    if any(b != 0xFF for b in base[o:o + len(cave) + 16]):
        raise SystemExit("cave area is not free")
    if clean is not None and any(b != 0xFF for b in clean[o:o + len(cave) + 16]):
        raise SystemExit("cave area is not free in the clean dump")

    a = S("IsMirageIslandPresent")
    o = rom_off(a)
    P.put(a, bytes(base[o:o + 4]), bytes.fromhex("01207047"),
          "IsMirageIslandPresent: movs r0,#1; bx lr (Mirage Island always there)")

    f = S("ClearTempFieldEventData")
    o = rom_off(f)
    tail = bytes(base[o + 0x28:o + 0x34])
    if f % 4 or tail[0:2] != b"\x06\x48" or tail[6:10] != b"\x01\xbc\x00\x47":
        raise SystemExit("ClearTempFieldEventData shape differs: %s" % tail.hex())
    post = bytes.fromhex("014b1847c046c046") + le32(C("PostgameHook_ClearTempFieldEventData") | 1)
    P.put(f + 0x28, tail, post,
          "ClearTempFieldEventData+0x28: ldr r3,=PostgameHook|1; bx r3 (tail jump; the hook does FlagClear(FLAG_SYS_CTRL_OBJ_DELETE), the post-game table, pop {pc})")

    hof = S("EverGrandeCity_HallOfFame_EventScript_EnterHallOfFame")
    needle = b"\x04" + le32(S("EverGrandeCity_HallOfFame_EventScript_SetGameClearFlags"))
    o = rom_off(hof)
    win = bytes(base[o:o + 0x100])
    if win.count(needle) != 1:
        raise SystemExit("HoF call site not unique: %d" % win.count(needle))
    at = hof + win.index(needle) + 1
    P.put(at, needle[1:], le32(C("Postgame_HallOfFame_SetGameClearFlags")),
          "EnterHallOfFame: call SetGameClearFlags -> call Postgame_HallOfFame_SetGameClearFlags (calls the original first)")

    steven = S("GraniteCave_StevensRoom_EventScript_15CBFA")
    o = rom_off(steven) + STEVEN_TAIL_OFFSET
    want_tail = b"\x0f\x00" + le32(S("GraniteCave_StevensRoom_Text_194C8D"))
    if bytes(base[o:o + 6]) != want_tail:
        raise SystemExit("Steven tail offset wrong: %s" % bytes(base[o:o + 6]).hex())
    objs = S("GraniteCave_StevensRoom_ObjectEvents")
    P.put(objs + 16, le32(steven), le32(C("Postgame_GraniteCave_Steven")),
          "GraniteCave_StevensRoom object 1 (Steven) script -> Postgame_GraniteCave_Steven (falls through to the original before the Champion)")

    ev = S("CaveOfOrigin_B4F_MapEvents")
    o = rom_off(ev)
    ncoord = base[o + 2]
    coords = struct.unpack_from("<I", base, o + 12)[0]
    found = None
    for i in range(ncoord):
        c = coords + 16 * i
        co = rom_off(c)
        x, y, elev, _, var, val, _, scr = struct.unpack_from("<HHBBHHHI", base, co)
        if (x, y) == (9, 13) and scr == S("CaveOfOrigin_B4F_EventScript_15DDD7"):
            if var != VAR_CAVE_OF_ORIGIN_B4F_STATE or val != 0:
                raise SystemExit("B4F trigger var/value differ: %x %x" % (var, val))
            found = c
    if found is None:
        raise SystemExit("B4F 9,13 trigger not found")
    P.put(found + 6, struct.pack("<H", VAR_CAVE_OF_ORIGIN_B4F_STATE), struct.pack("<H", VAR_TEMP_9),
          "CaveOfOrigin_B4F coord event 9,13: var VAR_CAVE_OF_ORIGIN_B4F_STATE -> VAR_TEMP_9 (value 0)")
    P.put(found + 12, le32(S("CaveOfOrigin_B4F_EventScript_15DDD7")), le32(C("Postgame_CaveOfOrigin_B4F_Trigger")),
          "CaveOfOrigin_B4F coord event 9,13: script -> Postgame_CaveOfOrigin_B4F_Trigger (the story script first while the state var is 0)")

    o = rom_off(CAVE)
    P.put(CAVE, b"\xff" * len(cave), cave, "cave: hook, roamer routine, flag table, event scripts", check_clean=True)

    rom = bytes(P.rom)
    os.makedirs(OUT, exist_ok=True)
    gba = os.path.join(OUT, cfg["id"] + ".gba")
    open(gba, "wb").write(rom)
    pg_ips = ips(base, rom)
    assert ips_apply(base, pg_ips) == rom
    pg_path = os.path.join(OUT, cfg["id"] + ".postgame.ips")
    open(pg_path, "wb").write(pg_ips)
    files = {
        "gba": {"path": gba, "sha1": sha1(rom), "size": len(rom)},
        "postgameIps": {"path": pg_path, "sha1": sha1(pg_ips), "appliesTo": cfg["baseSha1"]},
    }
    if clean is not None:
        full = ips(clean, rom)
        assert ips_apply(clean, full) == rom
        fp = os.path.join(OUT, cfg["id"] + ".full.ips")
        open(fp, "wb").write(full)
        files["fullIps"] = {"path": fp, "sha1": sha1(full), "appliesTo": cfg["cleanSha1"]}
        alone = ips_apply(clean, pg_ips)
        files["postgameOnCleanSha1"] = sha1(alone)

    flags = []
    t = rom_off(C("gPostgameRegenFlags"))
    while True:
        v = struct.unpack_from("<H", rom, t)[0]
        if v == 0xFFFF:
            break
        flags.append(hex(v))
        t += 2

    report = {
        "id": cfg["id"],
        "base": {"path": cfg["base"], "sha1": cfg["baseSha1"]},
        "clean": cfg["cleanSha1"],
        "cave": {"addr": hex(CAVE), "rom": hex(rom_off(CAVE)), "len": len(cave), "sha1": sha1(cave)},
        "caveSymbols": {k: hex(v) for k, v in sorted(csyms.items()) if k.startswith(("Postgame", "gPostgame"))},
        "regenFlags": {"count": len(flags), "ids": flags},
        "sites": P.sites,
        "files": files,
        "result": {"sha1": sha1(rom), "size": len(rom)},
    }
    rp = os.path.join(OUT, cfg["id"] + ".report.json")
    with open(rp, "w") as f:
        json.dump(report, f, indent=1)
    print("%s: %s sha1 %s, cave %d bytes, %d sites, %d regen flags" % (ver, gba, sha1(rom), len(cave), len(P.sites), len(flags)))
    return report


def main():
    vers = sys.argv[1:] or ["ruby", "sapphire"]
    for v in vers:
        build(v)


if __name__ == "__main__":
    main()
