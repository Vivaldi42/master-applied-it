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

The research questions stayed the same during the project, but the scope changed after experiment results and feedback (TABLE I).

TABLE I. Scope changes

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
2. **SQ2.** Suitable approaches are photogrammetry, visual SLAM, feed-forward reconstruction and Gaussian splatting for the geometry, and open-vocabulary detection, video segmentation and fine-tuned detectors for the assets (E3). Their main limitations are the unknown scale of a single camera, the need for training data of fine-tuned detectors and licenses that exclude commercial use. Based on local processing, commercial license and expected quality, COLMAP and SAM 3 were recommended as the first methods to test.
3. **SQ3.** A pipeline of SAM 3 and COLMAP turns one video from any of three consumer devices into a point and a photo per asset.
4. **SQ4.** Distinctive safety assets were found with every device; small assets were mostly missed. The device shifts the balance between precision and recall.

**Main question.** Consumer walkthrough video identifies distinctive assets without training data, but not yet reliably for small assets, and the localization is not yet evaluated.

- Evidence: E3, E6.

## 5. Process

The research followed the sub-questions in order: analysis (SQ1, SQ2), design and realization in iterations (SQ3) and evaluation (SQ4). Every transition between these steps was advice: the method selection after the analysis, the next design choice after each iteration and the recommendations after the evaluation (Section 7). Each step used methods of the ICT research methods framework [1]. Feedback from teachers and stakeholders was collected after each step and steered the next one (E5). The tables below name the method and strategy of each step, the feedback that shaped it and the learning outcome it shows.

### 5.1 SQ1: Requirements and Metrics

The requirements were set with the stakeholders, and the metrics were chosen from literature and revised when the results had to be compared with other studies.

| Step | Method (strategy) | Steered by | Learning outcome |
|---|---|---|---|
| Stakeholder interviews on the inspection process | Interview (Field) | Intro meetings: gain more detailed context about the problem | Software analysis (L4) |
| Problem analysis, approved by the stakeholders | Problem analysis (Field) | | Software analysis (L4) |
| Requirements ranked by value for the client | Requirements prioritization (Workshop) | Rank the functions by their added value for the client | Software analysis (L4) |
| Metrics justified from literature | Literature study (Library) | Justify the chosen metrics with a literature study | Software analysis (L4) |
| Metrics aligned with related work | Peer review (Showroom) | Paper draft review: use standard metrics so results can be compared | Software analysis (L4) |

- Evidence: E1, E2, E3, E5, E6.

### 5.2 SQ2: Approaches and Their Limitations

A long list of methods was reduced to a short list with criteria-based decision making. The outcome was advice on which methods to test first.

| Step | Method (strategy) | Steered by | Learning outcome |
|---|---|---|---|
| Overview of method families per pipeline stage | Literature study (Library) | Explain the families of algorithms as a brief overview | Software analysis (L4) |
| Interviews on 3D reconstruction of physical spaces | Expert interview (Library) | Explore how others solve the problem | Software analysis (L4) |
| Review of reconstruction software and capture devices | Available product analysis (Library) | Compare the input devices | Hardware Interfacing analysis (L3) |
| Criteria, scores from -- to ++, long list reduced to five methods per stage | Multi-criteria decision making (Workshop) | Midterm review: use criteria-based decision making | Software advise (L4) |
| Ranked methods and design of the first experiment | Advice | | Software advise (L4), Hardware Interfacing advise (L3) |

- Evidence: E3, E5.

### 5.3 SQ3: Developing a Solution

The solution was built as an end-to-end prototype and refined in iterations. Each iteration was tested, its errors were analysed and the next design choice followed from what did and did not work. Demos to the stakeholders changed the scope twice (Section 3).

| Iteration | Question | Methods (strategy) | Steered by | Learning outcome |
|---|---|---|---|---|
| 1. Detection only | Can a detector count assets from video alone? | Prototyping (Workshop), root cause analysis (Workshop) | Midterm review: build a limited end-to-end pipeline; compare SAM 3 with YOLO | Software design, realization and advise (L4) |
| 2. Count and localise | Do 3D positions remove duplicate counts? | Prototyping (Workshop), pitch (Showroom) | Stakeholder feedback: show assets in a 3D model | Software design, realization and advise (L4) |
| 3. Abstract floor model | Can one walk give an overview of a whole floor? | IT architecture sketching (Workshop), prototyping (Workshop), product review (Showroom) | Stakeholder feedback after the 3D demo: whole floor, simple model | Software design, realization and advise (L4), Hardware Interfacing design and realization (L3) |

