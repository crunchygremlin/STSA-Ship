#!/usr/bin/env bash
# Launch one install with its own Wine prefix.
#   tools/launch.sh 1        # stardrives/stardrive1
#
# The game is a Windows .NET 8 app (Microsoft.WindowsDesktop.App), so it runs
# under Wine using the runtime that lives inside the prefix itself. The Linux
# apphost in game/ cannot resolve libhostfxr and is not used.
set -u

n=${1:-1}
shift 2>/dev/null || true

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/stardrives/stardrive$n"
game="$root/game"
prefix="$root/prefix"

if [ ! -f "$game/StarDrive.dll" ]; then
  echo "no install at $game (expected stardrive$n)" >&2
  exit 1
fi
if [ ! -d "$prefix" ]; then
  echo "no wine prefix at $prefix" >&2
  exit 1
fi

cd "$game" || exit 1
# blackbox.log lands in the cwd, which is per-install already.
export WINEPREFIX="$prefix"
export WINEDEBUG="${WINEDEBUG:--all}"
exec wine 'C:\Program Files\dotnet\dotnet.exe' StarDrive.dll "$@"
