from pathlib import Path
import json,hashlib,statistics,xml.etree.ElementTree as ET,ast
E=Path(__file__).parent;D=E.parents[2];S=E.parents[1]/'src'
m=json.loads((E/'full_metrics.json').read_text('utf-8'))
assert m['n']==150
pre=json.loads((E/'predevelopment.json').read_text('utf-8'))
post=json.loads((E/'postdevelopment/predevelopment.json').read_text('utf-8'))
runtime=json.loads((E/'runtime_and_speech.json').read_text('utf-8'))
before=json.loads((E/'source_before.json').read_text('utf-8'))
changed=[k for k,v in before.items() if hashlib.sha256((D/k).read_bytes()).hexdigest()!=v]
new=[p.relative_to(D).as_posix() for p in (S/'multilingual').glob('*.py')]
for k in changed+new:ast.parse((D/k).read_text('utf-8'))
files=changed+new+['tests/test_multilingual_phase9a.py','README.md','BOLOMEDHA_DEVELOPER_GUIDE.md','BOLOMEDHA_PHASE9A_MULTILINGUAL_REPORT.md']
(E/'final_source_inventory.json').write_text(json.dumps(dict(changed=changed,new=new,unchanged_source_count=len(before)-len(changed),sha256={k:hashlib.sha256((D/k).read_bytes()).hexdigest() for k in changed+new}),indent=2),encoding='utf-8')
names={'en':'English','hi':'Hindi','hi-Latn':'Hinglish'}
metrics_rows=[];chap_rows=[];quality_rows=[];subject_rows=[]
for language,v in m['per_language'].items():
 metrics_rows.append(f"| {names[language]} | {v['n']} | {v['raw_subject_agreement']:.1%} | {v['active_subject_agreement']:.1%} | {v['active_subject_macro_precision']:.3f} | {v['active_subject_macro_recall']:.3f} | {v['active_subject_macro_f1']:.3f} |")
 c=v['chapters'];chap_rows.append(f"| {names[language]} | {c['exact_matches']}/{c['mapped']} | {c['represented_matches']}/{c['represented']} | {c['correct_subject_chapter_matches']}/{c['correct_subject_n']} | {c['chapter_errors_with_subject_error']}/{c['chapter_errors']} |")
 quality_rows.append(f"| {names[language]} | {v['completed_answers']}/{v['n']} | {sum(v['errors'].values())} | {v['qwen_subject_matches_complete']}/{v['completed_answers']} | {v['numeric_screen']['matches']}/{v['numeric_screen']['checked']} | {v['expected_language_hint_matches']}/{v['completed_answers']} | {v['total_median_seconds']:.2f} | {v['total_mean_seconds']:.2f} |")
 for subject,p in v['per_subject'].items():
  c=v['per_subject_chapter'][subject]
  subject_rows.append(f"| {names[language]} | {subject} | {p['precision']:.3f} | {p['recall']:.3f} | {p['f1']:.3f} | {p['support']} | {c['exact_matches']}/{c['n']} |")
tests=[]
for name in ('focused_initial.xml','focused_fixed.xml','regression.xml','final_language_guards.xml','final_terminology.xml','final_ui.xml'):
 p=E/name
 if not p.exists():continue
 suites=list(ET.parse(p).getroot().iter('testsuite'))
 counts={k:sum(int(x.get(k,0)) for x in suites) for k in ('tests','failures','errors','skipped')}
 tests.append('| '+name+' | '+' | '.join(str(counts[k]) for k in counts)+' |')
pretable=[]
for a,b in zip(pre,post):
 info=b['result']['classification'];i=b.get('interaction',{})
 pretable.append(f"| {a['subject_expected']} | {info['subject']} / {info['chapter']} / {info['difficulty']} | {a.get('visual',{}).get('status')} → {b.get('visual',{}).get('status')} | {i.get('selected')} → {i.get('clear_selected')} | {i.get('zoom')}% | {i.get('extra_ollama_calls')} |")
