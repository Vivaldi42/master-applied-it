# Code

Current system: `architecture/architecture.md`. Open work: `next_steps.md`. The counting pipeline used until exp051 is described in `architecture/pipeline-design.md` (outdated) and `architecture/method-1-sam3.md`.

## Layout

| Path | Content |
|---|---|
| `video_to_3d.sh` | One command from video to marked splat and browser viewer |
| `run_pipeline.py` | Frame extraction and detection (counting pipeline until exp051, now step 1 of `video_to_3d.sh`) |
| `methods/sam3_video.py`, `methods/yoloe_video.py` | Detection and tracking with SAM 3 or YOLOE |
| `methods/colmap_sparse.sh` | Camera poses and sparse 3D points with COLMAP |
| `methods/splat.sh` | Gaussian splat with Nerfstudio Splatfacto |
| `methods/mark_asset.py` | Marking of the asset points, one asset per track |
| `methods/locate.py` | Asset centres in metres from two clicked points and a tape distance |
| `viewer/make_viewer.py`, `viewer/index.html`, `viewer/lib/` | Browser viewer with numbered dots |
| `viewer/gallery.py`, `viewer/gallery.csv` | Viewers of all rooms on one page |
| `methods/layout_shell.py`, `methods/layout_outline.py` | Abstract model: floor, ceiling and rectilinear room outline from COLMAP poses and MoGe-2 depth (conda env `moge`) |
| `methods/layout_assets.py` | Abstract model: one point and one photo per detected asset, counts per type, room scan `cloud.bin` |
| `methods/layout_splat.py` | Abstract model: adds a Gaussian splat of the same video to the viewer (optional) |
| `methods/pano_sfm.py`, `methods/pano_detect.sh` | 360° video: COLMAP poses of 12 perspective views per frame (conda env `colmap360`); SAM 3 per view direction |
| `video_to_abstract.sh` | One command from video (normal or 360°) to the abstract model and browser viewer |
| `viewer/room.html` | Abstract model viewer: room scan with cut height, walls, outline, asset points with label, photo and list per type, optional splat |
| `night_scenes.sh`, `night_extra.sh` | Batch runs of `video_to_abstract.sh` on all scene videos (high-priority types; 360° downward views and lower-priority types) |
| `score_counts.py` | Counts of each `layout-assets` run against `ground-truth.csv`; upper-bound precision and recall (`results/scenes-counts.csv`, `scenes-scores.csv`) |
| `score_manual.py` | Precision and recall from the hand-labelled points in `results/manual-check.csv` (`results/manual-scores.csv`) |
| `methods/colmap.sh`, `colmap.md` | Paused: dense COLMAP reconstruction of exp001 |

## Abstract model pipeline

```
cd /mnt/ssd/vladi/master-applied-it/3d-modelling
code/video_to_abstract.sh data/scenes/scene001/s25/video.mp4 scene001-s25 data/scenes/asset-types.csv normal
FPS=5 VIEWS="4 5 6 7 8 9 10 11" code/video_to_abstract.sh data/scenes/scene001/insta360/video.mp4 scene001-insta360 data/scenes/asset-types.csv 360
python code/score_counts.py
python code/score_manual.py
```

The script calls the conda environments `sam3`, `colmap360` and `moge` directly. Viewer: `cd runs/<expNNN>-<scene>-<device>-layout-assets && python -m http.server 18431`. Design and results: `architecture/abstract-model-floor.md`.

## 3D pipeline

```
code/video_to_3d.sh room002
```

Settings and viewing: Section 2 of `architecture/architecture.md`.

## Counting pipeline (until exp051)

Each room folder contains `video.mp4`, `asset-types.csv` and `ground-truth.csv`. `data/rooms.csv` gives a short description of each room (columns `room,description`). The room ID stays the folder and run name.

```
conda activate sam3
cd /mnt/ssd/vladi/master-applied-it/3d-modelling
python code/run_pipeline.py sam3 room002
```

The run folder `runs/exp<NNN>-<room>-<method>/` receives the next free number. It contains `inputs/` (copies of the asset types and the ground truth), `counts.csv`, `evaluation.csv`, `timing.csv` (time per step) and `run.log`. To test other asset types, add `--assets <file>`.

## Add a method

1. Write a program that is called as `<program> <frames-dir> <asset-types.csv> <run-dir>` and writes `<run-dir>/counts.csv` with the columns `asset,count`.
2. Add its command to `METHODS` in `run_pipeline.py`.
