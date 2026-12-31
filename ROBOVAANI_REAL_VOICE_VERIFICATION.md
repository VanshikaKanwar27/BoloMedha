# RoboVaani: real offline voice verification

Date: 22 November 2026. Working repository: `C:\Users\vansh\Documents\Codex\robovaani-model-research`.

## Scope and status

Vosk is installed and configured locally. Real microphone capture, local transcription and correct diagram selection have been demonstrated on the updated student application. Current command sample: 5/5 correct actions. This is a small interactive smoke test, not an estimate of general recognition accuracy. The table below identifies tests completed and any remaining gaps.

The original OneDrive repository was not edited. Existing Qwen, classifiers, protected data, anatomy assets, PDF workflow and visual renderers were preserved. No training, commits, pushes, external speech APIs or automatic model downloads were introduced.

## Configured backend

- Python 3.12.10 x64; Streamlit 1.65.0; Vosk 0.3.45; srt 3.5.3.
- Vosk and its missing srt dependency were installed only in the isolated development runtime: `C:\Users\vansh\.codex\visualizations\2026\10\21\01a15ef0-828a-7b22-a623-81c0e1ab513b\phase7_multimodal_20261118\runtime\Scripts\python.exe`.
- Official model: `vosk-model-small-en-us-0.15`, Apache 2.0, from the [official Vosk model list](https://alphacephei.com/vosk/models). User approved the package and approximately 40-MB model download before it began.
- Download URL: https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip
- Archive: 41,205,931 bytes; SHA-256 `30f26242c4eb449f948e42cb302dd7a686cb29a3423a8367f99ff41780942498`. Extracted model: 70,898,967 bytes.
- User-level `ROBOVAANI_VOSK_MODEL_DIR` points to `C:\Users\vansh\.codex\visualizations\2026\10\21\01a15ef0-828a-7b22-a623-81c0e1ab513b\local_speech_models\vosk-model-small-en-us-0.15`. Existing shells do not inherit newly written user environment variables; both demo processes received the value explicitly.
- Model-load probe: 0.629 seconds; measured RSS increase 115.88 MiB. These are one-machine measurements, not deployment requirements.

## Failure investigation and corrective change

The original unrestricted-English decoder processed two confirmed real microphone attempts for “Highlight the mitral valve.” It returned `hi like with dread for` (minimum confidence 0.28), then `hi highlight though my current one` (0.35). Both were rejected; neither changed highlights. The second recording was independently located on the old port 8507 page, not the updated port 8508 page.

The backend was available; the immediate demonstrated problem was recognition of anatomical speech in unrestricted decoding. Added recognition context is generated from the entire active validated diagram registry: all unambiguous canonical names and curated aliases, supported command verbs, clear/remove operations and conjunction boundaries. It is not a special-case repair for a particular spoken phrase. Heart context has 741 phrases before model-vocabulary filtering.

The implementation uses Vosk's [documented grammar interface](https://github.com/alphacep/vosk-api/blob/master/python/example/test_words.py). `[unk]` remains available; unknown tokens are rejected. Entire phrases containing unavailable vocabulary are excluded; words are never silently deleted from a structure name. The existing deterministic parser still checks the complete transcript, current diagram, ambiguity and eight-selection limit. Minimum word-confidence threshold remains 0.75; this recognizer score is uncalibrated and is not a probability that the anatomical action is correct.

A temporary browser stall was investigated without restarting or reloading the recording page. Server health was OK, sampled CPU was idle, a websocket was established, and logs contained no server exception/timeout. The completed low-confidence result became visible again. The precise transient stall cause was not established. Old port 8507 was preserved; updated source runs on port 8508.

## Actual microphone results: updated application

The user recorded speech through Streamlit's real `audio_input`; no typed fallback or synthetic speech was used for these command results. Transcript, status and selected labels were independently read in the browser. The original student-answer text was compared before and after every command and remained unchanged. The application calls answer generation only on question submission, not from anatomy-selection controls. Local transcription timings below include validation/recognition, not full browser rerender time. The first updated command was cold; subsequent commands reused the loaded model. Original unrestricted recordings and updated-context recordings were different audio attempts, not a controlled paired accuracy experiment.

| Intended spoken command | Actual transcript | Minimum word score | Local transcription | Observed status |
| --- | --- | ---: | ---: | --- |
| Highlight the mitral valve. | `highlight the mitral valve` | 0.77 | 2619 ms | Highlighted: Mitral valve. |
| Show the aorta. | `show the aorta` | 1.00 | 438 ms | Highlighted: Aorta. |
| Circle the left ventricle. | `circle the left ventricle` | 1.00 | 430 ms | Highlighted: Left ventricle. |
| Highlight the pulmonary artery. | `highlight the pulmonary artery` | 1.00 | 544 ms | Highlighted: Pulmonary artery. |
| Clear highlights. | `clear highlights` | 1.00 | 419 ms | Highlights cleared. |

Selected-structure notes update with the diagram. The mitral-valve and aorta region highlights were visually inspected on the actual rendered heart. Region halos are approximate location indicators, not tissue segmentation. Actual successful recording proves capture permission was granted for this test browser; it does not verify every permission-denial or browser configuration. After the spoken clear command, both actual Streamlit download buttons were exercised: PNG 430,766 bytes, 1300 × 1453 pixels (Pillow verification passed); SVG 349,484 bytes (XML/SVG parsing passed, no script or foreignObject elements). These were verified as actual browser downloads, not just generated in a unit test.

## Safety and edge cases

The existing limits remain 15 seconds and 512 KiB. WAV must be mono, 16-bit PCM at 16 kHz. The UI requests 16 kHz from Streamlit. Recording is not automatically stopped at 15 seconds; over-limit input is rejected by the backend. Raw recordings are processed in memory, not logged, uploaded or saved by RoboVaani; the widget is rotated after processing to release its recording. Browser/Streamlit may retain bytes temporarily until discard/session closure.

Real microphone edge cases:

- User recorded without speaking for requested 2–3 seconds: No speech was recognized. Try a quieter setting or type the command. Transcript ''; no structures selected.

Native Vosk checks using generated test audio, explicitly not microphone tests: silence returned `silence` (2.12 ms); white noise returned `no_speech` (1014.9 ms); malformed audio returned `invalid_audio` (0.01 ms). With registry-derived context, synthetic white noise returned `no_speech` (939.07 ms). No selection would change. These isolated checks do not establish robust recognition under diverse real background noise.

## Automated verification

| Run | Passed | Failures/errors | Recorded JUnit duration |
| --- | ---: | --- | ---: |
| Existing voice/anatomy/PDF regression selection before context change | 143 | 0/0 | 98.646 s |
| Updated voice/anatomy/PDF regression selection, candidate copy | 147 | 0/0 | 60.642 s |
| Applied working-source voice/context tests, including Streamlit AppTest | 60 | 0/0 | 24.378 s |
| Final applied working-source voice/anatomy/PDF suite | 147 | 0/0 | 113.643 s |

These runs overlap and must not be added together as distinct tests or used as a speed comparison. New tests cover whole-registry command context, diagram scoping, unknown-token abstention and complete out-of-vocabulary phrase exclusion. Existing tests cover parser aliases, multiple selection, clear/remove, ambiguity, audio validation/error handling, session behavior, manual/typed controls and relevant anatomy/PDF integration. The 147-test selection comprised `tests/test_anatomy_speech_context.py`, `tests/test_anatomy_commands.py`, `tests/test_anatomy_voice_ui.py`, `tests/test_anatomy_teaching.py`, `tests/test_detailed_anatomy.py`, and `tests/test_multimodal.py`. This was a focused relevant selection, not a rerun of every historical project test.

Preservation check compared 514 previously recorded protected-file hashes: zero unexpected changes. Five intended source/test changes match their recorded post-edit hashes.

## Files changed in Phase 7D

- `01_educational_models/src/visual_learning/anatomy_commands.py`: registry-derived speech phrase context.
- `01_educational_models/src/visual_learning/anatomy_speech.py`: validated Vosk grammar, whole-phrase vocabulary checks, unknown-word abstention.
- `01_educational_models/src/visual_learning/anatomy_voice_ui.py`: pass current-diagram context; show transcription timing and local-processing progress.
- `01_educational_models/src/visual_learning/engine.py`: visual revision invalidation for the changed voice controls.
- `tests/test_anatomy_speech_context.py`: four focused regression tests.
- `ROBOVAANI_REAL_VOICE_VERIFICATION.md`: this requested verification report.

Package/model installation and user environment configuration are outside the repositories. Existing Phase 7C files and features were reused.

## Reproduce

Updated live demo: http://127.0.0.1:8508/. Original old-code page: http://127.0.0.1:8507/.

Use the configured isolated runtime to launch from the Documents working repository:

```powershell
$env:ROBOVAANI_VOSK_MODEL_DIR = 'C:\Users\vansh\.codex\visualizations\2026\10\21\01a15ef0-828a-7b22-a623-81c0e1ab513b\local_speech_models\vosk-model-small-en-us-0.15'
& 'C:\Users\vansh\.codex\visualizations\2026\10\21\01a15ef0-828a-7b22-a623-81c0e1ab513b\phase7_multimodal_20261118\runtime\Scripts\python.exe' -B -m streamlit run 01_educational_models/src/unified_classifier_app.py --server.address 127.0.0.1 --server.port 8508 --server.fileWatcherType none --browser.gatherUsageStats false
```

Choose an unused port if 8508 is already running. Submit “Draw the human heart.” Expand **Voice and typed anatomy commands**, record a short command, stop, and select **Transcribe and apply**. Microphone permission is controlled by the user. Compare selection, structure-function notes and exported visual; the original answer should remain unchanged. Voice actions reuse the existing visual-selection path and do not invoke answer generation.

## Evidence and limitations

Private local evidence: `C:\Users\vansh\.codex\visualizations\2026\10\21\01a15ef0-828a-7b22-a623-81c0e1ab513b\real_voice_20261122\evidence`. This contains JUnit XML, installation/model metadata, source-change hashes, preservation checks, actual transcript/status records and screenshots. No raw microphone audio was saved by the agent.

Real microphone evidence:

![Actual mitral-valve voice transcript and selection](C:/Users/vansh/.codex/visualizations/2026/10/21/01a15ef0-828a-7b22-a623-81c0e1ab513b/real_voice_20261122/evidence/mitral_voice_success.jpg)

![Rendered heart with the voice-selected mitral-valve region](C:/Users/vansh/.codex/visualizations/2026/10/21/01a15ef0-828a-7b22-a623-81c0e1ab513b/real_voice_20261122/evidence/mitral_highlight_heart.jpg)

- Small English model, one user/browser, very small command sample; accents, microphones and environmental noise can change results substantially. Do not infer general accuracy from successful demonstrations.
- Grammar can bias recognition toward permitted phrases; `[unk]`, confidence and deterministic matching reduce risk but do not prove the student intended a recognized command.
- Model vocabulary lacks some anatomical terms (including chordae/tendineae and interventricular). Such full phrases are excluded from speech context; use a supported alias or manual/typed selection.
- Some parser wording variations are not present in the compact speech grammar. Unsupported or ambiguous commands leave highlights unchanged.
- Real permission denial has not been exercised. An ordinary-room/background-noise microphone trial was requested but its result is still pending and is not counted as verified. Diverse noise conditions and all other anatomy systems have not been exhaustively tested. Automated audio/error tests are separate evidence.
- Typed/manual fallback remains available. No larger or alternative speech weights will be downloaded automatically.
- The browser stall's precise cause remains unresolved. No claim of a general stall fix is made.
