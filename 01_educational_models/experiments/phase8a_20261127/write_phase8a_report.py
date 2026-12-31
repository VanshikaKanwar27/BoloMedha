"""Write requested development report only after actual evidence is complete."""
from pathlib import Path
import json,hashlib,xml.etree.ElementTree as ET,shutil,sys
s=Path(__file__).parent;w=Path(r'C:\Users\vansh\Documents\Codex\robovaani-model-research')
summary=json.loads((s/'comparison_summary.json').read_text());models=json.loads((s/'model_audit.json').read_text());runtime=json.loads((s/'runtime_evidence.json').read_text());changes=json.loads((s/'changes.json').read_text())
assert not changes['unexpected_source_changes'] and not changes['mismatches']
protection=json.loads((s/'preservation_before.json').read_text());bad=[]
for path,expected in protection['protected'].items():
    p=Path(path);actual=hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None
    if actual!=expected:bad.append(path)
preserved={'files_checked':len(protection['protected']),'mismatches':bad,'qualification':'Hash comparison of registered model/data/assets/policy/annotation artifacts in Documents; original OneDrive was not a write target.'}
(s/'preservation_after.json').write_text(json.dumps(preserved,indent=2));assert not bad,bad
tests=ET.parse(s/'final_offline_tests.xml').getroot();suites=list(tests.iter('testsuite'))
test_counts={k:sum(int(t.get(k,0)) for t in suites) for k in ['tests','failures','errors','skipped']};assert not test_counts['failures'] and not test_counts['errors']
live=json.loads((s/'live_streamlit_smoke.json').read_text());assert live['rows']
b,a=summary['baseline'],summary['after'];p=summary['paired_screens']
def f(n):return f'{n:.2f}'
def arm_line(title,key):
    x,y=b['overall'][key],a['overall'][key]
    return f'| {title} | {f(x) if isinstance(x,float) else x} | {f(y) if isinstance(y,float) else y} |'
lines=['# RoboVaani Phase 8A — Model quality and answer reliability',
'\nDevelopment evidence collected 2026-11-27–28. Work was confined to the Documents working repository. No training, model replacement, threshold change, paid service, new model download, commit or push. Phase 7E remains OPEN: this phase supplies no new real microphone evidence.',
'\n**Assessment:** targeted engineering fixes work, but overall educational-quality improvement is not established. Actual explanations still contain serious scientific/reasoning errors, and the compound equilibrium case regresses. More matched final-result screens do not make the current system a verified autonomous tutor. Independent review is required.',
'\n## 1. Existing architecture and audited evidence',
'\nStudent Streamlit → input/completeness preflight → fine-tuned DistilBERT subject classifier and existing confidence/review policy → trained Mathematics/Physics chapter pipelines or taxonomy-constrained Qwen chapter review → trained difficulty pipeline and existing review → optional permission-aware RAG/PDF evidence → validated local answer contract when applicable, otherwise local Qwen → limited deterministic checks and at most one correction → structured answer, citations and optional visual. Universal visual commands reuse their existing offline Vosk backend and do not need answer regeneration.',
'\n| Active component | Actual implementation | Qualification |',
'|---|---|---|',
'| Subject | DistilBERT sequence classifier: 6 layers, width 768, 12 heads, five labels | Existing fine-tuned pretrained transformer; not trained from scratch |',
'| Mathematics chapter | TF-IDF + logistic regression, 17 labels | Existing in-house fitted classifier |',
'| Physics chapter | TF-IDF + logistic regression, 13 labels | Existing in-house fitted classifier |',
'| Difficulty | TF-IDF + logistic regression, Easy/Moderate/Tough | Existing in-house fitted classifier; uncertain labels remain a limitation |',
'| Other chapter decisions | Existing frozen taxonomies and local Qwen review | Not new trained chapter checkpoints |',
'| Answers | Ollama qwen2.5:3b, 3.1B Q4_K_M | Pretrained inference, no Qwen fine-tuning in Phase 8A |',
'| Supporting systems | Local solvers/verifiers, optional curriculum fixture retrieval/PDF evidence, 16 visual kinds, Vosk interaction, educator dashboard | Preserved |',
'\nThe active sklearn pipelines were deserialized for architecture/label checks. The real classification diagnostic loaded the active subject/checkpoint bundle. `model_audit.json` records paths, hashes, labels, saved-row confusion matrices and macro precision/recall/F1. Historical figures were recalculated from the bound saved predictions; they were not newly evaluated as independent accuracy.',
'\n| Historical source-label evaluation | n | Agreement | Macro F1 |',
'|---|---:|---:|---:|']
for name,m in models['historical_exposed_metrics'].items():
    r=m['recomputed'];lines.append(f"| {name} | {r['n']} | {100*r['accuracy']:.2f}% | {r['macro_f1']:.4f} |")
