#!/bin/zsh
# Reads his likeness out of seven of his own pictures. Only needed again when the pictures or the head change; what comes out (outline.npz, coat.npz) is kept next to form.py.
#   ./likeness.sh read       the cameras, his outline, his strokes, his lamps and the colours of his clay. Twenty minutes, and it builds the head six times.
#   ./likeness.sh compare    the finished model through three of his cameras in his light, and how far apart the colours are: 2 is what an eye can just see.
set -e; cd "${0:h}"; PY="$PWD/../../../tools/venv/bin/python"; RAW="$PWD/../../../models/gravy/raw"; W="$RAW/likeness"; ALL=(cart laptop crates burger bath crumbs lettuce)
blender() { nice ${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender} -b --factory-startup "$@" 2>&1 | { grep -E "Error|Traceback|line [0-9]|^lit|^shot|^thin" || true; } }
py() { "$PY" -W ignore "$@"; }
head() { (cd ..; py form.py .003; py form.py .0015 --head); }
skin() { (cd ..; py fur.py .00125; blender --python thin.py; py paint.py); }
case "$1" in
  read) py crop.py; head; py cameras.py; py outline.py; py views.py; for i in 1 2 3; do (cd ..; py form.py .0025 --head); py refine.py; done; head; py strokes.py; skin; blender --python lamps.py -- "$W/lamps" .5 $ALL; py clay.py "$W/lamps"; (cd ..; py paint.py) ;;
  compare) blender --python look.py -- "$W/look" cart burger crates full; py compare.py "$W/look" cart,burger,crates ;;
  *) sed -n 2,4p "${0:t}" ;;
esac
