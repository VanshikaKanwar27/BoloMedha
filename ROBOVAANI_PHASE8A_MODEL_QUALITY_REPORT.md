# RoboVaani Phase 8A — Model quality and answer reliability

Development evidence collected 2026-11-27–28. Work was confined to the Documents working repository. No training, model replacement, threshold change, paid service, new model download, commit or push. Phase 7E remains OPEN: this phase supplies no new real microphone evidence.

**Assessment:** targeted engineering fixes work, but overall educational-quality improvement is not established. Actual explanations still contain serious scientific/reasoning errors, and the compound equilibrium case regresses. More matched final-result screens do not make the current system a verified autonomous tutor. Independent review is required.

## 1. Existing architecture and audited evidence

Student Streamlit → input/completeness preflight → fine-tuned DistilBERT subject classifier and existing confidence/review policy → trained Mathematics/Physics chapter pipelines or taxonomy-constrained Qwen chapter review → trained difficulty pipeline and existing review → optional permission-aware RAG/PDF evidence → validated local answer contract when applicable, otherwise local Qwen → limited deterministic checks and at most one correction → structured answer, citations and optional visual. Universal visual commands reuse their existing offline Vosk backend and do not need answer regeneration.

| Active component | Actual implementation | Qualification |
|---|---|---|
| Subject | DistilBERT sequence classifier: 6 layers, width 768, 12 heads, five labels | Existing fine-tuned pretrained transformer; not trained from scratch |
| Mathematics chapter | TF-IDF + logistic regression, 17 labels | Existing in-house fitted classifier |
| Physics chapter | TF-IDF + logistic regression, 13 labels | Existing in-house fitted classifier |
| Difficulty | TF-IDF + logistic regression, Easy/Moderate/Tough | Existing in-house fitted classifier; uncertain labels remain a limitation |
| Other chapter decisions | Existing frozen taxonomies and local Qwen review | Not new trained chapter checkpoints |
| Answers | Ollama qwen2.5:3b, 3.1B Q4_K_M | Pretrained inference, no Qwen fine-tuning in Phase 8A |
| Supporting systems | Local solvers/verifiers, optional curriculum fixture retrieval/PDF evidence, 16 visual kinds, Vosk interaction, educator dashboard | Preserved |

The active sklearn pipelines were deserialized for architecture/label checks. The real classification diagnostic loaded the active subject/checkpoint bundle. `model_audit.json` records paths, hashes, labels, saved-row confusion matrices and macro precision/recall/F1. Historical figures were recalculated from the bound saved predictions; they were not newly evaluated as independent accuracy.

| Historical source-label evaluation | n | Agreement | Macro F1 |
|---|---:|---:|---:|
| subject | 173 | 91.91% | 0.9162 |
| mathematics_chapter | 81 | 70.37% | 0.7060 |
| physics_chapter | 52 | 86.54% | 0.8199 |
| difficulty | 294 | 52.38% | 0.4297 |

All four historical evaluations are exposed source-label metrics. Their saved checkpoint/dataset hashes and prediction-to-row bindings matched. They are **not independent educator-verified production accuracy**. Existing training infrastructure and registries were reused for audit; no production model training or candidate promotion was launched. Automated tests may exercise isolated toy fixtures and training-code safeguards.

## 2. Baseline evaluation methodology

No usable existing 100-question answer benchmark was located in the audited evaluation files. Existing resources include a 60-question provisional classification diagnostic, 16-case workflow smoke evidence and a smaller answer suite. Instead of inventing 100 verified references, this phase froze an original AI-assisted 30-question development pilot: six per subject, with two each at provisional Easy/Moderate/Tough workload levels. No difficulty hint is educator gold. No educator-approved answer set exists in the audited annotation database (zero approvals).

`frozen_cases.json` contains every question, reference, calculation/source basis, provenance and provisional label. It was frozen before the baseline responses. No protected record was added to training or retrieval; no held-out classifier policy was tuned. This exposed development pilot is not a blinded test, representative population sample or evidence of general NCERT/JEE/NEET/Olympiad accuracy. Pretraining contamination cannot be excluded.

Frozen-case SHA-256: `3bd9249caa2ca9ba38d4943155bf0dc642cd0f8bb7f7701fd2243a42fe130e07`.

