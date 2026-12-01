import re, sys
import glitchlib as GL

BACK_PREFERENCE = [141, 142, 139, 138, 140]
HEADER_SIZE = 28
STATS = (33, 136, 0, 29, 6)
TYPES = (0x06, 0x00)
CATCH_RATE = 29
BASE_EXP = 143
MOVES = (0x37, 0x37, 0x8F, 0x00)
GROWTH = 0
FOSSIL_DIMS = 0x66

def picbank(T, i):
    for kind, v, b in T["PicRules"]:
        if kind == "eq" and i == v:
            return b
        if kind == "lt" and i < v:
            return b
        if kind == "else":
            return b

def fossil_pointer(d):
    ms = list(GL.P("11 ?? ?? 06 66 FE B6").finditer(d[:0x4000]))
    assert len(ms) == 1
    return GL.w(ms[0], 1)

def rd(d, bank, addr):
    if addr < 0x4000:
        return d[addr]
    if addr < 0x8000:
        return d[bank * 0x4000 + addr - 0x4000]
    return None

def dims_ok(v):
    return v is not None and 1 <= v >> 4 <= 7 and 1 <= v & 15 <= 7

def pick(d, kind):
    T = GL.find_tables(d)
    r = GL.analyse(d, kind, T)
    fb = picbank(T, 0xB6)
    fp = fossil_pointer(d)
    assert rd(d, fb, fp) == FOSSIL_DIMS, ("fossil picture header", hex(fb), hex(fp))
    bb, ba = T["BaseStats"]
    real_by_dex = r["real_by_dex"]
    back = None
    for dex in BACK_PREFERENCE + list(range(1, 152)):
        if dex not in real_by_dex or picbank(T, real_by_dex[dex]) != fb:
            continue
        h = bb * 0x4000 + ba - 0x4000 + (dex - 1) * HEADER_SIZE
        if d[h] != dex:
            continue
        bp = d[h + 13] | d[h + 14] << 8
        if dims_ok(rd(d, fb, bp)):
            back = (dex, bp)
            break
    assert back is not None
    eb, ea = T["EvosMovesPointerTable"]
    cands = []
    for i, g in sorted(r["glitch"].items()):
        if g["dex"] != 0 or i in (0, 0xFF) or i in GL.SERIAL_BYTES or i in (0xB6, 0xB7, 0xB8):
            continue
        if picbank(T, i) != fb:
            continue
        other = [x for x in g["reasons"] if "sprite" not in x and "no real header" not in x]
        if other:
            continue
        p = int(g["evosptr"], 16)
        if not (0x4000 <= p < 0x8000):
            continue
        if rd(d, eb, p) != 0 or rd(d, eb, p + 1) != 0:
            continue
        cands.append(i)
    assert cands, "no MissingNo index fits the fossil bank"
    idx = cands[0]
    return {"index": idx, "bank": fb, "front": fp, "back_dex": back[0], "back": back[1], "candidates": cands, "name": r["glitch"][idx]["namehex"], "cry_sound_id": r["glitch"][idx]["cry_sound_id"]}

def header_bytes(p):
    h = [p["index"]] + list(STATS) + list(TYPES) + [CATCH_RATE, BASE_EXP, FOSSIL_DIMS, p["front"] & 255, p["front"] >> 8, p["back"] & 255, p["back"] >> 8] + list(MOVES) + [GROWTH] + [0] * 7 + [0]
    assert len(h) == HEADER_SIZE
    return h

def inc_lines(p):
    L = ["DEF MISSINGNO_INDEX EQU $%02x" % p["index"], "DEF MISSINGNO_HEADER_SIZE EQU %d" % HEADER_SIZE]
    return L

def table_lines(p):
    h = header_bytes(p)
    return ["UnNerfMissingNoHeader:", "\tdb " + ", ".join("$%02x" % x for x in h)]

def check_out(d, kind, p, hdr_off):
    T = GL.find_tables(d if kind == "en" else d[:0x80000])
    h = d[hdr_off:hdr_off + HEADER_SIZE]
    assert list(h) == header_bytes(p)
    fb = picbank(T, p["index"])
    assert fb == p["bank"]
    fp = h[11] | h[12] << 8
    bp = h[13] | h[14] << 8
    assert dims_ok(rd(d, fb, fp)) and dims_ok(rd(d, fb, bp)) and h[10] == FOSSIL_DIMS
    return {"index": "%02x" % p["index"], "pic_bank": fb, "front": "%04x" % fp, "back": "%04x" % bp, "back_from_dex": p["back_dex"], "front_dims": "%02x" % rd(d, fb, fp), "back_dims": "%02x" % rd(d, fb, bp)}

if __name__ == "__main__":
    d = open(sys.argv[1], "rb").read()
    print(pick(d, sys.argv[2]))
