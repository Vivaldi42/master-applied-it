<!-- pandoc research-paper.md -o research-paper.pdf --pdf-engine=xelatex -V geometry:margin=2.5cm -->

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

# I. Introduction

## A. Background

Building maintenance depends on accurate information about the components installed in a building and their locations. In maintenance, such a component is called an asset: a building element or piece of equipment that is inspected and maintained, such as a fire extinguisher, an exit sign, or a wall socket. In many existing buildings asset information is incomplete, obsolete or fragmented, which can cause time loss or cost increases in maintenance. The majority of existing buildings is not yet maintained with building information modeling (BIM), the digital  model in which such maintenance information can be stored [1].

Missing or unreliable asset information can lead to measuring and recording on site again what the building contains. Inadequate interoperability, the failure to exchange and manage building information such as asset data across systems, was estimated to cost the US capital facilities industry $15.8 billion in 2002. Owners and operators carried two-thirds of that cost, most of it during operation and maintenance [2].

For measuring a building, laser scanning is widely used, but turning scans into building models (scan-to-BIM) is costly and still mainly manual [1], as well as time-consuming and labour-intensive [3]. Cameras are cheaper than laser scanners, even though measuring 3D geometry from images is less accurate [4]. Images also have an advantage for small elements, which are detected significantly less reliably in point clouds than in images [5]. A walkthrough video recorded with a consumer device is therefore an attractive low-cost input for an asset inventory.

Pretrained open-vocabulary models such as SAM 3 now detect, segment and track objects named in a text prompt, also on datasets they were not trained on [6]. Structure from motion (SfM), for example with COLMAP, recovers the camera pose (i.e., the position and orientation of the camera) in each frame [7]. It is still unclear whether these models give a reliable inventory of building assets.

## B. Related work

Previous studies have detected building assets in images from different capture devices, using either trained or open-vocabulary detectors. They also differ in the number of asset types they cover and in whether they evaluate each physical asset or each detection in an image.

An open-set detector locates exit signs without training data in [8], but only for this one asset type. The signs are detected and located in the data of a professional indoor mobile mapping device, which records a point cloud and panoramas with depth maps. The detector, Grounding DINO, is used with a text prompt, because creating training data is time-consuming and costly. Each detection is projected into 3D with the depth map and the capture position, and the results are evaluated per image tile and per physical sign. Exit signs were chosen because they are placed in highly visible places. False positives are still removed manually.

Fire-ART [9] locates many asset types per asset, but needs a trained detector. It builds a dataset of 15 firefighting asset types and trains the YOLOv8 instance segmentation model on it. Handheld 360° walkthrough videos are converted into perspective images, reconstructed into a point cloud and clustered into one point per asset. The results are compared per asset with a ground truth of manually measured asset locations, using precision and recall. The detector depends on labelled training data: asset types with few training images or with similar-looking objects are recognised less reliably, and the authors propose to enlarge the dataset to address this. An open-vocabulary detector, as used in [8], would not need such a dataset.

Both detector types are compared directly in [11], but only per bounding box in the image. A fine-tuned YOLO11 detector and three open-vocabulary models, Grounding DINO, Grounded SAM 2 and DETIC, are tested on images of 10 mechanical, electrical and plumbing (MEP) component types recorded by a ground robot on a construction site. No results per physical asset are reported.

Choosing between a trained and an open-vocabulary detector is a trade-off. A fine-tuned closed-set detector works only for the classes it was trained on, so every asset type needs labelled examples [11]. Open-vocabulary detectors avoid this step, but the evidence on their accuracy is mixed. For MEP components, fine-tuned detectors still largely outperform them [11], while for exit signs an open-set detector found every instance [8].

None of these studies evaluates open-vocabulary detection per asset for several asset types or compares capture devices. The open-vocabulary detector in [8] is tested on exit signs alone, while the 15 asset types in [9] rely on a trained detector. Each study also records with one setup, and the setups differ in building, asset types and device, so the effect of the device cannot be isolated. To the best of the author's knowledge, no other published study addresses either point.

## C. Contributions

