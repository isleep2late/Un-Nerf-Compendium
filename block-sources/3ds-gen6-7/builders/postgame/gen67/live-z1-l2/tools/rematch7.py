# UNTESTED DRAFT (2026-12-02, lane E1-gen7-rematch). REMATCH block for Sun, Moon, Ultra Sun, Ultra Moon.
#
# What it does (all inside the game's own data and scripts; nothing is played or emulated here):
#  * Teams: 8 teams x the ladder's distinct levels per roster leader (rematch/out/<game>.json) are appended
#    as new trainers (trdata 20 bytes, trpoke 32 bytes). Each copies the leader's own retail entry (class,
#    battle type) and gets 6 members, AI 0x187 and four Full Restores. Names are appended in all 10 languages.
#  * Hook: every script (global a/0/9/2 and zone a/0/8/2|3) that holds the trainer-battle core (the proc
#    around the native fd1cf919, which every battle wrapper calls) gets
#      - a prologue at the core's start: once the game-clear flag is set ("Is Alolan Champion": SM 3100,
#        USUM 4060, PKHeX event constants), a battle whose trainer id is one of a roster leader's retail ids
#        (talking to that captain / kahuna / Elite Four member / Champion starts it) becomes trainer
#        base + Random(N) * LV + level index from the leader's won-rematch counter, and the leader is armed;
#      - an epilogue right after the native: when armed, wait for the battle's end with the core's own wait
#        function; unless it was a "can lose" battle (otherwise the script only resumes after a win), raise
#        the leader's counter and give the leader's Z-Crystal through the game's own give-item function
#        (ItemAddCheck path: obtain message, or the game's own "no room" message), then disarm.
#  * The give runs in one global script that already has the give-item function: a new talk-script case
#    (GIVE_ID, the next free id after that script's last case) calls it with the item from ITEM_WORK; every
#    hook reaches it with GlobalCall.
# Roster -> retail trainer ids (by name and trainer-class name, checked at build time):
#    captain -> "Captain" ids, kahuna -> "Island Kahuna" ids, elite4 -> "Elite Four" ids, champion -> the
#    person's 6-member ids. A person with two roster roles (Hala, Olivia, Acerola): the Elite Four role keeps
#    the League ids, the other role gets its own class ids plus that person's title-defense ids.
import hashlib
import json
import os
import pickle
import struct
import sys
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.environ.get("GEN67_TOOLS_Q7", "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen67/tools-q7"))
from amx3ds import Garc, I, L, Prog, Script, fnv, lz11_compress, lz11_decompress, materialize  # noqa: E402
from designs6 import block_end  # noqa: E402
from designs7 import zs_pack, zs_unpack  # noqa: E402
from text67 import decode_text  # noqa: E402
from zone6 import Asm  # noqa: E402
import bps  # noqa: E402

# ---- REMATCH7 table (edit here) --------------------------------------------------------------------------
CLEAR_FLAG = {"sm": 3100, "usum": 4060}          # PKHeX: "Is Alolan Champion/Can Receive Gift Magearna"
WORKS = list(range(17300, 17316))                # one won-rematch counter per roster leader (16)
ARM_WORK = 17316                                 # armed leader (index + 1), 0 = none
ITEM_WORK = 17317                                # item for the shared give case
AI7 = 0x187                                      # the League's AI bits
FULL_RESTORE = 0x17
IV32 = 0x3FFFFFFF                                # IVs 31 in all six
# ----------------------------------------------------------------------------------------------------------
CORE = 0xFD1CF919
WAIT = 0x84B36596
MAGIC = b"\xe0\xf1\x0a\x0a"
FAM = {"S": "sm", "M": "sm", "US": "usum", "UM": "usum"}
PATHS = {"sm": dict(trdata="a/1/0/5", trpoke="a/1/0/6", trclass="a/1/0/4"),
         "usum": dict(trdata="a/1/0/6", trpoke="a/1/0/7", trclass="a/1/0/5")}