lines += ['\nAll four historical evaluations are exposed source-label metrics. Their saved checkpoint/dataset hashes and prediction-to-row bindings matched. They are **not independent educator-verified production accuracy**. Existing training infrastructure and registries were reused for audit; no production model training or candidate promotion was launched. Automated tests may exercise isolated toy fixtures and training-code safeguards.',
'\n## 2. Baseline evaluation methodology',
'\nNo usable existing 100-question answer benchmark was located in the audited evaluation files. Existing resources include a 60-question provisional classification diagnostic, 16-case workflow smoke evidence and a smaller answer suite. Instead of inventing 100 verified references, this phase froze an original AI-assisted 30-question development pilot: six per subject, with two each at provisional Easy/Moderate/Tough workload levels. No difficulty hint is educator gold. No educator-approved answer set exists in the audited annotation database (zero approvals).',
'\n`frozen_cases.json` contains every question, reference, calculation/source basis, provenance and provisional label. It was frozen before the baseline responses. No protected record was added to training or retrieval; no held-out classifier policy was tuned. This exposed development pilot is not a blinded test, representative population sample or evidence of general NCERT/JEE/NEET/Olympiad accuracy. Pretraining contamination cannot be excluded.',
f"\nFrozen-case SHA-256: `{hashlib.sha256((s/'frozen_cases.json').read_bytes()).hexdigest()}`.",
'\nBoth arms use the actual answer pipeline and local Ollama, with identical question order and fixed subject/chapter/difficulty hints, `prefer_local=False`, RAG disabled. Classification is deliberately excluded from the paired answer comparison. Deterministic references and repairs remain active in both arms, so these are **workflow outcomes**, not raw-Qwen-only scores. Every raw response, prompt, token count, duration, correction and final answer is retained. Separate live classification and actual Streamlit checks cover integration.',
'\nUnchanged generation options: temperature 0, seed 42, context 4096, answer cap 900 tokens; review cap 120. `top_p` is not explicitly supplied, so no backend-default value is asserted. Existing transport settings retain 5 s connect, 180 s answer-read, 90 s review-read and 180 s queue timeouts. At most one answer correction. No token-limit increase was made.',
f"\nLocal Ollama version: `{runtime.get('ollama_version',{}).get('version','unavailable')}`. Model digest: `357c53fb659c5076de1d65ccb0b397446227b71a42be9d1603d46168015c9e4b`. Package versions and environment paths are in `runtime_evidence.json`.",
'\nThe fixed evaluator uses safe polynomial equivalence, scalar/unit parsing, independent atom accounting, explicit result/term screens, actual sorting execution, and read-only SQLite result comparisons on two fixed fixtures. It does not use Qwen as a judge. Full scientific entailment, complete derivations and reasoning quality are not educator-scored. Two qualitative equilibrium cases remain outside automatic semantic grading. Unparseable results are unassessed. Root binding, energy-unit parsing and equivalent inline fractions were corrected/normalized symmetrically for both arms; evaluator regression fixtures and a conflicting-fraction abstention check document those changes. Frozen reference values were not changed. The unchanged model was never tuned to a grading-format workaround.',
'\n## 3. Measured weaknesses and root causes',
'\n| Evidence | Confirmed baseline behavior | Root cause and scope |',
'|---|---|---|',
'| P05, frictionless vertical drop | Final speed 50 m/s instead of 10 m/s; energy 100 J | Missing supported mechanics check; method clause “using energy conservation” incorrectly became an extra requested result |',
'| P06, sticking collision | Final signed velocity −1 m/s and energy lost 8 J instead of +2 m/s and 12 J; no correctness check | Unsupported mechanics final-result verification and inadequate numerical structure |',
'| M03, polynomial derivative | Correct derivative but two calls | Scalar formatting demanded numerical substitution for a symbolic task |',
'| C02, methane balancing | Correct final equation with wrong intermediate oxygen counts | Final-result success is insufficient to establish correct explanatory reasoning |',
'| C03, iron oxidation balancing | `2Fe + 3O2 -> 2Fe2O3` | No final neutral-equation atom-accounting coverage |',
'| C04, limiting reagent | Correct limiting species but wrong product and excess amounts | Limiting-reagent computation remains outside the new balanced-equation check |',
'| B05, multiple offspring | Correct-reference family question ended uncertain after inappropriate single-offspring checks | Single-child monohybrid reference over-applied to a family event; reproduced with a controlled draft as well |',
'| B06, linkage | Final percentages total 120% | General genetic linkage reasoning remains model-generated and unverified |',
'| S05, JOIN aggregation | Executable query adds department ID to requested projection | Exact fixture/output-shape mismatch; not a SQL syntax failure |',
'| S06, DFS explanation | Final keywords are present, but steps confuse revisiting a finished node with a cycle | Term-screen success does not establish reasoning correctness; actual production status is not_checked |',
'| C06, two inert-gas conditions | Uncertain after bounded correction | Existing mechanical-condition checker handles one case at a time; compound scenarios exceed coverage |',
'\nThe baseline C05 final equilibrium direction and K were corrected, but a worked explanation still used misleading pressure-dependent wording about K. A successful limited final check is not certification of every explanatory sentence. B02 correctly named RNA but previously lacked a direct ordinary-transcription product check. These gaps remain distinct from demonstrated wrong final results.',
'\n## 4. Implemented improvements',
'\n- Use symbolic-calculation structure for supported polynomial derivatives and difficulty-sensitive concise guidance, without forcing invented numerical substitutions.',
'- Add tightly gated mechanics references for explicit frictionless vertical drop from rest and one-dimensional sticking collisions with negligible external impulse. Check labelled final quantities and units; distinguish signed velocity from speed. No general mechanics claim is made.',
'- Do not treat “using/by/via [method]” as an additional requested numerical output. Preserve the method in the original question.',
'- Bound monohybrid references/contracts to ordinary single-offspring events; abstain for multiple offspring, expected counts and conditional probabilities. Do not overwrite a family event with the one-child result.',
'- Check simple neutral final chemical equations for atom conservation using the existing bounded formula machinery; abstain for unsupported grouped/ionic or multiple equations. This does not establish chemical feasibility, mechanism or a correct limiting-reagent calculation.',
'- Check ordinary DNA-replication/transcription products while excluding reverse transcription, RNA-virus replication and primer-related exceptions. Full molecular biology explanations remain unverified.',
'- Recognize exact scalar fractions and short explicit arithmetic embedded in prose, with code/counterexample exclusions. Respect tightly bounded displayed decimal rounding and avoid treating percentages as unscaled numbers.',
'- Compare dimensions only for two complete quantity literals; abstain when a symbolic variable or multiplication remains. This prevents F=ma substitutions from being mistaken for force-to-mass conversions while retaining prefix and dimensional mismatch checks.',
'- After a failed scientific/mechanics correction, retain the invalid draft separately and display uncertainty instead of claiming a verified replacement. Preserve the one-correction limit.',
'- Disclose generated, unverified source links without replacing executable SQL or claiming that the links were checked. RAG source provenance remains separate.',
'- Change only the answer-cache revision so previous generated answers are invalidated; retain classifier cache policy, classifier thresholds, checkpoints, visual geometry, speech pipeline and recognition thresholds.',
'\n## 5. Before-and-after comparison',
'\nAn initial after-run was stopped after 12 completed questions when it exposed the existing symbolic-unit comparison bug. Every completed response is retained under `partial_after_before_quantity_guard/`, with the stop reason; none is mixed into the final comparison. After the general guard and regressions, the full 30-question after-arm was restarted from the first question. This is development iteration, not an untouched test or a best-of-multiple-response score.',
'\nThese are narrow fixed-reference **screens**, not educational answer-accuracy percentages. The denominator can change when an uncertain/unparseable final becomes assessable; the paired subset below makes that visible.',
'\n| Observed measure | Baseline | After |',
'|---|---:|---:|']
for title,key in [('Questions','n'),('Runtime exceptions','errors'),('Assessable fixed-reference screens','reference_screens_assessed'),('Matched screens','reference_screens_matched'),('Unassessed final answers','not_assessed'),('Uncertain status','uncertain'),('Limited verifier passes','verification_limited'),('Failed verifier checks','verification_failed'),('Verifier not checked','verification_not_checked'),('Actual Ollama calls','ollama_calls'),('Mean answer wall time, s','mean_seconds')]:lines.append(arm_line(title,key))
lines += [f"\nBoth-arm assessable subset: {p['n']} cases; {p['before_matched']} matched before and {p['after_matched']} after. Screen improvements: {', '.join(p['fixed']) or 'none'}. Screen regressions: {', '.join(p['regressed']) or 'none'}. Newly assessable: {', '.join(p['newly_assessable']) or 'none'}. Lost assessment: {', '.join(p['lost_assessment']) or 'none'}. See per-case scopes and actual final answers in `comparison_summary.json`; a matched term or fixture is not whole-answer proof.",
f"\nTruncated Ollama calls (actual done_reason=length): {b['call_evidence']['truncated_calls']} before, {a['call_evidence']['truncated_calls']} after. Call errors: {b['call_evidence']['call_errors']} before, {a['call_evidence']['call_errors']} after. No context/generation limit was changed. Repetition/malformed-response safeguards and bounded correction remain in the existing pipeline and automated tests.",
'\n## 6. Per-subject results and routing diagnostic',
'\n| Subject (six questions each) | Baseline matched / assessed | After matched / assessed | Calls before → after | Mean seconds before → after |',
'|---|---:|---:|---:|---:|']
for subject in sorted(b['by_subject']):
    x,y=b['by_subject'][subject],a['by_subject'][subject]
    lines.append(f"| {subject} | {x['reference_screens_matched']} / {x['reference_screens_assessed']} | {y['reference_screens_matched']} / {y['reference_screens_assessed']} | {x['ollama_calls']} → {y['ollama_calls']} | {f(x['mean_seconds'])} → {f(y['mean_seconds'])} |")
