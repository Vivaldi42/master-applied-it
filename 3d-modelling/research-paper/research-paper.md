<!-- pandoc research-paper.md -o research-paper.pdf --pdf-engine=xelatex -V geometry:margin=2.5cm -->

**Main research question:** How can visual data collected during building walkthroughs be used to reliably identify and localise building assets to support inventory inspections?
**Subquestions**:
    - SQ1. **Requirements and metrics**: What requirements must a solution meet to support building inventory inspections, and which metrics measure them?
    - SQ2. **Approaches and their limitations**: Which visual sensing, localisation and reconstruction approaches can contribute to meeting these requirements, and what are their limitations?
    - SQ3. **Developing a solution**: How can these approaches be combined into a solution that identifies assets and associates them with reliable spatial locations?
    - SQ4. **Evaluating the solution**: How effectively does the resulting solution meet the requirements under representative building conditions?

Decisions so far:
- Main claim: feasibility of the pipeline (what a local, video-only pipeline achieves and where it fails); devices are a factor.
- OpenSpace and the stakeholder are not named. Requirements are stated as constraints of the maintenance setting.
- Floor outline: described in Methods, reported as a qualitative result (area spread between devices).
- Earlier fire extinguisher experiments (YOLOE vs SAM 3, track-ID counting): 2-3 sentences of design rationale in Methods.
- Research gap: the narrower candidate gap below (no training data, several asset types, consumer devices compared), derived from the reviewed studies together ([6], [9] and others), not from a comparison with one study.
- Role of [9] Fire-ART: one of the main reference papers. The present study builds on it (per-asset precision and recall against ground truth, 360° walkthrough capture, cube-map views) but has its own research objective. No result-by-result comparison with [9].
- Contributions (in this order): (1) a local pipeline from one walkthrough video to asset locations with photos of each found asset, and its measured results on three scenes and three consumer devices (leads title and abstract); (2) an evaluation pipeline (capture protocol, ground truth, per-point labelling, metrics) that can compare other methods later. Results are presented as a baseline.

## Core story (status: v2, awaiting feedback)

1. Problem: asset information for existing buildings is often incomplete, so assets are recorded by hand on site.
2. Gap: per-asset evaluations exist for one class with a professional mobile mapper [6] and for a detector fine-tuned on 360° walkthrough video [9]; neither compares capture devices on the same space. No evaluation covers several asset types without training data and compares consumer capture devices.
3. Approach: a local pipeline from one walkthrough video to asset locations with photos, evaluated per asset (precision and recall per asset, as in [6], [9]) on three scenes and three consumer devices with a reusable evaluation pipeline.
4. Answer: distinctive safety assets are found on all devices; small fixtures such as wall sockets are missed; the 360° camera finds the most assets with the most false detections. The evaluation pipeline can compare other detection and reconstruction methods later.

## Outline (status: v2, awaiting feedback; one bullet = one paragraph and its claim)

Verified 10-12-2026 against the sources: [1] Volk (incomplete, obsolete or fragmented information; costly, mainly manual scan-to-BIM; majority of existing buildings without BIM), [2] Montas (Scan-to-BIM time-consuming, labour-intensive), [3] Abreu (cameras cheap, photogrammetry less accurate than laser scanners), [5], [6], [9], [10] (full text, see notes-gap-check.md), [8] (full text, mediaTUM copy: detecting small elements directly in point clouds "is significantly lower than in images"; sockets, switches, signs), NIST GCR 04-867 (full text), SAM 3, BoT-SORT, OpenMask3D, Open-YOLO 3D (arXiv abstracts), SpatialLM licences (Hugging Face model tags), own results (results/manual-scores.csv). Items marked UNVERIFIED are not yet backed by a source.

Title: main finding + approach; after Results are fixed.
Abstract (~250 words, written last): context, gap, approach, evaluation, main results, conclusion.

I. Introduction
- P1 Context: maintenance needs reliable asset information; for existing buildings it is incomplete or outdated [1].
- P2 Problem: collecting it on site is manual and costly (inventory inspection, NEN 2767 [4]). Source for cost: NIST GCR 04-867 [new ref]: inadequate interoperability cost the US capital facilities industry $15.8 billion in 2002, two-thirds borne by owners and operators, mostly in operation and maintenance; lack of reliable as-built information "leads to a significant amount of resurveying" (Executive Summary, ES-5/ES-6). No number for the inspection effort ("days to weeks" came from the stakeholder; dropped). Claim: on-site collection is time-consuming and costly [1], [NIST]. NEN 2767 cited only for its existence (not read).
- P3 Existing capture is costly (scan-to-BIM, laser) [1]-[3]; cameras are cheap [3] -> walkthrough video from consumer devices is a low-cost input.
- P4 Recent pretrained models (open-vocabulary detection, SfM, monocular depth) make a video-to-inventory pipeline possible without training data; whether they give a reliable inventory is open (mixed evidence, Section II).
- P5 One sentence pointing to the gap ("Section II shows that ..."; the gap itself is argued only in II-E), then objectives (SQ1-SQ4, declarative, not as questions) and contributions: (1) a local pipeline from one walkthrough video to asset locations with photos, with its measured results on three scenes and three consumer devices (baseline); (2) an evaluation pipeline that can compare other methods later.

