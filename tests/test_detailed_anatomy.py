"""Asset contracts and exports; these tests do not certify anatomical accuracy."""
from io import BytesIO
import hashlib
from unittest.mock import Mock, MagicMock
import xml.etree.ElementTree as ET
from PIL import Image
import pytest
from visual_learning import build_visual
from visual_learning import detailed_anatomy as da
from visual_learning.anatomy import CATALOG
from visual_learning.rendering import render_visual
from visual_learning.specs import VisualSpec, VisualError


@pytest.mark.parametrize('key',['heart','nervous','ear'])
def test_asset_integrity_identifiers_exports(key):
    item,raw=da.load_asset(key)
    assert item['author'] and item['checked_on']=='2026-11-19'
    assert item['license_url']==da.LICENSES[item['license']]
    assert item['original_sha256']==hashlib.sha256((da.ASSETS/item['original_file']).read_bytes()).hexdigest()
    label=item['structures'][0]['label']
    visual=build_visual('Draw the '+CATALOG[key]['aliases'][0]+' and highlight the '+label+'.')
    assert visual.spec,visual.reason
    rendered=render_visual(visual.spec)
    root=da.safe_tree(rendered.svg)
    ids=[e.get('id') for e in root.iter() if e.get('id')]
    assert len(ids)==len(set(ids))
    for part in item['structures']:
        group=root.find('.//{'+da.SVG+'}g[@id="'+part['id']+'"]')
        assert group is not None and group.get('data-anatomical-label')==part['label']
        assert group.find('{'+da.SVG+'}title').text.startswith(part['label'])
        ellipse=group.find('{'+da.SVG+'}ellipse')
        assert ellipse.get('stroke-opacity')==('1' if part['label']==label else '0')
    with Image.open(BytesIO(rendered.png)) as im:
        assert im.format=='PNG' and im.width==1300 and im.height>800
    text=' '.join(root.itertext())
    assert item['source_url'] in text and item['author'] in text and item['license_url'] in text
    assert rendered.facts[key]['quality']=='licensed_detailed_illustration'


def test_heart_valves_septum_flow_and_colours():
    item,_=da.load_asset('heart')
    labels={p['label'] for p in item['structures']}
    assert {'Right atrium','Right ventricle','Left atrium','Left ventricle','Mitral valve','Tricuspid valve','Pulmonary valve','Aortic valve','Interventricular septum','Aorta','Superior vena cava','Inferior vena cava','Pulmonary artery','Pulmonary veins'} <= labels
    assert item['flows'][0]==['Superior vena cava','Right atrium','Tricuspid valve','Right ventricle','Pulmonary valve','Pulmonary artery','Lungs']
    assert item['flows'][2]==['Lungs','Pulmonary veins','Left atrium','Mitral valve','Left ventricle','Aortic valve','Aorta','Body tissues']
    text=' '.join(ET.fromstring(da.render_one('heart',[]).svg).itertext())
    assert 'pulmonary arteries → lungs' in text and 'Blood itself is never blue' in text
    assert not build_visual('Draw the human heart and highlight the interatrial septum.').spec


@pytest.mark.parametrize('question,label',[
 ('Draw the human heart and highlight the mitral valve.','Mitral valve'),
 ('Show the human nervous system and highlight the spinal cord.','Spinal cord'),
 ('Show the human ear and highlight the cochlea.','Cochlea')])
def test_highlight_and_local_function(question,label):
    from answer_generator import generate_answer_result
    assert build_visual(question).spec.data['highlights']==[label]
    client=Mock();client.generate.side_effect=AssertionError('No model needed for bounded request')
    result=generate_answer_result(question,'Biology',client=client,prefer_local=True)
    assert result['status']=='ok' and label in str(result['outputs'])
    assert 'educator review' in result['uncertainty']
    client.generate.assert_not_called()


@pytest.mark.parametrize('question',[
 'Show the human heart and highlight an extra valve.',
 'Show the nervous system and highlight the cardiac sympathetic plexus.',
 'Draw a diseased human heart.', 'Draw the muscular system.'])
def test_unsupported_detail_not_invented(question):
    result=build_visual(question)
    assert result.spec is None and result.reason


@pytest.mark.parametrize('body',[
 '<script>alert(1)</script>','<image href="https://example.com/x.png"/>',
 '<path onclick="alert(1)"/>','<use href="file:///etc/passwd"/>',
 '<style>@import "https://example.com/style";</style>',
 '<rect style="fill:url(https://example.com/x)"/>','<foreignObject/>'])
def test_unsafe_svg_rejected(body):
    with pytest.raises(da.AssetUnavailable):
        da.safe_tree(('<svg xmlns="'+da.SVG+'">'+body+'</svg>').encode())


def test_tamper_invalidates_cache_and_falls_back(tmp_path,monkeypatch):
    import shutil
    shutil.copytree(da.ASSETS,tmp_path/'assets')
    monkeypatch.setattr(da,'ASSETS',tmp_path/'assets')
    before=da.cache_revision()
    (da.ASSETS/'heart.svg').write_text('<svg/>')
    assert da.cache_revision()!=before and da.available('heart') is None
    visual=build_visual('Draw the human heart.')
    assert render_visual(visual.spec).facts['heart']['quality']=='simplified_schematic'
    assert build_visual('Draw the human heart and highlight the mitral valve.').spec is None


