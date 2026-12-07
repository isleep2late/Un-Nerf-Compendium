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
        "fanfare": 370,
        "defines": [],
        "npc": {"gfx": 223, "movementType": 9, "tiles": [(10, 8), (9, 8), (12, 5), (2, 5), (3, 6)]},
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
    "fanfare": 258,
    "defines": ["PCE_QUESTLOG"],
    "npc": {"gfx": 69, "movementType": 9, "tiles": [(11, 9), (10, 8), (11, 8), (12, 8), (13, 16)]},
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
TEXT_NPC_GOT = ("Hello! I deliver MYSTERY GIFTS.\\n"
                "This one is for you!\\p"
                "{PLAYER} received {STR_VAR_1}!")
TEXT_NPC_NONE = ("Hello! I deliver MYSTERY GIFTS.\\n"
                 "Nothing for you right now.")
TEXT_NPC_FULL = ("Hello! I deliver MYSTERY GIFTS.\\n"
                 "I have one for you, but...\\p"
                 "Your party is full. Please make\\nroom and come back for it.")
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
         ".global pce_npc_script", "pce_npc_script:",
         "    .byte 0x6A",
         "    .byte 0x5A",
         "    .byte 0x23", "    .4byte pce_deliver",
         "    .byte 0x21", "    .2byte 0x800D, 2",
         "    .byte 0x06, 1", "    .4byte pce_npc_full",
         "    .byte 0x21", "    .2byte 0x800D, 0",
         "    .byte 0x06, 1", "    .4byte pce_npc_none",
         "    .byte 0x67", "    .4byte pce_text_npc_got",
         "    .byte 0x66",
         "    .byte 0x31", "    .2byte %d" % g["fanfare"],
         "    .byte 0x32",
         "    .byte 0x6D",
         "    .byte 0x68",
         "    .byte 0x6C",
         "    .byte 0x02",
         "pce_npc_full:",
         "    .byte 0x67", "    .4byte pce_text_npc_full",
         "    .byte 0x66", "    .byte 0x6D", "    .byte 0x68", "    .byte 0x6C", "    .byte 0x02",
         "pce_npc_none:",
         "    .byte 0x67", "    .4byte pce_text_npc_none",
         "    .byte 0x66", "    .byte 0x6D", "    .byte 0x68", "    .byte 0x6C", "    .byte 0x02",
         "pce_text_npc_got:", asm_bytes(gtext(TEXT_NPC_GOT)),
         "pce_text_npc_full:", asm_bytes(gtext(TEXT_NPC_FULL)),
         "pce_text_npc_none:", asm_bytes(gtext(TEXT_NPC_NONE)),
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
    if "PCE_ONENTRY" in defines:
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


def rd32(rom, addr):
    return struct.unpack_from("<I", rom, addr - GBA)[0]


