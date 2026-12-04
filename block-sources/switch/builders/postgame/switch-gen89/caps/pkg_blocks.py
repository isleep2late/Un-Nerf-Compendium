#!/usr/bin/env python3
import hashlib
import json
import os
import shutil
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(HERE, "out-20261202", "both")
STAMP = "20261202"
GAMES = [("sword", "Pokemon Sword", "0100ABF008968000", "1.3.1"), ("shield", "Pokemon Shield", "01008DB008C2C000", "1.3.1"),
         ("legends-arceus", "Pokemon Legends: Arceus", "01001F5010DFA000", "1.1.1"), ("scarlet", "Pokemon Scarlet", "0100A3D008C5C000", "3.0.1"),
         ("violet", "Pokemon Violet", "01008F6008C5E000", "3.0.1")]
BLOCKS = [("level255", "LEVEL255", "max level 255"), ("evtotal", "EVTOTAL", "EV total past 510 (each stat still stops at 252)")]


def sha1(path):
    h = hashlib.sha1()
    with open(path, "rb") as f:
        h.update(f.read())
    return h.hexdigest()


def main():
    for block, name, what in BLOCKS:
        pkg = "add-%s-%s" % (block, STAMP)
        out = os.path.join(ROOT, "package", pkg)
        if os.path.isdir(out):
            shutil.rmtree(out)
        os.makedirs(out)
        sums = []
        games = []
        for key, game, tid, update in GAMES:
            folder = os.path.join(SRC, key, "emulator", tid, "is2l-unc-" + block, "exefs")
            if not os.path.isdir(folder):
                continue
            files = []
            for n in sorted(os.listdir(folder)):
                rel = "atmosphere/contents/%s/exefs/%s" % (tid, n)
                dst = os.path.join(out, key, rel)
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copyfile(os.path.join(folder, n), dst)
                files.append({"path": rel, "sha1": sha1(dst), "size": os.path.getsize(dst)})
                sums.append((files[-1]["sha1"], key + "/" + rel))
            readme = ("UNTESTED DRAFT (%s): the optional Un-Nerf block %s (%s) for %s, update %s, as one in-game mod: an ExeFS patch named by the game's build id. "
                      "Built and checked by script only; nothing has been run on a game or a device. It goes beside the Un-Nerf in-game mod of the same game and can be left out or removed on its own. "
                      "For Atmosphere on a console the same patch is the .ips under atmosphere/exefs_patches in the caps work folder.\n" % (STAMP, name, what, game, update))
            with open(os.path.join(out, key, "README.md"), "w", encoding="utf-8", newline="\n") as f:
                f.write(readme)
            zname = "is2l-%s-%s-%s.zip" % (key, update, pkg)
            zpath = os.path.join(out, zname)
            with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
                for item in files:
                    info = zipfile.ZipInfo(item["path"], (2026, 12, 2, 0, 0, 0))
                    info.compress_type = zipfile.ZIP_DEFLATED
                    info.external_attr = 0o644 << 16
                    with open(os.path.join(out, key, item["path"]), "rb") as f:
                        z.writestr(info, f.read())
                info = zipfile.ZipInfo("README.md", (2026, 12, 2, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = 0o644 << 16
                z.writestr(info, readme)
            sums.append((sha1(zpath), zname))
            games.append({"key": key, "game": game, "title_id": tid, "base_update": update, "zip": zname, "zip_sha1": sha1(zpath), "zip_size": os.path.getsize(zpath),
                          "source": "caps/out-20261202/both/%s/emulator/%s/is2l-unc-%s/exefs" % (key, tid, block), "files": files})
        manifest = {"package": pkg, "status": "UNTESTED DRAFT", "layout": "atmosphere/contents/<title id>/exefs", "block": name, "games": games}
        with open(os.path.join(out, "manifest.json"), "w", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(manifest, indent=1) + "\n")
        with open(os.path.join(out, "SHA1SUMS"), "w", encoding="utf-8", newline="\n") as f:
            for s, n in sorted(sums, key=lambda x: x[1]):
                f.write("%s  %s\n" % (s, n))
        print("%s: %d games, %d files" % (pkg, len(games), sum(len(g["files"]) for g in games)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
