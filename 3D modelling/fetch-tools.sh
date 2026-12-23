#!/bin/bash
# Fetches the free, open-source 3D kit for this folder. Safe to run again:
# it skips what is already there. Nothing here needs an account or costs money.
# ./fetch-tools.sh shapes   also fetches the model that turns a picture into a 3D shape (8 GB)
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
T="$HERE/tools"
mkdir -p "$T/addons" "$T/hdri" "$T/materials"
BLENDER="/Applications/Blender.app/Contents/MacOS/Blender"

echo "== Apps (Homebrew) =="
[ -x "$BLENDER" ] || brew install --cask blender          # Blender, GPL
command -v potrace  >/dev/null || brew install potrace     # bitmap -> vector, GPL
[ -d /Applications/Inkscape.app ] || brew install --cask inkscape   # vector clean-up, GPL

echo "== Blender extensions (extensions.blender.org, all GPL) =="
EXT="looptools,bool_tool,booltron,extra_curve_objectes,extra_mesh_objects,curve_tools,simplify_curves_plus,f2,edit_mesh_tools,material_utilities,ambientcg_material_importer,enhanced_svg,export_curve_as_svg,print3d_toolbox,tissue"
"$BLENDER" --online-mode --command extension install -s -e "$EXT"
# Built into Blender already, only switched on: SVG import, Node Wrangler
"$BLENDER" -b --python-expr "import bpy; [bpy.ops.preferences.addon_enable(module=m) for m in ('io_curve_svg','node_wrangler')]; bpy.ops.wm.save_userpref()" >/dev/null

echo "== Add-ons from GitHub (GPL) =="
clone() { [ -d "$T/addons/$2" ] || git clone --depth 1 "https://github.com/$1.git" "$T/addons/$2"; }
clone ahujasid/mcp-for-blender   mcp-for-blender     # lets Claude drive an open Blender window
clone Poly-Haven/polyhavenassets polyhavenassets     # Poly Haven asset browser (pulls assets on demand)

echo "== Studio lights: Poly Haven HDRIs (CC0) =="
for h in studio_small_09 studio_small_08 brown_photostudio_02 photo_studio_loft_hall; do
  [ -s "$T/hdri/${h}_2k.hdr" ] || curl -sSL -o "$T/hdri/${h}_2k.hdr" "https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/2k/${h}_2k.hdr"
done

echo "== Materials: ambientCG (CC0) =="
for m in Plastic010 Plastic006 Rubber004; do
  if [ ! -d "$T/materials/$m" ]; then
    curl -sSL -o "$T/materials/$m.zip" "https://ambientcg.com/get?file=${m}_2K-JPG.zip" \
      && unzip -q -o "$T/materials/$m.zip" -d "$T/materials/$m" && rm "$T/materials/$m.zip"
  fi
done

echo "== Python libraries for tracing and mesh work (own venv) =="
[ -d "$T/venv" ] || python3 -m venv "$T/venv"
"$T/venv/bin/pip" install -q --upgrade pip
"$T/venv/bin/pip" install -q pillow numpy opencv-python-headless scikit-image shapely svgpathtools trimesh fonttools scipy meshoptimizer

if [ "${1:-}" = shapes ]; then
  echo "== A picture becomes a 3D shape: TripoSG (MIT), 8 GB =="
  G="$T/triposg"; mkdir -p "$G"
  [ -d "$G/code" ] || git clone --depth 1 https://github.com/VAST-AI-Research/TripoSG.git "$G/code"
  [ -d "$G/venv" ] || python3 -m venv "$G/venv"
  "$G/venv/bin/pip" install -q --upgrade pip
  "$G/venv/bin/pip" install -q "torch==2.8.0" "torchvision==0.23.0" "diffusers<0.36" "transformers<4.58" accelerate einops huggingface_hub omegaconf scikit-image scipy trimesh pillow "numpy<2.1" peft jaxtyping typeguard fast-simplification opencv-python-headless
  [ -d "$G/weights/transformer" ] || "$G/venv/bin/python" -c "import sys; from huggingface_hub import snapshot_download; snapshot_download('VAST-AI/TripoSG', local_dir=sys.argv[1], token=False)" "$G/weights"
fi

echo "== Done =="
du -sh "$T"/* 2>/dev/null
