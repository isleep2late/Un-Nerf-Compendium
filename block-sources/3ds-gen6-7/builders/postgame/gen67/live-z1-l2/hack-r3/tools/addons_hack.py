#!/usr/bin/env python3
# UNTESTED DRAFT (2026-12-03, lane R3-rom-g67hacks quant14: all ten hacks, REMATCH (+POOL, +LEVEL255 instead layers), Gen 7 GARC BPS
# by entry, v1.0 alternates for Supernova Sun / Penumbra Moon; lane E3 quant7; lane Z1: LIVE default + FACILITYHACKMONS-POOL, growing code.ips, exheaders): add-on layers for the Gens 6-7 hacks.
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
R7 = HK.R7
BUILDS_MIX = os.path.join(OUT, "builds-mix")
BUILDS_V10 = os.path.join(OUT, "builds-v10")
V10_KEYS = sorted(HK.UPDATE_OF)
V10_DIR = "romfs_ext-for-v1.0"
EXH_TARGETS = ("exheader.bin", "luma/exheader.bin")
ADDONS = os.path.join(OUT, "addons")
SHORT = {"L": "LEVEL255", "E": "EVTOTAL", "R": "REMATCH", "F": "FACILITY255", "H": "FACILITYHACKMONS"}
COMBOS = ["base", "L", "E", "R", "H", "LF", "LR", "LE", "EH", "RH", "LEFH", "LERFH",
          "pool:R", "pool:H", "pool:LR", "pool:RH", "pool:EH", "pool:LEFH", "pool:LERFH", "mix:RHp", "mix:RpH"]
V10_COMBOS = ["base", "L", "R", "LR", "pool:R", "pool:LR"]
# add-on name -> (build without it, build with it, requires, conflicts, block, livegen)
ADDON_DEF = {
    "LEVEL255": ("base", "L", [], [], "LEVEL255", "n/a"),
    "EVTOTAL": ("base", "E", [], [], "EVTOTAL", "n/a"),
    "FACILITY255": ("L", "LF", ["LEVEL255"], [], "FACILITY255", "n/a"),
    "FACILITYHACKMONS": ("base", "H", [], ["FACILITYHACKMONS-POOL"], "FACILITYHACKMONS", "LIVE"),
    "FACILITYHACKMONS-POOL": ("base", "pool:H", [], ["FACILITYHACKMONS"], "FACILITYHACKMONS", "POOL"),
    "REMATCH": ("base", "R", [], ["REMATCH+LEVEL255", "REMATCH-POOL", "REMATCH+LEVEL255-POOL"], "REMATCH", "LIVE"),
    "REMATCH+LEVEL255": ("L", "LR", ["LEVEL255"], ["REMATCH", "REMATCH-POOL", "REMATCH+LEVEL255-POOL"], "REMATCH", "LIVE"),
    "REMATCH-POOL": ("base", "pool:R", [], ["REMATCH", "REMATCH+LEVEL255", "REMATCH+LEVEL255-POOL"], "REMATCH", "POOL"),
    "REMATCH+LEVEL255-POOL": ("L", "pool:LR", ["LEVEL255"], ["REMATCH", "REMATCH+LEVEL255", "REMATCH-POOL"], "REMATCH", "POOL"),
}
# proofs: combo build <- base + these add-ons (both orders are checked)
PROOFS = {
    "L": ["LEVEL255"], "E": ["EVTOTAL"], "H": ["FACILITYHACKMONS"],
    "LF": ["LEVEL255", "FACILITY255"], "LE": ["LEVEL255", "EVTOTAL"], "EH": ["EVTOTAL", "FACILITYHACKMONS"],
    "LEFH": ["LEVEL255", "EVTOTAL", "FACILITY255", "FACILITYHACKMONS"],
    "pool:H": ["FACILITYHACKMONS-POOL"], "pool:EH": ["EVTOTAL", "FACILITYHACKMONS-POOL"],
    "pool:LEFH": ["LEVEL255", "EVTOTAL", "FACILITY255", "FACILITYHACKMONS-POOL"],
    "R": ["REMATCH"], "LR": ["LEVEL255", "REMATCH+LEVEL255"], "RH": ["REMATCH", "FACILITYHACKMONS"],
    "LERFH": ["LEVEL255", "EVTOTAL", "REMATCH+LEVEL255", "FACILITY255", "FACILITYHACKMONS"],
    "pool:R": ["REMATCH-POOL"], "pool:LR": ["LEVEL255", "REMATCH+LEVEL255-POOL"], "pool:RH": ["REMATCH-POOL", "FACILITYHACKMONS-POOL"],
    "pool:LERFH": ["LEVEL255", "EVTOTAL", "REMATCH+LEVEL255-POOL", "FACILITY255", "FACILITYHACKMONS-POOL"],
    "mix:RHp": ["REMATCH", "FACILITYHACKMONS-POOL"], "mix:RpH": ["REMATCH-POOL", "FACILITYHACKMONS"],
}
V10_PROOFS = {"R": ["REMATCH"], "LR": ["LEVEL255", "REMATCH+LEVEL255"], "pool:R": ["REMATCH-POOL"],
              "pool:LR": ["LEVEL255", "REMATCH+LEVEL255-POOL"]}


