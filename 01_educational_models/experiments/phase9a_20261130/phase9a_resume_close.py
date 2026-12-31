from pathlib import Path
import json,hashlib,shutil,re
D=Path(r'C:\Users\vansh\Documents\Codex\robovaani-model-research')
E=D/'01_educational_models/experiments/phase9a_20261130'
R=Path(__file__).parent
for p in R.glob('resume_*.txt'):shutil.copyfile(p,E/p.name)
for p in R.glob('resume_*.jpg'):shutil.copyfile(p,E/p.name)
record={'interpretation_attempts':[
 {'language':'hi','question':'y = x² − 9 के मूल निकालो। [R1](https://docs.sympy.org/latest/modules/solvers/solvers.html)','outcome':'unavailable_or_rejected'},
 {'language':'hi-Latn','question':'y = x² − 9 ke roots nikalo. [R1](https://docs.sympy.org/latest/modules/solvers/solvers.html)','outcome':'unavailable_or_rejected'},
 {'language':'hi-Latn','question':"Ohm's law explain karo. I=V/R ka meaning batao.",'outcome':'unavailable_or_rejected'},
 {'language':'hi','question':'मानव हृदय का चित्र दिखाओ।','outcome':'draft_available','draft':'Draw the picture of a human heart.','confirmed_test_question':True,'educator_approval':False},
 {'language':'hi-Latn','question':'Human heart ka diagram dikhao.','outcome':'unavailable_or_rejected'}],
 'edited_guard':{'invalid_text':'We draw the picture of a human heart.','confirmation_disabled':True,'solve_disabled':True,'restoring_valid_request_requires_confirmation':True},
 'heart_workflow':{'subject':'Biology','chapter':'Body Fluids and Circulation','difficulty':'Easy','subject_confidence_percent':75.7,'visual_available':True,'answer_accuracy_verified':False},
 'typed_commands':[{'text':'Mitral valve ko highlight karo.','status':'Highlighted: Mitral valve.'},{'text':'Saare highlights hatao.','status':'Highlights cleared.'}],
 'preserved_solution_dom_characters':2227,'answer_preserved_after_highlight_and_clear':True,
 'optional_hinglish_explanation':'unavailable_or_rejected_original_english_preserved',
 'unavailable_interpretation_causes':'Not established from the generic student UI; model inventory endpoint was available.',
 'real_microphone_test':False,'benchmark_rerun':False}
(E/'resume_browser_results.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
p=D/'BOLOMEDHA_PHASE9A_MULTILINGUAL_REPORT.md'
text=p.read_text('utf-8')
text+='''

### Completed live outcomes for the saved-checkpoint continuation

Five distinct interpretation attempts were made once each: four were unavailable/rejected and one produced an accepted test draft. The separate Hinglish request `Human heart ka diagram dikhao.` was also unavailable/rejected. These small development probes are not a new accuracy benchmark; they demonstrate current integration limitations and are not mixed into the frozen 150 records.

The confirmed Hindi heart request completed as Biology / Body Fluids and Circulation / Easy (75.7% uncalibrated subject confidence), with the existing detailed heart visual. The typed Hinglish command `Mitral valve ko highlight karo.` highlighted the registered mitral region; `Saare highlights hatao.` cleared it. The non-empty 2,227-character solution DOM section remained exactly identical after both actions. These are typed commands, not microphone verification. Prior instrumented tests, rather than DOM inspection alone, establish zero additional model calls for such interactions.

The newly exercised optional Hinglish explanation returned “Language rendering was unavailable or failed preservation checks. Use the original English answer.” The English answer and visual remained visible. There was one rendering attempt, with no retry/best-of selection. The previous live Hindi rendering failure is retained in section 12. Neither optional rendering is certified as scientifically or linguistically correct. Citation-bearing attempts were blocked; only automated preservation mechanics passed, so live citation-preserving translation must not be advertised as validated.

The live English heart explanation also said “a central cavity (the ventricles)” and displayed “None, as the description is based on standard anatomical knowledge.” The first description is misleading about distinct heart chambers; the latter is an awkward uncertainty artifact. The visual's separately selected mitral-valve notes remained correctly structured and distinguished the valve's location and function. This does not certify the full generated explanation. These answer-quality issues remain in the Phase 8 backlog and were not hidden or patched with question-specific rules.

![Completed edited-question guard in the actual browser](01_educational_models/experiments/phase9a_20261130/resume_edited_guard.jpg)

![Mitral valve selected by the typed Hinglish command](01_educational_models/experiments/phase9a_20261130/resume_hinglish_highlight.jpg)

![Actual Hinglish rendering fallback](01_educational_models/experiments/phase9a_20261130/resume_hinglish_rendering.jpg)

Phase 9A implementation/evidence work is complete for review; reliable autonomous multilingual tutoring is not established. The next UI phase may improve presentation but must preserve these safeguards, experimental labels, failed observations and educational limitations. No additional speech/TTS models were downloaded, no model training or promotion was performed, and the original OneDrive repository was not modified.
'''
p.write_text(text,encoding='utf-8')
old=json.loads((E/'resume_checkpoint_hashes.json').read_text('utf-8'))
for name in ('full_responses.jsonl','benchmark_150.json','benchmark_manifest.json','pilot_responses.jsonl','full_metrics.json'):
 assert hashlib.sha256((E/name).read_bytes()).hexdigest()==old[str((E/name).relative_to(D))],name
missing=[x for x in re.findall(r'\]\(([^)]+)\)',text) if not x.startswith(('http:','https:','#')) and not (D/x).exists()]
assert not missing,missing
(E/'resume_completion.json').write_text(json.dumps({'phase9a_implementation_evidence_complete':True,'independent_educational_accuracy_established':False,'benchmark_records_reused':150,'frozen_hashes_unchanged':True,'focused_tests_passed':82,'real_multilingual_microphone_verified':False,'further_model_downloads':False},indent=2),encoding='utf-8')
shutil.copyfile(Path(__file__),E/Path(__file__).name)
print('Phase 9A report/evidence complete; all frozen benchmark hashes retained.')
