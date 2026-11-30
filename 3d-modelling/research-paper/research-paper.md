<!-- pandoc research-paper.md -o research-paper.pdf --pdf-engine=xelatex -V geometry:margin=2.5cm -->

# Title (skipped for now)

**Abstract**

**Index Terms**

## I. Introduction

Building maintenance depends on accurate information about the components installed in a building and their locations [1]. In maintenance, such a component is called an asset: a fixed building element that is inspected and maintained, such as a fire extinguisher, a light fixture, or a ventilation unit. For many existing buildings, asset information is incomplete, outdated, or scattered across sources, and most existing buildings are not managed with building information modeling (BIM) [1].

Inventory collection is a recurring cost when a maintenance contract passes from one contractor to the next. Interviews with a Dutch maintenance contractor and with maintenance experts describe the handover process. The previous maintainer supplies an asset list, usually as spreadsheets and sometimes as annotated floor plans. Because the supplied lists are often incomplete or outdated, the new maintainer performs an inventory inspection: an on-site survey in which an inspector records every asset and its condition, in the Netherlands according to NEN 2767 [4]. For a large building such as an office, a hospital, or an airport, the inspection requires days to weeks of manual work [TODO verify: published source on the effort or cost of collecting facility information].

Digital capture of existing buildings can reduce manual recording, but established approaches are expensive. Creating a BIM model from scan data (scan-to-BIM) is costly and largely manual [1], [2]. Camera-based capture is cheaper than laser scanning but less accurate [3]. An inventory, however, primarily requires the asset types present in each room and the number of each type, while geometric accuracy is secondary. A person who walks through a building with a handheld or wearable camera records every room in a single pass, which makes video a low-cost input for inventory collection.

Recent computer vision models can count objects in video without task-specific training data. An open-vocabulary detector finds objects of classes that were not part of its training, with each class given as a text prompt [5]. Video tracking assigns each detected object one identity across frames, so the number of distinct identities estimates the number of assets. Whether the combination of open-vocabulary detection and tracking yields a correct count per room for building assets has not been established. Open-vocabulary detectors failed on specialized building components [5] but found all exit signs in panoramic images [6]. Section II reviews these results in detail.

Practical constraints of the maintenance setting also determine which methods are usable. Building data is sensitive, so the contractor prefers processing on its own hardware over cloud services. In addition, the processing time per room adds to the total inspection time.

The present study examines automatic asset counting from handheld walkthrough video for fire extinguishers, a safety-relevant fixed asset type with a distinctive appearance. The study has three objectives. The first objective is to determine whether an open-vocabulary detector without fine-tuning detects every fire extinguisher in the videos without false detections. The second objective is to determine whether video tracking converts these detections into a correct count per room and to identify the sources of count errors. The third objective is to compare the processing time and peak GPU memory of the evaluated methods on a single local GPU.

## II. Related Work

### A. Asset Information from Captured Data

Research on capturing existing buildings has mainly targeted geometric models, with assets added in a later step. The scan-to-BIM process consists of data capture, point cloud generation, semantic recognition of building elements, and creation of the BIM model [7]. Within the scan-to-BIM process, small objects such as sockets, signs, and detectors are a separate problem, because laser scans resolve them poorly [TODO verify: stated in [8]]. In [8], geometric digital twins were enriched with small objects by fusing laser scanning with image-based recognition. The study in [6] detected exit signs in panoramic images and projected the detections into a point cloud. A sign on a wall was located within about 4 cm, but signs on ceilings or windows deviated by meters because the bounding box contained background. The Fire-ART dataset of firefighting assets was introduced in [9], together with a reconstruction of the assets from panoramic images that had localization errors of 0.43 m and 0.62 m. In [10], indoor assets were detected in 360° drone imagery through a Gaussian splatting model of the building.

All four studies place assets in a 3D model and report position accuracy. None of the four reports whether the number of assets per room is correct, which is the primary output of an inventory inspection. In addition, the studies rely on laser scanners, panoramic cameras, or drones rather than on video from a handheld camera.

### B. Detection of Building Assets

