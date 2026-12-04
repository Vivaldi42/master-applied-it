# Next Steps

Status: 04-12-2026. Goal: a 3D model from a video in which each fire extinguisher is marked, counted once and located relative to a chosen reference point (decision 29). Accuracy target: 10 to 15 cm. Shorter run time, so that experiments give results faster (decision 41). Current system: `architecture/architecture.md`.

The steps are ordered so that each step uses the result of the previous one. A step is checked when its result is recorded in `architecture/architecture.md`, `decisions.md` (if a decision was made) and `activity-log.md`.

## Overview

Colours: green = works, yellow = current step, red = known problem, grey = not built yet. The numbers refer to the steps below.

What the system does with one video:

```mermaid
flowchart LR
    V[/"Video"/] --> F["Frames"]
    F --> D["Detection<br>SAM 3"]
    F --> C["Camera poses<br>COLMAP"]
    D --> M["Marking and counting<br>(step 2: one asset per track)"]
    C --> M
    C --> G["Gaussian splat"]
    M --> R["Coordinates in metres"]
    G --> W["Browser viewer<br>numbered dot per asset"]
    M --> W
    R --> W
    C -.- P5["step 5: floors stacked<br>(room003)"]

    classDef ok fill:#b7e1b0,stroke:#333,color:#000
    classDef now fill:#ffe58a,stroke:#333,color:#000
    classDef bad fill:#f4b6b6,stroke:#333,color:#000
    classDef todo fill:#ddd,stroke:#333,color:#000
    class V,F,D,C,G,W,M,R ok
    class P5 bad
```

Order of the work:

```mermaid
flowchart LR
    S1["1. Faster runs<br>543 s to 433 s"] --> S2["2. Count each<br>extinguisher once"]
    S2 --> S3["3. Coordinates<br>in metres"]
    S3 --> S4["4. Reject false<br>detections"]
    S4 --> S5["5. Repeated<br>structures"]
    S5 --> S6["6. Marker<br>visibility"]
    S6 --> S7["7. Test on<br>all videos"]

    classDef ok fill:#b7e1b0,stroke:#333,color:#000
    classDef now fill:#ffe58a,stroke:#333,color:#000
    classDef todo fill:#ddd,stroke:#333,color:#000
    class S1,S2,S3,S4,S6 ok
    class S5 now
    class S7 now
```

## 1. Faster runs

Problem: one run takes 7 to 9 min (room002: detection 157 s, COLMAP 235 s, splat 150 s). Most of the COLMAP time is the mapping stage (room013: 256 of 272 s).

- [x] Run detection and COLMAP at the same time on the two GPUs in `code/video_to_3d.sh`. room002: 433 s instead of 543 s (exp074 to exp079).
- [x] Check that the count and the viewer of room002 are unchanged. Count 1, viewer works, splat quality and marker accuracy unchanged (`ns-eval`, Section 4.1).
- [x] Later: replace the COLMAP mapper with GLOMAP (global mapping). Result: faster, but a broken camera path in room013. Not the default (decision 42).

## 2. Count each extinguisher once

Problem: the clustering distance is a share of the scene size. 5 % split one extinguisher in room002, 10 % merged three extinguishers in room013 (Section 4.2).

- [x] Choose the fix: one asset per SAM 3 track (decision 43). Merging two tracks of the same asset: after step 3, in metres.
- [x] Implement it in `code/methods/mark_asset.py`.
- [x] Check on room002 (truth 1) and room013 (truth 3). room002: 1 on exp075. room013: 3 in the full run exp090 to exp094.

## 3. Real-world coordinates

Problem: coordinates are in model units. The model has no scale, no defined up direction and no reference point (limitation 1).

- [x] Choose the room and the reference point: room001 (monitors), room corner at the floor and a second point along a wall.
- [x] Decide how the user gives these points to the system: Shift+click in the viewer (decision 45).
- [x] Transform the model to metres: floor found automatically, origin and x axis from the clicked points, scale from the tape distance (`code/methods/locate.py`).
- [x] Show the coordinates in metres in the viewer (`make_viewer.py` with a locate run).
- [x] Click the two points, measure the distance between them with a tape and write `data/<room>/reference.csv` (room001: 0.99 m).
- [x] Compare the computed positions with tape measurements. room001: error below 10 cm for both monitors (exp101, exp102). Target: at most 15 cm.

## 4. Reject false detections

Problem: a false detection becomes a separate asset. In room009 a red object on the floor was counted as an extinguisher (limitation 8).

- [x] Test a minimum SAM 3 score of 0.85 on 17 videos: rejected (decision 46). Real extinguishers score 0.53 to 0.98. Correct counts: 11 of 17 with the threshold, 12 of 17 with one asset per track (detection only, before the 3D step).
- [x] Full runs on the videos with more tracks than extinguishers (room015, room017, room024): all extra tracks are false detections (Section 4.4).
- [x] Rule: drop an asset with fewer than 20 % of the points of the largest asset (decision 47). Correct count in 8 of 8 videos.
- [ ] Check the rule on videos that were not used to set it. The 13 videos of step 7 had no false detection, so the rule was not tested (Section 4.5).

## 5. Repeated structures

Problem: in room003 (three floors with the same extinguisher, sign and door) COLMAP placed the three floors on top of each other (limitation 7).

- [ ] Decide whether multi-floor videos are in scope or whether one video per floor is required.
- [ ] If in scope, test sequential matching with loop detection or splitting the video per floor.

## 6. Visibility of the markers

Problem: the blue centre was hidden inside the extinguisher and the box was too large.

- [x] Choose a marker that is always visible: numbered dot per asset, always on top (decision 44).
- [x] Check in the browser on room013 (exp095): three numbered dots on the three extinguishers.

## Later: floaters in the splat

Problem: room001 (exp098) has floating blobs and smeared walls. PSNR on the training frames 23.0 dB (room002: 27.5 dB). An opacity filter in the viewer did not help visibly (exp103), a distance filter removed real walls.

- [x] Add the number of iterations and the resolution as settings of `code/methods/splat.sh` (`DOWNSCALE`, `GPU`, iterations as 3rd argument).
- [x] Train room001 with 30,000 iterations at full resolution, reusing COLMAP run exp097 (exp143): 15.8 min, PSNR 24.8 dB (exp098: 23.0 dB, evaluated at half resolution).
- [ ] Compare the floaters of exp143 and exp098 in the viewer.

## 7. Test on all accessible videos

All rooms except room007 and room008 can be visited again. Detection runs exist for all rooms (exp016 to exp051, exp063, exp104 to exp110).

- [x] Run `code/video_to_3d.sh` on the 13 videos without a 3D model (room004 to room006, room010 to room012, room014, room016, room018 to room021, room023), `EVERY=1` (exp144 to exp195).
- [x] Record per room: count versus truth, registered frames, run time (Section 4.5). Count correct in 13 of 13, all frames registered.
- [ ] Check the dot positions of the 13 videos in the viewer (gallery).
- [ ] Group the errors by cause and decide which steps above must be repeated.

## 8. Done

- [x] One command from video to marked splat and browser viewer (`code/video_to_3d.sh`, exp063 to exp068).
- [x] Viewer works in the browser on the client PC (Section 2.1 of `architecture/architecture.md`).
- [x] room002: 1 extinguisher found (truth 1).
