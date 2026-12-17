# Feedpulse Feedback

## Intro meeting with Tom - 08.09.2026
Heijmans project: creating a 3D model of indoor space used for building maintenance applying robotics algorithms and VR glasses.
- The main research question could be: How recent developments in world models and robotics algorithms can be used to optimize construction and building maintenance?
- Gain more detailed context about the problem.
- Major steps:
    - Justification: Justify the design choices (which algorithms).
    - Related work: Do detailed literature study. How do others solve the problem? How is the problem solved now?
    - Validation: 
        - How can those algorithms be applied to construction/building environments? How to measure the acceptance criteria/benchmarks to validate the conclusions? 
        - Compare the performance of different algorithms. 
    - Generalization: 
        - Does the project provide new knowledge how to address similar problems in architecture/construction/building maintenance?
    - Generalization happens when justification and validation are present.
- Measure user quality with user tests.
- Do the design challenge to clarify the main goals of the project.
- When building a system rank the functions by their added value for the client. What are the functions that add the highest value?

---

## Intro meeting with Nico and Firas - 11.09.2026
Heijmans project: creating a 3D model of indoor space used for building maintenance applying robotics algorithms and VR glasses.
- The main research question could be: How recent developments in world models and robotics algorithms can be used to optimize construction and building maintenance?
- Explore the related work.
- Meeting at Heijmans HQ on 24.09.2026 to discuss the project plan. Instead of showing the project plan, prepare a presentation summing it up (context, goal, approach,...). Send a draft project plan several days before the meeting.
- Think about what are my contributions to those robotics algorithms related to construction/maintenance. Write a paper to share the knowledge gained and the contributions to the ICT domain, it can result in a publication.

---

## Portfolio review - Nico and Tom - 29.09.2026
- Place the progress report as a collection description in the folder Research Project and link evidences from there. For every evidence write a short description and LOs it contributes to (e.g., a project plan contributes to Level 4 Analysis). Include backgound research in the portfolio. Analysis - project plan, requirements doc, background research, obs. study. The portfolio should be structured as a chronological and logical sequence of steps performed during the semester.
- Learing outcomes: analysis -> design -> realization. Every transition between them is advice. The entire process of being in control of the project is manage and control.
- When doing research use: literature study, expert interview, workshop (e.g., prototyping).
- In the Heijmans project think about expectations management. A PoC could be developed, but not a production-ready system (TRL 4-6).
- Think about the graduation semester and the possibility to do a project at HTES lectoraat. Think about potential ideas to set up a company and what to offer (hourly rate, service, product).
- Justify in a doc the metrics chosen using literature study.

---

## Heijmans project presentation - Nico and Tom - 13.10.2026
A 10 min presentation on my progress on the project since the beginning of the semester.
- Presented the main research questions (using 3D world models/robotics to solve problems in building maintenance) and potential approaches (e.g., photogrametry, Gaussian splatting).
- Presented the next steps (literature study of different approaches, choosing evaluation criteria, building an evaluation pipeline and recording raw data, comparing different methods).
- Feedback I received:
1. Fontys TQ may be a well suitable indoor environment due to the large variety of objects and furniture.
2. When it comes to the input device (smart glasses, Insta360, smartphone) compare videos from them using the evaluation pipeline. Maybe the fact that the smart glasses have 2 cameras is an advantage. Also, check if a GoPro is a good idea as an input device.

---

## Heijmans project (morning standup) - Nico and Tom - 03.11.2026
- Preparation for the portfolio submission:
1. For every evidence describe what is it (1-2 sentences overview) and how it contributes to the LOs.
2. Reading guide/progress report - overall description of the methodology of the research process
3. Background research document: domain understanding, link your findings to the context of the project and the building maintenance domain. Focus on the domain, not on generalizing to other domains (e.g., video production, robotics training). Take into account also Tom's feedback in the portfolio.
4. Discuss with Heijmans what is the long-term direction of this project, why would it be usable for them and what problem it solves.

- I presented a demo of how a 3D model can be reconstructed using Atlas from World Labs.
- The main LOs are analysis, design and realization. The others are complementary to those three.

---

## Portfolio midterm review - Nico and Tom - 10.11.2026
- Complete the background analysis. Transform the current research outline into a critical, evidence-based comparison of relevant reconstruction methods and their applicability to maintenance. Use criteria-based decision making in the background research document. Define criteria and substantiate the criteria. Also create a table and use --, -, +, ++ to justify the choices. List 12-18 potential algorithms and using criteria-based decision making reduce to 5 algorithms which you can investigate further by experimenting with them.
- Establish a reproducible evaluation method. Define datasets, reference measurements, accuracy metrics and test conditions before comparing approaches.
- Demonstrate concrete software and hardware-interfacing evidence. Develop a limited working pipeline, document how sensor data is acquired and evaluate its performance. Build the end-to-end prototype (i.e., MVP) incl. 3D model generation and object recognition and then refine it iteratively. 
- Connect technical results to professional value and transferability. Demonstrate whether the approach can support building inventory inspections and identify which findings may be useful in other buildings, devices or maintenance contexts.

