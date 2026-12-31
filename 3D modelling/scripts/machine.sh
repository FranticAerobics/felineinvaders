# Read by every make.sh: where Blender and Python are on this machine. A Mac, a PC with Git Bash, or Linux.
KIT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
if [ ! -x "${BLENDER:-}" ]; then
  case "$(uname -s)" in
    Darwin) BLENDER=/Applications/Blender.app/Contents/MacOS/Blender ;;
    MINGW*|MSYS*) BLENDER="$(ls -d "/c/Program Files/Blender Foundation/Blender "*/blender.exe 2>/dev/null | sort -V | tail -1)" ;;
    *) BLENDER="$(command -v blender)" ;;
  esac
fi
PY="$KIT/tools/venv/bin/python"; [ -x "$PY" ] || [ ! -x "$KIT/tools/venv/Scripts/python.exe" ] || PY="$KIT/tools/venv/Scripts/python.exe"
NICE=nice; command -v nice >/dev/null || NICE=
export BLENDER PYTHONUTF8=1
