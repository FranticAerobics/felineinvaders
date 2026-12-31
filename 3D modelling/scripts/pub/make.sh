#!/bin/bash
# The Reliaburger pub: from numbers to a house one can film in and walk through.
#   ./make.sh start [folder]   puts any machine where the last one stopped: fetches the tools, makes what is missing or old, says what there is. The browser version comes out of its kit: the one in models/pub/raw/kit, which work.py brings, or the one in the folder you name.
#   ./make.sh pictures      the posters, screens, signs and rugs (once, or after a change in pictures.py)
#   ./make.sh pub           the whole house, models/pub/pub.blend. About a minute, 2 GB.
#   ./make.sh photo bar-from-the-door,kitchen [2400] [200]    pictures by name (cameras.py), into models/pub/raw. About a minute each. "all" takes every one.
#   ./make.sh check         after a change: what touches nothing, and what stands inside something else. Two minutes.
#   ./make.sh maps          the plans with the names of the rooms, and small copies of the pictures, into models/pub/angles. After "photo all".
#   ./make.sh walk          the house for the browser: fewer faces, the light baked in, models/pub/walk. About an hour the first time, half of it when the last house is known. "walk all" forgets the last house.
#   ./make.sh look          photographs the browser version: every room, and six window widths. "look spots" goes to random places.
#   ./make.sh kit [folder]  the browser version in small pieces, into models/pub/raw/kit, for the other machines. "walk" does it by itself; python3 work.py finish sends it.
#   ./make.sh serve         opens a local address to walk through it
set -e; cd "$(dirname "$0")"; . ../machine.sh; OUT="$PWD/../../models/pub"; RAW="$OUT/raw"; mkdir -p "$RAW"
blender() { $NICE "$BLENDER" -b --python-exit-code 1 "$@" 2>&1 | { grep -E "Error|Traceback|line [0-9]|^PUB|^CHECK|^photo|^WALK|^BAKE|^GRAVY|^PACK all" || true; }; local failed=${PIPESTATUS[0]}; if (( failed )); then echo "STOPPED: Blender could not finish: $*"; exit 1; fi; }
eight() { local n; for n in {0..7}; do blender "$RAW/light.blend" --python walk.py -- $1 "$W" $n/8 & done; wait; n=$(ls "$W"/$1$2-[0-7].npy | wc -l); if (( n != 8 )); then echo "STOPPED: only $n of 8 parts of '$1' came through"; exit 1; fi; }
case "$1" in
  start) if [ ! -x "$BLENDER" ] || [ ! -x "$PY" ] || [ ! -s ../../tools/fonts/IMFeENrm28P.ttf ]; then ../../fetch-tools.sh; . ../machine.sh; fi
        if [ -n "$2" ]; then "$PY" carry.py unpack "$2"; elif "$PY" carry.py news "$RAW/kit"; then "$PY" carry.py unpack "$RAW/kit"; fi
        [ -f ../../models/telescope/telescope.blend ] || { echo "The brass telescope, a minute"; (cd ../props; blender --factory-startup --python telescope.py -- "$PWD/../../models/telescope/telescope.blend"); }
        "$PY" carry.py same gravy || { echo "Gravy asleep, ten minutes and up to 25 GB of memory"; ../gravy/make.sh actor lying; "$PY" carry.py mark gravy; }
        [ "$(cat "$OUT/pictures/_from" 2>/dev/null)" = "$(cksum < pictures.py)" ] || { echo "The posters, a minute"; ./make.sh pictures; }
        "$PY" carry.py same house || { echo "The house, a minute"; ./make.sh pub; }
        echo; echo "Ready: models/pub/pub.blend is the house as the scripts have it now."
        if "$PY" carry.py same walk; then echo "Ready: the browser version is of this same house. ./make.sh serve shows it."; elif [ -f "$OUT/walk/rooms.json" ]; then echo "The browser version here is of an older house; ./make.sh walk makes it anew."; else echo "No browser version here: bring the kit (python3 work.py start) or make it (./make.sh walk)."; fi ;;
  pictures) mkdir -p "$OUT/pictures"; "$PY" pictures.py ${2:+"${@:2}"}; [ -n "$2" ] || cksum < pictures.py > "$OUT/pictures/_from" ;;
  pub) blender --factory-startup --python build.py -- "$OUT/pub.blend"; "$PY" carry.py mark house ;;
  photo) blender "$OUT/pub.blend" --python shoot.py -- "$RAW" "$2" ${3:-2400} ${4:-200} ;;
  check) blender --factory-startup --python build.py -- "$RAW/check.blend" light; blender "$RAW/check.blend" --factory-startup --python check.py -- ${2:-}; rm "$RAW/check.blend" ;;
  maps) "$PY" maps.py "$RAW" ;;
  walk) for n in plan-cellar plan-bar plan-rooms plan-attic front-evening; do [ -f "$RAW/$n.png" ] || ./make.sh photo $n; done
        W="$RAW/walk"; rm -rf "$W"; mkdir -p "$W"; [ "$2" = all ] || [ ! -f "$RAW/known.npz" ] || cp "$RAW/known.npz" "$W/"
        blender --factory-startup --python build.py -- "$RAW/light.blend" light; blender "$RAW/light.blend" --python walk.py -- ways "$W"; eight see n; eight again; blender "$RAW/light.blend" --python walk.py -- ready "$W"
        blender "$OUT/pub.blend" --python walk.py -- gravy "$W"; for r in bar back hall toilets kitchen workshop beer miko theirs corridor attic street leaf; do blender "$W/walk.blend" --python walk.py -- bake "$W" $r 64; done
        blender --factory-startup --python walk.py -- pack "$W"; "$PY" web.py "$W" "$RAW"; cp "$W/known.npz" "$RAW/"; "$PY" carry.py mark walk; ./make.sh kit ;;
  look) "$PY" look.py "${@:2}" ;;
  kit) "$PY" carry.py pack ${2:+"$2"} ;;
  serve) echo "http://localhost:8000"; "$PY" -m http.server -d "$OUT/walk" 8000 ;;
  *) sed -n 2,14p make.sh ;;
esac
