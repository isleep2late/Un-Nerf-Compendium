#!/usr/bin/env python3
import argparse
import hashlib
import json
import os
import re
import struct
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
KEEP_OVERLAYS = set(x for x in os.environ.get("CAPS_KEEP_OVERLAYS", "").split(",") if x)
from gen5_postgame import Rom, PatchError, blz_decompress, crc16, narc_build, narc_parse, u32

GAMES = {"IRBO": ("Black", "bw1"), "IRAO": ("White", "bw1"), "IREO": ("Black 2", "bw2"), "IRDO": ("White 2", "bw2")}
REVISION = "USA/Europe (NDSi Enhanced)"
ARM9_RAM = 0x02004000
ITCM = 0x01FF8000
RAW_HEAD = 0x4000
EV_TOTAL_RETAIL = 510
EV_TOTAL_NEW = 6 * 255
GROW_ARC = "a/0/1/7"
GROW_LAST = 255
GROW_ENTRIES = GROW_LAST + 2
GROW_BUF = 0x410
CAVE_SIZE = 0x460
SCRIPT_ARC = {"bw1": "a/0/5/7", "bw2": "a/0/5/6"}

LEVEL255 = [
    dict(name="CalcLevelByExp loop to level 255", region="arm9", pat="88002058a84204d8481c0004010c6529f6d3",
         at=14, retail="6529f6d3", new="ff29f6d9", fam=("bw1", "bw2")),
    dict(name="experience add clamp at level 255", region="arm9", pat="317e28886422", at=4,
         retail="6422", new="ff22", fam=("bw2",)),
    dict(name="battle: no experience at level 255 (was 100)", region="ov", pat="0f21041c........6428..da", at=8,
         retail="6428", new="ff28", fam=("bw1", "bw2")),
    dict(name="battle: level-up step below 255", region="ov", pat="2a7e0e1c642a00d3", at=4,
         retail="642a", new="ff2a", fam=("bw1", "bw2")),
    dict(name="battle: experience cap is the level-255 value", region="ov", pat="9089515c024b64221847", at=6,
         retail="6422", new="ff22", fam=("bw1", "bw2")),
    dict(name="battle UI: experience bar check (a)", region="ov", pat="38b5051c0c1c101c0f21........6428..da", at=14,
         retail="6428", new="ff28", fam=("bw2",)),
    dict(name="battle UI: experience bar check (b)", region="ov", pat="005d64283cd2301c", at=2,
         retail="6428", new="ff28", fam=("bw1", "bw2")),
    dict(name="battle UI: experience bar check (c)", region="ov", pat="005d642837d2301c0521", at=2,
         retail="6428", new="ff28", fam=("bw1", "bw2")),
    dict(name="battle UI: experience bar check (d)", region="ov", pat="385d64282dd2301c", at=2,
         retail="6428", new="ff28", fam=("bw2",)),
    dict(name="battle UI: level-100 bar case moves to 255 (e)", region="ov", pat="6c321278642a..d0", at=4,
         retail="642a", new="ff2a", fam=("bw1",)),
    dict(name="battle UI: level-100 bar case moves to 255 (f)", region="ov", pat="6c3738786428..d1", at=4,
         retail="6428", new="ff28", fam=("bw1",)),
    dict(name="Rare Candy: usable below 255", region="ov", pat="9e210022........642805d2201c", at=8,
         retail="6428", new="ff28", fam=("bw1", "bw2")),
    dict(name="Rare Candy: raises below 255", region="ov", pat="16986428..da281c0521", at=2,
         retail="6428", new="ff28", fam=("bw1", "bw2")),
    dict(name="Day Care: experience clamp at level 255", region="ov", pat="21040004000c090c6422", at=8,
         retail="6422", new="ff22", fam=("bw1", "bw2")),
    dict(name="summary: experience to next level shown below 255", region="ov", pat="0390642f01d10020", at=2,
         retail="642f", new="ff2f", fam=("bw1", "bw2")),
    dict(name="summary: experience bar drawn below 255", region="ov", pat="642f1cd005990498091a", at=0,
         retail="642f", new="ff2f", fam=("bw1", "bw2")),
    dict(name="battle party list: next-level experience below 255", region="ov", pat="4a0e642a00d108e0", at=2,
         retail="642a", new="ff2a", fam=("bw1", "bw2")),
    dict(name="battle summary: experience bar drawn below 255", region="ov", pat="b07d..06..0e642809d2", at=6,
         retail="6428", new="ff28", fam=("bw1", "bw2")),
    dict(name="battle summary: experience to next level shown below 255", region="ov", pat="987d..06..0e642805d2",
         at=6, retail="6428", new="ff28", fam=("bw1", "bw2")),
    dict(name="Join Avenue dojo: level course usable below 255", region="ov", pat="64282bd2201c9e212a1c", at=0,
         retail="6428", new="ff28", fam=("bw2",)),
    dict(name="Join Avenue dojo: level course cap 255", region="ov", pat="c519642d00d96425", at=2,
         retail="642d00d96425", new="ff2d00d9ff25", fam=("bw2",)),
    dict(name="overlay 72 level gain cap 255", region="ov", pat="0e18642e00dd6426", at=2,
         retail="642e00dd6426", new="ff2e00ddff26", fam=("bw2",)),
    dict(name="battle: experience ratio denominator in 64 bits", region="ov", pat="221c7243120b0023", at=2,
         retail="7243120b0023", new="blx:H2+c046", fam=("bw2",)),
    dict(name="battle: experience ratio denominator in 64 bits", region="ov", pat="301c51436043090b", at=2,
         retail="51436043090b", new="blx:H3+c046", fam=("bw1",)),
]