Both arms use the actual answer pipeline and local Ollama, with identical question order and fixed subject/chapter/difficulty hints, `prefer_local=False`, RAG disabled. Classification is deliberately excluded from the paired answer comparison. Deterministic references and repairs remain active in both arms, so these are **workflow outcomes**, not raw-Qwen-only scores. Every raw response, prompt, token count, duration, correction and final answer is retained. Separate live classification and actual Streamlit checks cover integration.

Unchanged generation options: temperature 0, seed 42, context 4096, answer cap 900 tokens; review cap 120. `top_p` is not explicitly supplied, so no backend-default value is asserted. Existing transport settings retain 5 s connect, 180 s answer-read, 90 s review-read and 180 s queue timeouts. At most one answer correction. No token-limit increase was made.

Local Ollama version: `0.40.18`. Model digest: `357c53fb659c5076de1d65ccb0b397446227b71a42be9d1603d46168015c9e4b`. Package versions and environment paths are in `runtime_evidence.json`.

The fixed evaluator uses safe polynomial equivalence, scalar/unit parsing, independent atom accounting, explicit result/term screens, actual sorting execution, and read-only SQLite result comparisons on two fixed fixtures. It does not use Qwen as a judge. Full scientific entailment, complete derivations and reasoning quality are not educator-scored. Two qualitative equilibrium cases remain outside automatic semantic grading. Unparseable results are unassessed. Root binding, energy-unit parsing and equivalent inline fractions were corrected/normalized symmetrically for both arms; evaluator regression fixtures and a conflicting-fraction abstention check document those changes. Frozen reference values were not changed. The unchanged model was never tuned to a grading-format workaround.

## 3. Measured weaknesses and root causes

| Evidence | Confirmed baseline behavior | Root cause and scope |
|---|---|---|
| P05, frictionless vertical drop | Final speed 50 m/s instead of 10 m/s; energy 100 J | Missing supported mechanics check; method clause “using energy conservation” incorrectly became an extra requested result |
| P06, sticking collision | Final signed velocity −1 m/s and energy lost 8 J instead of +2 m/s and 12 J; no correctness check | Unsupported mechanics final-result verification and inadequate numerical structure |
| M03, polynomial derivative | Correct derivative but two calls | Scalar formatting demanded numerical substitution for a symbolic task |
| C02, methane balancing | Correct final equation with wrong intermediate oxygen counts | Final-result success is insufficient to establish correct explanatory reasoning |
| C03, iron oxidation balancing | `2Fe + 3O2 -> 2Fe2O3` | No final neutral-equation atom-accounting coverage |
| C04, limiting reagent | Correct limiting species but wrong product and excess amounts | Limiting-reagent computation remains outside the new balanced-equation check |
| B05, multiple offspring | Correct-reference family question ended uncertain after inappropriate single-offspring checks | Single-child monohybrid reference over-applied to a family event; reproduced with a controlled draft as well |
| B06, linkage | Final percentages total 120% | General genetic linkage reasoning remains model-generated and unverified |
| S05, JOIN aggregation | Executable query adds department ID to requested projection | Exact fixture/output-shape mismatch; not a SQL syntax failure |
| S06, DFS explanation | Final keywords are present, but steps confuse revisiting a finished node with a cycle | Term-screen success does not establish reasoning correctness; actual production status is not_checked |
| C06, two inert-gas conditions | Uncertain after bounded correction | Existing mechanical-condition checker handles one case at a time; compound scenarios exceed coverage |

The baseline C05 final equilibrium direction and K were corrected, but a worked explanation still used misleading pressure-dependent wording about K. A successful limited final check is not certification of every explanatory sentence. B02 correctly named RNA but previously lacked a direct ordinary-transcription product check. These gaps remain distinct from demonstrated wrong final results.

## 4. Implemented improvements

