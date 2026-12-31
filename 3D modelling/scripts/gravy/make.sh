#!/bin/bash
# Gravy the capybara: from numbers to a clay actor with bones and a face.
#   ./make.sh quick     a rough one and one small picture, raw/quick.png. A few minutes.
#   ./make.sh actor     the real one, a solid body with 7,000 to 10,000 strands of clay on it. He has six figures with one head: models/gravy/gravy.blend stands, gravy-walking.blend is that one in the middle of a step, gravy-sitting.blend sits, gravy-yawning.blend is that one with his mouth modelled wide open, gravy-lying.blend lies with his head on his feet, gravy-reaching.blend is up at a table. Ten minutes each, 25 GB of memory at the most.
#                       ./make.sh actor sitting builds only that one, ./make.sh actor standing lying those two.
#   ./make.sh frames    after actor: six film frames 2560 pixels wide, each with the body it needs. The bar, a wet street, the market, the back step in the evening, a kitchen table, a rug. Half an hour.
#                       ./make.sh frames market rug makes only those.
#   ./make.sh page      after frames: studio pictures of every body, a six second clip, him from 72 sides (sitting, lying and reaching: from 36), and a page with all of it, models/gravy/page. Two hours.
set -e; cd "$(dirname "$0")"; . ../machine.sh; OUT="$PWD/../../models/gravy"; NEW="$OUT/raw/renders"; mkdir -p "$NEW"
blender() {      # a step that fails stops everything: nobody wants the paint of today on the skin of yesterday
  $NICE "$BLENDER" -b --python-exit-code 1 "$@" 2>&1 | { grep -E "Error|Traceback|line [0-9]|^thin|^saved|^bones|^frame|^shot|^moment|^side" || true; }
  local failed=${PIPESTATUS[0]}; if (( failed )); then echo "STOPPED: Blender could not finish: $@"; exit 1; fi
}
file() { case $1 in standing) echo "$OUT/gravy.blend" ;; *) echo "$OUT/gravy-$1.blend" ;; esac; }
who() { case $1 in bar) echo standing ;; street) echo walking ;; market) echo sitting ;; evening) echo yawning ;; kitchen) echo reaching ;; rug) echo lying ;; esac; }      # which of his figures plays in which frame
body() { "$PY" -W ignore form.py $1; "$PY" -W ignore form.py $2 --head; coat $3; }
coat() { "$PY" -W ignore fur.py $1; blender --factory-startup --python thin.py; "$PY" -W ignore paint.py; }
yawning() { "$PY" -W ignore yawning.py face .002; "$PY" -W ignore yawning.py form .002 .004; coat .00125; blender --factory-startup --python yawning.py -- save; }
case "$1" in
  quick) body .005 .003 .0025; blender --factory-startup --python actor.py -- "$OUT/raw/quick" whole; mv "$OUT/raw/quick/whole.png" "$OUT/raw/quick.png"; "$PY" pack.py paper "$OUT/raw/quick.png" ;;
  actor) shift; (( $# )) || set -- standing walking sitting yawning lying reaching; for k; do export GRAVY=$k; if [[ $k == yawning ]]; then yawning; else body .003 .0015 .00125; "$PY" -W ignore face.py; blender --factory-startup --python actor.py -- save; fi; done ;;
  frames) shift; (( $# )) || set -- bar street market evening kitchen rug; for k; do blender "$(file $(who $k))" --python stage.py -- "$NEW/frames" $k 1.3334 224; done ;;
  page) shots() { SCALE=1.5 SAMPLES=112 blender "$(file $1)" --python poses.py -- "$NEW/pics" ${@:2}; }
        shots standing stand:face stand:near stand:eye stand:feet stand:back stand:whole; shots walking walk:whole walk:side; shots sitting sit:whole sit:face doze:whole; shots yawning yawn:whole yawn:face; shots lying lie:whole lie:face; shots reaching reach:whole reach:face
        blender "$OUT/gravy.blend" --python clip.py -- "$NEW/clip" .6667 64; blender "$OUT/gravy.blend" --python turntable.py -- "$NEW/turn" 72 72; for k in sitting lying reaching; do blender "$(file $k)" --python turntable.py -- "$NEW/turn-$k" 36 72; done
        "$PY" pack.py "$NEW" "$OUT/page"; cp ../../viewer/gravy.html "$OUT/page/index.html"; mkdir -p "$OUT/angles"; cp "$OUT"/page/{bar,street,market,evening,kitchen,rug,stand-*,walk-*,sit-*,yawn-*,doze-*,lie-*,reach-*}.jpg "$OUT/angles/"; cp "$OUT/page/bar.mp4" "$OUT/gravy-bar.mp4"; echo "python3 -m http.server -d '$OUT/page' 8000, then open http://localhost:8000" ;;
  *) sed -n 2,9p make.sh ;;
esac
