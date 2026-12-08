import re, sys, os, glob, json

FILES = ["johto_grass.asm", "kanto_grass.asm", "swarm_grass.asm", "johto_water.asm", "kanto_water.asm", "swarm_water.asm", "treemons.asm"]
GRASS_P = [30, 30, 20, 10, 5, 4, 1]
WATER_P = [60, 30, 10]
SLOT = re.compile(r"^(\s*)db\s+(-?\d+)\s*(?:percent\s*(?:\+\s*\d+)?)?\s*,\s*([A-Z][A-Z0-9_]*)\s*(?:,\s*(\d+))?(?:\s*,\s*\d+)*\s*(;.*)?$")
COND = re.compile(r"^\s*(IF|ELIF)\s+DEF\(_(\w+)\)")


def read(path):
    return open(path).read().split("\n")


def blocks(lines):
    out = []
    cur = None
    for i, ln in enumerate(lines):
        t = ln.split(";")[0].strip()
        m = re.match(r"def_(grass|water)_wildmons\s+(\w+)", t)
        if m:
            cur = dict(kind=m.group(1), name=m.group(2), start=i, end=None)
            out.append(cur)
            continue
        m = re.match(r"^(TreeMonSet_\w+):", t)
        if m:
            cur = dict(kind="tree", name=m.group(1), start=i, end=None)
            out.append(cur)
            continue
        if cur and t.startswith("end_") and t.endswith("_wildmons"):
            cur["end"] = i
            cur = None
    for k, b in enumerate(out):
        if b["end"] is None:
            b["end"] = out[k + 1]["start"] if k + 1 < len(out) else len(lines)
    return out


def slots(lines, b, ver):
    st = []
    res = []
    for i in range(b["start"] + 1, b["end"]):
        t = lines[i].split(";")[0].strip()
        m = COND.match(lines[i])
        if m:
            if m.group(1) == "IF":
                st.append([m.group(2) == ver, m.group(2) == ver])
            else:
                st[-1][0] = m.group(2) == ver and not st[-1][1]
                st[-1][1] = st[-1][1] or st[-1][0]
            continue
        if t == "ELSE":
            st[-1][0] = not st[-1][1]
            continue
        if t == "ENDC":
            st.pop()
            continue
        if not all(s[0] for s in st):
            continue
        if b["kind"] == "tree" and t == "db -1":
            res.append(None)
            continue
        m = SLOT.match(lines[i])
        if not m or "percent" in t:
            continue
        own = any(True for s in st) and len(st) > 0
        res.append(dict(line=i, a=int(m.group(2)), sp=m.group(3), c=m.group(4), indent=m.group(1), cond=own))
    return res


def periods(b, sl):
    if b["kind"] == "grass":
        assert len(sl) == 21, (b["name"], len(sl))
        return [("morn", sl[0:7], GRASS_P), ("day", sl[7:14], GRASS_P), ("nite", sl[14:21], GRASS_P)]
    if b["kind"] == "water":
        assert len(sl) == 3, (b["name"], len(sl))
        return [("any", sl, WATER_P)]
    out = []
    cur = []
    for s in sl:
        if s is None:
            out.append(cur)
            cur = []
        else:
            cur.append(s)
    names = ["common", "rare"]
    return [(names[k] if k < 2 else str(k), p, [s["a"] for s in p]) for k, p in enumerate(out)]


def wild_set(root, ver):
    s = set()
    for f in FILES:
        p = os.path.join(root, "data/wild", f)
        if not os.path.exists(p):
            continue
        L = read(p)
        for b in blocks(L):
            for x in slots(L, b, ver):
                if x:
                    s.add(x["sp"])
    return s


def contest_set(root):
    p = os.path.join(root, "data/wild/bug_contest_mons.asm")
    out = set()
    if os.path.exists(p):
        for ln in read(p):
            m = SLOT.match(ln)
            if m and int(m.group(2)) > 0:
                out.add(m.group(3))
    return out


def level_of(kind, s):
    return s["a"] if kind != "tree" else s["c"]


def choose(per, src, sp, used, protect):
    names = [s["sp"] for s in per[1]]
    prob = per[2]
    def spare(i):
        return names.count(names[i]) >= 2 and i not in used and names[i] not in protect
    want = [i for i, s in enumerate(src[1]) if s["sp"] == sp]
    for i in want:
        if i < len(names) and spare(i):
            return i, True
    cand = [i for i in range(len(names)) if spare(i)]
    if cand:
        return max(cand, key=lambda i: (prob[i], -i)), True
    for i in want:
        if i < len(names) and i not in used and names[i] not in protect:
            return i, False
    cand = [i for i in range(len(names)) if i not in used and names[i] not in protect]
    if cand:
        return max(cand, key=lambda i: (prob[i], -i)), False
    return None, False


def render(kind, old, sp, src):
    if kind == "tree":
        return "%sdb %2d, %-10s %s" % (old["indent"], old["a"], sp + ",", src["c"])
    return "%sdb %d, %s" % (old["indent"], src["a"], sp)


