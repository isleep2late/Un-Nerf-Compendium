#!/usr/bin/env bash
set -u
P=/path/to/AI/is2l-cloud/unc-gbjp/work/spaceworld/postgame
LOG=$P/build.log
rm -f $P/BUILD.DONE
exec > "$LOG" 2>&1
echo "start $(date '+%F %T')"
cd $P/jp && nice -n 10 make -j4 gold silver gold_debug silver_debug; echo "JP_RC=$?"
cd $P/en && nice -n 10 make -j4 RGBDS=/path/to/.local/opt/rgbds-0.6.1/bin/ pokegold-spaceworld.gb pokegold-spaceworld-correctheader.gb; echo "EN_RC=$?"
cd $P/tools
python3 -I audit.py; echo "AUDIT_RC=$?"
python3 -I make_jobs.py; echo "JOBS_RC=$?"
mkdir -p $P/out/patches/bps
python3 -I /path/to/AI/is2l-cloud/unc-gbjp/work/spaceworld/out/tests/mkpatch.py build $P/out/patch_jobs.json $P/out/patches; echo "PATCH_RC=$?"
python3 -I /path/to/AI/is2l-cloud/unc-gbjp/work/spaceworld/out/tests/mkpatch.py verify $P/out/patch_jobs.json $P/out/patches; echo "VERIFY_RC=$?"
python3 -I addresses.py; echo "ADDR_RC=$?"
cd $P/out/roms && sha1sum *.gb
echo "end $(date '+%F %T')"
touch $P/BUILD.DONE
