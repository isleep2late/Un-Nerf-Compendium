#!/usr/bin/env python3
# UNTESTED DRAFT (2026-12-02, lane E3 quant7; lane Z1: LIVE default + FACILITYHACKMONS-POOL, growing code.ips, exheaders): add-on layers for the Gen 6 hacks.
# Files the hack replaces live under romfs_hackfile/ (patch the hack's file), the rest under romfs_ext/ (retail file).
# Reads the source builds made by post67.py (out-post/builds/<combo>), derives one add-on per block that
# applies on top of the base build (out-q7/azahar-mods/all), proves each add-on, three mixed pairs and the
# full set against the source builds (SHA-1 of every resulting file), and writes addons.json per game.
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hacks67 as HK  # noqa: E402  (registers the hack keys, hack RomFS readers)
P = HK.P

caps67 = P.caps67
bps = P.bps
POST = HK.E3
OUT = os.path.join(POST, "out-hack")
BUILDS = os.path.join(OUT, "builds")
BUILDS_POOL = os.path.join(OUT, "builds-pool")
sys.path.insert(0, os.path.join(os.path.dirname(POST), "z1"))
import livez1 as Z1  # noqa: E402
EXH_TARGETS = ("exheader.bin", "luma/exheader.bin")
ADDONS = os.path.join(OUT, "addons")
SHORT = {"L": "LEVEL255", "E": "EVTOTAL", "R": "REMATCH", "F": "FACILITY255", "H": "FACILITYHACKMONS"}
COMBOS = ["base", "L", "E", "H", "LF", "LE", "EH", "LEFH", "pool:H", "pool:EH", "pool:LEFH"]
# add-on name -> (build without it, build with it, requires, conflicts, block, livegen)
ADDON_DEF = {
    "LEVEL255": ("base", "L", [], [], "LEVEL255", "n/a"),
    "EVTOTAL": ("base", "E", [], [], "EVTOTAL", "n/a"),
    "FACILITY255": ("L", "LF", ["LEVEL255"], [], "FACILITY255", "n/a"),
    "FACILITYHACKMONS": ("base", "H", [], ["FACILITYHACKMONS-POOL"], "FACILITYHACKMONS", "LIVE"),
    "FACILITYHACKMONS-POOL": ("base", "pool:H", [], ["FACILITYHACKMONS"], "FACILITYHACKMONS", "POOL"),
}
# proofs: combo build <- base + these add-ons (both orders are checked)
PROOFS = {
    "L": ["LEVEL255"], "E": ["EVTOTAL"], "H": ["FACILITYHACKMONS"],
    "LF": ["LEVEL255", "FACILITY255"], "LE": ["LEVEL255", "EVTOTAL"], "EH": ["EVTOTAL", "FACILITYHACKMONS"],
    "LEFH": ["LEVEL255", "EVTOTAL", "FACILITY255", "FACILITYHACKMONS"],
    "pool:H": ["FACILITYHACKMONS-POOL"], "pool:EH": ["EVTOTAL", "FACILITYHACKMONS-POOL"],
    "pool:LEFH": ["LEVEL255", "EVTOTAL", "FACILITY255", "FACILITYHACKMONS-POOL"],
}


def combo_dir(c):
    return os.path.join(BUILDS_POOL, c[5:]) if c.startswith("pool:") else os.path.join(BUILDS, c)


GAME_KEY = {"X": "x", "Y": "y", "OR": "omegaruby", "AS": "alphasapphire", "S": "sun", "M": "moon", "US": "ultrasun", "UM": "ultramoon"}


def sha1(b):
    return hashlib.sha1(b).hexdigest()