EVTOTAL = [
    dict(name="stat-setter 510 total (every EV write)", kind="lit", region="arm9", pat="..48411a....8842", at=0,
         users=6, fam=("bw1", "bw2")),
    dict(name="bag: vitamin/wing usable check 510 total", kind="lit", region="ov", pat="..488142..da201c", at=0,
         users=6, fam=("bw1", "bw2")),
    dict(name="vitamin/wing/berry apply and Join Avenue dojo EV course 510 total", kind="lit", region="ov",
         pat=("..4c4518a542", "..4a43189342", "..4b44189c42"), at=0,
         users={"bw1": 2, "bw2": 4}, lits={"bw1": 1, "bw2": 2}, fam=("bw1", "bw2")),
    dict(name="Effort Ribbon check: total 510 or more", kind="bytes", region="ov", pat="..48844201d12824", at=4,
         retail="01d1", new="01db", fam=("bw2",)),
    dict(name="EV judge lines: total 510 or more", kind="bytes", region="ov", pat="..490098884201d1", at=6,
         retail="01d1", new="01db", count=2, fam=("bw2",)),
    dict(name="Effort Ribbon script: total 510 or more", kind="script", pat="0800fe0111000100", at=6,
         retail="0100", new="0400", fam=("bw1",)),
]

HELPERS = {
    "H2": ["e0832694", "e1a02622", "e1822a03", "e1a03623", "e12fff1e"],
    "H3": ["e08c3291", "e1a01623", "e1811a0c", "e0000094", "e12fff1e"],
}


def rx(pat):
    parts = re.findall("..", pat)
    return re.compile(b"".join(b"." if p == ".." else re.escape(bytes.fromhex(p)) for p in parts), re.S)


def thumb_blx(src, dst):
    off = dst - ((src + 4) & ~3)
    if off % 4 or not -0x400000 <= off < 0x400000:
        raise PatchError("BLX from %08x cannot reach %08x" % (src, dst))
    return struct.pack("<HH", 0xF000 | ((off >> 12) & 0x7FF), 0xE800 | ((off >> 1) & 0x7FF))


