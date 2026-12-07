#!/usr/bin/env python3
import argparse
import csv
import re
import sys

GIFT_KINDS = {"event gift", "event gift (egg)"}


def lang_rank(row, lang):
    for part in row["order_by_language"].split(";"):
        m = re.match(r"\s*(\S+)\s+(\d+)\s*$", part)
        if m and m.group(1) == lang:
            return 0, int(m.group(2))
    for part in row["order_by_language"].split(";"):
        m = re.match(r"\s*ALL\s+(\d+)\s*$", part)
        if m:
            return 1, int(m.group(1))
    return None


def version_ok(row, version):
    if not version or row.get("versions", "all") == "all":
        return True
    return version in [v.strip() for v in row["versions"].split(",")]


def select(path, lang, version=None):
    rows = list(csv.DictReader(open(path, encoding="utf-8"), delimiter="\t"))
    out = []
    skipped = []
    for r in rows:
        rank = lang_rank(r, lang)
        if rank is None:
            continue
        why = None
        if r["counts_as_confirmed"] != "yes":
            why = "not confirmed (question 1)"
        elif r["pkhex_legal"] != "yes":
            why = "pkhex_legal is not yes (question 11)"
        elif r["regions"].startswith("single region"):
            why = "single region (question 2)"
        elif not version_ok(r, version):
            why = "not on this version: " + r["versions"]
        elif r["kind"] not in GIFT_KINDS:
            why = "not a Pokemon gift (questions 4 and 7): " + r["kind"]
        elif not r["pkhex_ref"]:
            why = "no PKHeX template"
        if why:
            skipped.append((r["event_key"], r["species"], why))
            continue
        out.append((rank, r))
    out.sort(key=lambda x: x[0])
    return [r for _, r in out], skipped


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("tsv")
    ap.add_argument("--lang", default="ENG")
    ap.add_argument("--out", required=True)
    ap.add_argument("--skipped")
    ap.add_argument("--version")
    a = ap.parse_args(argv)
    rows, skipped = select(a.tsv, a.lang, a.version)
    with open(a.out, "w", encoding="utf-8") as f:
        f.write("slot\tevent_key\tspecies\tlevel\tegg\tot\ttid\tmoves\tpkhex_ref\torder_by_language\n")
        for i, r in enumerate(rows):
            f.write("\t".join([str(i), r["event_key"], r["species"], r["level"], r["egg"] or "no", r["ot"], r["tid"],
                               r["moves"], r["pkhex_ref"], r["order_by_language"]]) + "\n")
    if a.skipped:
        with open(a.skipped, "w", encoding="utf-8") as f:
            f.write("event_key\tspecies\twhy\n")
            for k, s, w in skipped:
                f.write("%s\t%s\t%s\n" % (k, s, w))
    print("%d gifts, %d skipped" % (len(rows), len(skipped)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
