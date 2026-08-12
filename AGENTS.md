# AGENTS.md

## Project: Spatiotemporal Graph Transformer for Clinically Interpretable Early Alzheimer's Disease Detection Using rs-fMRI

## 1. Project Mission

Build a research-oriented, reproducible system for studying whether **dynamic resting-state fMRI brain connectivity** can improve early classification of:

- Alzheimer's Disease (AD)
- Mild Cognitive Impairment (MCI)
- Cognitively Normal (NC)

The central research objective is to move beyond static functional-connectivity representations and model the brain as a **dynamic graph evolving over time**, while producing explanations that expose which brain regions, connections, and temporal states influence a prediction.

The system is a **research prototype**, not a medical diagnostic device. The implementation must preserve this distinction throughout the codebase, documentation, UI, reports, and model outputs.

---

## 2. Core Research Objectives

The implementation should support these objectives:

1. **Dynamic brain representation**
   - Represent each subject's resting-state fMRI as a sequence of brain-network states rather than collapsing the entire scan into one static connectivity representation.
   - Preserve both spatial relationships between brain regions and temporal evolution across the scan.

2. **Spatiotemporal representation learning**
   - Learn meaningful representations of brain regions and their changing functional relationships.
   - The architecture should be capable of modeling both local/spatial structure and temporal dependencies.

3. **Three-class classification**
   - Produce predictions for AD, MCI, and NC.
   - Preserve class probabilities/confidence information rather than exposing only a hard label.

4. **Learning under limited neuroimaging data**
   - Treat the limited number of subjects as a fundamental project constraint.
   - The system should support approaches intended to improve representation quality and reduce overfitting.

5. **Interpretability**
   - Provide explanations at meaningful levels of the dynamic brain representation.
   - Explanations should be able to identify influential regions, functional connections, and temporal states.
   - Explanations are evidence about model behavior, not proof of neurological causation.

6. **Scientific evaluation**
   - Compare the proposed approach against appropriate baselines, including the project's stated ADMGCN baseline.
   - Evaluate both predictive performance and explanation quality.
   - Make experiments reproducible and auditable.

7. **Research visualization**
   - Make model outputs understandable through useful representations of predictions, dynamic connectivity, and explanations.
   - Visualization should support research analysis rather than imply clinical certainty.

---

## 3. Scope

The project encompasses the complete research workflow:

- neuroimaging data handling
- preprocessing
- ROI-level representation
- dynamic functional-connectivity construction
- graph sequence preparation
- model training
- representation learning
- classification
- inference
- explanation generation
- quantitative evaluation
- baseline comparison
- visualization
- research-oriented reporting

The system should remain modular so that any one stage can be replaced or improved without forcing unrelated parts of the project to be rewritten.

The project should remain feasible on ordinary academic GPU resources and within the project's stated academic constraints.

---

## 4. Non-Negotiable Scientific Guardrails

### 4.1 Avoid data leakage

Never allow information from validation or test subjects to influence training decisions.

In particular:

- Do not fit preprocessing statistics using the complete dataset when those statistics include held-out subjects.
- Do not construct training augmentations using information from held-out subjects.
- Do not tune hyperparameters against the test set.
- Do not allow repeated scans from the same subject to cross independent dataset splits when that would leak subject identity.
- Do not use labels, metadata, or derived information from the evaluation set during training.

When uncertain whether an operation creates leakage, prefer the conservative interpretation and isolate the operation to the training partition.

### 4.2 Subject-level separation

The unit of independent evaluation is the **subject**, not an individual scan, window, ROI, graph snapshot, or temporal segment.

Never treat temporal windows from the same subject as independent samples for train/test splitting.

Longitudinal measurements must be handled consistently so that the same person's information cannot silently appear across independent evaluation partitions.

### 4.3 Preserve temporal information

Do not silently collapse dynamic graph sequences into a single static representation merely because it is easier to implement.

