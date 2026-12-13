<!-- pandoc research-paper.md -o research-paper.pdf --pdf-engine=xelatex -V geometry:margin=2.5cm -->

---
header-includes:
  - \usepackage[labelsep=period]{caption}
  - \renewcommand{\figurename}{Fig.}
---

# Title: Open-vocabulary detection on consumer walkthrough video finds safety assets but misses wall sockets
# Author: Vladislav Stefanov

**Glossary**

| Term | Meaning |
|---|---|
| BIM | Building information modelling |
| MEP | Mechanical, electrical and plumbing (building services) |
| Camera pose | Position and orientation of the camera when a frame was recorded |
| SfM | Structure from motion: camera poses and 3D points computed from overlapping images |
| COLMAP | Open-source SfM software |
| SAM 3 | Segment Anything Model 3, a model for open-vocabulary detection, segmentation and tracking |
| Open-vocabulary detection | Detection of object types named in a text prompt, without training on labelled examples of those types |
| Precision | Share of the detected asset points that are correct |
| Recall | Share of the ground-truth assets that are found |

# 1. Introduction

## 1.1 Background

Building maintenance depends on accurate information about the components installed in a building and their locations. In maintenance, such a component is called an asset: a building element or piece of equipment that is inspected and maintained, such as a fire extinguisher, an exit sign, or a wall socket. In many existing buildings asset information is incomplete, obsolete or fragmented, which can cause time loss or cost increases in maintenance. The majority of existing buildings is not yet maintained with building information modeling (BIM), the digital model in which such maintenance information can be stored [1].

Missing or unreliable asset information can lead to measuring and recording on site again what the building contains. Inadequate interoperability, the failure to exchange and manage building information such as asset data across systems, was estimated to cost the US capital facilities industry $15.8 billion in 2002. Owners and operators carried two-thirds of that cost, most of it during operation and maintenance [2].

For measuring a building, laser scanning is widely used, but turning scans into building models (scan-to-BIM) is costly and still mainly manual [1], as well as time-consuming and labor-intensive [3]. Cameras are cheaper than laser scanners, even though measuring 3D geometry from images is less accurate [4]. Images also have an advantage for small elements, which are detected significantly less reliably in point clouds than in images [5]. A walkthrough video recorded with a consumer device is therefore an attractive low-cost input for an asset inventory.

Pretrained open-vocabulary models such as SAM 3 now detect, segment and track objects named in a text prompt, also on datasets they were not trained on [6]. Structure from motion (SfM), for example with COLMAP, recovers the camera pose (i.e., the position and orientation of the camera) in each frame [7]. It is still unclear whether these models, combined with SfM, give a reliable inventory of building assets.

## 1.2 Related work

Previous studies have detected building assets in images from different capture devices, using either trained or open-vocabulary detectors. They also differ in the number of asset types they cover and in whether they evaluate each physical asset or each detection in an image [8, 9, 10].

An open-set detector locates exit signs without training data in [8], but only for this one asset type. The signs are detected and located in the data of a professional indoor mobile mapping device, which records a point cloud and panoramas with depth maps. The detector, Grounding DINO, is used with a text prompt, because creating training data is time-consuming and costly. Each detection is projected into 3D with the depth map and the capture position, and the results are evaluated per image tile and per physical sign. Exit signs were chosen because they are placed in highly visible places. False positives are still removed manually.

Fire-ART [9] locates many asset types per asset, but needs a trained detector. It builds a dataset of 15 firefighting asset types and trains the YOLOv8 instance segmentation model on it. Handheld 360° walkthrough videos are converted into perspective images, reconstructed into a point cloud and clustered into one point per asset. The results are compared per asset with a ground truth of manually measured asset locations, using precision and recall. The detector depends on labeled training data: asset types with few training images or with similar-looking objects are recognized less reliably, and the authors propose to enlarge the dataset to address this. An open-vocabulary detector, as used in [8], would not need such a dataset.

Both detector types are compared directly in [10], but only per bounding box in the image. A fine-tuned YOLO11 detector and three open-vocabulary models, Grounding DINO, Grounded SAM 2 and DETIC, are tested on images of 10 mechanical, electrical and plumbing (MEP) component types recorded by a ground robot on a construction site. No results per physical asset are reported.

