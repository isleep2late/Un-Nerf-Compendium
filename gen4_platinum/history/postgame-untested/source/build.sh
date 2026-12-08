#!/usr/bin/env bash
set -euo pipefail
W=/path/to/AI/is2l-cloud/unc-gbjp/work/postgame/platinum
CLEAN="/path/to/AI/Games/Pokemon/Pokemon ROMs/Clean/Pokemon - Platinum Version (USA).nds"
UNNERF_XD=/path/to/AI/is2l-cloud/compendium-v103/gen4_platinum/Platinum_UnNerf_Full.xdelta
XD=/path/to/AI/Games/is2l/proof-fixtures/tools/xdelta3
VARIANT=${VARIANT:-relaxed}
LOG=$W/build/build-$VARIANT.log
DONE=$W/build/DONE-$VARIANT
mkdir -p "$W/build" "$W/out" "$W/base"
rm -f "$DONE"
exec > "$LOG" 2>&1
echo "start $(date '+%F %T') variant=$VARIANT"
DEFS=()
SUFFIX=""
if [ "$VARIANT" = "natdex" ]; then DEFS=(--define UNC_KEEP_NATDEX_GATE); SUFFIX="_NatDexGate"; fi

if [ ! -f "$W/base/unnerf.nds" ]; then
  "$XD" -d -f -s "$CLEAN" "$UNNERF_XD" "$W/base/unnerf.nds"
fi
echo "base $(sha1sum "$W/base/unnerf.nds")"
[ "$(sha1sum < "$W/base/unnerf.nds" | cut -c1-40)" = "15f1441de1a3bcffaf35a63e2f4e98a0a13b7416" ] || { echo "base ROM is not the Un-Nerf Full target"; exit 2; }

python3 -I "$W/tools/genheaders.py" "$W/src" "$W/build/gen"
gcc -O1 -o "$W/build/enumproc" "$W/src/tools/enumproc/"*.c

git -C "$W/src" diff --name-only | python3 -I -c '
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
print("\n".join(sorted(o)))' > "$W/build/changed-entries.txt"
echo "changed script files: $(wc -l < "$W/build/changed-entries.txt")"
git -C "$W/src" diff > "$W/out/platinum_postgame_events.patch"

rm -rf "$W/build/all-$VARIANT"
python3 -I "$W/tools/asmscripts.py" --src "$W/src" --gen "$W/build/gen" --enumproc "$W/build/enumproc" \
  --out "$W/build/all-$VARIANT" --rom "$W/base/unnerf.nds" ${DEFS[@]+"${DEFS[@]}"} > "$W/build/asm-all-$VARIANT.log" 2>&1 || true
tail -1 "$W/build/asm-all-$VARIANT.log"
python3 -I - "$W/build/asm-all-$VARIANT.log" "$W/build/changed-entries.txt" <<'EOF'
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

OUT="$W/out/Platinum_UnNerf_Postgame${SUFFIX}.nds"
python3 -I "$W/tools/build_rom.py" "$W/base/unnerf.nds" "$W/build/all-$VARIANT" "$W/build/changed-entries.txt" "$OUT"
"$XD" -e -f -S none -s "$W/base/unnerf.nds" "$OUT" "$W/out/Platinum_UnNerf_Postgame${SUFFIX}.from-UnNerfFull.xdelta"
"$XD" -e -f -S none -s "$CLEAN" "$OUT" "$W/out/Platinum_UnNerf_Postgame${SUFFIX}.from-clean-rev0.xdelta"
"$XD" -d -f -s "$CLEAN" "$W/out/Platinum_UnNerf_Postgame${SUFFIX}.from-clean-rev0.xdelta" "$W/build/roundtrip.nds"
cmp "$W/build/roundtrip.nds" "$OUT" && echo "roundtrip ok" && rm -f "$W/build/roundtrip.nds"
sha1sum "$OUT" "$W/out/"*"${SUFFIX}".*xdelta
ls -l "$W/out"
echo "end $(date '+%F %T')"
touch "$DONE"
