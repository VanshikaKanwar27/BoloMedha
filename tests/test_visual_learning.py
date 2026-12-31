"""Deterministic domain, rendering and Streamlit integration regressions."""
from ui_assertions import assert_visual_downloads
import ast
import json
from pathlib import Path
from unittest.mock import Mock
import pytest

from visual_learning import build_visual
from visual_learning.specs import VisualError, VisualSpec
from visual_learning.maths import parse_expression, function_data
from visual_learning.physics import circuit_values
from visual_learning.biology import cross_data
from visual_learning.chemistry import parse_equation, ELECTRONEGATIVITY
from visual_learning.algorithms import sort_states, search_states
from visual_learning.rendering import render_visual, frame_count

QUESTIONS={
 'linear':'Plot y=2*x+1 from -3 to 3.',
 'quadratic':'Plot y=x^2-4 and mark roots and the tangent at x=1.',
 'intersection':'Graph y=x and y=2-x and show intersections.',
 'trig':'Plot y=tan(x).',
 'series':'Draw two resistors of 6 Ω and 3 Ω in series across a 12 V battery.',
 'parallel':'Two resistors of 6 Ω and 3 Ω are connected in parallel across a 12 V battery. Calculate equivalent resistance and currents.',
 'ohm':'Plot current versus voltage for a 5 ohm resistor from 0 to 10 V.',
 'distance':'Draw a distance-time graph for constant speed=3 m/s for 5 s.',
 'velocity':'Draw a velocity-time graph for initial velocity=2 m/s and constant acceleration=3 m/s^2 for 4 s.',
 'energy':'Draw a reaction-energy diagram with reactants=10 kJ/mol, products=-20 kJ/mol and transition state=50 kJ/mol.',
 'stoich':'Show a stoichiometry bar chart for 2H2 + O2 -> 2H2O.',
 'periodic':'Plot electronegativity across period 2.',
 'punnett':'Two heterozygous pea plants Tt × Tt are crossed. Give genotype and phenotype ratios and probability of short offspring.',
 'dna':'Draw DNA to RNA to protein information flow with transcription and translation.',
 'bubble':'Visualize bubble sort on [5,2,8,1,3] in ascending order after every pass.',
 'selection':'Visualize selection sort on [5,2,8,1,3] after every pass.',
 'search':'Visualize binary search for target=8 in [1,3,5,8,10].',
 'flow':'Draw a flowchart for binary search.',
}
KINDS=['function']*4+['circuit']*2+['ohm','motion','motion','reaction_energy','stoichiometry','periodic_trend','punnett','information_flow','sorting','sorting','binary_search','flowchart']


@pytest.mark.parametrize('name,kind',list(zip(QUESTIONS,KINDS)))
def test_visual_selection(name,kind):
    result=build_visual(QUESTIONS[name])
    assert result.status=='ready',result.reason
    assert result.spec.kind==kind
    assert VisualSpec.from_json(result.spec.to_json())==result.spec


def test_graph_roots_intersections_and_tangent():
    data=function_data(build_visual(QUESTIONS['quadratic']).spec)
    assert sorted(x for _,x,_ in data['roots'])==[-2,2]
    assert data['tangent']['x']==1 and data['tangent']['y']==-3 and data['tangent']['slope']==2
    intersections=function_data(build_visual(QUESTIONS['intersection']).spec)['intersections']
    assert intersections==[(1,1)]


def test_no_real_roots_and_derivative():
    spec=build_visual('Plot y=x^2+1 and show its derivative.').spec
    data=function_data(spec)
    assert data['roots']==[] and len(data['curves'])==2
    assert data['curves'][1][1][200]==0


@pytest.mark.parametrize('expression',[
 '__import__("os").system("whoami")','x.__class__','sin(__import__("os"))',
 '[x][0]','(lambda:1)()','1/0','1/x','x^999999','x^3','sqrt(x)','sin(x*x)','sin(x)+cos(x)','2**1000',
 '1/(1e-300)','sin(x+1/(1e-300))','9'*150])
def test_unsafe_or_unsupported_math_rejected(expression):
    with pytest.raises(VisualError): parse_expression(expression)


@pytest.mark.parametrize('question',[
 'Draw a tangent to y=x^2.', 'Plot y=sin(x) and its roots.',
 'Plot y=__import__("os").system("whoami").','Plot y=x from 3 to -3.',
 'Draw a resistor circuit with unknown values.',
 'Draw two resistors of 6 Ω in parallel.',
 'Draw a series and parallel circuit with resistors 6 Ω and 3 Ω.',
 'Draw a parallel AC circuit with resistors 6 Ω and 3 Ω.',
 'Draw a distance-time graph without numerical inputs.',
 'Plot a reaction-energy diagram with reactants=10 kJ/mol.',
 'Show a stoichiometry chart for H2 + O2 -> H2O.',
 'Show periodic trends in atomic radius for period 2.',
 'Draw a Punnett square for Tt × Tt with incomplete dominance.',
 'Visualize binary search for target=3 in [8,3,1].',
 'Visualize bubble sort with missing array.',
 'Draw the molecular structure of phenol.',
 'Draw a 3D graph of y=x^2.', 'Draw a pie chart for y=x.',
 'Draw a flowchart for an arbitrary uploaded program.',
 'Plot y=x and show a bubble sort trace on [2,1].'])
