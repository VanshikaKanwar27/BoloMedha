from io import BytesIO
from unittest.mock import Mock
import xml.etree.ElementTree as ET
from PIL import Image
import pytest
from visual_learning import build_visual
from visual_learning.anatomy_atlas import views,spec_for,visible_parts,LEVELS,supported_levels
from visual_learning.visual_elements import build_context
from visual_learning.visual_commands import parse_visual_command,visual_speech_phrases
from visual_learning.interaction_rendering import render_interactive,focused_svg
from visual_learning.specs import VisualError,VisualSpec

@pytest.mark.parametrize('view',['lateral','sagittal','coronal','superior','inferior'])
def test_progressive_visibility_and_exports(view):
 base=build_visual('Draw the human brain.').spec
 ids=[]
 for level in supported_levels(views()[view][0]):
  spec=spec_for(base,view,level);c=build_context(spec);ids.append({e.id for e in c.elements})
 assert all(a<b for a,b in zip(ids,ids[1:]))
 spec=spec_for(base,view,supported_levels(views()[view][0])[-1]);c=build_context(spec)
 a=render_interactive(spec);b=render_interactive(spec,selected=[c.elements[0].id])
 assert a.png!=b.png and render_interactive(spec).png==a.png
 assert Image.open(BytesIO(b.png)).width==(1800 if view=='lateral' else 1300)
 assert all(t in b.regions for e in c.elements for t in e.targets)
 assert b'viewBox' in focused_svg(b,c,[c.elements[0].id])
 hidden=render_interactive(spec_for(base,view,supported_levels(views()[view][0])[-1],False))
 assert not any(e.get('id','').startswith('atlas-label-') for e in ET.fromstring(hidden.svg).iter())
 assert 'creativecommons.org' in hidden.svg.decode()

@pytest.mark.parametrize('command,action,target',[
 ('Show the sagittal view','view','sagittal'),('Show the coronal view','view','coronal'),
 ('Show advanced anatomy','detail','advanced'),('Show basic anatomy','detail','basic'),
 ('Hide labels','labels','hide'),('Show labels','labels','show')])
def test_navigation_uses_registered_destinations(command,action,target):
 c=build_context(spec_for(build_visual('Draw the brain.').spec,'sagittal','basic'))
 r=parse_visual_command(command,c,c.views[0][0])
 assert r.valid and r.action==action and r.targets==(target,)
 assert command.casefold() in visual_speech_phrases(c,c.views[0][0]) or command=='Hide labels'

def test_unavailable_views_and_hidden_structures_never_guessed():
 c=build_context(spec_for(build_visual('Draw the brain.').spec,'lateral','intermediate'))
 r=parse_visual_command('Highlight the hypothalamus',c,c.views[0][0])
 assert not r.valid and 'sagittal' in r.message
 for cmd in ('Highlight the hippocampus','Highlight the amygdala','Highlight the pineal gland','Show the coronal view; run code'):
  r=parse_visual_command(cmd,c,c.views[0][0]);assert not r.valid
 assert build_visual('Draw the brain inferior view.').spec.data['diagrams']==['brain_inferior']

def test_state_isolation_and_mixed_panels_preserved():
 base=build_visual('Draw the human brain and human ear.').spec
 from visual_learning.anatomy_atlas import is_brain
 assert not is_brain(base)
 a=build_context(spec_for(build_visual('Draw the brain.').spec,'lateral','basic'))
 b=build_context(spec_for(build_visual('Draw the brain.').spec,'sagittal','advanced'))
 assert a.key!=b.key
 assert not parse_visual_command('Highlight the cerebrum',b,'brain_sagittal',[a.elements[0].id]).valid

def test_gland_information_and_educational_reference():
 from visual_learning.anatomy_teaching import selection_notes
 spec=build_visual('Draw the brain and highlight the pituitary gland.').spec;assert spec
 assert spec.data['diagrams']==['brain_sagittal']
 assert 'pituitary' in selection_notes(spec)[0]['label'].lower()
 assert 'hypothalamus' in selection_notes(spec)[0]['function'].lower()

@pytest.mark.parametrize('data',[dict(detail='invented',labels=True),dict(detail='basic',labels='yes')])
def test_invalid_options(data):
 with pytest.raises(VisualError):VisualSpec.create('anatomy','x','x',dict(diagrams=['brain'],highlights=[],**data))

@pytest.mark.parametrize('body',['<image href="https://example.org/a.png"/>','<image href="data:image/png;base64,eA=="/>','<image href="data:image/svg+xml;base64,PHN2Zy8+"/>'])
def test_embedded_image_safety(body):
 from visual_learning.detailed_anatomy import safe_tree,AssetUnavailable,SVG
 with pytest.raises(AssetUnavailable):safe_tree(('<svg xmlns="'+SVG+'">'+body+'</svg>').encode())


def test_label_toggle_keeps_selection_identity():
 base=build_visual('Draw the brain.').spec
 a=build_context(spec_for(base,'sagittal','advanced',True))
 b=build_context(spec_for(base,'sagittal','advanced',False))
 assert a.key==b.key and a.elements==b.elements

