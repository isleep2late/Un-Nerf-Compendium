#!/bin/bash
cd /home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/switch-gen89/bdsp-q8/tools/il2cppdumper
for g in bd sp; do
  DOTNET_ROLL_FORWARD=Major ~/.dotnet/dotnet Il2CppDumper.dll /home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/switch-gen89/bdsp-q8/extract/$g/exefs/main /home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/switch-gen89/bdsp-q8/extract/$g/romfs/Data/Managed/Metadata/global-metadata.dat /home/gyarados/AI/is2l-cloud/unc-gbjp/work/postgame/switch-gen89/bdsp-q8/il2cpp/$g
done
