#!/usr/bin/env python3
import argparse
import hashlib
import json
import os
import struct
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GBA = 0x08000000
MARKER = b"IS2L-G3-PCEVENT\0"
TABLE_MAGIC = 0x31454350
VISIT_MAGIC = 0x50434531

GAMES = {
    "emerald": {
        "elf": "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/emerald/pokeemerald-ref/pokeemerald.elf",
        "cleanSha1": "f3ae088181bf583e55daf962a92bb46f4f1d07b7",
        "region": 0xF00000,
        "regionLen": 0x8000,
        "visitRam": 0x0203FF00,
        "ramEnd": 0x0203CF64,
        "vars": [0x40FA, 0x40FB, 0x40FC, 0x40FD, 0x40FE],
        "entryLayouts": [61, 71, 270],
        "stayLayouts": [62],
        "hook": "TryRunOnFrameMapScript",
        "hookHead": "00b50220fff7aeff",
        "tagAt": 2,
        "fanfare": 370,
        "defines": [],
    },
}
FRLG = {
    "region": 0xF00000,
    "regionLen": 0x8000,
    "visitRam": 0x0203FF00,
    "ramEnd": 0x0203FB8C,
    "vars": [0x40C0, 0x40C1, 0x40C2, 0x40C3, 0x40C4],
    "entryLayouts": [8, 212, 271],
    "stayLayouts": [9, 316],
    "hook": "TryRunOnFrameMapScript",
    "hookHead": "00b50648007803280ad00220fff7aaff",
    "tagAt": 10,
    "fanfare": 258,
    "defines": ["PCE_QUESTLOG"],
}
PRET_FRLG = "/home/gyarados/AI/is2l-cloud/cache/pret-frlg-build/pokefirered/"
GAMES["firered"] = dict(FRLG, elf=PRET_FRLG + "pokefirered.elf", cleanSha1="41cb23d8dccc8ebd7c649cd8fbb58eeace6e2fdc")
GAMES["leafgreen"] = dict(FRLG, elf=PRET_FRLG + "pokeleafgreen.elf", cleanSha1="574fa542ffebb14be69902d1d36f1ec0a4afd71e")

SYMS = ["MapHeaderCheckScriptTable", "ScriptContext_SetupScript", "GetVarPointer", "Random", "SetMonData",
        "GetMonData2", "GetSetPokedexFlag", "SpeciesToNationalPokedexNum", "CompactPartySlots",
        "CalculatePlayerPartyCount", "StringCopy", "gPlayerParty", "gPlayerPartyCount", "gSaveBlock2Ptr",
        "gSpecialVar_Result", "gMapHeader", "gStringVar1", "gSpeciesNames", "gText_EggNickname"]

FUNCS = {"MapHeaderCheckScriptTable", "ScriptContext_SetupScript", "GetVarPointer", "Random", "SetMonData",
         "GetMonData2", "GetSetPokedexFlag", "SpeciesToNationalPokedexNum", "CompactPartySlots",
         "CalculatePlayerPartyCount", "StringCopy"}

CHARMAP = {" ": 0x00, "!": 0xAB, "?": 0xAC, ".": 0xAD, "-": 0xAE, ",": 0xB8, "'": 0xB4}
for i, c in enumerate("0123456789"):
    CHARMAP[c] = 0xA1 + i
for i, c in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZ"):
    CHARMAP[c] = 0xBB + i
for i, c in enumerate("abcdefghijklmnopqrstuvwxyz"):
    CHARMAP[c] = 0xD5 + i
CTRL = {"{PLAYER}": b"\xfd\x01", "{STR_VAR_1}": b"\xfd\x02", "\\n": b"\xfe", "\\p": b"\xfb", "\\l": b"\xfa"}

TEXT_GOT = ("Welcome! A MYSTERY GIFT delivery\\nhas arrived for you.\\p"
            "{PLAYER} received {STR_VAR_1}!")
TEXT_FULL = ("Welcome! A MYSTERY GIFT delivery\\nis waiting for you.\\p"
             "Your party is full. Please make\\nroom and come back for it.")


class BuildError(Exception):
    pass


def gtext(s):
    out = bytearray()
    i = 0
    while i < len(s):
        for k, v in CTRL.items():
            if s.startswith(k, i):
                out += v
                i += len(k)
                break
        else:
            out.append(CHARMAP[s[i]])
            i += 1
    return bytes(out) + b"\xff"


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode:
        raise BuildError("%s: %s" % (cmd[0], p.stderr[-3000:] or p.stdout[-3000:]))
    return p.stdout


def symbols(elf):
    out = {}
    for line in run(["arm-none-eabi-nm", elf]).splitlines():
        p = line.split()
        if len(p) == 3:
            out.setdefault(p[2], int(p[0], 16))
    return out