def test_actual_student_atlas_commands_preserve_answer_and_models(monkeypatch):
 from pathlib import Path
 import copy,streamlit as st,classification,answer_generator
 from streamlit.testing.v1 import AppTest
 st.cache_resource.clear()
 engine=Mock();engine.classify.return_value=dict(subject='Biology',chapter='Neural Control and Coordination',difficulty='Moderate',confidence=.98,chapter_method='test',difficulty_method='test',warnings=[],timings={})
 monkeypatch.setattr(classification,'load_models',lambda *_:object());monkeypatch.setattr(classification,'Classifier',lambda *_:engine)
 real=answer_generator.generate_answer_result;client=Mock();client.generate.side_effect=AssertionError('No Qwen call during local teaching or atlas navigation')
 monkeypatch.setattr(answer_generator,'generate_answer_result',lambda *a,**kw:real(*a,client=client,**kw))
 app=AppTest.from_file(str(Path(answer_generator.__file__).with_name('unified_classifier_app.py'))).run(timeout=60)
 app.text_area(key='question_input').set_value('Draw the human brain.');app.button(key='submit_question').click().run(timeout=60)
 assert not app.exception and app.image
 answer=copy.deepcopy(app.session_state['workflow_result']['answer'])
 def choose(label,value):next(x for x in app.selectbox if x.label==label).select(value).run(timeout=60)
 def command(text):
  next(x for x in app.text_input if x.label=='Typed visual command').set_value(text)
  next(x for x in app.button if x.label=='Apply visual command').click().run(timeout=60)
  assert not app.exception
 choose('Anatomical detail','intermediate');command('Highlight the cerebral cortex')
 selector=lambda:next(x for x in app.multiselect if x.label.startswith('Highlight visual'))
 selected=selector().value;assert selected
 next(x for x in app.checkbox if x.label=='Show anatomical labels').uncheck().run(timeout=60)
 assert selector().value==selected
 next(x for x in app.slider if x.label=='Diagram zoom (%)').set_value(175).run(timeout=60)
 command('Show the sagittal view')
 assert next(x for x in app.selectbox if x.label=='Anatomical view').value=='sagittal'
 assert next(x for x in app.slider if x.label=='Diagram zoom (%)').value==175
 command('Show advanced anatomy')
 command('Highlight the pituitary gland and pons');assert len(selector().value)==2
 command('Remove the pons highlight');assert len(selector().value)==1
 command('Clear all highlights');assert selector().value==[]
 command('Show the coronal view')
 assert next(x for x in app.selectbox if x.label=='Anatomical view').value=='coronal'
 command('Highlight the hypothalamus')
 assert selector().value==[] and any('sagittal' in x.value for x in app.warning)
 command('Show the superior view')
 assert next(x for x in app.selectbox if x.label=='Anatomical view').value=='superior'
 assert any('raster' in x.value for x in app.caption)
 command('Show the inferior view')
 command('Highlight the optic chiasm');assert len(selector().value)==1
 assert len(app.get('download_button'))==2
 assert app.session_state['workflow_result']['answer']==answer
 engine.classify.assert_called_once();client.generate.assert_not_called()


def test_five_assets_have_licensed_originals_and_stable_identity():
 from visual_learning.detailed_anatomy import load_asset
 assert set(views())=={'lateral','sagittal','coronal','superior','inferior'}
 for view,(key,_) in views().items():
  item,_=load_asset(key)
  assert item['author'] and item['original_sha256'] and item['source_url'].startswith('https://')
  assert all(p.get('location') or key=='brain_sagittal' for p in item['structures'])
  basic=build_context(spec_for(build_visual('Draw the brain.').spec,view,'basic'))
  advanced=build_context(spec_for(build_visual('Draw the brain.').spec,view,supported_levels(key)[-1]))
  by_name={e.name:e.id for e in advanced.elements}
  assert all(by_name[e.name]==e.id for e in basic.elements)


@pytest.mark.parametrize('question,key,label',[
 ('Draw the brain lateral landmark schematic and highlight the central sulcus.','brain_lateral_atlas','Central sulcus'),
 ('Draw the brain and highlight the optic chiasm.','brain_inferior','Optic chiasm'),
 ('Draw the brain coronal view and highlight the internal capsule.','brain_coronal','Internal capsule'),
 ('Draw the brain superior view and highlight the precentral gyrus.','brain_superior','Precentral gyrus'),
 ('Draw the brain and highlight the basal ganglia.','brain_coronal','Basal ganglia (lentiform region)'),
])
def test_registered_initial_views_and_aliases(question,key,label):
 v=build_visual(question);assert v.spec,v.reason
 assert v.spec.data['diagrams']==[key] and v.spec.data['highlights']==[label]
 c=build_context(v.spec if key=='brain_lateral_atlas' else spec_for(v.spec,next(v for v,(k,_) in views().items() if k==key),supported_levels(key)[-1]))
 assert parse_visual_command('Highlight the '+label,c,key).valid


def test_missing_asset_view_rejected(monkeypatch):
 import visual_learning.detailed_anatomy as da
 original=da.available
 monkeypatch.setattr(da,'available',lambda key:None if key=='brain_inferior' else original(key))
 c=build_context(spec_for(build_visual('Draw the brain.').spec,'lateral','intermediate'))
 assert not parse_visual_command('Show the inferior view',c,c.views[0][0]).valid
 from visual_learning.engine import _build_visual
 _build_visual.cache_clear()
 assert not build_visual('Draw the brain inferior view.').spec
 _build_visual.cache_clear()


def test_explicit_two_brain_panels_remain_a_comparison():
 from visual_learning.anatomy_atlas import is_brain
 spec=build_visual('Draw the brain lateral and sagittal views.').spec
 assert spec and not is_brain(spec)
 context=build_context(spec)
 assert len(context.views)==2 and not context.navigation