def map_headers(rom, syms):
    groups = sorted(v for k, v in syms.items() if k.startswith("gMapGroup_"))
    ends = sorted(groups + [syms["gMapGroups"]])
    out = []
    for gi in range(len(groups)):
        ptr = rd32(rom, syms["gMapGroups"] + 4 * gi)
        if ptr not in groups:
            raise BuildError("gMapGroups[%d] 0x%08X is not a map group symbol" % (gi, ptr))
        end = min(e for e in ends if e > ptr)
        for mi in range((end - ptr) // 4):
            out.append((gi, mi, rd32(rom, ptr + 4 * mi)))
    return out


def ranges_of(t):
    return t[10] & 15, (t[10] >> 4) & 15


def npc_tile_ok(rom, hdr, x, y):
    lay = rd32(rom, hdr)
    w, h = struct.unpack_from("<ii", rom, lay - GBA)
    grid = rd32(rom, lay + 12)
    ev = rd32(rom, hdr + 4)
    no, nw, nc, nb = rom[ev - GBA:ev - GBA + 4]
    objs = [rom[rd32(rom, ev + 4) - GBA + 24 * i:][:24] for i in range(no)]
    warps = [struct.unpack_from("<hh", rom, rd32(rom, ev + 8) - GBA + 8 * i) for i in range(nw)]
    coords = [struct.unpack_from("<hh", rom, rd32(rom, ev + 12) - GBA + 16 * i) for i in range(nc)]
    bgs = [struct.unpack_from("<hh", rom, rd32(rom, ev + 16) - GBA + 12 * i) for i in range(nb)]

    def cell(cx, cy):
        return struct.unpack_from("<H", rom, grid - GBA + 2 * (cy * w + cx))[0]

    def free(cx, cy):
        return 0 <= cx < w and 0 <= cy < h and (cell(cx, cy) >> 10) & 3 == 0

    blocked = set()
    for o in objs:
        ox, oy = struct.unpack_from("<hh", o, 4)
        rx, ry = ranges_of(o)
        for dx in range(-rx, rx + 1):
            for dy in range(-ry, ry + 1):
                blocked.add((ox + dx, oy + dy))
    why = []
    if not free(x, y):
        why.append("not walkable")
    if (x, y) in blocked:
        why.append("inside an NPC's spot or walk range")
    if any(abs(wx - x) + abs(wy - y) <= 1 for wx, wy in warps):
        why.append("on or next to a door/stairs")
    if (x, y) in coords or (x, y) in bgs:
        why.append("on a coord/sign event")
    static = set((struct.unpack_from("<hh", o, 4)) for o in objs)

    def reach(extra):
        start = [(wx, wy) for wx, wy in warps if free(wx, wy)]
        seen = set()
        todo = list(start)
        while todo:
            p = todo.pop()
            if p in seen or p in static or p in extra or not free(*p):
                continue
            seen.add(p)
            todo += [(p[0] + 1, p[1]), (p[0] - 1, p[1]), (p[0], p[1] + 1), (p[0], p[1] - 1)]
        return seen

    before, after = reach(set()), reach({(x, y)})
    if (x, y) not in before:
        why.append("not reachable from the door")
    if before - {(x, y)} != after:
        why.append("cuts off %d walkable tiles" % len(before - {(x, y)} - after))
    for tx, ty in sorted(static) + bgs:
        adj = {(tx + 1, ty), (tx - 1, ty), (tx, ty + 1), (tx, ty - 1)}
        if adj & before and not adj & after:
            why.append("takes the last tile to talk to (%d,%d)" % (tx, ty))
    return why, (cell(x, y) >> 12) & 15, objs, ev, (no, nw, nc, nb), (w, h)


def npc_plan(rom, g, syms):
    entry = set(g["entryLayouts"])
    centers = [(gi, mi, hp) for gi, mi, hp in map_headers(rom, syms)
               if struct.unpack_from("<H", rom, hp - GBA + 0x12)[0] in entry]
    if not centers:
        raise BuildError("no map uses an entry layout")
    pref = [tuple(t) for t in g["npc"]["tiles"]]
    res = []
    report = {}
    for c in centers:
        w, h = npc_tile_ok(rom, c[2], 0, 0)[5]
        px, py = pref[0]
        order = pref + sorted(((x, y) for x in range(w) for y in range(h) if (x, y) not in pref),
                              key=lambda t: (abs(t[0] - px) + abs(t[1] - py), t[1], t[0]))
        for t in order:
            r = npc_tile_ok(rom, c[2], *t)
            if not r[0]:
                res.append((c, t, r))
                break
            report.setdefault("%d.%d" % c[:2], {})["%d,%d" % t] = r[0]
        else:
            raise BuildError("no NPC tile fits map %d.%d" % c[:2])
    return res, report


def npc_data(rom, g, base, plan, script):
    res, _ = plan
    out = bytearray()
    headers = []
    for (gi, mi, hp), (x, y), (why, elev, objs, ev, counts, size) in res:
        lid = max([o[0] for o in objs] + [0]) + 1
        tmpl = struct.pack("<BBBxhhBBHHHIHxx", lid, g["npc"]["gfx"], 0, x, y, elev, g["npc"]["movementType"],
                           0, 0, 0, script, 0)
        objs_at = base + len(out)
        out += b"".join(objs) + tmpl
        ev_at = base + len(out)
        headers.append((hp, ev, ev_at, "%d.%d" % (gi, mi), lid, elev, [x, y]))
        out += bytes([counts[0] + 1]) + bytes(counts[1:]) + struct.pack("<I", objs_at) + bytes(rom[ev - GBA + 8:ev - GBA + 20])
    return out, headers


def patch(base_rom, g, gifts, bdir, defines=()):
    rom = bytearray(base_rom)
    g = dict(g)
    defines = list(g["defines"]) + list(defines)
    hooked = "hook" in g
    if hooked:
        g["frameTag"] = frame_tag(rom, symbols(g["elf"])[g["hook"]], g["tagAt"])
        defines.append("PCE_ONENTRY")
    else:
        g["frameTag"] = 0
    blob, own, syms = compile_blob(g, gifts, bdir, defines)
    off = g["region"]
    if rom[off:off + g["regionLen"]] != b"\xff" * g["regionLen"]:
        raise BuildError("region 0x%X is not free in the base ROM" % off)
    info = {}
    if "npc" in g:
        plan = npc_plan(rom, g, syms)
        start = (len(blob) + 3) & ~3
        data, headers = npc_data(rom, g, GBA + off + start, plan, own["pce_npc_script"])
        blob = blob + b"\xff" * (start - len(blob)) + bytes(data)
        if len(blob) > g["regionLen"]:
            raise BuildError("blob with NPC tables is larger than the region")
        for hp, ev, ev_at, name, lid, elev, xy in headers:
            if rd32(rom, hp + 4) != ev:
                raise BuildError("header moved")
            struct.pack_into("<I", rom, hp + 4 - GBA, ev_at)
        info["npc"] = {"rejected": plan[1], "gfx": g["npc"]["gfx"],
                       "maps": [{"map": n, "tile": xy, "header": "0x%08X" % hp, "events": "0x%08X" % ev_at,
                                 "localId": lid, "elevation": elev} for hp, ev, ev_at, n, lid, elev, xy in headers],
                       "script": "0x%08X" % own["pce_npc_script"]}
    rom[off:off + len(blob)] = blob
    if hooked:
        hook = syms[g["hook"]] - GBA
        clean_head = bytes.fromhex(g["hookHead"])
        if bytes(rom[hook:hook + len(clean_head)]) != clean_head:
            raise BuildError("hook site %s holds %s, not the retail bytes" % (g["hook"], rom[hook:hook + len(clean_head)].hex()))
        rom[hook:hook + 8] = hook_bytes(hook + GBA, own["pce_TryRunOnFrameMapScript"])
        info.update({"hook": "0x%08X" % (hook + GBA), "wrapper": "0x%08X" % own["pce_TryRunOnFrameMapScript"],
                     "visitRam": "0x%08X" % g["visitRam"], "frameTag": g["frameTag"]})
    script = own["pce_script"] - GBA
    word = struct.unpack_from("<I", rom, script + 2)[0]
    if word != own["pce_deliver"] | 1:
        raise BuildError("callnative word 0x%08X is not pce_deliver|1" % word)
    info.update({"region": "0x%06X" % off, "blobLen": len(blob), "table": "0x%08X" % own["pce_table"],
                 "script": "0x%08X" % own["pce_script"], "deliver": "0x%08X" % own["pce_deliver"],
                 "vars": ["0x%04X" % v for v in g["vars"]], "gifts": len(gifts)})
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
