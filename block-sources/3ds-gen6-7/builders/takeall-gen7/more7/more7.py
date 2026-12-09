#!/usr/bin/env python3
import argparse, hashlib, json, os, struct, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TAKEALL = os.path.dirname(HERE)
BUILDERS = os.path.dirname(TAKEALL)
REPO = os.path.dirname(os.path.dirname(os.path.dirname(BUILDERS)))
sys.path.insert(0, os.path.join(BUILDERS, "postgame", "gen67", "tools-q7"))
sys.path.insert(0, TAKEALL)
sys.path.insert(0, os.path.join(BUILDERS, "pcevents-gen7"))
sys.path.insert(0, os.path.join(BUILDERS, "exclusives-gen7"))
import bps
import tools_plan
import build_scripts as B
import designs7
import games7
import pcevents7 as PCE
from amx3ds import Garc, I, L, Script, fnv, lz11_compress, lz11_decompress, materialize
from zone6 import Asm

MAGIC = b"\xe0\xf1\x0a\x0a"
BASE = 0x100000
MASTER_BALL, MB_FLAG = 1, 1770
COSMOG, COSMOG_GIFT, COSMOG_FLAG, OTHER_FLAG = 789, 18, 503, 1771
TYPE_NULL, TN_FLAG = 772, 654
COSMOG_LOC = {"US": 142, "UM": 144}
METLOC_PAT = bytes.fromhex("0c0090e57210ffe6")
METLOC_BODY = (bytes.fromhex("70402de9"), bytes.fromhex("ba42c0e1"))
CHOICE_WORK = 16532
ZONE = {"US": "a/0/8/2", "UM": "a/0/8/3"}
ZONE_ENTRY = 18
CTX_SHA1 = "61c9dffc9e25f229a87d09120a64fdea47c37d40"
CHK_SHA1 = "e57de35425779dec9ecfe4d58361869bab65d3d1"
EVO_CORE = bytes.fromhex("b210d4e1000090e56400d0e5010050e1")
EVENTWORK = bytes.fromhex("050b80e2760f80e2")
PUSH = (0xBC, 0x27)
SYSREQ, PROC, CALL, JNZ = 0x87, 0x2E, 0x31, 0x36


class Refused(Exception):
    pass


def op(name):
    return I(name, 0).op


def sval(x):
    v = x.args[0] & 0xFFFFFFFF
    if x.op == 0xBC and v & 0x8000:
        v |= 0xFFFF0000
    return v - (1 << 32) if v & 0x80000000 else v


def load(raw):
    packed = raw[:1] == b"\x11" and raw[4:8] != MAGIC
    data = lz11_decompress(raw) if packed else raw
    if len(data) < 0x38 or data[4:8] != MAGIC:
        return None, packed
    return Script(data), packed


def nat_index(S, name):
    n = S.natives()
    return n.index(fnv(name)) if fnv(name) in n else None


def is_call(x, idx, argc):
    return x.op == SYSREQ and x.args[0] == idx and x.args[1] == 4 * argc


def master_ball(S):
    gc, wg = nat_index(S, "PokePartyGetCount"), nat_index(S, "WorkGet")
    if gc is None or wg is None or nat_index(S, "PokemonAdd") is None:
        return None
    A = Asm(S)
    ins = A.P.ins
    hits = []
    for k in range(len(ins) - 6):
        a = ins[k:k + 7]
        if a[0].op == PROC and a[1].op in PUSH and sval(a[1]) == 0 and is_call(a[2], gc, 1) and a[3].op == op("CONST.P.alt") \
                and sval(a[3]) == 1 and a[4].op == op("JSLESS") and a[5].op in PUSH and sval(a[5]) == CHOICE_WORK and is_call(a[6], wg, 1):
            hits.append(a[4])
    if not hits:
        return None
    if len(hits) != 1:
        raise Refused("more than one Hala gift function in a script")
    if any(x.op in PUSH and sval(x) == MB_FLAG for x in ins):
        raise Refused("flag %d is already used in Hala's script" % MB_FLAG)
    new = A.nat("FlagGet", MB_FLAG) + [I("JNZ", 0, ref="q7mb_skip")]
    new += A.nat("ItemAddCheck", MASTER_BALL, 1) + [I("JZER", 0, ref="q7mb_skip")]
    new += A.nat("ItemAdd", MASTER_BALL, 1)
    new += A.nat("FlagSet", MB_FLAG)
    new += [L("q7mb_skip")]
    A.P.insert_after(hits[0], new)
    return A.build()


