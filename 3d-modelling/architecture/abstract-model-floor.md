# Abstract Model Prototype: Architecture

Status: 10-12-2026. Pipeline built and tested on three scenes with three devices (Section 5).

## 1. Purpose

The prototype converts one walk-through video of a building floor into an abstract model: a rough floor outline and one point per asset with a photo. Rooms and boxes are later steps. It runs on premises. It is compared with OpenSpace, the product the stakeholder uses now.

```mermaid
flowchart LR
    V[/"Video of one floor"/] --> P["Prototype<br>on premises"]
    P --> M[/"Abstract model<br>floor outline, asset points + photo"/]
    M --> B["Browser viewer"]
    M --> C{"Comparison<br>with OpenSpace"}
```

## 2. Benchmark: OpenSpace

| Aspect | OpenSpace | Source |
|---|---|---|
| Capture | 360° camera on a hard hat while walking; also smartphone and drone | [openspace.ai](https://www.openspace.ai/?p=21) |
| Location of the images | Mapped automatically onto an uploaded floor plan | [openspace.ai](https://www.openspace.ai/?p=21) |
| Main output | 360° photo walk-through per date, side-by-side over time, comparison with BIM | [openspace.ai](https://www.openspace.ai/?p=21) |
| 3D | Point cloud computed from the 360° video; detected objects can be placed in it | [openspace.ai/the-tech](https://openspace.ai/the-tech) (search excerpt) |
| Progress tracking | AI analysis of the images with human verification | [openspace.ai](https://www.openspace.ai/products/clearsight/) |
| Hosting | Cloud service on Amazon Web Services; regional data storage in US, EU, UK, AU, CA, JP, KSA, SG. No on-premises option found. | [Trust Center](https://security.openspace.ai/), [Owners page](https://www.openspace.ai/solutions/owners/) |
| Maintenance assets | Not recognised and not used for maintenance (stakeholder statement) | `3d-modelling-backup-11-11-2026/old-repo-projects-fhict/heijmans.md` |

## 3. Requirements

| # | Requirement | Refines (background research document) | Source |
|---|---|---|---|
| A1 | Input: one walk through one floor, recorded as one clip; the walk ends where it started | R4 | Stakeholder, decisions 53 and 64 |
| A2 | Output: rough floor outline. Rooms ("room 1", "room 2") are a later step | R2 (relaxed) | Stakeholder 05-12, decision 62 |
| A3 | Assets: fire extinguisher, fire hose reel, emergency exit sign, security camera, interior door, light switch, wall socket (`data/scenes/asset-types.csv`); one point and one photo each; boxes are a later step. Ceiling lights are detected but not scored; office chair, computer monitor and potted plant are not scored | R1 | `problem-analysis.md` Section 6, decisions 75, 76 and 78 |
| A4 | Asset list: type, count per floor and relative position of each asset. No real-world scale, because the abstract model serves a fast inspection | R1, R2 (relaxed) | Stakeholder 07-12, decision 63 |
| A5 | Small storage size of the model | - | Stakeholder 05-12 |
| A6 | Processing on premises; no cloud service | R3 | `problem-analysis.md` Section 7.2, `project_plan.md` |
| A7 | Only the video as input; no floor plan | R4 | Decision 54 |
| A8 | Models and code licensed for commercial use | - | Decision 54 |
| A9 | View in a browser | - | Stakeholder 05-12 |
| A10 | Devices: Insta360 X6 (360°), Samsung Galaxy S25 (smartphone) and Ray-Ban Meta glasses; each records the same walk | R4, criterion C7 | Decisions 60 and 66 |
| A11 | Processing time from video to model, measured per device | R5, criterion C5 | - |

## 4. Design

One command runs all steps: `code/video_to_abstract.sh <video> <scene>-<device> data/scenes/asset-types.csv [normal|360]`.

```mermaid
flowchart LR
    V[/"Video<br>S25, glasses or 360°"/] --> F["1 Frames<br>FFmpeg; 360°: perspective views"]
    F --> P["2 Camera poses<br>COLMAP"]
    F --> D["3 Detection<br>SAM 3, one process per type"]
    P --> A["4 Asset positions<br>ray intersection per track"]
    D --> A
    P --> O["5 Floor outline<br>MoGe-2 depth"]
    A --> M[/"room.json + photos"/]
    O --> M
    M --> W["6 Browser viewer"]
```

| Step | Method | Code | Status |
|---|---|---|---|
| 1 Frames | FFmpeg, 10 fps, at most 1920 px wide; 360°: 5 fps, 12 perspective views per frame (4 down, 4 level, 4 up) | `video_to_abstract.sh`, `pano_sfm.py` | Tested on 9 scene videos |
| 2 Camera poses | Normal: COLMAP sparse, every 4th frame. 360°: pycolmap global mapper (decision 71) | `colmap_sparse.sh`, `pano_sfm.py` | 360°: all frames posed; S25 and glasses: 66 % to 95 % |
| 3 Detection | SAM 3, one process per asset type; 360°: per view direction, views 4 to 11 | `sam3_video.py`, `pano_detect.sh` | Tested on 9 scene videos |
| 4 Asset positions | Least-squares point closest to the rays through the box centres of a track; merge within 0.5 m (decision 72) | `layout_assets.py` | Tested on 9 scene videos |
| 5 Floor outline | MoGe-2 depth fused with the COLMAP poses, rectilinear outline | `layout_shell.py`, `layout_outline.py` | Runs; floor areas differ strongly between devices of the same scene |
| 6 Viewer | Room scan, outline, one point per asset, photo on click, count list | `room.html` | Works on all 9 scene videos |

## 5. Experiments

| # | Input | Goal | Measure | Result |
|---|---|---|---|---|
| E1 | S25, student house floor | Steps 1 to 6 end to end | Model in the viewer | Done (exp283) |
| E2 | Insta360 X6, same walk | 360° frames into COLMAP | Share of frames with a pose | Done: all frames posed with the global mapper (decision 71) |
| E3 | Ray-Ban Meta, same walk | Glasses video | Same as E2 | Done (exp312) |
| E4 | Three scenes, three devices each (exp314 to exp358) | Comparison of the devices; comparison with OpenSpace | Precision and recall from hand-labelled points (decision 77), time (C5), A1 to A11 met or not | Device results below; OpenSpace comparison by requirements only |

E4 results, pooled over scene001 to scene003 (59 assets of 7 types; `results/manual-scores.csv`):

| Device | Detected | Correct | Duplicate | False positive | Precision | Recall | Time per video |
|---|---|---|---|---|---|---|---|
| Samsung S25 | 28 | 16 | 1 | 11 | 0.57 | 0.27 | 18 to 61 min |
| Ray-Ban Meta | 36 | 15 | 0 | 21 | 0.42 | 0.25 | 20 to 46 min |
| Insta360 X6 | 95 | 25 | 16 | 54 | 0.26 | 0.42 | 66 to 195 min |

### 5.1 Capture instructions

The same walk is recorded once with each device, one device after the other.

**Before the walk**

1. Charge all three devices and check the free storage.
2. Ask for permission to film on the floor. Film when few people are present, because faces end up in the frames.
3. Count by hand, per asset type of `data/scenes/asset-types.csv`, only the assets inside the region of interest: the corridors and rooms the walk enters. A double door counts as one door. This is the ground truth (C4).
4. Photograph the evacuation plan of the floor.
5. Choose a start point, for example the stairs. Each walk starts and ends there; loop closure corrects drift (decision 53).

**Device settings**

| Device | Settings | Holding |
|---|---|---|
| Samsung Galaxy S25 | Rear main camera, landscape, 1080p, 30 fps, video stabilisation off. The scenes of 08-12-2026 were recorded in 4K (3840 x 2160); step 1 of the pipeline scales every frame to 1920 px wide, so 1080p gives the same frame size | Chest height, tilted slightly downward |
| Insta360 X6 | 360° video mode, 30 fps | Selfie stick above the head, camera vertical |
| Ray-Ban Meta glasses | Default video | Turn the head toward the ceiling in each room |

**During the walk**

6. Record one clip per device (A1). Stop only at the start point.
7. Walk at about half the normal speed and turn slowly. This reduces motion blur and helps COLMAP and SAM 3.
8. Enter every room and corridor; turn once inside each room.
9. Keep the ceiling in view regularly; lights and ventilation outlets are on the ceiling.
10. Do not cover the lens with a hand or a finger; covered frames have no pose.
11. The glasses stop after 3 or 5 minutes (not verified with the manufacturer). On a longer walk the glasses clip covers part of the floor.

**After the walk**

12. S25: copy the MP4 to the PC over USB.
13. Insta360 X6: download the clip into the Insta360 app (Album), then "Export to Phone" > "Save settings": 360° (not flat), 4K. Copy the MP4 from the phone to the PC over USB (decision 70). The `.insv` files on the microSD card hold the raw fisheye images and cannot be used directly.
14. Glasses: transfer the clip through the Meta AI app and check its length.
15. Store each clip as `data/scenes/<scene>/<device>/video.mp4` (`<device>`: `s25`, `glasses` or `insta360`) and add one row to `data/scenes.csv` (decision 73).
16. Add `data/scenes/<scene>/ground-truth.csv` (columns `prompt,count`) with the hand count of step 3.

## 6. Later steps

Not part of the MVP. Each is considered when the experiments show that it limits the result.

| Step | Reason for postponing | Decision |
|---|---|---|
| Rooms ("room 1", "room 2") and counts per room | An open office has no rooms; counts per floor do not need them | 62 |
| Boxes with the size of each asset | A point is enough to find an asset | 68 |
| MoGe-3 instead of MoGe-2 for the floor outline | Released 18-08-2026, MIT licence, finer detail. Needs FlexGEMM (Triton) and more time per frame. The outline errors on room001 came from the scale between frames, not from missing detail | 69 |
