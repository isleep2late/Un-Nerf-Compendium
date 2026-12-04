#!/usr/bin/env bash
# UNTESTED DRAFT. Lane P2-heart-soul-dome-factory BUILD GATE. Run as:
#   /home/gyarados/AI/is2l-cloud/results-logs/slot2.sh bash gate.sh
# 1. save offsets / layouts / constants compiled from the hack's source at Release-v2.0.6 (tools/p2_offsets.py)
# 2. the cache's EWRAM shown free from the ROM itself and from every Heart & Soul add-on (tools/p2_ewram.py)
# 3. packaging + SHA-1 proofs for Heart & Soul (tools/pkg_live.py, lane K3's, x3 built from here): singles, pairs,
#    LIVE/POOL/mixed sets on the plain hack and its Un-Nerf build; every add-on but FACILITYHACKMONS (LIVE) equal to
#    lane K3's byte for byte; POOL equal to lane K1's
# 4. build.sh all = the packaged LIVE lane set; build.sh none = the plain hack
# 5. unicorn: lane K3's battle-start cases on this build (tools/uc_live.py) and the Dome/Factory cases (tools/uc_p2.py)
# 6. x3 caps-signatures.json / addons-index.json: lane K3's rows for SoulGold and Elite Redux + Heart & Soul from here
set -u
W=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen3-hacks-live-p2-l2
export TMPDIR=${TMPDIR:-/tmp}
rc=0
{
  echo "start $(date '+%F %T')"
  echo "== offsets from the source"; python3 -I "$W/tools/p2_offsets.py" "$W/out" > "$W/out/p2-offsets.log" || rc=1
  grep -E '"layout_ok"|"git_tag"' "$W/out/p2-offsets.json"
  echo "== free EWRAM"; python3 -I "$W/tools/p2_ewram.py" 0x0203E000 0x1548 "$W/out" > "$W/out/p2-ewram.log" || rc=1
  grep -E '"pass"|"free"|"cache"' "$W/out/p2-ewram.json"
  echo "== packaging + proofs"; python3 -I "$W/tools/pkg_live.py" --family x3 --out "$W/out" heart-and-soul || rc=1
  echo "== build.sh all blocks / no blocks"
  K1_BLOCKS="REMATCH FACILITY255 FACILITYHACKMONS PIECES CHOICES" bash "$W/x3/build.sh"; K1_BLOCKS="" bash "$W/x3/build.sh"
  echo "== unicorn: lane K3 cases"; python3 "$W/tools/uc_live.py" --family x3 --seeds ${K3_SEEDS:-4} "$W/out/uc-live.json" heart-and-soul || rc=1
  echo "== unicorn: Dome/Factory"; python3 "$W/tools/uc_p2.py" --seeds ${P2_SEEDS:-8} "$W/out/uc-p2.json" || rc=1
  python3 -I "$W/tools/gate_p2.py" "$W" || rc=1
  echo "rc=$rc end $(date '+%F %T')"
  [ $rc = 0 ] && echo "GATE PASS" || echo "GATE FAIL"
} > "$W/gate.out" 2>&1
find "$W/out/hacks" -type f \( -name '*.ips' -o -name '*.bps' \) -print0 | sort -z | xargs -0 sha1sum > "$W/SHA1SUMS"
tail -30 "$W/gate.out"; exit $rc