Choosing between a trained and an open-vocabulary detector is a trade-off. A fine-tuned closed-set detector works only for the classes it was trained on, so every asset type needs labeled examples [10]. Open-vocabulary detectors avoid this step, but the evidence on their accuracy is mixed. For MEP components, fine-tuned detectors still largely outperform them [10], while for exit signs an open-set detector found every instance [8].

None of these studies evaluates open-vocabulary detection per asset for several asset types or compares consumer capture devices. The open-vocabulary detector in [8] is tested on exit signs alone, while the 15 asset types in [9] rely on a trained detector. Each study also records every building with one device, and the studies differ in building, asset types and device, so the effect of the device cannot be isolated. To the best of the author's knowledge, no other published study addresses either point.

## 1.3 Contributions

To address both gaps, this study evaluates open-vocabulary detection per asset on several asset types and compares consumer capture devices on the same route. Its contributions are:

1. **A reusable evaluation pipeline.** It consists of a capture protocol, a hand-counted ground truth, the labeling of every detected point and precision and recall. It is applied to 59 assets of seven types in three scenes, each recorded along the same route with a smartphone, smart glasses and a 360° camera.
2. **Asset detection pipeline.** An on-premises pipeline turns one walkthrough video into a point and a photo per detected asset. Instead of a trained detector, it prompts SAM 3 [6] with the name of each asset type. Its results on these data serve as a baseline against which other detection and localization methods can be compared.

The rest of the paper follows the order of the work. Section 2 describes the design constraints, the evaluation pipeline with its metrics, the evaluation data, and the detection pipeline. Section 3 reports the results per device and per asset type. Section 4 interprets the results, compares them with earlier studies and states the limitations and future work. Section 5 concludes the paper.

# 2. Methods

<!-- METHODS SKELETON (2026-12-13). Process: one paragraph at a time: draft -> facts checked against files -> user reads for argument -> verified. Verified paragraphs are not reopened before the final pass. New findings for other sections go to the parking lot. Decisions: decisions.md 79-87.

A. Design constraints
- A1 What the use case demands: output, input, on-premises, licenses, devices. [verified]

B. Evaluation pipeline
- B1 Method under test is a replaceable step; Fig. 1. [verified]
- B2 Capture protocol as a step list: before (ground truth count, start point), settings per device, during the walk (half speed, every room, turn once, ceiling in view, lens free). [verified]
- B3 Ground truth and labeling rules: region of interest, double door = one, labels correct/duplicate/false positive from the photo. [verified]
- B4 Metrics: TP/FP/FN, P, R, F1; processing time, peak GPU memory of SAM 3 detection, pose coverage. [verified]

C. Evaluation data
- C1 Scenes and devices, Table I; S25 recorded in 4K (protocol 1080p), 360° exported at 4K in the phone app. [verified]
- C2 Seven scored asset types, ceiling lights excluded, Table II; wall-socket share. [verified]

D. Detection pipeline
- D1 Overview, Fig. 2, output = 3D floor model (define once). [draft]
- D2 Six steps with full parameters. Missing: 360° views 1280 x 1280 px; non-360 exhaustive matching + incremental mapper; step 4 filters (2x median ray outliers, >= 90 % rays in front, spread ~2.6 deg, merge keeps point seen in most frames, photo 30 % margin, 400 px); step 5 (MoGe-2 every 4th posed frame, scale = median COLMAP/MoGe depth ratio, 2 cm voxels, Manhattan walls from 5 cm grid of wall points above 1.0 m); merge the MoGe-2 paragraph into step 5. [draft]
- D Why COLMAP: background research -> [11] (standard tool) + BSD license [16]. [draft]
- D3 Why SAM 3: YOLOE test and background research. [draft]
- D4 Why grouping by tracks. [draft]
- D5 Implementation: 2x RTX 4090, Ryzen 9 7950X, 128 GB RAM, pycolmap 4.2.1, MoGe-2 ViT-L normal, SAM 3 video predictor, eight prompts. [draft]