Section II also shows that existing per-asset evaluations [8], [9] cover one asset type or need a trained detector, and that no study has evaluated such a pipeline on several asset types without training data while comparing consumer capture devices on the same space. The objectives of this study are to define requirements and metrics for video-based inventory support, to identify approaches that can meet them, to combine these approaches into a pipeline that identifies and localises assets, and to evaluate the pipeline in real buildings. The study contributes (1) a local pipeline that uses open-vocabulary detection instead of a trained detector to turn one walkthrough video into asset locations with a photo of each found asset, together with its results on three scenes and three consumer devices as a baseline, and (2) an evaluation pipeline, consisting of a capture protocol, ground truth, per-point labelling and metrics, that can be reused to compare other detection and reconstruction methods.

# II. Related Work

## A. Asset information from captured data

Only two of these studies evaluate per physical asset with precision and recall: [8] on 16 exit signs and [9] on 124 assets in its second case. They report position errors of about 0.04 m for signs against a clear background [8] and a mean error of 0.43 m to 0.62 m [9]. The study in [10] scores 2D masks and rendered 2D boxes instead of individual assets. None of the studies compares capture devices on the same space; [9] used an Insta360 X3 and an X4, but each in a different building.

## B. Detection of building assets

For MEP elements recorded by a ground robot, a fine-tuned YOLO11 model reached a precision of 0.87, while three open-vocabulary models without fine-tuning stayed at or below 0.02 [11]. For exit signs, on the other hand, a text prompt found all 16 signs in [8], at a precision of 48.48 % with a confidence threshold of 0.7. Raising the threshold to 0.8 increased the precision to 83.33 % and lowered the recall to 93.75 %.

## C. Identifying each asset once and localising it

Because a video shows the same asset in many frames, the detections have to be grouped into one record per asset. One way is to track objects through the image sequence; SAM 3 gives each object an identity across video frames [6]. Another way is to lift 2D predictions onto 3D instances in a reconstructed point cloud [12], [13]. The study in [9] counts assets by clustering its labelled point cloud. In every case, camera poses are needed to place an asset in space, and SfM provides them [7], [14].

## D. Floor layout from video

Asset positions are easier to interpret when they are shown on a floor layout. Learned layout models such as SpatialLM [15] are one option, but the released SpatialLM 1.1 weights carry a non-commercial licence (CC BY-NC 4.0). Another option is a monocular model that estimates metric geometry from single images [16], fused with the SfM camera poses into a room scan from which an outline can be derived.

## E. Summary

Per-asset evaluations exist for a single asset type with open-vocabulary detection and a professional mobile mapper [8], and for a fine-tuned detector on handheld 360° walkthrough video [9]. Neither compares capture devices on the same route. To the best of the author's knowledge, no study has evaluated a pipeline without training data on several asset types on local hardware, and none has measured how the choice of consumer capture device (smartphone, smart glasses or 360° camera) affects the result on the same walk.

# III. Methods

## A. Requirements and metrics

The requirements come from the setting of building inventory inspections. The output has to be an asset list with the count and the approximate position of each asset per type, plus a photo of each asset so that an inspector can check it. The only input is one walkthrough video of a floor, without a floor plan, since low-cost capture is the reason for this study [1], [4]. All processing runs on a local workstation, so that building data does not leave the premises. The correctness of the asset list is measured with precision and recall after every detected point has been labelled by hand. Suitability for handheld and wearable capture is tested by recording the same route with three consumer devices.

## B. Pipeline

One command converts a video into an abstract model of the floor in six steps (Fig. 1).

![Fig. 1. Pipeline from one walkthrough video to the abstract model. Steps 1 to 6 turn the video into a floor outline and one point with a photo per detected asset; the dashed evaluation pipeline compares these points with a hand-counted ground truth to compute the metrics.](figures/pipeline.png)