def cosmog_twice(S):
    fs = nat_index(S, "FlagSet")
    if fs is None:
        return None
    A = Asm(S)
    ins = A.P.ins
    if not any(ins[k].op in PUSH and sval(ins[k]) == COSMOG_FLAG and is_call(ins[k + 1], fs, 1) for k in range(len(ins) - 1)):
        return None
    hits = []
    for k in range(len(ins) - 6):
        a = ins[k:k + 7]
        if all(x.op in PUSH for x in a[:5]) and [sval(x) for x in a[:5]] == [-1, 0, COSMOG, COSMOG_GIFT, 16] and a[5].op == CALL and a[6].op == JNZ:
            hits.append(k)
    if len(hits) != 1:
        raise Refused("Cosmog gift call: %d matches" % len(hits))
    if any(x.op in PUSH and sval(x) == OTHER_FLAG for x in ins):
        raise Refused("flag %d is already used in the Cosmog script" % OTHER_FLAG)
    k = hits[0]
    jnz = ins[k + 6]
    done = jnz.ref
    new = [L("q7cos2")] + A.nat("FlagSet", OTHER_FLAG)
    new += [I(n, v) for n, v in (("PUSH.P.C", -1), ("PUSH.P.C", 0), ("PUSH.P.C", COSMOG), ("PUSH.P.C", COSMOG_GIFT), ("PUSH.P.C", 16))]
    new += [I("CALL", 0, ref=ins[k + 5].ref)]
    new += A.nat("FlagReset", OTHER_FLAG)
    A.P.insert_before(done, new)
    jnz.ref = "q7cos2"
    return A.build()


def type_null(S):
    fg = nat_index(S, "FlagGet")
    if fg is None:
        return None
    A = Asm(S)
    ins = A.P.ins
    gate = [k for k in range(len(ins) - 2) if ins[k].op in PUSH and sval(ins[k]) == TN_FLAG and is_call(ins[k + 1], fg, 1) and ins[k + 2].op == JNZ]
    if not gate:
        return None
    if len(gate) != 1:
        raise Refused("Type: Null flag check: %d matches" % len(gate))
    hits = []
    for k in range(len(ins) - 6):
        a = ins[k:k + 7]
        if all(x.op in PUSH for x in a[:5]) and [sval(x) for x in a[:5]] == [1, 0, TYPE_NULL, 16, 16] and a[5].op == CALL and a[6].op == JNZ:
            hits.append(k)
    if len(hits) != 1:
        raise Refused("Type: Null gift call: %d matches" % len(hits))
    k = hits[0]
    jnz = ins[gate[0] + 2]
    new = [L("q7tn_again")] + [I("PUSH.P.C", v) for v in (1, 0, TYPE_NULL, 16, 16)] + [I("CALL", 0, ref=ins[k + 5].ref)]
    A.P.insert_before(jnz.ref, new)
    jnz.ref = "q7tn_again"
    return A.build()


def edit_global(src, label):
    G = Garc(src)
    rep, info = {}, []
    for i in range(G.count()):
        raw = G.get(i)
        S, packed = load(raw)
        if S is None:
            continue
        old = lz11_decompress(raw) if packed else raw
        cur, what = old, []
        for name, fn in (("master_ball", master_ball), ("cosmog_twice", cosmog_twice), ("type_null", type_null)):
            new = fn(Script(cur))
            if new is not None:
                cur = new
                what.append(name)
        if not what:
            continue
        chk = B.check_script(old, cur, "%s global %d" % (label, i))
        if chk["old_instructions_not_kept_in_order"]:
            raise Refused("%s global %d: retail instructions lost" % (label, i))
        out = lz11_compress(cur) if packed else cur
        if packed and lz11_decompress(out) != cur:
            raise Refused("LZ11 round trip")
        rep[(i, 0)] = out
        info.append(dict(entry=i, edits=what, old_size=len(raw), new_size=len(out), natives_added=chk["natives_added"],
                         instructions=(chk["old_instructions"], chk["new_instructions"])))
    names = [w for x in info for w in x["edits"]]
    if names.count("cosmog_twice") != 1 or names.count("type_null") != 1 or names.count("master_ball") < 1:
        raise Refused("%s: edits found: %s" % (label, names))
    return rebuild(G, src, rep), info


