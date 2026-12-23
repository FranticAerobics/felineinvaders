#!/bin/zsh
# The Feline Invaders logo: from the flat sheet to a solid thing.
#   ./make.sh page    the light one, for the website: docs/logo.bin (39,000 points, 235 KB), the still pictures, the icons, the card. Half a minute.
#   ./make.sh film    the heavy one, for pictures and films: 12 million points in models/feline-invaders/raw/parts, then five pictures (also in angles/ and as a PDF). Ten minutes and some 600 MB.
#   ./make.sh shot <name> <size> <samples> <nod,turn> [--from=page] [--zoom=] [--at=x,y]    one picture -> models/feline-invaders/raw/<name>.png
set -e; cd "$(dirname "$0")"; PY="$PWD/../../tools/venv/bin/python"; RAW="$PWD/../../models/feline-invaders/raw"; export OMP_NUM_THREADS=2
blender() { nice /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python "$@" 2>&1 | { grep -E "Error|Traceback|line [0-9]|DONE" || true; } }
shot() { local n=$1 s=$2 k=$3 t=$4; shift 4; blender render.py -- $n.png --size $s --samples $k --turn=$t "$@"; "$PY" -c "
import numpy as np, os, sys
from PIL import Image
os.chdir(sys.argv[1]); n=sys.argv[2]; a=np.load(n+'.png.npy'); Image.fromarray((np.clip(a,0,1)*255+.5).astype(np.uint8)).save(n+'.png'); os.remove(n+'.png.npy')" "$RAW" $n; }
angles() { "$PY" -c "
import glob, os, sys
from PIL import Image
os.chdir(sys.argv[1]); Image.open('raw/1-front.png').save('render.png')
for f in sorted(glob.glob('raw/[1-5]-*.png')): Image.open(f).convert('RGBa').resize((1400, 1400), Image.LANCZOS).convert('RGBA').save(f.replace('raw', 'angles'), optimize=True)" "$RAW/.."; "$PY" ../angles_pdf.py feline-invaders; }
flat() { nice "$PY" -W ignore trace.py > /dev/null; nice "$PY" -W ignore layers.py > /dev/null; }
case "$1" in
  page) flat; nice "$PY" -W ignore page.py | tail -1; blender bake.py; "$PY" pack.py | head -1; "$PY" -W ignore icon.py | tail -1; "$PY" stills.py ;;
  film) flat; nice "$PY" -W ignore volumes.py .7; for v in "1-front 0,0" "2-from-the-left 6,-26" "3-from-the-right 4,26" "4-from-below -14,-12" "5-from-above 20,14"; do shot ${v% *} 2000 256 ${v#* }; done; angles ;;
  shot) shift; shot "$@" ;;
  *) sed -n 2,5p "$0" ;;
esac
