# Gap check: evidence for Related Work and Discussion

Summarised in the outline of research-paper.md. Sources read 10-12-2026 (full text unless stated).

| Ref | Capture | Detector | Unit of evaluation | Detection result | Position accuracy | Processing | Devices compared |
|---|---|---|---|---|---|---|---|
| [5] Abdalwhab 2025 | Ground robot, 4 Intel RealSense D435i, frames at 10 Hz (Sec. "Robotic Platform", "Dataset") | YOLO11 Nano fine-tuned vs GSAM2, GDINO, DETIC without fine-tuning | Per image box, IoU 0.5, test split | Precision YOLO11 0.87; open-vocabulary 0.018, 0.02, 0.015 (Results, Table 2) | Not reported | YOLO11 Nano on Jetson Orin Nano, 23.36 fps; open-vocabulary time not reported | No |
| [6] De Geyter 2023 | NavVis VLX mobile mapper: point cloud + 135 panoramas, 30 min, 950 m², 4 floors (Sec. 4) | Grounding DINO, prompt "green exit sign with white arrow", no training | Per tile (Table 2) AND per physical instance (Table 3); one class: 16 exit signs | Per instance at threshold 0.7: recall 100 %, precision 48.48 %; at 0.8: 93.75 % / 83.33 % (Table 3). False positives "currently manually removed" (Sec. 7) | About 0.04 m with clear background; ceiling/window signs worse (Sec. 6) | Not reported | No |
| [9] Wen 2025 (Fire-ART) | Handheld Insta360 X3 and X4, 360° walkthrough video 4 min 16 s and 4 min 36 s, 1.6-1.75 m height (Sec. 4.2, Table 4) | YOLOv8-seg fine-tuned on Fire-ART (15 classes); Metashape reconstruction; point cloud clustering for counts (Sec. 3, 4.2) | Per physical instance against measured ground truth, 124 assets in case 2 (Sec. 4.1, 4.3, Eq. 4-7) | Precision 82 % / 94 %, recall 67 % / 84 % (Sec. 1, 4.3) | Mean 0.620 m / 0.428 m (Sec. 4.3) | Training on RTX 4070 Ti; processing time not reported | No: X3 and X4 in different buildings |
| [10] Tang 2026 | Insta360 ONE RS on a DJI Mavic Air 2 drone, 360° video at 3 fps (Sec. 4.1, 4.2) | OWLv2 (ensemble of self-trained and fine-tuned checkpoints) + SAM + 3D Gaussian splatting | Per 2D mask and per rendered 2D box; no per-instance 3D scores (Sec. 4.3) | Mask association F1 83.33 / 69.69; detection mAP 41.78 / 41.62 (Tables 3, 5) | Not reported numerically | One TITAN RTX 24 GB; mask association 10 min / 1 h 33 min (Table 3) | No |
| [8] Pan 2022 | Not read: publisher page paywalled (403), no open copy found | | | | | | |

What the check changes:
- Wrong in the current text: "none of the four reports how many assets were found". [6] reports per-instance recall and
  precision (one class), and [9] reports per-instance precision and recall from handheld 360° walkthrough video.
- [9] is a main reference paper: handheld 360° walk, per-asset evaluation, 0.4-0.6 m position error. Its evaluation
  method is a basis for the present evaluation pipeline.
- What the reviewed studies together leave open (each checked above):
  (a) no training on consumer walkthrough video with several asset types: [9] fine-tunes its detector;
      [6] uses open-vocabulary detection without training, but for one class and with a professional mobile mapper;
  (b) three consumer devices compared on the same walk (no study above compares devices);
  (c) processing time reported (not reported in [6], [9]);
  (d) asset types beyond firefighting (doors, switches, sockets, cameras).
  Not a difference: per-asset precision/recall itself, use of 360° walkthrough video.
- Supports our Discussion: [6] found only 70 % of power outlets visible in the captured data, "hidden by furniture or
  electronic devices" (Sec. 4.1). [9] reports fire extinguisher recall of 50 % because two adjacent extinguishers were
  merged by clustering (Sec. 4.3.1), the same merge problem as our duplicates/merging.
- Open: [8] Pan 2022 still unread (claim "laser scans resolve small objects poorly" remains unverified).
- Not checked: [9] licences (YOLOv8 is AGPL-3.0; Metashape is paid software) - verify before using as a difference.

Candidate gap (for feedback): per-asset evaluations exist for open-vocabulary detection of one class with a
professional mobile mapper [6] and for a fine-tuned detector on handheld 360° walkthrough video [9], each with a
single capture device. It is unknown how a pipeline
without training data (open-vocabulary prompts), running locally, performs on several asset types, and how the
choice of consumer capture device (smartphone, smart glasses, 360° camera) changes the result.

## Added 10-12-2026

- [8] Pan 2022, full text read (open copy https://mediatum.ub.tum.de/doc/1660656/1660656.pdf): "the performance of
  detecting small-scale elements directly in point clouds is significantly lower than in images" (Introduction,
  contribution a). Input: laser-scanned point clouds and photogrammetry.
- NIST GCR 04-867 (Gallaher et al., 2004), https://nvlpubs.nist.gov/nistpubs/gcr/2004/NIST.GCR.04-867.pdf:
  "$15.8 billion in annual interoperability costs were quantified for the capital facilities industry in 2002. Of
  these costs, two-thirds are borne by owners and operators" (Executive Summary); "the lack of reliable as-built and
  maintained information leads to a significant amount of resurveying" (Executive Summary, footnote on decommissioning).