---

## Feedback Midterm Review Presentation - Nico and Firas - 20.11.2026
- Add the usage of criteria-based decision making.
- Explain the different families of algorithms as a brief overview.
- Maybe SVD (Singular Value Decomposition) could be useful.
- Add numbers to the slides.
- On the last slide write down a takehome message/conclusion message, don't write "thank you". It should be the main message you want your audience to remember your presentation with.
- Don't use contents slide in such a short presentation.

---

## Feedback - Edwin - 20.11.2026
- Methodology slide: datasets, ground truth, comparing, benchmarking
- Is the 3D model better although it takes more compute resources?
- Maybe tweak SAM 3 for your use case?
- Check if you can run SAM 3 on more than one asset type at once.
- Compare SAM 3 with Yolo, maybe you can post train Yolo on assets you are looking for.

---

## Feedback - Tom and Nico - 01.12.2026
- Every argument in the paper needs support: 
1) context at the beginning of the paper
2) references
3) your own results 

- Whatever you claim, needs to be substantiated. You could say "to the best of my knowledge".

- In the portfolio submission focus on the progress report. It is mostly about the process itself. Contents: 
1) context and challenges being addressed
2) problem analysis
3) research questions
4) conclusions
5) process: the biggest part of the document; based on the research questions; more concise than in the paper, i.e., methods (supported by background research and teachers' feedback) and results

- Retrospective: self-reflection (for yourself and your development), evaluation (on the project)

- Advise: further steps after the end of the project; not the tasks did not do in your TODO list

- Reading guide - collection of all evidence descriptions

- The S2 project: more chaotic problem; legal regulations.

- Add also location in 3D space, not only object recognition in the image

---

## Feedback on the research paper draft - Firas and Nico - 11.12.2026
General
- Don't write explicitly "Research questions", "Research gap"; those need to be described implicitly.
- Write down the contribution: using open-vocabulary models instead of training.
- The experiments that you run should lead to results you can compare with other approaches.
- Give descriptive figure descriptions.

Introduction
- The first 3 paragraphs in Intro give good context.
- Every claim in Intro needs a reference.
- At the end of Intro describe how the paper is structured. This gives an idea to the reader what to expect later.

Related work
- As it is written now, maybe the Related work can be split between Intro and Discussion.

Methods
- Section Methods is a recipe that when followed by someone else will lead to the same results.
- You need to be able to explain the metrics used.
- Evaluation metrics must be standard so it's easy to compare the results to other algorithms.
- If you use precision and recall as metrics write down also the formulas.

Results
- Write 2-3 sentences intro in Results, don't start directly with numbers.
- In Results tables use the same way of explaining the numbers consistently (2/2 or 100%).
- In Results, cite the related numbers from other papers next to yours; save any interpretation for Discussion.

Discussion
- Your results are in Results, the discussion of results (comparing to papers described in related works) is in Discussion.
- Help the reader interpret the results.
- Maybe move some parts of related work eg. %s of other papers' results to Discussion.
- Explain where the algorithms fail, e.g., sign over an extinguisher which is not an extinguisher.
- You either discuss the limitations of your methodology in Discussion or you change the Methodology.

Conclusion
- Abstracting away the results, generalization.

---
Portfolio Submission Review - Tom and Nico - 15.12.2026
Feedback from teachers:

Your preliminary paper demonstrates considerable progress towards Master's-level applied IT research. Particularly positive is the shift from generating a 3D model as an objective in itself towards addressing the actual professional need of identifying and localising building assets. This is much more solution-driven and provides a stronger foundation for your research.

Your identification of a reusable evaluation pipeline as a research contribution is also promising. The paper is generally well written, logically structured and transparent about experimental results, including unsuccessful outcomes and technical limitations.

Your main challenge is now to move beyond developing and evaluating a particular technical implementation towards deriving more general knowledge that other IT professionals can apply.

I recommend concentrating on five priorities.

- Complete the evaluation of the intended professional solution.

Your current evaluation addresses asset detection and counting but not localisation, despite localisation being a central requirement of the professional application. Establish the required spatial accuracy with professional stakeholders and evaluate whether your solution meets this requirement. A realistic 3D model is not necessarily required, but reliable spatial information is.

- Strengthen your experimental methodology.

Your current dataset provides useful exploratory evidence, but the limited number of assets, unbalanced asset distribution, incomplete processing runs and differences between device-specific processing configurations restrict the strength of your conclusions. Make explicit what you are comparing and address the methodological limitations that most directly influence your findings.

- Move from measuring performance towards explaining performance.

The differences between asset types and capture configurations are interesting, but investigate why these differences occur. Distinguish between limitations caused by asset visibility, object detection, tracking, camera pose estimation and spatial processing. This will enable you to derive more meaningful insights than simply establishing which configuration performs best.

You can think of introducing a structured failure analysis that distinguishes between the different stages of the pipeline.

    Capture: Is the physical asset sufficiently visible in the recorded video?

    Detection: Does the model correctly recognise the visible asset?

    Tracking: Are repeated observations associated with the same physical asset?

    Spatial processing: Can the detected asset be positioned, and are duplicates correctly merged?

    Inventory quality: Is the resulting asset inventory complete, accurate and useful?

- Develop your contribution to transferable IT-domain knowledge.

Your reusable evaluation pipeline provides a good starting point. However, consider developing it further into a more general evaluation framework for video-based physical asset inventory systems. Derive and substantiate principles concerning capture strategies, physical asset identification, error propagation, spatial localisation and evaluation metrics. Make explicit under which conditions these principles are applicable.

- Strengthen the connection with professional practice.

Establish which performance characteristics actually matter to building inspectors, including inventory completeness, localisation accuracy, verification effort and overall inspection efficiency. Use these requirements to justify your evaluation criteria and interpret the experimental results.

I would not recommend investing substantially more time in improving the visual realism of the reconstructed 3D model unless this is necessary to meet an established professional requirement.

Instead, focus on understanding and validating the mechanisms that determine whether a video-based asset inventory system produces reliable and professionally useful information.

Your paper should ultimately demonstrate not only how well your particular combination of SAM 3, COLMAP and consumer capture devices performs, but also what other IT professionals can learn from your investigation when designing and evaluating comparable computer vision solutions.

You might consider to change your research question to better fit it to the project’s objectives. An alternative research question may sound like this:.

How can consumer video and open-vocabulary object detection be used to generate reliable building asset inventories, and which factors determine the effectiveness and limitations of such an approach?

This would allow you to investigate the influence of capture methods, asset characteristics, detection algorithms and spatial processing without making any particular technology the starting point.

Your reusable evaluation pipeline is potentially the strongest contribution of the paper. However, a reusable software pipeline is not automatically a validated research methodology. You still need to demonstrate that the methodology enables meaningful, reliable and reproducible comparisons between alternative solutions.

About the generalisation

Your reusable evaluation pipeline is a promising starting point for generalisation. Its modular structure enables alternative detection methods to be evaluated against the same ground truth.

However, there are two different forms of generalisation that you should distinguish:

Generalisation of the artefact: Can other IT professionals reuse your evaluation pipeline or replace its technical components?

Generalisation of the knowledge: What can other IT professionals learn from your investigation when designing comparable solutions, even if they use different technologies?

The paper currently addresses the first more explicitly than the second.

Your findings could already form the basis for several candidate design and evaluation principles.

Contextual finding
	

Potential transferable IT-domain insight

Frame-level detection does not guarantee a correct inventory
	

Evaluate visual inventory systems at the level of unique physical entities rather than individual image detections.

Detection performance differs substantially between asset types
	

Select detection approaches and capture protocols according to asset characteristics rather than assuming uniform model performance.

Wider visual coverage increases recall but also duplicates and false positives
	

Balance capture coverage against the complexity of tracking, spatial association and verification.

Missing camera poses prevent spatial processing
	

Evaluate dependencies and error propagation between components in multi-stage computer vision pipelines.

Processing failures affect inventory completeness
	

Include computational robustness and failure recovery in the evaluation of AI-based inventory systems.

Pooled metrics are dominated by frequently occurring assets
	

Combine aggregate performance measures with asset-specific and task-specific evaluation criteria.

 

Please use the list above for inspiration not as requirements for firther development and refinement of your research, project and paper.

---

Level 4 Software

Level 3 Hardware interfacing

For feedback on your paper, see portflow (Nico's feedback) and above (Tom's feedback).

We see you growing during the semester. At the start of the semester you were interested in technology, but the technology was not alway related to the goals/context of the project. We see improvement here, but you can further improve when writing your paper. You can relate methodology, results and discussion of your paper more to the context of maintenance. One of the things is localization of the assets (measure in the real world). Also, Heijmans is currently using another software solution which you will look at. A third aspect is gathering more data. 

Regarding your pipeline (as described in your paper). Where do you see possibilities for improvement? If it does not fit in the semester, then you have recommendations for future research.

How can you compare your method to laser scanning that is often used? Think of costs, accuracy, etc. Can you show that the level of accuracy reached with your approach is suitable for maintenance? This would be a contribution to the domain: you would make the measurement easier and cheaper without giving up required accuracy. 

Basically, you transfer technology to a solution that works in practice.

Regarding level 3 Hardware Interfacing. We advise you to read the HBO-i description of Hardware Interfacing (level 3) and relate your project to level 3 Hardware Interfacing. This may help you to improve your project further.

Video capturing is done by a person. What are the instructions for the human to create a video that fits the purpose? Are wall sockets needed? etc.  This is about standardization of capturing the video. We think you should pay attention to this in your research and in your paper. 

A possible idea: may be the capturing of a video can be done by a robot.