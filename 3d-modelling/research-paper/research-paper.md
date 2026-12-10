<!-- pandoc research-paper.md -o research-paper.pdf --pdf-engine=xelatex -V geometry:margin=2.5cm -->

Process: (1) logic flow -> (2) outline per section -> (3) text per section. Feedback after each step.
Reference material: draft-full-v1.md (full text written before the flow was agreed; reuse sentences and tables from it if needed).

Research questions (guide the paper; not stated literally, embedded as objectives at the end of Section I):
- Main: How can visual data collected during building walkthroughs be used to reliably identify and localise
  building assets to support inventory inspections?
- SQ1 Requirements and metrics: what requirements must a solution meet, and which metrics measure them?
- SQ2 Approaches and limitations: which visual sensing, localisation and reconstruction approaches can contribute,
  and what are their limitations?
- SQ3 Developing a solution: how can these approaches be combined into a solution that identifies assets and
  associates them with reliable spatial locations?
- SQ4 Evaluating the solution: how effectively does the solution meet the requirements under representative
  building conditions?

Decisions so far:
- Main claim: feasibility of the pipeline (what a local, video-only pipeline achieves and where it fails); devices are a factor.
- OpenSpace and the stakeholder are not named. Requirements are stated as constraints of the maintenance setting.
- Floor outline: described in Methods, reported as a qualitative result (area spread between devices).
- Earlier fire extinguisher experiments (YOLOE vs SAM 3, track-ID counting): 2-3 sentences of design rationale in Methods.
- Research gap: the narrower candidate gap below (no training data, several asset types, consumer devices compared),
  stated relative to Fire-ART [9] as the closest study; [9] is the main reference point in Related Work and Discussion.
- Role of [9]: a methodological basis (per-asset precision/recall against ground truth, 360° walkthrough capture,
  cube-map views), not a competitor. No result-by-result comparison aimed at showing better numbers.
- Contributions (in this order): (1) a local pipeline from one walkthrough video to asset points with photos, and
  its measured results on three scenes and three consumer devices (leads title and abstract); (2) an evaluation
  pipeline (capture protocol, ground truth, per-point labelling, metrics) that can compare other methods later.
  Results are presented as a baseline.

## Core story (status: v2, awaiting feedback)

1. Problem: asset information for existing buildings is often incomplete, so assets are recorded by hand on site.
2. Gap: per-asset evaluations exist for one class with a professional mobile mapper [6] and for a detector
   fine-tuned on 360° walkthrough video [9], each with one device. No evaluation covers several asset types without
   training data and compares consumer capture devices.
3. Approach: a local pipeline from one walkthrough video to asset points with photos, evaluated per asset (metrics
   as in [9]) on three scenes and three consumer devices with a reusable evaluation pipeline.
4. Answer: distinctive safety assets are found on all devices; small fixtures such as wall sockets are missed; the
   360° camera finds the most assets with the most false detections. The evaluation pipeline can compare other
   detection and reconstruction methods later.

## Gap check: closest studies (read 10-12-2026; full text unless stated)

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
- [9] is the closest study: same capture idea (handheld 360° walk), per-asset evaluation, 0.4-0.6 m position error.
  The gap must be stated relative to [9].
- Differences from [9] that the present study can claim (each checked above):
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

## Outline (status: v2, awaiting feedback; one bullet = one paragraph and its claim)

Title: main finding + approach; after Results are fixed.
Abstract (~250 words, written last): context, gap, approach, evaluation, main results, conclusion.

I. Introduction
- P1 Context: maintenance needs reliable asset information; for existing buildings it is incomplete or outdated [1].
- P2 Problem: collecting it on site is manual and costly (inventory inspection, NEN 2767 [4]).
- P3 Existing capture is costly (scan-to-BIM, laser) [1]-[3]; an inventory needs type, count, and approximate
  position more than geometric accuracy -> walkthrough video from consumer devices is a low-cost input.
- P4 Recent pretrained models (open-vocabulary detection, SfM, monocular depth) make a video-to-inventory pipeline
  possible without training data; whether they give a reliable inventory is open (mixed evidence, Section II).
- P5 Constraints of the setting that any solution must meet: local processing, commercial licences, video only. (SQ1)
- P6 Objectives (SQ1-SQ4, declarative, not as questions) and contributions: (a) requirements and metrics for
  video-based asset inventory, (b) a local pipeline from one walkthrough video to an abstract model with asset
  points and photos, (c) an evaluation on three scenes with three consumer devices.

II. Related Work (SQ2)
- A Asset information from captured data: assets added to 3D models from laser scans, panoramas, drones;
  evaluated by position accuracy, not by completeness of the inventory.
- B Detection of building assets: fine-tuning needs labels per type; open-vocabulary detection avoids it,
  with mixed results on building assets.
- C Identifying each asset once and localising it: tracking vs lifting detections into 3D with SfM poses.
- D Floor layout from video: learned layout models (mostly non-commercial) vs depth fusion with a Manhattan outline.
- E Research gap: no evaluated local, commercially licensed pipeline from one consumer walkthrough video to an
  asset inventory with positions, assessed by assets found and false detections, across capture devices.

III. Methods
- A Requirements and metrics (SQ1): table of requirements (input, output, local, licence, devices, time) and the
  metric for each.
- B Pipeline (SQ3): overview figure; steps frames -> camera poses -> detection -> asset points -> floor outline ->
  viewer; for each step the method and why (e.g. rays through box centres, merge in 3D, global mapper for 360°).
- C Evaluation design (SQ4): scenes, devices, capture protocol, asset types, ground truth; labelling of every
  point (correct, duplicate, false positive); precision, recall, pose coverage, outline area, processing time.

IV. Results (detail fixed later)
- A Asset detection per device (precision, recall).
- B Asset detection per asset type.
- C Camera poses and floor outline.
- D Processing time.
- (E Requirements met / partly / not met: here or in Discussion; open.)

V. Discussion
- A Interpretation: answer to the main question; which assets the approach finds reliably and why; device trade-off;
  main error sources (false positives, duplicates of large objects, small fixtures, outline); comparison with [5], [6].
- B Limitations: sample size, one annotator, position accuracy not measured, single run per video.
- C Future work: derived from the error sources.

VI. Conclusion: answer to the main question in one paragraph; no new information, no references.

Open questions:
- Q1. Requirements: Methods A (as above) or end of Introduction?
- Q2. Requirements check (met / not met): Results or Discussion?
- Q3. Anything missing or in the wrong place?

Data issues found (to resolve before writing Results):
- S25 resolution: data/scenes.csv says 3840x2160; capture instructions say 1080p. Pipeline scales to <=1920 px.
- Count-based pooled precision from current results/scenes-scores.csv: S25 0.82, glasses 0.72, Insta360 0.32
  (0.79 in the activity log used the older ground truth with 58 assets).
- 12 views (downward added): wall sockets scene001 5 -> 5, scene002 2 -> 6 (GT 8), scene003 6 -> 7 (GT 0);
  not hand-labelled, so "did not help" holds only for scene001.