ZONES = {"S": "a/0/8/2", "US": "a/0/8/2", "M": "a/0/8/3", "UM": "a/0/8/3"}
GLOBALS = "a/0/9/2"
TEXTS = ["a/0/3/%d" % i for i in range(10)]
ROLE_CLASS = {"captain": "Captain", "kahuna": "Island Kahuna", "elite4": "Elite Four"}
TD_SCRIPT_CASES = (5780, 5800)                   # title-defense talk-script ids (global 41 in SM and USUM)
CACHE = os.environ.get("REMATCH7_CACHE", os.path.join(os.path.dirname(HERE), "cache-r7"))
CODE_VERSION = "e1-r7-v2"


def sha1(b):
    return hashlib.sha1(b).hexdigest()


class Refused(Exception):
    pass


# ---- GARC helpers ----------------------------------------------------------------------------------------
def garc_entries(G):
    return {(i, b): (s, ln) for i, (vec, subs) in enumerate(G.entries) for b, s, e, ln in subs}


def garc_diff_plan(a, b):
    """BPS plan for GARC b from GARC a: every entry of b that is byte-identical to the same entry in a is
    copied from a (SourceCopy); the header, padding and changed entries are literal."""
    Ga, Gb = Garc(a), Garc(b)
    ea = garc_entries(Ga)
    plan = [(0, Gb.data_off, None, bytes(b[:Gb.data_off]))]
    t = Gb.data_off
    for s, ln, k in sorted((s, ln, k) for k, (s, ln) in garc_entries(Gb).items()):
        at = Gb.data_off + s
        if at < t:
            raise Refused("overlapping GARC entries")
        if at > t:
            plan.append((t, at - t, None, bytes(b[t:at])))
        blob = b[at:at + ln]
        if k in ea and ea[k][1] == ln and a[Ga.data_off + ea[k][0]:Ga.data_off + ea[k][0] + ln] == blob:
            plan.append((at, ln, Ga.data_off + ea[k][0], None))
        else:
            plan.append((at, ln, None, bytes(blob)))
        t = at + ln
    if t < len(b):
        plan.append((t, len(b) - t, None, bytes(b[t:])))
    return [p for p in plan if p[1]]


def garc_bps(a, b):
    try:
        plan = garc_diff_plan(a, b)
    except Exception:
        plan = [(0, len(b), None, b)]
    patch = bps.make(a, b, plan)
    if bps.apply(a, patch) != b:
        raise Refused("BPS round trip failed")
    return patch


def write_garc(P, tree, path, src, new):
    for ext in (".bps", ".ips"):
        p = os.path.join(tree, "romfs_ext", path + ext)
        if os.path.exists(p):
            os.remove(p)
    if new == src:
        return None
    patch = garc_bps(src, new)
    p = os.path.join(tree, "romfs_ext", path + ".bps")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "wb").write(patch)
    return sha1(patch)


def rebuild_from_source(src, cur, mine):
    """GARC = source with the base build's changed entries plus this block's entries."""
    Gs, Gc = Garc(src), Garc(cur)
    if [len(s) for _, s in Gs.entries] != [len(s) for _, s in Gc.entries]:
        raise Refused("base GARC entry layout differs from the source")
    base = {}
    for (i, b) in garc_entries(Gs):
        x = Gc.get(i, b)
        if x != Gs.get(i, b):
            base[(i, b)] = x
    if base:
        plan, total = Gs.rebuild(base)
        if materialize(plan, src, total) != cur:
            # the base build laid this GARC out its own way (US/UM 1.0 text): rebuild from the base file instead;
            # the BPS is still made from the clean source (unchanged entries copied by entry)
            plan, total = Gc.rebuild(mine)
            return materialize(plan, cur, total)
    rep = dict(base)
    rep.update(mine)
    plan, total = Gs.rebuild(rep)
    return materialize(plan, src, total)


