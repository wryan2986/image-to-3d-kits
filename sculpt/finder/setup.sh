#!/usr/bin/env bash
# ./finder/setup.sh   once, on Windows (in Git Bash) or Linux: the finder of faces and hands, for `human man|woman` and `human hand`. A Mac does not need it.
# It loads Google MediaPipe (Apache 2.0) with pip and two model files from Google, about 60 MB in all, into this folder only. Needs Python 3.9 to 3.12.
cd "$(dirname "$0")" || exit 1
for p in "$KIT_FINDER_PYTHON" "py -3.12" "py -3.11" python3.12 python3.11 python3.10 python3 python; do [[ -n "$p" ]] && $p -c 'import sys;sys.exit(not (3,9)<=sys.version_info[:2]<=(3,12))' >/dev/null 2>&1 && { P="$p"; break; }; done
[[ -n "$P" ]] || { echo "STOP: no Python 3.9 to 3.12 found. Install one, or name it: KIT_FINDER_PYTHON=/path/to/python ./finder/setup.sh"; exit 1; }
$P -m venv env || exit 1; E=env/bin/python; [[ -f env/Scripts/python.exe ]] && E=env/Scripts/python.exe
"$E" -m pip install --quiet mediapipe numpy || { echo "STOP: MediaPipe could not be installed"; exit 1; }
g=https://storage.googleapis.com/mediapipe-models
curl -fsSL -o face_landmarker.task $g/face_landmarker/face_landmarker/float16/latest/face_landmarker.task && curl -fsSL -o hand_landmarker.task $g/hand_landmarker/hand_landmarker/float16/latest/hand_landmarker.task || { echo "STOP: the model files could not be loaded"; exit 1; }
"$E" -c 'import mediapipe' && echo "READY: faces and hands can be found now"