def test_missing_ambiguous_unsupported_requests_disclosed(question):
    result=build_visual(question)
    assert result.status=='unsupported', (question,result)
    assert result.reason and result.spec is None


def test_automatic_visual_and_no_visual_needed():
    assert build_visual(QUESTIONS['parallel']).status=='ready'
    assert build_visual('Explain the causes of the French Revolution.').status=='not_needed'
    assert build_visual('Draw a diagram of the French Revolution.').status=='unsupported'


def test_circuit_topology_and_values():
    parallel=circuit_values(build_visual(QUESTIONS['parallel']).spec.data)
    assert parallel['edges']==[('A','B'),('A','B')]
    assert parallel['equivalent_resistance']==2 and parallel['total_current']==6
    assert parallel['currents']==[2,4] and parallel['voltage_drops']==[12,12]
    series=circuit_values(build_visual(QUESTIONS['series']).spec.data)
    assert series['edges']==[('n0','n1'),('n1','n2')]
    assert series['equivalent_resistance']==9
    assert series['currents']==pytest.approx([4/3,4/3])
    assert sum(series['voltage_drops'])==pytest.approx(12)


def test_missing_voltage_is_not_fabricated():
    spec=build_visual('Draw two resistors of 6 Ω and 3 Ω in series.').spec
    assert spec.data['voltage'] is None
    assert circuit_values(spec.data)['currents'] is None


def test_motion_numeric_values():
    distance=build_visual(QUESTIONS['distance']).spec.data
    velocity=build_visual(QUESTIONS['velocity']).spec.data
    assert distance['times']==[0,5] and distance['values']==[0,15]
    assert velocity['times']==[0,4] and velocity['values']==[2,14]


def test_chemical_balance_and_known_values():
    assert parse_equation('2H2 + O2 -> 2H2O')['atoms']=={'H':4,'O':2}
    with pytest.raises(VisualError): parse_equation('H2 + O2 -> H2O')
    assert ELECTRONEGATIVITY[2][0]==('Li',3,.98)
    assert ELECTRONEGATIVITY[2][-1]==('F',9,3.98)
    assert all(r[0] not in ('Ne','Ar') for rows in ELECTRONEGATIVITY.values() for r in rows)


def test_punnett_mutually_consistent_probabilities():
    facts=cross_data(['Tt','Tt'])
    assert facts['cells']==['TT','Tt','Tt','tt']
    assert facts['genotypes']==[.25,.5,.25] and facts['phenotypes']==[.75,.25]
    assert sum(facts['genotypes'])==sum(facts['phenotypes'])==1
    assert cross_data(['TT','tt'])['genotypes']==[0,1,0]


def test_sorting_execution_and_search_states():
    values=[5,2,8,1,3]
    assert sort_states(values,'bubble')==[values,[2,5,1,3,8],[2,1,3,5,8],[1,2,3,5,8],[1,2,3,5,8]]
    assert sort_states(values,'selection')==[values,[1,2,8,5,3],[1,2,8,5,3],[1,2,3,5,8],[1,2,3,5,8]]
    assert sort_states([1,3,2],'selection',True)[-1]==[3,2,1]
    states=search_states([1,3,5,8,10],8)
    assert states[0]['mid']==2 and states[-1]['found'] and states[-1]['mid']==3
    missing=search_states([1,3,5],4)
    assert missing[-1]['mid'] is None and not missing[-1]['found']
    assert values==[5,2,8,1,3]


@pytest.mark.parametrize('name',QUESTIONS)
def test_real_rendering_png_svg_and_safe_frame(name):
    spec=build_visual(QUESTIONS[name]).spec
    rendered=render_visual(spec)
    assert rendered.png.startswith(b'\x89PNG\r\n\x1a\n') and len(rendered.png)>3000
    assert b'<svg' in rendered.svg and b'<script' not in rendered.svg
    assert b'http://www.w3.org' in rendered.svg  # XML namespace, not external execution
    assert rendered.frames==frame_count(spec)
    if rendered.frames>1: assert render_visual(spec,rendered.frames-1).png
    with pytest.raises(VisualError): render_visual(spec,rendered.frames)


