# RoboVaani Phase 7E — Universal Voice Visual Development Review

Status: implementation and offline regression verification completed; live acceptance remains OPEN. Updated 27 November 2026 (Asia/Calcutta).

Work is confined to the Documents working repository. The original OneDrive project, classifiers, production thresholds, Qwen, datasets and trained checkpoints were not edited. No models were downloaded, trained, promoted, committed or pushed.

## Root cause and architecture

The former Streamlit integration invoked voice controls only inside the anatomy branch. Its parser already supported the anatomy registry, but the only demonstrated microphone session was the heart. Other rendered subjects never received controls.

The shared layer now builds an immutable `VisualInteractionContext` from the validated visual specification and current algorithm frame. Elements expose scoped IDs, display names, curated aliases, subject/type, renderer targets, educational descriptions and supported operations. Commands match exact normalized names and aliases; ambiguity and absent elements are rejected rather than guessed. Anatomy's legacy parser delegates to the shared parser for compatibility.

`visual_elements.py` registers the existing 16 visual kinds. `visual_commands.py` parses commands and builds current-panel speech phrases, including an unknown token. `visual_geometry.py` records real Matplotlib artists and measured export coordinates. RDKit atom/bond indices and existing anatomy regions supply native mappings. `interaction_rendering.py` checks that a selection belongs to the rendered context before styling it or calculating a zoom view. No arbitrary rectangles or model-generated commands execute.

The reusable **Voice and typed visual commands** section supplies active-panel selection, recording, transcription, typed fallback, clear, manual selection, available elements, status and descriptions. State is scoped to question, specification/revision, frame and panel. Switching scope invalidates stale audio and command feedback. Switching panels retains that panel's own selection; it does not reinterpret another panel's IDs. Applying commands does not call the classifier or Qwen, and preserves the generated answer. Highlight selection participates in the visual cache key. Reset visual clears selection/focus; zoom changes the SVG view, while downloads retain the complete highlighted diagram and credits.

## Complete existing visual inventory and support matrix

| Subject | Visual kind | Registered interactive elements / boundaries |
|---|---|---|
| Mathematics | function | Existing linear/quadratic/basic trig curves; drawn axes/origin, real roots, vertices, y-intercepts, intersections and supplied tangent point/line. Features are calculated deterministically. Absent roots/vertices are not selectable. |
| Physics | circuit | Series/parallel resistors, specified DC voltage source or explicitly unspecified terminals, parallel common nodes and individual branches. Uses actual wires and resistor geometry. No fabricated switch/current arrow. |
| Physics | ohm | Voltage/current axes and ideal-resistor relation. |
| Physics | motion | Time/quantity axes, relation and supplied sample points; large lists use bounded sample panels. |
| Chemistry | reaction_energy | Supplied reactant/product/transition-state energies, schematic profile and axes. No predicted mechanism. |
| Chemistry | stoichiometry | Validated equation species, reactant/product groups and coefficient axes. Coefficients remain ratios, not measured amounts. |
| Chemistry | chemical_equation | Equation species, reactant/product groups and reaction arrow; balancing does not establish reaction feasibility. |
| Chemistry | periodic_trend | Existing structured electronegativity points, trend and axes. No new periodic dataset. |
| Chemistry | molecule | Existing curated molecules; explicit atom IDs, bond IDs/order, supported functional groups, benzene ring. RDKit validates structures. Repeated atom names require IDs; no nearest-match guess. |
| Chemistry | organic_reaction | Existing ethanol dehydration, ethene hydrogenation and esterification; overview reactants/products/arrow/conditions, catalyst condition only where present; separate molecule panels expose real atoms/bonds/groups. |
| Biology | anatomy | All 12 registered systems: heart, brain, nervous, digestive, respiratory, skeletal, circulatory, kidney, nephron, eye, ear, neuron. Existing detailed heart/ear/nervous assets and their validated mappings are preserved. Other nine retain explicitly simplified schematics; no new anatomical detail is invented. |
| Biology | punnett | Separate square/genotype/phenotype panels, cell positions, genotype and phenotype bars/probability axes. Semantic genotype names avoid the case ambiguity of TT/Tt/tt speech. |
| Biology | information_flow | Existing DNA/RNA/polypeptide objects and replication/transcription/translation arrows. |
| Computer Science | sorting | Existing bubble/selection current-frame bars by zero-based index/value; minimum only when unambiguous. Duplicate values/minima require a specific index. |
| Computer Science | binary_search | Current array items and valid middle/lower/upper positions in the actual search frame. |
| Computer Science | flowchart | Existing algorithm node IDs: start, tests, comparisons, updates and ends. Generic decision/end names are rejected where multiple nodes match. |

