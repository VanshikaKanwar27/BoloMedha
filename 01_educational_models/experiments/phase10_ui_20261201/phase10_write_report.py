from pathlib import Path
import ast,hashlib,json,shutil,re,sys,xml.etree.ElementTree as ET
D=Path(r'C:\Users\vansh\Documents\Codex\robovaani-model-research')
S=D/'01_educational_models/src';E=D/'01_educational_models/experiments/phase10_ui_20261201';R=Path(__file__).parent
sys.path.insert(0,str(S))
from ui_design.theme import THEMES,contrast
before=json.loads((E/'source_before.json').read_text('utf-8'))
changed=[Path(p).as_posix() for p,h in before.items() if hashlib.sha256((D/p).read_bytes()).hexdigest()!=h]
assert set(changed)=={'01_educational_models/src/unified_classifier_app.py','01_educational_models/src/ui_components.py','01_educational_models/src/multilingual/streamlit_ui.py','01_educational_models/src/multimodal_ui.py'},changed
old=(E/'baseline_src/multilingual/streamlit_ui.py').read_text('utf-8');new=(S/'multilingual/streamlit_ui.py').read_text('utf-8')
assert old[old.index('def canonical_question'):]==new[new.index('def canonical_question'):]
frozen=D/'01_educational_models/experiments/phase9a_20261130'
checkpoint=json.loads((frozen/'resume_checkpoint_hashes.json').read_text('utf-8'))
for name in ('benchmark_150.json','benchmark_manifest.json','full_responses.jsonl','pilot_responses.jsonl','full_metrics.json'):
 assert hashlib.sha256((frozen/name).read_bytes()).hexdigest()==checkpoint[str((frozen/name).relative_to(D))],name
test_results={}
for name in ('initial_regression.xml','design_tests.xml','initial_broad_regression.xml','broad_regression.xml','final_polish_checks.xml','final_guard_ui.xml','final_pdf_ui.xml'):
 suites=list(ET.parse(E/name).getroot().iter('testsuite'))
 test_results[name]={k:sum(int(s.get(k,0)) for s in suites) for k in ('tests','failures','errors','skipped')}
assert test_results['broad_regression.xml']==dict(tests=832,failures=0,errors=0,skipped=0)
assert test_results['final_guard_ui.xml']==dict(tests=75,failures=0,errors=0,skipped=0)
assert test_results['final_pdf_ui.xml']==dict(tests=49,failures=0,errors=0,skipped=0)
shutil.copyfile(R/'phase10_browser_verification.json',E/'browser_verification.json')
test_table='\n'.join('| '+n+' | '+' | '.join(str(v[k]) for k in ('tests','failures','errors','skipped'))+' |' for n,v in test_results.items())
screens={}
for p in R.glob('phase10_*.jpg'):
 if p.name.startswith('phase10_stage'):continue
 dest=E/p.name;shutil.copyfile(p,dest);screens[p.name]=dict(bytes=dest.stat().st_size,sha256=hashlib.sha256(dest.read_bytes()).hexdigest())
for p in R.glob('phase10_*.txt'):shutil.copyfile(p,E/p.name)
exports={}
from PIL import Image
for name in ('BoloMedha_function.png','BoloMedha_function.svg','BoloMedha_explanation.md'):
 saved={'BoloMedha_function.png':'phase10_downloaded_function.png','BoloMedha_function.svg':'phase10_downloaded_function.svg','BoloMedha_explanation.md':'phase10_downloaded_explanation.md'}
 p=R/saved[name]
 if not p.exists():p=Path.home()/'Downloads'/name
 if not p.exists():
  exports[name]=dict(available_at_final_audit=False,limitation='Earlier browser download was observed, but the payload is unavailable in the final host Downloads audit; no retained-file validation is claimed.')
  continue
 dest=E/name;shutil.copyfile(p,dest)
 if p.suffix=='.png':
  with Image.open(dest) as im:im.verify()
 elif p.suffix=='.svg':assert ET.parse(dest).getroot().tag.endswith('svg')
 else:
  text=dest.read_text('utf-8')
  assert '**Answer status:**' in text and '**Uncertainty:**' in text and 'x²' in text
 exports[name]=dict(bytes=dest.stat().st_size,sha256=hashlib.sha256(dest.read_bytes()).hexdigest())
tests_changed=['tests/'+p.name for p in (E/'baseline_tests').glob('*.py')]
files=changed+[p.relative_to(D).as_posix() for p in sorted((S/'ui_design').iterdir()) if p.is_file()]+sorted(tests_changed)+['tests/ui_assertions.py','tests/test_phase10_ui.py','PHASE_10_UI_UX_REPORT.md']
for name in files:
 if name.endswith('.py'):ast.parse((D/name).read_text('utf-8'))