A static representation may be used as a baseline or ablation, but it must be clearly identified as such.

### 4.4 Do not overclaim interpretability

Attention weights, gradients, feature attribution, or graph importance scores must not automatically be described as:

- causal biomarkers
- disease mechanisms
- clinically validated biomarkers
- proof that a brain region causes a prediction

Use language such as "model-attributed importance", "influential region", or "model explanation" unless stronger evidence has actually been established.

### 4.5 Do not overclaim clinical capability

The project is explicitly a research/prototype system.

Never present a model prediction as a medical diagnosis.

UI text, generated reports, documentation, and API responses must preserve the research context.

### 4.6 Reproducibility over convenience

Experimental results must be reproducible.

Record, where applicable:

- dataset/version information
- subject selection
- preprocessing configuration
- split definitions
- random seeds
- model configuration
- training configuration
- evaluation configuration
- experiment identifiers
- software/environment information

Avoid hidden state and undocumented manual preprocessing.

---

## 5. Data and Neuroimaging Guardrails

The project is primarily based on resting-state fMRI and ROI-level brain representations.

The implementation should respect the distinction between:

- raw neuroimaging data
- preprocessed neuroimaging data
- ROI time-series data
- dynamic connectivity representations
- learned graph representations
- model explanations
- final research outputs

Do not mix these representations without an explicit, documented transformation.

Preprocessing must be deterministic where possible and its assumptions must be visible in configuration or documentation.

Any configurable preprocessing choice must be recorded as part of an experiment.

Do not silently modify source neuroimaging files.

Derived data should be stored separately from immutable/raw inputs.

The system should be able to detect and report malformed, missing, incomplete, or incompatible inputs rather than silently producing questionable outputs.

---

## 6. Dynamic Graph Requirements

The core scientific representation is a **sequence of graph states over time**.

At the conceptual level:

- nodes represent brain regions/ROIs
- edges represent functional relationships
- graph states correspond to temporal portions of the scan
- node/edge information may evolve between states

The graph-building process must be:

- deterministic given the same inputs and configuration
- configurable
- documented
- independently testable

Do not hard-code assumptions that make the research framework unnecessarily dependent on one dataset configuration.

Changes to temporal segmentation or graph construction should be treated as experimental variables and recorded accordingly.

---

## 7. Model Development Guardrails

The model should remain faithful to the research objective:

> learn dynamic spatial and temporal brain representations for AD/MCI/NC classification while retaining information necessary for interpretation.

The implementation should support the project's intended combination of:

- spatial graph learning
- temporal sequence modeling
- representation learning under limited labels
- interpretable prediction

However, **do not unnecessarily lock the codebase to one implementation strategy** when the project objective can be achieved through a better-supported or more robust equivalent.

Architectural changes are acceptable when they:

1. preserve the research question,
2. improve experimental validity or engineering quality,
3. are documented,
4. do not silently invalidate comparisons with the planned baseline.

Do not introduce additional model complexity merely because it is fashionable or technically interesting.

Every major architectural addition should have a research justification.

---

## 8. Training and Experimentation

Training code must distinguish clearly between:

- training
- validation
- testing
- inference

Experiments should be configurable rather than requiring source-code modification for ordinary changes.

Support reproducible experiments and make it possible to compare:

- the proposed model
- baseline models
- ablations
- alternative configurations

Do not report the best run while hiding unsuccessful runs when those runs are relevant to understanding the experiment.

Avoid optimizing exclusively for accuracy.

The project should consider the full evaluation objective, especially in the presence of class imbalance and limited sample sizes.

---

## 9. Evaluation Requirements

The evaluation framework should support the project's stated metrics, including:

- Accuracy
- Precision
- Recall / Sensitivity
- Specificity
- F1-score
- AUC-ROC
- Confusion matrix

Evaluation should use the same data partitions and evaluation protocol when comparing competing methods.

The ADMGCN baseline should be evaluated under a comparable experimental setup.

