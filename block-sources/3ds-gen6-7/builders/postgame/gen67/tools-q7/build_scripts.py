#!/usr/bin/env python3
import argparse
import difflib
import hashlib
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from amx3ds import Garc, Prog, REL, Script, lz11_compress, lz11_decompress, materialize, mini_unpack
import bps
from ctr import Image, Ncch, RomFS, align
import designs6
import designs7
import gen67_defs as D

WORK = os.path.dirname(HERE)
CLEAN = "/home/gyarados/AI/Games/Pokemon/Pokemon ROMs/Clean/"
CIA = CLEAN + "DLC/"
HACKS = D.HACKS

GAMES = {
    "X": ("xy", "0004000000055D00", "Pokemon X (USA) (En,Ja,Fr,De,Es,It,Ko).3ds", "a/0/1/2"),
    "Y": ("xy", "0004000000055E00", "Pokemon Y (USA) (En,Ja,Fr,De,Es,It,Ko).3ds", "a/0/1/2"),
    "OR": ("oras", "000400000011C400", "Pokemon Omega Ruby (USA) (En,Ja,Fr,De,Es,It,Ko) (Rev 2).3ds", "a/0/1/3"),
    "AS": ("oras", "000400000011C500", "Pokemon Alpha Sapphire (USA) (En,Ja,Fr,De,Es,It,Ko) (Rev 2).3ds", "a/0/1/3"),
    "S": ("sm", "0004000000164800", "Pokemon Sun (USA) (En,Ja,Fr,De,Es,It,Zh,Ko).3ds", "a/0/9/2"),
    "M": ("sm", "0004000000175E00", "Pokemon Moon (USA) (En,Ja,Fr,De,Es,It,Zh,Ko).3ds", "a/0/9/2"),
    "US": ("usum", "00040000001B5000", "Pokemon Ultra Sun (USA) (En,Ja,Fr,De,Es,It,Zh,Ko).3ds", "a/0/9/2"),
    "UM": ("usum", "00040000001B5100", "Pokemon Ultra Moon (USA) (En,Ja,Fr,De,Es,It,Zh,Ko).3ds", "a/0/9/2"),
}
UPDATES = {
    "X": ("v1.5", "Pokemon X Update v1.5 (All) for Citra.cia"),
    "Y": ("v1.5", "Pokémon Y Update v1.5 (All) for Citra.cia"),
    "OR": ("v1.4", "Pokemon Omega Ruby Update v1.4 for Citra - Pokemonerdotcom.cia"),
    "AS": ("v1.4", "Pokemon Alpha Sapphire  Update v1.4 for Citra - Pokemonerdotcom.cia"),
    "S": ("v1.2", "Pokemon Sun Update v1.2 for Citra - pokemonerdotcom.cia"),
    "M": ("v1.2", "Pokemon Moon Update v1.2 for Citra - pokemonerdotcom.cia"),
    "US": ("v1.2", "Pokemon Ultra Sun v1.2 Update for Citra.cia"),
    "UM": ("v1.2", "Pokemon Ultra Moon v1.2 Update for Citra.cia"),
}
HACKS6 = {
    "XtremeYangX": ("X", "XtremeYang/Xtreme-Yang X/RomFS/a/0/1/2"),
    "RavYinY": ("Y", "RavYin/Rav-Yin Y/RomFS/a/0/1/2"),
    "RutileRuby": ("OR", "Rutile_Ruby_679/luma/titles/000400000011c400/romfs/a/0/1/3"),
    "StarSapphire": ("AS", "Star_Sapphire_679/luma/titles/000400000011c500/romfs/a/0/1/3"),
    "RisingRuby": ("OR", "RRSSv2.1/RRSSv2.1/Drop-In Files/Rising Ruby/Drop-It-In (CRO FOR LUMA3DS ONLY)/romfs/a/0/1/3"),
    "SinkingSapphire": ("AS", "RRSSv2.1/RRSSv2.1/Drop-In Files/Sinking Sapphire/Drop-It-In (CRO FOR LUMA3DS ONLY)/romfs/a/0/1/3"),
}
HACKS7 = {
    "NovaSun": ("S", "Nova_Sun_Expanded/luma/titles/0004000000164800/romfs"),
    "UmbraMoon": ("M", "Umbra_Moon_Expanded/luma/titles/0004000000175E00/romfs"),
    "SupernovaSun": ("US", "Supernova_Sun_Expanded/luma/titles/00040000001B5000/romfs"),
    "PenumbraMoon": ("UM", "Penumbra_Moon_Expanded/luma/titles/00040000001B5100/romfs"),
}
FOLDERS = ("all", "all-optin", "no-forced-events")
ZONE7 = {"S": "a/0/8/2", "US": "a/0/8/2", "M": "a/0/8/3", "UM": "a/0/8/3"}
GEN7 = ("sm", "usum")


