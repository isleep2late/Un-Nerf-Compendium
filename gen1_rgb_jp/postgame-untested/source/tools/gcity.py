import re, sys
from collections import deque

ROUTE_14 = 0x19
WARP_ID = 4
LANDING = (0x7777, 119, 119)
LEDGES = [(0, 0x2C, 0x37), (0, 0x39, 0x36), (0, 0x39, 0x37), (8, 0x2C, 0x27), (8, 0x39, 0x27), (12, 0x2C, 0x0D), (12, 0x2C, 0x1D), (12, 0x39, 0x0D)]
CUTSW = {0x32, 0x33, 0x34, 0x35, 0x60, 0x0B, 0x3C, 0x3F, 0x3D}
DIRS = {"D": (0, 1, 0), "U": (0, -1, 4), "L": (-1, 0, 8), "R": (1, 0, 12)}
WINDOW = (0x7577, 0x79F7)

def rxp(s):
    out = b""
    for t in s.split():
        out += b"(.)" if t == "??" else re.escape(bytes([int(t, 16)]))
    return re.compile(out, re.S)

def rom(bank, addr):
    return addr if addr < 0x4000 else bank * 0x4000 + (addr - 0x4000)

def map_tables(d):
    m = rxp("3E ?? CD ?? ?? 21 ?? ?? 09 7E E0").search(d)
    bbank = m.group(1)[0]
    baddr = m.group(4)[0] | m.group(5)[0] << 8
    m2 = rxp("21 ?? ?? FA ?? ?? CB 27 30 01 24").search(d)
    if m2:
        pbank, paddr = 0, m2.group(1)[0] | m2.group(2)[0] << 8
    else:
        m2 = rxp("3E ?? CD ?? ?? D5 FA ?? ?? 5F 16 00 21 ?? ?? 19 19").search(d)
        pbank = m2.group(1)[0]
        paddr = m2.group(6)[0] | m2.group(7)[0] << 8
    return bbank, baddr, pbank, paddr

def decode(d, mid, T):
    bbank, baddr, pbank, paddr = T
    bank = d[rom(bbank, baddr + mid)]
    pp = rom(pbank, paddr + 2 * mid)
    hp = d[pp] | d[pp + 1] << 8
    h = rom(bank, hp)
    tileset, height, width = d[h], d[h + 1], d[h + 2]
    blocks = rom(bank, d[h + 3] | d[h + 4] << 8)
    conn = d[h + 9]
    o = h + 10 + 11 * bin(conn & 0xF).count("1")
    q = rom(bank, d[o] | d[o + 1] << 8)
    obj = q
    q += 1
    nw = d[q]
    q += 1
    warps = []
    for k in range(nw):
        warps.append(tuple(d[q:q + 4]))
        q += 4
    ns = d[q]
    q += 1 + 3 * ns
    no = d[q]
    q += 1
    for k in range(no):
        tid = d[q + 5]
        q += 6 + (2 if tid & 0x40 else (1 if tid & 0x80 else 0))
    return dict(bank=bank, header=h, tileset=tileset, h=height, w=width, blocks=blocks, obj=obj, nw=nw, warps=warps, wt=q, conn=conn)

def tilesets(d):
    m = rxp("21 ?? ?? 19 11 ?? ?? 0E 0B").search(d) or rxp("21 ?? ?? 19 19 19 11 ?? ?? 01 0B 00").search(d)
    bank = m.start() // 0x4000
    base = rom(bank, m.group(1)[0] | m.group(2)[0] << 8)
    def ts(i):
        e = base + 12 * i
        coll = d[e + 5] | d[e + 6] << 8
        c = []
        q = rom(1, coll)
        while d[q] != 0xFF:
            c.append(d[q])
            q += 1
        return dict(entry=e, bank=d[e], blk=d[e + 1] | d[e + 2] << 8, coll=set(c), collbytes=bytes(c), grass=d[e + 10])
    return ts

