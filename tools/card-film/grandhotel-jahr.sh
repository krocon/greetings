#!/usr/bin/env bash
# Rendert die Ziffernbilder der Jahreszahl für die Karte "Grandhotel" nach apps/web/public/grandhotel/jahr:
# je Format, Stelle und Ziffer ein durchsichtiges Bild, das über dem dunklen Schlussbild die leuchtende Ziffer ergibt.
# Braucht Blender 5.3. Aufruf: tools/card-film/grandhotel-jahr.sh [ORDNER_FÜR_EINZELBILDER]
# Nach jeder Änderung an tools/card-film/grandhotel.py neu ausführen, sonst passen Film und Ziffern nicht mehr zusammen.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
out="$here/../../apps/web/public/grandhotel/jahr"
frames="${1:-$(mktemp -d)}"
blender="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
mkdir -p "$out" "$frames"

for format in wide tall; do
  # Dieselben Einstellungen wie in film.sh, damit die Ziffern genau auf das Schlussbild des Films passen.
  GRANDHOTEL_JAHR="$out" "$blender" -b --factory-startup --python-exit-code 1 --python "$here/grandhotel.py" -- \
    --format "$format" --out "$frames" --frames 330 --samples 24
done
