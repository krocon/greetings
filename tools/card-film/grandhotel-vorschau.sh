#!/usr/bin/env bash
# Baut die Vorschaubilder für Links der Karte "Grandhotel" nach apps/web/public:
# vorschau-grandhotel-<jahr>.jpg je Jahr und vorschau-grandhotel.jpg ohne Zahl (drei Sterne auf der Tafel).
# Das Schlussbild im Querformat wird dafür zweimal gerendert, mit dunkler Tafel und mit Sternen. Über das dunkle
# kommen je Jahr die vier Ziffernbilder aus public/grandhotel/jahr, genau wie auf der Karte.
# Braucht Blender 5.3, ffmpeg und Swift (macOS). Aufruf: tools/card-film/grandhotel-vorschau.sh [ERSTES_JAHR LETZTES_JAHR]
# Die Jahre müssen zu "previews" in apps/web/src/app/card-year.ts passen.
# Nach tools/card-film/grandhotel-jahr.sh neu ausführen, sonst zeigen Karte und Vorschau nicht mehr dasselbe Bild.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
root="$here/../.."
public="$root/apps/web/public"
first="${1:-2027}"
last="${2:-2040}"
blender="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
font="$root/node_modules/@fontsource-variable/alegreya/files/alegreya-latin-wght-normal.woff2"
work="$(mktemp -d)"

still() { # still ORDNER: rendert das Schlussbild im Querformat nach ORDNER/wide_0330.png
  "$blender" -b --factory-startup --python-exit-code 1 --python "$here/grandhotel.py" -- \
    --format wide --out "$1" --frames 330 --samples 24
}
still "$work/dunkel"
GRANDHOTEL_STERNE=1 still "$work/sterne"

swiftc -O -o "$work/vorschau" "$here/vorschau.swift"
caption=("Auf ein" "gutes neues" "Jahr!")
"$work/vorschau" "$work/sterne/wide_0330.png" "$font" "$public/vorschau-grandhotel.jpg" "${caption[@]}"

for year in $(seq "$first" "$last"); do
  digits=()
  for slot in 0 1 2 3; do digits+=(-i "$public/grandhotel/jahr/quer-$slot${year:$slot:1}.webp"); done
  ffmpeg -v error -y -i "$work/dunkel/wide_0330.png" "${digits[@]}" -filter_complex \
    "[0][1]overlay=format=gbrp[a];[a][2]overlay=format=gbrp[b];[b][3]overlay=format=gbrp[c];[c][4]overlay=format=gbrp,format=rgb24" \
    -frames:v 1 "$work/$year.png"
  "$work/vorschau" "$work/$year.png" "$font" "$public/vorschau-grandhotel-$year.jpg" "${caption[@]}"
done