All 16 kinds produced actual PNG and SVG exports and mapped highlight regions in the renderer probe. This establishes those tested structured cases, not universal image understanding.

Unsupported categories: unstructured uploaded/generated raster images and PDF figures have no validated element geometry. OCR text labels do not prove object location; the interface states this limitation. Plant/animal cells, muscular diagrams, optics/force/wave/magnetic diagrams, triangle geometry/statistical diagrams, trees/graphs/network diagrams are absent from the existing renderer inventory and were not invented in this phase. Future grounding can provide validated targets through the same registry interface.

## Commands and speech safeguards

Supported commands: `Highlight`, `Circle`, `Show`, `Select`, `Remove`, `Clear highlights`, multiple names joined by `and`, `Explain`, `Zoom into`, and `Reset visual`. Bare names require an unambiguous registered target. Selection limit remains eight. Commands operate on the active visual, not arbitrary application actions.

The same offline Vosk 0.3.45 backend and approved `vosk-model-small-en-us-0.15` weights are reused. The model is cached once across contexts, and vocabulary changes per panel. The existing confidence/unknown-speech checks were not lowered. Full phrases containing missing vocabulary are excluded rather than dropping words into a different target. Spoken-number aliases cover common component/index names. Some specialist anatomy words and formula tokens are absent from this small English model: typed/manual controls remain available.

Audio remains mono 16-bit PCM WAV at 16 kHz, at most 15 seconds and 512 KiB. Validation and in-memory processing are preserved. There are no external speech requests or permanent audio files. The browser/Streamlit can temporarily hold an upload; the UI provides discard. Opening controls no longer loads native Vosk; transcription or an explicit vocabulary check does.

## Automated and rendering evidence

| Check | Actual result |
|---|---|
| First shared parser/renderer/legacy speech check | 124 passed, 50.97 s |
| Initial UI regression run | 309 passed, 9 failed; corrected outdated UI selectors/test doubles and a real equation SVG accessibility regression |
| Native AppTest incident | One intermediate run aborted with Windows 0xc0000008 during native Vosk model construction. No pass count claimed for that aborted run. Eager UI loading was removed; native speech checks run separately. |
| Final focused check | 392 passed, 254.25 s |
| Fresh final geometry check | 73 passed, 56.61 s |
| Full applicable offline suite | **1,235 passed; 0 failed/errors/skipped; 762.837 s** |
| Excluded integration collection | 20 integration tests deselected; collection confirmed separately, not represented as executed |
| Renderer probe | 16/16 existing kinds built and exported PNG/SVG with mapped regions; actual output inspected for graph, circuit, ethanol, nervous system, sorting and legacy heart |
| Actual Vosk with synthetic audio | Five subject contexts rejected synthetic silence/noise; NOT real microphone verification |
| Shared Vosk cache | One miss, nine hits across the five synthetic contexts; no separate models by subject |
| Preservation | 134 protected model/data/asset files unchanged; no untargeted source changes; all 22 intended source/test hashes match |

Regression coverage includes aliases/multiple targets/remove/clear, ambiguity, unsupported features, current-frame state isolation, active-panel changes, geometry/focus binding, complete exports, lazy speech loading, Streamlit controls, legacy anatomy teaching/credits, and no classifier/Qwen regeneration during commands. Full run used `pytest -m "not integration"`; JUnit and collection evidence are retained beside this report's linked experiment directory. Historical accuracy figures are unchanged; no classifier improvement is claimed.

## Real microphone and live application evidence