class States:
    def __init__(self, ctx, key):
        self.ctx = ctx
        self.key = key
        self.src = {}

    def source(self, target):
        if target not in self.src:
            if target == "code.bin":
                self.src[target] = self.ctx.source_code(self.key)
            elif target in EXH_TARGETS:
                self.src[target] = open(os.path.join(Z1.EXH_DIR, P.GAME_OF.get(self.key, self.key) + ".exh"), "rb").read()
            elif target.endswith(".cro"):
                p, _ = self.ctx.romfs_file(self.key, target)
                self.src[target] = open(p, "rb").read()
            else:
                self.src[target] = P.ROM.read(self.key, target)[0]
        return self.src[target]

    def tree_files(self, tree):
        out = {}
        for root, _, files in os.walk(tree):
            for f in files:
                rel = os.path.relpath(os.path.join(root, f), tree)
                if rel == "exefs/code.ips":
                    out["code.bin"] = rel
                elif rel in EXH_TARGETS:
                    out[rel] = rel
                elif rel.startswith(("romfs_ext/", "romfs_hackfile/")) and (rel.endswith(".bps") or rel.endswith(".ips")):
                    out[rel.split("/", 1)[1][:-4]] = rel
        return out

    def state(self, tree, target):
        rel = self.tree_files(tree).get(target)
        s = self.source(target)
        if rel is None:
            return s
        if target in EXH_TARGETS:
            return open(os.path.join(tree, rel), "rb").read()
        return P.apply_patch(s, os.path.join(tree, rel))


HACKFILES = {}


def addon_rel(target, kind, key=None):
    if target in EXH_TARGETS:
        return target
    if target == "code.bin":
        return "exefs/code.ips"
    return ("romfs_hackfile/" if target in HACKFILES.get(key, ()) else "romfs_ext/") + target + "." + kind


