# BoloMedha — Phase 9A: Multilingual Intelligent Tutoring

Latest continuation: the completed 150 records were reused without new benchmark inference. The strengthened edited-question guard and final aggregate statistics are documented in section 13; prior evidence remains below.

Evidence collection began 30 November 2026 and continued on 1 December 2026, Asia/Kolkata. Working repository: `C:\Users\vansh\Documents\Codex\robovaani-model-research`. The original OneDrive repository remains protected. This is a development prototype and evaluation, not a release.

## 1. Executive assessment

The guarded multilingual text architecture is implemented. English remains the established scientific workflow. Hindi/Hinglish input requires a student-confirmed English interpretation before the existing classifiers, solvers, scientific checks, RAG/PDF context and visuals run. A separate optional preferred-language rendering preserves locked scientific content and terminology, while keeping the original English answer and its uncertainty visible. Routine multilingual typed visual commands resolve to existing canonical regions without Qwen inference.

**Direct Qwen multilingual educational reliability is not established.** The full frozen 150-item development benchmark was executed, retaining failures and truncations. Its references and translations are original AI-authored development material, not educator-approved gold. The benchmark is not evidence of general production accuracy. Hindi microphone recognition, voice question dictation, TTS and other regional-language tutoring remain unavailable. No new models or major dependencies were downloaded or installed.

## 2. Existing application verification

Both the before and after checks ran the actual student application with Streamlit AppTest, real checkpoint loading and local Ollama. They were not mocked classifier/answer tests and were not microphone tests. Exact user-requested questions are retained in `predevelopment.json` and `postdevelopment/predevelopment.json`.

| Subject | After classification | Visual before → after | Selected IDs → cleared | Zoom | Extra Ollama calls during interactions |
|---|---|---|---|---:|---:|
| Mathematics | Mathematics / Quadratic Equations / Moderate | unsupported → ready | ['main:vertices_0'] → [] | 175% | 0 |
| Physics | Physics / Ray Optics / Easy | ready → ready | ['main:image'] → [] | 175% | 0 |
| Chemistry | Chemistry / Chemical Bonding and Molecular Structure / Easy | ready → ready | ['molecule_0:molecule'] → [] | 175% | 0 |
| Biology | Biology / Neural Control and Coordination / Easy | ready → ready | ['brain:0'] → [] | 175% | 0 |
| Computer Science | Computer Science / Algorithms / Moderate | ready → ready | ['main:minimum_3'] → [] | 175% | 0 |

The mathematics question `Plot y = x² − 4 and explain its vertex and roots.` exposed an actual parser defect: superscript conversion existed, but Unicode minus was not normalized before expression tokenization. The narrow notation fix preserves the original question and changes only the graph parser's internal equivalent representation. The resulting graph has vertex (0,-4) and roots -2 and 2. The visual cache revision was bumped.

The convex lens beyond 2F displays a real, inverted, diminished image between F and 2F. Default scale values are explicitly illustrative, not student-supplied. Ethanol rendering uses the existing validated molecular representation; its current chapter suggestion remains a taxonomy/model-review limitation rather than a forced organic-keyword override. The brain keeps its existing licensed NIH lateral asset, structure mappings, view/detail controls and anatomical-review limitations. Bubble-sort frames derive from deterministic left-to-right execution. No anatomy asset, classifier routing threshold or speech threshold changed.

All five after-cases expose PNG/SVG download controls and produce valid local PNG/SVG artifacts. Highlighting, clearing and 175% zoom preserve the stored answer and make zero extra Ollama calls. After-application commands include Hindi/Hinglish forms, not simulated speech transcripts. Branding remains BoloMedha. Browser screenshots separately show the actual language controls and Hindi input gate.

## 3. Architecture and implemented capability

`multilingual/config.py` defines independent input, explanation, recognition, synthesis and interface preferences. English, Hindi and Hinglish text entries are separate from planned Punjabi, Bengali, Marathi, Tamil, Telugu, Gujarati, Kannada and Malayalam entries. A registry entry does not activate a language model.

`multilingual/text.py` provides transparent script/curated Roman-Hindi hints; these are not calibrated language probabilities. It locks code, explicit mathematics, bounded expressions, numbers/units, equations, chemical states/ions, genetics crosses, existing URLs and scientific identifiers. `terminology.py` retains curated English scientific terms when generating experimental Hindi/Hinglish prose. `translation.py` makes at most one local, schema-constrained call per explicit action. Missing/reordered/duplicated locks, added numeric content, active content, new links and wrong-script results are rejected. Hinglish requires Roman-Hindi lexical evidence. These checks do not establish semantic equivalence, negation preservation or educational accuracy.

Input flow: original question → language hint/override → experimental English draft → editable confirmation bound to the exact draft text → unchanged classification/answer/verification workflow → unchanged validated visuals. An unconfirmed draft cannot load classifiers or be solved. Changing the draft revokes confirmation. Unsupported scripts fail closed. The student retains the original input. A confirmation is not educator approval and never creates a gold annotation.