def combo_dir(c, v10=False):
    if v10:
        return os.path.join(BUILDS_V10, c.replace(":", "-"))
    if c.startswith("pool:"):
        return os.path.join(BUILDS_POOL, c[5:])
    if c.startswith("mix:"):
        return os.path.join(BUILDS_MIX, c[4:])
    return os.path.join(BUILDS, c)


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


def make_patch(st, key, tg, a, b, live_to):
    if tg in EXH_TARGETS:
        return b, "full"
    if tg == "code.bin" and len(a) != len(b):
        L_ = Z1.layout(st.source("exheader.bin"), len(st.source("code.bin")))
        return Z1.ips_make_live(caps67, a, b, (Z1.foff(L_, int(live_to["params"], 16)), Z1.PARAMS_LEN)), "ips"
    if tg == "code.bin" or tg.endswith(".cro"):
        return caps67.ips_make(a, b), "ips"
    if P.FAMILY[key] == "B" and a[:4] == b"CRAG" and b[:4] == b"CRAG":
        return R7.garc_bps(a, b), "bps"
    return bps.make(a, b, [(0, len(b), None, b)]), "bps"


def rel_target(rel):
    if rel in EXH_TARGETS:
        return rel
    if rel == "exefs/code.ips":
        return "code.bin"
    return rel.split("/", 1)[1][:-4]


def apply_files(cur, files):
    for rel, patch in files.items():
        tg = rel_target(rel)
        if rel in EXH_TARGETS:
            cur[tg] = patch
        else:
            cur[tg] = caps67.ips_apply(cur[tg], patch) if rel.endswith(".ips") else bps.apply(cur[tg], patch)


def load_states(st, trees, have):
    targets = set()
    for c, t in trees.items():
        if have[c]:
            targets |= set(st.tree_files(t))
    return targets, {c: {tg: st.state(t, tg) for tg in targets} for c, t in trees.items() if have[c]}


def lives_of(key, combos, v10=False):
    lives = {}
    for c in combos:
        mp = os.path.join(combo_dir(c, v10), "hack-manifest.json")
        if os.path.exists(mp):
            for b in json.load(open(mp))["built"]:
                if b["key"] == key and b.get("live"):
                    lives[c] = b["live"]
    return lives


def derive(st, key, targets, state, have, lives, names):
    out, owners = {}, {}
    for name in names:
        frm, to, req, conf, block, livegen = ADDON_DEF[name]
        if not (have.get(frm) and have.get(to)):
            continue
        files = {}
        for tg in sorted(targets):
            a, b = state[frm][tg], state[to][tg]
            if a == b:
                continue
            patch, kind = make_patch(st, key, tg, a, b, lives.get(to))
            if kind == "bps":
                owners.setdefault(tg, set()).add(block)
            files[addon_rel(tg, kind, key)] = patch
        if files:
            out[name] = files
    return out, owners


