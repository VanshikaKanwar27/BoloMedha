# BoloMedha: India's Multilingual Voice AI-Powered Intelligent Tutoring Platform for K-12 Students

<!-- Official product identity; historical evidence retains its original name. -->
**Speak. Explore. Understand.**

Former project name: RoboVaani. The repository directory, legacy ROBOVAANI_* environment variables, dataset filenames and historical report paths remain compatible. Use `start_bolomedha.ps1` for the existing configured student runtime; `start_robovaani.ps1` remains supported.

**Language reality:** English tutoring and English offline Vosk visual commands remain the established workflow. Phase 9A adds experimental Hindi/Hinglish typed input with a confirmed English interpretation, separate explanation-language controls, and curated multilingual typed visual commands. Core Hindi/Hinglish interface labels are experimental; scientific checks remain on the English reference. Hindi ASR, TTS and other regional-language tutoring are not configured. See [Phase 9A evidence and limitations](BOLOMEDHA_PHASE9A_MULTILINGUAL_REPORT.md). See [BoloMedha developer and user guide](BOLOMEDHA_DEVELOPER_GUIDE.md) and [rebranding verification report](BOLOMEDHA_REBRANDING_REPORT.md).


Internship Project | Topic 1: Development of In-House AI/ML/DL Models for Educational Applications
Project status: Active development prototype; BoloMedha branding reviewed 30 November 2026. Historical phase evidence is retained below.


Scope and evidence note: BoloMedha integrates locally fitted/fine-tuned supervised classifiers with an externally pretrained local language model. It is not a foundation model trained from scratch, a certified educational answer checker, or an independently educator-validated system. Performance figures below are historical source-label test results, not real-world production accuracy.

1. Project overview
BoloMedha is a local question-analysis and educational explanation system. A student enters a text question and receives a predicted subject, chapter, experimental difficulty, a concept explanation, worked steps, and a final answer. Supported verification checks are displayed separately from model-generated content. A second Streamlit app lets reviewers prepare future high-quality training and evaluation labels.

Supported subjects: Mathematics, Physics, Chemistry, Biology, Computer Science.
Curriculum catalog: 130 NCERT Class XI–XII chapters, with provenance-aware mappings.
Interface: Streamlit; local model inference via Ollama.

Key features
Five-way subject classification with a fine-tuned DistilBERT checkpoint and conditional Qwen review.
Supervised Mathematics and Physics chapter classifiers; taxonomy/Qwen-assisted chapter suggestions for Chemistry, Biology and Computer Science.
Experimental difficulty classification combining a locally fitted classifier with a rubric-based review.
Structured answer generation for conceptual, numerical, multipart, genetics, circuits, sorting and SQL questions.
Narrow deterministic validation, at most one correction attempt, and explicit uncertainty for unsupported cases.
Dataset auditing, duplicate/family/paper containment, NCERT taxonomy, and a separate human annotation dashboard.
Regression tests, reproducibility artifacts, documented known failures, and local-only inference.
2. Architecture and processing flow
Main application: 01_educational_models/src/unified_classifier_app.py
Orchestration: workflow.py
Classifier loading/routing: classification.py, inference_policy.py, focused_review.py
LLM access: ollama_client.py
Answer processing: answer_generator.py, answer_verification.py, question_tasks.py, numerical_verification.py, sql_verification.py, gas_equilibrium.py
Educator app: annotation_dashboard.py, annotation_data.py, annotation_store.py
Optional future baseline: training_baseline.py

These paths describe the documented local repository, not files included in this standalone README download.

3. Technology stack
Layer	Technologies	Purpose
Language/runtime	Python 3.12	Application and model tooling
UI	Streamlit	Student and educator interfaces
Deep learning	PyTorch, Hugging Face Transformers	DistilBERT fine-tuning and inference
Classical ML	scikit-learn, TF-IDF, Logistic Regression, joblib	Chapter/difficulty classifiers
Local LLM	Ollama, qwen2.5:3b	Explanations and selective reviews
Data	pandas, NumPy, CSV/JSON	Audit, splits, reporting
Math checks	SymPy, bounded arithmetic checks	Supported numerical/symbolic validation
SQL and review storage	SQLite	Disposable SQL verification and annotation persistence
Reliability	pytest, Streamlit AppTest	Unit/regression and application tests
Versioning	Git	Code and evidence management
Installed dependency versions and artifact hashes are recorded in the project's reproducibility/evidence reports; this README does not invent a complete lockfile.

