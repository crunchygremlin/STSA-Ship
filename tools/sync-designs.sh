#!/usr/bin/env bash
# Copy .design files written by the in-game yard out of an install into
# designs/, where git can see them.
#
#   tools/sync-designs.sh            # from stardrive1
#   tools/sync-designs.sh 2          # from stardrive2
#
# Only adds/updates; nothing is deleted, so a design removed in the yard stays
# in the repo until you remove it deliberately.
set -u

n=${1:-1}
here="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
src="$here/stardrives/stardrive$n/game/Content/ShipDesigns/Prototypes"
dst="$here/designs"

if [ ! -d "$src" ]; then
  echo "no design folder at $src" >&2
  exit 1
fi

mkdir -p "$dst"
count=0
while IFS= read -r -d '' f; do
  base=$(basename "$f")
  if ! cmp -s "$f" "$dst/$base"; then
    cp -f "$f" "$dst/$base"
    echo "  $base"
    count=$((count + 1))
  fi
done < <(find "$src" -maxdepth 1 -name '*.design' -print0)

echo "synced $count design(s) from stardrive$n into designs/"