def asm_bytes(b):
    return "\n".join("    .byte " + ",".join("0x%02x" % x for x in b[i:i + 16]) for i in range(0, len(b), 16))


def frame_tag(rom, addr, at=2):
    head = struct.unpack_from("<H", rom, addr - GBA)[0]
    mov = struct.unpack_from("<H", rom, addr - GBA + at)[0]
    if head != 0xB500 or mov & 0xFF00 != 0x2000:
        raise BuildError("%s does not hold push {lr} and movs r0, #tag at +%d" % (hex(addr), at))
    return mov & 0xFF


def make_data_s(g, gifts):
    vars8 = (g["vars"] + [0] * 8)[:8]
    lay = g["entryLayouts"] + g["stayLayouts"]
    lay8 = (lay + [0xFFFF] * 8)[:8]
    if len(gifts) > 16 * len(g["vars"]):
        raise BuildError("%d gifts need more than %d saved vars" % (len(gifts), len(g["vars"])))
    s = [".section .rodata.pce, \"a\"", ".align 2", ".global pce_marker", "pce_marker:", asm_bytes(MARKER),
         ".global pce_script", "pce_script:",
         "    .byte 0x69",
         "    .byte 0x23", "    .4byte pce_deliver",
         "    .byte 0x21", "    .2byte 0x800D, 2",
         "    .byte 0x06, 1", "    .4byte pce_full",
         "    .byte 0x21", "    .2byte 0x800D, 0",
         "    .byte 0x06, 1", "    .4byte pce_none",
         "    .byte 0x67", "    .4byte pce_text_got",
         "    .byte 0x66",
         "    .byte 0x31", "    .2byte %d" % g["fanfare"],
         "    .byte 0x32",
         "    .byte 0x6D",
         "    .byte 0x68",
         "pce_none:",
         "    .byte 0x6B",
         "    .byte 0x02",
         "pce_full:",
         "    .byte 0x67", "    .4byte pce_text_full",
         "    .byte 0x66",
         "    .byte 0x6D",
         "    .byte 0x68",
         "    .byte 0x6B",
         "    .byte 0x02",
         "pce_text_got:", asm_bytes(gtext(TEXT_GOT)),
         "pce_text_full:", asm_bytes(gtext(TEXT_FULL)),
         ".align 2", ".global pce_table", "pce_table:",
         "    .4byte 0x%08x, %d" % (TABLE_MAGIC, len(gifts)),
         "    .2byte " + ",".join("0x%04x" % v for v in vars8),
         "    .2byte " + ",".join("%d" % v for v in lay8),
         "    .2byte %d, %d" % (len(g["entryLayouts"]), len(lay)),
         "    .4byte 0x%08x" % VISIT_MAGIC,
         "    .4byte %d" % g["frameTag"]]
    for gi in gifts:
        mon = bytes.fromhex(gi["pk3Encrypted"])
        if len(mon) != 100:
            raise BuildError("gift %s is %d bytes" % (gi["eventKey"], len(mon)))
        s.append(asm_bytes(mon + bytes([(1 if gi["recipientOT"] else 0) | (2 if gi["recipientID"] else 0), 0, 0, 0])))
    return "\n".join(s) + "\n"


def compile_blob(g, gifts, bdir, defines=()):
    syms = symbols(g["elf"])
    base = GBA + g["region"]
    defs = []
    for n in SYMS + (["gQuestLogState"] if "PCE_QUESTLOG" in defines else []):
        if n not in syms:
            raise BuildError("symbol %s missing" % n)
        v = syms[n] | (1 if n in FUNCS else 0)
        defs += ["--defsym", "%s=0x%08x" % (n, v)]
    defs += ["--defsym", "pce_visit=0x%08x" % g["visitRam"]]
    if g["visitRam"] < g["ramEnd"]:
        raise BuildError("visit byte inside the game's EWRAM")
    os.makedirs(bdir, exist_ok=True)
    data_s = os.path.join(bdir, "pce_data.s")
    open(data_s, "w").write(make_data_s(g, gifts))
    lds = os.path.join(bdir, "pce.ld")
    open(lds, "w").write("SECTIONS { . = 0x%08x; .all : { *(.rodata.pce) *(.text*) *(.rodata*) *(.data*) } "
                         "/DISCARD/ : { *(.bss*) *(.comment) *(.ARM.*) *(.note*) } }\n" % base)
    cflags = ["-mthumb", "-mcpu=arm7tdmi", "-O2", "-ffreestanding", "-fno-builtin", "-nostdlib", "-mlong-calls",
              "-fno-common", "-Wall", "-Werror"]
    run(["arm-none-eabi-gcc"] + cflags + ["-D" + d for d in defines] + ["-c", os.path.join(HERE, "src", "pce.c"), "-o", os.path.join(bdir, "pce.o")])
    run(["arm-none-eabi-as", "-mthumb", data_s, "-o", os.path.join(bdir, "pce_data.o")])
    elf = os.path.join(bdir, "pce.elf")
    run(["arm-none-eabi-ld", "-T", lds] + defs + [os.path.join(bdir, "pce_data.o"), os.path.join(bdir, "pce.o"),
                                               "-o", elf])
    binp = os.path.join(bdir, "pce.bin")
    run(["arm-none-eabi-objcopy", "-O", "binary", "-j", ".all", elf, binp])
    blob = open(binp, "rb").read()
    if len(blob) > g["regionLen"]:
        raise BuildError("blob 0x%X bytes is larger than the region" % len(blob))
    own = symbols(elf)
    if not blob.startswith(MARKER):
        raise BuildError("marker is not at the start of the region")
    return blob, own, syms


