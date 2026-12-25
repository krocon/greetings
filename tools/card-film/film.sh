#!/usr/bin/env bash
# Rendert einen Kartenfilm neu und schreibt Videos und Standbilder nach apps/web/public/SZENE.
# Braucht Blender 5.3 und ffmpeg. Aufruf: tools/card-film/film.sh SZENE [ORDNER_FÜR_EINZELBILDER]
# SZENE ist der Name einer Szenendatei in diesem Ordner, also winterwald oder alpendorf.
# Schon vorhandene Einzelbilder kann man mit NUR_KODIEREN=1 weiterverwenden.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
scene="${1:?Aufruf: film.sh SZENE [ORDNER_FÜR_EINZELBILDER], zum Beispiel film.sh alpendorf}"
[ -f "$here/$scene.py" ] || { echo "Unbekannte Szene: $scene" >&2; exit 1; }
out="$here/../../apps/web/public/$scene"
frames="${2:-$(mktemp -d)}"
blender="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
mkdir -p "$out" "$frames"

encode() { # Format, Name, erstes Bild, Anzahl
  ffmpeg -v error -y -framerate 30 -start_number "$3" -i "$frames/$1_%04d.png" -frames:v "$4" \
    -c:v libx264 -preset slow -crf "${CRF:-26}" -pix_fmt yuv420p -color_range tv \
    -colorspace bt709 -color_primaries bt709 -color_trc bt709 \
    -vf "scale=out_color_matrix=bt709:out_range=tv" -movflags +faststart -an "$out/$2.mp4"
}

for pair in wide:quer tall:hoch; do
  format="${pair%%:*}" name="${pair##*:}"
  if [ -z "${NUR_KODIEREN:-}" ]; then
    "$blender" -b --factory-startup --python-exit-code 1 --python "$here/$scene.py" -- \
      --format "$format" --out "$frames" --range 0 449 --samples 24
  fi
  encode "$format" "$name-film" 0 330
  encode "$format" "$name-schleife" 330 120
  ffmpeg -v error -y -i "$frames/${format}_0000.png" -q:v 4 "$out/$name-start.jpg"
  ffmpeg -v error -y -i "$frames/${format}_0330.png" -q:v 3 "$out/$name-ende.jpg"
done
