"""UNTESTED DRAFT. Lane H3: function and object addresses in an Emerald-based hack.
Order: (1) the refsym table when its confidence is strong; (2) a masked signature of the reference build's own
function (BL pairs and pointer-valued literal words wildcarded) searched in the hack ROM; the hit must be unique.
Every address used by a block is written to the site report with how it was found."""
import os
import re
import struct
import subprocess

GBA = 0x08000000
REFTREE = "/home/gyarados/AI/Games/is2l/bundle-2026-10-12/scratch/hu-ref"
STRONG = {"anchor", "unique", "unique+callgraph", "strong", "pattern+callgraph", "literal", "literal+callgraph", "table",
          "offset-anchor"}
_elf = {}


def ref_files(ref):
    d = os.path.join(REFTREE, ref)
    for e, g in (("pokeemerald.elf", "pokeemerald.gba"), ("pokehns-release.elf", "pokehns-release.gba"),
                 ("pokehns.elf", "pokehns.gba")):
        if os.path.exists(os.path.join(d, e)) and os.path.exists(os.path.join(d, g)):
            return os.path.join(d, e), os.path.join(d, g)
    return None, None


def ref_syms(ref):
    if ref in _elf:
        return _elf[ref]
    elf, gba = ref_files(ref)
    syms = {}
    if elf:
        out = subprocess.run(["arm-none-eabi-nm", "-S", elf], capture_output=True, text=True).stdout
        for line in out.splitlines():
            p = line.split()
            if len(p) == 4:
                syms.setdefault(p[3], (int(p[0], 16), int(p[1], 16)))
    rom = open(gba, "rb").read() if gba else b""
    _elf[ref] = (syms, rom)
    return _elf[ref]


def masked(ref, name, maxlen=0x200):
    syms, rom = ref_syms(ref)
    if name not in syms:
        return None
    a, n = syms[name]
    a &= ~1
    o = a - GBA
    n = min(n, maxlen)
    b = rom[o:o + n]
    m = bytearray(b"\xff" * len(b))
    k = 0
    while k + 4 <= len(b):
        h1, h2 = struct.unpack_from("<HH", b, k)
        if (h1 & 0xF800) == 0xF000 and (h2 & 0xF800) in (0xF800, 0xE800):
            m[k:k + 4] = b"\0\0\0\0"
            k += 4
            continue
        k += 2
    for k in range(0, len(b) - 3):
        if (a + k) % 4 == 0:
            w = struct.unpack_from("<I", b, k)[0]
            if 0x02000000 <= w < 0x0A000000 or 0x03000000 <= w < 0x03008000:
                m[k:k + 4] = b"\0\0\0\0"
    return b, bytes(m), a


def find_masked(rom, b, m, limit=4):
    # anchor on the longest unmasked run
    best, cur, start = (0, 0), 0, 0
    for i, x in enumerate(m):
        if x:
            if cur == 0:
                start = i
            cur += 1
            if cur > best[0]:
                best = (cur, start)
        else:
            cur = 0
    ln, st = best
    if ln < 8:
        return []
    anchor = b[st:st + ln]
    hits = []
    p = rom.find(anchor)
    while p >= 0 and len(hits) < 64:
        base = p - st
        if base >= 0 and base % 2 == 0:
            ok = all(rom[base + i] == b[i] for i in range(len(b)) if m[i])
            if ok:
                hits.append(base)
                if len(hits) > limit:
                    break
        p = rom.find(anchor, p + 1)
    return hits


class Addr:
    def __init__(self, hd):
        self.hd = hd
        self.how = {}

    def func(self, name, refs=None, allow_weak=False):
        s = self.hd.rs.get(name) or {}
        if s.get("addr") and (s.get("conf") in STRONG or allow_weak):
            a = int(s["addr"], 16)
            self.how[name] = "refsym:%s" % s.get("conf")
            return a
        for ref in (refs or [self.hd.ref] + [r for r in ("expansion-1.6.2", "expansion-1.9.2", "expansion-1.9.4",
                                                           "expansion-1.15.2", "rhh-legacy-2021-08") if r != self.hd.ref]):
            mk = masked(ref, name)
            if not mk:
                continue
            b, m, ra = mk
            hits = find_masked(self.hd.rom, b, m)
            if len(hits) == 1:
                self.how[name] = "signature:%s (%d bytes)" % (ref, len(b))
                return GBA + hits[0] + 1 if ra % 2 == 0 and False else GBA + hits[0]
        if s.get("addr"):
            # weak refsym entry, confirmed below by the caller's own check
            self.how[name] = "refsym-weak:%s" % s.get("conf")
            return int(s["addr"], 16)
        self.how[name] = "not found"
        return None

    def obj(self, name):
        s = self.hd.rs.get(name) or {}
        if s.get("addr") and s.get("conf") not in ("none", "ambiguous", "conflict"):
            self.how[name] = "refsym:%s" % s.get("conf")
            return int(s["addr"], 16)
        self.how[name] = "not found"
        return None