Detectors fine-tuned on building components outperform detectors used without fine-tuning, but fine-tuning requires labeled data for every asset type. The study in [5] tested open-vocabulary detectors on mechanical, electrical, and plumbing elements on construction sites. Without fine-tuning, precision was at most 0.02, while a fine-tuned detector reached 0.87. Public datasets of building assets exist [9], [11], but their licenses restrict commercial use or do not state it. A fine-tuned closed-set detector such as RF-DETR [12] also recognizes only the asset types in its training data, so each new asset type requires new labels.

Open-vocabulary detectors avoid per-type training because the target class is given as a text prompt. Grounding DINO [13], OWLv2 [14], and YOLO-World [15] detect objects from a text prompt in single images. YOLOE [16] extends real-time detection with text prompts and adds instance segmentation [TODO verify]. SAM 3 [17] segments all instances of a concept given as a short text phrase and tracks the instances through a video [TODO verify]. The results for building assets are mixed: open-vocabulary detectors failed on specialized components [5], but Grounding DINO found all exit signs in the panoramas of [6]. The difference suggests that performance depends on how distinctive an asset type is and how well a short text describes it [TODO verify: whether [5] or [6] state this explanation].

### C. Counting Each Asset Once

A walkthrough video shows the same asset in many consecutive frames, so a per-frame detector alone does not yield a count. Two approaches assign one identity per physical asset. The first approach links detections across frames by tracking. Tracking-by-detection methods such as BoT-SORT [18] associate boxes in consecutive frames by motion and appearance, while SAM 3 propagates its own masks through the video [17] [TODO verify]. The second approach lifts 2D detections into a 3D reconstruction and merges detections at the same position, as in OpenMask3D [19] and Open-YOLO 3D [20]. Lifting into 3D additionally yields asset positions but requires a reconstruction step, which adds processing time and carries reconstruction errors into the positions. Tracking requires no 3D model, but the count depends on whether each identity persists while the asset is visible.

### D. Research Gap

The reviewed studies evaluate asset detection or asset localization, but none evaluates the count per room produced by open-vocabulary detection and tracking on handheld walkthrough video. Detection failure and identity errors in tracking both change the count, and no study separates the two sources of error for building assets. Furthermore, the reviewed building studies do not compare methods on processing time and GPU memory [TODO verify], although both determine whether a method can run on local hardware. The present study addresses the gap for fire extinguishers by measuring detection, tracking, and count errors per room, together with processing time and peak GPU memory, for two open-vocabulary methods.

## III. Methods

### A. Materials

### B. Procedure

### C. Analysis

## IV. Results

## V. Discussion

### A. Results

### B. Limitations

### C. Future Work

## VI. Conclusion

## References

[1] R. Volk, J. Stengel, and F. Schultmann, "Building information modeling (BIM) for existing buildings: Literature review and future needs," *Automation in Construction*, vol. 38, pp. 109-127, 2014, doi: 10.1016/j.autcon.2013.10.023.

[2] N. Montás-Laracuente *et al.*, "A systematic review of artificial intelligence for capturing real-world structures into building information modelling," *Journal of Building Engineering*, vol. 113, Art. no. 114093, 2025, doi: 10.1016/j.jobe.2025.114093.

[3] N. Abreu, A. Pinto, A. Matos, and M. Pires, "Procedural point cloud modelling in scan-to-BIM and scan-vs-BIM applications: A review," *ISPRS International Journal of Geo-Information*, vol. 12, no. 7, Art. no. 260, 2023, doi: 10.3390/ijgi12070260.

[4] *Conditiemeting gebouwde omgeving - Deel 1: Methodiek*, NEN 2767-1+C1:2019, NEN, Delft, The Netherlands, 2019.

[5] A. Abdalwhab, A. Imran, S. Heydarian, I. Iordanova, and D. St-Onge, "Are open-vocabulary models ready for detection of MEP elements on construction sites," in *Proc. 42nd Int. Symp. Autom. Robot. Constr. (ISARC)*, 2025. [Online]. Available: https://www.iaarc.org/publications/fulltext/184_Are_Open-Vocabulary_Models_Ready_for_Detection_of_MEP_Elements_on_Construction_Sites.pdf

