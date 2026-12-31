from pathlib import Path
import json,re,ast,hashlib,shutil,xml.etree.ElementTree as ET

D=Path(r'C:\Users\vansh\Documents\Codex\robovaani-model-research')
E=D/'01_educational_models/experiments/phase9a_20261130'
R=Path(__file__).parent
for name in ('phase9a_hindi_rendering_fallback.jpg','phase9a_final_browser_snapshot.txt'):
    shutil.copyfile(R/name,E/name)
p=D/'BOLOMEDHA_PHASE9A_MULTILINGUAL_REPORT.md'
text=p.read_text('utf-8')
text+='''

The final optional Hindi-explanation button was also exercised with real local inference. The UI returned: “Language rendering was unavailable or failed preservation checks. Use the original English answer.” The exact internal failure reason was not exposed by the student UI, so this is recorded as an unavailable/rejected rendering, not a proven particular scientific mismatch. No successful translation or Hindi educational accuracy is claimed for this attempt. The original English answer and atlas remained visible; no retry was used to replace the failure with a preferred outcome. The final browser snapshot and fallback screenshot are retained.

![Actual fallback after the optional Hindi rendering attempt](01_educational_models/experiments/phase9a_20261130/phase9a_hindi_rendering_fallback.jpg)
'''
p.write_text(text,encoding='utf-8')
note=json.loads((E/'final_browser_evidence.json').read_text('utf-8'))
note['optional_hindi_explanation']={'outcome':'unavailable_or_rejected','actual_ui_message':'Language rendering was unavailable or failed preservation checks. Use the original English answer.','precise_internal_cause':'not established from the student UI','english_answer_and_visual_remain_visible':True,'retry':False}
(E/'final_browser_evidence.json').write_text(json.dumps(note,ensure_ascii=False,indent=2),encoding='utf-8')
inventory=json.loads((E/'final_source_inventory.json').read_text('utf-8'))
for name,digest in inventory['sha256'].items():
    assert hashlib.sha256((D/name).read_bytes()).hexdigest()==digest, name
    ast.parse((D/name).read_text('utf-8'))
rows=[json.loads(x) for x in (E/'full_responses.jsonl').read_text('utf-8').splitlines() if x.strip()]
assert len(rows)==150
metrics=json.loads((E/'full_metrics.json').read_text('utf-8'))
assert metrics['n']==150
assert sum(v['completed_answers'] for v in metrics['per_language'].values())==117
missing=[]
for target in re.findall(r'\]\(([^)]+)\)',text):
    if target.startswith(('http:','https:','#')):continue
    if not (D/target).exists():missing.append(target)
assert not missing, missing
results={}
for name in ('regression.xml','final_ui.xml'):
    suites=list(ET.parse(E/name).getroot().iter('testsuite'))
    results[name]={k:sum(int(s.get(k,0)) for s in suites) for k in ('tests','failures','errors','skipped')}
assert results['regression.xml']['tests']==794
assert results['final_ui.xml']['tests']==71
assert all(v['failures']==v['errors']==0 for v in results.values())
summary={'benchmark_records':len(rows),'complete_json_answers':117,'truncated_answers':33,'source_hashes_validated':len(inventory['sha256']),'report_local_links_validated':True,'tests':results,'new_speech_models_downloaded':False,'real_microphone_test_in_this_phase':False}
(E/'final_validation.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
for helper in ('phase9a_finalize_report.py','phase9a_browser_evidence.py','phase9a_close_evidence.py'):
    shutil.copyfile(R/helper,E/helper)
print(json.dumps(summary,indent=2))
