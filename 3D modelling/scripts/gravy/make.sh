#!/bin/zsh
# Gravy the capybara: from nothing but numbers to an actor with fur, bones and a face.
#   ./make.sh quick     a rough one and one small picture, raw/quick.png. Five to ten minutes.
#   ./make.sh actor     the real one: 1.17 million strands, models/gravy/gravy.blend. A quarter of an hour.
#   ./make.sh frames    after actor: him at the bar, on a wet street and at the market, 2560 pixels wide. Fetches the free sets first. Ten minutes.
#   ./make.sh page      after frames: poses, a six second clip, him from 72 sides, and a page with all of it, models/gravy/page. Two hours.
set -e; cd "${0:h}"; PY="$PWD/../../tools/venv/bin/python"; OUT="$PWD/../../models/gravy"; NEW="$OUT/raw/renders"; mkdir -p "$NEW"
blender() { nice ${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender} -b "$@" 2>&1 | { grep -E "Error|Traceback|line [0-9]|^skin|^air|^saved|^bones|^frame|^shot|^moment|^side" || true; } }
body() { "$PY" -W ignore form.py $1; "$PY" -W ignore skin.py; blender --factory-startup --python light_skin.py; "$PY" -W ignore face.py; "$PY" -W ignore groom.py $2; }
case "$1" in
  quick) body .004 .25; blender --factory-startup --python actor.py -- "$OUT/raw/quick" 1 whole; mv "$OUT/raw/quick/whole.png" "$OUT/raw/quick.png"; "$PY" pack.py paper "$OUT/raw/quick.png" ;;
  actor) body .002 1; blender --factory-startup --python actor.py -- save ;;
  frames) "$PY" fetch_sets.py; for k in bar street market; do blender "$OUT/gravy.blend" --python stage.py -- "$NEW/frames" $k 1.3334 224; done ;;
  page) SCALE=2 SAMPLES=160 blender "$OUT/gravy.blend" --python poses.py -- "$NEW/pics" stand:face stand:near stand:eye stand:feet stand:back sit:whole walk:whole yawn:whole
        blender "$OUT/gravy.blend" --python clip.py -- "$NEW/clip" .6667 48; "$PY" steady.py "$NEW/clip" "$NEW/clip-steady"; blender "$OUT/gravy.blend" --python turntable.py -- "$NEW/turn" 72 72
        "$PY" pack.py "$NEW" "$OUT/page"; cp ../../viewer/gravy.html "$OUT/page/index.html"; mkdir -p "$OUT/angles"; cp "$OUT"/page/{bar,street,market,stand-*,sit-*,walk-*,yawn-*}.jpg "$OUT/angles/"; cp "$OUT/page/bar.mp4" "$OUT/gravy-bar.mp4"; echo "python3 -m http.server -d '$OUT/page' 8000, then open http://localhost:8000" ;;
  *) sed -n 2,6p "${0:t}" ;;
esac
