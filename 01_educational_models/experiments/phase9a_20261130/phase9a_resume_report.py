"""Append measured checkpoint completion; preserve the existing report/evidence."""
from pathlib import Path
import json,hashlib,shutil,xml.etree.ElementTree as ET,ast
D=Path(r'C:\Users\vansh\Documents\Codex\robovaani-model-research')
E=D/'01_educational_models/experiments/phase9a_20261130'
R=Path(__file__).parent
m=json.loads((E/'resume_final_statistics.json').read_text('utf-8'))
o=m['overall'];names={'en':'English','hi':'Hindi','hi-Latn':'Hinglish'}
lines=[]
for lang,v in m['per_language'].items():
    lines.append(f"| {names[lang]} | {v['subject_matches']}/{v['n']} ({v['subject_agreement']:.1%}) | {v['complete']} | {v['failed']} / {v['truncated']} | {v['numeric_matches']}/{v['numeric_checked']} | {v['language_hint_matches']}/{v['complete']} | {v['mean_seconds']:.2f} | {v['median_seconds']:.2f} |")
subject_lines=[]
for subject,v in m['per_subject'].items():
    cm=o['subject_class_metrics'][subject]
    subject_lines.append(f"| {subject} | {v['subject_matches']}/{v['n']} | {cm['precision']:.3f} | {cm['recall']:.3f} | {cm['f1']:.3f} | {v['chapter_matches']}/{v['chapter_mapped']} | {v['complete']} | {v['truncated']} | {v['numeric_matches']}/{v['numeric_checked']} | {v['mean_seconds']:.2f} | {v['median_seconds']:.2f} |")
joint=[]
for subject,values in m['per_subject_language'].items():
    joint.append('| '+subject+' | '+' | '.join(f"{values[l]['subject_matches']}/{values[l]['n']}" for l in names)+' |')
tests={}
for name in ('resume_guard_regression.xml','resume_guard_final.xml'):
    suites=list(ET.parse(E/name).getroot().iter('testsuite'))
    tests[name]={k:sum(int(s.get(k,0)) for s in suites) for k in ('tests','failures','errors','skipped')}
