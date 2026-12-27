#!/bin/sh
# Renders cards.html to ../public at 2x. Needs `npm ci` in site/ and Chrome (override with CHROME=...).
set -eu
cd "$(dirname "$0")"
CHROME="${CHROME:-/Applications/Google Chrome.app/Contents/MacOS/Google Chrome}"
shot() {
  "$CHROME" --headless --hide-scrollbars --allow-file-access-from-files --force-device-scale-factor=2 \
    --virtual-time-budget=3000 --window-size="1280,$2" --screenshot="$PWD/../public/$1.png" "file://$PWD/cards.html#$1"
}
for id in og og-tr og-english; do shot "$id" 640; done
for id in flow-en flow-tr; do shot "$id" 440; done