# ---- text ------------------------------------------------------------------------------------------------
def find_tables(P, key):
    fam = FAM[P.GAME_OF.get(key, key)]
    T = Garc(P.ROM.read(key, "a/0/3/2")[0])
    nd = Garc(P.ROM.read(key, PATHS[fam]["trdata"])[0]).count()
    nc = Garc(P.ROM.read(key, PATHS[fam]["trclass"])[0]).count()
    names = cls = None
    for i in range(T.count()):
        try:
            t = decode_text(T.get(i))
        except Exception:
            continue
        if names is None and len(t) == nd and "Ilima" in t:
            names = (i, t)
        if cls is None and len(t) == nc and "Island Kahuna" in t:
            cls = (i, t)
    if names is None or cls is None:
        raise Refused("trainer name / class text not found")
    return names, cls


# ---- roster -> retail ids --------------------------------------------------------------------------------
def person_of(leader):
    return leader["name"].split(" (")[0]


def map_roster(js, names, classes, D, td_ids):
    by_person = {}
    for L_ in js["leaders"]:
        by_person.setdefault(person_of(L_), []).append(L_)
    out = {}
    for L_ in js["leaders"]:
        p, role = person_of(L_), L_["role"]
        mine = [i for i, n in enumerate(names) if n == p]
        if role == "champion":
            ids = [i for i in mine if D[i][3] == 6]
        else:
            ids = [i for i in mine if classes[D[i][0]] == ROLE_CLASS[role]]
            two = len(by_person[p]) > 1
            if two and role == "elite4":
                ids = [i for i in ids if i not in td_ids]
            elif two:
                ids = sorted(set(ids) | {i for i in mine if i in td_ids and classes[D[i][0]] == "Elite Four"})
        if not ids:
            raise Refused("%s: no retail trainer id" % L_["key"])
        out[L_["key"]] = ids
    seen = {}
    for k, ids in out.items():
        for i in ids:
            if i in seen:
                raise Refused("trainer %d mapped to %s and %s" % (i, seen[i], k))
            seen[i] = k
    return out


# ---- data ------------------------------------------------------------------------------------------------
def trdata7(orig, count):
    e = bytearray(orig)
    e[3] = count
    struct.pack_into("<4H", e, 4, *([FULL_RESTORE] * 4))
    struct.pack_into("<I", e, 12, AI7)
    return bytes(e)


def trpoke7(mon, level):
    an = mon.get("ability_natural")
    slot = an["slot"] if an else -1
    b0 = ((slot + 1) & 0xF) << 4 if slot >= 0 else 0
    ev = mon.get("evs") or {}
    evs = [min(252, ev.get(s, 0)) for s in ("hp", "atk", "def", "spe", "spa", "spd")]
    item = mon["item"]["id"] if mon.get("item") else 0
    form = mon["species"].get("form") or 0
    moves = [m["id"] for m in mon["moves"]] + [0] * 4
    out = struct.pack("<BB6BIHHHHHH4H", b0, mon["nature"]["id"], *evs, IV32, 0, level, mon["species"]["id"], form, item, 0,
                      *moves[:4])
    assert len(out) == 32
    return out


# ---- script patching -------------------------------------------------------------------------------------
def tid_code(A, tag, work, base_tid, rounds, distinct, teams, pick="RANDOM"):
    if pick == "LADDER":
        last = teams - 1
        ins = A.nat("WorkGet", work)
        ins += [I("CONST.P.alt", last), I("JSGEQ", 0, ref=tag + "_cap"), I("JUMP", 0, ref=tag + "_add"),
                L(tag + "_cap"), I("CONST.P.pri", last), L(tag + "_add"), I("ADD.P.C", base_tid),
                I("JUMP", 0, ref=tag + "_tid")]
        return ins + [L(tag + "_tid")]
    lv = len(distinct)
    idx_of_round = [distinct.index(v) for v in rounds]
    ins = A.nat("WorkGet", work)
    for r in range(len(rounds) - 1, 0, -1):
        if idx_of_round[r] != idx_of_round[r - 1]:
            ins += [I("CONST.P.alt", r), I("JSGEQ", 0, ref="%s_li%d" % (tag, idx_of_round[r]))]
    ins += [I("JUMP", 0, ref="%s_li0" % tag)]
    for li in range(lv):
        ins += [L("%s_li%d" % (tag, li))]
        ins += A.nat("Random", teams)
        if lv > 1:
            ins += [I("SMUL.P.C", lv)]
        ins += [I("ADD.P.C", base_tid + li), I("JUMP", 0, ref=tag + "_tid")]
    return ins + [L(tag + "_tid")]