Explanation flow: original English answer and scientific uncertainty → optional preferred-language rendering → literal/terminology and language guards → separately labelled experimental display. The original answer object and verifier status are never overwritten by translation. Cached successes/failures are session-local and bounded; a preservation/terminology revision invalidates earlier experimental outputs. Highlighting, zoom and ordinary reruns cannot trigger translation calls. Full Hindi educational semantics remain unverified even when the guards pass.

The core interface labels support English, हिन्दी and Hinglish, with independent explanation-language selection. This is partial interface localization: detailed scientific references, most notices, diagram labels and verification descriptions remain English. English Vosk is the only selectable recognition backend; synthesis is explicitly unavailable. English subject/chapter models retain their original preprocessing and mappings. No Hindi-trained classifier was substituted.

## 4. Full benchmark methodology and actual results

Fifty original question families (10 per subject) have equivalent English, Hindi and Roman-Hindi drafts, producing 150 records. Difficulty and chapter references are provisional author labels. Two foundational mathematics families have no forced chapter reference because the frozen chapter inventory does not cover them appropriately. Some other valid curriculum topics are absent from the trained candidate lists; chapter coverage and prediction agreement are therefore reported separately. Equivalent-language variants are correlated, not 150 independent observations.

A 15-item pilot (one family per subject × three languages) ran first. It averaged approximately 96 s total per question and had nine truncated generations under its diagnostic 600-token budget. The user explicitly approved continuing the full benchmark despite the runtime estimate. The completed 15 observations were reused once; the other 135 were run with the same active routing and raw-Qwen generation setup. There was no best-of selection, model promotion, threshold tuning or training on these items.

The raw-Qwen probe is deliberately separate from student deterministic contracts and correction: it requests concise educational JSON and an explanation language. Its settings are qwen2.5:3b, temperature 0, seed 42, context 4096 and **600 generation tokens for this diagnostic only**. Production generation remains at its existing limit. This budget and the probe schema can materially affect truncation; these figures are not a benchmark of an unconstrained model or the full guarded production answer pipeline. Active routing, including its existing chapter/difficulty reviews, is recorded separately for every item. The benchmark feeds original-language questions directly to the incumbent routing and raw-Qwen probe. It measures that capability, not the new student-confirmed English-interpretation pathway. The nine pilot truncations retain error records but not their partial response text; later full-run truncations retain available partial text. Qwen self-reported subject agreement is restricted to complete responses, unlike the all-50 routing denominator, so it cannot establish superiority over the classifier.

### Subject agreement with provisional author labels

| Language | n | Raw DistilBERT agreement | Active routing agreement | Macro precision | Macro recall | Macro F1 |
|---|---:|---:|---:|---:|---:|---:|
| English | 50 | 90.0% | 94.0% | 0.947 | 0.940 | 0.941 |
| Hindi | 50 | 20.0% | 24.0% | 0.242 | 0.240 | 0.136 |
| Hinglish | 50 | 78.0% | 88.0% | 0.925 | 0.880 | 0.877 |

### Chapter agreement and propagation

| Language | Exact expected chapter | Among represented candidate labels | Conditional on correct subject | Chapter errors also having a subject error |
|---|---:|---:|---:|---:|
| English | 31/48 | 31/44 | 31/45 | 3/17 |
| Hindi | 7/48 | 7/44 | 7/10 | 38/41 |
| Hinglish | 28/48 | 28/44 | 28/42 | 6/20 |

All fractions use the denominators shown. These are exact-label agreements, not educator-verified accuracy. Unmapped chapter references are excluded from chapter denominators; missing candidate coverage is not silently relabelled. The conditional measure is an observational subset, not an oracle-correct-subject rerun.

### Answer and language diagnostics

| Language | Complete JSON answers | Errors/truncations | Qwen subject matches / complete | Isolated final numeric matches / checked | Expected language-hint matches / complete | Median total seconds | Mean total seconds |
|---|---:|---:|---:|---:|---:|---:|---:|
| English | 33/50 | 17 | 31/33 | 8/9 | 33/33 | 39.53 | 53.18 |
| Hindi | 35/50 | 15 | 32/35 | 11/14 | 33/35 | 49.37 | 61.16 |
| Hinglish | 49/50 | 1 | 45/49 | 12/16 | 5/49 | 30.43 | 664.37 |

The largest wall-time observation is **C10_hi-Latn: 31516.40 s**. Its unusually long wall time includes an interruption whose precise cause was not established. It is retained in the data and means. Median latency is also reported; no latency improvement is inferred from warmer models, differing desktop load or excluding this outlier. Chapter/difficulty timing, answer timing and Ollama metadata are preserved per item. These are observed desktop latencies, not a controlled hardware throughput certification.

The numeric screen assesses only one isolated final numerical token against a fixed reference. It excludes percentages, multiple numerical results and symbolic final expressions when they cannot be assessed safely. It does not verify units, all intermediate steps, reasoning or interpretation. The original diagnostic numeric fields are preserved; `scored_observations.json` provides the stricter explicit rescore. Script/lexical hints do not establish fluency or comprehension. Complete JSON is not correctness. Qualified bilingual educator evaluations: **zero**.

