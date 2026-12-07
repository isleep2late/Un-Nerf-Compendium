#!/usr/bin/env bash
export DOTNET_ROOT=/home/gyarados/.dotnet PATH=/home/gyarados/.dotnet:$PATH DOTNET_CLI_TELEMETRY_OPTOUT=1
R=/home/gyarados/AI/is2l-cloud/results-logs/v105/ue1a3/work/rs
dotnet $R/giftgen-bin/GiftGen.dll gen $R/data/rs-ENG.tsv $R/data/ruby-ENG-gifts.json 2 R ruby > $R/gen-ruby.log 2>&1; echo "rc=$?" >> $R/gen-ruby.log
dotnet $R/giftgen-bin/GiftGen.dll gen $R/data/rs-ENG.tsv $R/data/sapphire-ENG-gifts.json 2 S sapphire > $R/gen-sapphire.log 2>&1; echo "rc=$?" >> $R/gen-sapphire.log