Parking lot (not now)
- IV-B Limitations: photo-based matching (no localization), single annotator, SAM 3 out-of-memory crashes (door recall of S25/glasses likely understated), per-video coordinate frame.
- Contribution 2: "detection and localization methods" overclaims localization.
- Availability statement (code and data on request) before References.
- Results: add pose coverage, processing time, peak GPU memory; recount S25/glasses pose coverage.
- Final pass: American spelling ("labelled"), A1 sentence on P/R -> point to II-B, PDF build.
-->

## 2.1 Design constraints

The requirements were set with a company that performs building inventory inspections. The output has to be an asset list with the count and the approximate position of each asset per type, plus a photo of each asset so that an inspector can check it. The only input is one walkthrough video of a floor, without a floor plan, since low-cost video capture is the reason for this study [1], [4]. All processing runs on a local workstation, so that building data does not leave the premises. All models and code have a license for commercial use, so that a company can apply the pipeline in practice. The correctness of the asset list is measured with precision and recall after every detected point has been labelled by hand. Suitability for handheld and wearable capture is tested by recording the same route with three consumer devices.

## 2.2 Evaluation pipeline

Detection methods are evaluated in a pipeline in which the method under test is a replaceable step (Fig. 1). The pipeline records walkthrough videos with a fixed capture protocol, passes each video to the method under test, and scores the detected assets against a hand-counted ground truth. Any method that outputs a list of detected assets, each with a type and a photo, can take this place. In this paper, the method under test is the detection pipeline of Section 2.4 (Fig. 2).

![Evaluation pipeline. Each walkthrough video, recorded with the capture protocol, is processed by the method under test. Its detected assets, each with a type and a photo, are labeled against a hand-counted ground truth and then evaluated. The method under test is replaceable; in this paper, it is the detection pipeline of Fig. 2.](figures/evaluation.png)

### 2.2.1 Capture protocol

Each scene is recorded with a fixed capture protocol, so that differences between videos come from the device and not from the walk:

1. Before the walk, the assets of each type inside the region of interest are counted by hand (the ground truth).
2. A start point is chosen; every walk starts and ends there, so that the camera path forms a loop that limits drift of the reconstruction.
3. Each device records one continuous video along the same route, one device after the other.
4. The walk is done at about half the normal walking speed with slow turns, to reduce motion blur.
5. The walk enters every room and corridor of the region of interest and turns once inside each room.
6. The ceiling is kept in view regularly, and the lens is never covered by a hand.

### 2.2.2 Ground truth and labeling

Both the ground truth and the labels of the detected assets are made by hand. The ground truth is the number of assets per type inside the region of interest, which consists of the rooms and corridors that the walk enters; a double door counts as one door. Every detected asset is labeled from its photo as correct, duplicate, or false positive. A detected asset is correct when its photo shows an asset of the prompted type, and a duplicate when that asset already has a correct detection; any other detection is a false positive. The position of a detected asset is not compared with a ground-truth position, so the evaluation measures detection and counting but not localization.

### 2.2.3 Metrics

Detection quality is measured with precision, recall, and F1-score, the measures used for per-asset evaluation in [8], [9]. For one asset type in one video, a true positive (TP) is a detected asset labeled correct. Duplicates and false positives both count as false positives (FP), and a ground-truth asset without a correct detection is a false negative (FN). Correct detections in excess of the ground-truth count are counted as FP, so that TP + FN equals the ground-truth count. Precision $P$, recall $R$, and F1-score $F_1$ are

$$P = \frac{\mathrm{TP}}{\mathrm{TP} + \mathrm{FP}}, \qquad R = \frac{\mathrm{TP}}{\mathrm{TP} + \mathrm{FN}}, \qquad F_1 = \frac{2PR}{P + R}.$$

Precision is the share of the detected assets that are correct, so duplicates lower it because each one is a further detection to check. Recall is the share of the assets present that are detected, and the F1-score is the harmonic mean of both. Pooled scores over asset types, scenes, or devices sum TP, FP, and FN before dividing.

