#!/usr/bin/env bash
# Second night run on the scenes: reuses the frames, poses and floor outlines of the first night run.
#   B. 360°: detection of the high-priority types on the 4 downward views (pano_camera0-3), combined with the
#      8 views of the first run -> asset points from all 12 views     (exp<NNN>-<id>-layout-assets-12views)
#   A. All videos: detection of the lower-priority types (data/scenes/asset-types-low.csv)
#                                                                      (exp<NNN>-<id>-layout-assets-low)
# B runs first (wall sockets near the floor were missed). A failed step does not stop the others.
# Usage: code/night_extra.sh          Log: runs/night-extra-<date>.log
cd "$(dirname "$0")/.."
ENVS=/home/vladi/miniconda3/envs
HIGH=data/scenes/asset-types.csv
LOW=data/scenes/asset-types-low.csv
LOG=runs/night-extra-$(date +%Y%m%d-%H%M).log
next_run() {
  local last
  last=$(ls runs | sed -n 's/^exp\([0-9]\{3\}\).*/\1/p' | sort -n | tail -1)
  echo "runs/exp$(printf '%03d' $((10#${last:-0} + 1)))-$1"
}
newest() { ls -d runs/exp*-"$1" | sort | tail -1; }
assets() {  # assets <outline-run> <detection-run> <id-suffix>
  local out
  out=$(next_run "$3")
  "$ENVS/moge/bin/python" code/methods/layout_assets.py "$1" "$2" --out "$out" 2>&1 | grep -vE "^transform" >> "$LOG"
  echo "$out" >> "$LOG"
}
echo "night extra started $(date '+%F %T')" | tee "$LOG"

for SCENE in scene003 scene002 scene001; do
  ID=$SCENE-insta360
  START=$SECONDS
  echo "=== B $ID downward views started $(date +%T)" | tee -a "$LOG"
  SFM=$(newest "$ID-pano-sfm")
  OLD=$(newest "$ID-pano-sam3")
  VIEWS="0 1 2 3" code/methods/pano_detect.sh "$SFM" "$HIGH" >> "$LOG" 2>&1
  NEW=$(newest "$ID-pano-sam3")
  ALL=$(next_run "$ID-pano-sam3-12views")
  mkdir "$ALL"
  for K in 0 1 2 3; do ln -s "$PWD/$NEW/pano_camera$K" "$ALL/pano_camera$K"; done
  for K in 4 5 6 7 8 9 10 11; do ln -s "$PWD/$OLD/pano_camera$K" "$ALL/pano_camera$K"; done
  printf 'combined detection: pano_camera0-3 from %s, pano_camera4-11 from %s\n' "$NEW" "$OLD" > "$ALL/inputs.txt"
  assets "$(newest "$ID-layout-outline")" "$ALL" "$ID-layout-assets-12views"
  echo "=== B $ID done in $(( (SECONDS - START) / 60 )) min" | tee -a "$LOG"
done

for SCENE in scene003 scene002 scene001; do
  for DEV in s25 glasses insta360; do
    ID=$SCENE-$DEV
    START=$SECONDS
    echo "=== A $ID lower-priority types started $(date +%T)" | tee -a "$LOG"
    if [ "$DEV" = insta360 ]; then
      VIEWS="4 5 6 7 8 9 10 11" code/methods/pano_detect.sh "$(newest "$ID-pano-sfm")" "$LOW" >> "$LOG" 2>&1
      DET=$(newest "$ID-pano-sam3")
    else
      DET=$(next_run "$ID-sam3-low")
      mkdir "$DET"
      ln -s "$PWD/$(newest "$ID-sam3")/frames" "$DET/frames"
      printf 'frames: %s\nasset types: %s\n' "$(newest "$ID-sam3")/frames" "$LOW" > "$DET/inputs.txt"
      GPUS="0 1" "$ENVS/sam3/bin/python" code/methods/sam3_video.py "$DET/frames" "$LOW" "$DET" > "$DET/run.log" 2>&1
    fi
    assets "$(newest "$ID-layout-outline")" "$DET" "$ID-layout-assets-low"
    echo "=== A $ID done in $(( (SECONDS - START) / 60 )) min" | tee -a "$LOG"
  done
done
echo "night extra finished $(date '+%F %T')" | tee -a "$LOG"
