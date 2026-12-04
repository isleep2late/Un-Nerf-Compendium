#!/bin/bash
cd /home/gyarados/AI/is2l-cloud/thirdparty/bdsp/z80rotom_ev-as
for g in bd sp; do
  /home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/switch-gen89/bdsp-q8/tools/venv/bin/python src/ev_parse.py -i /home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/switch-gen89/bdsp-q8/extract/$g/romfs/Data/StreamingAssets/AssetAssistant/Dpr/ev_script -o /home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/switch-gen89/bdsp-q8/evparsed/$g
done
