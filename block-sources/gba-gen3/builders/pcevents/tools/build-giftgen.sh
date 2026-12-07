#!/usr/bin/env bash
set -u
export DOTNET_ROOT=/home/gyarados/.dotnet PATH=/home/gyarados/.dotnet:$PATH DOTNET_CLI_TELEMETRY_OPTOUT=1
P=/home/gyarados/AI/is2l-cloud/results-logs/v105/ue1a3/wt/block-sources/gba-gen3/builders/pcevents
dotnet build $P/giftgen/GiftGen.csproj -c Release -nologo -v minimal -o /home/gyarados/AI/is2l-cloud/results-logs/v105/ue1a3/work/emerald/giftgen-bin -p:BaseIntermediateOutputPath=/home/gyarados/AI/is2l-cloud/results-logs/v105/ue1a3/work/emerald/giftgen-obj/ > /home/gyarados/AI/is2l-cloud/results-logs/v105/ue1a3/work/emerald/giftgen-build.log 2>&1; echo "build rc=$?" >> /home/gyarados/AI/is2l-cloud/results-logs/v105/ue1a3/work/emerald/giftgen-build.log
dotnet /home/gyarados/AI/is2l-cloud/results-logs/v105/ue1a3/work/emerald/giftgen-bin/GiftGen.dll gen $P/data/emerald-ENG.tsv $P/data/emerald-ENG-gifts.json 2 > /home/gyarados/AI/is2l-cloud/results-logs/v105/ue1a3/work/emerald/giftgen-gen.log 2>&1; echo "gen rc=$?" >> /home/gyarados/AI/is2l-cloud/results-logs/v105/ue1a3/work/emerald/giftgen-gen.log