c=summary['classification_diagnostic']
lines += [f"\nSeparate actual-model routing diagnostic: {c['n']} questions, {c['errors']} errors, subject-hint agreement {c['subject_hint_agreement']}/{c['n']}, exact chapter-hint agreement {c['chapter_exact_hint_agreement']}/{c['n']}, difficulty-hint agreement {c['difficulty_hint_agreement']}/{c['n']}. These are provisional authored hints, not educator accuracy; chapter aliases and overlapping class-level topics require manual taxonomy review. {c['ollama_calls']} local review calls, mean {f(c['mean_seconds'])} s. The original thresholds and routing policy were not tuned or changed. Actual predictions, confidence, warnings and stage timings are in `classification_diagnostic.json`.",
'\nThe three exact chapter disagreements illustrate this limitation: basic multiplication M01 was assigned Circles, but the provisional Sequences and Series hint is itself not defensible gold; a basic-arithmetic taxonomy/abstention gap needs review. M06 quadratic/line intersections mapped to Straight Lines rather than the Quadratic Equations hint. S01 dictionary length mapped to Data Types and Operators rather than the Dictionaries hint. The latter two need curriculum-granularity review. Difficulty agreement with these workload hints is not a measured difficulty-classifier accuracy.',
'\n## 7. Verification coverage and performance interpretation',
'\nThe independent pilot screens and production verifier serve different purposes; their counts must not be conflated. `passed_limited` means only listed supported checks passed, not that the entire answer is scientifically correct. `not_checked` remains a visible limitation. Qwen explanations, unsupported derivations, arbitrary algorithms, chemical feasibility, linkage genetics and compound equilibrium cases require further review.',
f"\nMedian answer wall time: {f(b['latency']['median_seconds'])} → {f(a['latency']['median_seconds'])} s. Nearest-rank p95: {f(b['latency']['p95_seconds'])} → {f(a['latency']['p95_seconds'])} s. Total question wall time: {f(b['latency']['total_seconds'])} → {f(a['latency']['total_seconds'])} s. Actual per-call token/duration/queue/load telemetry is retained. Runs were sequential, not randomized repeated trials; cold/warm caches, minor audit activity and host load can affect timing. The stopped first 12 after-questions may also warm the prompt-prefix cache for their restarted counterparts. These observations are not a causal speedup claim. Added checks are local; they add no mandatory extra model call, but can trigger the existing single correction when a check fails.",
'\n## 8. Automated and actual application verification',
f"\nFinal offline regression: **{test_counts['tests']-test_counts['skipped']} passed, {test_counts['failures']} failed, {test_counts['errors']} errors, {test_counts['skipped']} skipped**; integration-marked cases are separately deselected by the command. Exact pytest output and JUnit XML are retained. The initial targeted run had 49 passes and one failure because a percentage was treated as an unscaled scalar; that defect was fixed and the later targeted run passed 58 tests. The initial broad run had 1,318 passes and one false series-circuit arithmetic failure; it is retained under `first_offline_attempt/`. The rounding defect was corrected and the subsequent broad run passed 1,323 tests before the final scope regressions were added. Five rounding/speed-scope checks passed separately (58 deselected). After the symbolic-unit guard, **73 focused tests passed**, including the existing literal-conversion regression. These counts overlap and must not be added as unique tests.",
'\nThe full offline suite includes existing classifier behavior, RAG permission/citation handling, PDF workflows, annotation safeguards, failure behavior, all 16 visual kinds, shared voice parsing/UI, state isolation, highlighted PNG/SVG output and clearing regressions. It uses mocks/fixtures where appropriate; offline tests are not real-microphone evidence or educational accuracy.',
'\nActual student Streamlit application checks use Streamlit AppTest with real local classifiers and Ollama, not mocked answers. They are headless application checks, not browser/microphone checks:',
'\n| Case | Subject hint | App/software pass | Wall seconds | Rerun extra Ollama calls |',
'|---|---|---|---:|---:|']
for r in live['rows']:lines.append(f"| {r['id']} | {r['subject_hint']} | {r['software_pass']} | {f(r['seconds'])} | {r.get('rerun_extra_ollama_calls','n/a')} |")
lines += ['\nActual classification, answer, exceptions and call telemetry for these checks are in `live_streamlit_smoke.json`. Only 2/5 planned checks completed (Mathematics and Physics). The runner ended with exit code 1073807364; its log does not establish the cause. Chemistry, Biology and Computer Science app checks have no completed measurements in this run and are not counted as passes. A software pass establishes successful display/workflow persistence; it does not certify full answer quality. Phase 7E real microphone verification, background-noise tests and browser download acceptance remain pending. Speech models, aliases and confidence thresholds were not changed.',
'\nRecent prior integration evidence is retained separately: 20 real workflow checks were executed before Phase 8A (17 initial passes and three callback-accounting failures); the three failed checks passed on targeted rerun after the reporting fix. Those are historical integration results, not a newly repeated 20-case Phase 8A run.',
'\n## 9. Remaining limitations',
'\n- Zero educator-approved independent gold answers. This small exposed pilot cannot establish general accuracy, reasoning-quality improvements or statistical significance.',
'- Narrow result/term/fixture screens can miss contradictions or valid alternate formatting; unassessed cases and individual failures require inspection. Exact SQLite fixture agreement is not proof across all databases/dialects.',
'- Classifier/difficulty labels and chapter taxonomy remain imperfect. No threshold, checkpoint or routing-policy improvement is claimed.',
'- Compound inert-gas scenarios, limiting-reagent quantities, linkage-genetics distributions and full scientific reasoning remain only partially or not deterministically checked. Inspect actual after-run outcomes rather than assuming these are fixed.',
'- Intermediate chemical atom-count prose remains erroneous in the inspected methane example despite a correct balanced final equation. Repetition detection can also retry useful repeated count lines. A deterministic worked-count presentation is a priority for the next cycle.',
'- The iron-balancing after-answer has correct final coefficients but invents FeO/FeO2 intermediates in its explanation. Final atom conservation does not enforce formula preservation throughout worked steps. This is a high-priority unresolved teaching failure; do not treat the answer as fully verified.',
'- Confirmed remaining verifier bug: `answer_verification.py` requires K to be repeated inside the structured `equilibrium_constant` value. An otherwise correct “Remains unchanged” slot is rejected. `structured_slot_probe.json` reproduces the false rejection with a different gas reaction and contrasts it with an explicitly named slot. The live compression draft also contains an independently wrong Q claim, so simply accepting the final K slot would not establish correct reasoning. Proper slot binding and physically gated Q-claim checks are priorities for independent review.',
'- The new mechanics checks accept only explicit bounded assumptions and recognized SI result formats; grouped/ionic chemical equations and general symbolic/scientific claims abstain.',
'- Local inference remains slow on this machine. No expensive repeat evaluation or model promotion was performed. Generated source links are disclosed, not automatically validated.',
'- No new microphone recording, external API, model download or educator approval was created. Phase 7E is still open.',
'\n## 10. Files modified and reproducibility',
'\nPhase 8A source/test files:',
*['- `'+p+'`' for p in changes['changed_files']],
'\nRequested report: `ROBOVAANI_PHASE8A_MODEL_QUALITY_REPORT.md`. The universal-voice report receives only a status note acknowledging the newer user instruction to begin Phase 8A while microphone acceptance remains pending.',
'\nEvidence directory: `01_educational_models/experiments/phase8a_20261127/`. It contains frozen cases, before/after raw responses and prompts, fixed scorer and self-checks, routing/app evidence, source hashes/baseline source snapshot, model audit, environment details, tests and preservation results. `artifact_inventory.json` lists every evidence file and its hash. No model weights or protected training/test data are copied into the new evidence directory. Runner scripts include local development paths and need adjustment on another machine.',
f"\nProtected registered artifacts checked: **{preserved['files_checked']}**, mismatches **0**. Audited source changes outside the intended set: **0**. This is a preservation check, not a claim that tests validate all model internals.",
'\n## 11. Recommended next cycle',
'\n1. Have independent educators review the frozen responses and reference provenance; create a genuinely independent, source-cleared five-subject answer benchmark with explicit reasoning rubrics and grouped exposure boundaries.',
'2. Review the remaining failed/unassessed cases in `comparison_summary.json`, prioritizing plausible wrong answers that escaped the production verifier. Expand general applicability-gated checks only with counterexamples and abstention tests.',
'3. Separate standalone model quality, end-to-end routed quality and deterministic-solver coverage in future evaluations. Repeat timing under controlled conditions before claiming speed improvements.',
'4. Improve training-data verification and taxonomy alignment through the existing annotation workflow. Keep educator approval and leakage gates; do not fine-tune or promote a candidate on this diagnostic.',
'5. Resume the pending five-subject real-microphone acceptance tests when the user is ready. Do not close Phase 7E or describe simulated recognition as microphone verification.',
'\nReference basis for the source-checked biological/chemical claims includes [OpenStax transcription](https://openstax.org/books/biology-2e/pages/15-2-prokaryotic-transcription), [DNA replication](https://openstax.org/books/biology-2e/pages/14-4-dna-replication-in-prokaryotes), [inheritance](https://openstax.org/books/biology-2e/pages/12-3-laws-of-inheritance), [genetic linkage](https://openstax.org/books/biology-2e/pages/13-1-chromosomal-theory-and-genetic-linkage), [equilibrium perturbations](https://openstax.org/books/chemistry-2e/pages/13-3-shifting-equilibria-le-chateliers-principle) and [SQLite SELECT](https://www.sqlite.org/lang_select.html). These were consulted as references; no textbook PDF or source passage was ingested into retrieval or training.']
review=json.loads((s/'qualitative_review.json').read_text())
assert all(r['after']!='pending' for r in review['rows']),'Finish actual selected-answer review before reporting.'
at=lines.index('\n## 6. Per-subject results and routing diagnostic')
lines[at:at]=['\n### Selected explanation review',
    '\nThe following is AI technical inspection of actual saved explanations, **not educator scoring**. It illustrates both improvements and limitations missed by narrow final-result screens. Baseline observations and counterexamples are in `qualitative_review.json`.',
    '\n| Case | Actual after-run observation |','|---|---|',
    *['| '+r['id']+' | '+r['after'].replace('|','/')+' |' for r in review['rows']]]