- Use symbolic-calculation structure for supported polynomial derivatives and difficulty-sensitive concise guidance, without forcing invented numerical substitutions.
- Add tightly gated mechanics references for explicit frictionless vertical drop from rest and one-dimensional sticking collisions with negligible external impulse. Check labelled final quantities and units; distinguish signed velocity from speed. No general mechanics claim is made.
- Do not treat “using/by/via [method]” as an additional requested numerical output. Preserve the method in the original question.
- Bound monohybrid references/contracts to ordinary single-offspring events; abstain for multiple offspring, expected counts and conditional probabilities. Do not overwrite a family event with the one-child result.
- Check simple neutral final chemical equations for atom conservation using the existing bounded formula machinery; abstain for unsupported grouped/ionic or multiple equations. This does not establish chemical feasibility, mechanism or a correct limiting-reagent calculation.
- Check ordinary DNA-replication/transcription products while excluding reverse transcription, RNA-virus replication and primer-related exceptions. Full molecular biology explanations remain unverified.
- Recognize exact scalar fractions and short explicit arithmetic embedded in prose, with code/counterexample exclusions. Respect tightly bounded displayed decimal rounding and avoid treating percentages as unscaled numbers.
- Compare dimensions only for two complete quantity literals; abstain when a symbolic variable or multiplication remains. This prevents F=ma substitutions from being mistaken for force-to-mass conversions while retaining prefix and dimensional mismatch checks.
- After a failed scientific/mechanics correction, retain the invalid draft separately and display uncertainty instead of claiming a verified replacement. Preserve the one-correction limit.
- Disclose generated, unverified source links without replacing executable SQL or claiming that the links were checked. RAG source provenance remains separate.
- Change only the answer-cache revision so previous generated answers are invalidated; retain classifier cache policy, classifier thresholds, checkpoints, visual geometry, speech pipeline and recognition thresholds.

## 5. Before-and-after comparison

An initial after-run was stopped after 12 completed questions when it exposed the existing symbolic-unit comparison bug. Every completed response is retained under `partial_after_before_quantity_guard/`, with the stop reason; none is mixed into the final comparison. After the general guard and regressions, the full 30-question after-arm was restarted from the first question. This is development iteration, not an untouched test or a best-of-multiple-response score.

These are narrow fixed-reference **screens**, not educational answer-accuracy percentages. The denominator can change when an uncertain/unparseable final becomes assessable; the paired subset below makes that visible.

| Observed measure | Baseline | After |
|---|---:|---:|
| Questions | 30 | 30 |
| Runtime exceptions | 0 | 0 |
| Assessable fixed-reference screens | 27 | 28 |
| Matched screens | 21 | 27 |
| Unassessed final answers | 3 | 2 |
| Uncertain status | 3 | 1 |
| Limited verifier passes | 13 | 19 |
| Failed verifier checks | 3 | 1 |
| Verifier not checked | 14 | 10 |
| Actual Ollama calls | 37 | 33 |
| Mean answer wall time, s | 72.15 | 69.19 |

Both-arm assessable subset: 27 cases; 21 matched before and 26 after. Screen improvements: C03, C04, P05, P06, S05. Screen regressions: none. Newly assessable: B05. Lost assessment: none. See per-case scopes and actual final answers in `comparison_summary.json`; a matched term or fixture is not whole-answer proof.

Truncated Ollama calls (actual done_reason=length): 1 before, 1 after. Call errors: 1 before, 1 after. No context/generation limit was changed. Repetition/malformed-response safeguards and bounded correction remain in the existing pipeline and automated tests.

### Selected explanation review

The following is AI technical inspection of actual saved explanations, **not educator scoring**. It illustrates both improvements and limitations missed by narrow final-result screens. Baseline observations and counterexamples are in `qualitative_review.json`.