def prove(base_state, targets, combo_state, addons, names_by_combo, have, extra=None):
    proofs, failures = [], 0
    for combo, names in names_by_combo.items():
        if not have.get(combo) or not all(n in addons for n in names):
            continue
        for order in (names, list(reversed(names))):
            cur = dict(base_state)
            err = None
            for n in order:
                try:
                    apply_files(cur, addons[n] if extra is None else extra(n))
                except Exception as e:
                    err = "%s: %s" % (n, e)
            bad = [tg for tg in targets if err is None and cur[tg] != combo_state[combo][tg]]
            ok = err is None and not bad
            failures += 0 if ok else 1
            proofs.append(dict(build=combo, addons=order, ok=ok, error=err, mismatched=bad,
                               sha1=sha1(b"".join(sha1(cur[tg]).encode() for tg in sorted(targets)))))
    return proofs, failures


def main():
    recs = HK.hack_records()
    ctx = HK.Ctx()
    for c in COMBOS:
        for b in json.load(open(os.path.join(combo_dir(c), "hack-manifest.json")))["built"]:
            HACKFILES.setdefault(b["key"], set()).update(b["hack_replaces"])
    for c in V10_COMBOS:
        mp = os.path.join(combo_dir(c, True), "hack-manifest.json")
        if os.path.exists(mp):
            for b in json.load(open(mp))["built"]:
                HACKFILES.setdefault(b["key"], set()).update(b["hack_replaces"])
    failures = 0
    index = []
    for rec in recs:
        key, label, tid = rec["key"], rec["label"], rec["titleId"]
        game = P.GAME_OF.get(key, key)
        trees = {c: os.path.join(combo_dir(c), label, tid) for c in COMBOS}
        have = {c: os.path.isdir(t) for c, t in trees.items()}
        lives = lives_of(key, COMBOS)
        HK.HACK_V10 = False
        st = States(ctx, key)
        targets, state = load_states(st, trees, have)
        base_lines = sorted("%s  %s" % (sha1(open(os.path.join(trees["base"], r), "rb").read()), r)
                            for r in st.tree_files(trees["base"]).values())
        base_sha1 = sha1(("\n".join(base_lines) + "\n").encode())
        addons, owners = derive(st, key, targets, state, have, lives, list(ADDON_DEF))
        proofs, f = prove(state["base"], targets, state, addons, PROOFS, have)
        failures += f
        v10_files, v10_proofs, v10_note = {}, [], None
        if key in V10_KEYS:
            trees10 = {c: os.path.join(combo_dir(c, True), label, tid) for c in V10_COMBOS}
            have10 = {c: os.path.isdir(t) for c, t in trees10.items()}
            HK.HACK_V10 = True
            st10 = States(ctx, key)
            t10, state10 = load_states(st10, trees10, have10)
            vs = sorted(tg for tg in t10 | targets if tg not in EXH_TARGETS and tg != "code.bin" and not tg.endswith(".cro")
                        and tg not in HACKFILES.get(key, ()) and st10.source(tg) != st.source(tg))
            HK.HACK_V10 = False
            rm = [n for n in ADDON_DEF if ADDON_DEF[n][4] == "REMATCH"]
            a10, _ = derive(st10, key, t10, state10, have10, lives_of(key, V10_COMBOS, True), rm + ["LEVEL255"])
            for n in rm:
                if n not in a10 or n not in addons:
                    failures += 1
                    v10_proofs.append(dict(build="v1.0 " + n, ok=False, error="add-on missing in one version"))
                    continue
                v10_files[n] = {}
                for rel, patch in a10[n].items():
                    tg = rel_target(rel)
                    if tg in vs:
                        v10_files[n]["%s/%s" % (V10_DIR, rel.split("/", 1)[1])] = patch
                    elif addons[n].get(rel) != patch:
                        failures += 1
                        v10_proofs.append(dict(build="v1.0 " + n, ok=False, error="%s differs between v1.0 and v1.2 and is not version-specific" % rel))
                for rel in addons[n]:
                    if rel_target(rel) not in vs and rel not in a10[n]:
                        failures += 1
                        v10_proofs.append(dict(build="v1.0 " + n, ok=False, error="%s only in the v1.2 add-on" % rel))

            def extra(n):
                fs = {rel: p for rel, p in addons[n].items() if rel_target(rel) not in vs}
                fs.update({"romfs_ext/" + rel.split("/", 1)[1]: p for rel, p in v10_files.get(n, {}).items()})
                return fs
            p10, f = prove(state10["base"], t10, state10, addons, V10_PROOFS, have10, extra)
            failures += f
            v10_proofs += [dict(x, build="v1.0 " + x["build"]) for x in p10]
            v10_note = ("v1.0 alternates: the update (v1.2) changes %s; the q7 base folder carries the v1.2 patch in romfs_ext/ and the "
                        "v1.0 one in %s/, and each REMATCH add-on does the same (%s/<path>: use it in place of romfs_ext/<path> on a "
                        "game with no update installed; a patch for the wrong version is refused by its CRC check)" % (", ".join(vs), V10_DIR, V10_DIR))
        entries = []
        for name, files in addons.items():
            frm, to, req, conf, block, livegen = ADDON_DEF[name]
            allf = dict(files)
            allf.update(v10_files.get(name, {}))
            folder = os.path.join(ADDONS, label, name, tid)
            for rel, data in allf.items():
                p = os.path.join(folder, rel)
                os.makedirs(os.path.dirname(p), exist_ok=True)
                open(p, "wb").write(data)
            entries.append(dict(block=name, folder="%s/%s/%s" % (label, name, tid),
                                files=[dict(path=rel, sha1=sha1(d), size=len(d)) for rel, d in sorted(allf.items())],
                                sha1=sha1(("\n".join("%s  %s" % (sha1(d), rel) for rel, d in sorted(allf.items())) + "\n").encode()),
                                requires=req, conflicts=conf, from_build=frm, to_build=to, livegen=livegen,
                                live=({k_: lives[to][k_] for k_ in ("region", "region_size", "rng", "rng_kind", "extra_app_memory_bytes", "exheader")}
                                      if livegen == "LIVE" and to in lives else None)))
        shared = {tg: sorted(b) for tg, b in owners.items() if len(b) > 1}
        allproofs = proofs + v10_proofs
        doc = dict(game=P.NAMES[game], hack=key, revision=label, title_id=tid, status="UNTESTED DRAFT",
                   hack_replaces=sorted(HACKFILES.get(key, ())),
                   hackfile_rule="romfs_hackfile/<path>: apply to the hack's own file and install the result as a full file in the hack's romfs/ (Azahar's romfs_ext patches the retail file and would refuse these); romfs_ext/<path>: the retail file, as Azahar applies it",
                   base_build="out-q7/azahar-mods/all/%s/%s" % (label, tid), base_build_sha1=base_sha1,
                   base_build_sha1_rule="sha1 of the sorted lines '<sha1>  <path>' of the base build folder's files",
                   apply_rule="each add-on patches the files of the base build (after the base build's own patch is applied to the clean or hack file): .ips patches commute (disjoint records, or the same bytes: the LIVE add-ons share the region, the crt0 start and the two exheaders byte for byte); a .bps patch needs the file exactly as the base build leaves it, so two add-ons with a .bps for the same file conflict; exheader.bin (Azahar mods folder) and luma/exheader.bin (Luma3DS: luma/titles/<title id>/exheader.bin) are whole files (the retail base game's exheader with the LIVE changes: the hack's code has the retail segment layout), identical in every LIVE add-on of a hack",
                   rematch_rule="REMATCH (no LEVEL255: every round at level 100) and REMATCH+LEVEL255 (the ladder 100, 100, 150, 200, 250, 255, then 255; needs LEVEL255) are alternatives: install one of them. Teams are the retail game's MultiBot tables (rematch/out/<game>.json); the leaders' own entries (class, battle type) are read from the hack's trainer files.",
                   teams_mode="LIVE", sets_mode="LIVE", default="LIVE (on-the-fly teams/sets); the -POOL add-ons are the baked-table variant",
                   v10_rule=v10_note, addons=entries, shared_bps_files=shared, proofs=allproofs)
        d = os.path.join(ADDONS, label)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "addons.json"), "w") as f_:
            json.dump(doc, f_, indent=1)
        ok = all(p["ok"] for p in allproofs)
        index.append(dict(game=P.NAMES[game], revision=label, addons_json="%s/addons.json" % label,
                          addons=[e["block"] for e in entries], proofs_ok=ok, proofs=len(allproofs)))
        print("%-16s addons %-150s proofs %d ok %s" % (key, ",".join(e["block"] for e in entries), len(allproofs), ok), flush=True)
    with open(os.path.join(ADDONS, "index.json"), "w") as f_:
        json.dump(index, f_, indent=1)
    print("failures", failures)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
