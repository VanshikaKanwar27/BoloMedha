from pathlib import Path
import json, shutil, xml.etree.ElementTree as ET

D = Path(r'C:\Users\vansh\Documents\Codex\robovaani-model-research')
E = D/'01_educational_models/experiments/phase9a_20261130'
R = Path(__file__).parent
p = D/'BOLOMEDHA_PHASE9A_MULTILINGUAL_REPORT.md'
text = p.read_text('utf-8')
text = text.replace('It spans an overnight wall-time interruption; its precise cause was not established.', 'Its unusually long wall time includes an interruption whose precise cause was not established.')
anchor = 'Active routing, including its existing chapter/difficulty reviews, is recorded separately for every item.'
text = text.replace(anchor, anchor + ' The benchmark feeds original-language questions directly to the incumbent routing and raw-Qwen probe. It measures that capability, not the new student-confirmed English-interpretation pathway. The nine pilot truncations retain error records but not their partial response text; later full-run truncations retain available partial text. Qwen self-reported subject agreement is restricted to complete responses, unlike the all-50 routing denominator, so it cannot establish superiority over the classifier.')
anchor2 = 'Current fresh checks and browser observations are recorded separately.'
text = text.replace(anchor2, 'Fresh v3 checks retained current, Ohm\'s law and I=V/R=12/4=3 A literally in Hindi (10.97 s), but the surrounding Hindi remained awkward and unverified. The English input draft (8.20 s) was still a declarative fragment; v4 now rejects that exact output through the general question-form guard. This is a format safeguard, not semantic validation. The English-only Hinglish rendering was correctly rejected (10.01 s). Raw responses and timings are retained in `fresh_language_v3.json`. Hindi-only unit spellings and complex notation outside the locks may require a manually entered English question with standard scientific symbols.')
for name in ('final_ui_initial.xml', 'final_ui_v3.xml'):
    suites = list(ET.parse(E/name).getroot().iter('testsuite'))
    counts = [sum(int(x.get(k,0)) for x in suites) for k in ('tests','failures','errors','skipped')]
    line = '| '+name+' | '+' | '.join(map(str,counts))+' |\n'
    text = text.replace('| final_ui.xml |', line+'| final_ui.xml |')
text = text.replace('No confidence threshold was lowered.', 'A later UI regression initially exposed one missing R1 citation lock (64 passed, one failed); adding exact citation-token preservation produced 65 passing tests. The final question-form/UI run passed 71 tests. The broad 794-test run predates these final small guards; the final 71 are an overlapping targeted rerun, not a new broad-suite total. No confidence threshold was lowered.')
shot = R/'phase9a_confirmation.jpg'
if shot.exists(): shutil.copyfile(shot,E/shot.name)
p.write_text(text,encoding='utf-8')
assert '150' in text and '794' in text and '71' in text
assert len([json.loads(x) for x in (E/'full_responses.jsonl').read_text('utf-8').splitlines() if x.strip()]) == 150
print('Report finalized with benchmark caveats, preserved failed checks and final test counts.')