def proc_range(ins, k):
    a = k
    while ins[a].op != 0x2E:
        a -= 1
    b = k + 1
    while b < len(ins) and ins[b].op != 0x2E:
        b += 1
    return a, b


def patch_script(raw, cfg):
    """Returns (new script bytes or None, info)."""
    S = Script(raw)
    nat = S.natives()
    give = cfg.get("give_here")
    if CORE not in nat and not give:
        return None, None
    A = Asm(S)
    info = dict(cores=0)
    if CORE in nat:
        ci = nat.index(CORE)
        sites = [x for x in A.P.ins if x.op == 0x87 and x.args[0] == ci]
        for n, x in enumerate(sites):
            k = A.P.index(x)
            pk, pe = proc_range(A.P.ins, k)
            proc = A.P.ins[pk]
            t3 = A.P.ins[k - 3]
            a1 = A.P.ins[k - 1]
            if t3.op != 0xBE or a1.op != 0xBC or a1.args[0] != 0:
                # first native argument != 0: not a trainer battle (other battle kinds use the same native)
                info["other_kind_sites"] = info.get("other_kind_sites", 0) + 1
                continue
            slot = t3.args[0]
            body = A.P.ins[pk:pe]
            cl = None
            for j in range(len(body) - 2):
                if body[j].op == 0xA4 and body[j + 1].op == 0xAC and body[j + 1].args[0] == 1 and body[j + 2].op == 0x51:
                    cl = body[j].args[0]
                    break
            wait = next((y.ref for y in A.P.ins[k + 1:pe] if y.op == 0x31), None)
            if wait is None:
                raise Refused("no wait call after the battle native")
            wk, we = proc_range(A.P.ins, A.P.index(wait))
            if WAIT not in nat or not any(y.op == 0x87 and nat[y.args[0]] == WAIT for y in A.P.ins[wk:we]):
                raise Refused("wait function does not poll the battle end")
            tag = "e1r7_%d" % n
            pro = A.nat("FlagGet", cfg["flag"]) + [I("JZER", 0, ref=tag + "_no"), I("LOAD.P.S.pri", slot)]
            for li, (ids, work, base, item) in enumerate(cfg["leaders"]):
                for r in ids:
                    pro += [I("CONST.P.alt", r), I("JEQ", 0, ref="%s_l%d" % (tag, li))]
            pro += [I("JUMP", 0, ref=tag + "_no")]
            for li, (ids, work, base, item) in enumerate(cfg["leaders"]):
                pro += [L("%s_l%d" % (tag, li))]
                pro += A.nat("WorkSet", ARM_WORK, li + 1)
                pro += tid_code(A, "%s_t%d" % (tag, li), work, base, cfg["rounds"], cfg["distinct"], cfg["teams"], cfg.get("pick", "RANDOM"))
                pro += [I("STOR.P.S.pri", slot), I("JUMP", 0, ref=tag + "_go")]
            pro += [L(tag + "_no")] + A.nat("WorkSet", ARM_WORK, 0) + [L(tag + "_go")]
            A.P.insert_after(proc, pro)
            epi = A.nat("WorkGet", ARM_WORK) + [I("JZER", 0, ref=tag + "_e")]
            epi += [I("PUSH.P.C", 0), I("CALL", 0, ref=wait)]
            if cl is not None:
                epi += [I("LOAD.P.S.pri", cl), I("CONST.P.alt", 1), I("AND"), I("JNZ", 0, ref=tag + "_z")]
            epi += A.nat("WorkGet", ARM_WORK)
            for li in range(len(cfg["leaders"])):
                epi += [I("CONST.P.alt", li + 1), I("JEQ", 0, ref="%s_w%d" % (tag, li))]
            epi += [I("JUMP", 0, ref=tag + "_z")]
            for li, (ids, work, base, item) in enumerate(cfg["leaders"]):
                epi += [L("%s_w%d" % (tag, li))]
                epi += A.nat("WorkGet", work)
                epi += [I("CONST.P.alt", 0x7FFF), I("JSGEQ", 0, ref="%s_c%d" % (tag, li)), I("ADD.P.C", 1)]
                epi += A.nat("WorkSet", work, I("PUSH.pri"))
                epi += [L("%s_c%d" % (tag, li))]
                if item:
                    epi += A.nat("WorkSet", ITEM_WORK, item)
                    epi += A.nat("GlobalCall", cfg["give_id"])
                epi += [I("JUMP", 0, ref=tag + "_z")]
            epi += [L(tag + "_z")] + A.nat("WorkSet", ARM_WORK, 0) + [L(tag + "_e")]
            A.P.insert_after(x, epi)
            info["cores"] += 1
            info.setdefault("trainer_slot", []).append(slot)
            info.setdefault("can_lose_slot", []).append(cl)
    if give:
        helper = A.P.at[give["helper"]]
        tbl = A.P.at[give["table"]]
        done = block_end(A, A.case_target(tbl, give["sample_case"]))
        a1, a2 = give["args"]
        A.append([L("e1r7_give"), I("PUSH.P.C", a1), I("PUSH.P.C", a2)] + A.nat("WorkGet", ITEM_WORK)
                 + [I("PUSH.pri"), I("PUSH.P.C", 12), I("CALL", 0, ref=helper), I("JUMP", 0, ref=done)])
        A.add_case(tbl, cfg["give_id"], "e1r7_give")
        info["give_case"] = cfg["give_id"]
    if not info["cores"] and not give:
        return None, None
    new = A.build()
    Prog(Script(new).code())  # re-decodes: every jump lands on an instruction
    return new, info


