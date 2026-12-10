# 3D Localisation of Assets

Status: 04-12-2026, superseded. This document describes the per-room splat method. The current system is the abstract model of a floor: `abstract-model-floor.md`. Related: decision 29 in `decisions.md`.

## 1. Purpose

The method creates a 3D model of a room from an RGB video and marks each detected asset in the model. It outputs the number of assets and the position of each asset. Each detector track is one asset. Its 3D points give the position of the asset.

## 2. Architecture

```mermaid
flowchart LR
    V[/"Video"/] --> F["Frames<br>10 fps, 1920 px"]
    F --> D["Detection<br>SAM 3 or YOLOE"]
    F --> S["Every n-th frame<br>EVERY, default 4"]
    S --> C["Sparse reconstruction<br>COLMAP"]
    D --> B[/"Boxes per frame"/]
    C --> P[/"Camera poses<br>3D points"/]
    B --> M["Marking and clustering"]
    P --> M
    M --> O[/"model.ply<br>assets.csv"/]
    P --> G["Gaussian splatting<br>Splatfacto"]
    S --> G
    G --> Q[/"splat.ply"/]
    Q --> W["Browser viewer<br>numbered dot per asset"]
    O --> W
```

One command runs all steps: `code/video_to_3d.sh <room> [detection-run]`. The detection runs in the background on GPU 1, while COLMAP and the splat run on GPU 0, because they need only the frames. The marking waits for both. The asset type (default fire extinguisher), the detector (default SAM 3) and the frame step (default 4) are set with the environment variables `ASSET`, `DETECTOR` and `EVERY`. Each step writes its own run folder. The viewer folder contains `runs.txt` with the run folders of all steps.

| Step | Program | Description |
|---|---|---|
| Frames | `run_pipeline.py` | FFmpeg extracts 10 frames per second at 1920 x 1080 px. |
| Detection | `sam3_video.py`, `yoloe_video.py` | Box per frame for each detected object: `detections.csv` (frame, ID, x, y, w, h). |
| Sparse reconstruction | `colmap_sparse.sh` | COLMAP uses every n-th frame (`EVERY`, default 4; 1 for videos shorter than about 30 s, decision 50). It extracts SIFT features, matches all frame pairs (exhaustive matching) and computes the camera pose of each frame and a sparse 3D point cloud. Frame names are kept, so frame N in the model is frame N in `detections.csv`. The model with the most registered frames is linked as `sparse/main`. The incremental mapper is the default; `MAPPER=global` selects GLOMAP (decision 42). |
| Marking and clustering | `mark_asset.py` | Marks the 3D points that belong to a detected asset and groups them into assets (Section 3). |
| Gaussian splatting | `splat.sh` | Visual model. COLMAP removes the lens distortion, then Nerfstudio Splatfacto trains 10,000 iterations on the frames at half resolution (960 x 540 px) by default (settings `DOWNSCALE` and iterations, decision 48) with the COLMAP camera poses and exports `splat.ply`. Uses the main model of the COLMAP run. |
| Metres | `locate.py` | Optional, after a first look at the model. Finds the floor in the sparse points (RANSAC plane perpendicular to the mean camera up direction, below the cameras). Origin and x axis come from two points that the user clicks in the viewer (Shift+click), the scale from the tape distance between them (`data/<room>/reference.csv`). Output: asset centres in metres, z = height above the floor. |
| Browser viewer | `code/viewer/make_viewer.py`, `index.html` | Copies the viewer page, the libraries (GaussianSplats3D and three.js in `code/viewer/lib/`) and the splat into one folder and writes `scene.json` (start view, asset list). The viewer draws a numbered dot at the centre of each asset after the splat and without depth test, so the dot is visible from every angle, also through walls. Nerfstudio re-centres and rescales the scene before training (`dataparser_transforms.json`), so the centres get the same transform. Until exp094 a green box and a blue centre were added to the splat as Gaussians (`splat_markers.py`, removed on 04-12-2026, in the git history); the centre was hidden inside the asset. The start view is the recorded camera of the frame with the median detection box size, looking at asset 1. |

### 2.1 Viewing the model

The pipeline runs on the GPU server. The model is viewed in a browser on the client PC. The viewer folder is static: an HTML page, two JavaScript libraries, `scene.json` and `splat.ply`. The browser renders the splat on the client GPU, so the server only delivers files and needs no GPU for viewing. A browser cannot load ES modules or the `.ply` file from `file://`, so the folder must be served over HTTP.

```mermaid
flowchart LR
    R[/"runs/expNNN-room-viewer/"/] --> H["HTTP server<br>GPU server, port 8000"]
    H -- "SSH tunnel<br>VS Code port forwarding" --> B["Browser<br>client PC"]
```