audit=dict(changed_existing_source=changed,new_or_modified_files=files,unchanged_starting_source_and_benchmark_count=len(before)-len(changed),language_guard_functions_unchanged=True,five_phase9a_frozen_files_unchanged=True,tests=test_results,screenshots=screens,exports=exports,sha256={n:hashlib.sha256((D/n).read_bytes()).hexdigest() for n in files if (D/n).exists() and not n.endswith('_REPORT.md')})
(E/'final_evidence.json').write_text(json.dumps(audit,indent=2),encoding='utf-8')
theme_rows=[]
for theme,c in THEMES.items():
 ratios=[contrast(c[t],c[b]) for t in ('text','muted') for b in ('bg','surface','sidebar','lavender')]
 theme_rows.append(f"| {theme} | {c['bg']} | {c['accent']} | {c['teal']} | {min(ratios):.2f}:1 | {contrast(c['on_accent'],c['accent']):.2f}:1 |")
report='''# BoloMedha — Phase 10 UI/UX Redesign

Implementation and evidence collected 1–2 December 2026 (Asia/Kolkata). Working copy: `C:\\Users\\vansh\\Documents\\Codex\\robovaani-model-research`. This is an actively developed demonstration prototype, not a release, deployment or claim of educator-approved accuracy.

## Outcome and architecture

The student application now has a reusable learning-studio interface built on the existing Streamlit application. No frontend framework, package, external font service, image model or speech model was added. The original open-book/voice-bar brand mark is bundled as a small SVG; existing scientific assets and their attribution are unchanged.

`ui_design/theme.py`, `styles.css` and `components.py` separate colour tokens, responsive styling and native controls. The PDF picker now advertises/enforces a per-widget 10-MB limit matching the existing 10-MiB project restriction, replacing a misleading 200-MB native hint. Existing per-file/batch parsing limits remain unchanged; the global server upload configuration was not altered. The existing application still calls the same classification, answer generation, retrieval, verification and rendering functions. Model prompts, settings, trained weights, routing thresholds and datasets were not changed. The Phase 9A question-form and preferred-language safety functions are byte-identical to their pre-redesign versions. Only the preference-control presentation changed.

The protected OneDrive repository was not modified. The five frozen Phase 9A question/manifest/response/metrics files retain their saved hashes, including all 150 observations and their failures/outlier. No benchmark or training run was repeated for the redesign.

## What students can use

- An Explore homepage with BoloMedha identity, welcoming copy, five interactive subject cards and two prepared examples per subject. Cards choose suggestions; they do not force classifier labels. A suggestion fills the question box without starting inference.
- A collapsible native sidebar with Explore/Tutor navigation, light/dark appearance, resources, language settings and recent prompts. Recent prompts are limited to eight entries of at most 4,000 characters, held only in session memory. Choosing one opens it for editing, not restoration of an old answer. Clearing recent prompts and starting a new question are separate actions.
- A tutor workspace with readable question/answer cards, the existing math renderer, classification details, honest uncertainty, progress and retry controls. The mojibake ellipsis in progress messages is corrected at display time only.
- Full explanation, Guided steps and Overview reading views. These disclose the same stored content; they do not ask Qwen to rewrite, simplify or verify it. Guided steps use a keyboard-operable slider. The complete final response and uncertainty remain available in every mode.
- A native copy control and a Markdown explanation download. The copy includes answer status and the original uncertainty; SQL/code is not intentionally shortened. Regenerate is an explicit action through the existing pipeline, with no promise that another answer will be better.
- A matching visual panel around the existing graph, circuit, chemistry, biology and CS renderers. Existing selection, typed/voice commands, zoom, reset, PNG/SVG exports and scientific captions remain intact. No new image grounding, structures or algorithms were invented.
- A visible explanation-language selector, with input/interface/speech preferences in the sidebar. The confirmed-English interpretation remains inside the question card and cannot be bypassed by the new navigation or controls.

English speech commands remain confined to supported visuals. Voice question dictation, Hindi speech recognition and read-aloud are not configured, so no fake microphone tutoring or TTS controls were added. The underlying Hindi/Hinglish translation and educational-quality limitations recorded in the Phase 9A report remain open.

## Visual identity and accessibility

Warm ivory, deep indigo, soft lavender and restrained teal form the light palette. The dark palette uses indigo-charcoal surfaces, lavender controls and mint accents. Typography uses locally available system fonts, including Devanagari-capable fallbacks. Spacing, rounded panels, borders and subtle hover transitions are centralized.

| Theme | Background | Primary accent | Teal accent | Minimum tested body/muted text contrast | Primary-button text contrast |
|---|---|---|---|---:|---:|
'''+ '\n'.join(theme_rows)+'''

These are calculated token contrasts, not a full WCAG certification. Controls retain native labels, focus rings and keyboard behavior; buttons and choice labels have larger targets. Reduced-motion CSS disables motion effects. The current OS reduced-motion preference was not changed, and a qualified screen-reader audit remains pending.

Browser review found and corrected low-contrast native navigation/help icons, a help-circle fill override, dark expanded-panel/select surfaces, and a copy toolbar that was hidden until hover. Native Streamlit collapse controls can still expose icon-style accessible names, and opening/disclosure state may change when the surrounding layout changes. Scientific diagram coordinates, geometry, labels, calculations and source credits were not restyled or reinterpreted.

## Actual verification and failures retained

| Evidence | Tests | Failures | Errors | Skipped |
|---|---:|---:|---:|---:|
'''+test_table+'''

The broad regression run passed **832 tests**. After subsequent small UI polish changes, the combined UI/translation-guard run passed **75 tests**. After the last PDF-picker change, the focused UI/PDF run passed **49 tests in 93.46 seconds**. These runs overlap and must not be added into an accuracy figure. Together their scopes cover existing answer safeguards, five-subject visuals, all established highlight styles, PDF/RAG, annotation, English speech adapters and language gates. The 832-test run preceded the final small UI/PDF edits; the later focused runs cover those edits. The educator application was preserved and exercised by the existing regression tests; it was not redesigned.

The first broad run had 816 passes and 16 failures. Each failure assumed the whole app had only two downloads; the new explanation export adds a third. Updated test assertions require exactly the PNG and SVG visual controls by their keys and labels, independently of other download features. No scientific assertion was removed to make tests pass. The failed XML/log and original test snapshots are retained. A simulated local-model outage also verifies that classification remains available and an explicit retry can recover. It is not a real Ollama outage test.

Live browser observations include all five card selectors, suggestion prefill, native sidebar navigation, both themes, reading modes, keyboard step/zoom changes, native copy acknowledgment, visual selection/clear/reset, session-history actions and actual downloads. The Mathematics question “Plot y = x² − 4 and explain its vertex and roots.” ran through the real application and local Ollama workflow: Mathematics / Quadratic Equations / Moderate, 95.8% uncalibrated subject confidence; final vertex (0,−4), roots −2 and +2, and a matching graph. This one correct example is not an accuracy estimate.

The Hindi typed command `शीर्ष को हाइलाइट करो।` selected Vertex 1 at (0,−4). `Saare highlights hatao.` cleared it. Keyboard zoom reached 125%, and `Reset visual` restored 100%. The explanation remained the stored original during those connected interactions. Earlier downloaded payloads were unavailable at the resumed host audit. A fresh real application Mathematics run then completed with the same correct vertex/roots and classification. Selecting Vertex 1 worked, and switching to the dark theme retained the explanation and highlight. New actual browser PNG, SVG and Markdown downloads were obtained and copied into the evidence folder; PNG decoding, SVG XML and the Markdown status/uncertainty/math text are validated. The earlier missing files are not silently counted as retained evidence. Keyboard activation of copy reported “Copied”; the browser clipboard readback returned an empty string, so successful external paste/content readback is not independently confirmed.

For that resumed request, the application reported subject 441.60 ms, chapter 30,890.91 ms, difficulty 11,692.73 ms and answer 50,819.61 ms (generation 50,775.15 ms; verification 18.60 ms). These are stage timings, excluding model loading and browser/server overhead. They do not establish a before/after speed improvement or total wall-clock latency. The answer's uncertainty explicitly states that the question type has not been independently verified; correct manual inspection of this example does not make the verifier comprehensive.

After a long browser/control interruption, the prior rendered answer disappeared on the next rerun while the question widget remained. The exact session-loss cause was not established. A fresh connected missing-array response survived a theme switch; software tests also preserve the full result across theme/reading interactions. This does not guarantee persistence across disconnects or server restarts. The interface now explicitly describes session-only retention and offers saving explanations. No durable conversation database was introduced.

`Visualize bubble sort.` correctly produced an insufficient-information response asking for an explicit array; no array was invented. Explicit regeneration retained that missing-input response. Selecting the recent prompt reopened it for editing without automatic generation; clear-history and New question worked separately.

The UI does not fix Phase 8 reasoning failures or Phase 9A translation failures. Source-label agreement, completed JSON, successful diagrams, accepted drafts and passing software tests do not establish overall educational accuracy. Qualified educator review remains necessary.

## Screenshots and browser checks

The following are actual application screenshots, not design mockups. Early development frames and any incomplete observations are retained alongside final evidence rather than treated as passes.

### Before

![Original homepage](01_educational_models/experiments/phase10_ui_20261201/before_home.jpg)

### After

'''
for name,caption in [('phase10_resumed_home.jpg','Resumed desktop homepage'),('phase10_home_final_light.jpg','Light desktop homepage'),('phase10_home_final_dark.jpg','Dark desktop homepage'),('phase10_mobile_final_light.jpg','Light mobile layout'),('phase10_mobile_final_dark.jpg','Dark mobile layout'),('phase10_tablet_final_dark.jpg','Tablet layout'),('phase10_workspace_final.jpg','Tutor workspace'),('phase10_workspace_final_dark.jpg','Dark tutor workspace'),('phase10_visual_final_dark.jpg','Integrated dark visual panel'),('phase10_hindi_gate.jpg','Hindi question input; confirmation boundary is recorded in the paired text snapshot'),('phase10_hinglish_gate.jpg','Hinglish confirmation boundary')]:
 if (E/name).exists():report+='!['+caption+'](01_educational_models/experiments/phase10_ui_20261201/'+name+')\n\n'
