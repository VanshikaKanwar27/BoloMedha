from pathlib import Path
import hashlib,json
D=Path(r'C:\Users\vansh\Documents\Codex\robovaani-model-research')
E=D/'01_educational_models/experiments/phase9a_20261130'
S=D/'01_educational_models/src/multilingual'
snapshot={}
for p in (E/'full_responses.jsonl',E/'benchmark_150.json',E/'benchmark_manifest.json',E/'pilot_responses.jsonl',E/'full_metrics.json',S/'translation.py',S/'streamlit_ui.py',S/'config.py',D/'tests/test_multilingual_phase9a.py'):
    snapshot[str(p.relative_to(D))]=hashlib.sha256(p.read_bytes()).hexdigest()
(E/'resume_checkpoint_hashes.json').write_text(json.dumps(snapshot,indent=2),encoding='utf-8')
p=S/'translation.py'
text=p.read_text('utf-8')
start=text.index('def question_form(')
end=text.index('\ndef translate_text',start)
text=text[:start]+'''def question_form(text):
    """Require a question/request clause; this does not prove translation intent."""
    if not isinstance(text,str) or not text.strip():return False
    # A task word inside code, a link, quoted output or a formula is not a request.
    prose=re.sub(r'```[\\s\\S]*?```|`[^`\\n]*`|https?://[^\\s)]+',' ',text)
    prose=re.sub(r'"[^"\\n]*"|“[^”\\n]*”|(?<!\\w)\\\'[^\\\'\\n]*\\\'(?!\\w)',' ',prose)
    prose=re.sub(r'\\$\\$[\\s\\S]*?\\$\\$|\\$[^$\\n]*\\$',' ',prose)
    # Permit a task after a premise or in a numbered multipart question, while
    # rejecting declarative "we calculate" / "the answer is" text.
    clauses=re.split(r'[.!?;:\\n]|,\\s*',prose)
    for clause in clauses:
        clause=re.sub(r'^\\s*(?:[-*]\\s+|\\(?[a-z0-9]+[.)]\\s*)?', '', clause, flags=re.I).strip()
        if re.match(r'^(?:please\\s+)?(?:what|which|how|why|where|when|is|are|do|does|can|should)\\b',clause,re.I):return True
        if re.match(r'^(?:please\\s+)?(?:find|calculate|compute|determine|explain|show|draw|plot|derive|solve|compare|describe|state|list|write|identify|evaluate|balance|visuali[sz]e|illustrate|prove)\\b(?!\\s*\\()',clause,re.I):return True
    return False
''' +text[end:]
p.write_text(text,encoding='utf-8')
p=S/'streamlit_ui.py';text=p.read_text('utf-8')
text=text.replace("        approval_key=hashlib.sha256((key+edited).encode()).hexdigest()", "        has_question_form=question_form(edited)\n        if not has_question_form:st.warning('The interpretation must still contain a question or requested task. Restore the question intent before confirming.')\n        approval_key=hashlib.sha256((key+edited).encode()).hexdigest()")
text=text.replace("key='bm_approve_'+approval_key)","key='bm_approve_'+approval_key,disabled=not (same and has_question_form))")
text=text.replace('        if approved and same:', '        if approved and same and has_question_form:')
p.write_text(text,encoding='utf-8')
p=S/'config.py';text=p.read_text('utf-8').replace('phase9a-20261201-v4-question-form','phase9a-20261201-v5-edited-question-form');p.write_text(text,encoding='utf-8')
p=D/'tests/test_multilingual_phase9a.py';text=p.read_text('utf-8')
text += '''

@pytest.mark.parametrize('text,valid',[
 ('We calculate the current as 3 A.',False),
 ('The task was to calculate current.',False),
 ('The output is "Calculate current".',False),
 ('`calculate(12,4)` is the output.',False),
 ('The result is shown at https://example.org/calculate.',False),
 ('Two resistors are connected. Calculate equivalent resistance.',True),
 ('Given 12 V across 4 ohm, calculate current.',True),
 ('(i) Find current; (ii) Explain the result.',True),
 ('Please explain Ohm\'s law.',True),
])
def test_question_form_requires_an_actual_request_clause(text,valid):
 from multilingual.translation import question_form
 assert question_form(text) is valid

def test_edited_translation_cannot_remove_question_intent(tmp_path,monkeypatch):
 from streamlit.testing.v1 import AppTest
 from multilingual import streamlit_ui as ui
 calls=[]
 def fake(text,target):
  calls.append(target)
  return dict(text='Find the current with 12 V across 4 ohm.',target=target,seconds=.001,verified=False)
 monkeypatch.setattr(ui,'translate_text',fake)
 source=tmp_path/'edited_intent.py'
 source.write_text("import streamlit as st\\nfrom multilingual.streamlit_ui import canonical_question\\nfrom multilingual.config import LanguagePreferences\\nq,ready=canonical_question(st,'12 V और 4 ohm के लिए धारा निकालो।',LanguagePreferences(input_language='hi'))\\nst.write('READY='+str(ready))\\n",encoding='utf-8')
 app=AppTest.from_file(str(source)).run(timeout=30)
 next(b for b in app.button if b.label=='Prepare English interpretation').click().run()
 next(b for b in app.checkbox if b.label.startswith('I confirm')).check().run()
 assert any('READY=True' in m.value for m in app.markdown)
 app.text_area[0].input('We calculate current with 12 V across 4 ohm.').run()
 assert not app.exception
 approval=next(b for b in app.checkbox if b.label.startswith('I confirm'))
 assert approval.disabled and not approval.value
 assert any('READY=False' in m.value for m in app.markdown)
 assert calls==['en']

def test_generated_fragment_cannot_reach_confirmation(tmp_path,monkeypatch):
 from streamlit.testing.v1 import AppTest
 from multilingual import streamlit_ui as ui
 monkeypatch.setattr(ui,'translate_text',lambda *_:dict(text='We calculate current with 12 V across 4 ohm.',verified=False))
 source=tmp_path/'fragment_intent.py'
 source.write_text("import streamlit as st\\nfrom multilingual.streamlit_ui import canonical_question\\nfrom multilingual.config import LanguagePreferences\\nq,ready=canonical_question(st,'12 V और 4 ohm के लिए धारा निकालो।',LanguagePreferences(input_language='hi'))\\nst.write('READY='+str(ready))\\n",encoding='utf-8')
 app=AppTest.from_file(str(source)).run(timeout=30)
 next(b for b in app.button if b.label=='Prepare English interpretation').click().run()
 assert not app.exception and not app.checkbox
 assert any('READY=False' in m.value for m in app.markdown)
 assert any('rejected or unavailable' in m.value for m in app.warning)
'''
# Use double quotes for the apostrophe-containing regression example.
text=text.replace("('Please explain Ohm's law.',True)", '("Please explain Ohm\'s law.",True)')
p.write_text(text,encoding='utf-8')
import ast
for p in [S/'translation.py',S/'streamlit_ui.py',S/'config.py',D/'tests/test_multilingual_phase9a.py']:ast.parse(p.read_text('utf-8'))
print('Applied scoped question-form and edited-draft guards; preserved checkpoint hashes.')