def test_combined_diagrams_unique_ids_and_both_facts():
    rendered=render_visual(build_visual('Draw the human heart and human ear.').spec)
    ids=[e.get('id') for e in ET.fromstring(rendered.svg).iter() if e.get('id')]
    assert len(ids)==len(set(ids)) and set(rendered.facts)=={'heart','ear'}


def test_anatomy_render_does_not_pollute_chemistry_svg_namespace():
    da.render_one('heart',[])
    result=render_visual(build_visual('Draw the molecular structure of ethanol.').spec)
    assert ET.fromstring(result.svg).tag.endswith('svg')


def test_missing_nervous_asset_does_not_invent_a_schematic(monkeypatch):
    from visual_learning import anatomy_rendering
    spec=build_visual('Show the human nervous system.').spec
    monkeypatch.setattr(da,'available',lambda key:None)
    with pytest.raises(VisualError,match='no anatomy will be invented'):
        anatomy_rendering.render(spec)


@pytest.mark.parametrize('data',[
 {'diagrams':[{}],'highlights':[]},{'diagrams':['heart'],'highlights':[{}]}])
def test_invalid_spec_types_fail_cleanly(data):
    with pytest.raises(VisualError):VisualSpec.create('anatomy','x','x',data)


def test_streamlit_selection_zoom_credit_and_downloads(monkeypatch):
    from visual_learning import streamlit_ui as ui
    from visual_learning import visual_interaction_ui as commands
    display=MagicMock()
    display.multiselect.return_value=['Mitral valve'];display.slider.return_value=150
    display.columns.return_value=[MagicMock(),MagicMock()]
    monkeypatch.setattr(ui,'st',display)
    monkeypatch.setattr(commands,'controls',lambda context,*args:dict(selected=tuple(e.id for e in context.elements if e.name=='Mitral valve'),zoom=(),active='heart',reset_zoom=False))
    ui.show_visual_explanation('Draw the human heart.',{})
    display.image.assert_called_once()
    assert 'Mitral valve:' in ' '.join(str(c) for c in display.write.call_args_list)
    assert 'ZooFari' in ' '.join(str(c) for c in display.markdown.call_args_list)
    assert 'width:150%' in display.iframe.call_args.args[0]
    assert 'anatomy-heart-mitral-valve' in display.iframe.call_args.args[0]
    left,right=display.columns.return_value
    assert left.download_button.call_args.args[1].startswith(b'\x89PNG')
    assert b'<svg' in right.download_button.call_args.args[1]


@pytest.mark.parametrize('question,first,second',[
 ('Draw the human heart and highlight the mitral valve.','Mitral valve','Aortic valve'),
 ('Show the human nervous system and highlight the spinal cord.','Spinal cord','Cerebellum'),
 ('Show the human ear and highlight the cochlea.','Cochlea','Tympanic membrane')])
def test_actual_student_anatomy_controls(monkeypatch,question,first,second):
    from pathlib import Path
    import classification, answer_generator
    from streamlit.testing.v1 import AppTest
    engine=Mock()
    engine.classify.return_value=dict(subject='Biology',chapter='Human Physiology',difficulty='Easy',
        confidence=.9,chapter_method='test',difficulty_method='test',warnings=[],timings={})
    monkeypatch.setattr(classification,'load_models',lambda *_:object())
    monkeypatch.setattr(classification,'Classifier',lambda *_:engine)
    real=answer_generator.generate_answer_result
    client=Mock();client.generate.side_effect=AssertionError('Bounded anatomy needs no Ollama call')
    monkeypatch.setattr(answer_generator,'generate_answer_result',lambda *a,**kw:real(*a,client=client,**kw))
    path=Path(__file__).resolve().parents[1]/'01_educational_models/src/unified_classifier_app.py'
    app=AppTest.from_file(str(path)).run(timeout=30)
    app.text_area(key='question_input').input(question).run()
    app.button(key='submit_question').click().run(timeout=30)
    assert not app.exception and app.image and len(app.get('download_button'))==2
    from visual_learning.visual_elements import build_context
    ids={e.name:e.id for e in build_context(build_visual(question).spec).elements}
    select=next(x for x in app.multiselect if x.label.startswith('Highlight visual'))
    assert select.value==[ids[first]]
    select.set_value([ids[second]]).run(timeout=30)
    assert not app.exception and second in str([x.value for x in app.markdown])
    zoom=next(x for x in app.slider if x.label=='Diagram zoom (%)')
    zoom.set_value(175).run(timeout=30)
    assert not app.exception and zoom.value==175
    assert len(app.get('download_button'))==2 and app.get('iframe')
    assert 'width:175%' in app.get('iframe')[0].proto.srcdoc
    client.generate.assert_not_called()