| Case | Actual after-run observation |
|---|---|
| P01 | Correct 3 m/s^2 with F=ma, the supplied 18 N and 6 kg, and an actual substitution/calculation. One call, 36.72 s; the literal-quantity guard avoids the false force-to-mass conversion failure. |
| M03 | Correct 20*x^3-2, explained term-by-term with the power rule. No invented evaluation point or forced Substitute step. One actual model call versus two; limited derivative check only. |
| P05 | Correct 10 m/s and 100 J in one call. Worked steps explicitly derive v=sqrt(2gh), substitute the supplied values and compute kinetic energy. No spurious method-clause result slot. Limited final mechanics check passes; no claim of general mechanics verification. |
| P06 | Correct +2 m/s and 12 J, with momentum substitution, initial kinetic energy 18 J and final 6 J. One call; limited final-value/equality checks pass. Some final statements repeat. The longer worked answer takes 105.95 s versus the incorrect baseline's 41.94 s, a measured latency tradeoff. |
| C02 | Final CH4 + 2O2 -> CO2 + 2H2O is balanced, but one worked sentence incorrectly assigns four O atoms to 2H2O (there are two). One bounded retry was triggered by repeated atom-count lines, and latency rose to 121.65 s. Final atom accounting does not certify intermediate prose; repetition heuristics can also penalize legitimate repeated counts. |
| C03 | Final 4Fe + 3O2 -> 2Fe2O3 is correct and atom accounting passes, but worked steps invent transformations to FeO and FeO2. This is an unresolved severe reasoning/product-preservation failure, not a fully corrected chemistry explanation. A matched final-result screen must not be counted as whole-answer correctness. |
| C04 | Final O2 limiting, 3 mol H2O and 1 mol H2 remaining are correct. Worked text still invents '2 mol O2 available' instead of the supplied 1.5 and misstates the O2:H2O ratio as 2:2 before using the correct 1:2 calculation. Production status remains not_checked. Final-result improvement is not a corrected complete explanation. |
| C05 | Availability regression: uncertain after two calls. The rejected draft's final shift and K are correct, but it wrongly says Q is unchanged by compression despite unequal gas mole counts. Separately, a controlled non-benchmark probe confirms that a structured K slot containing only 'Remains unchanged' is falsely rejected because the checker requires the K name inside its value. Both the reasoning gap and label-binding bug remain documented; no fully correct answer is claimed. |
| C06 | Regression: the answer now says no shift for BOTH inert-gas cases and receives passed_limited/ok. Fixed-volume no shift and constant K are correct; fixed-total-pressure addition expands volume, decreases reacting-gas partial pressures and shifts this reaction toward reactants. The existing compound-condition checker abstains on direction, so its K-only pass must not imply a correct complete answer. This is an unresolved high-priority safety/coverage gap. |
| B05 | Final 3/4 or 0.75 is correct and preserved in one call, but reasoning is wrong: Aa x aa cannot produce AA or a 1:2:1 ratio, and the stated '1/2 + 1 = 3/4' is false. Correct reasoning is 1-(1/2)^2. The single-offspring scope fix removes a false rejection; it does not verify family probability reasoning. Production status is not_checked. |
| B06 | Still wrong: final percentages are 20,20,80,80 (sum 200%), and a worked sentence incorrectly claims they sum to 100%. Parentals should be 40,40 and reciprocal recombinants 10,10 under the supplied assumptions. Percentage algebra and linkage distributions remain outside the current supported checker. Production status is not_checked. |
| S05 | The complete executable query now selects the requested name and average with JOIN, WHERE, GROUP BY, HAVING and descending order. It groups by name and counts employee IDs, so duplicate department names and nullable IDs remain unstated assumptions/risks. Two ordinary fixtures cannot prove correctness for those cases. Production status remains not_checked. |
| S06 | Steps now distinguish visiting/finished nodes and use active-stack membership for cycle detection, an improvement over the explicit wrong baseline branch. Final wording still misleadingly implies that a revisit is only possible for a node in the active stack; revisits to finished nodes can occur without a cycle. Complexity O(V+E) is correct. Term-screen success is not proof of the complete explanation; production remains not_checked. |

## 6. Per-subject results and routing diagnostic

| Subject (six questions each) | Baseline matched / assessed | After matched / assessed | Calls before → after | Mean seconds before → after |
|---|---:|---:|---:|---:|
| Biology | 4 / 5 | 5 / 6 | 8 → 6 | 91.44 → 68.98 |
| Chemistry | 2 / 4 | 4 / 4 | 8 → 9 | 86.82 → 109.49 |
| Computer Science | 5 / 6 | 6 / 6 | 6 → 6 | 56.24 → 65.24 |
| Mathematics | 6 / 6 | 6 / 6 | 7 → 6 | 58.74 → 38.82 |
| Physics | 4 / 6 | 6 / 6 | 8 → 6 | 67.49 → 63.44 |

Separate actual-model routing diagnostic: 15 questions, 0 errors, subject-hint agreement 15/15, exact chapter-hint agreement 12/15, difficulty-hint agreement 5/15. These are provisional authored hints, not educator accuracy; chapter aliases and overlapping class-level topics require manual taxonomy review. 30 local review calls, mean 28.11 s. The original thresholds and routing policy were not tuned or changed. Actual predictions, confidence, warnings and stage timings are in `classification_diagnostic.json`.