4. Models: what was trained in-house?
Component	Architecture	Reported training examples	Role	Status
Subject classifier	Pretrained DistilBERT fine-tuned locally	806 MMLU-derived examples	5-subject prediction	Active saved checkpoint
Mathematics chapter	TF-IDF + balanced Logistic Regression, fitted locally	260	17 legacy chapter classes	Active
Physics chapter	TF-IDF + balanced Logistic Regression, fitted locally	212	13 legacy chapter classes	Active
Difficulty	TF-IDF + Logistic Regression, fitted locally	1,399 JEE-derived examples	Experimental difficulty prediction	Active
Chemistry/Biology/CS chapter	Taxonomy descriptions/candidates + Qwen	No deployed supervised chapter checkpoint	Chapter suggestions	Active, not independently trained chapter models
Explanation/review LLM	Externally pretrained Qwen2.5 3B via Ollama	No local fine-tuning	Review, reasoning and answer generation	Active
New gated baseline	TF-IDF + Logistic Regression pipeline	0 fitted in Phase 3B	Future reproducible experiment	Implemented, blocked by data gates
There is one shared five-class DistilBERT subject model, not five separately trained subject models. Other research checkpoints exist but are inactive. Historical training scripts and checkpoint provenance have limitations; do not claim fully reproduced training from scratch in this final phase.

5. Datasets and preparation
Original modelling data
Task	Train	Validation	Test	Notes
Five-subject classification	806	173	173	MMLU-derived, source-asserted labels
Mathematics chapter	260	66	81	17 legacy chapter labels
Physics chapter	212	54	52	13 legacy chapter labels
Difficulty	1,399	248	294	JEE-derived; Biology/CS test coverage absent
The data audit also covered expanded Biology and Chemistry candidates. Source metadata does not automatically constitute independently verified NCERT labels or authenticated exam provenance.

Phase 3A dataset audit
58 data CSVs + 2 result-review CSVs inspected.
26,138 question-row occurrences, including 13 empty rows.
4,519 retained records after conservative normalization and identity handling. They are not necessarily independent questions.
3,999 repeated-item groups, 455 candidate near-duplicate pairs and 6 same-item difficulty conflicts.
Missing options, figures, context, class/chapter/difficulty labels and uncertain paper provenance were flagged rather than fabricated.
130 NCERT XI–XII chapters catalogued: Mathematics 27, Physics 28, Chemistry 19, Biology 32, Computer Science 24.
Proposed data roles: 473 train, 86 validation, 113 test, 3,847 protected. These are unverified proposals, not approved gold splits; proposed validation/test are not balanced across subjects.
Zero educator-approved gold examples at final handoff.
Provenance/rights caution: MMLU, JEE-derived and Biology sources have recorded source-card license information, but exact paper identities, revisions, missing media and underlying redistribution rights are not universally established. Avoid redistributing raw corpora without review.

6. Educator annotation and future training
A separate Streamlit application loads a pinned NCERT taxonomy and candidate queue. It supports reviewer notes, subject/class/chapter/difficulty selection, missing-context warnings, persistent SQLite history, two independent reviews, separate adjudication, and approved-only export. The pilot contains 38 eligible candidates: Biology 30, Chemistry 2, Computer Science 1, Mathematics 2, Physics 3. 112 of the 150 target positions remain unfilled because eligibility and protection boundaries were preserved.

Important: The current real annotation database has no approved educator gold. Synthetic review tests do not count as real educator validation. Reviewer identities are locally self-declared; production-grade authentication and educator vetting remain pending. The new training pipeline intentionally did not fit on unverified/protected data.

7. Answer generation and verification
The student workflow identifies requested outputs, generates a structured answer, checks supported calculations or semantics, and may attempt one bounded correction. Supported deterministic checks include ideal two-resistor parallel circuits, simple Mendelian monohybrid crosses, selected sorting traces, bounded arithmetic/polynomial derivatives, narrow equilibrium/science rules and restricted SQL queries executed against disposable in-memory SQLite fixtures.