report=w/'ROBOVAANI_PHASE8A_MODEL_QUALITY_REPORT.md'
if report.exists():raise SystemExit('Refusing overwrite of an existing independent report')
report.write_text('\n'.join(lines)+'\n',encoding='utf-8')
voice=w/'ROBOVAANI_UNIVERSAL_VOICE_VISUAL_REPORT.md';text=voice.read_text(encoding='utf-8');marker='### Phase 8A priority update — 2026-11-28'
if marker not in text:
    voice.write_text(text+'\n\n'+marker+'\n\nThe user subsequently explicitly directed work to Phase 8A core model quality. Phase 8A proceeded under that newer instruction while Phase 7E remains OPEN. No new real microphone verification is claimed; the acceptance ledger above remains pending. Answer-pipeline changes do not alter Vosk, recognition thresholds, element registries or highlight renderers. See `ROBOVAANI_PHASE8A_MODEL_QUALITY_REPORT.md`.\n',encoding='utf-8')
dest=w/'01_educational_models/experiments/phase8a_20261127'
if dest.exists():raise SystemExit('Refusing overwrite of existing experiment evidence')
dest.mkdir(parents=True)
keep_scripts={'run_arm.py','run_classification.py','live_streamlit_smoke.py','score_pilot.py','score_selfcheck.py','summarize_comparison.py','audit_models.py','runtime_evidence.py','review_details.py','write_phase8a_report.py','resume_comparison.py'}
for pth in s.iterdir():
    if pth.is_file() and (pth.suffix in ['.json','.xml','.log'] or pth.name in keep_scripts):shutil.copy2(pth,dest/pth.name)
for name in ['baseline','after','baseline_src','first_offline_attempt','partial_after_before_quantity_guard']:
    shutil.copytree(s/name,dest/name,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
inventory=[dict(path=p.relative_to(dest).as_posix(),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in sorted(dest.rglob('*')) if p.is_file()]
(dest/'artifact_inventory.json').write_text(json.dumps({'qualification':'Evidence inventory only; no release/submission package. Hashes exclude this inventory itself.','files':inventory},indent=2))
print(json.dumps({'report':str(report),'evidence':str(dest),'tests':test_counts,'preservation':preserved,'live_passes':sum(r['software_pass'] for r in live['rows'])},indent=2))