The three exact chapter disagreements illustrate this limitation: basic multiplication M01 was assigned Circles, but the provisional Sequences and Series hint is itself not defensible gold; a basic-arithmetic taxonomy/abstention gap needs review. M06 quadratic/line intersections mapped to Straight Lines rather than the Quadratic Equations hint. S01 dictionary length mapped to Data Types and Operators rather than the Dictionaries hint. The latter two need curriculum-granularity review. Difficulty agreement with these workload hints is not a measured difficulty-classifier accuracy.

## 7. Verification coverage and performance interpretation

The independent pilot screens and production verifier serve different purposes; their counts must not be conflated. `passed_limited` means only listed supported checks passed, not that the entire answer is scientifically correct. `not_checked` remains a visible limitation. Qwen explanations, unsupported derivations, arbitrary algorithms, chemical feasibility, linkage genetics and compound equilibrium cases require further review.

Median answer wall time: 53.52 → 56.40 s. Nearest-rank p95: 176.22 → 152.66 s. Total question wall time: 2164.40 → 2075.79 s. Actual per-call token/duration/queue/load telemetry is retained. Runs were sequential, not randomized repeated trials; cold/warm caches, minor audit activity and host load can affect timing. The stopped first 12 after-questions may also warm the prompt-prefix cache for their restarted counterparts. These observations are not a causal speedup claim. Added checks are local; they add no mandatory extra model call, but can trigger the existing single correction when a check fails.

## 8. Automated and actual application verification

Final offline regression: **1333 passed, 0 failed, 0 errors, 0 skipped**; integration-marked cases are separately deselected by the command. Exact pytest output and JUnit XML are retained. The initial targeted run had 49 passes and one failure because a percentage was treated as an unscaled scalar; that defect was fixed and the later targeted run passed 58 tests. The initial broad run had 1,318 passes and one false series-circuit arithmetic failure; it is retained under `first_offline_attempt/`. The rounding defect was corrected and the subsequent broad run passed 1,323 tests before the final scope regressions were added. Five rounding/speed-scope checks passed separately (58 deselected). After the symbolic-unit guard, **73 focused tests passed**, including the existing literal-conversion regression. These counts overlap and must not be added as unique tests.

The full offline suite includes existing classifier behavior, RAG permission/citation handling, PDF workflows, annotation safeguards, failure behavior, all 16 visual kinds, shared voice parsing/UI, state isolation, highlighted PNG/SVG output and clearing regressions. It uses mocks/fixtures where appropriate; offline tests are not real-microphone evidence or educational accuracy.

Actual student Streamlit application checks use Streamlit AppTest with real local classifiers and Ollama, not mocked answers. They are headless application checks, not browser/microphone checks:

| Case | Subject hint | App/software pass | Wall seconds | Rerun extra Ollama calls |
|---|---|---|---:|---:|
| M03 | Mathematics | True | 109.39 | 0 |
| P06 | Physics | True | 115.22 | 0 |

Actual classification, answer, exceptions and call telemetry for these checks are in `live_streamlit_smoke.json`. Only 2/5 planned checks completed (Mathematics and Physics). The runner ended with exit code 1073807364; its log does not establish the cause. Chemistry, Biology and Computer Science app checks have no completed measurements in this run and are not counted as passes. A software pass establishes successful display/workflow persistence; it does not certify full answer quality. Phase 7E real microphone verification, background-noise tests and browser download acceptance remain pending. Speech models, aliases and confidence thresholds were not changed.

Recent prior integration evidence is retained separately: 20 real workflow checks were executed before Phase 8A (17 initial passes and three callback-accounting failures); the three failed checks passed on targeted rerun after the reporting fix. Those are historical integration results, not a newly repeated 20-case Phase 8A run.

## 9. Remaining limitations

