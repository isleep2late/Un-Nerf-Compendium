#!/bin/bash
set -euo pipefail
O="${1:-/home/gyarados/AI/is2l-cloud/results-logs/v106/la-work/latr-build}"
export DOTNET_ROOT=$HOME/.dotnet DOTNET_CLI_TELEMETRY_OPTOUT=1 PATH=$HOME/.dotnet:$PATH
S="$(mktemp -d)"
cp -r "$(cd "$(dirname "$0")" && pwd)/latr/." "$S/"
(cd "$S" && dotnet build -c Release -o "$O")
rm -rf "$S"
