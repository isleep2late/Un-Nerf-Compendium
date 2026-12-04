"""Masked byte signatures of retail functions (from the pret ELF) and their search in a hack ROM."""
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
R8 = os.path.dirname(HERE)
PG = os.path.dirname(R8)
sys.path.insert(0, os.path.join(PG, "gen3-caps"))
import caps  # noqa: E402  (round 6 library, used unchanged)

GBA = 0x08000000


def func_mask(rom, f):
    """bytes + mask of a retail function: BL pairs and literal-pool words are wildcards."""
    a0 = f["addr"] & ~1
    ins = f["ins"]
    end = (ins[-1]["a"] + (4 if ins[-1]["m"] == ".word" or ins[-1]["m"] == "bl" else 2)) if ins else a0
    n = end - a0
    b = bytes(rom[a0 - GBA:a0 - GBA + n])
    m = bytearray(b"\x01" * n)
    for i in ins:
        o = i["a"] - a0
        if i["m"] == ".word":
            m[o:o + 4] = b"\x00\x00\x00\x00"
        elif i["m"] == "bl" or i["m"].startswith("bl"):
            if i["m"] == "bl":
                m[o:o + 4] = b"\x00\x00\x00\x00"
    # any remaining BL pair halfwords objdump split oddly
    for o in range(0, n - 3, 2):
        h1, h2 = struct.unpack_from("<HH", b, o)
        if (h1 & 0xF800) == 0xF000 and (h2 & 0xF800) == 0xF800 and m[o]:
            pass
    return b, bytes(m)


def find_masked(hay, b, m, align=2, limit=4):
    """all positions where b matches hay under mask m."""
    n = len(b)
    # longest fully-unmasked run as the anchor
    best = (0, 0)
    s = None
    for i in range(n + 1):
        if i < n and m[i]:
            if s is None:
                s = i
        else:
            if s is not None and i - s > best[1] - best[0]:
                best = (s, i)
            s = None
    a, z = best
    if z - a < 6:
        return []
    anchor = b[a:z]
    hits = []
    p = hay.find(anchor)
    while p != -1:
        st = p - a
        if st >= 0 and st % align == 0 and st + n <= len(hay):
            seg = hay[st:st + n]
            if all((not m[k]) or seg[k] == b[k] for k in range(n)):
                hits.append(st)
                if len(hits) > limit:
                    break
        p = hay.find(anchor, p + 1)
    return hits
