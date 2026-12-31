# BoloMedha official product rebranding review

Date: 30 November 2026 (Asia/Kolkata). Scope: Documents working repository only. This is an active-development change, not a release, deployment, submission or model promotion.

## Official identity and implemented changes

**BoloMedha: India's Multilingual Voice AI-Powered Intelligent Tutoring Platform for K-12 Students**

**Speak. Explore. Understand.**

The student header displays BoloMedha, the full description and Mathematics · Physics · Chemistry · Biology · Computer Science. Its browser title is **BoloMedha • Educational AI**. The educator dashboard title is BoloMedha educator review, with browser title BoloMedha • Educator review. Both applications initialize without AppTest exceptions. `branding.py` centralizes the identity, language notice, export names and visible adaptation-credit compatibility. The Qwen tutor identity, built-in scope notice, anatomy adaptation credits, legacy voice privacy caption and mentor CLI headings use the current name. New visual/image download names use BoloMedha.

README and the active mentor demonstration guide are updated. The new developer/user guide covers architecture, installation and launch, both applications, student use, five-subject demonstrations, limitations and current development priorities. Historical reports, accuracy figures, experiment snapshots and source-asset provenance remain historical evidence.

## Compatibility decisions and repository audit

- Physical repository name and existing Python imports are unchanged.
- The new `start_bolomedha.ps1` forwards the original launcher's parameters and checks. The old launcher remains supported. Its only existing-code edit is the visible working-repository error description.
- `ROBOVAANI_*` environment variables, model/data filenames, classifier settings, label mappings and all trained checkpoints remain unchanged. No training, fine-tuning, model download, dataset editing or original OneDrive write was performed.
- Permission identifiers such as `LicenseRef-RoboVaani-Original-Prototype-Fixture` remain exact. Raw licensed asset bytes, hashes, author names and license links were not renamed. Only generated/displayed adaptation credits use BoloMedha; embedded historical provenance may still contain the former name.
- Branding refreshes visual build/render caches. The pre-existing interaction identity is calculated separately, keeping voice/widget keys and highlight state compatible. Answer/classifier revisions, model caching and session protocols are unchanged. No unrestricted replacement was used.
- A scoped source audit found 96 remaining former-name references, classified in `remaining_reference_audit.json`: legacy settings and paths, stable renderer attributes, historical backups/research/report generators, pinned experimental SFT prompt/provenance, and exact former-name presentation adapters. These are deliberate compatibility/history exceptions, not active student branding. New reports should use BOLOMEDHA. Rebranding frozen training prompts or historical report generators requires a separately versioned experiment; they were not silently rewritten.
- Before/after hashes cover 221 existing source files: 12 changed and 209 unchanged. This is source evidence, not a new full checksum audit of large model/data assets. Model, speech, classification, verification and PDF implementation files outside the listed changes retain their recorded source hashes.

## Live verification

The new launcher passed `-CheckOnly` with the existing isolated Python 3.12 runtime, Streamlit 1.65, Vosk 0.3.45, existing English model and required rendering packages. It then started the actual student application on http://127.0.0.1:8530/. The browser title, header, description, subjects and tagline were inspected and photographed.

| Check | Observed result |
|---|---|
| Physics student workflow | Parallel 6 ohm and 3 ohm across 12 V: Physics / Current Electricity / Easy; initial subject confidence 96.6%. Equivalent resistance 2 ohm, total current 6 A, branch currents 2 A and 4 A, both branch voltages 12 V. Actual equations and separate final results remained visible. |
| Highlighting and clearing | Typed `Highlight resistor R1` selected the resistor and displayed its function/value. Status later read `Highlights cleared.` The original answer remained present. This was typed interaction, not a microphone recording. |
| Downloads | Actual browser downloads: `BoloMedha_circuit.png` and `BoloMedha_circuit.svg`. PNG visually inspected: highlighted R1, correct topology and labels. Copies are in the evidence directory. |
| Biology student workflow | `Draw the human brain.`: Biology / Neural Control and Coordination / Easy; initial subject confidence 97.3%. Preserved shaded NIH lateral brain, view/detail controls, teaching notes, limitations and source attribution. Visible adaptation credit says BoloMedha. No new anatomical accuracy approval is claimed. |
| Local Qwen | Operating-system concept question: one genuine `qwen2.5:3b` call, 48.44 s end-to-end, 255 generated tokens, completed with stop. Captured production prompt starts with BoloMedha tutor identity. Existing temperature 0, seed 42, context 4096 and 900-token limit retained. Returned explanation includes the existing independent-verification limitation. |
| Voice | Live controls report the configured local speech backend and expose Record/Transcribe. Speech/audio implementation and thresholds are unchanged. Automated safeguards and prior real-heart evidence remain distinct. No fresh microphone recording was made during this rebranding; five-subject microphone acceptance is not newly closed. |
| PDF and RAG | Existing automated multimodal/PDF and curriculum-RAG regressions passed. Live PDF expander is present. No claim of a new manual PDF upload or regional-language PDF test. |
| Educator | Actual Streamlit AppTest opened the rebranded dashboard against a separate temporary SQLite database. Annotation eligibility and persistence tests passed; no approvals were created in the real workspace. |

These examples establish startup/compatibility, not new model accuracy or latency improvement. Browser automation intermittently stalled after downloads; accessibility reads recovered. No application timeout or restart was used to discard a recording. The original separate anatomy-review server was not stopped.

## Interface screenshots

