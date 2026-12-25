#!/bin/zsh
# From the finished form to the actor: skin, face, coat, bones. About three minutes.
set -e; cd "${0:h}"; PY=../../tools/venv/bin/python; B=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}
$PY -W ignore skin.py; $B -b --factory-startup --python light_skin.py 2>&1 | grep -E "^skin|^air|Error"; $PY -W ignore face.py; $PY -W ignore groom.py ${1:-1}; $B -b --factory-startup --python actor.py -- save 2>&1 | grep -E "saved|bones|Error|line [0-9]"