The actual student app was started on loopback ports 8510 and 8511. First classification on 8511 spent time importing Transformers/Hugging Face/httpx dependencies, then reached the existing Qwen chapter review. The diagnostic trace establishes progress, not the underlying cause of slow file imports. The graph answer eventually displayed Mathematics / Differentiation / Tough, 93.4% subject confidence, roots -2 and 2, tangent point (1,-3), tangent y=2x-5. No classifier setting was changed to reach this outcome. The native Vosk model loaded successfully through the live vocabulary check; missing terms were disclosed.

Initial observations were live UI/model-loading checks. Later, the user reported a real Mathematics recording on port 8511: “highlight the vertex”, minimum confidence 1.00, 1,335 ms, “Highlighted: Vertex 1”. That browser session could not be independently inspected, so it is retained as user-reported evidence and will be repeated for closure. Phase 7D heart recordings remain historical and are not counted as current Phase 7E acceptance.

| Subject | Spoken command | Actual transcript | Local transcription ms | Observed result |
|---|---|---|---|---|
| Mathematics, earlier user-reported run | Highlight the vertex | highlight the vertex | 1335 | User reported success; repeat with directly inspected result for closure |
| All five subjects and heart regression, current closure run | Awaiting real microphone recordings | Pending | — | Acceptance pending |

Required pending checks: one genuine recording in each subject, heart regression, real silence/background noise, visual confirmation and answer-preservation comparison. Automated mocked/synthetic checks do not replace these. Phase 7E remains open until completed.

## Demonstrations and launch instructions

| Subject | Question | Voice command / expected target |
|---|---|---|
| Mathematics | Plot y=x^2-4 with roots and tangent at x=1. | Highlight the vertex. / (0,-4) |
| Physics | Draw the parallel circuit of 6 ohm and 3 ohm resistors across a 12 V power supply. | Highlight resistor r one. / 6-ohm resistor |
| Chemistry | Draw ethanol. | Highlight the hydroxyl group. / validated O-H group |
| Biology | Draw the human nervous system. | Highlight the spinal cord. / existing mapped spinal-cord region |
| Computer Science | Visualize bubble sort for [5,2,8,1,3]. | Show the smallest element. / initial index 3, value 1 |
| Heart regression | Draw the human heart. | Highlight the mitral valve. / original validated valve region |

Existing configured environment (no installation/download needed here), foreground PowerShell command for a fresh local instance:

```powershell
Set-Location 'C:\Users\vansh\Documents\Codex\robovaani-model-research'
$env:ROBOVAANI_VOSK_MODEL_DIR = 'C:\Users\vansh\.codex\visualizations\2026\10\21\01a15ef0-828a-7b22-a623-81c0e1ab513b\local_speech_models\vosk-model-small-en-us-0.15'
& 'C:\Users\vansh\.codex\visualizations\2026\10\21\01a15ef0-828a-7b22-a623-81c0e1ab513b\phase7_multimodal_20261118\runtime\Scripts\python.exe' -B -m streamlit run '.\01_educational_models\src\unified_classifier_app.py' --server.address 127.0.0.1 --server.port 8512 --server.fileWatcherType none --browser.gatherUsageStats false
```

The in-progress microphone page is http://127.0.0.1:8511/. Do not launch another instance on an occupied port. The isolated runtime currently references installed dependency packages from the old environment read-only; this is a local runtime dependency, not a portable environment setup.

## Exact source/test files changed

- `01_educational_models/src/visual_learning/interaction_types.py`
- `01_educational_models/src/visual_learning/visual_commands.py`
- `01_educational_models/src/visual_learning/visual_geometry.py`
- `01_educational_models/src/visual_learning/visual_elements.py`
- `01_educational_models/src/visual_learning/visual_speech.py`
- `01_educational_models/src/visual_learning/visual_interaction_ui.py`
- `01_educational_models/src/visual_learning/interaction_rendering.py`
- `01_educational_models/src/visual_learning/rendering.py`
- `01_educational_models/src/visual_learning/organic_rendering.py`
- `01_educational_models/src/visual_learning/anatomy_rendering.py`
- `01_educational_models/src/visual_learning/detailed_anatomy.py`
- `01_educational_models/src/visual_learning/streamlit_ui.py`
- `01_educational_models/src/visual_learning/anatomy_commands.py`
- `01_educational_models/src/visual_learning/engine.py`
- `01_educational_models/src/visual_learning/maths.py`
- `01_educational_models/src/multimodal_ui.py`
- `tests/test_anatomy_voice_ui.py`
- `tests/test_anatomy_teaching.py`
- `tests/test_detailed_anatomy.py`
- `tests/test_universal_visual_commands.py`
- `tests/test_universal_visual_rendering.py`
- `tests/test_universal_visual_ui.py`