def edit_zone(src, label):
    G = Garc(src)
    raw = G.get(ZONE_ENTRY)
    packed = raw[:1] == b"\x11"
    mini = lz11_decompress(raw) if packed else raw
    start, files = designs7.zs_unpack(mini)
    files = list(files)
    done = []
    for k, f in enumerate(files):
        if len(f) < 0x38 or f[4:8] != MAGIC:
            continue
        new = master_ball(Script(f))
        if new is None:
            continue
        chk = B.check_script(f, new, "%s zone script %d" % (label, k))
        if chk["old_instructions_not_kept_in_order"]:
            raise Refused("%s zone script %d: instructions lost" % (label, k))
        files[k] = new
        done.append(dict(zone_script=k, natives_added=chk["natives_added"], instructions=(chk["old_instructions"], chk["new_instructions"])))
    if len(done) != 1:
        raise Refused("%s: Hala zone gift function: %d matches" % (label, len(done)))
    out = designs7.zs_pack(start, files)
    out = lz11_compress(out) if packed else out
    return rebuild(G, src, {(ZONE_ENTRY, 0): out}), done


def rebuild(G, src, rep):
    plan, total = G.rebuild(rep)
    t = materialize(plan, src, total)
    G2 = Garc(t)
    for i, (vec, subs) in enumerate(G.entries):
        for b, _s, _e, _l in subs:
            if G2.get(i, b) != rep.get((i, b), G.get(i, b)):
                raise Refused("GARC entry %d.%d mismatch after rebuild" % (i, b))
    return t


def find_sha(code, text_size, first, nbytes, sha, what):
    hits = []
    o = code.find(first)
    while 0 <= o < text_size:
        if o % 4 == 0 and hashlib.sha1(code[o:o + nbytes]).hexdigest() == sha:
            hits.append(BASE + o)
        o = code.find(first, o + 1)
    if len(hits) != 1:
        raise Refused("%s: %d matches" % (what, len(hits)))
    return hits[0]


def find_metloc(code, text_size):
    hits = []
    o = code.find(METLOC_PAT)
    while 0 <= o < text_size:
        w = struct.unpack_from("<I", code, o + 8)[0]
        if w >> 24 == 0xEA:
            off = w & 0xFFFFFF
            off -= 0x1000000 if off & 0x800000 else 0
            t = o + 16 + off * 4
            if code[t:t + 4] == METLOC_BODY[0] and code[t + 0x1C:t + 0x20] == METLOC_BODY[1]:
                hits.append(BASE + t)
        o = code.find(METLOC_PAT, o + 1)
    if len(hits) != 1:
        raise Refused("met location setter: %d matches" % len(hits))
    return hits[0]


def assemble():
    with tempfile.TemporaryDirectory() as t:
        o, b = os.path.join(t, "c.o"), os.path.join(t, "c.bin")
        subprocess.run(["arm-none-eabi-as", "-march=armv6k", "-o", o, os.path.join(HERE, "cosmog7.s")], check=True)
        subprocess.run(["arm-none-eabi-objcopy", "-O", "binary", o, b], check=True)
        return open(b, "rb").read()


def enc_bl(src, dst):
    return 0xEB000000 | (((dst - src - 8) >> 2) & 0xFFFFFF)


