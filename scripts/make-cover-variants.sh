#!/bin/sh
# Generate the responsive WebP variants used by ArticleCover and the small
# cover thumbnails. Run from the repo root after adding/replacing a cover:
#
#   ./scripts/make-cover-variants.sh
#
# Requires ImageMagick (`convert`). The generated files are committed so the
# production build does not depend on ImageMagick being installed.
set -eu

root=$(CDPATH= cd -- "$(dirname "$0")/.." && pwd)
covers="$root/apps/frontend/public/covers"

command -v convert >/dev/null 2>&1 || {
  echo "make-cover-variants: ImageMagick convert not found" >&2
  exit 1
}

find "$covers" -maxdepth 1 -type f -name '*.jpg' | while IFS= read -r jpg; do
  base=${jpg%.jpg}
  convert "$jpg" -resize 320x -strip -quality 72 "$base-320.webp"
  convert "$jpg" -resize 800x -strip -quality 72 "$base-800.webp"
done

echo "make-cover-variants: done"