The cost of a method is measured with its processing time and its peak GPU memory. Processing time is the wall-clock time from the input video to the output of the method on the workstation described in Section 2.4. Peak GPU memory is the largest amount of GPU memory allocated by SAM 3 during the detection of one asset type; the memory of the other steps was not recorded. For the detection pipeline of this paper, pose coverage is reported as well: the share of the frames given to SfM that receive a camera pose in the largest reconstructed model. An asset that is seen only in frames without a pose cannot be located.

## 2.3 Evaluation data

The evaluation data consist of nine videos: three scenes, each recorded with three consumer devices. The scenes are a lecture podium in a university building (scene001), an office space in a university building (scene002), and a basement hall in an office building (scene003). The protocol specified 1080p for the S25 (Table I), but all three S25 videos were recorded in 4K; the detection pipeline scales both to the same frame size of 1920 x 1080 pixels (Section 2.4). The 360° videos were exported from the Insta360 phone app as equirectangular 4K videos, and the glasses videos were transferred through the Meta AI phone app.

TABLE I. Capture devices and recorded videos

| Device | Protocol settings | Holding | Recorded resolution | Frame rate | Video length |
|---|---|---|---|---|---|
| Samsung Galaxy S25 | Rear main camera, landscape, 1080p, 30 fps, stabilization off | Chest height, tilted slightly downward | 3840 x 2160 | 30 fps | 157-351 s |
| Ray-Ban Meta glasses (Gen 2) | Default video mode | Worn; head turned toward the ceiling in each room | 1504-1552 x 2016-2064 (portrait) | 30 fps | 169-301 s |
| Insta360 X6 | 360° video mode, 30 fps | Selfie stick above the head | 3840 x 1920 (equirectangular) | 30 fps | 117-294 s |

Seven asset types were scored: fire extinguisher, fire hose reel, emergency exit sign, security camera, interior door, light switch and wall socket. Ceiling lights were detected as well but not scored, because many lamps hang at the edge of the region of interest and could not be counted reliably by hand. The ground truth contains 59 assets (Table II), and each of them appears in every video.

TABLE II. Ground truth per scene

| Asset type | scene001 | scene002 | scene003 | Total |
|---|---|---|---|---|
| Fire extinguisher | 0 | 1 | 1 | 2 |
| Fire hose reel | 0 | 1 | 1 | 2 |
| Emergency exit sign | 0 | 1 | 1 | 2 |
| Security camera | 1 | 1 | 1 | 3 |
| Interior door | 1 | 4 | 7 | 12 |
| Light switch | 0 | 2 | 0 | 2 |
| Wall socket | 28 | 8 | 0 | 36 |
| Total | 30 | 18 | 11 | 59 |

Wall sockets make up 36 of the 59 assets, so the pooled scores are also reported without them.

## 2.4 Asset detection pipeline

The detection pipeline locates assets with an open-vocabulary detector that is prompted with the name of each asset type, so it needs no training data (Fig. 2). One command converts a walkthrough video into a 3D floor model: a room scan, walls derived from the floor outline, and one point with a photo per detected asset.

![Detection pipeline from one walkthrough video to the 3D floor model. Steps 1 to 6 turn the video into a floor outline and a list of detected assets, each with a type, a photo, and a position. The detected assets are the input of the evaluation pipeline in Fig. 1.](figures/pipeline.png)

1. *Frames.* Frames are extracted at 10 fps, so that the motion between frames is small enough for tracking. A 360° video is sampled at 5 fps, and each panorama is rendered as 12 overlapping perspective views, which the later steps process like normal frames.
2. *Camera poses.* COLMAP [7] estimates the camera pose of every fourth frame with incremental SfM. For 360° video, all poses are estimated at once with global SfM [11], because incremental SfM split a 360° test clip into many separate models.
3. *Detection.* SAM 3 [6] detects and tracks each asset type in the frames, with the type name as the text prompt. Eight types are prompted: the seven scored types and ceiling light. For 360° video, detection runs on the eight level and upward views.
4. *Asset location.* Each SAM 3 track becomes one detected asset, so that an asset seen in many frames is counted once. Its position is the point closest to the rays from the camera centers through the box centers of the track, and tracks whose rays do not meet near one point are dropped. Detected assets of the same type that lie close together are merged, and the frame with the largest box becomes the photo of the asset.
5. *Floor outline.* SfM from one camera has no metric scale, so MoGe-2 [12] estimates metric depth for a subset of the posed frames. The depth maps are fused into a room scan in meters, from which the floor, the ceiling, and a rectilinear outline of the walls are extracted. The detected assets are moved into the frame of this scan.
6. *3D floor model.* A browser page shows the room scan, the walls from the floor outline, and the detected assets with their photos and the count per type.