report+='''
The initial 390×844 mobile view had a document width of exactly 390 pixels. Earlier desktop/tablet/mobile measurements and the final resumed 1280×720 check showed no document-width overflow. The resumed browser confirmed the native PDF hint is now “10MB per file,” loading remains disabled without a file, Hindi and Hinglish are detected, and solving is disabled until an English interpretation is confirmed. No additional translation inference was requested in this last UI check. The real translation attempts and their failures remain in the Phase 9A report. Measurements and scope are recorded in `01_educational_models/experiments/phase10_ui_20261201/browser_verification.json`. A missing artifact or uncompleted interaction must not be read as a pass. No real microphone recording was tested during this UI phase; earlier voice verification evidence remains separate. The stopped local server was restarted from the Documents copy on 2 December; no existing answer was recoverable across that process restart.

## Modified files

'''+ '\n'.join('- `'+name+'`' for name in files)+'''

Evidence, original UI snapshots, regression logs/XML, screenshots and reproducible local scripts are under `01_educational_models/experiments/phase10_ui_20261201/`. `final_evidence.json` records source hashes, export availability and exact test results. These checks compare Python sources and the frozen benchmark; they are not a new full cryptographic audit of large model files. No model/dataset asset was written.

## Run and mentor demonstration

The final local student demo uses `http://127.0.0.1:8535/`. Start a fresh process when the port is free; existing development servers need restarting after Python-module changes:

```powershell
Set-Location 'C:\\Users\\vansh\\Documents\\Codex\\robovaani-model-research'
.\\start_bolomedha.ps1 -CheckOnly
.\\start_bolomedha.ps1 -Port 8535
```

1. Explore each subject card and choose a prepared question. It should fill the question box, not start generation.
2. Mathematics: plot `y=x^2-4`; inspect roots/vertex, switch reading views, select a graph element, zoom, clear/reset and download.
3. Physics: use the convex-lens beyond-2F or explicit parallel-resistor example. Illustrative scales must remain labelled.
4. Chemistry: show ethanol; its structure comes from validated molecular data.
5. Biology: show the brain or heart; select only registered regions. Approximate region outlines are not tissue segmentation or medical approval.
6. Computer Science: visualize bubble sort for `[5,3,8,1,2]`; move the deterministic frame slider.
7. Try Hindi/Hinglish text, review the English-interpretation gate, and retain any rejected/unavailable rendering. Do not advertise autonomous multilingual tutoring or Hindi microphone support.
8. Switch themes and narrow the viewport. Save an explanation before closing or restarting the session.

## Remaining limitations and next steps

- Independent visual/design review and qualified accessibility review are still recommended. Native Streamlit behavior and CSS selector compatibility should be checked after any dependency upgrade.
- Session history is a short prompt list, not durable conversations; disconnect/restart recovery is limited. Clipboard acknowledgment needs a real external-paste check on the target browser.
- Overview is a display mode, not a newly generated simplified explanation. Practice ideas are prepared examples, not adaptive assessment. No read-aloud or multilingual ASR model was installed.
- Underlying classification uncertainty, unsupported diagrams, Qwen repetition/truncation, inaccurate explanations and unreliable translation remain visible. Phase 9A has no educator-approved accuracy benchmark; this redesign makes no model-accuracy claim.
- Next work should prioritize educator-reviewed answer quality and language intent, persistent-history privacy requirements if desired, a screen-reader pass, and independently reviewed UI feedback. Any additional speech/TTS download requires separate approval.

No deployment, publication, final release package, ZIP, commit, push, model training or checkpoint promotion was performed. The application remains ready for further mentor-directed development.
'''
(D/'PHASE_10_UI_UX_REPORT.md').write_text(report,encoding='utf-8')
for source in R.glob('phase10_*.py'):
 if source.is_file():shutil.copyfile(source,E/source.name)
print('Wrote PHASE_10_UI_UX_REPORT.md; validated tests, source boundaries and benchmark hashes; recorded export availability honestly.')