def edit_code(k, clean, cur, text_size, blob):
    g = games7.G[(k[:2], "1.2" if k.endswith("12") else "1.0")]
    W = PCE.words(clean, text_size // 4)
    own, other, setv = g["own"], g["other"], g["setv"]
    const = [BASE + i * 4 for i, w in enumerate(W) if PCE.bl_target(w, BASE + i * 4) == setv
             and W[i - 3] == (0xE3A00000 | own) and W[i - 2] == 0xE1A01000]
    if len(const) != 7 or const[1:6] != sorted(g["keep"]) or W[(const[0] - BASE) // 4 - 1] != 0xE1A00006:
        raise Refused("%s: origin setter sites %s" % (k, [hex(x) for x in const]))
    gift = const[0]
    keeps = const[1:6]
    cw = PCE.words(cur, text_size // 4)
    keep_t = {PCE.bl_target(cw[(a - BASE) // 4], a) for a in keeps}
    if len(keep_t) != 1 or None in keep_t or cw[(gift - BASE) // 4] != W[(gift - BASE) // 4]:
        raise Refused("%s: the catch-every hooks are not as expected" % k)
    keep = keep_t.pop()
    ctx = find_sha(clean, text_size, clean[0:0] + bytes.fromhex("10402de9"), 48, CTX_SHA1, "context getter")
    chk = find_sha(clean, text_size, bytes.fromhex("000051e310402de9"), 36, CHK_SHA1, "CheckEventFlag")
    if clean.count(EVENTWORK) < 20:
        raise Refused("%s: EventWork offset not confirmed" % k)
    evo = []
    o = clean.find(EVO_CORE)
    while o >= 0:
        if clean[o + 19] == 0x0A and clean[o + 23] == 0xEA and clean[o - 1] == 0xE5:
            evo.append(o - 4)
        o = clean.find(EVO_CORE, o + 1)
    if len(evo) != 1:
        raise Refused("%s: version evolution check: %d matches" % (k, len(evo)))
    e = evo[0]
    if cur[e:e + 28] != clean[e:e + 28]:
        raise Refused("%s: evolution check already patched" % k)
    cave = PCE.free_cave(cur, clean, text_size, len(blob))
    b = bytearray(blob)
    metloc = find_metloc(clean, text_size)
    struct.pack_into("<11I", b, len(b) - 44, setv, keep, g["mons"], g["getv"], ctx, chk, COSMOG, other, OTHER_FLAG, metloc, COSMOG_LOC[k[:2] == "US" and "UM" or "US"])
    new = bytearray(cur)
    new[cave:cave + len(b)] = b
    va = BASE + cave
    struct.pack_into("<I", new, gift - BASE, enc_bl(gift, va))
    for a in keeps:
        struct.pack_into("<I", new, a - BASE, enc_bl(a, va + 8))
    ea = BASE + e
    beq = struct.unpack_from("<I", clean, e + 20)[0]
    bb = struct.unpack_from("<I", clean, e + 24)[0]
    words = [0xE1A00006, enc_bl(ea + 4, g["getv"]), 0xE1D410B2, 0xE0200001, 0xE3100001, (beq & 0xFF000000) | ((beq & 0xFFFFFF) + 0), bb]
    words[5] = (beq & 0xFF000000) | (((beq & 0xFFFFFF)) & 0xFFFFFF)
    struct.pack_into("<7I", new, e, *words)
    info = dict(gift_site="0x%X" % gift, keep_sites=["0x%X" % a for a in keeps], keep="0x%X" % keep, cave="0x%X" % va, cave_size=len(b),
                context="0x%X" % ctx, metloc="0x%X" % metloc, loc=COSMOG_LOC[k[:2] == "US" and "UM" or "US"], check_flag="0x%X" % chk, evolution="0x%X" % ea, own=own, other=other)
    return bytes(new), info


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=REPO)
    ap.add_argument("--inputs", default=PCE.INPUTS)
    ap.add_argument("--romfs", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--keys", default=",".join(PCE.KEYS))
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args(argv)
    blob = assemble()
    os.makedirs(a.work, exist_ok=True)
    rep = []
    for k in a.keys.split(","):
        tree = PCE.tree_of(a.repo, k)
        info = dict(key=k, files={})
        out = {}
        gs = open(os.path.join(a.romfs, k, "a/0/9/2"), "rb").read()
        gp = os.path.join(tree, "romfs_ext", "a/0/9/2.bps")
        gn, info["global"] = edit_global(bps.apply(gs, open(gp, "rb").read()), k)
        p = tools_plan.make(gs, gn)
        if bps.apply(gs, p) != gn:
            raise Refused("global BPS round trip")
        out["romfs_ext/a/0/9/2.bps"] = p
        info["global_sha1"] = hashlib.sha1(gn).hexdigest()
        zf = ZONE[k[:2]]
        zs = open(os.path.join(a.romfs, k, zf), "rb").read()
        zn, info["zone"] = edit_zone(bps.apply(zs, open(os.path.join(tree, "romfs_ext", zf + ".bps"), "rb").read()), k)
        p = tools_plan.make(zs, zn)
        if bps.apply(zs, p) != zn:
            raise Refused("zone BPS round trip")
        out["romfs_ext/%s.bps" % zf] = p
        info["zone_sha1"] = hashlib.sha1(zn).hexdigest()
        clean = PCE.clean_code(a.inputs, k)
        text_size = struct.unpack_from("<I", PCE.clean_exh(a.inputs, k), 0x18)[0]
        cur = PCE.ips_apply_grow(clean, open(os.path.join(tree, "exefs", "code.ips"), "rb").read())
        new, info["code"] = edit_code(k, clean, cur, text_size, blob)
        out["exefs/code.ips"] = PCE.ips_make_grow(clean, new)
        info["code_sha1"] = hashlib.sha1(new).hexdigest()
        open(os.path.join(a.work, k + ".more7.code.bin"), "wb").write(new)
        for rel, data in out.items():
            info["files"][rel] = hashlib.sha1(data).hexdigest()
            if not a.dry:
                open(os.path.join(tree, rel), "wb").write(data)
        rep.append(info)
        print(k, [x["entry"] for x in info["global"]], info["zone"], info["code"]["cave"], info["code"]["evolution"], info["code_sha1"], flush=True)
        json.dump(rep, open(os.path.join(a.work, "more7.json"), "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