Verification is limited: A pass only means applicable checks passed. It does not guarantee the entire scientific explanation, SQL semantics or final result is correct. Unsupported cases should retain an uncertain status.

8. Experimental model accuracy
Raw saved-checkpoint performance on historical source-labeled test files:

Model	Correct / Test count	Accuracy	Macro precision	Macro recall	Macro F1
Subject	159 / 173	91.91%	0.9183	0.9162	0.9162
Mathematics chapter	57 / 81	70.37%	0.7399	0.7439	0.7060
Physics chapter	45 / 52	86.54%	0.8583	0.8205	0.8199
Difficulty	154 / 294	52.38%	0.4289	0.4468	0.4297
How to interpret these numbers: They were recomputed from saved predictions against historical source labels, with possible family/paper leakage and no educator sign-off. They measure raw classifiers, not the full Qwen-reviewed pipeline. They are not independent production accuracy, nor do they establish a single overall accuracy for BoloMedha. The difficulty model is especially weak; its historical test set lacks Biology and Computer Science.

9. Development phases and verified engineering status
Stage	Work completed
Initial modelling	DistilBERT subject fine-tuning; fitted Mathematics/Physics chapter and difficulty models; saved checkpoints
Phase 1	Multipart answer structures, limited deterministic checks, one correction, circuits/genetics/sorting/SQL repairs
Phase 2	Conservative subject review policy and finer Biology chapter distinctions
Phase 3A	Data inventory, duplicate/leakage audit, versioned NCERT taxonomy, review queue
Phase 3B	Educator dashboard, SQLite review/adjudication, approved-only export, guarded training pipeline
Phase 4	Raw checkpoint metrics, model inventory, live demo evidence and technical documentation
24 Oct follow-up	Nine confirmed engineering fixes, 23 added regression cases, updated answer/cache and annotation safeguards
Pre-Phase-5 QA (24 October): 362 automated tests passed, 19 integration tests deselected. Both Streamlit entry points returned HTTP 200 and were exercised via AppTest. A real local student workflow and synthetic educator workflow were exercised. The 19 deselected tests should not be described as passing. Existing production checkpoints were preserved. Live inference can take tens of seconds or minutes depending on Ollama and the task.

10. Installation and local run
Prerequisites
Windows PowerShell (documented development environment)
Python 3.12 and the repository's existing virtual environment/dependencies
Local model checkpoints, tokenizer, fitted estimator files and dataset/taxonomy assets
Ollama installed, with qwen2.5:3b available locally
The lightweight source/evidence package, if prepared later, is not a standalone runtime: it may exclude model binaries and raw datasets. Use the original working repository and consult EXTERNAL_RUNTIME_ASSETS.json and REPRODUCIBILITY.md for required external assets. Do not assume a fresh clone alone will run inference.

From the repository root:

Set-Location 'C:\Users\vansh\Documents\Codex\robovaani-model-research'

# Terminal 1: ensure Ollama is running if it is not already
ollama serve

# Check the local model is available (in another terminal)
ollama list

# Terminal 2: student app
.\venv\Scripts\python.exe -m streamlit run .\01_educational_models\src\unified_classifier_app.py --server.address 127.0.0.1 --server.port 8501

# Terminal 3: educator app
.\venv\Scripts\python.exe -m streamlit run .\01_educational_models\src\annotation_dashboard.py --server.address 127.0.0.1 --server.port 8502
Student UI: http://127.0.0.1:8501
Educator UI: http://127.0.0.1:8502

Run applicable offline regression tests:

.\venv\Scripts\python.exe -m pytest -m "not integration" -q
Use a separate synthetic database for educator demos. For example, set ROBOVAANI_ANNOTATION_DB to a temporary .sqlite path before starting the educator app; do not populate the real review database with demonstration identities or fake approvals.