def plan(dst_root, dst_ver, srcs, need, protect):
    edits = {}
    report = []
    for f in FILES:
        dp = os.path.join(dst_root, "data/wild", f)
        if not os.path.exists(dp):
            continue
        DL = read(dp)
        dblocks = {(b["kind"], b["name"]): b for b in blocks(DL)}
        for sroot, sver in srcs:
            sp_ = os.path.join(sroot, "data/wild", f)
            if not os.path.exists(sp_):
                continue
            SL = read(sp_)
            for sb in blocks(SL):
                key = (sb["kind"], sb["name"])
                if key not in dblocks:
                    sx = [x for x in slots(SL, sb, sver) if x]
                    miss = sorted({x["sp"] for x in sx} & need)
                    if miss:
                        report.append(dict(file=f, map=sb["name"], period="-", species=miss, note="map has no table in this game"))
                    continue
                db = dblocks[key]
                dsl = slots(DL, db, dst_ver)
                ssl = slots(SL, sb, sver)
                dp_ = periods(db, dsl)
                sp_list = periods(sb, ssl)
                for k, sper in enumerate(sp_list):
                    if k >= len(dp_):
                        continue
                    dper = dp_[k]
                    used = {i for i, s in enumerate(dper[1]) if s["line"] in edits}
                    have = {edits[s["line"]][1] if s["line"] in edits else s["sp"] for s in dper[1]}
                    for sp in sorted({s["sp"] for s in sper[1]} & need - have):
                        i, clean = choose(dper, sper, sp, used, protect)
                        src = next(s for s in sper[1] if s["sp"] == sp)
                        if i is None:
                            report.append(dict(file=f, map=sb["name"], period=dper[0], species=[sp], note="no free slot"))
                            continue
                        old = dper[1][i]
                        edits[old["line"]] = (old, sp, src, f, db["kind"])
                        used.add(i)
                        have.add(sp)
                        report.append(dict(file=f, map=sb["name"], period=dper[0], species=[sp], slot=i, lvl=level_of(db["kind"], src), replaced=old["sp"], from_ver=sver, spare=clean))
    return edits, report


def apply(dst_root, dst_ver, out_root, edits, wrap_ver):
    byfile = {}
    for ln, e in edits.items():
        byfile.setdefault(e[3], []).append((ln, e))
    for f, es in byfile.items():
        L = read(os.path.join(dst_root, "data/wild", f))
        for ln, (old, sp, src, _, kind) in sorted(es, reverse=True):
            new = render(kind, old, sp, src)
            if wrap_ver and not old["cond"]:
                ind = old["indent"]
                other = "SILVER" if wrap_ver == "GOLD" else "GOLD"
                L[ln:ln + 1] = [ind + "IF DEF(_%s)" % wrap_ver, new, ind + "ELSE", L[ln], ind + "ENDC"]
            else:
                L[ln] = new
        os.makedirs(os.path.join(out_root, "data/wild"), exist_ok=True)
        open(os.path.join(out_root, "data/wild", f), "w").write("\n".join(L))


def main():
    mode, a, b, out = sys.argv[1:5]
    if mode == "gs":
        g = a
        gs = wild_set(g, "GOLD")
        ss = wild_set(g, "SILVER")
        allrep = {}
        cur = g
        for ver, other in (("GOLD", "SILVER"), ("SILVER", "GOLD")):
            mine = wild_set(g, ver)
            theirs = wild_set(g, other)
            need = theirs - mine - contest_set(g)
            protect = mine - theirs
            edits, rep = plan(cur, ver, [(g, other)], need, protect)
            apply(cur, ver, out, edits, ver)
            for f in FILES:
                if os.path.exists(os.path.join(out, "data/wild", f)):
                    pass
            cur = out_merge(g, out)
            allrep[ver] = dict(need=sorted(need), report=rep)
        print(json.dumps(allrep, indent=1))
    else:
        g, c = a, b
        cs = wild_set(c, "CRYSTAL")
        gs = wild_set(g, "GOLD")
        ss = wild_set(g, "SILVER")
        need = (gs | ss) - cs - contest_set(c)
        edits, rep = plan(c, "CRYSTAL", [(g, "GOLD"), (g, "SILVER")], need, set())
        apply(c, "CRYSTAL", out, edits, None)
        print(json.dumps(dict(CRYSTAL=dict(need=sorted(need), report=rep)), indent=1))


def out_merge(base, out):
    m = out + ".merged"
    os.makedirs(os.path.join(m, "data/wild"), exist_ok=True)
    for f in FILES:
        o = os.path.join(out, "data/wild", f)
        s = o if os.path.exists(o) else os.path.join(base, "data/wild", f)
        if os.path.exists(s):
            open(os.path.join(m, "data/wild", f), "w").write(open(s).read())
    return m


if __name__ == "__main__":
    main()
