#!/usr/bin/env bash
# Rendert die Lichtblüte als eigenes Video ohne Text: 9:16 (1080 × 1920), 10 Sekunden, 30 Bilder je Sekunde.
# Braucht Blender 5.3 und ffmpeg. Aufruf: tools/card-film/lichtbluete-story.sh ZIELORDNER [ORDNER_FÜR_EINZELBILDER]
# Schon vorhandene Einzelbilder kann man mit NUR_KODIEREN=1 weiterverwenden.
# Mit MUSIK=datei.m4a entsteht zusätzlich eine Fassung mit Tonspur.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
out="${1:?Aufruf: lichtbluete-story.sh ZIELORDNER [ORDNER_FÜR_EINZELBILDER]}"
frames="${2:-$(mktemp -d)}"
blender="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
mkdir -p "$out" "$frames"

if [ -z "${NUR_KODIEREN:-}" ]; then
  "$blender" -b --factory-startup --python-exit-code 1 --python "$here/lichtbluete.py" -- \
    --format story --out "$frames" --range 0 299 --samples 32
fi
# Das Filmkorn soll die Kompression überleben, deshalb eine höhere Qualität als bei den Kartenfilmen (rund 12 MB).
ffmpeg -v error -y -framerate 30 -start_number 0 -i "$frames/story_%04d.png" -frames:v 300 \
  -c:v libx264 -preset slow -crf "${CRF:-22}" -tune film -profile:v high -pix_fmt yuv420p -color_range tv \
  -colorspace bt709 -color_primaries bt709 -color_trc bt709 \
  -vf "scale=out_color_matrix=bt709:out_range=tv" -movflags +faststart -an "$out/lichtbluete-9x16.mp4"
if [ -n "${MUSIK:-}" ]; then
  ffmpeg -v error -y -i "$out/lichtbluete-9x16.mp4" -i "$MUSIK" -map 0:v -map 1:a -c copy -shortest \
    -movflags +faststart "$out/lichtbluete-9x16-mit-musik.mp4"
fi
