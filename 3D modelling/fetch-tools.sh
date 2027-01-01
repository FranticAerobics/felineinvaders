#!/bin/bash
# Fetches the free, open-source 3D kit for this folder. Safe to run again:
# it skips what is already there. Nothing here needs an account or costs money.
# ./fetch-tools.sh shapes   also fetches the model that turns a picture into a 3D shape (8 GB)
# ./fetch-tools.sh textures   fetches only Patina, which makes textures from a short text
# ./fetch-tools.sh characters   fetches only Bloodlathe, which makes a walking character from drawings
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
T="$HERE/tools"
mkdir -p "$T/addons" "$T/hdri" "$T/materials"
. "$HERE/scripts/machine.sh"

if [ "${1:-}" = textures ]; then
  echo "== Textures from a short text: Patina 1.1.0 (Apache 2.0) =="
  G="$T/patina"; mkdir -p "$G"; COMMIT=57d4a6267250df38dd616475400ac840df983fdc      # the version that was read and tried
  [ -d "$G/src" ] || git -c advice.detachedHead=false clone -q --branch v1.1.0 --depth 1 https://github.com/Kim2091/patina-toolset "$G/src"
  [ "$(git -C "$G/src" rev-parse HEAD)" = "$COMMIT" ] || { echo "Not the version that was tried; look at it first."; exit 1; }
  [ -x "$G/uv/bin/uv" ] || { python3 -m venv "$G/uv" && "$G/uv/bin/pip" install -q uv; }
  (cd "$G/src" && UV_CACHE_DIR="$G/cache" UV_PYTHON_INSTALL_DIR="$G/python" UV_PYTHON_PREFERENCE=only-managed "$G/uv/bin/uv" sync -q --frozen --no-dev) || exit 1
  rm -rf "$G/cache"; du -sh "$G"; exit
fi

if [ "${1:-}" = characters ]; then
  echo "== Drawings become a walking character: Bloodlathe (MIT) =="
  G="$T/bloodlathe"; mkdir -p "$G/home" "$HERE/../big/characters"; COMMIT=34feecd1b84624cb66fd343c4a77a8f2ca7a5df5; NODE=v24.24.0      # the versions that were tried
  case "$(uname -sm)" in
    "Darwin arm64")  N=darwin-arm64; SUM=a729e07b7a04780eaf657544ab0a6d6c25a64a06f835cbc4caf50d9fe4126e14 ;;
    "Linux x86_64")  N=linux-x64;    SUM=dde10a3a9dc4b3a942ecd0aef322dd9ed3ad869eebe7988cfba8101efd6ea937 ;;
    "Linux aarch64") N=linux-arm64;  SUM=b6f6681e3560e4d61ffbcd6686e25640624276f4b6b28015647bbeee0fb9a5a8 ;;
    *) echo "It runs on a Mac with Apple silicon and on Linux; on a PC inside Ubuntu (WSL)."; exit 1 ;;
  esac
  if [ ! -x "$G/node/bin/node" ]; then
    curl -sSfL -o "$G/node.tar.gz" "https://nodejs.org/dist/$NODE/node-$NODE-$N.tar.gz" && echo "$SUM  $G/node.tar.gz" | shasum -a 256 -c - >/dev/null || { echo "Node did not arrive whole; run this again."; exit 1; }
    mkdir -p "$G/node" && tar -xzf "$G/node.tar.gz" -C "$G/node" --strip-components 1 && rm "$G/node.tar.gz" || exit 1
  fi
  if [ ! -d "$G/src" ]; then
    rm -rf "$G/new"; git init -q "$G/new" && git -C "$G/new" fetch -q --depth 1 https://github.com/Sstobo/bloodlathe "$COMMIT" && git -C "$G/new" -c advice.detachedHead=false checkout -q FETCH_HEAD \
      && git -C "$G/new" apply "$HERE/scripts/characters/big-heads.patch" && ln -s ../../../../../big/characters "$G/new/studio/creatures" && mv "$G/new" "$G/src" || exit 1
  fi
  "$HERE/scripts/characters/bloodlathe" setup || exit 1
  du -sh "$G"; exit
fi

echo "== Apps =="
if [ "$(uname -s)" = Darwin ]; then
  [ -x "$BLENDER" ] || brew install --cask blender          # Blender, GPL
  command -v potrace  >/dev/null || brew install potrace     # bitmap -> vector, GPL
  [ -d /Applications/Inkscape.app ] || brew install --cask inkscape   # vector clean-up, GPL
elif [ ! -x "$BLENDER" ] && command -v winget >/dev/null; then winget install -e --id BlenderFoundation.Blender
fi
. "$HERE/scripts/machine.sh"
[ -x "$BLENDER" ] || { echo "Blender 5.3 is missing: https://www.blender.org/download/ (or say where it is: BLENDER=/path/to/blender ./fetch-tools.sh)"; exit 1; }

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

echo "== Old typefaces for signs and posters: Google Fonts (Open Font License; Special Elite: Apache 2.0) =="
mkdir -p "$T/fonts"
for f in imfellenglish/IMFeENrm28P imfellenglish/IMFeENit28P imfellenglishsc/IMFeENsc28P abrilfatface/AbrilFatface-Regular rye/Rye-Regular bevan/Bevan-Regular unifrakturcook/UnifrakturCook-Bold caveatbrush/CaveatBrush-Regular playfairdisplaysc/PlayfairDisplaySC-Black oldstandardtt/OldStandard-Regular oldstandardtt/OldStandard-Bold specialelite/SpecialElite-Regular; do
  kind=ofl; [ "${f%%/*}" = specialelite ] && kind=apache
  [ -s "$T/fonts/${f##*/}.ttf" ] || curl -sSfL -o "$T/fonts/${f##*/}.ttf" "https://raw.githubusercontent.com/google/fonts/main/$kind/$f.ttf"
done

echo "== Python libraries for tracing and mesh work (own venv) =="
[ -d "$T/venv" ] || python3 -m venv "$T/venv" || python -m venv "$T/venv"
. "$HERE/scripts/machine.sh"
"$PY" -m pip install -q --upgrade pip
"$PY" -m pip install -q -r "$HERE/requirements.txt" || { echo "This Python has other versions; that is fine for everything but Gravy's strands, which may differ by a hair."; "$PY" -m pip install -q $(sed -e '/^#/d' -e 's/==.*//' "$HERE/requirements.txt"); }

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
