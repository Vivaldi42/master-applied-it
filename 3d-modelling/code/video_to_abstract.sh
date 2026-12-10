#!/usr/bin/env bash
# One command: video -> abstract model (floor outline + one point and photo per asset) -> browser viewer.
#
# Usage:   code/video_to_abstract.sh <video> <capture-id> <asset-types.csv> [normal|360]
# Example: code/video_to_abstract.sh data/scenes/scene001/glasses/video.mp4 scene001-glasses data/scenes/scene001/asset-types.csv
#          code/video_to_abstract.sh data/scenes/scene001/insta360/video.mp4 scene001-insta360 data/scenes/scene001/asset-types.csv 360
# Data: data/scenes/<scene>/<device>/video.mp4, one row per video in data/scenes.csv. Run ID: <scene>-<device>.
#
# Steps (each step gets its own run folder with the next free number):
#   normal video (smartphone, glasses)
#     1. frames + detection  FFmpeg 10 fps + sam3_video.py         exp<NNN>-<id>-sam3          (GPUs 0 and 1, in parallel with 2)
#     2. poses               methods/colmap_sparse.sh, every 4th   exp<NNN>-<id>-colmap-sparse (GPU 0)
#   360° video (equirectangular MP4)
#     1. poses               methods/pano_sfm.py (12 views/frame)  exp<NNN>-<id>-pano-sfm      (CPU)
#     2. detection           methods/pano_detect.sh                exp<NNN>-<id>-pano-sam3     (in parallel with 3)
#   both
#     3. floor and ceiling   methods/layout_shell.py (MoGe-2)      exp<NNN>-<id>-layout-shell
#     4. floor outline       methods/layout_outline.py             exp<NNN>-<id>-layout-outline
#     5. asset points        methods/layout_assets.py + viewer     exp<NNN>-<id>-layout-assets
# Settings for 360° video (environment variables): FPS panoramas per second [10];
#   VIEWS view directions for detection, e.g. "4 5 6 7 8 9 10 11" [all 12].
# The total time is written to the last run folder (pipeline-seconds.txt).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
VIDEO=$1
ID=$2
ASSETS=$3
MODE=${4:-normal}
ENVS=/home/vladi/miniconda3/envs
START=$SECONDS

next_run() {  # next_run <suffix>: path of the next free run folder (not created)
  local last
  last=$(ls runs | sed -n 's/^exp\([0-9]\{3\}\).*/\1/p' | sort -n | tail -1)
  echo "runs/exp$(printf '%03d' $((10#${last:-0} + 1)))-$ID-$1"
}
newest() { ls -d runs/exp*-"$ID-$1" | sort | tail -1; }

if [ "$MODE" = normal ]; then
  echo "##### 1. Frames and detection"
  DET=$(next_run sam3)
  mkdir -p "$DET/frames"
  ffmpeg -loglevel error -i "$VIDEO" -vf "fps=10,scale='min(iw,1920)':-2" -q:v 2 -start_number 0 "$DET/frames/%05d.jpg"
  printf 'video: %s\nframes: fps 10, at most 1920 px wide\nasset types: %s\ngit commit: %s\n' \
    "$VIDEO" "$ASSETS" "$(git rev-parse --short HEAD)" > "$DET/inputs.txt"
  echo "$DET: $(ls "$DET/frames" | wc -l) frames"
  GPUS="0 1" "$ENVS/sam3/bin/python" code/methods/sam3_video.py "$DET/frames" "$ASSETS" "$DET" > "$DET/run.log" 2>&1 &
  DET_PID=$!
  echo "##### 2. Camera poses (COLMAP, every 4th frame, exhaustive matching)"
  code/methods/colmap_sparse.sh "$ID" "$DET/frames" 4 exhaustive > /dev/null
  POSES=$(newest colmap-sparse)
  cat "$POSES/models.txt" || true
  wait "$DET_PID"
  echo "detection: $(tail -n +2 "$DET/counts.csv" | tr '\n' ' ')"
else
  echo "##### 1. Camera poses (360°)"
  "$ENVS/colmap360/bin/python" code/methods/pano_sfm.py "$VIDEO" "$ID" --fps "${FPS:-10}" 2>&1 | grep -E "^Run|^model|panoramas$"
  POSES=$(newest pano-sfm)
  echo "##### 2. Detection on the 12 view directions (background)"
  code/methods/pano_detect.sh "$POSES" "$ASSETS" > /dev/null 2>&1 &
  DET_PID=$!
  sleep 5
  DET=$(newest pano-sam3)
fi

echo "##### 3. Floor and ceiling"
"$ENVS/moge/bin/python" code/methods/layout_shell.py "$POSES" 2>&1 | grep -E "^Run|scale"
echo "##### 4. Floor outline"
"$ENVS/moge/bin/python" code/methods/layout_outline.py "$(newest layout-shell)" 2>&1 | grep -E "^Run|^layout"
if [ "$MODE" = 360 ]; then wait "$DET_PID"; fi
echo "##### 5. Asset points and viewer"
"$ENVS/moge/bin/python" code/methods/layout_assets.py "$(newest layout-outline)" "$DET" 2>&1 | grep -vE "^transform"
OUT=$(newest layout-assets)
echo "$((SECONDS - START))" > "$OUT/pipeline-seconds.txt"
echo "Done in $(( (SECONDS - START) / 60 )) min. Viewer: cd $OUT && python -m http.server 18431"
