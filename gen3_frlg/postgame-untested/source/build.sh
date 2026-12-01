#!/usr/bin/env bash
set -u
W=/path/to/AI/is2l-cloud/unc-gbjp/work/postgame/frlg
LOG=$W/out/build.log
rm -f "$W/out/DONE"
mkdir -p "$W/out/fr" "$W/out/lg"
{
  echo "start $(date '+%F %T')"
  rc=0
  python3 "$W/gen/scan.py" "$HOME/AI/pret/pokefirered" "$W/gen/tables.json" || rc=1
  python3 "$W/gen/make_recipes.py" || rc=1
  if [ $rc = 0 ]; then
    python3 "$W/hack-unnerf/tools/g3_inplace.py" "$W/recipes/firered-r0-postgame.json" --out "$W/out/fr" \
      --stem "firered-usa-r0+unnerf+postgame" --report "$W/out/fr/report.json" > "$W/out/fr/stdout.txt" 2>&1
    echo "firered g3_inplace rc=$?"
    tail -3 "$W/out/fr/stdout.txt"
    python3 "$W/hack-unnerf/tools/g3_inplace.py" "$W/recipes/leafgreen-r0-postgame.json" --out "$W/out/lg" \
      --stem "leafgreen-usa-r0+unnerf+postgame" --report "$W/out/lg/report.json" > "$W/out/lg/stdout.txt" 2>&1
    echo "leafgreen g3_inplace rc=$?"
    tail -3 "$W/out/lg/stdout.txt"
    python3 "$W/gen/delta_ips.py" || rc=1
  fi
  echo "end $(date '+%F %T') rc=$rc"
} > "$LOG" 2>&1
touch "$W/out/DONE"
