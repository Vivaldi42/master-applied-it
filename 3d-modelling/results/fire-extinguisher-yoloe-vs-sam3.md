# Fire Extinguisher Counting: YOLOE and SAM 3

Status: 28-11-2026
Runs: exp022 to exp033

## 1. Setup

Both methods ran on six videos (room003 to room008, 9 fire extinguishers) with the prompt "fire extinguisher". Both receive the same frames (10 fps, 1920 px). The count is the number of distinct IDs.

| Method | Detector | Tracker | Settings |
|---|---|---|---|
| YOLOE (`yoloe_video.py`) | yoloe-11l-seg, text prompt | BoT-SORT | score limit 0.25, input 640 px |
| SAM 3 (`sam3_video.py`) | SAM 3, text prompt | SAM 3 | default |

## 2. Results

| Room | Truth | YOLOE count | YOLOE error | YOLOE duplicates | SAM 3 count | SAM 3 error | SAM 3 duplicates | SAM 3 IDs on more than one extinguisher |
|---|---|---|---|---|---|---|---|---|
| room003 | 3 | 4 | +1 | 1 | 2 | -1 | 1 | 1 (on 3) |
| room004 | 2 | 3 | +1 | 1 | 2 | +0 | 1 | 1 (on 2) |
| room005 | 1 | 2 | +1 | 1 | 1 | +0 | 0 | 0 |
| room006 | 1 | 2 | +1 | 1 | 1 | +0 | 0 | 0 |
| room007 | 1 | 2 | +1 | 1 | 1 | +0 | 0 | 0 |
| room008 | 1 | 1 | +0 | 0 | 1 | +0 | 0 | 0 |
| Total | 9 | 14 | +5 | 5 | 8 | -1 | 2 | 2 |

| Room | Frames | Frames with a box (YOLOE) | Frames with a box (SAM 3) | Only SAM 3 | Only YOLOE |
|---|---|---|---|---|---|
| room003 | 595 | 276 | 406 | 130 | 0 |
| room004 | 225 | 111 | 166 | 55 | 0 |
| room005 | 111 | 71 | 111 | 40 | 0 |
| room006 | 117 | 59 | 117 | 58 | 0 |
| room007 | 167 | 109 | 112 | 3 | 0 |
| room008 | 88 | 49 | 56 | 7 | 0 |
| Total | 1303 | 675 | 968 | 293 | 0 |

The next two tables use the 968 frames with a SAM 3 box as reference. Box height is the share of the image height.

| SAM 3 box height | Frames | YOLOE detection rate |
|---|---|---|
| 0.0 to 0.3 | 110 | 71 % |
| 0.3 to 0.4 | 61 | 84 % |
| 0.4 to 0.5 | 122 | 93 % |
| 0.5 to 0.6 | 191 | 89 % |
| 0.6 to 0.7 | 200 | 72 % |
| 0.7 to 0.8 | 112 | 57 % |
| 0.8 to 0.9 | 122 | 40 % |
| 0.9 to 1.0 | 50 | 12 % |

| Extinguisher in the image | Frames | YOLOE detection rate |
|---|---|---|
| Complete | 714 | 81 % |
| Cut off at the top or bottom edge | 254 | 37 % |

| Room | YOLOE time (s) | SAM 3 time (s) |
|---|---|---|
| room003 | 16 | 87 |
| room004 | 8 | 38 |
| room005 | 6 | 24 |
| room006 | 6 | 25 |
| room007 | 7 | 29 |
| room008 | 5 | 20 |

Time: method step only, including model loading.

| Room | YOLOE peak GPU memory (GB) | SAM 3 peak GPU memory (GB) |
|---|---|---|
| room003 | 0.2 | 6.9 |
| room004 | 0.2 | 6.2 |
| room005 | 0.2 | 6.0 |
| room006 | 0.2 | 6.0 |
| room007 | 0.2 | 6.0 |
| room008 | 0.2 | 5.9 |

## 3. Observations

1. **There were no false detections.** No pictogram sign received a box. Exception: in room008 (frames 32 to 37), SAM 3 places a box where the extinguisher is hidden behind a display case.
2. **There were no missed extinguishers.** Both methods detected each of the 9 extinguishers at least once.
3. **YOLOE counts one extinguisher twice when its track is interrupted.** This causes all 5 extra IDs. In 4 cases, YOLOE gives no box for 1.2 to 4.4 s and the tracker starts a new ID. In room007, the ID changes between two consecutive frames while the camera approaches.
4. **YOLOE misses extinguishers that are close to the camera or cut off.** YOLOE has no box in 293 of the 968 frames in which SAM 3 has one. In these frames, the median box height is 72 % of the image height, compared with 57 % in frames with a box from both methods. The detection rate falls from 89 % at a box height of 0.5 to 0.6 to 12 % at 0.9 to 1.0, and from 81 % to 37 % when the extinguisher is cut off.
5. **SAM 3 keeps one ID when the camera moves to the next extinguisher.** In the two rooms with more than one extinguisher, one ID covers all of them. A duplicate ID partly compensates for this by chance.
6. **YOLOE runs faster and needs less memory than SAM 3.** The method step takes 4 to 5 times less time and about 30 times less GPU memory.
7. **The runs are repeatable.** The room003 runs give the same IDs as exp019 (YOLOE) and exp021 (SAM 3).

## 4. Conclusions

1. The count error ranks SAM 3 first (absolute error 1 against 5). The assignment of IDs does not support this ranking. SAM 3 counts correctly in the four rooms with one extinguisher but does not separate extinguishers in the two rooms with several.
2. Close views cause 4 of the 5 YOLOE duplicates. When the extinguisher is close to the camera or cut off, YOLOE gives no box for 1.2 to 4.4 s. After the gap, the tracker cannot reconnect the old ID and starts a new one.
3. The evaluation must assign IDs to objects. The count error alone hides errors that cancel out.

Limitations: six videos. Each room contains at most three extinguishers. The height limit in Section 5 comes from the same videos and is not tested on new data.

## 5. Recommendations

1. Record each extinguisher completely in the image, with a height below about 60 % of the image height.
