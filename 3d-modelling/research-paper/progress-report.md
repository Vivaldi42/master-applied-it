# Progress Report: Finding Building Assets From Consumer Video

Outline. Each section lists its main points, the learning outcomes it shows and its evidence (E-numbers, see Section 8).

## 0. Learning Outcome Overview

- Table: learning outcome (layer, activity, level) x report section x evidence.
- Layers: Software (level 4), Hardware Interfacing (level 3), Professional Skills.
- Activities: analysis, advise, design, realization, manage and control.
- Analysis and advise are already shown in E1 to E3; this report adds design, realization and manage and control.
- One sentence on the method framework: the ICT research methods (library, field, lab, showroom, workshop) label each step in Section 5.

## 1. Context and Challenges

Heijmans maintains large buildings and needs a reliable list of the assets in each building before a maintenance contract starts. The list handed over by the previous maintainer is often incomplete or outdated, so an inspector records every asset by hand, which takes days to weeks per building (E2). This project investigates whether a walkthrough video recorded with a consumer device can reduce this effort (E1). The main challenges are:

1. The project has no labeled training data for the asset types.
2. Building data must stay on the premises.
3. Heijmans must be able to use the result commercially.
4. A video is the only input; no floor plan is used.
5. The video can come from different consumer devices.

- Learning outcomes: Software analysis (L4).
- Evidence: E1, E2.

## 2. Problem Analysis

The problem analysis is based on interviews with stakeholders from Heijmans and was approved by them (E2). Its main findings are:

1. **Process.** After the contract handover, an inspector walks through the building, records every asset with its condition according to the official Dutch standard NEN 2767 and compares the result with the handed-over list.
2. **Problems.** The handed-over records are incomplete or outdated, because changes in a building are often not recorded. The inspection is repetitive and labor-intensive and requires several people.
3. **Current mitigation.** Heijmans combines existing data sources and explores augmented reality, but both need a BIM model, which most maintained buildings do not have.
4. **Capture.** The stakeholders chose AI wearables, such as smart glasses, worn by a person who walks through the building.
5. **Data security.** Data is processed as locally as possible, preferably on Heijmans' own servers, because secret projects do not allow third-party applications.

- Learning outcomes: Software analysis (L4), Hardware Interfacing analysis (L3).
- Evidence: E2.

## 3. Research Questions and Scope

The main research question is:

*How can visual data collected during building walkthroughs be used to reliably identify and localise building assets to support inventory inspections?*

It is divided into four sub-questions:

1. **SQ1. Requirements and metrics.** What requirements must a solution meet to support building inventory inspections, and which metrics measure them?
2. **SQ2. Approaches and their limitations.** Which visual sensing, localisation and reconstruction approaches can contribute to meeting these requirements, and what are their limitations?
3. **SQ3. Developing a solution.** How can these approaches be combined into a solution that identifies assets and associates them with reliable spatial locations?
4. **SQ4. Evaluating the solution.** How effectively does the resulting solution meet the requirements under representative building conditions?

The research questions stayed the same during the project, but the scope changed after experiment results and feedback (TABLE 1).

TABLE 1. Scope changes

| Date | Scope | Reason |
|---|---|---|
| Sep 2026 | 3D model of one room with recognized assets | Project plan |
| 19-11-2026 | Asset counts per room from video, without a 3D model | The first 3D reconstruction took more than 2 h; asset counts were the main need. |
| 28-11-2026 | Fire extinguishers only | Doors and windows gave many count errors; the fire extinguisher is a key asset in the problem analysis. |
| 03-12-2026 | Count and localise fire extinguishers in a 3D model | Stakeholder feedback asked for a 3D model; positions can resolve duplicate counts. |
| 05-12-2026 | Abstract model of a whole floor: outline and one point with a photo per asset | Stakeholder feedback after the demo of the 3D viewer |
| 07-12-2026 | Same walk recorded with three devices | The stakeholders use the 360° camera and the smart glasses; a comparable product uses 360° video. |
| 10-12-2026 | Evaluation pipeline with seven asset types in three scenes | Results must be comparable with other studies. |

- Learning outcomes: manage and control.
- Evidence: E1, E5.

## 4. Conclusions

1. **SQ1.** The solution outputs an asset list with count, position and photo per asset, from one video, processed on premises with commercially licensed software. It is measured with precision, recall, F1-score and processing time.
2. **SQ2.** Suitable approaches are photogrammetry, visual SLAM, feed-forward reconstruction and Gaussian splatting for the geometry, and open-vocabulary detection, video segmentation and fine-tuned detectors for the assets (E3). Their main limitations are the unknown scale of a single camera, the need for training data of fine-tuned detectors and licenses that exclude commercial use.
3. **SQ3.** A pipeline of SAM 3 and COLMAP turns one video from any of three consumer devices into a point and a photo per asset.
4. **SQ4.** Distinctive safety assets were found with every device; small assets were mostly missed. The device shifts the balance between precision and recall.

**Main question.** Consumer walkthrough video identifies distinctive assets without training data, but not yet reliably for small assets, and the localization is not yet evaluated.

- Evidence: E3, E6.

## 5. Process

Structure per sub-question: method (ICT research method), what was done, decision with criteria, feedback that changed it, result. Results in short; details in the paper.

### 5.1 SQ1: Requirements and Metrics

