# BoloMedha developer and user guide

**BoloMedha: India's Multilingual Voice AI-Powered Intelligent Tutoring Platform for K-12 Students**

Speak. Explore. Understand.

Active development guide, 30 November 2026. Former project name: RoboVaani. Historical reports retain their original names and claims. This is an engineering prototype, not a release or a complete K-12 curriculum.

## Start the existing installation

Run in PowerShell:

```powershell
Set-Location 'C:\Users\vansh\Documents\Codex\robovaani-model-research'
.\start_bolomedha.ps1 -CheckOnly
.\start_bolomedha.ps1 -Port 8530
```

If the page is already running, open http://127.0.0.1:8530/ instead. Choose a free port otherwise. Keep the PowerShell window running. `start_robovaani.ps1` remains a compatible launcher. Neither launcher installs software or downloads weights.

For an existing compatible installation on another machine, supply `-PythonPath` and `-VoskModelDir`. Runtime requirements remain in the repository's requirements files: Streamlit, PyTorch/Transformers and fitted classifier dependencies, local Ollama, SymPy, Matplotlib, RDKit, the existing SVG renderer, and optional Vosk with an approved local model. Do not install GPU training packages into the student runtime. Do not automatically download missing models.

This workstation uses the existing isolated Python 3.12 runtime. The wrapper checks Streamlit, Vosk, Matplotlib, RDKit and resvg availability and the local speech model. The configured Ollama model remains `qwen2.5:3b`; keep the existing settings and classifier checkpoints.

For the educator dashboard, using the same runtime:

```powershell
$pythonPath = Join-Path $env:USERPROFILE '.codex\visualizations\2026\10\21\01a15ef0-828a-7b22-a623-81c0e1ab513b\phase7_multimodal_20261118\runtime\Scripts\python.exe'
& $pythonPath -B '01_educational_models\src\run_app.py' --app educator --check
& $pythonPath -B '01_educational_models\src\run_app.py' --app educator --port 8502
```

The educator dashboard uses the existing pinned release and SQLite storage. Registration and review have real persistence; demonstrations must use a separate database via `ROBOVAANI_ANNOTATION_DB`, and must never invent educator approvals. Local reviewer identity remains self-declared.

## Architecture and daily development

The student app is `01_educational_models/src/unified_classifier_app.py`; the educator app is `annotation_dashboard.py`. `branding.py` owns the current display identity and exported image names. `workflow.py` preserves question/result/session state. `classification.py` loads the existing subject, chapter and difficulty classifiers and uses the existing review policy. `answer_generator.py` uses deterministic contracts where supported, otherwise local Qwen, with bounded correction and honest verification scope. `visual_learning/` renders validated diagrams and manages visual selection. The universal visual command interface delegates to the unchanged local Vosk adapter. Optional licensed curriculum RAG and local PDF workflows remain separate bounded context sources.

The project includes in-house fitted/fine-tuned classifiers and an externally pretrained Qwen model. Rebranding changes no accuracy evidence, label provenance, training eligibility or checkpoint. Software test pass rates are not educational accuracy. Retain review warnings when a classifier, answer or visual is uncertain.

Keep legacy Python imports, repository paths, `ROBOVAANI_*` configuration keys, license identifiers and cache/session protocols. Do not rename model/data files. Use `BoloMedha` in new student-facing text and `BOLOMEDHA_` for new reports. Historical experiment snapshots, training prompt versions and reports remain reproducible records of the former name. Any future training prompt change requires an explicit new experiment version.

## Student workflow and mentor demonstration

Enter the complete question, including numerical inputs and any essential diagram context. Choose **Classify & Generate Answer**. Read the classification warnings, concept, steps, final answer and verification scope. Inspect **Visual Explanation** when supported. Open **Voice and typed visual commands** to see the active visual and available elements. A typed command is a UI test, not evidence of microphone recognition. Record actual speech only with user microphone permission; inspect its transcript and status. Limits remain 15 seconds and 512 KiB; no external speech API is used.

| Subject | Demonstration question | Interaction |
|---|---|---|
| Mathematics | Plot y=x^2-4 with roots and tangent at x=1. | Highlight the vertex; clear highlights. Roots are -2 and 2; tangent is y=2x-5. |
| Physics | Draw the parallel circuit of 6 ohm and 3 ohm resistors across a 12 V power supply. | Highlight resistor R1. Expect 2 ohm, 6 A total, 2 A and 4 A branches. |
| Chemistry | Draw ethanol and highlight the hydroxyl group. | Use the available functional-group element, then download PNG/SVG. |
| Biology | Draw the human heart and highlight the mitral valve. | Select the validated valve region; read its location and function. |
| Computer Science | Visualize bubble sort for [5,2,8,1,3]. | Move the pass slider; highlight the smallest element in the active frame. |

These are demonstration expectations, not new measured accuracy. Brain atlas views and detail availability depend on the validated asset; outstanding anatomical quality review is not closed by this branding task. PDF figures and arbitrary images without registered geometry do not support reliable object highlighting.

## Languages: current capability and product vision

