# Abstract Model Prototype: Architecture

Status: draft 07-12-2026, not approved. Sections 1 to 5 are for review.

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
| A3 | Assets: fire extinguisher, emergency exit, light, ventilation; one point and one photo each; boxes are a later step | R1 | `problem-analysis.md` Section 6 |
| A4 | Asset list: type, count per floor and relative position of each asset. No real-world scale, because the abstract model serves a fast inspection | R1, R2 (relaxed) | Stakeholder 07-12, decision 63 |
| A5 | Small storage size of the model | - | Stakeholder 05-12 |
| A6 | Processing on premises; no cloud service | R3 | `problem-analysis.md` Section 7.2, `project_plan.md` |
| A7 | Only the video as input; no floor plan | R4 | Decision 54 |
| A8 | Models and code licensed for commercial use | - | Decision 54 |
| A9 | View in a browser | - | Stakeholder 05-12 |
| A10 | Devices: Insta360 X6 (360°), Samsung Galaxy S25 (smartphone) and Ray-Ban Meta glasses; each records the same walk | R4, criterion C7 | Decisions 60 and 66 |
| A11 | Processing time from video to model, measured per device | R5, criterion C5 | - |

## 4. Design

Draft. Tested and improved by the experiments in Section 5.

```mermaid
flowchart LR
    V[/"Video<br>S25, glasses or 360°"/] --> F["1 Frames<br>FFmpeg; 360°: perspective views"]
    F --> P["2 Camera poses<br>COLMAP"]
    F --> D["3 Detection<br>SAM 3, 4 asset types"]
    P --> A["4 Asset positions<br>one point per track"]
    D --> A
    P --> O["5 Floor outline<br>MoGe-2 depth"]
    A --> M[/"room.json + photos"/]
    O --> M
    M --> W["6 Browser viewer"]
```

| Step | Method | Code | Status |
|---|---|---|---|
| 1 Frames | FFmpeg; 360° frames rendered as overlapping perspective views (COLMAP panorama example) | `video_to_3d.sh`; 360° new | Phone video tested; 360° not built |
| 2 Camera poses | COLMAP sparse | `colmap_sparse.sh` | Tested on 22 room videos |
| 3 Detection | SAM 3, one process per asset type | `sam3_video.py` | Tested on 22 room videos |
| 4 Asset positions | Centre of the 3D points of each track | `mark_asset.py`, `layout_assets.py` | Tested on 22 room videos; points in the outline frame tested on room001 (exp283) |
| 5 Floor outline | MoGe-2 depth fused with the COLMAP poses, rectilinear outline | `layout_shell.py`, `layout_outline.py` | Tested on room001 only |
| 6 Viewer | Room scan, outline, one point per asset, photo on click, count list | `room.html` | Works on room001 (exp283), glasses (exp312) and 360° (exp313) |

## 5. Experiments

| # | Input | Goal | Measure |
|---|---|---|---|
| E1 | S25, student house floor | Steps 1 to 6 end to end with existing code | Model in the viewer; counts against hand count |
| E2 | Insta360 X6, same walk | 360° frames into COLMAP | Share of frames with a pose; counts |
| E3 | Ray-Ban Meta, same walk | Glasses video | Same as E2 |
| E4 | All three devices, university floor | Comparison with OpenSpace | Count F1 (C4), time (C5), A1 to A11 met or not |

### 5.1 Capture instructions

The same walk is recorded once with each device, one device after the other.

**Before the walk**

1. Charge all three devices and check the free storage.
2. Ask for permission to film on the floor. Film when few people are present, because faces end up in the frames.
3. Count by hand on paper, per floor: fire extinguishers, emergency exits, ceiling lights, ventilation outlets and room doors (not cupboard doors). This is the ground truth for the counts (C4).
4. Photograph the evacuation plan of the floor.
5. Choose a start point, for example the stairs. Each walk starts and ends there; loop closure corrects drift (decision 53).

**Device settings**

| Device | Settings | Holding |
|---|---|---|
| Samsung Galaxy S25 | Rear main camera, landscape, 1080p, 30 fps, video stabilisation off | Chest height, tilted slightly upward |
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
15. Store each clip as `data/<device>/videoNNN/video.mp4`.
16. In the same folder, add `ground-truth.csv` (columns `prompt,count`) with the hand count of step 3 and `asset-types.csv` with the asset types to detect.

## 6. Later steps

Not part of the MVP. Each is considered when the experiments show that it limits the result.

| Step | Reason for postponing | Decision |
|---|---|---|
| Rooms ("room 1", "room 2") and counts per room | An open office has no rooms; counts per floor do not need them | 62 |
| Boxes with the size of each asset | A point is enough to find an asset | 68 |
| MoGe-3 instead of MoGe-2 for the floor outline | Released 18-08-2026, MIT licence, finer detail. Needs FlexGEMM (Triton) and more time per frame. The outline errors on room001 came from the scale between frames, not from missing detail | 69 |
