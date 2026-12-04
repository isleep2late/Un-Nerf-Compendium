#!/usr/bin/env python3
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import findstatic as F

ITEMNAT = ("ItemAddCheck", "ItemAdd", "ItemAdd_", "ItemAddCheck_")
FLAGNAT = ("FlagGet", "FlagSet", "FlagReset")
MULTI = {"PUSH2.C": "C", "PUSH3.C": "C", "PUSH4.C": "C", "PUSH5.C": "C", "PUSH2.S": "S", "PUSH3.S": "S", "PUSH4.S": "S",
         "PUSH5.S": "S", "PUSH2.P.S": "S", "PUSH3.P.S": "S", "PUSH4.P.S": "S", "PUSH5.P.S": "S"}
SKIP = ("CONST.P.pri", "CONST.pri", "ZERO.pri", "LOAD.P.S.pri", "LOAD.S.pri", "STOR.P.S.pri", "STOR.S.pri", "CONST.S",
        "CONST.P.S", "HEAP", "HEAP.P", "MOVE.alt", "STACK.P", "STACK")


def isint(s):
    return s.lstrip("-").isdigit()


def local_values(L, off, upto, depth=0):
    vals = set()
    for k in range(upto):
        addr, op, arg, nat = L[k]
        a = arg.split()
        if op in ("CONST.S", "CONST.P.S") and len(a) == 2 and a[0] == off and isint(a[1]):
            vals.add(("c", int(a[1])))
        elif op in ("ZERO.P.S", "ZERO.S") and a and a[0] == off:
            vals.add(("c", 0))
        elif op in ("STOR.P.S.pri", "STOR.S.pri") and a and a[0] == off and k:
            vals |= pri_values(L, k - 1, depth + 1)
    return vals


