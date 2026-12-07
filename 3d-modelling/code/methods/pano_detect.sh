#!/usr/bin/env bash
# SAM 3 detection on the perspective views of a 360° video (output of pano_sfm.py).
# Each view direction (pano_camera<k>) is treated as its own video, so SAM 3 can track objects over time.
#
# Usage:   code/methods/pano_detect.sh <pano-sfm-run> <asset-types.csv>
# Example: code/methods/pano_detect.sh runs/exp285-insta360-pano-sfm data/insta360/asset-types.csv
# Output:  runs/exp<NNN>-<capture>-pano-sam3/pano_camera<k>/   output of sam3_video.py per view direction
set -euo pipefail
cd "$(dirname "$0")/../.."
SFM=${1%/}
ASSETS=$2
PYTHON=/home/vladi/miniconda3/envs/sam3/bin/python
CAPTURE=$(basename "$SFM" | sed -E 's/^exp[0-9]{3}-(.*)-pano-sfm$/\1/')
LAST=$(ls runs | sed -nE 's/^exp([0-9]{3}).*/\1/p' | sort -n | tail -1)
RUN=runs/exp$(printf %03d $((10#$LAST + 1)))-$CAPTURE-pano-sam3
mkdir "$RUN"
echo "Run: $RUN"
printf 'pano-sfm run: %s\nasset types: %s\nviews: %s\ngit commit: %s\n' "$SFM" "$ASSETS" "${VIEWS:-all}" "$(git rev-parse --short HEAD)" > "$RUN/inputs.txt"
START=$(date +%s)
# VIEWS: view directions to use, e.g. "4 5 6 7 8 9 10 11" (pitch 0 and +35 degrees; default: all 12).
# pycolmap order: pano_camera0-3 pitch -35 (floor), 4-7 pitch 0, 8-11 pitch +35 (ceiling).
for VIEW in "$SFM"/images/pano_camera*; do
  K=$(basename "$VIEW")
  if [ -n "${VIEWS:-}" ] && ! [[ " $VIEWS " == *" ${K#pano_camera} "* ]]; then continue; fi
  echo "== $K"
  "$PYTHON" code/methods/sam3_video.py "$VIEW" "$ASSETS" "$RUN/$K" > "$RUN/$K.log" 2>&1 || echo "$K: FAILED, see $RUN/$K.log"
done
echo "seconds,$(( $(date +%s) - START ))" > "$RUN/timing.csv"