outlier=m['latency_outliers'][0]
report='''# BoloMedha — Phase 9A: Multilingual Intelligent Tutoring

Evidence collection began 30 November 2026 and continued on 1 December 2026, Asia/Kolkata. Working repository: `C:\\Users\\vansh\\Documents\\Codex\\robovaani-model-research`. The original OneDrive repository remains protected. This is a development prototype and evaluation, not a release.

## 1. Executive assessment

The guarded multilingual text architecture is implemented. English remains the established scientific workflow. Hindi/Hinglish input requires a student-confirmed English interpretation before the existing classifiers, solvers, scientific checks, RAG/PDF context and visuals run. A separate optional preferred-language rendering preserves locked scientific content and terminology, while keeping the original English answer and its uncertainty visible. Routine multilingual typed visual commands resolve to existing canonical regions without Qwen inference.

**Direct Qwen multilingual educational reliability is not established.** The full frozen 150-item development benchmark was executed, retaining failures and truncations. Its references and translations are original AI-authored development material, not educator-approved gold. The benchmark is not evidence of general production accuracy. Hindi microphone recognition, voice question dictation, TTS and other regional-language tutoring remain unavailable. No new models or major dependencies were downloaded or installed.

## 2. Existing application verification

Both the before and after checks ran the actual student application with Streamlit AppTest, real checkpoint loading and local Ollama. They were not mocked classifier/answer tests and were not microphone tests. Exact user-requested questions are retained in `predevelopment.json` and `postdevelopment/predevelopment.json`.

| Subject | After classification | Visual before → after | Selected IDs → cleared | Zoom | Extra Ollama calls during interactions |
|---|---|---|---|---:|---:|
'''+ '\n'.join(pretable)+'''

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

The raw-Qwen probe is deliberately separate from student deterministic contracts and correction: it requests concise educational JSON and an explanation language. Its settings are qwen2.5:3b, temperature 0, seed 42, context 4096 and **600 generation tokens for this diagnostic only**. Production generation remains at its existing limit. This budget and the probe schema can materially affect truncation; these figures are not a benchmark of an unconstrained model or the full guarded production answer pipeline. Active routing, including its existing chapter/difficulty reviews, is recorded separately for every item.

### Subject agreement with provisional author labels

| Language | n | Raw DistilBERT agreement | Active routing agreement | Macro precision | Macro recall | Macro F1 |
|---|---:|---:|---:|---:|---:|---:|
'''+ '\n'.join(metrics_rows)+'''

### Chapter agreement and propagation

| Language | Exact expected chapter | Among represented candidate labels | Conditional on correct subject | Chapter errors also having a subject error |
|---|---:|---:|---:|---:|
'''+ '\n'.join(chap_rows)+'''

All fractions use the denominators shown. These are exact-label agreements, not educator-verified accuracy. Unmapped chapter references are excluded from chapter denominators; missing candidate coverage is not silently relabelled. The conditional measure is an observational subset, not an oracle-correct-subject rerun.

### Answer and language diagnostics

| Language | Complete JSON answers | Errors/truncations | Qwen subject matches / complete | Isolated final numeric matches / checked | Expected language-hint matches / complete | Median total seconds | Mean total seconds |
|---|---:|---:|---:|---:|---:|---:|---:|
'''+ '\n'.join(quality_rows)+f'''

The largest wall-time observation is **{outlier['id']}: {outlier['seconds']:.2f} s**. It spans an overnight wall-time interruption; its precise cause was not established. It is retained in the data and means. Median latency is also reported; no latency improvement is inferred from warmer models, differing desktop load or excluding this outlier. Chapter/difficulty timing, answer timing and Ollama metadata are preserved per item. These are observed desktop latencies, not a controlled hardware throughput certification.

The numeric screen assesses only one isolated final numerical token against a fixed reference. It excludes percentages, multiple numerical results and symbolic final expressions when they cannot be assessed safely. It does not verify units, all intermediate steps, reasoning or interpretation. The original diagnostic numeric fields are preserved; `scored_observations.json` provides the stricter explicit rescore. Script/lexical hints do not establish fluency or comprehension. Complete JSON is not correctness. Qualified bilingual educator evaluations: **zero**.

### Per-subject details

| Language | Subject | Precision | Recall | F1 | Support | Exact chapter / mapped |
|---|---|---:|---:|---:|---:|---:|
'''+ '\n'.join(subject_rows)+'''

![Active routing confusion matrices against provisional labels](01_educational_models/experiments/phase9a_20261130/subject_confusions.png)

## 5. Observed weaknesses and reliability interpretation

- Hindi probes frequently route to Mathematics despite belonging to other subjects. High softmax confidence is not evidence of multilingual comprehension. The safe prototype routes a confirmed English interpretation through the existing models; it does not add a subject keyword override or blindly replace a confident prediction.
- Pilot M01_hi-Latn gave correct roots but an incomplete general quadratic-formula statement and English prose instead of requested Hinglish. A correct final result did not prove the explanation correct.
- Pilot C01_hi-Latn did not clearly answer K at constant temperature and used confused compression reasoning. Existing pressure/stoichiometry verifiers remain intact; compound equilibrium and prose reasoning limitations from Phase 8 work remain open.
- Pilot B01_hi-Latn claimed 0% recessive offspring and contradicted its own 1:2:1 ratio. The existing deterministic monohybrid solution is preserved in the student pipeline; this raw-model failure was retained, not repaired into the evaluation result.
- Pilot S01_hi-Latn supplied generic sorting instructions instead of requested pass arrays and made a false curriculum exclusion. The student sorting trace still comes from deterministic execution.
- Initial real language-rendering checks kept numerical expressions but mistranslated current/Ohm's law, produced a fragmentary English interpretation, and returned English for Hinglish. Their original evidence is retained. Terminology locking, stricter language rejection and cache invalidation address specific software safeguards; they do not prove general translation improvement. Current fresh checks and browser observations are recorded separately.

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
'''+ '\n'.join(tests)+'''

The broad affected offline run passed 794 tests. Later targeted guards/terminology/UI runs are overlapping regressions, not additional independent accuracy evidence. The initial focused run's four failures were retained: overlapping unit/expression spans, sentence punctuation in signatures, and test expectations using display names instead of existing canonical aliases. Corrections merged technical spans, excluded terminal sentence punctuation and compared actual canonical target IDs. No confidence threshold was lowered.

Coverage includes language hints; Devanagari/Roman text; exact numbers, notation, units, code and URLs; wrong-language rejection; draft approval invalidation; unsupported/ambiguous commands; English compatibility; Unicode controls; voice safety; all supported highlight renderers; PDF/RAG and annotation regressions. The educator workflow and protected evaluation boundaries remain intact.

![Experimental language preferences](01_educational_models/experiments/phase9a_20261130/language_preferences.jpg)

![Hindi input confirmation boundary](01_educational_models/experiments/phase9a_20261130/hindi_controls.jpg)

Run from the Documents repository with the existing configured runtime:

```powershell
Set-Location 'C:\\Users\\vansh\\Documents\\Codex\\robovaani-model-research'
.\\start_bolomedha.ps1 -CheckOnly
.\\start_bolomedha.ps1 -Port 8533
```

Use a free port, or open an already running page. `run_benchmark.py --arm full` is resume-safe against the frozen manifest; it does not rerun completed IDs. Do not regenerate the benchmark or alter its prompt to select a preferred result. The benchmark runner's 600-token diagnostic budget is separate from production inference settings.

## 10. Exact source changes and preserved components

'''+ '\n'.join('- `'+p+'`' for p in files)+'''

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
'''
(D/'BOLOMEDHA_PHASE9A_MULTILINGUAL_REPORT.md').write_text(report,encoding='utf-8')
print('Wrote report:',D/'BOLOMEDHA_PHASE9A_MULTILINGUAL_REPORT.md')