[6] S. De Geyter, M. Bassier, H. De Winter, and M. Vergauwen, "Object detection and localisation for BIM enrichment," *Int. Arch. Photogramm. Remote Sens. Spatial Inf. Sci.*, vol. XLVIII-1/W2-2023, 2023, doi: 10.5194/isprs-archives-XLVIII-1-W2-2023-155-2023.

[7] R. Rashdi, J. Martínez-Sánchez, P. Arias, and Z. Qiu, "Scanning technologies to building information modelling: A review," *Infrastructures*, vol. 7, no. 4, Art. no. 49, 2022, doi: 10.3390/infrastructures7040049.

[8] Y. Pan, A. Braun, I. Brilakis, and A. Borrmann, "Enriching geometric digital twins of buildings with small objects by fusing laser scanning and AI-based image recognition," *Autom. Constr.*, vol. 140, Art. no. 104375, 2022, doi: 10.1016/j.autcon.2022.104375.

[9] Y. Wen, Y. Qiao, C. C. Lam, I. Brilakis, S. Lee, and M. O. Wong, "Semantic BIM enrichment for firefighting assets: Fire-ART dataset and panoramic image-based 3D reconstruction," arXiv preprint arXiv:2511.01399, 2025.

[10] M. Tang and A. Zakhor, "Indoor asset detection in large scale 360° drone-captured imagery via 3D Gaussian splatting," in *Proc. IEEE/CVF Conf. Comput. Vis. Pattern Recognit. Workshops (3DMV)*, 2026. [Online]. Available: https://arxiv.org/abs/2604.05316

[11] L. Arzoumanidis, W. Li, and Y. Dehbi, "Domain-adaptive object detection of electrical facilities for enhanced semantic indoor models," *ISPRS Ann. Photogramm. Remote Sens. Spatial Inf. Sci.*, vol. XI-2-2026, 2026, doi: 10.5194/isprs-annals-XI-2-2026-759-2026.

[12] I. Robinson, P. Robicheaux, M. Popov, D. Ramanan, and N. Peri, "RF-DETR: Neural architecture search for real-time detection transformers," in *Proc. Int. Conf. Learn. Represent. (ICLR)*, 2026. [Online]. Available: https://arxiv.org/abs/2511.09554

[13] S. Liu *et al.*, "Grounding DINO: Marrying DINO with grounded pre-training for open-set object detection," arXiv preprint arXiv:2303.05499, 2023.

[14] M. Minderer, A. Gritsenko, and N. Houlsby, "Scaling open-vocabulary object detection," arXiv preprint arXiv:2306.09683, 2023.

[15] T. Cheng, L. Song, Y. Ge, W. Liu, X. Wang, and Y. Shan, "YOLO-World: Real-time open-vocabulary object detection," arXiv preprint arXiv:2401.17270, 2024.

[16] A. Wang, L. Liu, H. Chen, Z. Lin, J. Han, and G. Ding, "YOLOE: Real-time seeing anything," in *Proc. IEEE/CVF Int. Conf. Comput. Vis. (ICCV)*, 2025. [Online]. Available: https://arxiv.org/abs/2503.07465

[17] N. Carion *et al.*, "SAM 3: Segment anything with concepts," arXiv preprint arXiv:2511.16719, 2025.

[18] [TODO verify] N. Aharon, R. Orfaig, and B.-Z. Bobrovsky, "BoT-SORT: Robust associations multi-pedestrian tracking," arXiv preprint arXiv:2206.14651, 2022.

[19] A. Takmaz, E. Fedele, R. W. Sumner, M. Pollefeys, F. Tombari, and F. Engelmann, "OpenMask3D: Open-vocabulary 3D instance segmentation," in *Proc. Adv. Neural Inf. Process. Syst. (NeurIPS)*, 2023. [Online]. Available: https://arxiv.org/abs/2306.13631

[20] M. E. A. Boudjoghra *et al.*, "Open-YOLO 3D: Towards fast and accurate open-vocabulary 3D instance segmentation," in *Proc. Int. Conf. Learn. Represent. (ICLR)*, 2025. [Online]. Available: https://arxiv.org/abs/2406.02548
