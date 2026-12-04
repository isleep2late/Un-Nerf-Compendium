#!/usr/bin/env bash
# UNTESTED DRAFT. Lane X1 BUILD GATE (H2 blocks rebuilt + CHOICES; Odyssey REMATCH adds Kozuki and Kitt): rosters from the hacks' data, the shared generator run per hack, the add-ons
# and every stacking proof. Run as /home/gyarados/AI/is2l-cloud/results-logs/slot2.sh bash gate.sh
set -u
W=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen3-hacks-live-q13/fr
cd "$W/tools" || exit 2
{
  echo "start $(date '+%F %T')"
  python3 survey.py ../build/survey.json && python3 badges.py ../build/badges.json >/dev/null && \
  python3 rosters_h2.py >/dev/null && python3 gen_teams.py && python3 prof.py | cut -c1-80 && \
  X1_BLOCKS="" bash ../build.sh && bash ../build.sh && \
  python3 pkg_h2.py --out ../out/hacks unbound unbound-za radical-red gaia odyssey vega ghost-grey && \
  python3 verify_x1.py && \
  (cd ../out && find hacks -type f \( -name "*.ips" -o -name "*.bps" -o -name "*.gba" \) | sort | xargs -d "\n" sha1sum > SHA1SUMS)
  echo "rc=$? end $(date '+%F %T')"
} > "$W/gate.out" 2>&1
tail -14 "$W/gate.out"
