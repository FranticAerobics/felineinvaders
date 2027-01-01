#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# The engine, from one place. Everything is free and needs no account.
#   ./make.sh setup    once per machine: the Blood language, at the version that was tried
#   ./make.sh build    checks the code, runs its tests and makes web/feline.wasm
#   ./make.sh play     the trial at http://localhost:4180/engine/web/ until you press Ctrl+C; or with your own character: ./make.sh play PATH/TO/HIM.glb
#   ./make.sh look     measures it, and photographs the page at six widths into out/
set -eu
cd "$(dirname "$0")"; HERE="$PWD"; VERSION=0.0.30; PORT=4180
BLOOD="$HERE/tools/blood/blood"; CAT=../big/characters/lime-cat/lime-cat.glb
export BLOOD_TOOLCHAIN=local
[ -d /opt/homebrew/opt/llvm/bin ] && export PATH="/opt/homebrew/opt/llvm/bin:$PATH"
NODE="$(command -v node || echo "$HERE/../3D modelling/tools/bloodlathe/node/bin/node")"
need() { [ -x "$BLOOD" ] && [ "$("$BLOOD" --version | cut -d' ' -f2)" = "$VERSION" ] || { echo "Blood $VERSION is not here yet: ./make.sh setup"; exit 1; }; }
needs_node() { [ -x "$NODE" ] || { echo "This needs Node 22 or newer: https://nodejs.org, or '../3D modelling/fetch-tools.sh characters', which brings one"; exit 1; }; [ -f "$CAT" ] || { echo "The cat is not here yet; Dropbox brings him: python3 ../work.py start"; exit 1; }; }
serve() { python3 -m http.server "$PORT" --bind 127.0.0.1 --directory "$HERE/.." >/dev/null 2>&1 & SERVER=$!; trap 'kill $SERVER 2>/dev/null' EXIT; sleep 1; kill -0 $SERVER 2>/dev/null || { echo "Port $PORT is taken"; exit 1; }; }

case "${1:-}" in
setup)
  case "$(uname -sm)" in
    "Darwin arm64")  N=macos-arm64;  SUM=302e8fa1c7cdf15822870f8c4577eb7fd1f4796f06beedba6f545f2ac55007ed; command -v wasm-ld >/dev/null || HOMEBREW_NO_AUTO_UPDATE=1 brew install llvm lld ;;
    "Linux x86_64")  N=linux-x86_64; SUM=634709a5df3dcea0b6922ad6d48c426cfe92987f1457c4a13e678ab4915cf1ab; command -v wasm-ld >/dev/null || echo "Building also needs: sudo apt install clang lld" ;;
    "Linux aarch64") N=linux-arm64;  SUM=db755c912a1de54152ba1cb7bebcc0cf7266356416df4f29e650df3bae96a387; command -v wasm-ld >/dev/null || echo "Building also needs: sudo apt install clang lld" ;;
    *) echo "It runs on a Mac with Apple silicon and on Linux; on a PC inside Ubuntu (WSL)."; exit 1 ;;
  esac
  mkdir -p tools; F="tools/blood-$VERSION.tar.gz"
  curl -fsSL -o "$F" "https://github.com/anomalyco/blood/releases/download/v$VERSION/blood-$VERSION-$N.tar.gz"
  echo "$SUM  $F" | shasum -a 256 -c - >/dev/null || { echo "Blood did not arrive whole; run this again."; exit 1; }
  if [ -d tools/blood ]; then chmod -R u+w tools/blood; rm -rf tools/blood; fi
  mkdir tools/blood && tar -xzf "$F" -C tools/blood && rm "$F"
  "$BLOOD" pkg fetch; "$BLOOD" --version ;;
build)
  need; "$BLOOD" check game/ && "$BLOOD" lint game/ && "$BLOOD" test game/
  "$BLOOD" build feline.fe_step --target wasm32-unknown-unknown --emit cdylib -o web/feline.wasm; ls -l web/feline.wasm | awk '{print $5 " bytes"}' ;;
play) WHO="${2:-$CAT}"; [ -f "$WHO" ] || { echo "There is no $WHO. The cat comes through Dropbox: python3 ../work.py start"; exit 1; }
  # the page can only see what lies in this repository
  WHO="$(python3 -c 'import os,sys,urllib.parse as u; p=os.path.relpath(os.path.realpath(sys.argv[1]), os.path.realpath("..")); print("" if p.startswith("..") else "/"+u.quote(p))' "$WHO")"; [ -n "$WHO" ] || { echo "Put him into this repository first, for example into big/characters/"; exit 1; }
  serve; echo "http://localhost:$PORT/engine/web/?who=$WHO"; wait $SERVER ;;
look) needs_node; serve; "$NODE" measure.mjs "$CAT" & M=$!; "$NODE" shots.mjs "http://127.0.0.1:$PORT/engine/web/index.html" out; wait $M ;;
*) sed -n '3,8p' "$0" ;;
esac