- Requirements set with the company: field.
- Requirements as in the paper (Section 2.1):
  - output: asset list with count and approximate position per type, plus a photo per asset;
  - input: one walkthrough video of a floor, no floor plan;
  - processing on a local workstation;
  - models and code licensed for commercial use;
  - handheld and wearable capture, tested with three consumer devices.
- Metrics as in the paper (Section 2.2.3):
  - detection quality: precision, recall and F1 per asset type, as in related work;
  - cost: processing time and peak GPU memory;
  - pose coverage.
- Learning outcomes: Software analysis (L4).
- Evidence: E6.

### 5.2 SQ2: Approaches and Their Limitations

- Background research: library.
- Brief overview of algorithm families: photogrammetry and SfM, Gaussian splatting, feed-forward reconstruction, closed-set and open-vocabulary detection, semantic 3D mapping.
- Criteria-based selection: commercial licence, on-premises, video-only input, no training data, run time.
- Table: candidate x criteria x selected or excluded (e.g., SAM 3, YOLOE, COLMAP, GLOMAP, MoGe-2, SpatialLM, MASt3R).
- Learning outcomes: Software analysis and advise (L4).
- Evidence: E3.

### 5.3 SQ3: Developing a Solution

Iterations in time order; each with its trigger, design choice and result. Choices followed from experiments: what worked was kept, what did not was dropped.

1. Detection only (earlier iteration, not in the paper): SAM 3 counts, YOLOE comparison, focus on fire extinguishers. Lab.
2. Count and localise (earlier iteration, not in the paper): COLMAP poses, asset points, Gaussian splat viewer, stakeholder demo. Lab, showroom.
3. Abstract floor model (final pipeline, in the paper): one walk, floor outline, one point and photo per asset. Lab, workshop.

- Hardware interfacing:
  - device selection and capture protocol (S25, Ray-Ban Meta, Insta360 X6);
  - data transfer through vendor apps, 4K vs 1080p, equirectangular to 12 perspective views, global SfM for 360°;
  - GPU memory limits and fixes (one process per type, frames in RAM, one type per GPU).
- Argue why this is hardware interfacing: sensor choice, sensor setup, data acquisition, device-specific data formats, compute constraints.
- Learning outcomes: Software design and realization (L4), Hardware Interfacing design and realization (L3).
- Evidence: E4, E6 (pipeline figure).

### 5.4 SQ4: Evaluating the Solution

- Evaluation pipeline: capture protocol, hand-counted ground truth, labelling of every detected point, metrics. Lab.
- Three scenes x three devices, 59 assets of seven types.
- Key results: per device (precision vs recall), per asset type (safety assets found, wall sockets missed), pose coverage, processing time, GPU memory.
- Learning outcomes: Software realization (L4), Hardware Interfacing analysis (L3).
- Evidence: E6.

### 5.5 Managing the Project

- Planning in sprints vs actual course; scope changes and their triggers.
- Decision log, activity log, experiment numbering, run folders never overwritten (kept in the project, not in the portfolio).
- Feedback cycles: teachers, Feedpulse, stakeholder demo; what changed after each.
- Data management: raw data on SSD and external disk with a manifest, GDPR, on-premises processing.
- Learning outcomes: manage and control.
- Evidence: E1, E5.

## 6. Retrospective

### 6.1 Self-Reflection

- Structured by the professional skills: personal leadership, investigative problem solving, targeted interaction, future-oriented organization.
- Learning outcomes: Professional Skills.
- Evidence: E5.

### 6.2 Project Evaluation

- What worked, what did not, with reasons (e.g., scope changes, out-of-memory crashes, small dataset).
- Evidence: E6.

## 7. Advise

- Next steps for Heijmans after the project, not open tasks.
- Which device for which inspection goal (precision vs recall).
- Larger dataset, targeted tests for wall sockets and duplicates, comparison with a fine-tuned detector on the same evaluation pipeline.
- Learning outcomes: Software advise (L4), Hardware Interfacing advise (L3).
- Evidence: E6.

## 8. Evidence

| ID | Document | Location |
|---|---|---|
| E1 | Project plan | `project_plan.md` |
| E2 | Problem analysis | `research-mind-map/problem-analysis.md` |
| E3 | Background research document | `research-mind-map/background-research-document.md` |
| E4 | Architecture | `architecture/architecture.md`, `architecture/abstract-model-floor.md` |
| E5 | Feedpulse feedback | `feedpulse-feedback.md` |
| E6 | Research paper | `research-paper/research-paper.pdf` |

---

## Notes

Overall description of the methodology of the research process

https://www.hbo-i.nl/wp-content/uploads/2024/05/24040_HBOi_Domeinbeschrijving_ENG.pdf

Learing outcomes: analysis -> design -> realization. Every transition between them is advice. The entire process of being in control of the project is manage and control.

ICT Research methods:

It is mostly about the process itself. Contents:
1) context and challenges being addressed
2) problem analysis
3) research questions
4) conclusions
5) process: the biggest part of the document; based on the research questions; more concise than in the paper, i.e., methods (supported by background research and teachers' feedback) and results. Contributions to the learning outcomes.

- Retrospective: self-reflection (for yourself and your development), evaluation (on the project)

- Advise: further steps after the end of the project; not the tasks did not do in your TODO list

---

- Add the usage of criteria-based decision making.
- Explain the different families of algorithms as a brief overview.