Additionally this requested report and selected machine evidence under `01_educational_models/experiments/phase7e_20261125/` were added. Original source backups remain outside the repository. No training/inference-policy changes were made.

## Limitations and review status

- Small-vocabulary offline speech remains accent/noise sensitive and can misrecognize or reject technical terms; scores are uncalibrated. Noise rejection is tested on synthetic audio, not a guarantee for every real recording.
- Highlights identify registered artists, atoms/bonds or existing anatomy regions; they are not segmentation or a claim that the full answer is correct.
- Explain uses curated short element facts; it does not request a new Qwen answer. Zoom is a measured SVG focus, not arbitrary image understanding. Full diagrams remain in exports.
- Existing classifiers may disagree with a deterministic visual specification; existing warnings/policies remain. This phase does not improve or remeasure classification accuracy.
- Browser/Streamlit may temporarily retain audio. No durable audio evidence is saved; microphone results record transcript/status only.
- Local cold startup and Qwen review were slow during this session. No controlled before/after performance gain is claimed; renderer timings mix cold imports and cache effects.
- Full offline regression success does not establish real microphone reliability. Live five-subject acceptance is pending; stop short of a completion claim.

Evidence directory: `01_educational_models/experiments/phase7e_20261125/`. See `changes.json`, `preservation.json`, `full_offline.xml`, `renderer_probe.json`, `speech_checks.json` and live result records when available. No release package was prepared.

## Closure verification update — 27 November 2026

**Phase 7E remains OPEN. Phase 8 has not resumed.** Real five-subject microphone acceptance, heart regression, multiple/removal/clear voice actions, real silence/noise, live panel isolation and highlighted downloads still require completion in the current session.

### Latest highlight implementation

All 16 registered visual kinds use larger selected point markers, contrasting magenta outlines and translucent halos, thicker selected curves/lines, or renderer-native anatomy/molecular/panel outlines. Labels, coordinates, mathematical inputs and scientific facts are retained. Selected curves do not obscure teaching labels. Clear restores the original style, including after changing selections. The visual cache includes `HIGHLIGHT_REVISION`.

The final relevant visibility regression run passed **466 tests**, including **22 new tests**, in 277.71 s (zero failures/errors/skips). All 16 kinds passed selected/cleared pixel checks. A live Streamlit typed-command check on port 8512 confirmed image change on selection, exact original image restoration after clear, and identical worked-answer text. That check was typed and is not microphone evidence. The 1,235-test full offline run above predates these visibility changes; it is not presented as a fresh full-suite run.

Visibility files additionally changed: `highlight_style.py`, `visual_geometry.py`, `organic_rendering.py`, `anatomy_rendering.py`, `detailed_anatomy.py`, `streamlit_ui.py`, the explanatory caption in `visual_interaction_ui.py`, and `tests/test_highlight_visibility.py`. Speech recognition/parser sources and thresholds were unchanged. The prior preservation check verified 134 protected model/data/asset files unchanged.

### Previously deselected real integration tests

The configured Python 3.12.10 runtime has Vosk/Streamlit; the existing approved English model and active classifier files were found. Local Ollama reported the existing `qwen2.5:3b`. No model downloads or configuration switches were required.

With `ROBOVAANI_INTEGRATION=1`, all **20 previously deselected integration tests were executed**: **17 passed, 3 failed**, 883.26 s. The failures were E11 (missing force/mass), E12 (missing diagram), and E15 (unsupported geography), all at the smoke report's `duplicate_prevented` assertion. The 16-case run produced valid schemas/statuses and stale-state clearing for all 16, but its deduplication report incorrectly required exactly one answer callback even for preflight answers that legitimately use zero.

