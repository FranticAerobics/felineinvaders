#!/bin/zsh
# The Reliaburger pub: from numbers to a house one can film in and walk through.
#   ./make.sh pictures      the posters, screens, signs and rugs (once, or after a change in pictures.py)
#   ./make.sh pub           the whole house, models/pub/pub.blend. About a minute, 2 GB.
#   ./make.sh photo bar-from-the-door,kitchen [2400] [200]    pictures by name (cameras.py), into models/pub/raw. About a minute each. "all" takes every one.
#   ./make.sh check         after a change: what touches nothing, and what stands inside something else. Two minutes.
#   ./make.sh maps          the plans with the names of the rooms, and small copies of the pictures, into models/pub/angles. After "photo all".
#   ./make.sh walk          the house for the browser: fewer faces, the light baked in, models/pub/walk. About an hour. Needs the stills of the four plans and of the front.
#   ./make.sh serve         opens a local address to walk through it
set -e; cd "${0:h}"; PY="$PWD/../../tools/venv/bin/python"; OUT="$PWD/../../models/pub"; RAW="$OUT/raw"; mkdir -p "$RAW"
blender() { nice ${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender} -b --python-exit-code 1 "$@" 2>&1 | { grep -E "Error|Traceback|line [0-9]|^PUB|^CHECK|^photo|^WALK|^BAKE|^GRAVY|^PACK all" || true; }; local failed=$pipestatus[1]; if (( failed )); then echo "STOPPED: Blender could not finish: $@"; exit 1; fi }
case "$1" in
  pictures) "$PY" pictures.py ;;
  pub) blender --factory-startup --python build.py -- "$OUT/pub.blend" ;;
  photo) blender "$OUT/pub.blend" --python shoot.py -- "$RAW" "$2" ${3:-2400} ${4:-200} ;;
  check) blender --factory-startup --python build.py -- "$RAW/check.blend" light; blender "$RAW/check.blend" --factory-startup --python check.py -- ${2:-}; rm "$RAW/check.blend" ;;
  maps) "$PY" maps.py "$RAW" ;;
  walk) W="$RAW/walk"; rm -rf "$W"; mkdir -p "$W"; blender --factory-startup --python build.py -- "$RAW/light.blend" light; blender "$RAW/light.blend" --python walk.py -- ways "$W"
        for n in {0..7}; do blender "$RAW/light.blend" --python walk.py -- see "$W" $n/8 & done; wait; for n in {0..7}; do blender "$RAW/light.blend" --python walk.py -- again "$W" $n/8 & done; wait; blender "$RAW/light.blend" --python walk.py -- ready "$W"
        blender "$OUT/pub.blend" --python walk.py -- gravy "$W"; for r in bar back hall toilets kitchen workshop beer miko theirs corridor attic street leaf; do blender "$W/walk.blend" --python walk.py -- bake "$W" $r 64; done
        blender --factory-startup --python walk.py -- pack "$W"; "$PY" web.py "$W" "$RAW" ;;
  serve) echo "http://localhost:8000"; python3 -m http.server -d "$OUT/walk" 8000 ;;
  *) sed -n 2,9p "${0:t}" ;;
esac