def load_entry(raw):
    """('g', script bytes, packed) for a script entry, ('z', (start, files), packed) for a ZS pack."""
    packed = raw[:1] == b"\x11" and raw[4:8] != MAGIC
    try:
        d = lz11_decompress(raw) if packed else raw
    except Exception:
        return None, None, packed
    if d[4:8] == MAGIC:
        return "g", d, packed
    if d[:2] == b"ZS":
        return "z", zs_unpack(d), packed
    return None, None, packed


def _work(job):
    raw, cfg = job
    key = sha1(raw + pickle.dumps(cfg, protocol=4) + CODE_VERSION.encode())
    cp = os.path.join(CACHE, key[:2], key)
    if os.path.exists(cp):
        return pickle.load(open(cp, "rb"))
    kind, data, packed = load_entry(raw)
    res = (None, None)
    if kind == "g":
        new, info = patch_script(data, cfg)
        if new is not None:
            out = lz11_compress(new) if packed else new
            if (lz11_decompress(out) if packed else out) != new:
                raise Refused("LZ11 round trip")
            res = (out, info)
    elif kind == "z":
        start, files = data
        if zs_pack(start, files) != (lz11_decompress(raw) if packed else raw):
            raise Refused("zone script pack does not round-trip")
        files = list(files)
        infos = {}
        for k, f in enumerate(files):
            if len(f) < 0x38 or f[4:8] != MAGIC:
                continue
            new, info = patch_script(f, cfg)
            if new is not None:
                files[k] = new
                infos[k] = info
        if infos:
            mini = zs_pack(start, files)
            out = lz11_compress(mini) if packed else mini
            if (lz11_decompress(out) if packed else out) != mini:
                raise Refused("LZ11 round trip")
            res = (out, infos)
    os.makedirs(os.path.dirname(cp), exist_ok=True)
    tmp = cp + ".%d" % os.getpid()
    pickle.dump(res, open(tmp, "wb"))
    os.replace(tmp, cp)
    return res