SAM 3 was chosen as the detector because it returns segmentation masks and unique identities for all object instances that match a short noun phrase [6]. It therefore needs no training data, and each asset keeps one identity across the video. In an earlier test on six videos with nine fire extinguishers, YOLOE [13] with BoT-SORT tracking counted 14 extinguishers, 5 of them duplicates, whereas SAM 3 counted 8 and drew a box around an extinguisher in 968 of the 1,303 frames, against 675 frames for YOLOE.

Detections are grouped into assets by their SAM 3 tracks, not in 3D. SAM 3 returns masks with object identities that are preserved across video frames [6], so the detections of one asset form one track before any 3D step. Track-based grouping needs only the 2D boxes and the camera poses. Other methods group detections in 3D instead. Open-vocabulary 3D instance segmentation first predicts class-agnostic 3D instance masks and then labels them with information from the 2D images [14], [15]. Fire-ART clusters a segmented point cloud and represents each cluster by one point with an asset type [9].

COLMAP was chosen for the camera poses because it is the standard tool for image-based 3D reconstruction [11] and because its BSD license allows commercial use [16].

All runs used one workstation with two NVIDIA GeForce RTX 4090 GPUs (24 GB each), an AMD Ryzen 9 7950X CPU, and 128 GB of RAM, with SAM 3 (facebook/sam3 checkpoint), COLMAP 4.3.0.dev0, pycolmap 4.2.1 for 360° video, and MoGe-2 (ViT-L).

# 3. Results

## 3.1 Asset detection per device

Table III shows the pooled results per device. The S25 has the highest precision (0.57), and the Insta360 has the highest recall (0.42). The Insta360 also produces more than three times as many points as the S25 (95 against 28), 16 of which are duplicates and 54 false positives. When wall sockets are left out, recall rises to 0.65 for the S25, 0.61 for the glasses and 0.96 for the Insta360, which then finds 22 of the remaining 23 assets.

TABLE III. Pooled results per device over the three scenes (59 assets)

| Device | Detected | Correct | Duplicate | False positive | Precision | Recall | Recall without sockets (23 assets) |
|---|---|---|---|---|---|---|---|
| Samsung Galaxy S25 | 28 | 16 | 1 | 11 | 0.57 | 0.27 | 0.65 |
| Ray-Ban Meta glasses | 36 | 15 | 0 | 21 | 0.42 | 0.25 | 0.61 |
| Insta360 X6 | 95 | 25 | 16 | 54 | 0.26 | 0.42 | 0.96 |

The scenes give very different results. In scene003, which has no wall sockets, the S25 reaches a precision of 0.80 and a recall of 0.73, and the Insta360 finds all 11 assets at a precision of 0.20. In scene001, where 28 of the 30 assets are wall sockets, no device gets above a recall of 0.10.

## 3.2 Asset detection per asset type

Table IV breaks the results down by asset type. Fire extinguishers, fire hose reels and emergency exit signs are found in every video that contains them, on all three devices, although each type has only two instances per device. Wall sockets are almost never found: 1 of 36 with the S25 and with the glasses, and 3 of 36 with the Insta360. Interior doors account for 14 of the 16 Insta360 duplicates.

TABLE IV. Recall (correct / ground truth) and precision per asset type, pooled over the scenes