Hardware interfacing is part of every iteration. The pipeline acquires sensor data from three consumer devices, handles each device's video format and runs within the memory limits of the GPUs. These limits were found with non-functional tests (Lab) and shaped the design (Hardware Interfacing design and realization, L3).

- Evidence: E4, E5, E6.

### 5.4 SQ4: Evaluating the Solution

The evaluation method was defined before the methods were compared, so that every device and every future method is tested in the same way.

| Step | Method (strategy) | Steered by | Learning outcome |
|---|---|---|---|
| Capture protocol, ground truth and metrics defined in advance | IT architecture sketching (Workshop) | Midterm review: establish a reproducible evaluation method | Software design (L4) |
| Same route recorded with three devices | System test (Lab) | Compare the input devices with the evaluation pipeline | Hardware Interfacing realization (L3) |
| Every detection labelled and scored | Model evaluation (Lab) | | Software realization (L4) |
| Results compared with related work | Benchmark test (Showroom) | Paper draft review: results must be comparable with other approaches | Software analysis (L4) |
| Paper reviewed by teachers | Peer review (Showroom) | | Software advise (L4) |

- Evidence: E5, E6.

### 5.5 Managing the Project

The project was controlled with planning, logs and regular feedback.

1. **Planning.** Sprints from the project plan; the scope was adjusted when results or feedback required it (Section 3).
2. **Traceability.** A decision log, an activity log and numbered experiments whose run folders are never overwritten (kept in the project, not in the portfolio).
3. **Feedback cycles.** Teacher meetings, portfolio reviews, presentations and stakeholder demos; each led to a documented change (E5).
4. **Data management.** Raw data outside version control with a second copy; processing on premises.

- Learning outcomes: manage and control.
- Evidence: E1, E5.

## 6. Retrospective

### 6.1 Self-Reflection

TABLE VI reflects on my development, structured by the four professional skills.

TABLE VI. Self-reflection per professional skill

| Professional skill | What happened | Lesson |
|---|---|---|
| Investigative problem solving | When an approach failed, I analysed the errors and changed the approach instead of tuning it further. | Test the riskiest assumption first with the simplest prototype. |
| Targeted interaction | Demos to the stakeholders gave clearer direction than documents; teacher feedback reshaped the paper and the metrics. | Show a working result early instead of a plan only. |
| Personal leadership | I learned 3D reconstruction and open-vocabulary detection from scratch, mainly by experimenting. Detailed documentation sometimes took more time than its content needed. | Keep documentation in proportion to the decision it supports. |
| Future-oriented organization | Licenses, data security and on-premises processing were checked from the start, so the result can be used commercially. | Plan the evaluation data early; record it before the final iteration. |

- Learning outcomes: Professional Skills.
- Evidence: E5.

### 6.2 Project Evaluation

1. **What worked.** An end-to-end prototype early in the project, refined in short iterations, gave results that steered both the design and the scope. Stakeholder demos aligned the output with what Heijmans needs. The evaluation pipeline is reusable for other methods and devices.
2. **What could be improved.** The scope changed several times (Section 3), so the evaluation data was recorded only at the end. As a result, the dataset is small and the localization is not evaluated properly. Out-of-memory crashes of the GPU stopped some detections, which lowered part of the results. The project plan was not updated after the scope changes.

- Evidence: E1, E6.

## 7. Evidence

| ID | Document | Location |
|---|---|---|
| E1 | Project plan | `project_plan.md` |
| E2 | Problem analysis | `research-mind-map/problem-analysis.md` |
| E3 | Background research document | `research-mind-map/background-research-document.md` |
| E4 | Architecture | `architecture/architecture.md`, `architecture/abstract-model-floor.md` |
| E5 | Feedpulse feedback | `feedpulse-feedback.md` |
| E6 | Research paper | `research-paper/research-paper.pdf` |

## References

[1] HBO-i, "ICT research methods." [Online]. Available: https://ictresearchmethods.nl/