Commands, run on the GPU server from the `3d-modelling` folder:

```bash
# 1. Start the server (keeps running until stopped with Ctrl+C)
python3 -m http.server 8000 --bind 127.0.0.1 --directory runs/exp068-room002-viewer

# 2. Check that it serves the page (optional, second terminal)
curl -sI http://127.0.0.1:8000/ | head -1        # expected: HTTP/1.0 200 OK

# 3. Stop a server that runs in the background
pkill -f "http.server 8000"
```

On the client PC:

1. In VS Code, open the Ports panel and forward port 8000. VS Code often forwards it automatically.
2. Open `http://localhost:8000` in the browser. The splat of room002 is 129 MB, so loading takes some time.
3. If the page stays black, press F12 and read the errors in the Console tab.

Without VS Code, an SSH tunnel gives the same result: `ssh -L 8000:127.0.0.1:8000 <user>@<server>`. The server binds to `127.0.0.1`, so it is reachable only through the tunnel and not from the network.

All rooms at once: `python3 code/viewer/gallery.py` repeats the marking, the metres (if `data/<room>/reference.csv` exists) and the viewer for each room in `code/viewer/gallery.csv` with the current code. It writes a gallery folder with an overview page that links the room viewers, so one server shows all models. To view another run, replace the folder name. Only one server can use a port, so a second viewer needs another port, for example 8001.

## 3. Marking and clustering

COLMAP stores for each frame which 3D point each image feature belongs to. Each detector track (SAM 3 object ID) is one asset candidate. A 3D point belongs to a track if it lies inside the central half of the track's box in at least 3 frames and in at least 70 % of the frames with a box of this track in which it is visible. The central half of the box contains less background than the full box.

The points of a track are grouped by distance (single-linkage clustering, points closer than 10 % of the scene size). The largest group is the asset, which removes stray points. A track needs at least 20 points, otherwise it is dropped. An asset with fewer than 20 % of the points of the largest asset in the same video is dropped as a false detection (Section 4.4). The centre of an asset is the median of its points. The box spans the 5th to 95th percentile of its points in each axis.

Until exp089 the clustering decided the count: all marked points of all tracks were clustered and each cluster was one asset. This merged the three extinguishers of room013 into one (Section 4.2). Two tracks of the same asset (a new ID after the asset left the view) are not merged yet.

Output:

- `model.ply`: all 3D points in their original colour, asset points in red, centre and box of each asset in green.
- `assets.csv`: one row per asset with the number of points, the centre and the box corners.

## 4. Results

### 4.1 room002

| Run | Frames | Matching | Registered frames | Time | Assets (truth 1) |
|---|---|---|---|---|---|
| exp052 + exp053 | All 856 | Sequential, 20 neighbours | 622 | 26.4 min | 2 |
| exp054 + exp056 | Every 4th, 214 | Exhaustive | 162 | 3.3 min | 1 |

The one-command run (`code/video_to_3d.sh room002`, exp063 to exp068) took 543 s: detection 157 s, COLMAP 235 s (164 of 214 frames registered), splat 150 s. It found 1 asset (truth 1). The SAM 3 track IDs alone give 2. With the detection in parallel (exp074 to exp079) the run took 433 s instead of 543 s, with 1 asset and 164 registered frames. Frame extraction (40 s), COLMAP (241 s) and the splat (150 s) now set the run time. The detection (140 s after the frames) finishes before the splat. Both runs have the same frames and detections. The splat quality on the training frames (Nerfstudio `ns-eval`) is the same: PSNR 27.5 and 27.3 dB, SSIM 0.89, LPIPS 0.20. The marker centre projects into the detection box in 73 % and 75 % of the frames.

GLOMAP (COLMAP `global_mapper`, `MAPPER=global`) on the same frames and detections:

| Run | Video | Mapping time | Registered frames | Largest camera step (x median step) | Assets (truth) |
|---|---|---|---|---|---|
| exp075 (incremental) | room002 | 188 s | 164 | 8.5 | 1 (1) |
| exp080 to exp084 (global) | room002 | 67 s | 169 | 32.4 | 1 (1) |
| exp069 (incremental) | room013 | 256 s | 82 | 1.7 | 1 (3) |
| exp085 to exp089 (global) | room013 | 204 s | 82 | 121.2 | 2 (3) |

