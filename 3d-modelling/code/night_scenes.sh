#!/usr/bin/env bash
# Night run: abstract model (video_to_abstract.sh) for every video in data/scenes, one after the other.
# Order: shortest scene first (scene003, scene002, scene001), per scene s25, glasses, insta360,
# so that complete scenes are finished first. A failed video does not stop the others.
#
# Usage:   code/night_scenes.sh [asset-types.csv]      (default: data/scenes/asset-types.csv)
# Log:     runs/night-<date>.log (one line per step and the total per video)
# 360° settings: FPS=5, detection on the 8 views with pitch 0 and +35 degrees (VIEWS).
cd "$(dirname "$0")/.."
ASSETS=${1:-data/scenes/asset-types.csv}
LOG=runs/night-$(date +%Y%m%d-%H%M).log
echo "night run started $(date '+%F %T'), asset types: $ASSETS" | tee "$LOG"
for SCENE in scene003 scene002 scene001; do
  for DEV in s25 glasses insta360; do
    VIDEO=data/scenes/$SCENE/$DEV/video.mp4
    [ -f "$VIDEO" ] || { echo "$SCENE $DEV: no video, skipped" | tee -a "$LOG"; continue; }
    START=$SECONDS
    echo "=== $SCENE $DEV started $(date +%T)" | tee -a "$LOG"
    if [ "$DEV" = insta360 ]; then
      FPS=5 VIEWS="4 5 6 7 8 9 10 11" code/video_to_abstract.sh "$VIDEO" "$SCENE-$DEV" "$ASSETS" 360 >> "$LOG" 2>&1
    else
      code/video_to_abstract.sh "$VIDEO" "$SCENE-$DEV" "$ASSETS" >> "$LOG" 2>&1
    fi
    STATUS=$?
    echo "=== $SCENE $DEV $([ $STATUS = 0 ] && echo done || echo "FAILED (exit $STATUS)") in $(( (SECONDS - START) / 60 )) min" | tee -a "$LOG"
  done
done
echo "night run finished $(date '+%F %T')" | tee -a "$LOG"