def test_graph_axes_and_energy_calculations():
    graph=render_visual(build_visual(QUESTIONS['ohm']).spec)
    assert graph.facts['max_current']==2
    assert b'Voltage (V)' in graph.svg and b'Current (A)' in graph.svg
    motion=render_visual(build_visual(QUESTIONS['distance']).spec)
    assert b'Elapsed time (s)' in motion.svg and b'Distance travelled (m)' in motion.svg
    energy=render_visual(build_visual(QUESTIONS['energy']).spec)
    assert energy.facts=={'delta_h':-30,'activation_forward':40,'activation_reverse':70}


def test_mutated_or_forged_specs_are_validated_before_render():
    original=build_visual(QUESTIONS['parallel']).spec
    raw=json.loads(original.to_json()); raw['payload']=json.dumps(dict(topology='parallel',resistors=[0,-3],voltage=12))
    with pytest.raises(VisualError): VisualSpec.from_json(json.dumps(raw))
    data=original.data; data['resistors'][0]=999
    assert original.data['resistors'][0]==6
    with pytest.raises(VisualError): VisualSpec.create('unknown','bad','bad',{})


def test_visual_source_has_no_executable_student_code():
    source=Path(__file__).resolve().parents[1]/'01_educational_models/src/visual_learning'
    for path in source.glob('*.py'):
        tree=ast.parse(path.read_text(encoding='utf-8'))
        for node in ast.walk(tree):
            assert not (isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id in ('eval','exec','compile'))
            assert not (isinstance(node,(ast.Import,ast.ImportFrom)) and 'subprocess' in ast.unparse(node))


@pytest.fixture
def ui(monkeypatch):
    import streamlit as st
    import universal_tutor, classification
    from answer_quality import parse_answer
    from streamlit.testing.v1 import AppTest
    st.cache_resource.clear(); st.cache_data.clear()
    answer=parse_answer(json.dumps(dict(concept='Algorithm explanation',steps=['Compare and exchange adjacent elements.'],final_answer='The sorted array is [1,2,3,5,8].',uncertainty='',status='ok')))
    engine=Mock(); engine.classify.return_value=dict(subject='Computer Science',chapter='Algorithms',difficulty='Moderate',confidence=.9,chapter_method='test fixture',difficulty_method='test fixture',warnings=[],timings={})
    generate=Mock(return_value=answer)
    monkeypatch.setattr(classification,'load_models',lambda *_:object())
    monkeypatch.setattr(classification,'Classifier',lambda *_:engine)
    monkeypatch.setattr(universal_tutor,'generate_tutor_answer',generate)
    path=Path(__file__).resolve().parents[1]/'01_educational_models/src/unified_classifier_app.py'
    app=AppTest.from_file(str(path)).run(timeout=30)
    yield app,generate
    st.cache_data.clear(); st.cache_resource.clear()


def test_streamlit_visual_display_frame_controls_and_downloads(ui):
    app,generate=ui
    app.text_area[0].input(QUESTIONS['bubble']).run()
    app.button(key='submit_question').click().run(timeout=60)
    assert not app.exception
    assert any(h.value=='Visual Explanation' for h in app.subheader)
    assert len(app.image)==1
    assert assert_visual_downloads(app)
    app.slider[0].set_value(4).run(timeout=60)
    assert generate.call_count==1 and not app.exception
    app.text_area[0].input('Unrelated new question').run()
    assert not app.image and not app.slider


def test_visual_render_failure_keeps_answer_available(ui,monkeypatch):
    from visual_learning import streamlit_ui
    app,generate=ui
    monkeypatch.setattr(streamlit_ui,'_render',Mock(side_effect=RuntimeError('synthetic rendering failure')))
    app.text_area[0].input(QUESTIONS['bubble']).run()
    app.button(key='submit_question').click().run(timeout=60)
    assert not app.exception and generate.call_count==1
    assert any('sorted array' in m.value for m in app.markdown)
    assert any('Visual unavailable' in m.value for m in app.info)


def test_explicit_unsupported_visual_does_not_hide_answer(ui):
    app,_=ui
    app.text_area[0].input('Draw a molecular structure of phenol.').run()
    app.button(key='submit_question').click().run(timeout=60)
    assert not app.exception and any('No supported specialist' in c.value for c in app.info)
    assert any('sorted array' in m.value for m in app.markdown)


def test_trig_discontinuities_and_bounds():
    import numpy as np
    result=build_visual('Plot y=tan(2*x+1).')
    data=function_data(result.spec); ys=data['curves'][0][1]
    assert np.isnan(ys).any()
    assert build_visual('Plot y=sin(x+pi).').status=='ready'
    assert build_visual('Plot y=sin(99*x).').status=='unsupported'
    assert build_visual('Plot y=sin(x) from -1000 to 1000.').status=='unsupported'