### Per-subject details

| Language | Subject | Precision | Recall | F1 | Support | Exact chapter / mapped |
|---|---|---:|---:|---:|---:|---:|
| English | Mathematics | 0.900 | 0.900 | 0.900 | 10 | 6/8 |
| English | Physics | 0.833 | 1.000 | 0.909 | 10 | 7/10 |
| English | Chemistry | 1.000 | 1.000 | 1.000 | 10 | 5/10 |
| English | Biology | 1.000 | 0.900 | 0.947 | 10 | 7/10 |
| English | Computer Science | 1.000 | 0.900 | 0.947 | 10 | 6/10 |
| Hindi | Mathematics | 0.208 | 1.000 | 0.345 | 10 | 7/8 |
| Hindi | Physics | 0.000 | 0.000 | 0.000 | 10 | 0/10 |
| Hindi | Chemistry | 0.000 | 0.000 | 0.000 | 10 | 0/10 |
| Hindi | Biology | 0.000 | 0.000 | 0.000 | 10 | 0/10 |
| Hindi | Computer Science | 1.000 | 0.200 | 0.333 | 10 | 0/10 |
| Hinglish | Mathematics | 0.625 | 1.000 | 0.769 | 10 | 7/8 |
| Hinglish | Physics | 1.000 | 1.000 | 1.000 | 10 | 6/10 |
| Hinglish | Chemistry | 1.000 | 1.000 | 1.000 | 10 | 6/10 |
| Hinglish | Biology | 1.000 | 0.900 | 0.947 | 10 | 6/10 |
| Hinglish | Computer Science | 1.000 | 0.500 | 0.667 | 10 | 3/10 |

![Active routing confusion matrices against provisional labels](01_educational_models/experiments/phase9a_20261130/subject_confusions.png)

## 5. Observed weaknesses and reliability interpretation

- Hindi probes frequently route to Mathematics despite belonging to other subjects. High softmax confidence is not evidence of multilingual comprehension. The safe prototype routes a confirmed English interpretation through the existing models; it does not add a subject keyword override or blindly replace a confident prediction.
- Pilot M01_hi-Latn gave correct roots but an incomplete general quadratic-formula statement and English prose instead of requested Hinglish. A correct final result did not prove the explanation correct.
- Pilot C01_hi-Latn did not clearly answer K at constant temperature and used confused compression reasoning. Existing pressure/stoichiometry verifiers remain intact; compound equilibrium and prose reasoning limitations from Phase 8 work remain open.
- Pilot B01_hi-Latn claimed 0% recessive offspring and contradicted its own 1:2:1 ratio. The existing deterministic monohybrid solution is preserved in the student pipeline; this raw-model failure was retained, not repaired into the evaluation result.
- Pilot S01_hi-Latn supplied generic sorting instructions instead of requested pass arrays and made a false curriculum exclusion. The student sorting trace still comes from deterministic execution.
- Initial real language-rendering checks kept numerical expressions but mistranslated current/Ohm's law, produced a fragmentary English interpretation, and returned English for Hinglish. Their original evidence is retained. Terminology locking, stricter language rejection and cache invalidation address specific software safeguards; they do not prove general translation improvement. Fresh v3 checks retained current, Ohm's law and I=V/R=12/4=3 A literally in Hindi (10.97 s), but the surrounding Hindi remained awkward and unverified. The English input draft (8.20 s) was still a declarative fragment; v4 now rejects that exact output through the general question-form guard. This is a format safeguard, not semantic validation. The English-only Hinglish rendering was correctly rejected (10.01 s). Raw responses and timings are retained in `fresh_language_v3.json`. Hindi-only unit spellings and complex notation outside the locks may require a manually entered English question with standard scientific symbols.

Reasoning, scientific terminology, unsupported assumptions, intermediate calculations, curriculum relevance and pedagogical quality still require independent review. The existing Phase 8/8B backlog is not closed by multilingual controls, script detection or software-test success. No historical accuracy figure was changed.

## 6. Offline speech-recognition comparison

Only the existing English Vosk backend was exercised here. Other rows are documented capabilities and feasibility assessments, not local WER/latency measurements.

