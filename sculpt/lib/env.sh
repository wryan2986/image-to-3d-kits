# finds Blender, Python and ImageMagick on a Mac, on Linux and on Windows (Git Bash). Read in by every script here.
# Set them yourself if they lie elsewhere: KIT_BLENDER, KIT_PYTHON (any Python 3.9 or newer)
export PYTHONUTF8=1
if [[ -z "$KIT_BLENDER" ]]; then
  KIT_BLENDER="$(command -v blender || true)"
  if [[ -z "$KIT_BLENDER" ]]; then for b in /Applications/Blender.app/Contents/MacOS/Blender "/c/Program Files/Blender Foundation/"Blender*/blender.exe; do [[ -f "$b" ]] && KIT_BLENDER="$b"; done; fi
fi
[[ -n "$KIT_BLENDER" ]] || { echo "STOP: Blender was not found. Install Blender 5, or set KIT_BLENDER to its program file"; exit 1; }
if [[ -z "$KIT_PYTHON" ]]; then
  for p in python3 python; do "$p" -c 'import sys;sys.exit(sys.version_info<(3,9))' >/dev/null 2>&1 && { KIT_PYTHON="$p"; break; }; done # the python3 of a fresh Windows is only a sign to the shop
  if [[ -z "$KIT_PYTHON" ]]; then for p in "$(dirname "$KIT_BLENDER")"/*/python/bin/python.exe; do [[ -f "$p" ]] && KIT_PYTHON="$p"; done; fi
fi
[[ -n "$KIT_PYTHON" ]] || { echo "STOP: Python 3.9 or newer was not found. Install it, or set KIT_PYTHON"; exit 1; }
command -v magick >/dev/null || { echo "STOP: ImageMagick 7 was not found (the command magick)"; exit 1; }
export KIT_BLENDER KIT_PYTHON
full() { local d; d="$(cd "$(dirname "$1")" 2>/dev/null && pwd)" && echo "$d/$(basename "$1")" || echo "$1"; }
