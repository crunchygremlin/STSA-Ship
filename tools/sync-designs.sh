#!/usr/bin/env bash
# Copy ship designs written by the in-game yard out of an install into designs/,
# where git can see them.
#
#   tools/sync-designs.sh            # from stardrive1
#   tools/sync-designs.sh 2          # from stardrive2
#
# Three sources, because the game does not put them all in one place:
#   <prefix>/drive_c/users/<user>/AppData/Roaming/StarDrive/Saved Designs
#   …/Fleet Designs
#   game/Content/ShipDesigns/Prototypes   (where the tooling writes .design files)
#
# The install starts with ~637 prototype designs inherited from the dev tree, so
# only files newer than <install>/.sync-baseline are copied. That file is set
# when the install is made; saving a design in the yard updates its mtime, so
# edits to an existing design are picked up too.
#
# Only adds/updates; nothing is deleted, so a design removed in the yard stays
# in the repo until you remove it deliberately.
set -u

n=${1:-1}
here="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
root="$here/stardrives/stardrive$n"
dst="$here/designs"
baseline="$root/.sync-baseline"

if [ ! -d "$root" ]; then
  echo "no install at $root" >&2
  exit 1
fi
if [ ! -f "$baseline" ]; then
  echo "no $baseline; creating it now — nothing older than this will be synced" >&2
  touch "$baseline"
fi

# The prefix was copied from one account; find the profile instead of assuming it.
apps=""
for p in "$root/prefix"/drive_c/users/*/AppData/Roaming/StarDrive; do
  [ -d "$p" ] && apps="$p" && break
done

srcs=()
[ -n "$apps" ] && srcs+=("$apps/Saved Designs" "$apps/Fleet Designs")
srcs+=("$root/game/Content/ShipDesigns/Prototypes")

mkdir -p "$dst"
count=0
found=0
for src in "${srcs[@]}"; do
  [ -d "$src" ] || continue
  found=$((found + 1))
  while IFS= read -r -d '' f; do
    base=$(basename "$f")
    if ! cmp -s "$f" "$dst/$base"; then
      cp -f "$f" "$dst/$base"
      echo "  ${src#"$root"/}/$base"
      count=$((count + 1))
    fi
  done < <(find "$src" -maxdepth 1 -name '*.design' -newer "$baseline" -print0)
done

if [ "$found" -eq 0 ]; then
  echo "no design folders found under $root" >&2
  exit 1
fi
echo "synced $count new or changed design(s) from stardrive$n into designs/"