assert tests['resume_guard_final.xml']['tests']==82 and tests['resume_guard_final.xml']['failures']==0 and tests['resume_guard_final.xml']['errors']==0
p=D/'BOLOMEDHA_PHASE9A_MULTILINGUAL_REPORT.md'
backup=E/'BOLOMEDHA_REPORT_BEFORE_RESUME.md'
if not backup.exists():shutil.copyfile(p,backup)
text=p.read_text('utf-8')
assert '## 13. Saved-checkpoint completion' not in text
intro='Latest continuation: the completed 150 records were reused without new benchmark inference. The strengthened edited-question guard and final aggregate statistics are documented in section 13; prior evidence remains below.\n\n'
text=text.replace('# BoloMedha — Phase 9A: Multilingual Intelligent Tutoring\n\n','# BoloMedha — Phase 9A: Multilingual Intelligent Tutoring\n\n'+intro,1)
text+='''

## 13. Saved-checkpoint completion

The Documents repository, current source hashes, frozen manifest, all 150 unique response IDs, previous test results and latest server logs were inspected before changes. Neither the complete benchmark nor the five-subject pre-development work was repeated. `resume_checkpoint_hashes.json` and `resume_final_statistics.json` prove the raw responses, question file, manifest, pilot observations and earlier metrics stayed byte-for-byte unchanged. This completion uses the saved observations only; no classifier or model inference is required to calculate its statistics.

### Completed question-form guard

The earlier guard accepted action words anywhere in a sentence, allowing declarative text such as “We calculate the current as 3 A.” It also checked newly generated drafts but did not validate question form again after editing. The final guard requires a question/request clause, supports a premise followed by a task and numbered multipart requests, ignores code/quoted output/URLs/formulas as evidence of a request, and rejects obvious fragments. The reviewed draft is checked on every rerun; invalid scientific signatures or missing question form disable confirmation and prevent solving. Cache revision is `phase9a-20261201-v5-edited-question-form`.

This is deliberately a conservative format check, not a grammar model or semantic-equivalence verifier. It can reject valid unusual phrasing and cannot prove that a translated question retains negation, conditions, requested quantities or scientific meaning. Student review remains mandatory, and does not make a question educator-approved gold.

The first focused resumed regression had 81 passes and one failure: removing a code prefix exposed “is the output” and falsely treated it as a question. A non-prose sentinel fixed that edge case. The failed XML is retained. The corrected run passed **82 tests**, with zero failures/errors/skips, covering the multilingual boundary, actual Streamlit controls, branding and universal visual UI. The prior **794-pass broad run** and **71-pass final run** remain historical evidence; these counts overlap and must not be added together or described as educational accuracy. The full broad suite was not rerun because the resumed source changes are limited to the question-form boundary and its tests.

### Final overall statistics from the existing 150 records

'''+f'''Active subject agreement: **{o['subject_matches']}/{o['n']} ({o['subject_agreement']:.2%})**. Raw DistilBERT subject agreement: **{o['raw_subject_matches']}/{o['n']} ({o['raw_subject_matches']/o['n']:.2%})**. Aggregate active-routing macro precision/recall/F1: **{o['macro_precision']:.3f} / {o['macro_recall']:.3f} / {o['macro_f1']:.3f}**. These are agreements with provisional AI-authored labels across 50 correlated families, not independent educator-verified accuracy.

Chapter agreement: **{o['chapter_matches']}/{o['chapter_mapped']} ({o['chapter_matches']/o['chapter_mapped']:.2%})** among mapped references. Conditional on a correct routed subject: **{o['chapter_conditional_matches']}/{o['chapter_conditional_n']}**. Difficulty agreement, normalizing capitalization only: **{o['difficulty_matches_case_insensitive']}/{o['n']}** against provisional easy/moderate/tough labels. Difficulty is rubric-dependent; no qualified difficulty evaluation is implied.

**{o['complete']} complete JSON responses; {o['failed']} failed responses, all {o['truncated']} truncations.** A complete JSON object is not a correct answer. The existing conservative final-number screen matched **{o['numeric_matches']}/{o['numeric_checked']}** assessable cases; this cannot establish overall answer correctness, units, reasoning quality or correctness of every requested result. There are zero independently educator-approved reference answers. Educational accuracy, comprehension, pedagogy, hallucination rate and translation equivalence therefore remain unestablished.

Overall mean total latency: **{o['mean_seconds']:.2f} s**; overall median: **{o['median_seconds']:.2f} s**. All 150 timings and the extreme observation are included in both calculations.

'''+'''### Language-wise diagnostics

| Language | Active subject agreement | Complete JSON | Failed / truncated | Narrow numeric matches / checked | Expected language hint / complete | Mean total s | Median total s |
|---|---:|---:|---:|---:|---:|---:|---:|
'''+ '\n'.join(lines)+'''

Language hints measure script/curated Roman-Hindi markers, not fluency or educational intent. The production confirmed-English pathway is separate from this direct-language raw-model benchmark. The diagnostic token budget is 600; the unchanged production generation limit and the separate bounded translation budget must not be conflated with it.

### Subject-wise diagnostics, pooling the three language variants

| Reference subject | Routing matches / n | Precision | Recall | F1 | Exact chapter / mapped | Complete JSON | Truncated | Narrow numeric matches / checked | Mean total s | Median total s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
'''+ '\n'.join(subject_lines)+'''

Mathematics' high recall coexists with low precision because other subjects were frequently routed into Mathematics, particularly for Devanagari input. A high single-class recall or precision in these small provisional samples must not be marketed as subject accuracy.

| Reference subject | English subject matches | Hindi subject matches | Hinglish subject matches |
|---|---:|---:|---:|
'''+ '\n'.join(joint)+'''

### Eight-hour outlier retained

'''+f'''`{m['latency_outlier']['id']}` took **{m['latency_outlier']['seconds']:.2f} seconds ({m['latency_outlier']['hours']:.2f} hours; about 8 h 45 min)**. The record assigns **{m['latency_outlier']['routing_seconds']:.2f} s** to routing/review, including **{m['latency_outlier']['routing_timings_ms']['chapter_ms']/1000:.2f} s** chapter review and **{m['latency_outlier']['routing_timings_ms']['difficulty_ms']/1000:.2f} s** difficulty review. Raw answer generation took **{m['latency_outlier']['answer_seconds']:.2f} s**. Thus the observation must not be described as eight hours of Qwen answer generation. The evidence does not establish whether system sleep, scheduling, a blocked review request or another interruption caused the elapsed interval; it is not a measure of continuous CPU work. No observation was removed or replaced. Means and medians are both retained to make its effect visible.

'''+'''### Live Hindi/Hinglish continuation

The new build runs on localhost port 8534, leaving the earlier 8533 page/session available. The local Ollama inventory confirmed the existing `qwen2.5:3b` Q4_K_M model; no model, threshold or inference configuration was changed. Browser attempts use new development probes, not training or protected test records. Results, including unavailable/rejected interpretations, are retained separately from the frozen 150-item benchmark. A citation token/link inside a probe tests byte preservation only; it does not make that link retrieved evidence or establish that its content supports a generated answer.

Three attempts were initially unavailable/rejected: Hindi and Hinglish root requests containing `y = x² − 9` and `[R1](https://docs.sympy.org/latest/modules/solvers/solvers.html)`, and the Hinglish terminology request “Ohm's law explain karo. I=V/R ka meaning batao.” No confirmation or solve path appeared for these attempts. The student UI does not expose the exact internal exception, so the reason cannot be assigned specifically to model timeout, question form, notation locks, citation locks or language checks from the browser alone. These are real integration failures, not successful multilingual tutoring. Unit tests establish byte preservation/rejection mechanics; they do not turn these failed live attempts into passes.

The separate Hindi request `मानव हृदय का चित्र दिखाओ।` produced `Draw the picture of a human heart.` The original request remained visible. Editing the draft to `We draw the picture of a human heart.` visibly disabled confirmation and solving; restoring the original imperative restored an unchecked confirmation control. This directly verifies the completed edit guard without a second Qwen interpretation request. The continuation's final answer/visual observations are recorded below.

### Files and next steps

Resumed production edits: `01_educational_models/src/multilingual/translation.py`, `01_educational_models/src/multilingual/streamlit_ui.py`, `01_educational_models/src/multilingual/config.py`. Regression additions: `tests/test_multilingual_phase9a.py`. This report was completed and new evidence/statistical scripts, JSON, XML and screenshots were saved under the existing `01_educational_models/experiments/phase9a_20261130/` folder. The complete Phase 9A source inventory remains in section 10; the resumed hashes are in `resume_source_inventory.json`.

Recommended next work: obtain bilingual educator review of question intent and answer semantics; improve bounded rejection diagnostics; assess deterministic localized explanations; retain all Phase 8 reasoning issues; and measure a separately approved Hindi ASR pilot before making multilingual microphone claims. Additional speech/TTS downloads require explicit approval. Existing English Vosk and its limits remain unchanged. Do not promote these development probes into gold or training data.
'''
p.write_text(text,encoding='utf-8')
paths=[D/'01_educational_models/src/multilingual'/name for name in ('translation.py','streamlit_ui.py','config.py')]+[D/'tests/test_multilingual_phase9a.py']
inventory={str(p.relative_to(D)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
for p in paths:ast.parse(p.read_text('utf-8'))
(E/'resume_source_inventory.json').write_text(json.dumps(inventory,indent=2),encoding='utf-8')
for name in ('phase9a_resume_patch.py','phase9a_fix_guard_code.py','phase9a_resume_statistics.py','phase9a_resume_report.py'):
    shutil.copyfile(R/name,E/name)
print('Appended final overall, subject/language diagnostics, unchanged-record evidence, outlier breakdown and guard results.')
