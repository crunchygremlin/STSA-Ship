#!/bin/bash
# Fly one STSA arena spec in parallel, one Wine instance per stardrive install.
#   bash tools/arena-parallel.sh spec.txt [chunk=100] [seconds=60] [installs=4]
#
# Each install is a private copy of the game plus its own Wine prefix, so the four
# instances share nothing: no blackbox.log, no user.config, no output directory.
# The harness writes to <install>/combat-data, so every chunk's JSON stays with the
# install that flew it and a batch cannot overwrite its neighbour.
#
# The spec is split into chunks of `chunk` lines because the arena simulates every
# ship on one map at every fixed step: per-flight cost grows with map size, so 400
# flights on one map is slower than 4 maps of 100.
#
# Prints the wall time and the achieved rate. Stop and say so if the rate is under
# 10 flights/s - that is the number this rig exists to hit.
set -u
spec=$(readlink -f "${1:?usage: arena-parallel.sh <spec> [chunk] [seconds] [installs]}")
chunk=${2:-100}
seconds=${3:-60}
installs=${4:-4}
here=$(dirname "$(readlink -f "$0")")
project=$(dirname "$here")
root=$project/stardrives

parts=${PARTS:-/tmp/stsa-parts}
rm -rf "$parts"; mkdir -p "$parts"
# Strip comments before splitting: they are not flights, and a chunk of one flight
# fails the arena's own "need at least 2" assertion.
grep -vE '^\s*(#|$)' "$spec" > "$parts/flights.txt"
split -d -a 3 -l "$chunk" --additional-suffix=.txt "$parts/flights.txt" "$parts/c"
total=$(wc -l < "$parts/flights.txt")
files=( "$parts"/c*.txt )
echo "spec: $total flights -> ${#files[@]} chunks of $chunk, $installs installs, ${seconds}s cap"

start=$(date +%s.%N)
flew=0
batch=0
i=0
while [ $i -lt ${#files[@]} ]; do
  pids=()
  j=0
  while [ $j -lt "$installs" ] && [ $((i + j)) -lt ${#files[@]} ]; do
    f=${files[$((i + j))]}
    inst=$((j + 1))
    sd=$root/stardrive$inst
    (
      cd "$sd/UnitTests/bin/Debug" || exit 1
      STARDRIVE_TEST_MOD="$sd/game/Mods/Star Trek" \
      STARDRIVE_COMBAT_SECONDS="$seconds" \
      STARDRIVE_LOG_FILE="$sd/blackbox-arena.log" \
      WINEPREFIX="$sd/prefix" WINEDEBUG=-all \
        wine "C:\\Program Files\\dotnet\\dotnet.exe" TestRunner.dll arena "$f" \
        > "$parts/out-$inst.txt" 2>&1 < /dev/null
    ) &
    pids+=($!)
    j=$((j + 1))
  done
  for pid in "${pids[@]}"; do wait "$pid"; done
  batch=$((batch + 1))
  for k in $(seq 0 $((j - 1))); do
    f=${files[$((i + k))]}
    if grep -q "^PASS  arena" "$parts/out-$((k + 1)).txt" 2>/dev/null; then
      flew=$((flew + $(grep -cvE '^\s*(#|$)' "$f")))
      rm -f "$f"
    else
      echo "FAIL $(basename "$f"): $(grep -m1 -E 'FATAL|FAIL |Exception|SPAWN-FAILED' "$parts/out-$((k + 1)).txt" | cut -c1-160)"
    fi
  done
  i=$((i + j))
  done_at=$(date +%s.%N)
  awk -v b="$batch" -v n="$flew" -v s="$start" -v e="$done_at" \
    'BEGIN{ printf "  batch %d: %d flights, %.1f s, %.1f/s\n", b, n, e-s, n/(e-s) }'
done
end=$(date +%s.%N)
awk -v n="$flew" -v s="$start" -v e="$end" \
  'BEGIN{ printf "TOTAL %d flights in %.1f s = %.2f flights/s\n", n, e-s, n/(e-s) }'