def sha1(b):
    return hashlib.sha1(b).hexdigest()


def cia_romfs_files(path):
    f = open(path, "rb")
    f.seek(0)
    h = f.read(0x20)
    hs, _t, _v, cert, tik, tmd, _m = struct.unpack_from("<IHHIIII", h, 0)
    base = align(align(align(align(hs, 64) + cert, 64) + tik, 64) + tmd, 64)
    n = Ncch(f, base)
    if not n.romfs:
        return f, None, {}
    r = RomFS(f, base + n.romfs)
    return f, r, r.files()


def check_script(old_raw, new_raw, label):
    old = Script(old_raw)
    new = Script(new_raw)
    po = Prog(old.code())
    pn = Prog(new.code())
    sig = lambda x: (x.op, tuple(x.args) if x.op not in REL and x.op != 0x82 else ())
    a = [sig(x) for x in po.ins]
    b = [sig(x) for x in pn.ins]
    missing = 0
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag in ("delete", "replace"):
            missing += i2 - i1
    if new.data() != old.data():
        raise SystemExit("%s: data section changed" % label)
    return dict(old_code_words=len(old.code()), new_code_words=len(new.code()), old_instructions=len(a),
                new_instructions=len(b), old_instructions_not_kept_in_order=missing,
                natives_added=len(new.natives()) - len(old.natives()))


def zone_scripts(mini):
    _, files = mini_unpack(mini)
    f = files[1]
    ln = struct.unpack_from("<I", f, 0)[0]
    return f[ln + 4:], files[2]


def edits6(G, fam, label, tolerate):
    replace = {}
    changes = []
    refused = []
    for fn in designs6.FAMILY[fam]:
        try:
            zone, mini = fn(G)
            old_mini = lz11_decompress(G.get(zone))
            oe, om = zone_scripts(old_mini)
            ne, nm = zone_scripts(mini)
            chk = dict(entity=None, map=None)
            if ne != oe:
                chk["entity"] = check_script(oe, ne, "%s zone %d entity" % (label, zone))
            if nm != om:
                chk["map"] = check_script(om, nm, "%s zone %d map" % (label, zone))
        except (Exception, SystemExit) as e:
            if not tolerate:
                raise
            refused.append(dict(design=fn.__name__, reason="this hack's script does not have the shape the patch expects (%s: %s); not patched" % (type(e).__name__, e)))
            continue
        comp = lz11_compress(mini)
        if lz11_decompress(comp) != mini:
            raise SystemExit("LZ11 round trip failed")
        if (zone, 0) in replace:
            raise SystemExit("zone %d edited twice" % zone)
        replace[(zone, 0)] = comp
        changes.append(dict(design=fn.__name__, zone=zone, old_entry_sha1=sha1(G.get(zone)), new_entry_sha1=sha1(comp),
                            old_size=len(G.get(zone)), new_size=len(comp), checks=chk))
    return replace, changes, refused


def edits7(G, fam, label, part="main"):
    replace = {}
    changes = []
    if part == "zone":
        for r in designs7.hala_zone(G, fam):
            chk = check_script(r["old_script"], r["new_script"], "%s zone entry %d" % (label, r["index"]))
            back = designs7.zs_unpack(lz11_decompress(r["new"]) if r["packed"] else r["new"])[1][r["zone_script"]]
            if back[:len(r["new_script"])] != r["new_script"] or any(back[len(r["new_script"]):]):
                raise SystemExit("zone script pack round trip failed")
            replace[(r["index"], 0)] = r["new"]
            changes.append(dict(design="hala_zone", zone_entry=r["index"], zone_script=r["zone_script"], story_stages=r["talks"],
                                old_entry_sha1=sha1(r["old"]), new_entry_sha1=sha1(r["new"]), old_size=len(r["old"]),
                                new_size=len(r["new"]), checks=dict(script=chk)))
        return replace, changes, []
    for r in designs7.hala(G, fam):
        chk = check_script(r["old_script"], r["new_script"], "%s global %d" % (label, r["index"]))
        replace[(r["index"], 0)] = r["new"]
        changes.append(dict(design="hala", global_script=r["index"], talk_script_ids=r["talks"], old_entry_sha1=sha1(r["old"]),
                            new_entry_sha1=sha1(r["new"]), old_size=len(r["old"]), new_size=len(r["new"]), checks=dict(script=chk)))
    return replace, changes, []


