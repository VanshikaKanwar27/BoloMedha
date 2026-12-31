"""Ideal-optics invariants and licensed visual contracts, not educator certification."""
from ui_assertions import assert_visual_downloads
from io import BytesIO
import hashlib,json,math
from unittest.mock import Mock
import xml.etree.ElementTree as ET
from PIL import Image
import pytest
from visual_learning import build_visual
from visual_learning.ray_optics import solve,ray_data,teaching,FAMILIES
from visual_learning.specs import VisualSpec,VisualError
from visual_learning.visual_elements import build_context
from visual_learning.visual_commands import parse_visual_command,visual_speech_phrases
from visual_learning.interaction_rendering import render_interactive,focused_svg
from visual_learning import detailed_anatomy as da

POSITIONS={'infinity':'at infinity','beyond_2f':'beyond 2F','at_2f':'at 2F','between_f_2f':'between F and 2F','at_f':'at F','inside_f':'between F and the lens'}
FAILURE='Draw a ray diagram of image formation through a convex lens with the object beyond 2F.'

def optical(kind='convex_lens',cat='beyond_2f'):
 q='Draw a ray diagram for a '+kind.replace('_',' ')+' with the object '+POSITIONS[cat].replace('the lens','the mirror' if 'mirror' in kind else 'the lens')+'.'
 v=build_visual(q);assert v.spec,v.reason;return v.spec

@pytest.mark.parametrize('kind',FAMILIES)
@pytest.mark.parametrize('category',POSITIONS)
def test_equation_magnification_and_intersections(kind,category):
 spec=optical(kind,category);d=spec.data;g=ray_data(d);f=g['facts']
 if f['image_at_infinity']:
  assert f['image_distance'] is None and f['magnification'] is None and f['image_x'] is None
  assert len(g['segments'])==4
  slopes=[(s['b'][1]-s['a'][1])/(s['b'][0]-s['a'][0]) for s in g['segments'] if s['role']=='outgoing']
  assert slopes[0]==pytest.approx(slopes[1])
 else:
  assert 1/d['focal_length']==pytest.approx((0 if d['object_distance'] is None else 1/d['object_distance'])+1/f['image_distance'])
  if d['object_distance'] is not None:
   assert f['magnification']==pytest.approx(-f['image_distance']/d['object_distance'])
   assert f['image_height']==pytest.approx(f['magnification']*d['object_height'])
  for s in g['segments']:
   if s['role']=='outgoing':
    a,b=s['a'],s['b'];slope=(b[1]-a[1])/(b[0]-a[0])
    assert a[1]+slope*(f['image_x']-a[0])==pytest.approx(f['image_height'],abs=1e-8)
  assert any(s['role']=='virtual' for s in g['segments'])==(f['nature']=='virtual')
  if FAMILIES[kind][1]<0:assert f['nature']=='virtual' and f['size'].startswith(('diminished','highly diminished'))

def test_beyond_2f_scientific_failure_and_central_ray():
 spec=build_visual(FAILURE).spec;f=solve(spec.data);a=teaching(spec.data)
 assert (f['position'],f['side'],f['nature'],f['orientation'],f['size'])==('between F and 2F','opposite side of the lens','real','inverted','diminished')
 assert f['image_distance']==pytest.approx(15) and f['magnification']==pytest.approx(-.5)
 assert 'not student-supplied' in a['final_answer']
 assert any('Ray 3' in s and 'without deviation' in s for s in a['steps'])
 g=ray_data(spec.data);a,b=[s for s in g['segments'] if s['id'].startswith('ray_central_')]
 slope=lambda s:(s['b'][1]-s['a'][1])/(s['b'][0]-s['a'][0])
 assert slope(a)==pytest.approx(slope(b))

@pytest.mark.parametrize('q',[
 'Draw a convex lens.', 'Draw a convex lens with object distance 30 cm.',
 'Draw a convex lens with focal length 10 cm and object distance -30 cm.',
 'Draw a convex lens with f=-10 cm and object distance 30 cm.',
 'Draw a convex lens with the object beyond 2F and object distance 5 cm and focal length 10 cm.',
 'Draw a convex lens and concave mirror with the object beyond 2F.',
 'Draw a thick lens with the object beyond 2F.',
 'Draw a convex lens with object distance 1e100 cm and focal length 10 cm.',
 'Draw a convex lens and a resistor parallel circuit of 6 and 3 ohms.',
])
def test_missing_conflicting_unsupported_inputs(q):assert build_visual(q).spec is None

