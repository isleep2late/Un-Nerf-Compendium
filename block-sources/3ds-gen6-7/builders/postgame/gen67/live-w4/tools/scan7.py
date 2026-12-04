#!/usr/bin/env python3
# Lane E1 analysis: every trainer battle call in the Gen 7 global scripts (a/0/9/2), with the talk-script
# dispatch values (CASETBL cases) that reach it. Read-only; prints JSON.
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import read
sys.path.insert(0, "/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen67/tools-q7")
from amx3ds import Garc, Prog, Script, lz11_decompress
CORE = 0xFD1CF919
MAGIC = b"\xe0\xf1\x0a\x0a"
PROC, CALL, CASETBL, PUSHC = 0x2E, 0x31, 0x82, 0xBC


def load(raw):
    if raw[:1] == b"\x11" and raw[4:8] != MAGIC:
        raw = lz11_decompress(raw)
    return Script(raw) if raw[4:8] == MAGIC else None


def analyse(S):
    P = Prog(S.code())
    ins = P.ins
    nat = S.natives()
    procs, cur = {}, None
    owner = []
    for x in ins:
        if x.op == PROC:
            cur = x
            procs[x] = []
        owner.append(cur)
        if cur is not None:
            procs[cur].append(x)
    core = {p for p, b in procs.items() if any(y.op == 0x87 and nat[y.args[0]] == CORE for y in b)}
    W = set(core)
    for _ in range(4):
        for p, b in procs.items():
            if len(b) < 40 and any(y.op == CALL and y.ref in W for y in b):
                W.add(p)
    sites = []
    for k, x in enumerate(ins):
        if x.op == CALL and x.ref in W and x.ref not in core and k >= 2 and ins[k - 1].op == PUSHC:
            n = ins[k - 1].args[0] // 4
            args = []
            j = k - 2
            while j >= 0 and len(args) < n and ins[j].op == PUSHC:
                args.append(ins[j].args[0])
                j -= 1
            sites.append(dict(k=k, pos=x.pos, wrapper=x.ref.pos, args=args, proc=owner[k].pos if owner[k] else None))
    # case reachability: case value -> procs called (transitively) from its block
    calls = {p: {y.ref for y in b if y.op == CALL and y.ref in procs} for p, b in procs.items()}
    reach_cache = {}
    def reach(p):
        if p in reach_cache:
            return reach_cache[p]
        seen, st = set(), [p]
        while st:
            q = st.pop()
            if q in seen:
                continue
            seen.add(q)
            st += list(calls.get(q, ()))
        reach_cache[p] = seen
        return seen
    idx = {id(x): k for k, x in enumerate(ins)}
    cases = {}
    for x in ins:
        if x.op == CASETBL and x.crefs and any(v == -1 for v, _ in x.crefs):
            for v, t in x.crefs:
                if v < 1000:
                    continue
                k = idx[id(t)]
                got = set()
                for y in ins[k:k + 12]:
                    if y.op == CALL and y.ref in procs:
                        got |= reach(y.ref)
                    if y.op == 0x33:
                        break
                cases[v] = got
    for s in sites:
        p = next(q for q in procs if q.pos == s["proc"]) if s["proc"] is not None else None
        s["cases"] = sorted(v for v, g in cases.items() if p in g)
        del s["k"]
    return sites


ZPATH = {"S": "a/0/8/2", "US": "a/0/8/2", "M": "a/0/8/3", "UM": "a/0/8/3"}


def scripts(key, zones):
    G = Garc(read(key, "a/0/9/2"))
    for i in range(G.count()):
        S = load(G.get(i))
        if S is not None:
            yield ("g", i, None), S
    if not zones:
        return
    from designs7 import zs_unpack
    Z = Garc(read(key, ZPATH[key]))
    for i in range(7, Z.count(), 11):
        raw = Z.get(i)
        d = lz11_decompress(raw) if raw[:1] == b"\x11" else raw
        if d[:2] != b"ZS":
            continue
        _, files = zs_unpack(d)
        for k, f in enumerate(files):
            if len(f) >= 0x38 and f[4:8] == MAGIC:
                yield ("z", i, k), Script(f)


def main():
    key = sys.argv[1]
    lo, hi = int(sys.argv[2]), int(sys.argv[3])
    zones = len(sys.argv) > 4
    out = {}
    for loc, S in scripts(key, zones):
        try:
            sites = analyse(S)
        except Exception as e:
            print("skip", loc, e, file=sys.stderr)
            continue
        for s in sites:
            if s["args"] and lo <= s["args"][0] < hi:
                out.setdefault(s["args"][0], []).append(dict(where=list(loc), **s))
    json.dump(out, sys.stdout, indent=0)


if __name__ == "__main__":
    main()