def build_one(fam, label, src, tolerate=False, part="main"):
    G = Garc(src)
    if fam in GEN7:
        replace, changes, refused = edits7(G, fam, label, part)
    else:
        replace, changes, refused = edits6(G, fam, label, tolerate)
    if not replace:
        return None, None, changes, refused
    plan, total = G.rebuild(replace)
    target = materialize(plan, src, total)
    G2 = Garc(target)
    if len(G2.entries) != len(G.entries):
        raise SystemExit("GARC entry table mismatch after rebuild")
    for i, (vec, subs) in enumerate(G.entries):
        for b, _s, _e, _l in subs:
            want = replace.get((i, b), G.get(i, b))
            if G2.get(i, b) != want:
                raise SystemExit("GARC entry %d.%d mismatch after rebuild" % (i, b))
    patch = bps.make(src, target, plan)
    if bps.apply(src, patch) != target:
        raise SystemExit("BPS apply mismatch")
    return target, patch, changes, refused


def write(out, rel, data):
    p = os.path.join(out, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "wb").write(data)
    return rel


def entry(game, tid, label, srcname, path, src, target, patch, applied_rel, applied_sha, written, changes, extra=None):
    e = dict(game=game, tid=tid, version=label, source=srcname, romfs_file=path, source_sha1=sha1(src), source_size=len(src),
             patch_sha1=sha1(patch), patch_size=len(patch), result_sha1=sha1(target), result_size=len(target),
             applied_copy=applied_rel, applied_copy_sha1=applied_sha,
             written=written, changes=changes)
    if extra:
        e.update(extra)
    return e


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(WORK, "out-q7"))
    ap.add_argument("--build", default=os.path.join(WORK, "build-q7"))
    a = ap.parse_args()
    man = dict(status="UNTESTED DRAFT 2026-12-02 (q7): built and applied to clean copies only; nothing was played or emulated.",
               method="Event-script (AMX) patches for the optional choices. Shipped as romfs_ext .bps (BPS checks the source CRC, so a patch built for one version refuses any other file; an IPS cannot grow a RomFS file in Azahar).",
               flags_used=D.SCRIPT_FLAGS, findings=D.SCRIPT_FINDINGS, targets=[], hacks=[])
    applied_dir = os.path.join(a.build, "applied")
    os.makedirs(applied_dir, exist_ok=True)
    retail = {}
    jobs = [(game, "main", GAMES[game][3]) for game in GAMES]
    jobs += [(game, "zone", ZONE7[game]) for game in GAMES if GAMES[game][0] in GEN7]
    for game, part, path in jobs:
        fam, tid, fn, _main = GAMES[game]
        img = Image(CLEAN + fn)
        base_src = img.romfs.read(img.romfs.files()[path])
        img.f.close()
        sources = [("v1.0", base_src, fn)]
        ulabel, ufn = UPDATES[game]
        f, r, ufiles = cia_romfs_files(CIA + ufn)
        if path in ufiles:
            sources.append((ulabel, r.read(ufiles[path]), ufn))
            shared = None
        else:
            shared = ulabel
        f.close()
        del base_src
        for label, src, srcname in sources:
            target, patch, changes, _ = build_one(fam, "%s %s" % (game, label), src, part=part)
            done = bps.apply(src, patch)
            if done != target:
                raise SystemExit("BPS apply mismatch")
            if part == "main":
                applied = os.path.join(applied_dir, "%s-%s-%s.bin" % (game, label, path.replace("/", "_")))
                open(applied, "wb").write(done)
                applied_rel = os.path.relpath(applied, WORK)
            else:
                applied_rel = None
            labels = [label] + ([shared] if shared and label == "v1.0" else [])
            written = []
            for lab in labels:
                for folder in FOLDERS:
                    d = os.path.join(a.out, "azahar-mods", folder, lab, tid)
                    if os.path.isdir(d):
                        written.append(write(a.out, os.path.join("azahar-mods", folder, lab, tid, "romfs_ext", path + ".bps"), patch))
                    retail[(game, lab, part)] = (patch, sha1(src), sha1(target), srcname)
            man["targets"].append(entry(game, tid, label, srcname, path, src, target, patch, applied_rel, sha1(done), written,
                                        changes, dict(part=part, also_used_for=[x for x in labels if x != label])))
            print(game, label, path, "patch", sha1(patch)[:12], "result", sha1(target)[:12], "->", len(written), "folders", flush=True)
            del target, done
        del sources
    for name, (game, rel) in HACKS6.items():
        fam, tid, fn, path = GAMES[game]
        hp = os.path.join(HACKS, rel)
        row = dict(hack=name, game=game, tid=tid, romfs_file=path, source="hack RomFS file " + rel)
        if not os.path.isfile(hp):
            row.update(built=False, refused=[dict(design="all", reason="the hack's %s is not on this machine" % path)])
            man["hacks"].append(row)
            continue
        src = open(hp, "rb").read()
        try:
            target, patch, changes, refused = build_one(fam, name, src, tolerate=True)
        except (Exception, SystemExit) as e:
            row.update(built=False, source_sha1=sha1(src), refused=[dict(design="all", reason="the hack's script archive could not be rebuilt (%s: %s)" % (type(e).__name__, e))])
            man["hacks"].append(row)
            print(name, "refused")
            continue
        row.update(source_sha1=sha1(src), source_size=len(src), refused=refused, changes=changes)
        if patch is None:
            row.update(built=False)
        else:
            applied = os.path.join(applied_dir, "hack-%s-%s.bin" % (name, path.replace("/", "_")))
            open(applied, "wb").write(bps.apply(src, patch))
            w = write(a.out, os.path.join("hack-scripts", name, tid, path + ".bps"), patch)
            row.update(built=True, patch_sha1=sha1(patch), patch_size=len(patch), result_sha1=sha1(target), result_size=len(target),
                       applied_copy=os.path.relpath(applied, WORK), written=[w],
                       how_to_use="Apply this BPS to the hack's own %s and install the result as romfs/%s in the hack's mod folder. Do not put it in romfs_ext: Azahar applies romfs_ext patches to the retail file, and this patch is built against the hack's file." % (path, path))
        man["hacks"].append(row)
        print(name, "built" if patch else "refused", len(changes), "designs,", len(refused), "refused")
    for name, (game, rel) in HACKS7.items():
        fam, tid, fn, main_path = GAMES[game]
        for part, path in (("main", main_path), ("zone", ZONE7[game])):
            row = dict(hack=name, game=game, tid=tid, romfs_file=path, part=part)
            hp = os.path.join(HACKS, rel, path)
            if os.path.isfile(hp) and os.path.getsize(hp):
                src = open(hp, "rb").read()
                try:
                    target, patch, changes, refused = build_one(fam, name, src, part=part)
                    if bps.apply(src, patch) != target:
                        raise SystemExit("BPS apply mismatch")
                    w = write(a.out, os.path.join("hack-scripts", name, tid, path + ".bps"), patch)
                    row.update(built=True, source="hack RomFS file", hack_file=os.path.join(rel, path), source_sha1=sha1(src),
                               source_size=len(src), patch_sha1=sha1(patch), result_sha1=sha1(target), result_size=len(target),
                               written=[w], changes=changes, refused=[],
                               how_to_use="Apply this BPS to the hack's own %s and install the result as romfs/%s in the hack's mod folder. Do not put it in romfs_ext: Azahar applies romfs_ext patches to the retail file, and this patch is built against the hack's file." % (path, path))
                    del target
                except (Exception, SystemExit) as e:
                    row.update(built=False, refused=[dict(design="hala", reason="%s: %s" % (type(e).__name__, e))])
                del src
                man["hacks"].append(row)
                print(name, path, "hack file", "built" if row["built"] else "refused", flush=True)
                continue
            if os.path.isfile(hp):
                row.update(built=False, refused=[dict(design="hala_zone", reason="the local copy of this hack has an empty (0 byte) %s, and the hack replaces that file, so there is nothing to build the patch against; the retail patch must not be used with it" % path)])
                man["hacks"].append(row)
                print(name, path, "refused: empty hack file", flush=True)
                continue
            ulabel = UPDATES[game][0]
            first = ulabel if (game, ulabel, part) in retail and fam == "usum" else "v1.0"
            patch, src_sha, target_sha, srcname = retail[(game, first, part)]
            written = []
            for folder in FOLDERS:
                d = os.path.join(a.out, "azahar-mods", folder, "hack-" + name, tid)
                if os.path.isdir(d):
                    written.append(write(a.out, os.path.join("azahar-mods", folder, "hack-" + name, tid, "romfs_ext", path + ".bps"), patch))
                    if first != "v1.0":
                        p0 = retail[(game, "v1.0", part)][0]
                        written.append(write(a.out, os.path.join("azahar-mods", folder, "hack-" + name, tid, "romfs_ext-for-v1.0", path + ".bps"), p0))
            row.update(built=True, source="retail %s (%s): the hack does not replace %s, so the retail patch applies as it is" % (srcname, first, path),
                       source_sha1=src_sha, patch_sha1=sha1(patch), result_sha1=target_sha, written=written, refused=[],
                       base_version=first,
                       note=("romfs_ext holds the patch for the %s file; romfs_ext-for-v1.0 holds the one for a game with no update installed (rename it to romfs_ext to use it). A BPS for the wrong version is refused by its CRC check." % first) if first != "v1.0" else "Sun/Moon v1.2 does not replace this file, so one patch serves both.")
            man["hacks"].append(row)
            print(name, path, "retail patch", first, "->", len(written), "files", flush=True)
    os.makedirs(a.out, exist_ok=True)
    json.dump(man, open(os.path.join(a.out, "script-manifest.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
