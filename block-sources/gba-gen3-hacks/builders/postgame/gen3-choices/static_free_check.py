#!/usr/bin/env python3
import glob
import json
import os
import re
import sys

PRET = "/home/gyarados/AI/pret"
HERE = os.path.dirname(os.path.abspath(__file__))


def walk(root, exts):
    for d, _dirs, files in os.walk(root):
        if "/.git" in d or "/build" in d:
            continue
        for f in files:
            if f.endswith(exts):
                yield os.path.join(d, f)


def ruby():
    root = os.path.join(PRET, "pokeruby")
    want = set(range(0x30, 0x35))
    defined = []
    names = {}
    for line in open(os.path.join(root, "include/constants/flags.h")):
        m = re.match(r"#define\s+(\w+)\s+(0x[0-9A-Fa-f]+|\d+)\s*(?://.*)?$", line.strip())
        if m:
            v = int(m.group(2), 0)
            names[m.group(1)] = v
            if v in want:
                defined.append(m.group(1))
    lo = max(v for v in names.values() if v < 0x30)
    hi = min(v for v in names.values() if v > 0x34)
    raw = []
    pat_c = re.compile(r"\bFlag(?:Set|Get|Clear|Reset)\(\s*(0x[0-9A-Fa-f]+|\d+)\s*\)")
    pat_s = re.compile(r"\b(?:setflag|clearflag|checkflag|goto_if_set|goto_if_unset|call_if_set|call_if_unset)\s+(0x[0-9A-Fa-f]+|\d+)\b")
    n = 0
    for p in walk(root, (".c", ".h", ".inc", ".s", ".json")):
        n += 1
        try:
            txt = open(p, encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        for pat in (pat_c, pat_s):
            for m in pat.finditer(txt):
                if int(m.group(1), 0) in want:
                    raw.append("%s: %s" % (os.path.relpath(p, root), m.group(0)))
    temp_clear = [l.strip() for l in open(os.path.join(root, "src/event_data.c")) if "memset" in l and "flags" in l]
    return dict(ids="flags 0x30-0x34", files_read=n, named_in_flags_h=defined, nearest_named_below="0x%X" % lo,
                nearest_named_above="0x%X" % hi, numeric_users=raw, bulk_clears_in_event_data_c=temp_clear,
                clash=bool(defined or raw))


def const_values(path, stop=None):
    v = 0
    out = {}
    skips = []
    for line in open(path):
        s = line.split(";")[0].strip()
        if s.startswith("const_def"):
            a = s.split()[1:]
            v = int(a[0].rstrip(",").replace("$", "0x"), 0) if a else 0
        elif s.startswith("const_skip"):
            a = s.split()[1:]
            k = int(a[0].replace("$", "0x"), 0) if a else 1
            skips.append((v, v + k - 1))
            v += k
        elif s.startswith("const_next"):
            a = s.split()[1].replace("$", "0x")
            nv = int(a, 0)
            if nv > v:
                skips.append((v, nv - 1))
            v = nv
        elif s.startswith("const "):
            out[s.split()[1]] = v
            v += 1
    return out, skips, v


def yellow():
    root = os.path.join(PRET, "pokeyellow")
    ev, skips, _ = const_values(os.path.join(root, "constants/event_constants.asm"))
    anchor = ev["EVENT_BEAT_SS_ANNE_8_TRAINER_0"]
    spare = list(range(anchor - 11, anchor - 7))
    named = sorted(n for n, v in ev.items() if v in spare)
    in_skip = all(any(a <= x <= b for a, b in skips) for x in spare)
    tg, _s, num = const_values(os.path.join(root, "constants/toggle_constants.asm"))
    ram = [l.strip() for l in open(os.path.join(root, "ram/wram.asm")) if "wToggleableObjectFlags" in l or "wEventFlags" in l]
    direct = []
    n = 0
    for p in walk(root, (".asm",)):
        n += 1
        for k, line in enumerate(open(p, encoding="utf-8", errors="replace")):
            s = line.split(";")[0]
            if re.search(r"wEventFlags\s*\+", s) or re.search(r"wToggleableObjectFlags\s*\+", s):
                direct.append("%s:%d: %s" % (os.path.relpath(p, root), k + 1, s.strip()))
    users = sorted({os.path.relpath(p, root) for p in walk(root, (".asm",))
                    if "wToggleableObjectFlags" in open(p, encoding="utf-8", errors="replace").read()})
    return dict(ids="event flags %s (the four UNNERF_* constants) and object-toggle bits NUM_TOGGLEABLE_OBJECTS..+2" % ", ".join("0x%03X" % x for x in spare),
                files_read=n, event_ids=["0x%03X" % x for x in spare], named_in_event_constants=named, inside_a_const_skip_gap=in_skip,
                num_toggleable_objects=num, toggle_bits_used=[num, num + 1, num + 2], toggle_flag_array_bits=0x100,
                ram_definitions=ram, direct_offset_users=direct, toggle_flag_users=users,
                clash=bool(named or not in_skip or num + 2 >= 0x100))


def bw2():
    root = os.path.join(PRET, "pokebw2")
    hits = []
    n = 0
    pat = re.compile(r"(?<![0-9A-Fa-fx])(?:0x415[Cc]|16732)(?![0-9A-Fa-f])")
    name_pat = re.compile(r"\b\w*415[Cc]\w*\b")
    for sub in ("src", "include", "res/field/scripts", "res/field", "config", "generated"):
        d = os.path.join(root, sub)
        if not os.path.isdir(d):
            continue
        for p in walk(d, (".c", ".h", ".s", ".inc", ".json", ".txt", ".yaml", ".yml", ".py", ".csv")):
            if sub == "res/field" and "/scripts/" in p:
                continue
            n += 1
            try:
                for k, line in enumerate(open(p, encoding="utf-8", errors="replace")):
                    if pat.search(line) or (name_pat.search(line) and ("VAR" in line.upper() or "WORK" in line.upper())):
                        hits.append("%s:%d: %s" % (os.path.relpath(p, root), k + 1, line.strip()[:160]))
            except OSError:
                continue
    script_hits = [h for h in hits if "/scripts/" in h or h.startswith("src") or h.startswith("include")]
    return dict(ids="work 0x415C (16732)", files_read=n, hits=hits[:60], hits_in_scripts_or_code=script_hits[:60], clash=bool(script_hits))


def main():
    out = dict(ruby_sapphire=ruby(), yellow=yellow(), black2_white2=bw2())
    json.dump(out, open(os.path.join(HERE, "static_free_check.json"), "w"), indent=1)
    for k, v in out.items():
        print(k, json.dumps(v)[:1500])
    return 1 if any(v["clash"] for v in out.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
