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

| Rule | Reason |
|---|---|
| One clip per device; stop only at the end of the walk | One clip per walk (A1) |
| Start and end at the same point, for example the stairs | Loop closure corrects drift (decision 53) |
| Walk slowly, about half the normal speed; turn slowly | Less motion blur; small changes between frames help COLMAP and SAM 3 |
| Enter every room and corridor; turn once inside each room | Every asset must be seen at least once |
| Keep the ceiling in view regularly | Lights and ventilation are on the ceiling |
| Do not cover the lens with a hand or a finger | Covered frames have no pose |
| Before the walk: note the number of fire extinguishers, emergency exits, lights and ventilation outlets on paper; photograph the evacuation plan | Ground truth for the counts (C4) |
| Film when few people are present, or ask them first | Faces end up in the frames |

| Device | Settings | During the walk | After the walk |
|---|---|---|---|
| Samsung Galaxy S25 | Rear main camera, landscape, 1080p, 30 fps, video stabilisation off | Hold at chest height, tilted slightly upward | Copy the MP4 over USB |
| Insta360 X6 | 360° video mode, 30 fps | Hold the selfie stick above the head, camera vertical | Copy the files from the microSD card. The `.insv` file holds the two raw fisheye images (3840 × 3840 each); the `.lrv` file is a low-resolution preview. Download the clip into the Insta360 app (Album), then "Export to Phone" > "Save settings": 360° (not flat), 4K. Copy the MP4 from the phone to the PC over USB (decision 70) |
| Ray-Ban Meta glasses | Default video | Look around slowly; turn the head toward the ceiling in each room | Transfer through the Meta AI app; check the clip length (3 or 5 minutes) |

The S25 settings match the 24 videos in `data/`, which are all landscape, 30 fps and 4K; the pipeline reduces the frames to 1920 px, so 1080p loses no detail. The clip limits of the glasses (3 or 5 minutes) and the S25 (possibly 10 minutes) are not verified with the manufacturers. If the floor walk is longer, the glasses video covers part of the floor.

## 6. Later steps

Not part of the MVP. Each is considered when the experiments show that it limits the result.

| Step | Reason for postponing | Decision |
|---|---|---|
| Rooms ("room 1", "room 2") and counts per room | An open office has no rooms; counts per floor do not need them | 62 |
| Boxes with the size of each asset | A point is enough to find an asset | 68 |
| MoGe-3 instead of MoGe-2 for the floor outline | Released 18-08-2026, MIT licence, finer detail. Needs FlexGEMM (Triton) and more time per frame. The outline errors on room001 came from the scale between frames, not from missing detail | 69 |