def test_units_and_illustrative_values():
 v=build_visual('Draw a convex lens with focal length 0.1 m and object distance 300 mm and object height 20 mm.')
 assert v.spec,v.reason
 assert v.spec.data['focal_length']==10 and v.spec.data['object_distance']==30 and v.spec.data['object_height']==2
 assert v.spec.data['illustrative']==[]

@pytest.mark.parametrize('verb',['Draw','Show','Visualize','Illustrate'])
def test_explicit_optical_contract_and_no_model_needed(verb):
 from answer_generator import generate_answer_result
 q=FAILURE.replace('Draw',verb);client=Mock();client.generate.side_effect=AssertionError('Bounded local diagram needs no model')
 result=generate_answer_result(q,'Physics',client=client,prefer_local=True)
 assert result['status']=='ok',result
 assert 'between F and 2F' in str(result['outputs']) and 'without deviation' in str(result['outputs'])
 assert result['visual_validation']['valid'];client.generate.assert_not_called()

def test_canonical_outputs_do_not_hide_wrong_prose():
 from question_tasks import requested_outputs as extract_requested_tasks
 from visual_learning.contracts import answer_contract,agreement_check
 c=answer_contract(FAILURE,extract_requested_tasks(FAILURE));assert c
 wrong=dict(c.candidate,steps=['The image forms between the focal point and the lens.'])
 assert not agreement_check(wrong,c)['valid']
 correct=dict(c.candidate);assert agreement_check(correct,c)['valid']

def test_general_explanation_keeps_qwen_and_receives_facts():
 from question_tasks import requested_outputs as extract_requested_tasks
 from visual_learning.contracts import answer_contract
 from visual_learning.context import task_context
 q='Draw a convex lens with object beyond 2F and explain why aberration occurs.'
 assert answer_contract(q,extract_requested_tasks(q)) is None
 # Unsupported optical-system requests do not fabricate a validated specification.
 assert task_context(q) is None

def test_optics_command_geometry_ambiguity_isolation_and_exports():
 spec=optical();context=build_context(spec);selected=()
 for phrase in ('Highlight the lens','Highlight the image','Highlight the central ray','Highlight the right focal point'):
  c=parse_visual_command(phrase,context,'main',selected);assert c.valid,c;selected=c.selected
 assert len(selected)==4
 assert not parse_visual_command('Highlight the focus',context,'main',selected).valid
 assert not parse_visual_command('Highlight the aorta',context,'main',selected).valid
 removed=parse_visual_command('Remove the image highlight',context,'main',selected);assert removed.valid and len(removed.selected)==3
 base=render_interactive(spec);marked=render_interactive(spec,selected=selected)
 assert marked.png!=base.png and marked.svg!=base.svg
 assert all(t in marked.regions for e in context.elements for t in e.targets)
 assert b'viewBox' in focused_svg(marked,context,selected)
 clear=parse_visual_command('Clear all highlights',context,'main',selected);assert clear.valid and clear.selected==()
 assert render_interactive(spec,selected=clear.selected).png==base.png
 assert ET.fromstring(marked.svg).tag.endswith('svg')
 assert Image.open(BytesIO(marked.png)).format=='PNG'
 assert '[unk]' in visual_speech_phrases(context,'main')

NEW_ASSETS=['brain','brain_sagittal','digestive','respiratory','skeletal','eye','nephron','animal_cell','plant_cell']
@pytest.mark.parametrize('key',NEW_ASSETS)
def test_new_asset_integrity_regions_and_clear(key):
 item,raw=da.load_asset(key);assert item['author'] and item['source_url'] and item['checked_on']=='2026-11-28'
 assert hashlib.sha256(raw).hexdigest()==item['sha256']
 spec=VisualSpec.create('anatomy',key,'Licensed illustration, educator review pending.',dict(diagrams=[key],highlights=[]))
 context=build_context(spec);first=context.elements[0]
 base=render_interactive(spec);selected=render_interactive(spec,selected=[first.id])
 assert base.png!=selected.png and render_interactive(spec,selected=[]).png==base.png
 text=' '.join(ET.fromstring(selected.svg).itertext())
 assert item['author'] in text and item['license_url'] in text
 root=da.safe_tree(selected.svg);ids=[n.get('id') for n in root.iter() if n.get('id')]
 assert len(ids)==len(set(ids))
 assert all(e.targets[0] in selected.regions for e in context.elements)
 assert Image.open(BytesIO(selected.png)).width==(1800 if key=='brain' else 1300)

