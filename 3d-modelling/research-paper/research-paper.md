<!-- pandoc problem-analysis.md -o problem-analysis.pdf --pdf-engine=xelatex -V geometry:margin=2.5cm -->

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
