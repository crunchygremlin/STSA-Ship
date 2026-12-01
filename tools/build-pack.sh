#!/usr/bin/env bash
# Zip the Klingon line into docs/packs/ so it can be downloaded as one file.
#
#   bash tools/build-pack.sh
#
# Writes docs/packs/stsa-klingon-line-<date>.zip and a copy under the stable
# name stsa-klingon-line.zip, which is what the pages link to. The archive holds
# the 35 line designs, the era-4 Qeh'Ral carrier (Klingon ships only - the other
# three era-4 fillers belong to other races), and specs/pack-readme.md as
# README.md: the install and replacement notes, Klingons only.
set -u

here="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
dst="$here/docs/packs"
date=$(date +%Y-%m-%d)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

root="$tmp/stsa-klingon-line"
mkdir -p "$root/designs"
cp "$here"/designs/LLM-*.design "$root/designs/"
cp "$here/designs/e4/LLM-Qeh'Ral Class carrier mk1.design" "$root/designs/"
cp "$here/specs/pack-readme.md" "$root/README.md"

mkdir -p "$dst"
rm -f "$dst/stsa-klingon-line-$date.zip" "$dst/stsa-klingon-line.zip"
(cd "$tmp" && zip -qr "$dst/stsa-klingon-line-$date.zip" stsa-klingon-line)
cp "$dst/stsa-klingon-line-$date.zip" "$dst/stsa-klingon-line.zip"

n=$(ls "$root/designs" | wc -l)
printf 'wrote docs/packs/stsa-klingon-line-%s.zip (%s designs, %s KB)\n' \
  "$date" "$n" "$(( $(stat -c%s "$dst/stsa-klingon-line-$date.zip") / 1024 ))"
