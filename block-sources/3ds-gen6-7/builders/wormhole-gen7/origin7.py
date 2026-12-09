#!/usr/bin/env python3
import argparse, hashlib, json, os, struct, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
BUILDERS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(BUILDERS, "postgame", "gen67", "tools-q7"))
sys.path.insert(0, os.path.join(BUILDERS, "takeall-gen7"))
sys.path.insert(0, os.path.join(BUILDERS, "pcevents-gen7"))
sys.path.insert(0, os.path.join(BUILDERS, "exclusives-gen7"))
import pcevents7 as PCE
import games7

BASE = 0x100000
LIST_VA = 0x6ECC00
LOCS = [212, 214, 216, 218, 222]
MET_SIG = bytes.fromhex("70402de90050a0e1000000eb0010a0e30500a0e1000000ebba42d0e10500a0e1000000eb0400a0e17080bde8")


class Refused(Exception):
    pass


def assemble():
    with tempfile.TemporaryDirectory() as t:
        o, b = os.path.join(t, "o.o"), os.path.join(t, "o.bin")
        subprocess.run(["arm-none-eabi-as", "-march=armv6k", "-o", o, os.path.join(HERE, "origin7.s")], check=True)
        subprocess.run(["arm-none-eabi-objcopy", "-O", "binary", o, b], check=True)
        return open(b, "rb").read()


def bl_target(w, a):
    imm = w & 0xFFFFFF
    if imm & 0x800000:
        imm -= 1 << 24
    return a + 8 + imm * 4


def enc_bl(src, dst):
    return 0xEB000000 | (((dst - src - 8) >> 2) & 0xFFFFFF)


