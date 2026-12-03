# 3D Localisation of Assets

Status: 03-12-2026. Tested on `room002`, `room003` and `room009`. Related: decision 29 in `decisions.md`.

## 1. Purpose

The method creates a 3D model of a room from an RGB video and marks each detected asset in the model. It outputs the number of assets and the position of each asset. Each detector track is one asset. Its 3D points give the position of the asset.

## 2. Architecture

```mermaid
flowchart LR
    V[/"Video"/] --> F["Frames<br>10 fps, 1920 px"]
    F --> D["Detection<br>SAM 3 or YOLOE"]
    F --> S["Every 4th frame"]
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
| Sparse reconstruction | `colmap_sparse.sh` | COLMAP uses every 4th frame. It extracts SIFT features, matches all frame pairs (exhaustive matching) and computes the camera pose of each frame and a sparse 3D point cloud. Frame names are kept, so frame N in the model is frame N in `detections.csv`. The model with the most registered frames is linked as `sparse/main`. |
| Marking and clustering | `mark_asset.py` | Marks the 3D points that belong to a detected asset and groups them into assets (Section 3). |
| Gaussian splatting | `splat.sh` | Visual model. COLMAP removes the lens distortion, then Nerfstudio Splatfacto trains 10,000 iterations on the frames at half resolution (960 x 540 px) with the COLMAP camera poses and exports `splat.ply`. Uses the main model of the COLMAP run. |
| Browser viewer | `code/viewer/make_viewer.py`, `index.html` | Copies the viewer page, the libraries (GaussianSplats3D and three.js in `code/viewer/lib/`) and the splat into one folder and writes `scene.json` (start view, asset list). The viewer draws a numbered dot at the centre of each asset after the splat and without depth test, so the dot is visible from every angle, also through walls. Nerfstudio re-centres and rescales the scene before training (`dataparser_transforms.json`), so the centres get the same transform. Until exp094 a green box and a blue centre were added to the splat as Gaussians (`splat_markers.py`); the centre was hidden inside the asset. The start view is the recorded camera of the frame with the median detection box size, looking at asset 1. |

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

To view another run, replace the folder name. Only one server can use a port, so a second viewer needs another port, for example 8001.

## 3. Marking and clustering

COLMAP stores for each frame which 3D point each image feature belongs to. Each detector track (SAM 3 object ID) is one asset candidate. A 3D point belongs to a track if it lies inside the central half of the track's box in at least 3 frames and in at least 70 % of the frames with a box of this track in which it is visible. The central half of the box contains less background than the full box.

The points of a track are grouped by distance (single-linkage clustering, points closer than 10 % of the scene size). The largest group is the asset, which removes stray points. A track needs at least 20 points, otherwise it is dropped. The centre of an asset is the median of its points. The box spans the 5th to 95th percentile of its points in each axis.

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

## 5. Limitations

1. Coordinates are in model units. The model has no real-world scale, no defined up direction and no reference point.
2. The box in `assets.csv` is too large because single points around the asset are marked. The viewer does not show it. The centre is not affected.
3. Two detector tracks of the same asset are counted as two assets. A merge rule (for example centres closer than 0.5 m) needs the real-world scale.
4. Frames that COLMAP cannot register are lost, for example 52 of 214 frames in exp054. An asset that is visible only in these frames is not found.
5. One asset type per run.
6. The dot is visible through walls, so the viewer does not show whether an asset is behind a wall. The number links the dot to the table in the panel.
7. Repeated structures (identical extinguishers, signs and doors on several floors) make COLMAP merge different places into one. Exhaustive matching makes this more likely, because it compares frames far apart in time.
8. A false detection becomes a separate asset. The 3D step removes duplicates, not false detections.
9. The splat is a visual model. Its geometry is not checked and surfaces far from the camera path contain artefacts.

## 6. Open steps

1. Scale, up direction and reference point from tape measurements.
2. Test on the other videos with fire extinguishers.
