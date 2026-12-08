#!/usr/bin/env bash
set -euo pipefail
W=/path/to/AI/is2l-cloud/unc-gbjp/work/postgame/platinum
CLEAN="/path/to/AI/Games/Pokemon/Pokemon ROMs/Clean/Pokemon - Platinum Version (USA).nds"
XD=/path/to/AI/Games/is2l/proof-fixtures/tools/xdelta3
VARIANT=${VARIANT:-relaxed}
Q=${Q:?tag}
BASE=${BASE:?base rom}
BASE_SHA=${BASE_SHA:?base sha1}
SRC=${SRC:-$W/src}
LOG=$W/build-$Q/build-$VARIANT.log
DONE=$W/build-$Q/DONE-$VARIANT
mkdir -p "$W/build-$Q" "$W/out-$Q" "$W/base"
rm -f "$DONE"
exec > "$LOG" 2>&1
echo "start $(date '+%F %T') variant=$VARIANT"
DEFS=()
SUFFIX=""
if [ "$VARIANT" = "natdex" ]; then DEFS=(--define UNC_KEEP_NATDEX_GATE); SUFFIX="_NatDexGate"; fi

echo "base $(sha1sum "$BASE")"
[ "$(sha1sum < "$BASE" | cut -c1-40)" = "$BASE_SHA" ] || { echo "base ROM is not the Un-Nerf Full target"; exit 2; }

python3 -I "$W/tools/genheaders.py" "$SRC" "$W/build-$Q/gen"
gcc -O1 -o "$W/build-$Q/enumproc" "$W/src/tools/enumproc/"*.c

git -c submodule.recurse=false -C "$SRC" diff --name-only | python3 -I -c '
import sys, re
o = set()
for l in sys.stdin:
    l = l.strip()
    m = re.match(r"res/field/maps/(\w+)/(scripts|init)\.s$", l)
    if m:
        o.add(("scripts_init_" if m.group(2) == "init" else "scripts_") + m.group(1))
    m = re.match(r"res/field/scripts/(\w+)\.s$", l)
    if m:
        o.add("scripts_" + m.group(1))
print("\n".join(sorted(o)))' > "$W/build-$Q/changed-entries.txt"
echo "changed script files: $(wc -l < "$W/build-$Q/changed-entries.txt")"
git -c submodule.recurse=false -C "$SRC" diff > "$W/out-$Q/platinum_postgame_events.patch"

rm -rf "$W/build-$Q/all-$VARIANT"
python3 -I "$W/tools/asmscripts.py" --src "$SRC" --gen "$W/build-$Q/gen" --enumproc "$W/build-$Q/enumproc" \
  --out "$W/build-$Q/all-$VARIANT" --rom "$BASE" ${DEFS[@]+"${DEFS[@]}"} > "$W/build-$Q/asm-all-$VARIANT.log" 2>&1 || true
tail -1 "$W/build-$Q/asm-all-$VARIANT.log"
python3 -I - "$W/build-$Q/asm-all-$VARIANT.log" "$W/build-$Q/changed-entries.txt" <<'EOF'
import sys, re
log = open(sys.argv[1]).read().splitlines()
changed = set(l.strip() for l in open(sys.argv[2]) if l.strip())
bad = []
for l in log:
    m = re.match(r'^(SAME|DIFF|FAIL) \d+ (\w+)', l)
    if not m:
        continue
    kind, ent = m.groups()
    if ent in changed and kind == 'FAIL':
        bad.append('changed entry failed to assemble: ' + ent)
    if ent not in changed and kind == 'DIFF':
        bad.append('untouched entry assembles differently from the ROM: ' + ent)
print('untouched FAIL (toolchain headers not generated, member kept from the ROM):',
      [re.match(r'^FAIL \d+ (\w+)', l).group(1) for l in log if l.startswith('FAIL') and re.match(r'^FAIL \d+ (\w+)', l).group(1) not in changed])
if bad:
    print('\n'.join(bad))
    sys.exit(3)
print('check: every changed entry assembled; every untouched entry that assembled is byte-identical to the ROM')
EOF

OUT="$W/out-$Q/Platinum_UnNerf_Postgame${SUFFIX}.nds"
python3 -I "$W/tools/build_rom.py" "$BASE" "$W/build-$Q/all-$VARIANT" "$W/build-$Q/changed-entries.txt" "$OUT"
"$XD" -e -f -S none -s "$BASE" "$OUT" "$W/out-$Q/Platinum_UnNerf_Postgame${SUFFIX}.from-UnNerfFull.xdelta"
"$XD" -e -f -S none -s "$CLEAN" "$OUT" "$W/out-$Q/Platinum_UnNerf_Postgame${SUFFIX}.from-clean-rev0.xdelta"
"$XD" -d -f -s "$CLEAN" "$W/out-$Q/Platinum_UnNerf_Postgame${SUFFIX}.from-clean-rev0.xdelta" "$W/build-$Q/roundtrip.nds"
cmp "$W/build-$Q/roundtrip.nds" "$OUT" && echo "roundtrip ok" && rm -f "$W/build-$Q/roundtrip.nds"
sha1sum "$OUT" "$W/out-$Q/"*"${SUFFIX}".*xdelta
ls -l "$W/out-$Q"
echo "end $(date '+%F %T')"
touch "$DONE"