def met_getter(clean, getv):
    W = struct.unpack_from("<%dI" % (len(clean) // 4), clean)
    P = struct.unpack_from("<11I", MET_SIG)
    gi = (getv + 8 - BASE) // 4
    t1 = bl_target(W[gi + 2], BASE + 4 * (gi + 2))
    t2 = bl_target(W[gi + 5], BASE + 4 * (gi + 5))
    hits = []
    for i in range(len(W) - 11):
        if W[i] != P[0] or W[i + 6] != P[6]:
            continue
        if all((W[i + j] >> 24 == 0xEB) if P[j] >> 24 == 0xEB else W[i + j] == P[j] for j in range(11)):
            if bl_target(W[i + 2], BASE + 4 * (i + 2)) == t1 and bl_target(W[i + 5], BASE + 4 * (i + 5)) == t2:
                hits.append(BASE + 4 * i)
    if len(hits) != 1:
        raise Refused("met location getter: %d matches" % len(hits))
    return hits[0]


def fill(blob, va, met, key, inlist, nxt, other):
    bb = bytearray(blob)
    if len(bb) != 68:
        raise Refused("origin7.s size %d" % len(bb))
    for i, t in ((4, met), (9, key), (10, inlist)):
        struct.pack_into("<I", bb, 4 * i, enc_bl(va + 4 * i, t))
    struct.pack_into("<I", bb, 64, 0xEA000000 | (((nxt - va - 64 - 8) >> 2) & 0xFFFFFF))
    w = struct.unpack_from("<I", bb, 48)[0]
    if w & 0xFFFFFF00 != 0x13A05000:
        raise Refused("origin7.s layout")
    struct.pack_into("<I", bb, 48, w | other)
    return bytes(bb)


def free_run(cur, clean, text_size, size):
    end = (text_size + 0xFFF) & ~0xFFF
    o = (text_size + 3) & ~3
    while o + size <= end:
        if not any(cur[o:o + size]) and not any(clean[o:o + size]) and cur[o - 4:o] != bytes(4):
            return o
        o += 4
    raise Refused("no room in the text padding for %d bytes" % size)


def unit(cur, cave_va, blob, met_lo, other, own, inlist, listed):
    from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
    from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC
    size = (len(cur) + 0xFFF) & ~0xFFF
    S = 0x10000
    MET, KEY, NXT, END = S, S + 0x40, S + 0x80, S + 0xC0
    code = bytearray(cur)
    code[cave_va - BASE:cave_va - BASE + 68] = fill(blob, cave_va, MET, KEY, inlist, NXT, other)
    n = bad = 0
    for met in LOCS + [210, 220, 224, 0, 30001, 40001, 100]:
        for key in listed[:3] + listed[-3:] + [25, 789, 37]:
            mu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
            mu.mem_map(0, 0x100000)
            mu.mem_map(BASE, size)
            mu.mem_write(BASE, bytes(code))
            pk, core = 0x20000, 0x21000
            mu.mem_write(pk + 0xC, struct.pack("<I", core))
            mu.mem_write(core, struct.pack("<H", met))
            mu.mem_write(pk + 0x100, struct.pack("<H", key))
            mu.mem_write(MET, struct.pack("<2I", 0xE1D000B0, 0xE12FFF1E))
            mu.mem_write(KEY, struct.pack("<3I", 0xE2800C01, 0xE1D000B0, 0xE12FFF1E))
            mu.mem_write(NXT, struct.pack("<I", 0xE12FFF1E))
            mu.reg_write(UC_ARM_REG_SP, 0xF0000)
            mu.reg_write(UC_ARM_REG_R0, pk)
            mu.reg_write(UC_ARM_REG_R1, own)
            mu.reg_write(UC_ARM_REG_LR, END)
            mu.emu_start(cave_va, END, count=5000)
            want = other if (212 <= met <= 222 and key in listed) else own
            n += 1
            if mu.reg_read(UC_ARM_REG_PC) != END or mu.reg_read(UC_ARM_REG_R0) != pk or mu.reg_read(UC_ARM_REG_R1) != want:
                bad += 1
    return n, bad


def edit(k, clean, cur, text_size, blob):
    g = k[:2]
    gg = games7.G[(g, "1.2" if k.endswith("12") else "1.0")]
    own, other = gg["own"], gg["other"]
    met = met_getter(clean, gg["getv"])
    nxt = None
    for s in gg["keep"]:
        w = struct.unpack_from("<I", cur, s - BASE)[0]
        if w >> 24 != 0xEB:
            raise Refused("%s: no BL at 0x%X" % (k, s))
        t = bl_target(w, s)
        if t == gg["setv"]:
            raise Refused("%s: site 0x%X is not hooked by catch-every" % (k, s))
        if cur[t - BASE:t - BASE + 16] == blob[:16]:
            raise Refused("%s: already applied at 0x%X" % (k, t))
        if nxt is None:
            nxt = t
        elif nxt != t:
            raise Refused("%s: site targets differ" % k)
    co = gg["cave"] - BASE
    orr = cur.find(struct.pack("<I", 0xE1850580), co, co + 0x200)
    if orr < 0 or struct.unpack_from("<I", cur, orr - 24)[0] != 0xE92D4070:
        raise Refused("%s: catch-every key routine not found" % k)
    key = BASE + orr - 24
    inl = orr + 8
    w = struct.unpack_from("<I", cur, inl)[0]
    if w & 0xFFFFF000 != 0xE59F1000 or cur[inl + 4:inl + 8] != bytes.fromhex("b220d1e0") or \
            struct.unpack_from("<I", cur, inl + 8 + (w & 0xFFF))[0] != LIST_VA:
        raise Refused("%s: catch-every list is not at 0x%X (run wormhole7.py first)" % (k, LIST_VA))
    inlist = BASE + inl
    lo = LIST_VA - BASE
    listed = []
    while struct.unpack_from("<H", cur, lo + 2 * len(listed))[0]:
        listed.append(struct.unpack_from("<H", cur, lo + 2 * len(listed))[0])
    if len(listed) < 20:
        raise Refused("%s: catch-every list has %d entries (run ub7.py first)" % (k, len(listed)))
    cave = free_run(cur, clean, text_size, len(blob))
    out = bytearray(cur)
    out[cave:cave + len(blob)] = fill(blob, BASE + cave, met, key, inlist, nxt, other)
    for s in gg["keep"]:
        struct.pack_into("<I", out, s - BASE, enc_bl(s, BASE + cave))
    n, bad = unit(cur, BASE + cave, blob, met, other, own, inlist, listed)
    if bad:
        raise Refused("%s: unit test %d/%d bad" % (k, bad, n))
    return bytes(out), dict(cave="0x%X" % (BASE + cave), cave_size=len(blob), met_getter="0x%X" % met, key_fn="0x%X" % key,
                            inlist="0x%X" % inlist, next="0x%X" % nxt, sites=["0x%X" % s for s in gg["keep"]],
                            locations="212-222", list_entries=len(listed), unit="%d/%d" % (n - bad, n))


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--inputs", default=PCE.INPUTS)
    ap.add_argument("--work", required=True)
    ap.add_argument("--keys", default=",".join(PCE.KEYS))
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args(argv)
    blob = assemble()
    os.makedirs(a.work, exist_ok=True)
    rep = []
    for k in a.keys.split(","):
        tree = PCE.tree_of(a.repo, k)
        clean = PCE.clean_code(a.inputs, k)
        text_size = struct.unpack_from("<I", PCE.clean_exh(a.inputs, k), 0x18)[0]
        p = os.path.join(tree, "exefs", "code.ips")
        cur = PCE.ips_apply_grow(clean, open(p, "rb").read())
        new, info = edit(k, clean, cur, text_size, blob)
        ips = PCE.ips_make_grow(clean, new)
        if PCE.ips_apply_grow(clean, ips) != new:
            raise Refused("%s: IPS round trip" % k)
        info.update(key=k, code_sha1=hashlib.sha1(new).hexdigest(), ips_sha1=hashlib.sha1(ips).hexdigest())
        open(os.path.join(a.work, k + ".origin7.code.bin"), "wb").write(new)
        if not a.dry:
            open(p, "wb").write(ips)
        rep.append(info)
        print(k, info["cave"], info["met_getter"], info["key_fn"], info["inlist"], info["next"], info["unit"], info["code_sha1"], info["ips_sha1"], flush=True)
    json.dump(rep, open(os.path.join(a.work, "origin7.json"), "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