1. *Frames.* Frames are extracted at 10 fps and scaled to at most 1920 px wide. A 360° video is sampled at 5 fps, and each frame is rendered as 12 overlapping perspective views of 90° x 90°, in four yaw directions at pitches of -35°, 0° and +35°.
2. *Camera poses.* COLMAP [7] estimates the camera poses from every fourth frame. For 360° video, the views of all frames are posed with the global mapper [14]. In a 26 s test clip, the incremental mapper split the frames into 17 separate models, whereas the global mapper placed all 259 frames in one model.
3. *Detection.* SAM 3 [6] detects and tracks each asset type, using the type name as the text prompt and one process per type. For 360° video, detection runs on the eight level and upward views.
4. *Asset location.* Each SAM 3 track becomes one asset point: the least-squares point closest to the rays from the camera centres through the box centres of the track. Tracks are dropped when fewer than 5 of their frames have a pose, when their rays are nearly parallel or when the median distance between the rays and the point exceeds 0.5 m. Points of the same type closer than 0.5 m to each other are merged into one asset. The frame with the largest box of the track is kept as the photo of the asset.
5. *Floor outline.* Depth from MoGe-2 [16] is fused with the camera poses into a room scan in metres, and a rectilinear outline is derived from it. The asset points are moved into this frame with a similarity transform fitted to the camera positions.
6. *Viewer.* A browser page shows the room scan, the outline, the asset points with their photos and the count per type.

SAM 3 was chosen as the detector after an earlier test on six videos with nine fire extinguishers. YOLOE [17] with BoT-SORT tracking counted 14 extinguishers, 5 of them duplicates. SAM 3 counted 8 and drew a box around an extinguisher in 968 of the 1,303 frames, against 675 frames for YOLOE.

## C. Evaluation design

Three scenes were recorded on 8 December 2026: a lecture podium in a university building (scene001), an office space in a university building (scene002) and a basement hall in an office building (scene003). Each scene was recorded once with each of three devices along the same route, which started and ended at the same point (Table I). The walks were done at about half the normal walking speed with slow turns, entering every room and turning once inside it.

TABLE I. Capture devices and recorded videos

| Device | Holding | Resolution | Frame rate | Video length |
|---|---|---|---|---|
| Samsung Galaxy S25 | Chest height, tilted slightly upward | 3840 x 2160 | 30 fps | 157-351 s |
| Ray-Ban Meta glasses | Worn; head turned toward the ceiling in each room | 1504-1552 x 2016-2064 (portrait) | 30 fps | 169-301 s |
| Insta360 X6 | Selfie stick above the head | 3840 x 1920 (equirectangular) | 30 fps | 117-294 s |

Seven asset types were scored: fire extinguisher, fire hose reel, emergency exit sign, security camera, interior door, light switch and wall socket. Ceiling lights were detected as well but not scored, because many lamps hang at the edge of the region of interest and could not be counted reliably by hand. The ground truth is a hand count per type inside the region of interest, meaning the rooms and corridors the walk enters, with a double door counted as one door. It contains 59 assets (Table II), and each of them appears in every video.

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

Every detected asset point was labelled by hand from its photo as correct, duplicate (a further point on an asset that already has a correct point) or false positive. Precision is the number of correct points divided by the number of detected points, and recall is the number of correct points divided by the ground-truth count. When a type has more correct points than ground-truth assets, the surplus is counted as false positives. Wall sockets make up 36 of the 59 assets, so the pooled scores are also reported without them.

# IV. Results

## A. Asset detection per device

Table III shows the pooled results per device. The S25 has the highest precision (0.57), and the Insta360 has the highest recall (0.42). The Insta360 also produces more than three times as many points as the S25 (95 against 28), 16 of which are duplicates and 54 false positives. When wall sockets are left out, recall rises to 0.65 for the S25, 0.61 for the glasses and 0.96 for the Insta360, which then finds 22 of the remaining 23 assets.

TABLE III. Pooled results per device over the three scenes (59 assets)

| Device | Detected | Correct | Duplicate | False positive | Precision | Recall | Recall without sockets (23 assets) |
|---|---|---|---|---|---|---|---|
| Samsung Galaxy S25 | 28 | 16 | 1 | 11 | 0.57 | 0.27 | 0.65 |
| Ray-Ban Meta glasses | 36 | 15 | 0 | 21 | 0.42 | 0.25 | 0.61 |
| Insta360 X6 | 95 | 25 | 16 | 54 | 0.26 | 0.42 | 0.96 |

The scenes give very different results. In scene003, which has no wall sockets, the S25 reaches a precision of 0.80 and a recall of 0.73, and the Insta360 finds all 11 assets at a precision of 0.20. In scene001, where 28 of the 30 assets are wall sockets, no device gets above a recall of 0.10.

