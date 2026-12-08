#!/usr/bin/env python3
import datetime
import hashlib
import json
import os
import sys

DATA = [("catalog", "is2l/catalog.json"), ("addons", "is2l/addons.json"), ("signatures", "is2l/caps-signatures.json"),
        ("switch_mods", "is2l/switch-mods.json"), ("switch_base", "is2l/switch-base.json")]


def sha256(b):
    return hashlib.sha256(b).hexdigest()


def main(repo):
    ip = os.path.join(repo, "is2l", "unc-index.json")
    index = json.load(open(ip))
    docs, data = {}, {}
    for role, path in DATA:
        b = open(os.path.join(repo, path), "rb").read()
        docs[role] = json.loads(b.decode("utf-8"))
        data[role] = {"path": path, "size": len(b), "sha256": sha256(b)}
    rows = {}

    def add(path, size, digest):
        if not path or not digest or not size:
            return
        have = rows.get(path)
        if have and have != (size, digest.lower()):
            raise SystemExit("%s listed twice with different bytes" % path)
        rows[path] = (size, digest.lower())

    for e in docs["catalog"]["entries"]:
        for f in e["files"]:
            add(f["path"], f["size"], f["sha256"])
    details = 0
    for g in docs["addons"].get("games", []):
        d = g.get("detail")
        if d and "addons" not in g:
            b = open(os.path.join(repo, d["path"]), "rb").read()
            if len(b) != d["size"] or sha256(b) != d["sha256"]:
                raise SystemExit("%s does not match addons.json" % d["path"])
            details += 1
            g = dict(g, **json.loads(b.decode("utf-8")))
        for a in g.get("addons") or []:
            for f in a.get("files") or []:
                add(f.get("path"), f.get("size"), f.get("sha256"))
        for m in g.get("mixes") or []:
            for f in m.get("files") or []:
                add(f.get("path"), f.get("size"), f.get("sha256"))
    for e in docs["switch_mods"]["entries"]:
        z = e["zip"]
        r = e.get("recipe")
        if r:
            add(r["path"], r["size"], r["sha256"])
        else:
            add("switch-mods/%s/%s" % (e["package"], z["name"]), z["size"], z["sha256"])
    index["generated"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    index["data"] = data
    index["counts"] = {"patch_files": len(rows), "addon_games": details}
    open(ip, "w", encoding="utf-8", newline="\n").write(json.dumps(index, ensure_ascii=False, indent=1) + "\n")
    print("patch_files", len(rows), "addon_games", details)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