def flood(d, M, ts, start):
    ptr0, Y0, X0 = start
    W2, H2 = 2 * M["w"], 2 * M["h"]
    stride = M["w"] + 6
    warps = {(w[0], w[1]) for w in M["warps"]}
    def mem(a):
        a &= 0xFFFF
        if a < 0x4000:
            return d[a]
        if a < 0x8000:
            return d[ts["bank"] * 0x4000 + a - 0x4000]
        return None
    def blockaddr(X, Y):
        return (ptr0 + stride * (2 + (Y // 2 - Y0 // 2)) + 2 + (X // 2 - X0 // 2)) & 0xFFFF
    def lltile(X, Y):
        a = blockaddr(X, Y)
        b = mem(a)
        if b is None:
            return None, a
        return mem(ts["blk"] + b * 16 + (2 * (Y & 1) + 1) * 4 + 2 * (X & 1)), a
    seen = {(X0, Y0)}
    dq = deque([(X0, Y0)])
    ev = {"edge": set(), "warp": set(), "dyn": set(), "cutwrite": set()}
    lo, hi = 0xFFFF, 0
    while dq:
        X, Y = dq.popleft()
        st, _ = lltile(X, Y)
        for k, (dx, dy, fd) in DIRS.items():
            FX, FY = X + dx, Y + dy
            ft, fa = lltile(FX, FY)
            lo, hi = min(lo, fa), max(hi, fa)
            if ft is None:
                ev["dyn"].add(fa)
                continue
            if ft in (0x3D, 0x52) and M["tileset"] == 0:
                ba = blockaddr(FX, FY)
                if mem(ba) in CUTSW:
                    ev["cutwrite"].add(ba)
            dest = None
            if ft in ts["coll"]:
                dest = (FX, FY)
            elif any(fd == l[0] and st == l[1] and ft == l[2] for l in LEDGES) and M["tileset"] == 0:
                dest = (X + 2 * dx, Y + 2 * dy)
            if dest is None:
                continue
            DX, DY = dest[0] & 255, dest[1] & 255
            if (DY, DX) in warps:
                ev["warp"].add((DX, DY))
                continue
            if DX in (255, W2) or DY in (255, H2):
                ev["edge"].add((DX, DY))
                continue
            if (DX, DY) not in seen:
                seen.add((DX, DY))
                dq.append((DX, DY))
    vlo = min(blockaddr(x, y) for x, y in seen) - 2 * stride - 2
    vhi = max(blockaddr(x, y) for x, y in seen) + 6 * stride + 8
    return dict(cells=sorted(seen), edges=sorted(ev["edge"]), warps=sorted(ev["warp"]), dyn=sorted(ev["dyn"]), cutwrites=sorted(ev["cutwrite"]), read_lo=min(lo, vlo), read_hi=max(hi, vhi))

def check(clean, out, A=None):
    n = 0x80000 if len(clean) == 0x80000 else len(clean)
    Tc = map_tables(clean[:n])
    To = map_tables(out[:n])
    assert Tc == To
    Mc = decode(clean, ROUTE_14, Tc)
    Mo = decode(out, ROUTE_14, To)
    assert Mc == Mo
    assert Mc["nw"] == 0 and Mc["tileset"] == 0 and (Mc["w"], Mc["h"]) == (10, 27)
    e = Mc["wt"] + 4 * WARP_ID
    land = (clean[e] | clean[e + 1] << 8, clean[e + 2], clean[e + 3])
    assert land == LANDING, land
    assert out[e:e + 4] == clean[e:e + 4]
    assert out[Mc["header"]:Mc["header"] + 12] == clean[Mc["header"]:Mc["header"] + 12]
    assert out[Mc["obj"]:e + 4] == clean[Mc["obj"]:e + 4]
    nb = Mc["w"] * Mc["h"]
    assert out[Mc["blocks"]:Mc["blocks"] + nb] == clean[Mc["blocks"]:Mc["blocks"] + nb]
    tc = tilesets(clean[:n])(0)
    to = tilesets(out[:n])(0)
    assert (tc["bank"], tc["blk"], tc["collbytes"], tc["grass"]) == (to["bank"], to["blk"], to["collbytes"], to["grass"])
    fc = flood(clean, Mc, tc, LANDING)
    fo = flood(out, Mo, to, LANDING)
    assert fc == fo
    assert not fc["edges"] and not fc["warps"] and not fc["dyn"] and not fc["cutwrites"], fc
    assert WINDOW[0] <= fc["read_lo"] and fc["read_hi"] < WINDOW[1], (hex(fc["read_lo"]), hex(fc["read_hi"]))
    s = tc["bank"] * 0x4000
    assert out[s + WINDOW[0] - 0x4000:s + WINDOW[1] - 0x4000] == clean[s + WINDOW[0] - 0x4000:s + WINDOW[1] - 0x4000]
    bs = tc["blk"]
    assert out[rom(tc["bank"], bs):rom(tc["bank"], bs) + 0x80 * 16] == clean[rom(tc["bank"], bs):rom(tc["bank"], bs) + 0x80 * 16]
    return {"landing": ["%04x" % land[0], land[1], land[2]], "warp4_bytes_offset": e, "route14_header": Mc["header"], "route14_object": Mc["obj"], "route14_blocks": Mc["blocks"], "tileset_bank": tc["bank"], "window": ["%04x" % WINDOW[0], "%04x" % WINDOW[1]], "cells": len(fc["cells"]), "cell_list": fc["cells"], "read_range": ["%04x" % fc["read_lo"], "%04x" % fc["read_hi"]]}

if __name__ == "__main__":
    import json
    r = check(open(sys.argv[1], "rb").read(), open(sys.argv[2], "rb").read())
    r.pop("cell_list")
    print(json.dumps(r))