@pytest.mark.parametrize('q,view,label',[
 ('Draw the human brain and highlight the frontal lobe.','brain','Frontal lobe'),
 ('Show the human brain and highlight the thalamus.','brain_sagittal','Thalamus'),
 ('Draw a sagittal human brain and highlight the hypothalamus.','brain_sagittal','Hypothalamus'),
 ('Show the animal cell and highlight the nucleus.','animal_cell','Nucleus'),
 ('Show the plant cell and highlight the chloroplast.','plant_cell','Chloroplast'),
])
def test_view_selection_and_visible_structure(q,view,label):
 v=build_visual(q);assert v.spec,v.reason
 assert v.spec.data==dict(diagrams=[view],highlights=[label])
 from visual_learning.anatomy_teaching import educational_answer
 a=educational_answer(v.spec);assert label in a['final_answer']

def test_deep_regions_absent_from_lateral_view_and_two_views_isolate():
 v=build_visual('Draw the human brain lateral view and highlight the thalamus.')
 assert v.spec is None
 both=build_visual('Draw the human brain lateral and sagittal views.');assert both.spec,both.reason
 c=build_context(both.spec);assert {k for k,_ in c.views}=={'brain','brain_sagittal'}
 assert not parse_visual_command('Highlight the thalamus',c,'brain').valid
 assert parse_visual_command('Highlight the thalamus',c,'brain_sagittal').valid

@pytest.mark.parametrize('body',['<image href="https://example.org/a.png"/>','<image href="data:image/svg+xml;base64,PHN2Zy8+"/>','<pattern><use href="https://example.org/a.svg"/></pattern>'])
def test_assets_still_reject_external_or_active_resources(body):
 with pytest.raises(da.AssetUnavailable):da.safe_tree(('<svg xmlns="'+da.SVG+'">'+body+'</svg>').encode())

@pytest.mark.parametrize('question,element',[(FAILURE,'Image'),('Show the human brain and highlight the thalamus.','Thalamus'),('Show the plant cell and highlight the chloroplast.','Chloroplast')])
def test_student_workflow_selection_clear_and_downloads(monkeypatch,question,element):
 from pathlib import Path
 import classification,answer_generator
 from streamlit.testing.v1 import AppTest
 import streamlit as st
 st.cache_resource.clear()
 engine=Mock();engine.classify.return_value=dict(subject='Physics' if 'lens' in question else 'Biology',chapter='Ray Optics' if 'lens' in question else 'Neural Control and Coordination',difficulty='Moderate',confidence=.9,chapter_method='test',difficulty_method='test',warnings=[],timings={})
 monkeypatch.setattr(classification,'load_models',lambda *_:object());monkeypatch.setattr(classification,'Classifier',lambda *_:engine)
 real=answer_generator.generate_answer_result;client=Mock();client.generate.side_effect=AssertionError('Selections must not regenerate the model answer')
 monkeypatch.setattr(answer_generator,'generate_answer_result',lambda *a,**kw:real(*a,client=client,**kw))
 appfile=Path(answer_generator.__file__).with_name('unified_classifier_app.py')
 app=AppTest.from_file(str(appfile)).run(timeout=60)
 app.text_area(key='question_input').input(question).run();app.button(key='submit_question').click().run(timeout=60)
 assert not app.exception and app.image and assert_visual_downloads(app)
 text=[x.value for x in app.markdown]
 context=build_context(build_visual(question).spec);target=next(e.id for e in context.elements if e.name==element)
 selector=next(x for x in app.multiselect if x.label.startswith('Highlight visual'))
 selector.set_value([target]).run(timeout=60);assert not app.exception
 selector=next(x for x in app.multiselect if x.label.startswith('Highlight visual'))
 selector.set_value([]).run(timeout=60);assert not app.exception and assert_visual_downloads(app)
 assert engine.classify.call_count==1;client.generate.assert_not_called()


@pytest.mark.parametrize('question',[
 'Draw a convex lens ray diagram.',
 'Show a concave mirror with object distance 30 cm.',
 'Draw a convex lens with focal length 10 cm and object distance -30 cm.',
])
def test_incomplete_optical_instance_never_reaches_qwen(question):
 from answer_generator import generate_answer_result
 client=Mock();client.generate.side_effect=AssertionError('No invented distances')
 result=generate_answer_result(question,'Physics',client=client,prefer_local=True)
 assert result['status']=='insufficient_information'
 assert result['quality_repair']['generation_attempts']==0;client.generate.assert_not_called()

@pytest.mark.parametrize('question',[
 'Explain how a convex lens works.',
 'Show how a concave mirror is used in a telescope.',
 'Explain why aberration occurs in a convex lens.',
])
def test_broad_optical_concepts_keep_model_route(question):
 from visual_learning.contracts import visual_input_notice
 assert visual_input_notice(question) is None