def grow_value(curve, n, table):
    if n <= 100:
        return table[n]
    if curve == 1:
        return 6 * n ** 3 // 10
    if curve == 2:
        return n ** 3 * (n // 2 + 32) // 50
    if curve == 3:
        return 6 * n ** 3 // 5 - 15 * n * n + 100 * n - 140
    if curve == 4:
        return 4 * n ** 3 // 5
    if curve == 5:
        return 5 * n ** 3 // 4
    return n ** 3


def blz_encode(data, tool):
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "a9.bin")
        open(p, "wb").write(data)
        r = subprocess.run([tool, "-eo", p], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        if r.returncode:
            raise PatchError("blz failed: %s" % r.stderr.decode(errors="replace"))
        out = open(p, "rb").read()
    if blz_decompress(out) != data:
        raise PatchError("BLZ round trip failed")
    return out


class Caps:
    def __init__(self, rom, blz):
        self.rom = rom
        self.blz = blz
        code = rom.code
        if code not in GAMES:
            raise PatchError("not a Gen 5 USA/Europe game: %s" % code)
        self.game, self.fam = GAMES[code]
        d = rom.d
        self.a9_off, _, self.a9_ram, self.a9_size = struct.unpack_from("<IIII", d, 0x20)
        packed = bytes(d[self.a9_off:self.a9_off + self.a9_size])
        m = packed.find(struct.pack("<I", 0x2106C0DE))
        if m < 0 or m > RAW_HEAD:
            raise PatchError("ARM9 module parameters not found")
        self.mp = m - 0x20
        cend = u32(packed, self.mp + 0x14)
        if cend != self.a9_ram + self.a9_size:
            raise PatchError("ARM9 is not compressed to its end (0x%X)" % cend)
        self.arm9 = bytearray(blz_decompress(packed))
        if self.arm9[:RAW_HEAD] != packed[:RAW_HEAD]:
            raise PatchError("ARM9 head is not raw")
        self.arm9_dirty = False
        self.ovt_off, self.ovt_sz = struct.unpack_from("<II", d, 0x50)
        self.ov = {}
        for i in range(self.ovt_sz // 32):
            e = struct.unpack_from("<8I", d, self.ovt_off + 32 * i)
            a, b = rom.fat(e[6])
            raw = bytes(d[a:b])
            if e[7] >> 24 & 1:
                raw = blz_decompress(raw)
            self.ov[e[0]] = {"entry": self.ovt_off + 32 * i, "ram": e[1], "size": e[2], "fid": e[6], "flags": e[7],
                             "data": bytearray(raw), "dirty": False, "was_compressed": bool(e[7] >> 24 & 1)}
        self.rows = []
        self.edits = []
        self.cave = None

    def regions(self, region):
        if region == "arm9":
            return [("arm9", None, self.a9_ram, self.arm9)]
        return [("overlay %d" % k, k, v["ram"], v["data"]) for k, v in sorted(self.ov.items())]

    def find(self, region, pat):
        r = rx(pat)
        hits = []
        for label, ovid, base, data in self.regions(region):
            for m in r.finditer(bytes(data)):
                if m.start() % 2 == 0:
                    hits.append((label, ovid, base, data, m.start()))
        return hits

    def mark(self, ovid):
        if ovid is None:
            self.arm9_dirty = True
        else:
            self.ov[ovid]["dirty"] = True

    def row(self, block, where, ram, retail, patched, name):
        self.rows.append({"game": self.game, "revision": REVISION, "block": block, "where": where,
                          "offset": "0x%08X" % ram, "retail_hex": retail, "patched_hex": patched, "what": name})

    def where(self, label, ovid):
        if ovid is None:
            return "arm9, running memory (the ROM copy is BLZ-compressed)"
        return "%s, running memory while loaded (ROM copy stored uncompressed and moved)" % label

    def bytes_patch(self, block, p):
        hits = self.find(p["region"], p["pat"])
        want = p.get("count", 1)
        if len(hits) != want:
            raise PatchError("%s: pattern found %d times, expected %d" % (p["name"], len(hits), want))
        for label, ovid, base, data, pos in hits:
            if ovid is not None and str(ovid) in KEEP_OVERLAYS:
                continue
            at = pos + p["at"]
            old = bytes.fromhex(p["retail"])
            if bytes(data[at:at + len(old)]) != old:
                raise PatchError("%s: retail bytes differ" % p["name"])
            new = p["new"]
            if new.startswith("blx:"):
                h, tail = new[4:].split("+")
                new = (thumb_blx(base + at, self.cave_code[h]) + bytes.fromhex(tail)).hex()
            nb = bytes.fromhex(new)
            if len(nb) != len(old):
                raise PatchError("%s: size mismatch" % p["name"])
            data[at:at + len(nb)] = nb
            self.mark(ovid)
            self.row(block, self.where(label, ovid), base + at, old.hex(), nb.hex(), p["name"])
            self.edits.append({"block": block, "name": p["name"], "at": "%s 0x%08X" % (label, base + at)})

    def lit_patch(self, block, p):
        pats = p["pat"] if isinstance(p["pat"], tuple) else (p["pat"],)
        hits = [h for pt in pats for h in self.find(p["region"], pt)]
        want_users = p["users"][self.fam] if isinstance(p["users"], dict) else p["users"]
        want_lits = p.get("lits", {}).get(self.fam, 1)
        lits = {}
        users = 0
        for label, ovid, base, data, pos in hits:
            ins = struct.unpack_from("<H", data, pos)[0]
            la = ((base + pos + 4) & ~3) + (ins & 0xFF) * 4
            off = la - base
            if not 0 <= off <= len(data) - 4 or u32(data, off) != EV_TOTAL_RETAIL:
                continue
            users += 1
            lits[(label, ovid, base, la)] = data
        if users != want_users or len(lits) != want_lits:
            raise PatchError("%s: %d users of %d literals, expected %d users of %d" %
                             (p["name"], users, len(lits), want_users, want_lits))
        for (label, ovid, base, la), data in lits.items():
            old = data[la - base:la - base + 4]
            new = struct.pack("<I", EV_TOTAL_NEW)
            data[la - base:la - base + 4] = new
            self.mark(ovid)
            self.row(block, self.where(label, ovid), la, bytes(old).hex(), new.hex(), p["name"])
            self.edits.append({"block": block, "name": p["name"], "at": "%s literal 0x%08X" % (label, la),
                               "users": users})

    def script_patch(self, block, p):
        arc = SCRIPT_ARC[self.fam]
        files, fntb, ver = narc_parse(self.rom.file(arc))
        r = rx(p["pat"])
        hits = []
        for i, f in enumerate(files):
            for m in r.finditer(f):
                if b"\x12\x01" in f[max(0, m.start() - 12):m.start()]:
                    hits.append((i, m.start()))
        if len(hits) != 1:
            raise PatchError("%s: found %d times" % (p["name"], len(hits)))
        i, pos = hits[0]
        at = pos + p["at"]
        f = bytearray(files[i])
        old = bytes.fromhex(p["retail"])
        if f[at:at + 2] != old:
            raise PatchError("%s: retail bytes differ" % p["name"])
        f[at:at + 2] = bytes.fromhex(p["new"])
        files[i] = bytes(f)
        self.rom.replace_file(arc, narc_build(files, fntb, ver))
        self.rows.append({"game": self.game, "revision": REVISION, "block": block,
                          "where": "romfs %s member %d (field script), file offset in the member" % (arc, i),
                          "offset": "0x%X" % at, "retail_hex": old.hex(), "patched_hex": p["new"],
                          "what": p["name"]})
        self.edits.append({"block": block, "name": p["name"], "at": "%s member %d +0x%X" % (arc, i, at)})

    def itcm(self):
        a = self.arm9
        lst = u32(a, self.mp) - self.a9_ram
        start = u32(a, self.mp + 8) - self.a9_ram
        ent = struct.unpack_from("<4I", a, lst)
        if ent[0] != ITCM:
            raise PatchError("first autoload block is not ITCM")
        return lst, start, ent[1]

    def make_cave(self):
        lst, start, isz = self.itcm()
        self.cave = ITCM + isz
        if self.cave % 0x20:
            raise PatchError("ITCM end not aligned")
        code = {}
        blob = bytearray(CAVE_SIZE)
        pos = GROW_BUF
        for h, words in HELPERS.items():
            code[h] = self.cave + pos
            for w in words:
                struct.pack_into("<I", blob, pos, int(w, 16))
                pos += 4
            pos = (pos + 0xF) & ~0xF
        if pos > CAVE_SIZE:
            raise PatchError("cave too small")
        self.cave_code = code
        self.cave_blob = blob
        a = self.arm9
        hits = [i for i in range(0, len(a) - 3, 4) if u32(a, i) == self.cave]
        if len(hits) != 1:
            raise PatchError("ITCM arena start found %d times" % len(hits))
        struct.pack_into("<I", a, hits[0], self.cave + CAVE_SIZE)
        self.row("LEVEL255", "arm9, running memory (OS default arena table, ITCM low end)",
                 self.a9_ram + hits[0], struct.pack("<I", self.cave).hex(),
                 struct.pack("<I", self.cave + CAVE_SIZE).hex(), "ITCM arena starts after the new code cave")

    def install_cave(self):
        lst, start, isz = self.itcm()
        a = self.arm9
        ins = start + isz
        a[ins:ins] = bytes(self.cave_blob)
        lst += CAVE_SIZE
        struct.pack_into("<I", a, lst + 4, isz + CAVE_SIZE)
        struct.pack_into("<I", a, self.mp, u32(a, self.mp) + CAVE_SIZE)
        struct.pack_into("<I", a, self.mp + 4, u32(a, self.mp + 4) + CAVE_SIZE)
        self.arm9_dirty = True
        for h, addr in self.cave_code.items():
            off = addr - self.cave
            self.row("LEVEL255", "ITCM, running memory (code cave copied from the ARM9 autoload block)", addr,
                     "", self.cave_blob[off:off + 4 * len(HELPERS[h])].hex(), "64-bit helper %s" % h)
        self.edits.append({"block": "LEVEL255", "name": "ITCM cave", "at": "0x%08X size 0x%X" % (self.cave, CAVE_SIZE)})

    def growth(self):
        hits = self.find("arm9", "a800205838bdc046")
        if len(hits) != 1:
            raise PatchError("growth-table reader found %d times" % len(hits))
        _, _, base, data, pos = hits[0]
        old = u32(data, pos + 8)
        refs = [i for i in range(0, len(self.arm9) - 3, 4) if u32(self.arm9, i) == old]
        if len(refs) != 2:
            raise PatchError("growth cache address used %d times in arm9" % len(refs))
        for k, v in self.ov.items():
            if struct.pack("<I", old) in bytes(v["data"]):
                raise PatchError("growth cache address also in overlay %d" % k)
        for i in refs:
            struct.pack_into("<I", self.arm9, i, self.cave)
            self.row("LEVEL255", "arm9, running memory (literal pool)", self.a9_ram + i,
                     struct.pack("<I", old).hex(), struct.pack("<I", self.cave).hex(),
                     "growth-table cache moved to the ITCM cave (257 entries)")
        self.arm9_dirty = True
        files, fntb, ver = narc_parse(self.rom.file(GROW_ARC))
        new = []
        for c, f in enumerate(files):
            if len(f) != 101 * 4:
                raise PatchError("growth table %d is %d bytes" % (c, len(f)))
            t = list(struct.unpack("<101I", f))
            curve = c if c < 6 else 0
            vals = [grow_value(curve, n, t) for n in range(GROW_LAST + 1)]
            vals.append(vals[-1])
            for x, y in zip(vals, vals[1:-1]):
                if y < x:
                    raise PatchError("growth curve %d not rising" % c)
            if max(vals) >= 1 << 31:
                raise PatchError("growth curve %d overflows" % c)
            nf = struct.pack("<%dI" % GROW_ENTRIES, *vals)
            new.append(nf)
            self.rows.append({"game": self.game, "revision": REVISION, "block": "LEVEL255",
                              "where": "romfs %s member %d, file offset in the member (table grows from 404 to %d bytes)"
                                       % (GROW_ARC, c, len(nf)),
                              "offset": "0x194", "retail_hex": "", "patched_hex": nf[0x194:0x19C].hex(),
                              "what": "growth curve %d extended to level 255" % c})
        if 4 * GROW_ENTRIES > GROW_BUF:
            raise PatchError("growth buffer too small")
        self.rom.replace_file(GROW_ARC, narc_build(new, fntb, ver))
        self.growth_tops = {c: struct.unpack_from("<I", f, 4 * GROW_LAST)[0] for c, f in enumerate(new)}

    def write_back(self):
        d = self.rom.d
        if self.arm9_dirty:
            a = bytes(self.arm9)
            packed = bytearray(a[:RAW_HEAD] + blz_encode(a[RAW_HEAD:], self.blz))
            struct.pack_into("<I", packed, self.mp + 0x14, self.a9_ram + len(packed))
            starts = [self.ovt_off, u32(d, 0x30), u32(d, 0x40), u32(d, 0x48), u32(d, 0x58), u32(d, 0x68)]
            starts += [self.rom.fat(i)[0] for i in range(self.rom.fat_sz // 8)]
            nxt = min(s for s in starts if s > self.a9_off)
            if self.a9_off + len(packed) > nxt:
                raise PatchError("recompressed ARM9 (%d bytes) does not fit before 0x%X" % (len(packed), nxt))
            d[self.a9_off:self.a9_off + self.a9_size] = b"\xff" * self.a9_size
            d[self.a9_off:self.a9_off + len(packed)] = packed
            struct.pack_into("<I", d, 0x2C, len(packed))
            self.edits.append({"block": "-", "name": "ARM9 recompressed", "at": "size 0x%X (was 0x%X), room to 0x%X"
                               % (len(packed), self.a9_size, nxt)})
        for k, v in sorted(self.ov.items()):
            if not v["dirty"]:
                continue
            if len(v["data"]) != v["size"]:
                raise PatchError("overlay %d size changed" % k)
            where, off = self.rom.replace_fid(v["fid"], bytes(v["data"]), "overlay %d" % k)
            struct.pack_into("<I", d, v["entry"] + 0x1C, v["flags"] & 0xFE000000 & ~0x01000000)
            self.edits.append({"block": "-", "name": "overlay %d stored uncompressed" % k,
                               "at": "%s 0x%X" % (where, off)})
        struct.pack_into("<H", d, 0x15E, crc16(d[0:0x15E]))

    def run(self, blocks):
        if "level255" in blocks:
            self.make_cave()
            self.growth()
            for p in LEVEL255:
                if self.fam in p["fam"]:
                    self.bytes_patch("LEVEL255", p)
            self.install_cave()
        if "evtotal" in blocks:
            for p in EVTOTAL:
                if self.fam not in p["fam"]:
                    continue
                kind = p.get("kind", "bytes")
                if kind == "lit":
                    self.lit_patch("EVTOTAL", p)
                elif kind == "script":
                    self.script_patch("EVTOTAL", p)
                else:
                    self.bytes_patch("EVTOTAL", p)
        self.write_back()


def verify(out, blocks, blz):
    c = Caps(Rom(out), blz)
    res = {"arm9_decoded": len(c.arm9)}
    if "level255" in blocks:
        files, _, _ = narc_parse(c.rom.file(GROW_ARC))
        res["growth_sizes"] = sorted({len(f) for f in files})
        lst, start, isz = c.itcm()
        res["itcm_size"] = hex(isz)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("--out", required=True)
    ap.add_argument("--blocks", default="level255,evtotal")
    ap.add_argument("--report")
    ap.add_argument("--signatures")
    ap.add_argument("--blz", default=os.path.join(HERE, "blz"))
    a = ap.parse_args()
    blocks = [b for b in a.blocks.split(",") if b]
    for b in blocks:
        if b not in ("level255", "evtotal"):
            raise SystemExit("unknown block %s" % b)
    data = open(a.rom, "rb").read()
    rom = Rom(data)
    c = Caps(rom, a.blz)
    c.run(blocks)
    out = bytes(rom.d)
    from gen5_postgame import validate
    rep = {"game": c.game, "blocks": blocks, "input_sha1": hashlib.sha1(data).hexdigest(),
           "output_sha1": hashlib.sha1(out).hexdigest(), "header": validate(out), "edits": c.edits,
           "verify": verify(out, blocks, a.blz)}
    if "level255" in blocks:
        rep["growth_level255_exp"] = c.growth_tops
    if a.report:
        json.dump(rep, open(a.report, "w"), indent=1)
    if a.signatures:
        json.dump(c.rows, open(a.signatures, "w"), indent=1)
    open(a.out, "wb").write(out)
    print("ok", c.game, ",".join(blocks) or "none", rep["output_sha1"], len(c.edits), "edits", file=sys.stderr)


if __name__ == "__main__":
    try:
        main()
    except PatchError as e:
        raise SystemExit("refused: %s" % e)