| Area | Current implementation | Limit |
|---|---|---|
| Interface and local teaching references | English; experimental Hindi/Hinglish core controls | Teaching references and most detailed notices remain English; no regional-language curriculum validation |
| Offline speech | Vosk small US-English model, current visual vocabulary | No Hindi/regional-language model configured; accents and technical words can be rejected |
| Qwen answers | Existing English generation/verification plus a separate experimental language renderer | Hindi/Hinglish meaning is not independently verified; keep the English answer visible |
| Translation | Local bounded interpretation/rendering with immutable technical spans and terminology | English interpretation requires confirmation; original scientific uncertainty is retained; no semantic-equivalence guarantee |
| PDF learning | Existing local text extraction and English-oriented retrieval | No newly implemented regional OCR, translation or multilingual retrieval evaluation |

Next development requires explicit language selection, approved local speech models, curated aliases, script/font handling, language-aware retrieval and verification, and independently reviewed educational and microphone tests per language. Do not infer multilingual readiness from the official title or the base model's advertised capabilities.

## Troubleshooting and next development cycle

Use `-CheckOnly` before launching. If a port is occupied, reuse the known page or choose a free port. Check local Ollama readiness independently; deterministic supported calculations can remain available during generation failures. Missing speech configuration leaves the typed fallback; the launcher asks for an existing model and never downloads one. Keep the original OneDrive repository protected.

The next priorities remain independently reviewed answer quality, completion of pending five-subject microphone acceptance, anatomical asset review, and verified educator data. Phase 9A text features remain experimental; Hindi microphone support, speech synthesis and regional-language expansion require a separately approved Phase 9B. No release, model promotion, deployment, commit or push is part of this rebranding.


## Phase 9A experimental text workflow

Open **Language preferences / भाषा प्राथमिकताएँ**. Input, explanation, interface, recognition and synthesis preferences are independent. For Hindi/Hinglish input choose **Prepare English interpretation**, check or edit the draft, and confirm its meaning before solving. A changed draft requires new confirmation. The original question remains in the input. The original English answer retains its verification notices; **Generate preferred-language explanation** creates a separately labelled, unverified language rendering. Failure leaves English available. Highlighting and zoom do not invoke language generation.

Try **केंद्रक को हाइलाइट करो।** on a plant-cell visual or **Cerebellum par zoom karo.** on a supported brain view. The target must exist in the current registry. English Vosk recording still expects English commands; these typed examples do not establish Hindi microphone support. No additional models or dependencies were installed. See [Phase 9A report](BOLOMEDHA_PHASE9A_MULTILINGUAL_REPORT.md) for measured benchmark results and failure cases.


## Universal learning diagrams and voice

The student answer view prefers the existing specialist diagram when available. Other successful answers show a reading sequence built from the displayed explanation. Its connections indicate reading order only. The sequence is not a validated scientific diagram.

Question and follow-up dictation reuse the optional local English Vosk recognizer. Install the optional package with `python -m pip install -r requirements-voice.txt` and set `ROBOVAANI_VOSK_MODEL_DIR` to the absolute path of an existing compatible English Vosk model. The app does not download a model. Microphone controls remain restricted to the local application. Review the transcript before submitting.

Answer playback uses an installed local speech voice. Windows uses System.Speech and other platforms require `espeak-ng` on the executable path. A matching English or Hindi voice must be available. Hinglish synthesis is currently unavailable. Prepare audio in the answer panel, then use the browser player to play, pause, resume or replay. If a matching voice is unavailable, the app reports that limitation.

## Universal tutor

The student workflow sends questions directly to the configured local Ollama model. Classification and the original specialist solution route are available under Optional specialist tools and do not gate answers. Use the existing Ollama configuration to select a model and start the local service before launching Streamlit.

Follow-ups retain a bounded session conversation. Voice dictation and playback continue to use the existing local speech components. Generated visual plans select excerpts from the displayed answer. Specialist diagrams retain their existing validated renderers. General diagrams illustrate answer content and do not validate scientific claims or calculations.

Local notes and uploaded documents remain optional. Their existing permission checks apply, and uploaded-document mode requires supporting excerpts. Model answers can be incorrect and should be reviewed for important work.

Run opt-in live checks with `python -B tests/live_universal_tutor.py` while Ollama is running. These checks exercise actual generation and SVG rendering. Review the printed answers for factual accuracy.

## Factual reliability

The universal tutor searches a small local collection of original, source-attributed concept summaries in
`01_educational_models/rag_resources/tutor_concepts_v1.json`. Retrieval uses lexical relevance and may
abstain. It does not establish that every generated claim follows from a source. The existing optional
curriculum and uploaded-document modes retain their own permission checks. Training and protected
evaluation CSVs are not used as evidence.

Supported checks cover explicit arithmetic, linear equations, bounded numerical references, simple
arithmetic-function examples supplied as doctests, and quadratic plot vertices. Unsupported forms are
not certified. The tutor makes at most one correction attempt after a detected issue.

Run the real local-model evaluation from the repository root with Ollama running:

    python -B tests/evaluate_factual_reliability.py --output tests/new_candidate.jsonl
    python -B tests/summarize_factual_reliability.py tests/factual_baseline_20261221.jsonl tests/new_candidate.jsonl

Output files are created exclusively, so choose a new name for each run. Use `--case bread` or
`--case negative` for focused runs. `--no-grounding` and `--no-verify` enable ablations of the new
route. The reference rubrics are small, author-written diagnostics. The automatic scores check
required cues and obvious contradictions. Review the saved full answers for meaning, omitted
claims and errors. The benchmark overlaps the curated source topics and is not an independent
measure of generalization. Visual availability is reported separately.