def main():
    man = json.load(open(os.path.join(caps67.Q7, "manifest.json")))
    recs = [r for r in man["built"] if r["variant"] == caps67.Q7_VARIANT and r["key"] in HK.HACK6]
    ctx = HK.Ctx()
    for c in COMBOS:
        hm = json.load(open(os.path.join(combo_dir(c), "hack-manifest.json")))
        for b in hm["built"]:
            HACKFILES.setdefault(b["key"], set()).update(b["hack_replaces"])
    results = []
    failures = 0
    index = []
    for rec in recs:
        key, label, tid = rec["key"], rec["label"], rec["titleId"]
        game = P.GAME_OF.get(key, key)
        trees = {c: os.path.join(combo_dir(c), label, tid) for c in COMBOS}
        lives = {}
        for c in COMBOS:
            for b in json.load(open(os.path.join(combo_dir(c), "hack-manifest.json")))["built"]:
                if b["key"] == key and b.get("live"):
                    lives[c] = b["live"]
        have = {c: os.path.isdir(t) for c, t in trees.items()}
        st = States(ctx, key)
        targets = set()
        for c, t in trees.items():
            if have[c]:
                targets |= set(st.tree_files(t))
        state = {}
        for c, t in trees.items():
            if have[c]:
                state[c] = {tg: st.state(t, tg) for tg in targets}
        base_lines = sorted("%s  %s" % (sha1(open(os.path.join(trees["base"], r), "rb").read()), r)
                            for r in st.tree_files(trees["base"]).values())
        base_sha1 = sha1(("\n".join(base_lines) + "\n").encode())
        addons = {}
        entries = []
        owners = {}
        for name, (frm, to, req, conf, block, livegen) in ADDON_DEF.items():
            if not (have.get(frm) and have.get(to)):
                continue
            files = {}
            for tg in sorted(targets):
                a, b = state[frm][tg], state[to][tg]
                if a == b:
                    continue
                if tg in EXH_TARGETS:
                    patch = b
                    kind = "full"
                elif tg == "code.bin" and len(a) != len(b):
                    L_ = Z1.layout(st.source("exheader.bin"), len(st.source("code.bin")))
                    patch = Z1.ips_make_live(caps67, a, b, (Z1.foff(L_, int(lives[to]["params"], 16)), Z1.PARAMS_LEN))
                    kind = "ips"
                elif tg == "code.bin" or tg.endswith(".cro"):
                    patch = caps67.ips_make(a, b)
                    kind = "ips"
                else:
                    patch = bps.make(a, b, [(0, len(b), None, b)])
                    kind = "bps"
                    owners.setdefault(tg, set()).add(block)
                files[addon_rel(tg, kind, key)] = patch
            if not files:
                continue
            folder = os.path.join(ADDONS, label, name, tid)
            for rel, data in files.items():
                p = os.path.join(folder, rel)
                os.makedirs(os.path.dirname(p), exist_ok=True)
                open(p, "wb").write(data)
            addons[name] = files
            entries.append(dict(block=name, folder="%s/%s/%s" % (label, name, tid),
                                files=[dict(path=rel, sha1=sha1(d), size=len(d)) for rel, d in sorted(files.items())],
                                sha1=sha1(("\n".join("%s  %s" % (sha1(d), rel) for rel, d in sorted(files.items())) + "\n").encode()),
                                requires=req, conflicts=conf, from_build=frm, to_build=to, livegen=livegen,
                                live=({k_: lives[to][k_] for k_ in ("region", "region_size", "rng", "rng_kind", "extra_app_memory_bytes", "exheader")}
                                      if livegen == "LIVE" and to in lives else None)))
        shared = {tg: sorted(b) for tg, b in owners.items() if len(b) > 1}
        proofs = []
        for combo, names in PROOFS.items():
            if not have.get(combo) or not all(n in addons for n in names):
                continue
            for order in (names, list(reversed(names))):
                cur = dict(state["base"])
                err = None
                for n in order:
                    for rel, patch in addons[n].items():
                        tg = rel if rel in EXH_TARGETS else ("code.bin" if rel == "exefs/code.ips" else rel.split("/", 1)[1][:-4])
                        try:
                            if rel in EXH_TARGETS:
                                cur[tg] = patch
                            else:
                                cur[tg] = caps67.ips_apply(cur[tg], patch) if rel.endswith(".ips") else bps.apply(cur[tg], patch)
                        except Exception as e:
                            err = "%s %s: %s" % (n, rel, e)
                bad = [tg for tg in targets if err is None and cur[tg] != state[combo][tg]]
                ok = err is None and not bad
                failures += 0 if ok else 1
                proofs.append(dict(build=combo, addons=order, ok=ok, error=err, mismatched=bad,
                                   sha1=sha1(b"".join(sha1(cur[tg]).encode() for tg in sorted(targets)))))
        doc = dict(game=P.NAMES[game], hack=key, revision=label, title_id=tid, status="UNTESTED DRAFT",
                   hack_replaces=sorted(HACKFILES.get(key, ())),
                   hackfile_rule="romfs_hackfile/<path>: apply to the hack's own file and install the result as a full file in the hack's romfs/ (Azahar's romfs_ext patches the retail file and would refuse these); romfs_ext/<path>: the retail file, as Azahar applies it",
                   base_build="out-q7/azahar-mods/all/%s/%s" % (label, tid), base_build_sha1=base_sha1,
                   base_build_sha1_rule="sha1 of the sorted lines '<sha1>  <path>' of the base build folder's files",
                   apply_rule="each add-on patches the files of the base build (after the base build's own patch is applied to the clean file): .ips patches commute (disjoint records, or identical bytes); a .bps patch needs the file exactly as the base build leaves it, so two add-ons with a .bps for the same file conflict; exheader.bin (Azahar mods folder) and luma/exheader.bin (Luma3DS: luma/titles/<title id>/exheader.bin) are whole files (the retail base game's exheader with the LIVE changes: the hack's code has the retail segment layout)",
                   sets_mode="LIVE", default="LIVE (on-the-fly sets); FACILITYHACKMONS-POOL is the baked-pool variant",
                   addons=entries, shared_bps_files=shared, proofs=proofs)
        d = os.path.join(ADDONS, label)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "addons.json"), "w") as f:
            json.dump(doc, f, indent=1)
        index.append(dict(game=P.NAMES[game], revision=label, addons_json="%s/addons.json" % label,
                          addons=[e["block"] for e in entries], proofs_ok=all(p["ok"] for p in proofs), proofs=len(proofs)))
        print("%-5s %-5s addons %-70s proofs %d ok %s" % (key, label, ",".join(addons), len(proofs), all(p["ok"] for p in proofs)))
    with open(os.path.join(ADDONS, "index.json"), "w") as f:
        json.dump(index, f, indent=1)
    print("failures", failures)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
