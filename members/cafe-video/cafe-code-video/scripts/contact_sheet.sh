#!/bin/sh
# Contact sheet of a video: one frame every STEP seconds, tiled with timestamps.
# usage: sh contact_sheet.sh VIDEO OUT.jpg [STEP_SECONDS=1] [COLUMNS=5] [THUMB_WIDTH=384]
set -e
V=$1; OUT=$2; STEP=${3:-1}; COLS=${4:-5}; TW=${5:-384}
[ -f "$V" ] || { echo "usage: contact_sheet.sh VIDEO OUT.jpg [STEP] [COLS] [THUMB_W]"; exit 1; }
DUR=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$V")
# Pick a Python 3 that actually runs. A Microsoft Store `python3` stub sits on PATH, exits 0 and
# prints nothing, so probe for output instead of trusting `command -v` or the exit code.
if [ -z "$PYTHON" ]; then
  for c in python3 python; do
    if [ "$("$c" -c 'import sys;print(sys.version_info[0])' 2>/dev/null)" = "3" ]; then PYTHON=$c; break; fi
  done
fi
[ -n "$PYTHON" ] || { echo "no working Python 3 on PATH; set PYTHON=/path/to/python" >&2; exit 2; }
N=$("$PYTHON" -c "import math;print(max(1,math.ceil(float('$DUR')/float('$STEP'))))")
ROWS=$(( (N + COLS - 1) / COLS ))
ffmpeg -v error -y -i "$V" -vf "fps=1/$STEP,scale=$TW:-2,drawtext=text='%{pts\:hms}':x=6:y=6:fontsize=18:fontcolor=yellow:box=1:boxcolor=black@0.6,tile=${COLS}x${ROWS}:padding=4:color=gray" -frames:v 1 -q:v 3 "$OUT"
echo "wrote $OUT ($N frames, ${COLS}x${ROWS})"