- Zero educator-approved independent gold answers. This small exposed pilot cannot establish general accuracy, reasoning-quality improvements or statistical significance.
- Narrow result/term/fixture screens can miss contradictions or valid alternate formatting; unassessed cases and individual failures require inspection. Exact SQLite fixture agreement is not proof across all databases/dialects.
- Classifier/difficulty labels and chapter taxonomy remain imperfect. No threshold, checkpoint or routing-policy improvement is claimed.
- Compound inert-gas scenarios, limiting-reagent quantities, linkage-genetics distributions and full scientific reasoning remain only partially or not deterministically checked. Inspect actual after-run outcomes rather than assuming these are fixed.
- Intermediate chemical atom-count prose remains erroneous in the inspected methane example despite a correct balanced final equation. Repetition detection can also retry useful repeated count lines. A deterministic worked-count presentation is a priority for the next cycle.
- The iron-balancing after-answer has correct final coefficients but invents FeO/FeO2 intermediates in its explanation. Final atom conservation does not enforce formula preservation throughout worked steps. This is a high-priority unresolved teaching failure; do not treat the answer as fully verified.
- Confirmed remaining verifier bug: `answer_verification.py` requires K to be repeated inside the structured `equilibrium_constant` value. An otherwise correct “Remains unchanged” slot is rejected. `structured_slot_probe.json` reproduces the false rejection with a different gas reaction and contrasts it with an explicitly named slot. The live compression draft also contains an independently wrong Q claim, so simply accepting the final K slot would not establish correct reasoning. Proper slot binding and physically gated Q-claim checks are priorities for independent review.
- The new mechanics checks accept only explicit bounded assumptions and recognized SI result formats; grouped/ionic chemical equations and general symbolic/scientific claims abstain.
- Local inference remains slow on this machine. No expensive repeat evaluation or model promotion was performed. Generated source links are disclosed, not automatically validated.
- No new microphone recording, external API, model download or educator approval was created. Phase 7E is still open.

## 10. Files modified and reproducibility

Phase 8A source/test files:
- `tests/test_phase8a_quality.py`
- `01_educational_models/src/answer_generator.py`
- `01_educational_models/src/answer_quality.py`
- `01_educational_models/src/answer_verification.py`
- `01_educational_models/src/chemical_verification.py`
- `01_educational_models/src/genetics_scope.py`
- `01_educational_models/src/math_support.py`
- `01_educational_models/src/numerical_verification.py`
- `01_educational_models/src/physics_verification.py`
- `01_educational_models/src/question_tasks.py`
- `01_educational_models/src/reference_notes.py`
- `01_educational_models/src/ui_components.py`
- `01_educational_models/src/workflow.py`
- `01_educational_models/src/visual_learning/contracts.py`

Requested report: `ROBOVAANI_PHASE8A_MODEL_QUALITY_REPORT.md`. The universal-voice report receives only a status note acknowledging the newer user instruction to begin Phase 8A while microphone acceptance remains pending.

Evidence directory: `01_educational_models/experiments/phase8a_20261127/`. It contains frozen cases, before/after raw responses and prompts, fixed scorer and self-checks, routing/app evidence, source hashes/baseline source snapshot, model audit, environment details, tests and preservation results. `artifact_inventory.json` lists every evidence file and its hash. No model weights or protected training/test data are copied into the new evidence directory. Runner scripts include local development paths and need adjustment on another machine.

Protected registered artifacts checked: **136**, mismatches **0**. Audited source changes outside the intended set: **0**. This is a preservation check, not a claim that tests validate all model internals.

## 11. Recommended next cycle

1. Have independent educators review the frozen responses and reference provenance; create a genuinely independent, source-cleared five-subject answer benchmark with explicit reasoning rubrics and grouped exposure boundaries.
2. Review the remaining failed/unassessed cases in `comparison_summary.json`, prioritizing plausible wrong answers that escaped the production verifier. Expand general applicability-gated checks only with counterexamples and abstention tests.
3. Separate standalone model quality, end-to-end routed quality and deterministic-solver coverage in future evaluations. Repeat timing under controlled conditions before claiming speed improvements.
4. Improve training-data verification and taxonomy alignment through the existing annotation workflow. Keep educator approval and leakage gates; do not fine-tune or promote a candidate on this diagnostic.
5. Resume the pending five-subject real-microphone acceptance tests when the user is ready. Do not close Phase 7E or describe simulated recognition as microphone verification.

Reference basis for the source-checked biological/chemical claims includes [OpenStax transcription](https://openstax.org/books/biology-2e/pages/15-2-prokaryotic-transcription), [DNA replication](https://openstax.org/books/biology-2e/pages/14-4-dna-replication-in-prokaryotes), [inheritance](https://openstax.org/books/biology-2e/pages/12-3-laws-of-inheritance), [genetic linkage](https://openstax.org/books/biology-2e/pages/13-1-chromosomal-theory-and-genetic-linkage), [equilibrium perturbations](https://openstax.org/books/chemistry-2e/pages/13-3-shifting-equilibria-le-chateliers-principle) and [SQLite SELECT](https://www.sqlite.org/lang_select.html). These were consulted as references; no textbook PDF or source passage was ingested into retrieval or training.
