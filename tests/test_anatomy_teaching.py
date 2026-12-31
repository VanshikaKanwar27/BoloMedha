"""Question-focused anatomy answers through the production generator and UI."""
from ui_assertions import assert_visual_downloads
from contextlib import contextmanager
from unittest.mock import MagicMock, Mock
import re
import pytest
from answer_generator import generate_answer_result
from visual_learning import build_visual
from visual_learning.anatomy import CATALOG, parts_for
from visual_learning.anatomy_teaching import educational_answer, selection_notes


def answer(question):
    client=Mock();client.generate.side_effect=AssertionError('Bounded reference requires no Qwen')
    result=generate_answer_result(question,'Biology',client=client,prefer_local=True)
    assert result['status']=='ok',result.get('uncertainty')
    assert result['visual_validation']['valid'] and not result['completeness']['issues']
    client.generate.assert_not_called()
    return result


def teaching(result):
    return '\n'.join([result['concept'],*result['steps'],result['final_answer']])


@pytest.mark.parametrize('label,location,flow,mechanism',[
 ('Mitral valve','left atrium and left ventricle','left atrium into the left ventricle','prevents backflow into the left atrium'),
 ('Aortic valve','left ventricle into the aorta','allowing blood into the aorta','preventing backflow from the aorta into the left ventricle')])
def test_heart_valve_location_flow_and_backflow(label,location,flow,mechanism):
    result=answer('Draw the human heart and highlight the '+label+'.')
    text=teaching(result)
    assert 'muscular pump' in result['concept']
    assert location in text and flow in text and mechanism in text
    assert label in result['steps'][0]
    assert result['final_answer'].startswith('**Selected structure: '+label+'**')
    for section in ['Chambers','Valves','Blood vessels','Blood circulation']:
        assert '**'+section+'**\n\n-' in result['final_answer']
    if label=='Aortic valve':assert 'no chordae tendineae' in text
    else:assert 'do not pull the valve open' in text


def test_spinal_cord_location_reflexes_and_termination():
    result=answer('Show the human nervous system and highlight the spinal cord.')
    text=teaching(result)
    assert 'vertebral canal' in text and 'brainstem' in text and 'spinal reflexes' in text
    assert 'L1–L2' in text and 'cauda equina' in text and 'not an extension of the cord' in text
    for section in ['Central nervous system','Peripheral nervous system','Major structures','Functions']:
        assert '**'+section+'**' in result['final_answer']


def test_cochlea_location_signal_chain_and_balance_distinction():
    result=answer('Show the human ear and highlight the cochlea.')
    text=teaching(result)
    assert 'coiled, fluid-filled' in text and 'inner ear' in text
    assert 'oval window' in text and 'hair cells' in text and 'cochlear nerve' in text
    assert 'cochlea is for hearing' in text and 'vestibular structures' in text
    for section in ['Outer ear','Middle ear','Inner ear','Hearing and balance']:
        assert '**'+section+'**' in result['final_answer']


@pytest.mark.parametrize('question,labels',[
 ('Draw the human heart and highlight the mitral valve and aortic valve.',['Mitral valve','Aortic valve']),
 ('Show the human nervous system and highlight the brain and spinal cord.',['Brain','Spinal cord']),
 ('Show the human ear and highlight the cochlea and semicircular canals.',['Cochlea','Semicircular canals'])])
def test_multiple_selected_structures_are_covered(question,labels):
    result=answer(question)
    for label in labels:assert '**Selected structure: '+label+'**' in result['final_answer']
    assert result['final_answer'].count('**Selected structure:')==len(labels)


@pytest.mark.parametrize('key',CATALOG)
def test_general_anatomy_has_real_teaching_steps_and_readable_final(key):
    result=answer('Draw the '+CATALOG[key]['aliases'][0]+'.')
    assert result['concept'] and result['steps'] and '- ' in result['final_answer']
    text=teaching(result).lower()
    for implementation_word in ['halo','segmentation','svg','region mapping','renderer','match the labelled','educator review']:
        assert not re.search(r'\b'+re.escape(implementation_word)+r'\b',text)
    assert 'educator review' in result['uncertainty']
    assert result['final_answer'].count('**Anatomy 1:**')==0


@pytest.mark.parametrize('question',[
 'Draw the human heart and highlight the interatrial septum.',
 'Show the nervous system and highlight an invented nerve.',
 'Show the human ear and highlight an extra cochlea.'])
def test_unsupported_highlights_do_not_get_a_validated_answer(question):
    from visual_learning.contracts import answer_contract
    from question_tasks import requested_outputs
    assert build_visual(question).spec is None
    assert answer_contract(question,requested_outputs(question)) is None


def test_broad_conceptual_reasoning_keeps_qwen_route():
    from visual_learning.contracts import answer_contract
    from question_tasks import requested_outputs
    question='Draw the human heart and explain why valve disease causes breathlessness.'
    assert answer_contract(question,requested_outputs(question)) is None


