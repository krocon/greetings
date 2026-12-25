#!/usr/bin/env bash
# Rendert die Karte "Funkelstart" (Midnight in Motion) vollständig neu. Braucht Blender 5.3 und ffmpeg.
#
#   tools/card-film/funkelstart.sh [ORDNER_FÜR_EINZELBILDER] [AUSGABE]
#
# Es entstehen zwei Dinge:
# 1. Der Film im Format 9:16 (1080 × 1920, 15 Sekunden) zum Verschicken ohne Portal, in AUSGABE
#    (Vorgabe .temp/funkelstart/film): funkelstart.mp4 mit Grußschrift und Musik, funkelstart-ohne-schrift.mp4,
#    die Ebenen ebene-grussschrift und ebene-nachrichtenflaeche (ProRes 4444 als .mov und VP9 als .webm, beide mit
#    Transparenz, dazu je ein PNG)
#    und funkelstart-schlussbild.png.
# 2. Film und Schleife für das Portal in apps/web/public/funkelstart, wie bei jeder Karte über film.sh.
#
# NUR=status oder NUR=portal baut nur eines davon. Schon vorhandene Einzelbilder verwendet NUR_KODIEREN=1 weiter.
# PROBE=34 rendert den 9:16-Film zur Probe mit 34 % der Auflösung (nur zusammen mit NUR=status sinnvoll).
# Die Musik kommt aus tools/card-music (node tools/card-music/musik.mjs funkelstart und funkelstart-status.mjs).
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
frames="${1:-$(mktemp -d)}"
out="${2:-$here/../../.temp/funkelstart/film}"
blender="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
mkdir -p "$frames" "$out"
scene() { "$blender" -b --factory-startup --python-exit-code 1 --python "$here/funkelstart.py" -- --format status --out "$frames" ${PROBE:+--scale "$PROBE"} "$@"; }

if [ "${NUR:-status}" = status ]; then
  if [ -z "${NUR_KODIEREN:-}" ]; then
    scene --range 0 449 --samples 24
    FUNKELSTART_EBENE=schrift scene --range 154 316 --samples 12
    FUNKELSTART_EBENE=rahmen scene --range 264 449 --samples 12
  fi
  "$blender" -b --factory-startup --python-exit-code 1 --python "$here/funkelstart-ebenen.py" -- "$frames" "$out"
  for layer in ebene-grussschrift ebene-nachrichtenflaeche; do  # dieselben Ebenen klein, für Browser und Programme, die WebM mit Transparenz lesen
    ffmpeg -v error -y -i "$out/$layer.mov" -c:v libvpx-vp9 -pix_fmt yuva420p -b:v 0 -crf 24 -row-mt 1 -an "$out/$layer.webm"
  done
  music="$out/funkelstart-status-musik.m4a"
  env -u NUR node "$here/../card-music/funkelstart-status.mjs" "$music"  # NUR wählt dort ein einzelnes Instrument
  for name in funkelstart funkelstart-ohne-schrift; do
    ffmpeg -v error -y -i "$out/$name-stumm.mp4" -i "$music" -map 0:v -map 1:a -c:v copy -c:a aac -b:a 160k \
      -af "afade=t=out:st=14.2:d=0.8" -t 15 -movflags +faststart "$out/$name.mp4"
    rm "$out/$name-stumm.mp4"
  done
fi
if [ "${NUR:-portal}" = portal ]; then
  "$here/film.sh" funkelstart "$frames"
fi