## B. Asset detection per asset type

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

# V. Discussion

## A. Interpretation

Without any training data, the pipeline finds distinctive safety assets in consumer walkthrough video, but it does not yet produce a complete inventory. Fire extinguishers, fire hose reels and exit signs were found with every device, in line with the complete recall for exit signs reported with an open-vocabulary prompt in [8]. Small fixtures are the main weakness, as almost no wall sockets were found.

The capture device mainly shifts the balance between recall and precision. The 360° camera covers more directions per frame than the other two devices, which is the most likely reason for its high recall without sockets (0.96). It also gives the most false positives and duplicates. Most duplicates are doors: for a large object, the box centre falls on a different part of the object from each viewpoint, so the points of one door can end up more than the 0.5 m merge distance apart. The study in [9] describes the opposite problem, where two fire extinguishers next to each other were clustered into one and the extinguisher recall dropped to 50 %. A single merge distance therefore does not suit both large and small assets. The S25 gives the cleanest list, and the glasses fall between the two other devices.

## B. Limitations

The evaluation covers three scenes with 59 assets, recorded on one day by one person, and each video was processed only once. The safety asset types have only two instances per device, so their complete recall is not a reliable estimate. Wall sockets dominate the ground truth and pull the pooled recall down, which is why the results are also given per type and without sockets. All detected points were labelled by one person from their photos. Ceiling lights and further asset types were not scored, and the position accuracy of the asset points was not measured.

## C. Future work

Each of the main error sources points to a next step. A merge distance per asset type or object size could remove the door duplicates, downward views or a lower camera position could help with wall sockets, and a confidence threshold or a second check could reduce false positives. Measuring the position error, recording more scenes with more instances per type and adding a second annotator would make the results more reliable. Because the evaluation pipeline is reusable, other detectors, such as a fine-tuned model, can be compared on the same videos.

# VI. Conclusion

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

[10] M. Tang and A. Zakhor, "Indoor asset detection in large scale 360° drone-captured imagery via 3D Gaussian splatting," in *Proc. IEEE/CVF Conf. Comput. Vis. Pattern Recognit. Workshops (3DMV)*, 2026. [Online]. Available: https://arxiv.org/abs/2604.05316

[11] A. Abdalwhab, A. Imran, S. Heydarian, I. Iordanova, and D. St-Onge, "Are open-vocabulary models ready for detection of MEP elements on construction sites," in *Proc. 42nd Int. Symp. Autom. Robot. Constr. (ISARC)*, 2025.

[12] A. Takmaz, E. Fedele, R. W. Sumner, M. Pollefeys, F. Tombari, and F. Engelmann, "OpenMask3D: Open-vocabulary 3D instance segmentation," in *Proc. Adv. Neural Inf. Process. Syst. (NeurIPS)*, 2023. [Online]. Available: https://arxiv.org/abs/2306.13631

[13] M. E. A. Boudjoghra *et al.*, "Open-YOLO 3D: Towards fast and accurate open-vocabulary 3D instance segmentation," in *Proc. Int. Conf. Learn. Represent. (ICLR)*, 2025. [Online]. Available: https://arxiv.org/abs/2406.02548

[14] L. Pan, D. Baráth, M. Pollefeys, and J. L. Schönberger, "Global structure-from-motion revisited," in *Proc. Eur. Conf. Comput. Vis. (ECCV)*, 2024. [Online]. Available: https://arxiv.org/abs/2407.20219

[15] Y. Mao *et al.*, "SpatialLM: Training large language models for structured indoor modeling," in *Advances in Neural Information Processing Systems (NeurIPS)*, 2025. [Online]. Available: https://arxiv.org/abs/2506.07491

[16] R. Wang *et al.*, "MoGe-2: Accurate monocular geometry with metric scale and sharp details," in *Advances in Neural Information Processing Systems (NeurIPS)*, 2025. [Online]. Available: https://arxiv.org/abs/2507.02546

[17] A. Wang, L. Liu, H. Chen, Z. Lin, J. Han, and G. Ding, "YOLOE: Real-time seeing anything," in *Proc. IEEE/CVF Int. Conf. Comput. Vis. (ICCV)*, 2025. [Online]. Available: https://arxiv.org/abs/2503.07465