def pri_values(L, k, depth=0):
    if depth > 3 or k < 0:
        return {("?", 0)}
    addr, op, arg, nat = L[k]
    a = arg.split()
    if op in ("CONST.P.pri", "CONST.pri") and a and isint(a[0]):
        return {("c", int(a[0]))}
    if op == "ZERO.pri":
        return {("c", 0)}
    if op in ("LOAD.P.S.pri", "LOAD.S.pri") and a:
        off = a[0]
        if isint(off) and int(off) >= 12:
            return {("p", (int(off) - 12) // 4)}
        v = local_values(L, off, k, depth + 1)
        return v or {("?", 0)}
    if op == "SYSREQ.N" and nat == "WorkGet" and k and L[k - 1][1] in ("PUSH.P.C", "PUSH.C") and isint(L[k - 1][2]):
        return {("w", int(L[k - 1][2]))}
    if op in ("STOR.P.S.pri", "STOR.S.pri"):
        return pri_values(L, k - 1, depth + 1)
    return {("?", 0)}


def slot_of(L, j, x):
    if isint(x) and int(x) >= 12:
        return {("p", (int(x) - 12) // 4)}
    return local_values(L, x, j) or {("?", 0)}


def args_before(L, k, want_n):
    out = []
    j = k - 1
    while j >= 0 and len(out) < want_n:
        addr, op, arg, nat = L[j]
        a = arg.split()
        if op in ("PUSH.P.C", "PUSH.C") and a and isint(a[0]):
            out.append({("c", int(a[0]))})
        elif op in ("PUSH.P.S", "PUSH.S") and a:
            out.append(slot_of(L, j, a[0]))
        elif op in ("PUSH.pri", "PUSH.P.pri"):
            out.append(pri_values(L, j - 1))
        elif op in MULTI:
            for x in reversed(a):
                out.append({("c", int(x))} if MULTI[op] == "C" and isint(x) else slot_of(L, j, x))
        elif op in ("PUSH.ADR", "PUSH.P.ADR", "PUSH.alt", "PUSH.P.alt"):
            out.append({("?", 0)})
        elif op in SKIP:
            pass
        elif op == "SYSREQ.N" and nat == "WorkGet":
            j -= 1
        else:
            break
        j -= 1
    return out[:want_n]


def native_sites(ps):
    for p in ps:
        L = p["lines"]
        for k, (addr, op, arg, nat) in enumerate(L):
            if op == "SYSREQ.N" and nat in ITEMNAT:
                n = int(arg.split()[1]) // 4
                yield p, k, nat, args_before(L, k, n)


def item_slot(files):
    seen = {}
    for path, ps in files:
        for p, k, nat, args in native_sites(ps):
            for s, vals in enumerate(args):
                for kind, v in vals:
                    if kind == "c":
                        seen.setdefault(s, set()).add(v)
    if not seen:
        return 0, {}
    return max(seen, key=lambda s: len(seen[s])), {s: len(v) for s, v in seen.items()}


def analyse(ps, slot, work_givers):
    giver = {}
    hits = []
    for p, k, nat, args in native_sites(ps):
        if slot >= len(args):
            continue
        for kind, v in args[slot]:
            if kind == "p":
                giver.setdefault(p["start"], set()).add(v)
            elif kind == "w":
                work_givers.add(v)
        hits.append((p, k, nat, args[slot]))
    for _ in range(4):
        for p in ps:
            L = p["lines"]
            for k, (addr, op, arg, nat) in enumerate(L):
                if op != "CALL":
                    continue
                t = arg.split()[-1]
                for idx in list(giver.get(t, ())):
                    a = args_before(L, k, idx + 2)
                    if len(a) < idx + 2:
                        continue
                    for kind, v in a[idx + 1]:
                        if kind == "p":
                            giver.setdefault(p["start"], set()).add(v)
                        elif kind == "w":
                            work_givers.add(v)
    for p in ps:
        L = p["lines"]
        for k, (addr, op, arg, nat) in enumerate(L):
            if op != "CALL":
                continue
            t = arg.split()[-1]
            for idx in giver.get(t, ()):
                a = args_before(L, k, idx + 2)
                if len(a) == idx + 2:
                    hits.append((p, k, "call %s arg %d" % (t, idx), a[idx + 1]))
    return hits, giver


def work_sets(ps, works):
    out = []
    for p in ps:
        L = p["lines"]
        for k, (addr, op, arg, nat) in enumerate(L):
            if op == "SYSREQ.N" and nat == "WorkSet":
                a = args_before(L, k, 2)
                if len(a) == 2:
                    for kind, w in a[0]:
                        if kind == "c" and w in works:
                            out.append((p, k, "work %d" % w, a[1]))
    return out


def flags_around(p, k):
    L = p["lines"]
    before = []
    after = []
    for j, (addr, op, arg, nat) in enumerate(L):
        if op == "SYSREQ.N" and nat in FLAGNAT and j and L[j - 1][1] in ("PUSH.P.C", "PUSH.C") and isint(L[j - 1][2]):
            (before if j < k else after).append((nat, int(L[j - 1][2])))
    return before, after


def scan(fam, want):
    files = []
    for d in F.DIS[fam]:
        for path in sorted(glob.glob(os.path.join(F.WORK, d, "*.txt"))):
            files.append((os.path.relpath(path, F.WORK), F.procs(path)))
    slot, stats = item_slot(files)
    work_givers = set()
    res = []
    per = []
    givers = {}
    for path, ps in files:
        hits, giver = analyse(ps, slot, work_givers)
        per.append((path, ps, hits))
        if giver:
            givers[path] = {k: sorted(v) for k, v in giver.items()}
    for path, ps, hits in per:
        hits = hits + work_sets(ps, work_givers)
        seen = set()
        for p, k, how, vals in hits:
            items = sorted(v for kind, v in vals if kind == "c" and v in want)
            if not items:
                continue
            key = (p["start"], p["lines"][k][0])
            if key in seen:
                continue
            seen.add(key)
            before, after = flags_around(p, k)
            sets_after = [f for n, f in after if n == "FlagSet"]
            gets_before = [f for n, f in before if n == "FlagGet"]
            guess = None
            for f in sets_after:
                if f in gets_before:
                    guess = f
                    break
            if guess is None and sets_after:
                guess = sets_after[0]
            res.append(dict(file=path, proc=p["start"], at=p["lines"][k][0], how=how, items=items,
                            flag_get_before=gets_before, flag_set_before=[f for n, f in before if n == "FlagSet"],
                            flag_set_after=sets_after, received_flag_guess=guess))
    return dict(family=fam, item_slot=slot, constants_per_native_slot=stats, works_carrying_item=sorted(work_givers),
                helper_item_params=givers, hits=res)


BALL_SCRIPTS = {
    "xy": ("Pokemon X (USA) (En,Ja,Fr,De,Es,It,Ko).3ds", "a/0/3/1", "romfs-q5/dis/X-g"),
    "oras": ("Pokemon Omega Ruby (USA) (En,Ja,Fr,De,Es,It,Ko) (Rev 2).3ds", "a/0/2/9", "romfs-q5/dis/OR-g"),
}
BALL_BASE = 7000


def item_balls(fam, want):
    if fam not in BALL_SCRIPTS:
        return dict(read=False, why="field items are not script-table driven in this family")
    from amx3ds import Garc, Script, lz11_decompress
    from ctr import Image
    rom, garc, dis = BALL_SCRIPTS[fam]
    index = table = flag_base = None
    for path in sorted(glob.glob(os.path.join(F.WORK, dis, "*.txt"))):
        rows = [l.split(":", 1)[1].split() for l in open(path) if ":" in l[:8]]
        for k, r in enumerate(rows):
            if r[:2] == ["ADD.P.C", str(-BALL_BASE)]:
                index = int(os.path.basename(path)[:-4])
                for q in rows[k:k + 12]:
                    if q[0] == "CONST.P.pri":
                        table = int(q[1])
                        break
                for q in rows:
                    if q[0] == "ADD.P.C" and isint(q[1]) and int(q[1]) >= 256:
                        flag_base = int(q[1])
        if index is not None:
            break
    if index is None or table is None or flag_base is None:
        return dict(read=False, why="field item handler not recognised")
    img = Image("/home/gyarados/AI/Games/Pokemon/Pokemon ROMs/Clean/" + rom)
    G = Garc(img.romfs.read(img.romfs.files()[garc]))
    img.f.close()
    raw = G.get(index)
    if raw[:1] == b"\x11" and raw[4:8] != b"\xe0\xf1\x0a\x0a":
        raw = lz11_decompress(raw)
    data = Script(raw).data()
    out = []
    n = 0
    w = table // 4
    while w + 2 < len(data):
        item, count, idx = data[w], data[w + 1], data[w + 2]
        if item in want:
            out.append(dict(script=BALL_BASE + n, item=item, count=count, flag=flag_base + idx))
        n += 1
        w += 3
    return dict(read=True, handler_global_script=index, table_offset=table, flag_base=flag_base, entries=n, hits=out)


def ball_places(fam, hits):
    want = {h["script"]: h for h in hits}
    out = []
    for d in F.DIS[fam]:
        for path in sorted(glob.glob(os.path.join(F.WORK, d, "*.txt"))):
            for line in open(path):
                if line.startswith("=="):
                    break
                if line.startswith("ent ") and " script=" in line:
                    sc = int(line.split(" script=")[1].split()[0])
                    if sc in want:
                        out.append(dict(zone=os.path.basename(path)[:-4], script=sc, flag=want[sc]["flag"], item=want[sc]["item"],
                                        entity=line.strip()))
    return out


def main():
    fam = sys.argv[1]
    want = {int(x) for x in sys.argv[2].split(",")}
    r = scan(fam, want)
    r["hits"] = [h for h in r["hits"] if not h["how"].startswith("work ") or int(h["how"].split()[1]) >= 32768]
    r["field_items"] = item_balls(fam, want)
    if r["field_items"].get("read"):
        r["field_items"]["placed"] = ball_places(fam, r["field_items"]["hits"])
    od = os.path.join(F.WORK, "romfs-q7", "scan")
    os.makedirs(od, exist_ok=True)
    json.dump(r, open(os.path.join(od, "itemgifts-%s.json" % fam), "w"), indent=1)
    print(fam, "item slot", r["item_slot"], r["constants_per_native_slot"], "works", r["works_carrying_item"], "hits", len(r["hits"]))
    for h in r["hits"]:
        print(("%s:%s@%s %s item %s | get %s | set-before %s | set-after %s | guess %s" % (
            h["file"], h["proc"], h["at"], h["how"], h["items"], h["flag_get_before"][-4:], h["flag_set_before"][-3:],
            h["flag_set_after"][:4], h["received_flag_guess"]))[:400])
    fi = r["field_items"]
    print(fam, "field items", {k: v for k, v in fi.items() if k not in ("hits", "placed")})
    for h in fi.get("placed", []):
        print("  zone %s script %d item %d flag %d | %s" % (h["zone"], h["script"], h["item"], h["flag"], h["entity"]))


if __name__ == "__main__":
    main()