| Asset type | S25 recall | Glasses recall | Insta360 recall | S25 precision | Glasses precision | Insta360 precision |
|---|---|---|---|---|---|---|
| Fire extinguisher | 2/2 | 2/2 | 2/2 | 0.67 | 0.67 | 0.50 |
| Fire hose reel | 2/2 | 2/2 | 2/2 | 1.00 | 1.00 | 1.00 |
| Emergency exit sign | 2/2 | 2/2 | 2/2 | 0.67 | 0.50 | 0.18 |
| Security camera | 1/3 | 2/3 | 3/3 | 0.50 | 0.67 | 0.30 |
| Interior door | 8/12 | 5/12 | 12/12 | 0.57 | 0.29 | 0.25 |
| Light switch | 0/2 | 1/2 | 1/2 | - | 0.50 | 0.14 |
| Wall socket | 1/36 | 1/36 | 3/36 | 0.25 | 0.20 | 0.23 |

# 4. Discussion

## 4.1 Interpretation

Without any training data, the pipeline finds distinctive safety assets in consumer walkthrough video, but it does not yet produce a complete inventory. Fire extinguishers, fire hose reels and exit signs were found with every device, in line with the complete recall for exit signs reported with an open-vocabulary prompt in [8]. Small fixtures are the main weakness, as almost no wall sockets were found.

Without training data, the pipeline stays below a trained detector in precision, but far above open-vocabulary results on MEP components. These studies use other buildings, asset types and units of evaluation, so the comparison is indicative only. For MEP components on a construction site, three open-vocabulary models reached a precision of at most 0.02 per bounding box, against 0.87 for a fine-tuned YOLO11 [10]. For exit signs, a text prompt found all 16 signs at a precision of 0.48, and a higher confidence threshold raised the precision to 0.83 at a recall of 0.94 [8]. The trained detector of Fire-ART reached a precision of 0.82 and 0.94 and a recall of 0.67 and 0.84 per asset in its two case studies [9]. The pipeline reached a precision of 0.26 to 0.57 per device. Its recall of 0.25 to 0.42 rises to 0.61 to 0.96 without wall sockets, which is in the range of the trained detector.

The capture device mainly shifts the balance between recall and precision. The 360° camera covers more directions per frame than the other two devices, which is the most likely reason for its high recall without sockets (0.96). It also gives the most false positives and duplicates. Most duplicates are doors: for a large object, the box centre falls on a different part of the object from each viewpoint, so the points of one door can end up more than the 0.5 m merge distance apart. The study in [9] describes the opposite problem, where two fire extinguishers next to each other were clustered into one and the extinguisher recall dropped to 50 %. A single merge distance therefore does not suit both large and small assets. The S25 gives the cleanest list, and the glasses fall between the two other devices.

## 4.2 Limitations

The evaluation covers three scenes with 59 assets, recorded on one day by one person, and each video was processed only once. The safety asset types have only two instances per device, so their complete recall is not a reliable estimate. Wall sockets dominate the ground truth and pull the pooled recall down, which is why the results are also given per type and without sockets. All detected points were labelled by one person from their photos. Ceiling lights and further asset types were not scored, and the position accuracy of the asset points was not measured.

## 4.3 Future work

Each of the main error sources points to a next step. A merge distance per asset type or object size could remove the door duplicates, downward views or a lower camera position could help with wall sockets, and a confidence threshold or a second check could reduce false positives. Measuring the position error, recording more scenes with more instances per type and adding a second annotator would make the results more reliable. Because the evaluation pipeline is reusable, other detectors, such as a fine-tuned model, can be compared on the same videos.

# 5. Conclusion

A local pipeline that turns one consumer walkthrough video into an asset list with photos finds distinctive safety assets on all three tested devices without any training data, but it misses almost all wall sockets. The smartphone produces the most precise list. The 360° camera finds nearly every asset apart from sockets, at the cost of many duplicates and false positives. The evaluation pipeline provides a baseline against which other detection and reconstruction methods can be compared.

# References

[1] R. Volk, J. Stengel, and F. Schultmann, "Building information modeling (BIM) for existing buildings: Literature review and future needs," *Automation in Construction*, vol. 38, pp. 109-127, 2014, doi: 10.1016/j.autcon.2013.10.023.