In room013 the global mapper placed frames 0 to 25 far away from frames 26 to 81. The three extinguishers are therefore reconstructed twice: once from frames 0 to 25 (26 frames) and once from the other frames. With a clustering distance of 3 % the marked points form six clusters instead of three. In room002 the camera path also has a jump (frames 164 to 168), but the count and the marker are correct (centre inside the detection box in 33 of 45 frames). Cause in room013: the camera turns 2° between frames 25 and 26 in the incremental model and 75° in the global model. The rotation within frames 0 to 25 and within frames 26 to 81 is the same in both models (26° and 48°). The global mapper therefore rotated frames 0 to 25 as one block, and the positions followed this error. The connection between the two parts is strong (501 frame pairs with at least 100 matches, up to 3,994 matches between frames 24 and 26). A likely but unverified reason is a large number of weak frame pairs (median 67 matches across the two parts), for example false matches between the three identical extinguishers. The global mapper estimates all rotations at once from all frame pairs, so wrong pairs can move a whole block of frames. The incremental mapper adds one frame at a time and checks it against the 3D points already reconstructed. The viewer (exp068) renders the marked splat in a browser on the client PC.

The Gaussian splat of exp054 (exp057) took 2.5 min (training 113 s) and has 561,599 Gaussians (133 MB). After the Nerfstudio transform the COLMAP points lie 0.0065 splat units from the nearest Gaussian, so the splat and the markers share one coordinate frame. A gsplat render of `splat-marked.ply` (exp058) from the cameras of frames 200, 232, 360 and 840 shows the room in recognisable detail and the green box at the extinguisher in all four views.

In exp052 the camera pose jumps at a window and at a blank wall (frames 287 and 496). Sequential matching compares only frames that are less than 2 s apart, so two views of the extinguisher that are 13 s apart were never matched. The model therefore contains the extinguisher twice, 8.7 model units apart. Exhaustive matching links these views. In exp054 the camera path has no jumps and the centre of the asset projects onto the extinguisher in frames 200, 232, 360 and 840.

### 4.2 room003, room009 and room013

| Run | Video | Frames | Registered frames | Time | Assets (truth) | SAM 3 IDs (exp023, exp035) |
|---|---|---|---|---|---|---|
| exp059 + mark on `sparse/1` | room003, 3 floors | Every 4th, 149 | 100 (model 1) | 1.3 min | 1 (3) | 2 |
| exp061 + exp062 | room009, 1 room | All 82 | 82 | 4.8 min | 2 (1) | 2 |
| exp069 to exp073 | room013, 1 room | All 82 | 82 | 4.5 min | 1 (3) | 6 |
| exp090 to exp094, one asset per track | room013, 1 room | All 82 | 82 | 7.3 min | 3 (3) | 3 |

The viewer of room013 with numbered dots (exp095) shows one dot on each of the three extinguishers in the browser.

room003: COLMAP numbered the main model `sparse/1`. Model 0 has 2 frames, so the marking on `sparse/0` (exp060) failed and was repeated on `sparse/1` outside the runs folder. The three floors have the same extinguisher type, sign and door type. COLMAP placed the three floors on top of each other, so the three extinguishers are one cluster. The box projects onto a different extinguisher in frames 20, 232 and 552.

room009: asset 1 (589 points) is the extinguisher. Asset 2 (47 points) is a small red object on the floor that SAM 3 detected as an extinguisher. The 3D step separates it correctly but cannot reject it.

room013: the three extinguishers stand in a row, about 1.9 model units apart. The scene is 15 model units in size, so the clustering distance of 10 % (1.5 units) merged them into one asset. With 3 % the marked points form three clusters (627, 550 and 402 points). Each cluster centre projects into a different SAM 3 box (IDs 0, 1 and 2) in all 82 frames. The full run took 416 s with the reused detection (exp043): COLMAP 272 s, splat 143 s.

### 4.3 room001 (monitors)

exp097 to exp100, `ASSET=monitor`, reused detection exp016. Every 4th frame (432), 408 registered. COLMAP 1,085 s (matching 270 s, mapping 805 s), splat 202 s, total 1,288 s. 2 monitors found (truth 2): tracks 0 and 3. Tracks 1 and 2 have fewer than 20 marked points and are dropped. The monitors have few 3D points (26 and 76), because a dark screen has few image features. The camera path has a jump between frames 860 and 868 (41 times the median step), not checked yet.

Metres (exp101, viewer exp102): origin at a room corner at the floor, x axis along a wall, tape distance 0.99 m. Both clicked points lie within 2 cm of the detected floor. Median camera height 1.41 m. Monitor centres: (-1.69, 1.24, 0.82) m and (-0.12, 0.80, 0.32) m. The tape measurements differ by less than 10 cm for both monitors.

Floaters in the splat of room001 (exp098, PSNR 23.0 dB on the training frames, room002: 27.5 dB): removing Gaussians far from the COLMAP points also removes real walls (PSNR 20.5 dB at 40 times the point spacing). Removing Gaussians with opacity below 0.1 costs 0.07 dB and is done in the viewer (exp103), but the floaters stay visible.