Where appropriate, include uncertainty or variability across repeated experiments rather than presenting one number as definitive.

A result should never be considered meaningful solely because it is numerically higher.

Investigate whether improvements are:

- reproducible
- statistically/experimentally credible
- caused by a genuine modeling improvement
- potentially caused by data-processing or evaluation differences

---

## 10. Explainability Requirements

Explanations are a first-class research output.

The system should support analysis of:

- influential brain regions
- influential functional connections
- influential temporal states/windows
- prediction-level explanations

Explanations should be traceable to the specific subject, model run, prediction, and experiment that produced them.

The explanation pipeline should be independently testable.

Where feasible, evaluate explanations using the project's intended criteria:

- faithfulness
- consistency
- sparsity
- clinical/neuroscientific relevance

Do not treat a visually convincing heatmap as evidence that an explanation is valid.

A visualization must distinguish between raw connectivity, learned attention, and attribution/importance values.

---

## 11. Baselines and Ablations

The project should preserve a meaningful baseline comparison.

At minimum, the planned ADMGCN comparison should use comparable subject splits and evaluation metrics.

Ablation experiments should be encouraged when they help answer questions such as:

- Does dynamic modeling help over static modeling?
- Does representation learning improve robustness?
- Does the temporal component contribute useful information?
- Does the explanation method provide meaningful additional information?

Do not design ablations merely to manufacture a favorable result.

If an ablation contradicts the project's hypothesis, preserve and report it.

---

## 12. Software Architecture Principles

Keep major concerns separated.

At minimum, the codebase should conceptually distinguish:

- data/input handling
- preprocessing
- representation/graph construction
- model components
- training
- inference
- explainability
- evaluation
- visualization/reporting

Avoid creating a single script that performs the entire pipeline.

Avoid tightly coupling the model to:

- a specific UI
- a specific storage system
- a specific dataset path
- a specific experiment
- a single machine

Prefer clear interfaces between components.

Changes to visualization should not require changes to model internals unless genuinely necessary.

Changes to the model should not require rewriting preprocessing.

---

## 13. Configuration and Reproducibility

Research-relevant parameters should be configurable and discoverable.

Do not bury important experimental choices inside source code.

Configurations should make it possible to identify:

- what data was used
- how it was processed
- how the model was configured
- how it was trained
- how it was evaluated

Do not commit secrets, credentials, private dataset tokens, or personal data.

Do not hard-code local machine paths.

---

## 14. Data Integrity and Privacy

Treat neuroimaging and subject metadata as sensitive research data.

Do not:

- commit raw participant data
- commit identifiable metadata
- expose credentials
- log sensitive information unnecessarily
- include patient identifiers in public examples

Use stable internal identifiers where necessary, but avoid exposing personally identifying information.

Logs should contain enough information for debugging without unnecessarily reproducing subject data.

---

## 15. UI / Research Dashboard Guardrails

If a web interface is implemented, it should communicate the research nature of the system clearly.

The interface may present:

- predicted class
- class probabilities
- dynamic connectivity
- important regions
- important connections
- important temporal states
- model explanations
- research reports

It must not imply that model output is a confirmed diagnosis.

Visualizations should be scientifically interpretable and should not exaggerate weak differences through misleading scales or presentation.

The UI should clearly distinguish:

- prediction
- confidence/probability
- model attribution
- observed connectivity
- known neuroscientific knowledge

---

## 16. Reporting

Generated reports should be human-readable and reproducible.

A research report should make it possible to understand:

- which subject/sample was analyzed
- which model/experiment produced the result
- the predicted classes and probabilities
- relevant explanation outputs
- important methodological context
- limitations

Do not generate clinical-sounding conclusions that exceed what the model and experiment establish.

---

## 17. Testing Requirements

Tests should prioritize scientific correctness, not only software correctness.

Test important invariants such as:

- valid input/output shapes
- deterministic preprocessing where expected
- correct subject-level splitting
- absence of train/test contamination
- valid graph construction
- correct class handling
- reproducible experiment configuration
- explanation output consistency
- evaluation metric correctness

Use small synthetic fixtures for unit tests whenever real neuroimaging data is unnecessary.

Do not require the full dataset or a GPU for ordinary unit tests.

---

## 18. Performance Constraints

The system should remain practical for an academic research environment.

Do not optimize prematurely.

Prioritize:

1. correctness
2. reproducibility
3. scientific validity
4. maintainability
5. performance

GPU acceleration may be used where appropriate, but implementation choices must not compromise experimental correctness merely to increase throughput.

Avoid unnecessary memory duplication, especially for dynamic graph sequences and neuroimaging data.

---

## 19. Dependency and Tooling Guardrails

Prefer established, well-maintained scientific and machine-learning tooling when it materially improves reliability.

Do not introduce a dependency solely for a trivial task that can be handled by the existing stack.

Pin or otherwise record important dependency versions when reproducibility requires it.

Avoid dependencies that force unnecessary architectural coupling.

Any new dependency should have a clear purpose.

---

## 20. Agent Behavior Rules

When working on this repository, the coding agent should:

### Before changing code

1. Understand which research objective the change serves.
2. Inspect the existing architecture before introducing new abstractions.
3. Identify whether the change affects experimental validity.
4. Check whether existing tests, configurations, or experiments depend on the affected behavior.

### While changing code

1. Keep changes modular.
2. Preserve existing scientific assumptions unless explicitly changing them.
3. Do not silently alter dataset splits or preprocessing.
4. Do not silently change evaluation protocols.
5. Do not replace dynamic representations with static ones for convenience.
6. Do not fabricate data, metrics, biomarkers, or experimental results.
7. Keep research claims proportional to the evidence produced by the system.

### After changing code

1. Run relevant tests.
2. Validate shapes and data flow where applicable.
3. Check reproducibility-sensitive behavior.
4. Verify that evaluation remains comparable to previous experiments.
5. Document meaningful changes to experimental behavior.
6. Report limitations or unresolved issues rather than hiding them.

---

## 21. What the Agent Must Not Do

The coding agent must not:

- invent experimental results
- claim clinical validation that has not occurred
- claim a model is superior without a valid comparison
- use test data to tune the system
- leak subject information between splits
- silently change preprocessing
- silently change labels
- silently change evaluation metrics
- fabricate missing neuroimaging data
- fabricate explanation results
- treat attention as definitive causal evidence
- hard-code secrets or private credentials
- commit raw participant data
- make irreversible destructive data changes without explicit authorization
- replace scientifically meaningful functionality with a simpler approximation without documenting the change
- add unrelated features that expand project scope without research justification

---

## 22. Handling Ambiguity

When the project specification does not prescribe an implementation detail, the agent should prefer the option that is:

1. scientifically defensible,
2. reproducible,
3. modular,
4. testable,
5. computationally feasible,
6. consistent with the stated research objectives.

Do not interpret unspecified details as permission to redesign the research project.

If two technically valid approaches have materially different scientific implications, preserve both as explicit alternatives or ask for a decision rather than silently choosing one.

---

## 23. Definition of Done

A feature is not complete merely because it runs.

A meaningful research feature should satisfy the applicable combination of:

- correct behavior
- reproducibility
- testability
- clear separation of concerns
- no data leakage
- compatibility with the experimental protocol
- interpretable outputs where relevant
- documentation of important assumptions
- no unsupported scientific or clinical claims

The final system should demonstrate the project's central hypothesis:

> Dynamic, spatiotemporal modeling of rs-fMRI brain connectivity can provide a useful representation for AD/MCI/NC classification while producing interpretable information about the brain regions, connections, and temporal states that influence model predictions.

The implementation is successful only if it supports rigorous investigation of that hypothesis, not merely if it produces a working classifier.