11. Repository guide and evidence
Location	Contents
01_educational_models/src/	Student and educator apps; model and verification modules
tests/	Unit, regression and guarded integration tests
reports/phase3_dataset/	Audit, taxonomy, split integrity and review guidance
reports/phase3b_20261023/	Annotation/training-gate implementation and tests
reports/final_submission_20261023/	Phase 4 evaluation, model comparison and demo evidence (documentation only; no submission implied)
reports/final_development_review_20261024/	Final fixes, tests, training/evaluation verification and internship work report
Useful reports include MODEL_TRAINING_VERIFICATION.md, END_TO_END_TEST_RESULTS.md, BUG_FIXES.md, INTERNSHIP_WORK_REPORT.md, REMAINING_LIMITATIONS.md and FINAL_STATUS.md. Paths and contents should be checked against the local repository before publishing.

12. Known limitations and future work
Some Chemistry/Physics subject and chapter predictions still fail (notably the exposed galvanic-cell routing example).
Chemistry, Biology and Computer Science lack deployed supervised chapter checkpoints.
Difficulty accuracy is low on the historical test and cannot be generalized to all five subjects.
Verification is task-specific, not general mathematical/scientific truth checking; some SQL cases remain uncertain.
Qwen calls can be slow; production concurrency, cancellation and clean-machine reproducibility are not established.
No independent educator gold, authenticated reviewer identities or balanced untouched evaluation set yet.
Some options, diagrams, original answers, exam-paper identities and redistribution rights remain unresolved.
Recommended next development: authenticate reviewers; recover missing source context and rights; obtain independent educator-reviewed, source-group-separated labels; freeze an untouched test release; then train/compare additional chapter and difficulty models without contaminating evaluation.

13. Today's mentor meeting: suggested live demo questions
These questions are selected for straightforward inputs or specifically supported answer checks, not because their exact live outputs are guaranteed. Run each question once before the meeting with the installed model and record the actual classification, response and latency. Do not present these reference answers as model results unless the app actually produces them. If a demo fails, show the failure and the uncertainty trace honestly.

Recommended five-question demo (one per subject)
Demo 1 — Mathematics: derivative (easy)

Find the derivative of f(x) = 3x² + 5x - 7 with respect to x. Show the steps.

Expected subject: Mathematics
Reference result: f'(x) = 6x + 5
Show: subject prediction, explanation, symbolic/numerical verification status if available.
Demo 2 — Physics: Newton's second law (easy)

A body has a mass of 5 kg and accelerates at 3 m/s². Calculate the net force acting on it. Show the formula and units.

Expected subject: Physics
Reference result: F = ma = 15 N
Show: numerical answer, unit handling and explanation.
Demo 3 — Chemistry: molarity (easy)

Calculate the molarity of a solution containing 0.5 mol of NaCl dissolved to make 2 litres of solution.

Expected subject: Chemistry
Reference result: M = 0.5 / 2 = 0.25 mol/L (0.25 M)
Caution: Earlier chapter prediction confused Solutions with Some Basic Concepts of Chemistry. Show the actual chapter result; do not promise it will be correct.
Demo 4 — Biology: mitochondria (easy)

What is the main function of mitochondria in a eukaryotic cell? Explain briefly.

Expected subject: Biology
Reference idea: mitochondria produce most cellular ATP through aerobic respiration.
Show: concept explanation and any uncertainty/verification indicator.
Demo 5 — Computer Science: stack versus queue (easy)

Explain the difference between a stack and a queue with one real-life example of each.

Expected subject: Computer Science
Reference idea: stack = LIFO, queue = FIFO.
Show: subject, chapter suggestion, conceptual explanation.
Optional stronger feature demonstrations
Demo 6 — Physics: parallel resistors (moderate; previously observed successful worked-step repair)

Two resistors of 6 ohms and 3 ohms are connected in parallel across a 12 V battery. Find the equivalent resistance, total current, and current through each resistor. Show every step.

Reference result: equivalent resistance 2 Ω; total current 6 A; branch currents 2 A and 4 A.
Why use it: showcases multipart requested-output tracking and a specifically supported deterministic circuit check. This task had a successful prior live workflow, but rerun locally.
Demo 7 — Biology: Mendelian genetics (moderate)

In pea plants, tall (T) is dominant over short (t). Cross two heterozygous plants (Tt × Tt). Give the genotype ratio, phenotype ratio, and probability of a short offspring.

Reference result: genotype 1 TT : 2 Tt : 1 tt; phenotype 3 tall : 1 short; short probability 25%.
Why use it: showcases Punnett-square logic and a bounded deterministic genetics checker.
Demo 8 — Computer Science: SQL (challenging; use only after preflight)