| Candidate | Languages/code switching and scientific vocabulary | CPU/RAM/download | License/integration | Decision |
|---|---|---|---|---|
| Existing Vosk small English | English; current dynamic visual vocabulary. Missing dictionary words are rejected, not guessed. No Hindi claim. | Installed 40-MB vendor download; vendor small-model guidance is roughly 300 MB runtime. Actual readiness/vocabulary/synthetic-audio evidence is saved. | Apache 2.0; current working backend. | Preserve. [Official model list](https://alphacephei.com/vosk/models) |
| Vosk small Hindi 0.22 | Hindi; Hinglish, accents and scientific terms need real recordings and OOV checks. Vendor Hindi WER is not project accuracy. | Approx. 42-MB download; same small-model CPU-oriented design. Local latency/RAM not measured. | Apache 2.0; lowest integration cost, existing audio format/adapter can be extended after approval. | Recommended first bounded Hindi trial, not automatic activation. [Official source/download](https://alphacephei.com/vosk/models/vosk-model-small-hi-0.22.zip) |
| Whisper multilingual tiny/base | Hindi and English among multilingual languages; mixed-language and technical-term quality require local testing. English-only `.en` variants are unsuitable for Hindi. | CPU possible; size/runtime vary. Official VRAM figures must not be represented as CPU-RAM requirements. No local latency measurement. | MIT; new backend and dependencies, audio/silence safeguards must be retained. | Research alternative. [Official implementation](https://github.com/openai/whisper) |
| Faster-Whisper base, CPU int8 | Multilingual Whisper conversion; code switching/scientific words remain unmeasured here. | Base repository lists about 148 MB. Vendor small-model CPU benchmark reports 1,477 MB and 102 s for 13 minutes on a different i7; not a short-command forecast. | MIT code/model card; CTranslate2/CPU dependency compatibility needs approval and isolated checks. | Second candidate if Hindi Vosk vocabulary is inadequate. [Model](https://huggingface.co/Systran/faster-whisper-base), [vendor benchmark](https://github.com/SYSTRAN/faster-whisper) |
| AI4Bharat IndicConformer 600M | 22 scheduled Indian languages; no guarantee of Hinglish or scientific vocabulary. | Float32 parameters alone imply roughly 2.4 GB before runtime overhead (estimate); exact download/runtime/CPU latency not established here. | MIT card but gated access; custom-code/ONNX/torchaudio route is substantially more complex. | Defer on the shared 16-GB CPU system. Review upstream's newer recommendations separately. [Official model card](https://huggingface.co/ai4bharat/indic-conformer-600m-multilingual) |

The native English vocabulary probe loads the already approved model, reports unavailable technical words, and retains unknown-word rejection. Synthetic silence and seeded white noise were tested separately; these are **not real microphone recordings**. No new Hindi microphone accuracy, real noise-robustness result or multilingual voice claim is made. The existing 15-second, 512-KiB and 0.75 confidence safeguards remain unchanged.

## 7. Offline TTS comparison and eventual voice workflow

| Candidate | Capability and footprint | License/limits | Assessment |
|---|---|---|---|
| eSpeak NG | Offline CPU formant synthesis, English/Hindi and many other languages; vendor describes a compact few-MB footprint. Perceptual/technical pronunciation and latency are unmeasured here. | GPL v3; deployment/distribution obligations require review. | Lowest-resource feasibility trial after approval; no installation in this phase. [Official project](https://github.com/espeak-ng/espeak-ng), [languages](https://github.com/espeak-ng/espeak-ng/blob/master/docs/languages.md) |
| Piper Hindi voices | Local neural CPU-oriented synthesis; example Pratham medium ONNX file is about 63.5 MB, plus config/runtime. No local RAM/latency/quality measurement. | Current engine GPL-3.0. Crucially, Pratham's voice card declares dataset **CC BY-NC-SA 4.0**; the repository-level MIT label does not establish unrestricted voice reuse. Product-use permission remains unresolved. | Do not adopt this voice without permission/scope review or a suitable cleared alternative. [Engine](https://github.com/OHF-Voice/piper1-gpl), [voice files](https://huggingface.co/rhasspy/piper-voices/tree/main/hi/hi_IN/pratham/medium), [voice card](https://huggingface.co/rhasspy/piper-voices/blob/main/hi/hi_IN/pratham/medium/MODEL_CARD) |
| AI4Bharat IndicF5 | 11 Indian languages; listed model file about 1.4 GB before dependencies and inference memory. CPU feasibility and latency are not measured here. | MIT model card with gated access; reference-audio rights, terms and dependencies require review. | Defer large synthesis stack. [Official model](https://huggingface.co/ai4bharat/IndicF5) |

The proposed future chain is consented local voice question → selected-language ASR → reviewed interpretation → existing classifiers and scientific checks → explanation/visual → independently selected TTS backend → canonical visual commands. Language selection, speech recognition and synthesis must remain distinct. Mathematical speech rendering needs a deterministic formula/units-to-speech layer; a generic TTS engine reading LaTeX is not adequate validation. Question dictation and spoken answers are not implemented in this phase.

## 8. Hardware and operational cost

The workstation has an Intel Core i7-13620H (10 physical cores/16 logical processors), approximately 16 GB installed RAM and Intel UHD graphics. The runtime snapshot is in `runtime_and_speech.json`; only about 1–1.3 GB was available in some shared-desktop snapshots. That is a transient load measurement, not the full machine capacity. Existing packages include Vosk, Streamlit, PyTorch, Transformers, Matplotlib and RDKit; Whisper, Faster-Whisper, torchaudio and the evaluated TTS packages were not installed.

No additional speech models were downloaded. New text processing adds at most one explicit interpretation call and one optional rendering call; English defaults add neither. Both are bounded and independently cached. Resource-heavy speech models should not be co-loaded with Qwen and multiple development servers without measurement. Proposed model sizes are source documentation, not evidence of successful Windows integration.

## 9. Tests, actual screens and reproduction

| Evidence | Tests | Failures | Errors | Skipped |
|---|---:|---:|---:|---:|
| focused_initial.xml | 34 | 4 | 0 | 0 |
| focused_fixed.xml | 34 | 0 | 0 | 0 |
| regression.xml | 794 | 0 | 0 | 0 |
| final_language_guards.xml | 109 | 0 | 0 | 0 |
| final_terminology.xml | 44 | 0 | 0 | 0 |
| final_ui_initial.xml | 65 | 1 | 0 | 0 |
| final_ui_v3.xml | 65 | 0 | 0 | 0 |
| final_ui.xml | 71 | 0 | 0 | 0 |

The broad affected offline run passed 794 tests. Later targeted guards/terminology/UI runs are overlapping regressions, not additional independent accuracy evidence. The initial focused run's four failures were retained: overlapping unit/expression spans, sentence punctuation in signatures, and test expectations using display names instead of existing canonical aliases. Corrections merged technical spans, excluded terminal sentence punctuation and compared actual canonical target IDs. A later UI regression initially exposed one missing R1 citation lock (64 passed, one failed); adding exact citation-token preservation produced 65 passing tests. The final question-form/UI run passed 71 tests. The broad 794-test run predates these final small guards; the final 71 are an overlapping targeted rerun, not a new broad-suite total. No confidence threshold was lowered.

Coverage includes language hints; Devanagari/Roman text; exact numbers, notation, units, code and URLs; wrong-language rejection; draft approval invalidation; unsupported/ambiguous commands; English compatibility; Unicode controls; voice safety; all supported highlight renderers; PDF/RAG and annotation regressions. The educator workflow and protected evaluation boundaries remain intact.

![Experimental language preferences](01_educational_models/experiments/phase9a_20261130/language_preferences.jpg)

![Hindi input confirmation boundary](01_educational_models/experiments/phase9a_20261130/hindi_controls.jpg)

Run from the Documents repository with the existing configured runtime:

```powershell
Set-Location 'C:\Users\vansh\Documents\Codex\robovaani-model-research'
.\start_bolomedha.ps1 -CheckOnly
.\start_bolomedha.ps1 -Port 8533
```

Use a free port, or open an already running page. `run_benchmark.py --arm full` is resume-safe against the frozen manifest; it does not rerun completed IDs. Do not regenerate the benchmark or alter its prompt to select a preferred result. The benchmark runner's 600-token diagnostic budget is separate from production inference settings.

## 10. Exact source changes and preserved components

- `01_educational_models/src/branding.py`
- `01_educational_models/src/unified_classifier_app.py`
- `01_educational_models/src/visual_learning/engine.py`
- `01_educational_models/src/visual_learning/maths.py`
- `01_educational_models/src/visual_learning/visual_commands.py`
- `01_educational_models/src/visual_learning/visual_interaction_ui.py`
- `01_educational_models/src/multilingual/commands.py`
- `01_educational_models/src/multilingual/config.py`
- `01_educational_models/src/multilingual/streamlit_ui.py`
- `01_educational_models/src/multilingual/terminology.py`
- `01_educational_models/src/multilingual/text.py`
- `01_educational_models/src/multilingual/translation.py`
- `01_educational_models/src/multilingual/__init__.py`
- `tests/test_multilingual_phase9a.py`
- `README.md`
- `BOLOMEDHA_DEVELOPER_GUIDE.md`
- `BOLOMEDHA_PHASE9A_MULTILINGUAL_REPORT.md`

Generated evidence, original benchmark questions, responses, logs, scripts, source snapshots, metrics and diagrams are under `01_educational_models/experiments/phase9a_20261130/`. Exact changed-source hashes and unchanged-source count are in `final_source_inventory.json`. Existing classification, inference policy, answer generation/verification, Ollama settings, speech backend, RAG/PDF, annotation and training implementation files outside the listed changes retain their starting source hashes. No trained checkpoints or protected datasets were written. This is not a new full cryptographic audit of large model assets.

## 11. Remaining limitations and Phase 9B recommendation

1. Arrange qualified bilingual review of question equivalence, reasoning, technical terms and pedagogy. The 150 drafts are not gold and must not enter classifier/LLM training or educator-approved test splits automatically.
2. Keep confirmed English interpretation and original scientific uncertainty visible. Current Qwen Hindi/Hinglish generation is too unreliable for autonomous multilingual teaching; literal preservation is insufficient for semantic correctness. Retain unresolved Phase 8/8B reasoning issues.
3. Add educator-reviewed deterministic localized explanations for supported solvers, then assess general translation separately. Establish frozen development and independent educator test families before model/prompt selection.
4. With explicit approval, first trial official Vosk small Hindi (42 MB) in a separate directory. Validate model vocabulary, format compatibility, real microphone commands across subjects, silence/noise, accents, code switching and false acceptance. Preserve English rollback and unknown-speech rejection.
5. If that trial is insufficient, request approval for Faster-Whisper base CPU-int8 and isolated dependencies. Measure actual latency/RAM/word errors before choosing a backend. Do not infer Hindi/Hinglish quality from advertised language coverage.
6. Evaluate a cleared offline TTS option only after approval, with formula/units speech rules, consent and voice-specific rights. Piper Pratham's noncommercial/share-alike condition is an unresolved product-use gate; do not rely on repository metadata alone.
7. Complete partial interface localization and future regional-language adapters only after separate language-specific evaluation. Full K-12 coverage, multilingual microphone tutoring and independently verified Hindi educational accuracy are not current capabilities.

Stop point: architecture, safe text improvements, full raw-model evidence and regressions are prepared for independent review. Additional ASR/TTS downloads, major dependency installation, training, model promotion, deployment, publishing, commits and pushes were not performed.


## 12. Final browser verification on 1 December

The prior localhost server was unavailable at the start of the final continuation. Only the Documents application was restarted on port 8533; its health endpoint returned HTTP 200 `ok`. The complete 150-record benchmark was not rerun. `start_bolomedha.ps1 -CheckOnly` passed with the existing Python runtime, installed dependencies and English Vosk directory.

In the real browser, `मानव मस्तिष्क का चित्र दिखाओ।` produced the local interpretation `Draw the image of human brain.` Solving remained disabled until this test interpretation was reviewed and confirmed. This software test confirmation is not a gold-label or educator approval. The actual result was Biology / Neural Control and Coordination / Easy, 93.5% subject confidence, with the existing lateral brain atlas.

The Hindi typed commands `प्रमस्तिष्क को हाइलाइट करो।`, `सभी हाइलाइट हटाओ।` and `अनुमस्तिष्क को ज़ूम करो।` reported Highlighted: Cerebrum, Highlights cleared, and Zoomed to: Cerebellum respectively. Visual inspection confirmed the cerebrum selection outline and its removal. The non-empty 2,361-character solution DOM section remained identical after highlighting, downloads and clearing. This is a typed-command browser check, not speech recognition. The earlier instrumented five-subject application tests establish the zero-extra-Ollama interaction count; browser state alone is not a call profiler.

Actual browser downloads completed to the local Downloads folder for both `BoloMedha_anatomy.png` (481,400 bytes) and `BoloMedha_anatomy.svg` (439,182 bytes). Copies, integrity checks and hashes are retained as `browser_highlighted_brain.*` and `final_browser_evidence.json`. All five subjects' PNG/SVG renderer and download-control checks were performed through the actual application test harness; only this brain sample was downloaded through the browser in this final check.

Switching the interface to हिन्दी retained the original question, classification, answer and visual state. The question label and primary/reset buttons rendered in Devanagari, while ASR remained English and TTS unavailable. Detailed scientific labels and much explanatory interface text remain English.

The live answer was still generic and included the awkward note “None, as the structures and their functions are provided in the validated facts.” It also described the drawing as completed. This multilingual phase does not establish complete answer correctness or fix the existing educational explanation/uncertainty-formatting backlog. No unrelated anatomy or answer-generator code was changed to hide these observations.

![Hindi interface preferences in the actual application](01_educational_models/experiments/phase9a_20261130/phase9a_hindi_preferences.jpg)

![Brain highlight selected with a Hindi typed command](01_educational_models/experiments/phase9a_20261130/phase9a_hindi_highlight.jpg)

![The same brain after clearing highlights](01_educational_models/experiments/phase9a_20261130/phase9a_hindi_cleared.jpg)


The final optional Hindi-explanation button was also exercised with real local inference. The UI returned: “Language rendering was unavailable or failed preservation checks. Use the original English answer.” The exact internal failure reason was not exposed by the student UI, so this is recorded as an unavailable/rejected rendering, not a proven particular scientific mismatch. No successful translation or Hindi educational accuracy is claimed for this attempt. The original English answer and atlas remained visible; no retry was used to replace the failure with a preferred outcome. The final browser snapshot and fallback screenshot are retained.

![Actual fallback after the optional Hindi rendering attempt](01_educational_models/experiments/phase9a_20261130/phase9a_hindi_rendering_fallback.jpg)


## 13. Saved-checkpoint completion

The Documents repository, current source hashes, frozen manifest, all 150 unique response IDs, previous test results and latest server logs were inspected before changes. Neither the complete benchmark nor the five-subject pre-development work was repeated. `resume_checkpoint_hashes.json` and `resume_final_statistics.json` prove the raw responses, question file, manifest, pilot observations and earlier metrics stayed byte-for-byte unchanged. This completion uses the saved observations only; no classifier or model inference is required to calculate its statistics.

### Completed question-form guard

The earlier guard accepted action words anywhere in a sentence, allowing declarative text such as “We calculate the current as 3 A.” It also checked newly generated drafts but did not validate question form again after editing. The final guard requires a question/request clause, supports a premise followed by a task and numbered multipart requests, ignores code/quoted output/URLs/formulas as evidence of a request, and rejects obvious fragments. The reviewed draft is checked on every rerun; invalid scientific signatures or missing question form disable confirmation and prevent solving. Cache revision is `phase9a-20261201-v5-edited-question-form`.

This is deliberately a conservative format check, not a grammar model or semantic-equivalence verifier. It can reject valid unusual phrasing and cannot prove that a translated question retains negation, conditions, requested quantities or scientific meaning. Student review remains mandatory, and does not make a question educator-approved gold.

The first focused resumed regression had 81 passes and one failure: removing a code prefix exposed “is the output” and falsely treated it as a question. A non-prose sentinel fixed that edge case. The failed XML is retained. The corrected run passed **82 tests**, with zero failures/errors/skips, covering the multilingual boundary, actual Streamlit controls, branding and universal visual UI. The prior **794-pass broad run** and **71-pass final run** remain historical evidence; these counts overlap and must not be added together or described as educational accuracy. The full broad suite was not rerun because the resumed source changes are limited to the question-form boundary and its tests.

### Final overall statistics from the existing 150 records

Active subject agreement: **103/150 (68.67%)**. Raw DistilBERT subject agreement: **94/150 (62.67%)**. Aggregate active-routing macro precision/recall/F1: **0.860 / 0.687 / 0.715**. These are agreements with provisional AI-authored labels across 50 correlated families, not independent educator-verified accuracy.

Chapter agreement: **66/144 (45.83%)** among mapped references. Conditional on a correct routed subject: **66/97**. Difficulty agreement, normalizing capitalization only: **75/150** against provisional easy/moderate/tough labels. Difficulty is rubric-dependent; no qualified difficulty evaluation is implied.

**117 complete JSON responses; 33 failed responses, all 33 truncations.** A complete JSON object is not a correct answer. The existing conservative final-number screen matched **31/39** assessable cases; this cannot establish overall answer correctness, units, reasoning quality or correctness of every requested result. There are zero independently educator-approved reference answers. Educational accuracy, comprehension, pedagogy, hallucination rate and translation equivalence therefore remain unestablished.

Overall mean total latency: **259.57 s**; overall median: **39.76 s**. All 150 timings and the extreme observation are included in both calculations.

### Language-wise diagnostics

| Language | Active subject agreement | Complete JSON | Failed / truncated | Narrow numeric matches / checked | Expected language hint / complete | Mean total s | Median total s |
|---|---:|---:|---:|---:|---:|---:|---:|
| English | 47/50 (94.0%) | 33 | 17 / 17 | 8/9 | 33/33 | 53.18 | 39.53 |
| Hindi | 12/50 (24.0%) | 35 | 15 / 15 | 11/14 | 33/35 | 61.16 | 49.37 |
| Hinglish | 44/50 (88.0%) | 49 | 1 / 1 | 12/16 | 5/49 | 664.37 | 30.43 |

Language hints measure script/curated Roman-Hindi markers, not fluency or educational intent. The production confirmed-English pathway is separate from this direct-language raw-model benchmark. The diagnostic token budget is 600; the unchanged production generation limit and the separate bounded translation budget must not be conflated with it.

### Subject-wise diagnostics, pooling the three language variants

| Reference subject | Routing matches / n | Precision | Recall | F1 | Exact chapter / mapped | Complete JSON | Truncated | Narrow numeric matches / checked | Mean total s | Median total s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Mathematics | 29/30 | 0.392 | 0.967 | 0.558 | 20/24 | 26 | 4 | 4/7 | 42.49 | 32.91 |
| Physics | 20/30 | 0.909 | 0.667 | 0.769 | 13/30 | 24 | 6 | 12/16 | 41.70 | 32.88 |
| Chemistry | 20/30 | 1.000 | 0.667 | 0.800 | 11/30 | 19 | 11 | 9/10 | 1099.41 | 42.16 |
| Biology | 18/30 | 1.000 | 0.600 | 0.750 | 13/30 | 24 | 6 | 3/3 | 58.57 | 45.05 |
| Computer Science | 16/30 | 1.000 | 0.533 | 0.696 | 9/30 | 24 | 6 | 3/3 | 55.68 | 46.47 |

Mathematics' high recall coexists with low precision because other subjects were frequently routed into Mathematics, particularly for Devanagari input. A high single-class recall or precision in these small provisional samples must not be marketed as subject accuracy.

| Reference subject | English subject matches | Hindi subject matches | Hinglish subject matches |
|---|---:|---:|---:|
| Mathematics | 9/10 | 10/10 | 10/10 |
| Physics | 10/10 | 0/10 | 10/10 |
| Chemistry | 10/10 | 0/10 | 10/10 |
| Biology | 9/10 | 0/10 | 9/10 |
| Computer Science | 9/10 | 2/10 | 5/10 |

### Eight-hour outlier retained

`C10_hi-Latn` took **31516.40 seconds (8.75 hours; about 8 h 45 min)**. The record assigns **31503.20 s** to routing/review, including **2181.76 s** chapter review and **29321.39 s** difficulty review. Raw answer generation took **13.14 s**. Thus the observation must not be described as eight hours of Qwen answer generation. The evidence does not establish whether system sleep, scheduling, a blocked review request or another interruption caused the elapsed interval; it is not a measure of continuous CPU work. No observation was removed or replaced. Means and medians are both retained to make its effect visible.

### Live Hindi/Hinglish continuation

The new build runs on localhost port 8534, leaving the earlier 8533 page/session available. The local Ollama inventory confirmed the existing `qwen2.5:3b` Q4_K_M model; no model, threshold or inference configuration was changed. Browser attempts use new development probes, not training or protected test records. Results, including unavailable/rejected interpretations, are retained separately from the frozen 150-item benchmark. A citation token/link inside a probe tests byte preservation only; it does not make that link retrieved evidence or establish that its content supports a generated answer.

Three attempts were initially unavailable/rejected: Hindi and Hinglish root requests containing `y = x² − 9` and `[R1](https://docs.sympy.org/latest/modules/solvers/solvers.html)`, and the Hinglish terminology request “Ohm's law explain karo. I=V/R ka meaning batao.” No confirmation or solve path appeared for these attempts. The student UI does not expose the exact internal exception, so the reason cannot be assigned specifically to model timeout, question form, notation locks, citation locks or language checks from the browser alone. These are real integration failures, not successful multilingual tutoring. Unit tests establish byte preservation/rejection mechanics; they do not turn these failed live attempts into passes.

The separate Hindi request `मानव हृदय का चित्र दिखाओ।` produced `Draw the picture of a human heart.` The original request remained visible. Editing the draft to `We draw the picture of a human heart.` visibly disabled confirmation and solving; restoring the original imperative restored an unchecked confirmation control. This directly verifies the completed edit guard without a second Qwen interpretation request. The continuation's final answer/visual observations are recorded below.

### Files and next steps

Resumed production edits: `01_educational_models/src/multilingual/translation.py`, `01_educational_models/src/multilingual/streamlit_ui.py`, `01_educational_models/src/multilingual/config.py`. Regression additions: `tests/test_multilingual_phase9a.py`. This report was completed and new evidence/statistical scripts, JSON, XML and screenshots were saved under the existing `01_educational_models/experiments/phase9a_20261130/` folder. The complete Phase 9A source inventory remains in section 10; the resumed hashes are in `resume_source_inventory.json`.

Recommended next work: obtain bilingual educator review of question intent and answer semantics; improve bounded rejection diagnostics; assess deterministic localized explanations; retain all Phase 8 reasoning issues; and measure a separately approved Hindi ASR pilot before making multilingual microphone claims. Additional speech/TTS downloads require explicit approval. Existing English Vosk and its limits remain unchanged. Do not promote these development probes into gold or training data.


### Completed live outcomes for the saved-checkpoint continuation

Five distinct interpretation attempts were made once each: four were unavailable/rejected and one produced an accepted test draft. The separate Hinglish request `Human heart ka diagram dikhao.` was also unavailable/rejected. These small development probes are not a new accuracy benchmark; they demonstrate current integration limitations and are not mixed into the frozen 150 records.

The confirmed Hindi heart request completed as Biology / Body Fluids and Circulation / Easy (75.7% uncalibrated subject confidence), with the existing detailed heart visual. The typed Hinglish command `Mitral valve ko highlight karo.` highlighted the registered mitral region; `Saare highlights hatao.` cleared it. The non-empty 2,227-character solution DOM section remained exactly identical after both actions. These are typed commands, not microphone verification. Prior instrumented tests, rather than DOM inspection alone, establish zero additional model calls for such interactions.

The newly exercised optional Hinglish explanation returned “Language rendering was unavailable or failed preservation checks. Use the original English answer.” The English answer and visual remained visible. There was one rendering attempt, with no retry/best-of selection. The previous live Hindi rendering failure is retained in section 12. Neither optional rendering is certified as scientifically or linguistically correct. Citation-bearing attempts were blocked; only automated preservation mechanics passed, so live citation-preserving translation must not be advertised as validated.

The live English heart explanation also said “a central cavity (the ventricles)” and displayed “None, as the description is based on standard anatomical knowledge.” The first description is misleading about distinct heart chambers; the latter is an awkward uncertainty artifact. The visual's separately selected mitral-valve notes remained correctly structured and distinguished the valve's location and function. This does not certify the full generated explanation. These answer-quality issues remain in the Phase 8 backlog and were not hidden or patched with question-specific rules.

![Completed edited-question guard in the actual browser](01_educational_models/experiments/phase9a_20261130/resume_edited_guard.jpg)

![Mitral valve selected by the typed Hinglish command](01_educational_models/experiments/phase9a_20261130/resume_hinglish_highlight.jpg)

![Actual Hinglish rendering fallback](01_educational_models/experiments/phase9a_20261130/resume_hinglish_rendering.jpg)

Phase 9A implementation/evidence work is complete for review; reliable autonomous multilingual tutoring is not established. The next UI phase may improve presentation but must preserve these safeguards, experimental labels, failed observations and educational limitations. No additional speech/TTS models were downloaded, no model training or promotion was performed, and the original OneDrive repository was not modified.
