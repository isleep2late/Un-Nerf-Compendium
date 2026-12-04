#!/usr/bin/env bash
# UNTESTED DRAFT. Lane K3-gen3-hacks-live BUILD GATE. Run as: /home/gyarados/AI/is2l-cloud/results-logs/slot2.sh bash gate.sh
# 1. tables/<hack>.lgt from each hack ROM's own data (tools/make_tables.py)
# 2. per family (fr = FireRed family, em = Emerald family, x3 = Heart & Soul / SoulGold / Elite Redux): packaging and
#    the SHA-1 proofs (tools/pkg_live.py): LIVE and POOL variants, singles, pairs, LIVE/POOL/mixed sets, plain and Un-Nerf,
#    with LEVEL255/EVTOTAL; POOL and unchanged blocks byte for byte against the earlier lane
# 3. build.sh with every block (LIVE) = the packaged lane set; build.sh with no block = the plain hack
# 4. host-side unicorn run of every LIVE hook + blob against livegen.c (tools/uc_live.py)
set -u
W=/home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/gen3-hacks-live-q13
export TMPDIR=${TMPDIR:-/tmp}
rc=0
{
  echo "start $(date '+%F %T')"
  echo "== tables"
  python3 "$W/tools/make_tables.py" || rc=1
  for f in fr em x3; do
    echo "== packaging + proofs: $f"
    python3 "$W/tools/pkg_live.py" --family $f --out "$W/$f/out" || rc=1
  done
  echo "== build.sh all blocks / no blocks"
  X1_BLOCKS="PIECES REMATCH FACILITY255 FACILITYHACKMONS CHOICES" bash "$W/fr/build.sh"; X1_BLOCKS="" bash "$W/fr/build.sh"
  X2_BLOCKS="PIECES REMATCH FACILITY255 FACILITYHACKMONS" bash "$W/em/build.sh"; X2_BLOCKS="" bash "$W/em/build.sh"
  K1_BLOCKS="REMATCH FACILITY255 FACILITYHACKMONS PIECES CHOICES" bash "$W/x3/build.sh"; K1_BLOCKS="" bash "$W/x3/build.sh"
  python3 "$W/tools/gate_check.py" "$W" || rc=1
  for f in fr em x3; do
    echo "== unicorn: $f"
    python3 "$W/tools/uc_live.py" --family $f --seeds ${K3_SEEDS:-4} "$W/$f/out/uc-live.json" || rc=1
  done
  echo "rc=$rc end $(date '+%F %T')"
  [ $rc = 0 ] && echo "GATE PASS" || echo "GATE FAIL"
} > "$W/gate.out" 2>&1
find "$W/fr/out/hacks" "$W/em/out/hacks" "$W/x3/out/hacks" -type f \( -name '*.ips' -o -name '*.bps' \) -print0 | sort -z | xargs -0 sha1sum > "$W/SHA1SUMS"
tail -40 "$W/gate.out"; exit $rc
