"""Phase 9A: deterministic language boundaries; mocked ASR is never microphone evidence."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
import json,re
import pytest
from multilingual.config import LanguagePreferences,LANGUAGES,speech_capabilities
from multilingual.text import detect_language,protect,signature
from multilingual.translation import translate_text
from visual_learning import build_visual
from visual_learning.visual_elements import build_context
from visual_learning.visual_commands import parse_visual_command

@pytest.mark.parametrize('text,language',[
 ('Find the derivative of x^2.','en'),('x^2 का अवकलज निकालो।','hi'),
 ('x^2 ka derivative nikalo.','hi-Latn'),('Force ka formula kya hai?','hi-Latn'),
 ('y = x² − 4','en'),('केंद्रक को हाइलाइट करो।','hi'),('Nucleus ko highlight karo.','hi-Latn'),
 ('Current 3 A hai.','hi-Latn'),
 ('','unknown'),('বাংলা প্রশ্ন','unknown'),
])
def test_language_hint(text,language):assert detect_language(text).language==language

@pytest.mark.parametrize('source',[
 'y = x² − 4 के मूल निकालो।',
 '6 Ω और 3 Ω को 12 V से जोड़ा।',
 '2H2 + O2 -> 2H2O संतुलित करो।',
 '```python\na=[1,2]\na.append(3)\n``` ka output kya hai?',
 'SELECT department, AVG(salary) FROM employees GROUP BY department HAVING COUNT(*) > 3;',
 'DNA से RNA बनता है।',
 '$F=ma$ के लिए 2 kg तथा 3 m/s का प्रयोग करो।',
 'Recessive probability 25% hai.',
 'N2(g)+3H2(g) <=> 2NH3(g) ko compress karo.',
 '4 ohm aur 12 volts ka sawaal hai.',
 'For x<=3, use y=x^2.',
 'H+ aur OH- ke ions batao.',
 'See [licensed source](https://example.org/lesson) for x^2-4=0.',
 'Read [R1](https://example.org/lesson#section) for 3 V details.',
])
def test_preserves_scientific_bytes(source):
 locked=protect(source)
 assert locked.restore(locked.masked)==source
 assert signature(locked.restore(locked.masked))==signature(source)

def test_rejects_changed_duplicate_reordered_and_added_numerical_spans():
 locked=protect('6 kg aur 3 kg ka mass batao')
 assert len(locked.values)>=2
 for bad in [locked.masked.replace('__BM_LOCK_0000__',''),locked.masked+' __BM_LOCK_0000__',
             locked.masked.replace('__BM_LOCK_0000__','TEMP').replace('__BM_LOCK_0001__','__BM_LOCK_0000__').replace('TEMP','__BM_LOCK_0001__'),
             locked.masked+' 999',locked.masked+' https://evil.example/a']:
  with pytest.raises(ValueError):locked.restore(bad)
 with pytest.raises(ValueError):protect('__BM_LOCK_0000__')

def test_translation_is_one_local_call_and_never_claims_verified():
 from multilingual.terminology import PRESERVED_TERMS
 c=Mock();c.settings=SimpleNamespace(ollama_url='http://127.0.0.1:11434',ollama_model='qwen2.5:3b')
 locked=protect('Force is 6 N.',terms=PRESERVED_TERMS)
 c.generate.return_value=json.dumps({'text':'यह '+locked.masked+' है।'})
 r=translate_text('Force is 6 N.','hi',client=c)
 assert '6 N' in r['text'] and not r['verified'];c.generate.assert_called_once()
 c.settings.ollama_url='https://remote.example'
 with pytest.raises(ValueError):translate_text('What is force?','en',client=c)
 assert c.generate.call_count==1

def test_invalid_translation_never_retries():
 c=Mock();c.settings=SimpleNamespace(ollama_url='http://localhost:11434',ollama_model='qwen2.5:3b')
 c.generate.return_value=json.dumps({'text':'उत्तर 99 है।'})
 with pytest.raises(ValueError):translate_text('2+2 kya hai?','en',client=c)
 c.generate.assert_called_once()

def test_physics_terminology_is_locked_as_well_as_numbers():
 from multilingual.terminology import PRESERVED_TERMS
 source="The current is 3 A. Use Ohm's law: I=V/R=12/4=3 A."
 locked=protect(source,terms=PRESERVED_TERMS)
 assert 'current' in locked.values and "Ohm's law" in locked.values
 assert 'current' not in locked.masked and "Ohm's law" not in locked.masked
 assert locked.restore(locked.masked)==source
 with pytest.raises(ValueError):locked.restore(locked.masked.replace('__BM_LOCK_0000__','आधार राशि'))

@pytest.mark.parametrize('target,bad',[('en','यह हिन्दी वाक्य है।'),('hi-Latn','The answer is correct.'),('hi','Only English text.')])
def test_wrong_language_is_rejected(target,bad):
 c=Mock();c.settings=SimpleNamespace(ollama_url='http://localhost:11434',ollama_model='qwen2.5:3b')
 c.generate.return_value=json.dumps({'text':bad})
 with pytest.raises(ValueError):translate_text('Explain inertia.',target,client=c)
 c.generate.assert_called_once()

@pytest.mark.parametrize('question,command,target,action',[
 ('Show the plant cell.','केंद्रक को हाइलाइट करो।','Nucleus','highlight'),
 ('Draw the human heart.','बाएँ निलय को हाइलाइट करो।','Left ventricle','highlight'),
 ('Draw the human heart.','Left ventricle dikhao.','Left ventricle','highlight'),
 ('Draw the human brain.','अनुमस्तिष्क को ज़ूम करो।','Cerebellum','zoom'),
 ('Draw the human brain.','Cerebellum par zoom karo.','Cerebellum','zoom'),
 ('Plot y=x^2-4.','शीर्ष को हाइलाइट करो।','Vertex 1','highlight'),
 ('Draw ethanol and highlight the hydroxyl group.','हाइड्रॉक्सिल समूह को हाइलाइट करो।','Hydroxyl group','highlight'),
 ('Draw a series circuit of 2 ohm and 3 ohm resistors across 6 V.','बैटरी दिखाओ।','Battery','highlight'),
 ('Show the plant cell.','Nucleus ko highlight karo.','Nucleus','highlight'),
])
def test_multilingual_commands_use_registered_regions(question,command,target,action):
 v=build_visual(question);assert v.spec,v.reason
 context=build_context(v.spec);view=context.views[0][0]
 r=parse_visual_command(command,context,view)
 assert r.valid,r.message
 assert r.action==action
 reference=parse_visual_command(('Zoom into ' if action=='zoom' else 'Highlight ')+target,context,view)
 assert reference.valid and r.targets==reference.targets

def test_multiple_removal_clear_and_no_cross_view_guess():
 c=build_context(build_visual('Draw the human heart.').spec);view=c.views[0][0]
 selected=parse_visual_command('महाधमनी और माइट्रल वाल्व को हाइलाइट करो।',c,view)
 assert selected.valid and len(selected.selected)==2
 removed=parse_visual_command('महाधमनी का हाइलाइट हटाओ।',c,view,selected.selected)
 assert removed.valid and len(removed.selected)==1
 for command in ['सभी हाइलाइट हटाओ।','Saare highlights hatao.','Clear all highlights.']:
  r=parse_visual_command(command,c,view,selected.selected);assert r.valid and not r.selected
 assert not parse_visual_command('केंद्रक को हाइलाइट करो।',c,view).valid
 assert not parse_visual_command('निलय को हाइलाइट करो।',c,view).valid
 assert not parse_visual_command('महाधमनी और अज्ञात भाग को हाइलाइट करो।',c,view).valid
 assert not parse_visual_command('केंद्रक को हाइलाइट करो; rm something',c,view).valid

def test_language_preferences_do_not_enable_unconfigured_speech():
 p=LanguagePreferences(input_language='hi',explanation_language='en',interface_language='hi-Latn')
 assert p.speech_recognition_language=='en' and p.speech_synthesis_language=='off'
 for kwargs in [dict(speech_recognition_language='hi'),dict(speech_synthesis_language='hi'),dict(explanation_language='ta')]:
  with pytest.raises(ValueError):LanguagePreferences(**kwargs)
 assert LANGUAGES['ta'][1]=='planned'
 assert not speech_capabilities()['multilingual_microphone_verified']

def test_exact_unicode_mathematics_predevelopment_failure_fixed():
 from visual_learning.maths import function_data
 v=build_visual('Plot y = x² − 4 and explain its vertex and roots.')
 assert v.spec,v.reason
 facts=function_data(v.spec)
 assert sorted(x for _,x,_ in facts['roots'])==[-2,2]
 assert facts['vertices']==[(0,0.,-4.)]

def test_english_backwards_compatible_target_ids():
 c=build_context(build_visual('Draw the human heart.').spec);v=c.views[0][0]
 assert parse_visual_command('Highlight the mitral valve.',c,v).selected==parse_visual_command('माइट्रल वाल्व को हाइलाइट करो।',c,v).selected

def test_actual_app_language_preferences_and_unconfirmed_input_are_safe(monkeypatch):
 from streamlit.testing.v1 import AppTest
 import classification,answer_generator,streamlit as st
 st.cache_resource.clear()
 loader=Mock(side_effect=AssertionError('Unconfirmed question cannot load classifiers'))
 monkeypatch.setattr(classification,'load_models',loader)
 root=Path(answer_generator.__file__).parent
 app=AppTest.from_file(str(root/'unified_classifier_app.py')).run(timeout=45)
 assert not app.exception and app.title[0].value=='BoloMedha'
 app.selectbox(key='bm_input_language').set_value('hi').run()
 app.text_area(key='question_input').input('x^2-4=0 के मूल निकालो।').run()
 assert app.button(key='submit_question').disabled and not app.exception
 loader.assert_not_called()
 app.selectbox(key='bm_interface_language').set_value('hi').run()
 assert app.text_area(key='question_input').label=='आपका शैक्षिक प्रश्न'
 assert app.selectbox(key='bm_speech_language').options==['English']

def test_confirmed_interpretation_and_language_rendering_preserve_english_answer(tmp_path,monkeypatch):
 from streamlit.testing.v1 import AppTest
 from multilingual import streamlit_ui as ui
 calls=[]
 def fake(text,target):
  calls.append(target)
  return dict(text='Find roots of x^2-4=0.' if target=='en' else 'मूल -2 और 2 हैं।',target=target,seconds=.001,verified=False)
 monkeypatch.setattr(ui,'translate_text',fake)
 source=tmp_path/'language_fixture.py'
 source.write_text("import streamlit as st\nfrom multilingual.streamlit_ui import canonical_question,localized_explanation\nfrom multilingual.config import LanguagePreferences\np=LanguagePreferences(input_language='hi',explanation_language='hi')\nq,ready=canonical_question(st,'x^2-4=0 के मूल निकालो।',p)\nst.write('READY='+str(ready))\nst.session_state.setdefault('answer',dict(concept='Roots',steps=['Factorize.'],final_answer='-2 and 2',uncertainty='',status='ok'))\nlocalized_explanation(st,st.session_state['answer'],p)\n",encoding='utf-8')
 app=AppTest.from_file(str(source)).run(timeout=30)
 next(b for b in app.button if b.label=='Prepare English interpretation').click().run()
 assert not app.exception
 approval=next(b for b in app.checkbox if b.label.startswith('I confirm'))
 approval.check().run()
 assert any('READY=True' in x.value for x in app.markdown)
 original=deepcopy(app.session_state['answer'])
 assert app.session_state['answer']==original and calls==['hi','en']
 assert any('मूल -2' in m.value for m in app.markdown)
 app.run();assert calls==['hi','en']
 app.text_area[0].input('Find the roots of x^2-4=0.').run()
 assert not next(b for b in app.checkbox if b.label.startswith('I confirm')).value

@pytest.mark.parametrize('text,valid',[
 ('12 V and 4 ohm provide the current for the flow.',False),
 ('Find the current with 12 V across 4 ohm.',True),
 ('Show a diagram of the human brain.',True),
 ('What is the probability of a recessive offspring?',True),
 ('The current is 3 A.',False),
 ('Using F=ma, calculate acceleration.',True),
])
def test_normalized_interpretation_requires_question_form(text,valid):
 from multilingual.translation import question_form
 assert question_form(text) is valid

@pytest.mark.parametrize('text,valid',[
 ('We calculate the current as 3 A.',False),
 ('The task was to calculate current.',False),
 ('The output is "Calculate current".',False),
 ('`calculate(12,4)` is the output.',False),
 ('The result is shown at https://example.org/calculate.',False),
 ('Two resistors are connected. Calculate equivalent resistance.',True),
 ('Given 12 V across 4 ohm, calculate current.',True),
 ('(i) Find current; (ii) Explain the result.',True),
 ("Please explain Ohm's law.",True),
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
 source.write_text("import streamlit as st\nfrom multilingual.streamlit_ui import canonical_question\nfrom multilingual.config import LanguagePreferences\nq,ready=canonical_question(st,'12 V और 4 ohm के लिए धारा निकालो।',LanguagePreferences(input_language='hi'))\nst.write('READY='+str(ready))\n",encoding='utf-8')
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
 source.write_text("import streamlit as st\nfrom multilingual.streamlit_ui import canonical_question\nfrom multilingual.config import LanguagePreferences\nq,ready=canonical_question(st,'12 V और 4 ohm के लिए धारा निकालो।',LanguagePreferences(input_language='hi'))\nst.write('READY='+str(ready))\n",encoding='utf-8')
 app=AppTest.from_file(str(source)).run(timeout=30)
 next(b for b in app.button if b.label=='Prepare English interpretation').click().run()
 assert not app.exception and not app.checkbox
 assert any('READY=False' in m.value for m in app.markdown)
 assert any('rejected or unavailable' in m.value for m in app.warning)