The correction is confined to `01_educational_models/src/test_prototype_live.py`: capture callback count before repetition, require result identity and no *additional* callbacks, and record both initial and additional counts. Production `workflow.py`, classification, answer generation and recognition thresholds are unchanged. Four regression cases (three zero-call notices and one ordinary one-call answer) passed in 6.35 s. An initial new-test run failed because the test stub represented `MemoryMonitor.result()` as a dictionary; the stub was corrected, not production code.

Only the three initially failed real workflow checks were rerun after the accounting correction. **All three passed**, in 64.65 s including real local model loading. Each recorded zero initial answer callbacks and zero additional callbacks. The original full 20-test run was not repeated. These results establish software integration behavior; they are not educator-scored answer accuracy. The saved 16-case answers remain available for Phase 8 quality review and were not used for tuning.

### Launch script and mentor guide

Added `start_robovaani.ps1` and `MENTOR_DEMO_PHASE7E.md` in the Documents working root. The launcher configures the existing isolated runtime, approved Vosk directory and actual student application, binds only loopback, checks required packages/files, rejects an occupied port, and supports `-PythonPath`, `-VoskModelDir`, `-Port`, and `-CheckOnly`. It neither installs packages nor downloads weights nor changes an execution policy.

```powershell
Set-Location 'C:\Users\vansh\Documents\Codex\robovaani-model-research'
.\start_robovaani.ps1 -CheckOnly
.\start_robovaani.ps1 -Port 8512
```

`-CheckOnly` passed in the development PowerShell environment: all dependencies found. A separate Windows PowerShell 5.1 invocation was blocked by that host's script execution policy before script execution. No policy was bypassed or changed; use a permitted/signed-script environment according to local policy. Do not describe that host-specific launch path as fully verified.

### Current real-microphone measurement setup

The current verification page is **http://127.0.0.1:8513/**. A temporary external measurement wrapper runs the unchanged student application and logs start/end counts around its existing `OllamaClient.generate` calls. It records prompt hashes and timings, not audio or altered model responses. This allows comparing call counts immediately before and after real microphone actions. It does not modify production source or recognition behavior. The ordinary launch script does not need this wrapper.

The first server stopped when the computer rebooted: its logged start preceded the current boot time. The server was restarted, and the health endpoint returned HTTP 200 / `ok`. Failed browser connections are runtime evidence, not completed microphone checks. At this update no new closure recording has been verified. Recognition scores are uncalibrated; no threshold was lowered.

### Acceptance ledger

| Requirement | Current evidence |
|---|---|
| All 16 types audited/shared architecture | Implemented; existing registry and renderer tests |
| Strong highlights and exact clear restoration | 466 relevant tests; 22 new; live typed graph check |
| Real microphone Mathematics/Physics/Chemistry/Biology/CS | Current closure session pending |
| Original heart microphone regression | Pending current session; Phase 7D historical results kept separate |
| Multiple/remove/clear spoken commands | Parser/UI automated coverage; current real recordings pending |
| Real silence/background noise rejection | Pending; earlier synthetic results not counted as real |
| Live state isolation and Qwen call-count comparison | Instrumentation ready; current microphone checks pending |
| Highlighted PNG/SVG downloads | Renderer automation passed; live closure downloads pending |
| Previously deselected integration tests | 20 executed: 17 initial passes, 3 reporting failures; 3/3 targeted rechecks pass after accounting fix |
| Reusable launcher and mentor guide | Created; configuration check passed; Windows PowerShell 5.1 policy limitation disclosed |
| Protected assets and thresholds | Preserved; final closure hash audit pending |

Closure artifacts are stored under `01_educational_models/experiments/phase7e_closure_20261127/`. No ZIP, deployment, model promotion, commit or push was performed. Once all acceptance rows requiring actual microphone evidence are satisfied, update this ledger and only then resume Phase 8.


### Phase 8A priority update — 2026-11-28

The user subsequently explicitly directed work to Phase 8A core model quality. Phase 8A proceeded under that newer instruction while Phase 7E remains OPEN. No new real microphone verification is claimed; the acceptance ledger above remains pending. Answer-pipeline changes do not alter Vosk, recognition thresholds, element registries or highlight renderers. See `ROBOVAANI_PHASE8A_MODEL_QUALITY_REPORT.md`.
