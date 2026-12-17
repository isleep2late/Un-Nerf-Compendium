import hashlib
import json
import subprocess
import sys
from datetime import datetime

INDEX = "is2l/unc-index.json"


def stamp(text):
    return datetime.strptime(json.loads(text)["generated"], "%Y-%m-%dT%H:%M:%SZ")


def main():
    base = sys.argv[1] if len(sys.argv) > 1 else "origin/main"
    errors = []
    index = json.load(open(INDEX))
    stamp(json.dumps(index))
    for key, entry in index["data"].items():
        blob = open(entry["path"], "rb").read()
        if len(blob) != entry["size"]:
            errors.append("%s: size %d, index says %d" % (entry["path"], len(blob), entry["size"]))
        digest = hashlib.sha256(blob).hexdigest()
        if digest != entry["sha256"]:
            errors.append("%s: sha256 %s, index says %s" % (entry["path"], digest, entry["sha256"]))
    merge_base = subprocess.check_output(["git", "merge-base", base, "HEAD"], text=True).strip()
    changed = subprocess.check_output(
        ["git", "diff", "--name-only", merge_base, "HEAD", "--", "is2l/"], text=True
    ).split()
    try:
        old = subprocess.check_output(["git", "show", "%s:%s" % (base, INDEX)], text=True)
    except subprocess.CalledProcessError:
        old = None
    if changed and old is not None and stamp(json.dumps(index)) <= stamp(old):
        errors.append(
            "is2l/ changed (%s) but %s \"generated\" is %s, not newer than %s on %s; apps keep the older index"
            % (", ".join(changed), INDEX, index["generated"], json.loads(old)["generated"], base)
        )
    for line in errors:
        print("ERROR: " + line)
    if errors:
        sys.exit(1)
    print("unc-index OK (generated %s)" % index["generated"])


if __name__ == "__main__":
    main()
