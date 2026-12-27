#!/bin/zsh
# Gravy the capybara: from numbers to a clay actor with bones and a face.
#   ./make.sh quick     a rough one and one small picture, raw/quick.png. A few minutes.
#   ./make.sh actor     the real one: 7,000 strokes of clay and 10,000 cuts between them, models/gravy/gravy.blend. Ten minutes, 25 GB of memory at the most.
#   ./make.sh frames    after actor: him at the bar, on a wet street and at the market, 2560 pixels wide. Ten minutes.
#   ./make.sh page      after frames: poses, a six second clip, him from 72 sides, and a page with all of it, models/gravy/page. Under an hour.
set -e; cd "${0:h}"; PY="$PWD/../../tools/venv/bin/python"; OUT="$PWD/../../models/gravy"; NEW="$OUT/raw/renders"; mkdir -p "$NEW"
blender() { nice ${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender} -b "$@" 2>&1 | { grep -E "Error|Traceback|line [0-9]|^thin|^saved|^bones|^frame|^shot|^moment|^side" || true; } }
body() { "$PY" -W ignore form.py $1; "$PY" -W ignore form.py $2 --head; "$PY" -W ignore fur.py $3; blender --factory-startup --python thin.py; "$PY" -W ignore paint.py; }
case "$1" in
  quick) body .005 .003 .0025; blender --factory-startup --python actor.py -- "$OUT/raw/quick" whole; mv "$OUT/raw/quick/whole.png" "$OUT/raw/quick.png"; "$PY" pack.py paper "$OUT/raw/quick.png" ;;
  actor) body .003 .0015 .00125; "$PY" -W ignore face.py; blender --factory-startup --python actor.py -- save ;;
  frames) for k in bar street market; do blender "$OUT/gravy.blend" --python stage.py -- "$NEW/frames" $k 1.3334 224; done ;;
  page) SCALE=2 SAMPLES=160 blender "$OUT/gravy.blend" --python poses.py -- "$NEW/pics" stand:face stand:near stand:eye stand:feet stand:back sit:whole walk:whole yawn:whole
        blender "$OUT/gravy.blend" --python clip.py -- "$NEW/clip" .6667 64; blender "$OUT/gravy.blend" --python turntable.py -- "$NEW/turn" 72 72
        "$PY" pack.py "$NEW" "$OUT/page"; cp ../../viewer/gravy.html "$OUT/page/index.html"; mkdir -p "$OUT/angles"; cp "$OUT"/page/{bar,street,market,stand-*,sit-*,walk-*,yawn-*}.jpg "$OUT/angles/"; cp "$OUT/page/bar.mp4" "$OUT/gravy-bar.mp4"; echo "python3 -m http.server -d '$OUT/page' 8000, then open http://localhost:8000" ;;
  *) sed -n 2,6p "${0:t}" ;;
esac