Longer training (exp143, reusing COLMAP run exp097): 30,000 iterations at full resolution instead of 10,000 at half resolution, splitting stops at 15,000 instead of 5,000. Training 922 s instead of about 200 s, 819,972 Gaussians (203 MB). `ns-eval` on the training frames: PSNR 24.8 dB (exp098: 23.0 dB), SSIM 0.87, LPIPS 0.32. The evaluation of exp143 uses full-resolution frames and that of exp098 half-resolution frames, so the two values are not directly comparable. The floaters in the viewer are not checked yet.

### 4.4 False detections (step 4)

| Run | Video | Registered frames | Time | Assets (truth) | Extra asset: points, SAM 3 score | Extra asset in the SAM 3 overlay |
|---|---|---|---|---|---|---|
| exp115 to exp118 | room015 | 129 of 129 | 846 s | 4 (3) | 36, 0.81 | small orange object on the floor |
| exp119 to exp122 | room017 | 256 of 256 | 2,196 s | 4 (3) | 52, 0.77 | small orange object at the image edge |
| exp123 to exp126 | room024 | 60 of 60 | 136 s | 2 (1) | 20, 0.77 | extinguisher sign on a cabinet door |
| exp061 + exp062 | room009 | 82 of 82 | 4.8 min | 2 (1) | 56, 0.79 | small red object on the floor |

All extra assets are false detections, not a second track of the same extinguisher. They have 1.8 % to 9.5 % of the points of the largest asset in the same video. Real extinguishers have at least 38 % (room017), the monitors of room001 34 %.

With the 20 % rule the count is correct in all 8 videos with a 3D model: room001 (monitors), room002, room009, room013, room015, room017, room022 and room024 (marking repeated on the existing COLMAP runs).

### 4.5 Test on the other videos (step 7)

13 videos without a 3D model, run one after another with `EVERY=1` and the existing SAM 3 detections (exp144 to exp195, total 1 h 51 min). All videos are shorter than 23 s.

| Room | Frames registered | Run time | Assets (truth) |
|---|---|---|---|
| room004 | 225 of 225 | 329 s | 2 (2) |
| room005 | 111 of 111 | 626 s | 1 (1) |
| room006 | 117 of 117 | 519 s | 1 (1) |
| room010 | 131 of 131 | 696 s | 2 (2) |
| room011 | 170 of 170 | 957 s | 3 (3) |
| room012 | 104 of 104 | 699 s | 3 (3) |
| room014 | 118 of 118 | 567 s | 3 (3) |
| room016 | 154 of 154 | 1,062 s | 3 (3) |
| room018 | 94 of 94 | 347 s | 1 (1) |
| room019 | 108 of 108 | 298 s | 1 (1) |
| room020 | 99 of 99 | 298 s | 1 (1) |
| room021 | 43 of 43 | 126 s | 1 (1) |
| room023 | 60 of 60 | 138 s | 1 (1) |

The count is correct in 13 of 13 videos. COLMAP registered all frames in one model in every video. SAM 3 gave exactly one track per extinguisher in all 13 videos, so the 20 % rule dropped no asset and is not tested by these videos. The smallest real extinguisher has 28 % of the points of the largest in its video (room004: 491 of 1,738 points), close to the 20 % limit. The positions of the dots are not yet checked in the viewer.

## 5. Limitations

1. Coordinates in metres need two clicked points and one tape distance per COLMAP run. A new COLMAP run of the same video needs new clicks, because each run has its own model units.
2. The box in `assets.csv` is too large because single points around the asset are marked. The viewer does not show it. The centre is not affected.
3. Two detector tracks of the same asset are counted as two assets. A merge rule (for example centres closer than 0.5 m) needs the real-world scale.
4. Frames that COLMAP cannot register are lost, for example 52 of 214 frames in exp054. An asset that is visible only in these frames is not found.
5. One asset type per run.
6. The dot is visible through walls, so the viewer does not show whether an asset is behind a wall. The number links the dot to the table in the panel.
7. Repeated structures (identical extinguishers, signs and doors on several floors) make COLMAP merge different places into one. Exhaustive matching makes this more likely, because it compares frames far apart in time.
8. The 20 % rule drops false detections of small or flat objects. It would also drop a real asset that is seen only briefly or from far away, because it has few points. The rule was set on 8 videos. In 13 further videos the smallest real extinguisher had 28 % of the points of the largest (room004).
9. The splat is a visual model. Its geometry is not checked and surfaces far from the camera path contain artefacts.

## 6. Open steps

1. Check the dot positions of the 13 new videos in the viewer (Section 4.5).
2. Test the 20 % rule on a video with a false detection that was not used to set it.
3. Repeated structures (room003, limitation 7).

python3 -m http.server 8009 --bind 127.0.0.1 --directory runs/exp142-all-gallery
