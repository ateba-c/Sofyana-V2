#!/bin/sh
# Rebuild the CSS after changing templates. Needs the Tailwind v3.4.17 standalone CLI:
#   https://github.com/tailwindlabs/tailwindcss/releases/tag/v3.4.17  (no Node needed)
# Usage: TAILWIND=/path/to/tailwindcss sh tailwind/build.sh     (run from the repo root)
set -e
TW=${TAILWIND:-tailwindcss}
for name in app landing studio; do
  "$TW" -c tailwind/$name.config.js -i tailwind/input.css -o quiz/static/quiz/css/tw-$name.css --minify
done
