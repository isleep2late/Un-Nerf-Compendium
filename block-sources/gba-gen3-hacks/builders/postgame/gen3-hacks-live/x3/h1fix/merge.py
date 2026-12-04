#!/usr/bin/env python3
"""merge per-hack caps-signatures.json / addons.json into out/ and write SHA1SUMS."""
import hashlib
import json
import os
import sys

out = sys.argv[1]
root = os.path.join(out, "hacks")
rows, idx = [], {}
for k in sorted(os.listdir(root)):
    p = os.path.join(root, k, "caps-signatures.json")
    if os.path.exists(p):
        rows += json.load(open(p))
    a = os.path.join(root, k, "addons", "addons.json")
    if os.path.exists(a):
        idx[k] = os.path.relpath(a, out)
open(os.path.join(out, "caps-signatures.json"), "w").write(json.dumps(rows, indent=1) + "\n")
open(os.path.join(out, "addons-index.json"), "w").write(json.dumps(idx, indent=1) + "\n")
lines = []
for d, _, fs in os.walk(root):
    for f in sorted(fs):
        p = os.path.join(d, f)
        lines.append("%s  %s" % (hashlib.sha1(open(p, "rb").read()).hexdigest(), os.path.relpath(p, out)))
open(os.path.join(out, "SHA1SUMS"), "w").write("\n".join(sorted(lines, key=lambda x: x[42:])) + "\n")
print(len(rows), "signature rows,", len(idx), "addons files,", len(lines), "files")