Given an employees table with department and salary columns, write an SQL query to list departments having more than three employees, ordered by average salary in descending order.

Expected query:

SELECT department, AVG(salary) AS avg_salary
FROM employees
GROUP BY department
HAVING COUNT(*) > 3
ORDER BY avg_salary DESC;
Why use it: showcases code formatting and limited SQL validation.
Caution: SQL semantics are not universally verified; prior malformed and NULL-group cases remain documented.
Questions to avoid as an unqualified “success” demo
Zn/Cu galvanic cell: historically misrouted to Physics instead of Chemistry.
Advanced equilibrium or incline problems: previous wrong live results triggered new checks; a fresh success is not established here.
Any untested image-dependent question: image understanding and missing media are not established.
Meeting script: how accurate is BoloMedha?
“Our saved five-subject DistilBERT classifier achieved 91.91% accuracy on 173 historical source-labeled test questions. The Mathematics chapter classifier scored 70.37% on 81, Physics chapter 86.54% on 52, and the difficulty classifier 52.38% on 294. These results are for the individual saved classifiers, not a single end-to-end accuracy score. Because the historical datasets may have overlap and have not been independently verified by educators, we treat the numbers as experimental. We also integrated a pretrained local Qwen model for explanation generation and limited answer checking. The Phase 5 prototype passed 467 applicable automated tests, with 19 existing integration tests deselected; this is software QA, not evidence of improved classifier accuracy or learning outcomes.”

## Phase 5 — Visual Learning Engine (27 October 2026)

The student app now adds a **Visual Explanation** after supported answers: deterministic plots/diagrams with titles, scientific assumptions, PNG/SVG downloads and sorting/search frame sliders. It does not replace classifiers, Qwen or answer verification, and adds no Ollama calls. Unsupported requests show a reason; visual failures leave the answer available.

Supported bounded families: linear/quadratic and basic trig graphs; polynomial roots/intersections/derivatives/tangents; ideal series/parallel circuits; Ohm and supported motion plots; specified reaction-energy and balanced-coefficient charts; sourced period-2/3 electronegativity; monohybrid Punnett/probability charts; simplified DNA/RNA/protein flow; bubble/selection sort, binary search and their curated flowcharts. Arbitrary diagrams, structures, networks, expressions and programs are not supported. Values come from validated question inputs or identified structured data, not model guesses.

Install the plotting dependency in the existing environment:

```powershell
./venv/Scripts/python.exe -m pip install -r requirements.txt
./venv/Scripts/python.exe -m streamlit run 01_educational_models/src/unified_classifier_app.py
```

Matplotlib==3.11.2 is added alongside existing NumPy/SymPy; the local Matplotlib circuit-symbol renderer needs no Schemdraw or Graphviz installation. New plotting dependencies are pinned in `requirements.lock.txt`. Model checkpoints and local Ollama are still required for the complete student workflow.

Demo: `Plot y=x^2-4 and mark roots and the tangent at x=1.`; `Two resistors of 6 Ω and 3 Ω in parallel across 12 V.`; `Show a stoichiometry bar chart for 2H2 + O2 -> 2H2O.`; `Show a Punnett square for Tt × Tt.`; `Visualize bubble sort on [5,2,8,1,3] after every pass.`

Phase 5 QA: **467 applicable tests passed**, zero failures/errors, 19 existing integration tests deselected; a separate real-Ollama student smoke displayed one image and two downloads. Visual-only demos require no model inference: `./venv/Scripts/python.exe reports/phase5_visual_learning/demo_visuals.py`. These are engineering checks, not classifier-accuracy or learning-outcome evidence.

Documentation and five-subject mentor demos: [Phase 5 implementation](reports/phase5_visual_learning/IMPLEMENTATION_REPORT.md), [visual types](reports/phase5_visual_learning/VISUAL_TYPES.md), [actual tests](reports/phase5_visual_learning/TEST_RESULTS.md), [demo questions](reports/phase5_visual_learning/DEMO_QUESTIONS.md), [limitations](reports/phase5_visual_learning/LIMITATIONS.md).

Organic chemistry structures 