def hook_bytes(addr, target):
    if addr % 4:
        raise BuildError("hook site 0x%X is not word aligned" % addr)
    return struct.pack("<HHI", 0x4B00, 0x4718, target | 1)


def patch(base_rom, g, gifts, bdir, defines=()):
    rom = bytearray(base_rom)
    g = dict(g)
    g["frameTag"] = frame_tag(rom, symbols(g["elf"])[g["hook"]], g["tagAt"])
    blob, own, syms = compile_blob(g, gifts, bdir, list(g["defines"]) + list(defines))
    off = g["region"]
    if rom[off:off + g["regionLen"]] != b"\xff" * g["regionLen"]:
        raise BuildError("region 0x%X is not free in the base ROM" % off)
    hook = syms[g["hook"]] - GBA
    clean_head = bytes.fromhex(g["hookHead"])
    if bytes(rom[hook:hook + len(clean_head)]) != clean_head:
        raise BuildError("hook site %s holds %s, not the retail bytes" % (g["hook"], rom[hook:hook + len(clean_head)].hex()))
    rom[off:off + len(blob)] = blob
    rom[hook:hook + 8] = hook_bytes(hook + GBA, own["pce_TryRunOnFrameMapScript"])
    script = own["pce_script"] - GBA
    word = struct.unpack_from("<I", rom, script + 2)[0]
    if word != own["pce_deliver"] | 1:
        raise BuildError("callnative word 0x%08X is not pce_deliver|1" % word)
    info = {"region": "0x%06X" % off, "blobLen": len(blob), "hook": "0x%08X" % (hook + GBA),
            "table": "0x%08X" % own["pce_table"], "script": "0x%08X" % own["pce_script"],
            "deliver": "0x%08X" % own["pce_deliver"], "wrapper": "0x%08X" % own["pce_TryRunOnFrameMapScript"],
            "visitRam": "0x%08X" % g["visitRam"], "vars": ["0x%04X" % v for v in g["vars"]],
            "gifts": len(gifts), "frameTag": g["frameTag"]}
    return bytes(rom), info


def ips(a, b):
    out = bytearray(b"PATCH")
    i, n = 0, len(b)
    while i < n:
        if a[i] == b[i]:
            i += 1
            continue
        j = i
        while j < n and j - i < 0xFFFF and a[j] != b[j]:
            j += 1
        if i == 0x454F46:
            raise BuildError("an IPS record would start at the EOF offset")
        out += struct.pack(">I", i)[1:] + struct.pack(">H", j - i) + b[i:j]
        i = j
    return bytes(out + b"EOF")


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("game")
    ap.add_argument("--base", required=True)
    ap.add_argument("--gifts", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--ips")
    ap.add_argument("--build", required=True)
    ap.add_argument("--info")
    ap.add_argument("--define", action="append", default=[])
    a = ap.parse_args(argv)
    g = GAMES[a.game]
    doc = json.load(open(a.gifts, encoding="utf-8"))
    gifts = doc["gifts"]
    base = open(a.base, "rb").read()
    out, info = patch(base, g, gifts, a.build, a.define)
    open(a.out, "wb").write(out)
    if a.ips:
        open(a.ips, "wb").write(ips(base, out))
    info["baseSha1"] = hashlib.sha1(base).hexdigest()
    info["outSha1"] = hashlib.sha1(out).hexdigest()
    info["slots"] = [{"slot": i, "eventKey": x["eventKey"], "species": x["pkm"]["speciesName"],
                      "egg": x["pkm"]["isEgg"], "recipientOT": x["recipientOT"], "recipientID": x["recipientID"]} for i, x in enumerate(gifts)]
    if a.info:
        json.dump(info, open(a.info, "w"), indent=1)
    print(json.dumps({k: v for k, v in info.items() if k != "slots"}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
