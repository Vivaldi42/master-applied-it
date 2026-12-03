# Next Steps

Status: 03-12-2026. Goal: a 3D model from a video in which each fire extinguisher is marked, counted once and located relative to a chosen reference point (decision 29). Accuracy target: 10 to 15 cm. Current system: `architecture/architecture.md`.

The steps are ordered so that each step uses the result of the previous one. A step is checked when its result is recorded in `architecture/architecture.md`, `decisions.md` (if a decision was made) and `activity-log.md`.

## 1. Count each extinguisher once

Problem: the clustering distance is a share of the scene size. 5 % split one extinguisher in room002, 10 % merged three extinguishers in room013 (Section 4.2).

- [ ] Choose the fix: group the points by SAM 3 track first and merge tracks whose 3D centres are close, or use a distance threshold in metres after step 2, or both.
- [ ] Implement it in `code/methods/mark_asset.py`.
- [ ] Check on room002 (truth 1) and room013 (truth 3) with the existing COLMAP runs (exp064, exp069). Only the marking step must be repeated.

## 2. Real-world coordinates

Problem: coordinates are in model units. The model has no scale, no defined up direction and no reference point (limitation 1).

- [ ] Choose the reference point and axes in room002 (for example a room corner, floor level).
- [ ] Take tape measurements: the position of the extinguisher and at least one known distance between two points visible in the video.
- [ ] Decide how the user gives these points to the system (for example by clicking them in the viewer or by selecting them in two frames).
- [ ] Transform the model to metres with the chosen origin and the floor as the xy plane.
- [ ] Compare the computed extinguisher position with the tape measurement. Target: error at most 15 cm.
- [ ] Show the coordinates in metres in the viewer.

## 3. Reject false detections

Problem: a false detection becomes a separate asset. In room009 a red object on the floor was counted as an extinguisher (limitation 8).

- [ ] Choose a rule, for example a minimum number of frames or points, a minimum real size (needs step 2) or the height above the floor (needs step 2).
- [ ] Check on room009 (truth 1) without breaking room002 and room013.

## 4. Repeated structures

Problem: in room003 (three floors with the same extinguisher, sign and door) COLMAP placed the three floors on top of each other (limitation 7).

- [ ] Decide whether multi-floor videos are in scope or whether one video per floor is required.
- [ ] If in scope, test sequential matching with loop detection or splitting the video per floor.

## 5. Visibility of the markers

Problem: the blue centre is hidden inside the extinguisher and the box is too large (limitations 2 and 6).

- [ ] Choose a marker that is always visible, for example a vertical pin above the extinguisher or a label in the viewer.
- [ ] Make the box tighter.

## 6. Test on all accessible videos

All rooms except room007 and room008 can be visited again. Detection runs exist for all rooms (exp016 to exp051, exp063).

- [ ] Run `code/video_to_3d.sh` on room004 to room006 and room010 to room017. Short videos (less than about 30 s) need `EVERY=1`.
- [ ] Record per room: count versus truth, registered frames, run time, viewer checked.
- [ ] Group the errors by cause and decide which steps above must be repeated.

## 7. Done

- [x] One command from video to marked splat and browser viewer (`code/video_to_3d.sh`, exp063 to exp068).
- [x] Viewer works in the browser on the client PC (Section 2.1 of `architecture/architecture.md`).
- [x] room002: 1 extinguisher found (truth 1).