II. Related Work (SQ2)
- A Asset information from captured data: assets added to 3D models from laser scans [8], a professional mobile mapper with panoramas [6], handheld 360° video [9], and drone 360° video [10]. [6] and [9] evaluate per physical asset (precision, recall) and report position errors of about 0.04 m [6] and 0.43-0.62 m [9]. No study compares capture devices on the same space ([9] used an Insta360 X3 and an X4, each in a different building).
- B Detection of building assets: fine-tuning needs labels per type ([9] fine-tunes YOLOv8 on its own dataset); open-vocabulary detection avoids it, with mixed results: precision at most 0.02 on MEP elements [5], all 16 exit signs found per instance [6].
- C Identifying each asset once and localising it: tracking vs lifting detections into 3D with SfM poses; [9] counts by clustering the labelled point cloud.
- D Floor layout from video: learned layout models (e.g. SpatialLM 1.1 weights, CC BY-NC 4.0) vs depth fusion with a Manhattan outline.
- E Research gap: per-asset evaluations exist for one class with open-vocabulary detection and a professional mobile mapper [6], and for a fine-tuned detector on 360° walkthrough video [9]; neither compares devices. Not evaluated: several asset types without training data, on local hardware, and the effect of the consumer capture device (smartphone, smart glasses, 360° camera) on the same walk.

III. Methods (verified against code, runs and results on 10-12-2026)
- A Requirements and metrics (SQ1): scope: asset types, their number, and approximate relative positions. Design choices: video as the only input [1], commercially licensed models, local processing. Requirements and metrics:
  - Asset types and count per scene: precision and recall after labelling every detected point.
  - Local processing and commercial licences: met by design.
  - Handheld or wearable video: three consumer devices, same route.
  - Processing time per video.
- B Pipeline (SQ3): Fig. 1; one command, six steps:

![Fig. 1. Pipeline from one walkthrough video to the abstract model (steps 1-6) and the evaluation pipeline (dashed).](figures/pipeline.png)

  - Frames: 10 fps (360°: 5 fps, 12 perspective views per frame).
  - Camera poses: COLMAP (360°: global mapper).
  - Detection: SAM 3, asset type name as text prompt.
  - Asset location: point closest to the rays through the box centres of a track; nearby points of one type merged.
  - Floor outline: MoGe-2 depth fused with the camera poses, rectilinear outline.
  - Viewer: browser page with outline, asset points, photos, counts.
- C Evaluation design (SQ4): 3 scenes x 3 devices; 7 asset types (ceiling light not scored); hand-counted ground truth of 59 assets; every detected point labelled correct, duplicate or false positive; measures: precision, recall, pose coverage, outline area, processing time.

IV. Results (detail fixed later)
- A Asset detection per device (precision, recall).
- B Asset detection per asset type.
- C Camera poses and floor outline.
- D Processing time.
- (E Requirements met / partly / not met: here or in Discussion; open.)

V. Discussion
- A Interpretation: answer to the main question; which assets the approach finds reliably and why; device trade-off; main error sources (false positives, duplicates of large objects, small fixtures, outline). Related findings: safety assets found reliably, as exit signs in [6]; wall sockets missed, [6] found only 70 % of power outlets visible in its data (hidden by furniture); merging errors of nearby or large objects, [9] lost extinguisher recall when two adjacent extinguishers were clustered into one.
- B Limitations: sample size, one annotator, position accuracy not measured, single run per video.
- C Future work: derived from the error sources.

VI. Conclusion: answer to the main question in one paragraph; no new information, no references.

Open questions:
- Q1. Requirements: Methods A (as above) or end of Introduction?
- Q2. Requirements check (met / not met): Results or Discussion?
- Q3. Anything missing or in the wrong place?

Data issues found (to resolve before writing Results):
- S25 resolution: data/scenes.csv says 3840x2160; capture instructions say 1080p. Pipeline scales to <=1920 px.
- Count-based pooled precision from current results/scenes-scores.csv: S25 0.82, glasses 0.72, Insta360 0.32 (0.79 in the activity log used the older ground truth with 58 assets).
- 12 views (downward added): wall sockets scene001 5 -> 5, scene002 2 -> 6 (GT 8), scene003 6 -> 7 (GT 0); not hand-labelled, so "did not help" holds only for scene001.