def run_jobs(jobs):
    if not jobs:
        return []
    with Pool(min(64, os.cpu_count() or 4)) as pool:
        return pool.map(_work, jobs, chunksize=1)


# ---- give case -------------------------------------------------------------------------------------------
def main_table(ins):
    best = None
    for x in ins:
        if x.op == 0x82 and x.crefs and any(v == -1 for v, _ in x.crefs):
            vals = [v for v, _ in x.crefs if v >= 1000]
            if vals and (best is None or len(vals) > len(best[1])):
                best = (x, vals)
    return best


def global_scripts(cur_g):
    G = Garc(cur_g)
    for i in range(G.count()):
        kind, d, packed = load_entry(G.get(i))
        if kind == "g":
            S = Script(d)
            yield i, S, Prog(S.code())


def find_give(cur_g):
    """The first global script with a give-item function (ItemAddCheck, called with three constant arguments)
    whose talk-script id range has a free id right after its last case."""
    ranges, cand = [], []
    h = fnv("ItemAddCheck")
    for i, S, Pg in global_scripts(cur_g):
        mt = main_table(Pg.ins)
        if mt is None:
            continue
        ranges.append((min(mt[1]), max(mt[1]), i))
        nat = S.natives()
        if h not in nat:
            continue
        ni = nat.index(h)
        procs, cur = set(), None
        for x in Pg.ins:
            if x.op == 0x2E:
                cur = x
            if x.op == 0x87 and x.args[0] == ni and cur is not None:
                procs.add(cur)
        for k, x in enumerate(Pg.ins):
            if x.op == 0x31 and x.ref in procs and k >= 4 and Pg.ins[k - 1].op == 0xBC and Pg.ins[k - 1].args[0] == 12 \
                    and all(Pg.ins[k - j].op == 0xBC for j in (2, 3, 4)):
                cand.append(dict(script=i, helper=x.ref.pos, table=mt[0].pos, sample_case=mt[1][0], last=max(mt[1]),
                                 args=[Pg.ins[k - 4].args[0], Pg.ins[k - 3].args[0]]))
                break
    for c in cand:
        nid = c["last"] + 1
        if any(lo <= nid <= hi for lo, hi, _ in ranges):
            continue
        c["give_id"] = nid
        c["next_script_first_id"] = min([lo for lo, hi, _ in ranges if lo > nid] or [None])
        return c
    raise Refused("no global script with a give-item function and a free talk-script id")


def title_defense_ids(cur_g):
    out = set()
    for i, S, Pg in global_scripts(cur_g):
        mt = main_table(Pg.ins)
        if mt is None or not any(TD_SCRIPT_CASES[0] <= v < TD_SCRIPT_CASES[1] for v in mt[1]):
            continue
        nat = S.natives()
        if CORE not in nat:
            continue
        ins = Pg.ins
        procs, cur = {}, None
        for x in ins:
            if x.op == 0x2E:
                cur = x
                procs[x] = []
            if cur is not None:
                procs[cur].append(x)
        core = {p for p, b in procs.items() if any(y.op == 0x87 and nat[y.args[0]] == CORE for y in b)}
        W = set(core)
        for _ in range(3):
            for p, b in procs.items():
                if len(b) < 20 and any(y.op == 0x31 and y.ref in W for y in b):
                    W.add(p)
        for k, x in enumerate(ins):
            if x.op == 0x31 and x.ref in W and x.ref not in core and ins[k - 1].op == 0xBC and ins[k - 2].op == 0xBC:
                out.add(ins[k - 2].args[0])
    return out


