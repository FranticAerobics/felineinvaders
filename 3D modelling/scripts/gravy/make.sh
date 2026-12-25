#!/bin/zsh
# Gravy the capybara: from nothing but numbers to a clay figure.
#   ./make.sh quick    a rough one and one small picture, raw/quick.png. Two minutes.
#   ./make.sh film     the real one: 4.4 million points, models/gravy/gravy.blend, nine pictures of 2400 pixels in raw/pictures and smaller ones in angles/. A quarter of an hour.
#   ./make.sh page     after film: the light one with the strokes drawn on, and a page he can be turned round on, models/gravy/page. Five minutes.
set -e; cd "$(dirname "$0")"; PY="$PWD/../../tools/venv/bin/python"; OUT="$PWD/../../models/gravy"; mkdir -p "$OUT/raw"
blender() { nice /Applications/Blender.app/Contents/MacOS/Blender -b "$@" 2>&1 | { grep -E "Error|Traceback|Saved|wrote" || true; } }
case "$1" in
  quick) "$PY" form.py .004; "$PY" -W ignore fur.py; blender --factory-startup --python render.py -- "$OUT/raw" hero --size 900 --samples 48; mv "$OUT/raw/hero.png" "$OUT/raw/quick.png" ;;
  film) "$PY" form.py .002; "$PY" -W ignore fur.py; blender --factory-startup --python render.py -- "$OUT/raw/pictures" --size 2400 --blend "$OUT/gravy.blend"; "$PY" -c "
import sys
from pathlib import Path
from PIL import Image
out = Path(sys.argv[1]); (out / 'angles').mkdir(exist_ok=True)
for f in (out / 'raw' / 'pictures').glob('*.png'): im = Image.open(f).convert('RGB'); im.thumbnail((1800, 1800), Image.LANCZOS); im.save(out / 'angles' / (f.stem + '.jpg'), quality=90, optimize=True, progressive=True)" "$OUT" ;;
  page) blender "$OUT/gravy.blend" --python web.py; blender "$OUT/gravy.blend" --python ground.py; mkdir -p "$OUT/page"; cp "$OUT/gravy-web.glb" "$OUT/raw/ground.jpg" "$OUT"/angles/*.jpg "$OUT/page/"; cp ../../viewer/gravy.html "$OUT/page/index.html"; echo "python3 -m http.server -d '$OUT/page' 8000, then open http://localhost:8000" ;;
  *) sed -n 2,5p "$0" ;;
esac
