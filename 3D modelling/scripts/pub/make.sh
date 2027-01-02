#!/bin/bash
# The Reliaburger pub: from numbers to a house one can film in and walk through.
#   ./make.sh start [folder]   puts any machine where the last one stopped: fetches the tools, makes what is missing or old, says what there is. The browser version comes out of its kit: the one in models/pub/raw/kit, which work.py brings, or the one in the folder you name.
#   ./make.sh pictures      the posters, screens, signs and rugs (once, or after a change in pictures.py)
#   ./make.sh pub           the whole house in film quality, models/pub/pub.blend. About four minutes, 8 GB on the disk and some 45 GB of memory.
#   ./make.sh photo bar-from-the-door,kitchen [2400] [200]    pictures by name (cameras.py), into models/pub/raw. About a minute each. "all" takes every one.
#   ./make.sh check         after a change: what touches nothing, and what stands inside something else. Two minutes.
#   ./make.sh maps          the plans with the names of the rooms, and small copies of the pictures, into models/pub/angles. After "photo all".
#   ./make.sh walk          the house for the browser, both versions: the full one (fewer faces, the light baked in) and the simple one (shapes and colours), into models/pub/walk. About three quarters of an hour.
#   ./make.sh shot <picture.png|film.mp4> [1920] [200]    the same shot again in the film version: a picture or film taken with the camera of the browser version carries its place, lens and focus inside. Into models/pub/raw/shots.
#   ./make.sh clip [name]   Scrappy at work and Gravy asleep, filmed picture by picture in the film version (act.py, clip.py), into models/pub/raw/clip. All six shots, or one of them. About two hours. "clip check" only asks whether he runs into anything.
#   ./make.sh look          photographs the browser version: every room, and six window widths. "look spots" goes to random places.
#   ./make.sh kit [folder]  the browser version in small pieces, into models/pub/raw/kit, for the other machines. "walk" does it by itself; python3 work.py finish sends it.
#   ./make.sh serve         opens a local address to walk through it
set -e; cd "$(dirname "$0")"; . ../machine.sh; OUT="$PWD/../../models/pub"; RAW="$OUT/raw"; mkdir -p "$RAW"
blender() { $NICE "$BLENDER" -b --python-exit-code 1 "$@" 2>&1 | { grep -E "Error|Traceback|line [0-9]|^PUB|^CHECK|^photo|^WALK|^WAYS|^BAKE|^GRAVY|^SIMPLE|^PUPPET|^LAMPS|^CLIP|^HIT|^SHOT|^PACK all" || true; }; local failed=${PIPESTATUS[0]}; if (( failed )); then echo "STOPPED: Blender could not finish: $*"; exit 1; fi; }
case "$1" in
  start) if [ ! -x "$BLENDER" ] || [ ! -x "$PY" ] || [ ! -s ../../tools/fonts/IMFeENrm28P.ttf ]; then ../../fetch-tools.sh; . ../machine.sh; fi
        if [ -n "$2" ]; then "$PY" carry.py unpack "$2"; elif "$PY" carry.py news "$RAW/kit"; then "$PY" carry.py unpack "$RAW/kit"; fi
        [ -f ../../models/telescope/telescope.blend ] || { echo "The brass telescope, a minute"; (cd ../props; blender --factory-startup --python telescope.py -- "$PWD/../../models/telescope/telescope.blend"); }
        "$PY" carry.py same gravy || { echo "Gravy asleep, ten minutes and up to 25 GB of memory"; ../gravy/make.sh actor lying; "$PY" carry.py mark gravy; }
        [ "$(cat "$OUT/pictures/_from" 2>/dev/null)" = "$(cksum < pictures.py)" ] || { echo "The posters, a minute"; ./make.sh pictures; }
        "$PY" carry.py same house || { echo "The house, four minutes"; ./make.sh pub; }
        echo; echo "Ready: models/pub/pub.blend is the house as the scripts have it now."
        if "$PY" carry.py same walk; then echo "Ready: the browser version is of this same house. ./make.sh serve shows it."; elif [ -f "$OUT/walk/rooms.json" ]; then echo "The browser version here is of an older house; ./make.sh walk makes it anew."; else echo "No browser version here: bring the kit (python3 work.py start) or make it (./make.sh walk)."; fi ;;
  pictures) mkdir -p "$OUT/pictures"; "$PY" pictures.py ${2:+"${@:2}"}; [ -n "$2" ] || cksum < pictures.py > "$OUT/pictures/_from" ;;
  pub) blender --factory-startup --python build.py -- "$OUT/pub.blend"; "$PY" carry.py mark house ;;
  photo) blender "$OUT/pub.blend" --python shoot.py -- "$RAW" "$2" ${3:-2400} ${4:-200} ;;
  check) blender --factory-startup --python build.py -- "$RAW/check.blend" light; blender "$RAW/check.blend" --factory-startup --python check.py -- ${2:-}; rm "$RAW/check.blend" ;;
  maps) "$PY" maps.py "$RAW" ;;
  walk) for n in plan-cellar plan-bar plan-rooms plan-attic front-evening; do [ -f "$RAW/$n.png" ] || ./make.sh photo $n; done
        W="$RAW/walk"; rm -rf "$W"; mkdir -p "$W"
        blender --factory-startup --python build.py -- "$RAW/light.blend" light & one=$!; blender --factory-startup --python build.py -- "$RAW/simple.blend" simple & two=$!; wait $one; wait $two
        blender "$RAW/light.blend" --python walk.py -- ways "$W"; "$PY" eyes.py "$W"; blender "$RAW/light.blend" --python walk.py -- ready "$W"
        blender "$OUT/pub.blend" --python walk.py -- gravy "$W"; for r in bar back hall toilets kitchen workshop beer miko theirs corridor bath attic street leaf; do blender "$W/walk.blend" --python walk.py -- bake "$W" $r 64; done
        blender --factory-startup --python walk.py -- puppet "$W"; blender --factory-startup --python walk.py -- puppet "$W" simple; blender "$W/walk.blend" --python walk.py -- lamps "$W"
        blender --factory-startup --python walk.py -- pack "$W"; blender "$RAW/simple.blend" --python walk.py -- simple "$W"; "$PY" web.py "$W" "$RAW"; rm -f "$RAW/light.blend" "$RAW/simple.blend"; "$PY" carry.py mark walk; ./make.sh kit ;;
  shot) mkdir -p "$RAW/shots"; blender "$OUT/pub.blend" --python shot.py -- "$2" "$RAW/shots" ${3:-1920} ${4:-200}; echo "In models/pub/raw/shots" ;;
  clip) if [ "$2" = check ]; then blender --factory-startup --python build.py -- "$RAW/check.blend" light; blender "$RAW/check.blend" --python clip.py -- check; rm "$RAW/check.blend"; exit; fi
        n="${2:-shots}"; d="$RAW/clip/$n"; mkdir -p "$d"; blender "$OUT/pub.blend" --python clip.py -- "$d" "$n" 0 1000 1280 96
        command -v ffmpeg >/dev/null && ffmpeg -v error -y -framerate 12 -pattern_type glob -i "$d/*.png" -c:v libx264 -crf 16 -pix_fmt yuv420p -movflags +faststart "$RAW/clip/$n.mp4" && echo "In models/pub/raw/clip/$n.mp4" ;;
  look) "$PY" look.py "${@:2}" ;;
  kit) "$PY" carry.py pack ${2:+"$2"} ;;
  serve) echo "http://localhost:8000"; "$PY" -m http.server -d "$OUT/walk" 8000 ;;
  *) sed -n 2,16p make.sh ;;
esac