def test_selection_notes_follow_current_spec_without_mutating_question_answer():
    from visual_learning.specs import VisualSpec
    spec=build_visual('Draw the human heart and highlight the mitral valve.').spec
    data=spec.data;data['highlights']=['Aortic valve']
    selected=VisualSpec.create(spec.kind,spec.title,spec.caption,data,assumptions=spec.assumptions,sources=spec.sources)
    notes=selection_notes(selected)
    assert [n['label'] for n in notes]==['Aortic valve']
    assert 'left ventricle into the aorta' in notes[0]['location']
    assert spec.data['highlights']==['Mitral valve']


def test_technical_assumptions_remain_accessible_outside_teaching(monkeypatch):
    import ui_components
    result=answer('Draw the human heart and highlight the mitral valve.')
    display=MagicMock();stack=[];captions=[]
    @contextmanager
    def expander(title):
        stack.append(title)
        try:yield
        finally:stack.pop()
    display.expander.side_effect=expander
    display.caption.side_effect=lambda value:captions.append((value,tuple(stack)))
    monkeypatch.setattr(ui_components,'st',display)
    ui_components.show_answer(result)
    technical=[(value,where) for value,where in captions if 'halo' in value or 'segmentation' in value]
    assert technical and all('Technical verification details' in where for _,where in technical)
    assert 'educator review' in str(display.warning.call_args_list)


def test_diagram_provenance_is_inside_details_and_selection_is_educational(monkeypatch):
    from visual_learning import streamlit_ui as ui
    from visual_learning import visual_interaction_ui as commands
    display=MagicMock();stack=[];events=[]
    @contextmanager
    def expander(title,**kwargs):
        stack.append(title)
        try:yield
        finally:stack.pop()
    display.expander.side_effect=expander
    display.multiselect.return_value=['Cochlea'];display.slider.return_value=100
    display.columns.return_value=[MagicMock(),MagicMock()]
    for name in ['write','caption','markdown']:
        getattr(display,name).side_effect=lambda value:events.append((str(value),tuple(stack)))
    monkeypatch.setattr(ui,'st',display)
    monkeypatch.setattr(commands,'controls',lambda context,*args:dict(selected=tuple(e.id for e in context.elements if e.name=='Cochlea'),zoom=(),active='ear',reset_zoom=False))
    ui.show_visual_explanation('Show the human ear and highlight the cochlea.',{})
    assert any('coiled, fluid-filled' in value and not where for value,where in events)
    assert any('Chittka' in value and 'Diagram sources and technical details' in where for value,where in events)
    assert any('hair cells' in text and not where for text,where in events)
    assert any('Lars Chittka' in text and 'Diagram sources and technical details' in where for text,where in events)
    assert all(where for text,where in events if 'region halos' in text)
    assert display.columns.return_value[0].download_button.called


@pytest.mark.parametrize('question,labels',[
 ('Draw the human heart and highlight the aortic valve.',['Aortic valve']),
 ('Draw the human heart and highlight the mitral valve and aortic valve.',['Mitral valve','Aortic valve'])])
def test_actual_student_teaching_sections_and_dynamic_notes(monkeypatch,question,labels):
    from pathlib import Path
    from streamlit.testing.v1 import AppTest
    import streamlit as st
    st.cache_resource.clear()
    import classification,answer_generator
    engine=Mock();engine.classify.return_value=dict(subject='Biology',chapter='Body Fluids and Circulation',difficulty='Easy',
        confidence=.9,chapter_method='test',difficulty_method='test',warnings=[],timings={})
    monkeypatch.setattr(classification,'load_models',lambda *_:object())
    monkeypatch.setattr(classification,'Classifier',lambda *_:engine)
    real=answer_generator.generate_answer_result;client=Mock()
    client.generate.side_effect=AssertionError('No model call for the supported reference')
    monkeypatch.setattr(answer_generator,'generate_answer_result',lambda *a,**kw:real(*a,client=client,**kw))
    path=Path(__file__).resolve().parents[1]/'01_educational_models/src/unified_classifier_app.py'
    app=AppTest.from_file(str(path)).run(timeout=30)
    app.text_area(key='question_input').input(question).run()
    app.button(key='submit_question').click().run(timeout=30)
    assert not app.exception
    text='\n'.join(x.value for x in app.markdown)
    for name in ['Chambers','Valves','Blood vessels','Blood circulation']:
        assert '**'+name+'**' in text
    assert 'muscular pump' in text and 'left ventricle into the aorta' in text
    from visual_learning.visual_elements import build_context
    from visual_learning import build_visual
    ids={e.name:e.id for e in build_context(build_visual(question).spec).elements}
    selected=next(x for x in app.multiselect if x.label=='Highlights')
    assert set(selected.value)=={ids[name] for name in labels}
    selected.set_value([ids['Mitral valve'],ids['Aortic valve']]).run(timeout=30)
    assert not app.exception and assert_visual_downloads(app)
    text='\n'.join(x.value for x in app.markdown)
    assert 'These notes follow your current diagram selection' in str([c.value for c in app.caption])
    assert 'Mitral valve: Between the left atrium and left ventricle.' in text
    engine.classify.assert_called_once()
    client.generate.assert_not_called()