[2] M. P. Gallaher, A. C. O'Connor, J. L. Dettbarn, Jr., and L. T. Gilday, "Cost analysis of inadequate interoperability in the U.S. capital facilities industry," National Institute of Standards and Technology, Gaithersburg, MD, USA, Rep. NIST GCR 04-867, Aug. 2004.

[3] N. Montás-Laracuente *et al.*, "A systematic review of artificial intelligence for capturing real-world structures into building information modelling," *Journal of Building Engineering*, vol. 113, Art. no. 114093, 2025, doi: 10.1016/j.jobe.2025.114093.

[4] N. Abreu, A. Pinto, A. Matos, and M. Pires, "Procedural point cloud modelling in scan-to-BIM and scan-vs-BIM applications: A review," *ISPRS International Journal of Geo-Information*, vol. 12, no. 7, Art. no. 260, 2023, doi: 10.3390/ijgi12070260.

[5] Y. Pan, A. Braun, I. Brilakis, and A. Borrmann, "Enriching geometric digital twins of buildings with small objects by fusing laser scanning and AI-based image recognition," *Autom. Constr.*, vol. 140, Art. no. 104375, 2022, doi: 10.1016/j.autcon.2022.104375.

[6] N. Carion *et al.*, "SAM 3: Segment anything with concepts," arXiv preprint arXiv:2511.16719, 2025.

[7] J. L. Schönberger and J.-M. Frahm, "Structure-from-motion revisited," in *Proc. IEEE Conf. Comput. Vis. Pattern Recognit. (CVPR)*, 2016.

[8] S. De Geyter, M. Bassier, H. De Winter, and M. Vergauwen, "Object detection and localisation for BIM enrichment," *Int. Arch. Photogramm. Remote Sens. Spatial Inf. Sci.*, vol. XLVIII-1/W2-2023, 2023, doi: 10.5194/isprs-archives-XLVIII-1-W2-2023-155-2023.

[9] Y. Wen, Y. Qiao, C. C. Lam, I. Brilakis, S. Lee, and M. O. Wong, "Semantic BIM enrichment for firefighting assets: Fire-ART dataset and panoramic image-based 3D reconstruction," arXiv preprint arXiv:2511.01399, 2025.

[10] A. Abdalwhab, A. Imran, S. Heydarian, I. Iordanova, and D. St-Onge, "Are open-vocabulary models ready for detection of MEP elements on construction sites," in *Proc. 42nd Int. Symp. Autom. Robot. Constr. (ISARC)*, 2025.

[11] L. Pan, D. Baráth, M. Pollefeys, and J. L. Schönberger, "Global structure-from-motion revisited," in *Proc. Eur. Conf. Comput. Vis. (ECCV)*, 2024. [Online]. Available: https://arxiv.org/abs/2407.20219

[12] R. Wang *et al.*, "MoGe-2: Accurate monocular geometry with metric scale and sharp details," in *Advances in Neural Information Processing Systems (NeurIPS)*, 2025. [Online]. Available: https://arxiv.org/abs/2507.02546

[13] A. Wang, L. Liu, H. Chen, Z. Lin, J. Han, and G. Ding, "YOLOE: Real-time seeing anything," in *Proc. IEEE/CVF Int. Conf. Comput. Vis. (ICCV)*, 2025. [Online]. Available: https://arxiv.org/abs/2503.07465

[14] A. Takmaz, E. Fedele, R. W. Sumner, M. Pollefeys, F. Tombari, and F. Engelmann, "OpenMask3D: Open-vocabulary 3D instance segmentation," in *Proc. Adv. Neural Inf. Process. Syst. (NeurIPS)*, 2023. [Online]. Available: https://arxiv.org/abs/2306.13631

[15] M. E. A. Boudjoghra *et al.*, "Open-YOLO 3D: Towards fast and accurate open-vocabulary 3D instance segmentation," in *Proc. Int. Conf. Learn. Represent. (ICLR)*, 2025. [Online]. Available: https://arxiv.org/abs/2406.02548

[16] COLMAP contributors, "COLMAP," GitHub repository, license file COPYING.txt. [Online]. Available: https://github.com/colmap/colmap. Accessed: Dec. 13, 2026.