def test_zero_function_coincident_curves_and_unicode():
    assert 'every x' in build_visual('Graph y=0.').spec.caption
    assert 'coincide' in build_visual('Graph y=x and y=x.').spec.caption
    assert build_visual('Graph y=x²-4.').status=='ready'
    assert build_visual('Plot y=x garbage_syntax').status=='unsupported'


def test_scientific_units_and_scaled_circuit_values():
    spec=build_visual('Draw two resistors of 6e3 Ω and 3 kΩ in parallel across 12 mV.').spec
    assert spec.data['resistors']==[6000,3000]
    assert spec.data['voltage']==.012
    assert circuit_values(spec.data)['total_current']==pytest.approx(.000006)
    assert build_visual('Draw two resistors of -6 Ω and 3 Ω in series.').status=='unsupported'


@pytest.mark.parametrize('question',[
    'Draw distance-time and velocity-time graphs for constant speed=3 m/s for 5 s.',
    'Draw a distance-time graph for constant speed=3 m/s for 5 s then rest for 2 s.',
    'Draw a velocity-time graph for constant speed=3 m/s and constant acceleration=2 m/s^2 for 5 s.',
    'Show electronegativity and atomic radius across period 2.',
    'Show electronegativity across period 2 and period 3.',
    'Draw a chart of reaction 2X + Y2 -> 2XY.',
    'Draw a monohybrid square for Tt × Tt and plot y=x.'])
def test_conflicting_or_multiple_requests_abstain(question):
    assert build_visual(question).status=='unsupported'


def test_supplied_motion_arrays_and_axis_direction():
    q='Plot velocity versus time with times [0,1,2] s and velocities [3,-1,-2] m/s.'
    spec=build_visual(q).spec
    assert spec.data['values']==[3,-1,-2]
    bad='Plot distance-time with times [0,1,2] s and distances [0,5,3] m.'
    assert build_visual(bad).status=='unsupported'
    rendered=render_visual(build_visual('Plot voltage versus current for a 5 ohm resistor.').spec)
    assert b'Current (A)' in rendered.svg and b'Voltage (V)' in rendered.svg


def test_probability_and_topology_cannot_be_supplied_as_forged_model_values():
    with pytest.raises(VisualError): VisualSpec.create('punnett','bad','bad',dict(parents=['Tt','Tt'],probability=.5))
    with pytest.raises(VisualError): VisualSpec.create('circuit','bad','bad',dict(topology='bridge',resistors=[6,3],voltage=12))
    with pytest.raises(VisualError): VisualSpec.create('function','bad','bad',dict(expressions=['sin(x)','x'],domain=[-5,5],tangent=None,derivative=False))


def test_concurrent_safe_rendering():
    from concurrent.futures import ThreadPoolExecutor
    specs=[build_visual(QUESTIONS[name]).spec for name in ('parallel','quadratic')]
    with ThreadPoolExecutor(max_workers=2) as pool:
        outputs=list(pool.map(render_visual,specs))
    assert all(r.png.startswith(b'\x89PNG') for r in outputs)


def test_uncertain_answer_disclosure(ui,monkeypatch):
    app,generate=ui
    generate.return_value['status']='uncertain'
    generate.return_value['verification']={'status':'failed'}
    app.text_area[0].input(QUESTIONS['bubble']).run()
    app.button(key='submit_question').click().run(timeout=60)
    assert not app.exception and app.image
    assert any('draft answer needs review' in w.value for w in app.warning)


def test_implicit_polynomial_multiplication_and_explicit_domain():
    spec=build_visual('Plot y=x(x-1) for x in [-2,3].').spec
    assert spec.data['domain']==[-2,3]
    assert sorted(x for _,x,_ in function_data(spec)['roots'])==[0,1]
    assert parse_expression('(x+1)(x-1)').expand()==parse_expression('x^2-1')


def test_ohm_voltage_units_and_requested_window():
    spec=build_visual('Plot current versus voltage for a 5 ohm resistor from 0 to 10 mV.').spec
    assert spec.data['max_voltage']==.01
    assert render_visual(spec).facts['max_current']==.002
    assert build_visual('Plot current versus voltage for a 5 ohm resistor from 5 to 10 V.').status=='unsupported'


def test_unsupported_algorithm_direction_and_nonfinite_data():
    assert build_visual('Draw a binary search flowchart for descending sorted input.').status=='unsupported'
    with pytest.raises(VisualError): VisualSpec.create('binary_search','bad','bad',dict(values=[1,float('inf')],target=1))


def test_unsupported_voltage_prefix_is_not_silently_ignored():
    q='Draw two resistors of 6 Ω and 3 Ω in parallel across 12 μV.'
    assert build_visual(q).status=='unsupported'
    q='Draw two resistors of 6 Ω and 3 Ω in parallel across 12 volts.'
    assert build_visual(q).spec.data['voltage']==12