def used_works(cur_g):
    used = set()
    hs = {fnv("WorkGet"), fnv("WorkSet")}
    for i, S, Pg in global_scripts(cur_g):
        nat = S.natives()
        ins = Pg.ins
        for k, x in enumerate(ins):
            if x.op == 0x87 and nat[x.args[0]] in hs and k and ins[k - 1].op in (0xBC, 0x27):
                used.add(ins[k - 1].args[0])
    return used


# ---- build -----------------------------------------------------------------------------------------------
def build(key, tree, level255, rows, report, P):
    try:
        _build(key, tree, level255, rows, report, P)
    except Refused as e:
        raise P.Refused("REMATCH7: %s" % e)


def _build(key, tree, level255, rows, report, P):
    game = P.GAME_OF.get(key, key)
    fam = FAM[game]
    C = PATHS[fam]
    js = json.load(open(os.path.join(P.REMATCH_DIR, P.JSON_NAME[game] + ".json")))
    rounds, distinct = P.ladder(level255)
    lv = len(distinct)
    teams_n = P.REMATCH_TEAMS
    pick = getattr(P, "REMATCH_PICK", "RANDOM")
    if pick == "LADDER" and teams_n > len(rounds):
        raise Refused("LADDER pick needs at most %d teams" % len(rounds))
    (ni, names), (ci, classes) = find_tables(P, key)
    src_d, cur_d, _ = P.base_file(tree, key, C["trdata"])
    src_p, cur_p, _ = P.base_file(tree, key, C["trpoke"])
    _, D = P.garc_files(cur_d)
    _, PP = P.garc_files(cur_p)
    if len(D) != len(PP) or len(D) != len(names):
        raise Refused("trdata/trpoke/name counts differ")
    src_g, cur_g, _ = P.base_file(tree, key, GLOBALS)
    td = title_defense_ids(cur_g)
    roster = map_roster(js, names, classes, D, td)
    if len(js["leaders"]) > len(WORKS):
        raise Refused("more leaders than counter works")
    base0 = len(D)
    new_d, new_p = list(D), list(PP)
    plan = []
    for n, L_ in enumerate(js["leaders"]):
        ids = roster[L_["key"]]
        teams = L_["teams"][:teams_n]
        if len(teams) < teams_n:
            raise Refused("%s has %d teams" % (L_["key"], len(teams)))
        base_tid = len(new_d)
        if pick == "LADDER":
            for k, t in enumerate(teams):
                party = t["party"][:6]
                new_d.append(trdata7(D[ids[0]], len(party)))
                new_p.append(b"".join(trpoke7(m, rounds[k]) for m in party))
        else:
            for t in teams:
                for lvl in distinct:
                    party = t["party"][:6]
                    new_d.append(trdata7(D[ids[0]], len(party)))
                    new_p.append(b"".join(trpoke7(m, lvl) for m in party))
        rw = L_.get("reward") or {}
        plan.append(dict(key=L_["key"], ids=ids, base=base_tid, work=WORKS[n], item=rw.get("item_id") or 0, first=ids[0],
                         count=teams_n if pick == "LADDER" else teams_n * lv))
    out_d = P.garc_append(cur_d, new_d)
    out_p = P.garc_append(cur_p, new_p)
    report["files"]["romfs_ext/%s.bps" % C["trdata"]] = write_garc(P, tree, C["trdata"], src_d, out_d)
    report["files"]["romfs_ext/%s.bps" % C["trpoke"]] = write_garc(P, tree, C["trpoke"], src_p, out_p)
    for tp in TEXTS:
        src_t, cur_t, _ = P.base_file(tree, key, tp)
        g, T = P.garc_files(cur_t)
        f = T[ni]
        lines, _ = P.text_lines_raw(f)
        if len(lines) != base0:
            raise Refused("%s: name file has %d lines" % (tp, len(lines)))
        chars = [P.text_decode_chars(r, n_, i)[:-1] for i, (r, n_) in enumerate(lines)]
        add = []
        for p in plan:
            add += [chars[p["first"]]] * p["count"]
        new_f = P.text_append(f, add)
        out_t = rebuild_from_source(src_t, cur_t, {(ni, 0): new_f})
        if Garc(out_t).get(ni) != new_f:
            raise Refused("%s does not read back" % tp)
        report["files"]["romfs_ext/%s.bps" % tp] = write_garc(P, tree, tp, src_t, out_t)
    clash = sorted(set(WORKS + [ARM_WORK, ITEM_WORK]) & used_works(cur_g))
    if clash:
        raise Refused("works already used by the game's global scripts: %s" % clash)
    give = find_give(cur_g)
    cfg = dict(leaders=[(p["ids"], p["work"], p["base"], p["item"]) for p in plan], rounds=rounds, distinct=distinct,
               teams=teams_n, flag=CLEAR_FLAG[fam], give_id=give["give_id"])
    if pick == "LADDER":
        cfg["pick"] = pick
    Gg = Garc(cur_g)
    jobs = []
    for i in range(Gg.count()):
        c = dict(cfg)
        if i == give["script"]:
            c["give_here"] = dict(helper=give["helper"], table=give["table"], sample_case=give["sample_case"], args=give["args"])
        jobs.append((Gg.get(i), c))
    res = run_jobs(jobs)
    mine_g = {(i, 0): r[0] for i, r in enumerate(res) if r[0] is not None}
    g_info = {i: r[1] for i, r in enumerate(res) if r[0] is not None}
    if g_info.get(give["script"], {}).get("give_case") != give["give_id"]:
        raise Refused("give case was not added")
    out_g = rebuild_from_source(src_g, cur_g, mine_g)
    report["files"]["romfs_ext/%s.bps" % GLOBALS] = write_garc(P, tree, GLOBALS, src_g, out_g)
    del Gg, res
    zp = ZONES[game]
    src_z, cur_z, _ = P.base_file(tree, key, zp)
    Gz = Garc(cur_z)
    zwhere = [i for i in range(Gz.count()) if len(Gz.get(i)) >= 8]
    zres = run_jobs([(Gz.get(i), cfg) for i in zwhere])
    mine_z = {(i, 0): r[0] for i, r in zip(zwhere, zres) if r[0] is not None}
    z_cores = sum(v["cores"] for r in zres if r[0] is not None for v in r[1].values())
    out_z = rebuild_from_source(src_z, cur_z, mine_z)
    report["files"]["romfs_ext/%s.bps" % zp] = write_garc(P, tree, zp, src_z, out_z)
    slots = sorted({s for v in g_info.values() for s in (v or {}).get("trainer_slot", [])})
    report["rematch"] = dict(first_new_trainer=base0, trainers_added=len(new_d) - base0, levels=distinct, rounds=rounds,
                             teams=teams_n, pick=pick, game_clear_flag=CLEAR_FLAG[fam], works=WORKS[:len(plan)], arm_work=ARM_WORK,
                             item_work=ITEM_WORK,
                             give=dict(global_script=give["script"], talk_script_id=give["give_id"], helper_pos=give["helper"],
                                       args=give["args"], next_script_first_id=give["next_script_first_id"]),
                             names_text_file=ni, title_defense_ids=sorted(td),
                             global_scripts_hooked=len(mine_g), global_cores=sum((v or {}).get("cores", 0) for v in g_info.values()),
                             zone_entries_hooked=len(mine_z), zone_cores=z_cores, trainer_slots=slots,
                             leaders=[dict(key=p["key"], retail_ids=p["ids"], base=p["base"], work=p["work"], reward_item=p["item"])
                                      for p in plan])
    rows.append(P.sigrow(key, "REMATCH", "romfs/" + C["trdata"], 0x14, src_d[0x14:0x18], out_d[0x14:0x18],
                         "trainer data GARC size (rematch trainers appended)"))
    rows.append(P.sigrow(key, "REMATCH", "romfs/" + C["trpoke"], 0x14, src_p[0x14:0x18], out_p[0x14:0x18],
                         "trainer party GARC size (rematch parties appended)"))