![BoloMedha student interface](01_educational_models/experiments/bolomedha_rebranding_20261130/header.jpg)

![Preserved lateral brain illustration](01_educational_models/experiments/bolomedha_rebranding_20261130/anatomy.jpg)

![BoloMedha adaptation credit with original attribution](01_educational_models/experiments/bolomedha_rebranding_20261130/anatomy_credit.jpg)

## Automated results and issues corrected

| Evidence file | Tests | Failures | Errors | Skipped | Seconds |
|---|---:|---:|---:|---:|---:|
| tests.xml | 506 | 0 | 0 | 0 | 264.95 |
| extra_tests.xml | 253 | 1 | 0 | 0 | 201.75 |
| isolated_streamlit.xml | 2 | 0 | 0 | 0 | 6.35 |
| extra_fixed.xml | 253 | 0 | 0 | 0 | 124.97 |
| final_branding.xml | 19 | 0 | 0 | 0 | 24.4 |

The main affected group passed **506 tests**. The additional speech/highlight/anatomy/ray-optics/answer-quality/UI group passed **253 tests after test-isolation repair**. The final branding/state-compatibility and universal UI rerun passed **19 tests**, including one additional branding cache-key regression. These groups overlap in the final focused rerun; do not sum them as distinct tests or report them as the entire repository suite. Expensive integration/evaluation/training jobs were not run.

During implementation a scoped import edit accidentally broke `render_math`, causing 18 startup-dependent failures (488 tests passed). The import was corrected and all 506 tests rerun successfully; the initial failure log is retained. The additional group's first run had 252 passes and one failure because the UI test inherited a cached mocked Biology classifier from an earlier anatomy test. Both UI tests passed independently (6.35 s); a per-test resource-cache fixture was added, and the full additional group rerun. This fixture changes tests only; production resource caching is unchanged. JUnit files retain the actual outcomes, including the initial failure.

Coverage includes: exact identity and safe download naming; both application titles/startup; actual deterministic physics answer and anatomy PNG/SVG output; all-subject visual selection, rendering and exports; organic chemistry; PDF input handling; RAG permission/index behavior; annotation isolation/eligibility; uncertainty and reliability; speech vocabulary, confidence/unknown-word rejection and silence safeguards; universal highlighting and clearing; anatomy teaching; ray optics; existing Phase 8A quality checks. Mocked speech tests do not establish microphone accuracy.

## Current multilingual reality

| Area | Supported today | Unimplemented or unvalidated |
|---|---|---|
| Interface | English | Regional-language interface |
| Speech | Existing local US-English Vosk model and visual grammar | Hindi/regional models, language selection and multilingual voice evaluation |
| Answer generation | Existing Qwen with English-oriented prompt, deterministic checks and references | Other-language output quality/curriculum/verification guarantees |
| Translation | No dedicated translation pipeline | Translation quality or automatic localized tutoring |
| PDF/retrieval | Existing text extraction and English-oriented retrieval | New regional OCR, multilingual retrieval benchmark or automatic translation |

The official multilingual K-12 title states the product vision. It does not assert that every Indian language, K-12 grade, curriculum topic or diagram is implemented. No additional language model or speech weights were downloaded. Next multilingual work needs explicit language configuration, approved local models, script/font support, curated vocabulary, language-aware retrieval/verification and independently reviewed per-language educational and microphone tests.

## Files modified or created

- `01_educational_models/src/annotation_dashboard.py`
- `01_educational_models/src/answer_generator.py`
- `01_educational_models/src/answer_quality.py`
- `01_educational_models/src/demo_distilbert.py`
- `01_educational_models/src/demo_educational_classifier.py`
- `01_educational_models/src/multimodal_ui.py`
- `01_educational_models/src/ui_components.py`
- `01_educational_models/src/unified_classifier_app.py`
- `01_educational_models/src/visual_learning/anatomy_voice_ui.py`
- `01_educational_models/src/visual_learning/brain_lateral_rendering.py`
- `01_educational_models/src/visual_learning/detailed_anatomy.py`
- `01_educational_models/src/visual_learning/streamlit_ui.py`
- `01_educational_models/src/branding.py (new)`
- `tests/test_branding.py (new)`
- `tests/test_streamlit_app.py`
- `start_bolomedha.ps1 (new)`
- `start_robovaani.ps1`
- `README.md`
- `MENTOR_DEMO_PHASE7E.md`
- `BOLOMEDHA_DEVELOPER_GUIDE.md (new)`
- `BOLOMEDHA_REBRANDING_REPORT.md (new)`

Supporting evidence is under `01_educational_models/experiments/bolomedha_rebranding_20261130/`: screenshots, downloaded circuit images, source/reference inventories, JUnit files, test log and captured local-Qwen response/telemetry. No secrets, microphone audio, real annotation DB or protected dataset copies were added.

## Launch and review

```powershell
Set-Location 'C:\Users\vansh\Documents\Codex\robovaani-model-research'
.\start_bolomedha.ps1 -CheckOnly
.\start_bolomedha.ps1 -Port 8530
```

Use the existing page if port 8530 is occupied. `start_robovaani.ps1` remains compatible; override `-PythonPath`/`-VoskModelDir` for another approved installation. See BOLOMEDHA_DEVELOPER_GUIDE.md for the separate educator command and demonstrations across all five subjects.

Rebranding is implemented and ready for independent review. Existing anatomical quality approval, broader microphone acceptance, model/data evidence gaps and regional-language development remain open on their own merits. No ZIP, handover package, commit, push, publication or deployment was made.
