#!/bin/bash
set -u
W=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame
C=$W/caps-gen4
PY=/home/gyarados/AI/Games/is2l/bundle-2026-10-12/scratch/unnerf-easy/venv/bin/python
BPS=$W/dp/tools/bps.py
CLEAN="/home/gyarados/AI/Games/Pokemon/Pokemon ROMs/Clean"
OUT=$C/out-caps
mkdir -p "$OUT"
rm -f "$OUT/DONE" "$OUT/FAILED"
exec > "$OUT/build.log" 2>&1
echo "start $(date -Is)"
ok=1
VARIANTS=()
VARIANTS+=("both|LEVEL255,EVTOTAL")
VARIANTS+=("level|LEVEL255")
VARIANTS+=("ev|EVTOTAL")
GAMES=(
  "Diamond|$W/dp/build-q4/Diamond_UnNerf_Postgame.nds|$CLEAN/Pokemon - Diamond Version (USA) (Rev 5).nds"
  "Pearl|$W/dp/build-q4/Pearl_UnNerf_Postgame.nds|$CLEAN/Pokemon - Pearl Version (USA) (Rev 5).nds"
  "Platinum|$W/platinum/out-q4c/Platinum_UnNerf_Postgame.nds|$CLEAN/Pokemon - Platinum Version (USA).nds"
  "HeartGold|$W/hgss/out-q4/heartgold-unnerf-postgame-UNTESTED.nds|$CLEAN/Pokemon - HeartGold Version (USA).nds"
  "SoulSilver|$W/hgss/out-q4/soulsilver-unnerf-postgame-UNTESTED.nds|$CLEAN/Pokemon - SoulSilver Version (USA).nds"
)
: > "$OUT/SHA1SUMS"
for row in "${GAMES[@]}"; do
  IFS='|' read -r g neither clean <<< "$row"
  D=$OUT/$g
  mkdir -p "$D"
  echo "== $g"
  echo "neither $(sha1sum < "$neither" | cut -c1-40)  $neither" | tee -a "$OUT/SHA1SUMS"
  $PY "$C/caps_gen4.py" "$neither" --check --blocks LEVEL255,EVTOTAL || { ok=0; continue; }
  for v in "${VARIANTS[@]}"; do
    IFS='|' read -r tag blocks <<< "$v"
    rom=$D/${g}_UnNerf_Postgame.caps-$tag.nds
    rm -f "$rom"
    $PY "$C/caps_gen4.py" "$neither" --out "$rom" --blocks "$blocks" --signatures "$D/signatures-$tag.json" || { ok=0; continue; }
    $PY "$C/caps_gen4.py" "$rom" --check --blocks "$blocks" && { echo "FAIL: $rom accepted the same blocks again"; ok=0; } || echo "$tag refuses a second pass (already patched) OK"
    for pair in "$clean|from-clean" "$neither|from-neither"; do
      IFS='|' read -r srcrom name <<< "$pair"
      p=$D/${g}_UnNerf_Postgame.caps-$tag.$name.bps
      python3 -I - "$BPS" "$srcrom" "$rom" "$p" <<'PYEOF' || ok=0
import sys, importlib.util
spec = importlib.util.spec_from_file_location('bps', sys.argv[1]); bps = importlib.util.module_from_spec(spec); spec.loader.exec_module(bps)
s = open(sys.argv[2], 'rb').read(); t = open(sys.argv[3], 'rb').read()
p = bps.create(s, t)
open(sys.argv[4], 'wb').write(p)
PYEOF
      cp "$srcrom" "$D/copy.tmp"
      python3 -I - "$BPS" "$D/copy.tmp" "$p" "$D/applied.tmp" <<'PYEOF' || ok=0
import sys, importlib.util
spec = importlib.util.spec_from_file_location('bps', sys.argv[1]); bps = importlib.util.module_from_spec(spec); spec.loader.exec_module(bps)
open(sys.argv[4], 'wb').write(bps.apply(open(sys.argv[2], 'rb').read(), open(sys.argv[3], 'rb').read()))
PYEOF
      if cmp -s "$D/applied.tmp" "$rom"; then echo "$tag $name: applied to a copy of its source, byte-identical"; else echo "FAIL: $tag $name apply"; ok=0; fi
      rm -f "$D/copy.tmp" "$D/applied.tmp"
    done
    sha1sum "$rom" "$D/${g}_UnNerf_Postgame.caps-$tag".*.bps | tee -a "$OUT/SHA1SUMS"
  done
done
echo "end $(date -Is)"
[ $ok = 1 ] || touch "$OUT/FAILED"
touch "$OUT/DONE"
