#!/bin/bash
export DOTNET_ROOT=$HOME/.dotnet DOTNET_CLI_TELEMETRY_OPTOUT=1 PATH=$HOME/.dotnet:$PATH
exec "$HOME/.dotnet/dotnet" "$(dirname "$(readlink -f "$0")")/q7fb/bin/out/q7fb.dll" "$@"
