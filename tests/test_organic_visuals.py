"""Molecular identity, rendering and app integration without language-model mocks of chemistry."""
from ui_assertions import assert_visual_downloads
from io import BytesIO
import json
from pathlib import Path
import xml.etree.ElementTree as ET
from unittest.mock import Mock
import pytest
from PIL import Image
from visual_learning import build_visual
from visual_learning.organic import PUBLIC,MOLECULES,REACTIONS,molecule,molecule_facts,reaction_facts,validated_smiles
from visual_learning.rendering import render_visual
from visual_learning.specs import VisualSpec,VisualError


@pytest.mark.parametrize('key',PUBLIC)
def test_molecular_formulas_and_nonzero_depiction(key):
    from rdkit.Chem.rdMolDescriptors import CalcMolFormula
    assert CalcMolFormula(molecule(key))==MOLECULES[key][2]
    result=build_visual('Draw the molecular structure of '+MOLECULES[key][0]+'.')
    assert result.status=='ready' and result.spec.kind=='molecule'
    rendered=render_visual(result.spec)
    image=Image.open(BytesIO(rendered.png));assert image.width>=260 and image.height>=260
    assert image.convert('L').getextrema()[0]<200
    root=ET.fromstring(rendered.svg)
    assert any(e.tag.endswith('path') for e in root.iter())
    assert not any(e.tag.endswith('image') or e.tag.endswith('script') for e in root.iter())


@pytest.mark.parametrize('key,orders',[
    ('methane',[]),('ethane',[1]),('ethene',[2]),('ethyne',[3]),
    ('ethanol',[1,1]),('ethanoic_acid',[1,1,2]),('propanone',[1,1,2])])
def test_bond_connectivity_and_orders(key,orders):
    m=molecule(key);assert sorted(b.GetBondTypeAsDouble() for b in m.GetBonds())==orders
    assert len(molecule_facts(key)['bonds'])==len(orders)
    assert all(a.GetAtomicNum()==6 for a in molecule('ethane').GetAtoms())


def test_benzene_is_one_aromatic_six_membered_ring():
    m=molecule('benzene')
    assert m.GetNumAtoms()==m.GetNumBonds()==6
    assert all(b.GetIsAromatic() for b in m.GetBonds())
    rings=m.GetRingInfo().AtomRings()
    assert len(rings)==1 and set(rings[0])==set(range(6))


@pytest.mark.parametrize('key,groups',[('ethanol',{'alcohol'}),('ethanoic_acid',{'carboxylic acid'}),
    ('ethanal',{'aldehyde'}),('propanone',{'ketone'}),('benzene',set()),('ethyl_ethanoate',{'ester'})])
def test_functional_groups_distinguish_acid_hydroxyl_from_alcohol(key,groups):
    assert set(molecule_facts(key)['groups'])==groups


@pytest.mark.parametrize('key',REACTIONS)
def test_reaction_templates_balance_include_biproducts_and_render(key):
    facts=reaction_facts(key)
    spec=VisualSpec.create('organic_reaction','Reaction','Validated template',{'reaction':key})
    rendered=render_visual(spec)
    assert rendered.facts['atoms']==facts['atoms'] and rendered.png.startswith(b'\x89PNG')
    assert facts['conditions'].encode() in rendered.svg
    assert 'water' in facts['products'] if key!='ethene_hydrogenation' else facts['reactants']==['ethene','hydrogen']
    if key=='esterification': assert facts['products']==['ethyl_ethanoate','water'] and facts['reversible']


@pytest.mark.parametrize('question,kind',[
    ('Show ethanol dehydration to ethene.','organic_reaction'),
    ('Illustrate hydrogenation of ethene to ethane.','organic_reaction'),
    ('Show the reaction between ethanoic acid and ethanol.','organic_reaction'),
    ('Show the molecular structure of CH₄.','molecule'),
    ('Draw ethene and ethyne.','molecule'),
    ('Draw SMILES: CCO','molecule'),
    ('Show the balanced chemical equation 2H₂ + O₂ → 2H₂O.','chemical_equation'),
    ('Show mole ratios for 2H2 + O2 -> 2H2O.','stoichiometry')])
def test_detection_paraphrases_and_unicode(question,kind):
    r=build_visual(question);assert r.status=='ready',r.reason
    assert r.spec.kind==kind


@pytest.mark.parametrize('question,kind',[
    ('Show stoichiometry for CH4 + 2O2 -> CO2 + 2H2O.','stoichiometry'),
    ('Show mole ratios for 2C2H6 + 7O2 -> 4CO2 + 6H2O.','stoichiometry'),
    ('Show the chemical equation C2H5OH -> C2H4 + H2O.','chemical_equation')])
def test_organic_formula_aliases_do_not_hijack_existing_equation_requests(question,kind):
    result=build_visual(question)
    assert result.status=='ready',result.reason
    assert result.spec.kind==kind


@pytest.mark.parametrize('question',[
    'Draw the molecular structure of phenol.','Draw ethanol and aspirin.',
    'Draw a 3D structure of benzene.','Draw ethanol dehydration to propene.',
    'Draw ethanol dehydration at 25°C.','Show ethanol oxidation to ethanoic acid.',
    'Show ethene hydrogenation with HCl.','Draw SMILES: CCO(C)C',
    'Show ethene hydrogenation with rhodium.','Show ethanol dehydration using nickel catalyst.',
    'Show ethene hydrogenation without a catalyst.','Show ethanol dehydration at 443K.',
    'Draw methane with SMILES: CCO','Draw SMILES: CCCC',
    'Show the balanced chemical equation H2 + O2 -> H2O.',
    'Draw the reaction-energy diagram without numerical values.'])
def test_unsupported_invalid_and_missing_requests_have_reasons(question):
    r=build_visual(question);assert r.status=='unsupported',r
    assert r.spec is None and r.reason


@pytest.mark.parametrize('smiles',['C1CC','CO(C)C','C.C','[CH3]','[Na+]','C'*101,'__import__("os")','<script>'])
def test_invalid_smiles_never_reaches_rendering(smiles):
    with pytest.raises(VisualError):validated_smiles(smiles)


def test_forged_model_supplied_structures_and_conditions_are_rejected():
    with pytest.raises(VisualError):VisualSpec.create('molecule','bad','bad',{'molecules':['ethanol'],'smiles':'CCC'})
    with pytest.raises(VisualError):VisualSpec.create('organic_reaction','bad','bad',{'reaction':'esterification','conditions':'invented'})
    with pytest.raises(VisualError):VisualSpec.create('organic_reaction','bad','bad',{'reaction':'arbitrary_reaction'})


def test_chemical_equation_output_contains_all_species_and_ratio():
    rendered=render_visual(build_visual('Show the balanced chemical equation 2H2 + O2 -> 2H2O.').spec)
    assert b'2H2 + O2' in rendered.svg and b'Stoichiometric mole ratio: 2 : 1 : 2' in rendered.svg


def test_missing_rdkit_is_disclosed(monkeypatch):
    import builtins
    from visual_learning.organic import toolkit
    old=builtins.__import__
    def unavailable(name,*args,**kwargs):
        if name=='rdkit':raise ImportError('missing')
        return old(name,*args,**kwargs)
    monkeypatch.setattr(builtins,'__import__',unavailable)
    with pytest.raises(VisualError,match='require RDKit'):toolkit()


def test_pure_ethanol_drawing_uses_validated_bonds_and_hydrogens_without_qwen():
    from answer_generator import generate_answer_result
    client=Mock();client.generate.side_effect=AssertionError('The diagram identity task is already complete locally.')
    answer=generate_answer_result('Draw the molecular structure of ethanol.','Chemistry',client=client,prefer_local=True)
    assert answer['status']=='ok' and 'C2H6O' in answer['final_answer']
    assert 'C1–C2 (single)' in answer['final_answer'] and 'C2–O3 (single)' in answer['final_answer']
    assert 'C1: 3 H' in answer['final_answer'] and 'O3: 1 H' in answer['final_answer']
    assert answer['visual_validation']['valid'];client.generate.assert_not_called()


def test_ethanol_explanation_teaches_functional_group_without_internal_details():
    from answer_generator import generate_answer_result
    client=Mock();client.generate.side_effect=AssertionError('The supported structure is complete locally.')
    answer=generate_answer_result('Draw ethanol and highlight its alcohol functional group. Explain the structure.','Chemistry',client=client,prefer_local=True)
    assert answer['status']=='ok' and answer['visual_validation']['valid']
    teaching=' '.join([answer['concept'],*answer['steps'],answer['final_answer']])
    assert 'CH3–CH2–OH' in teaching and 'hydroxyl' in teaching and 'C2H6O' in teaching
    assert 'SMILES' not in teaching and 'RDKit' not in teaching and 'valence' not in teaching
    client.generate.assert_not_called()


def test_dehydration_explanation_and_warning_are_reaction_specific():
    from answer_generator import generate_answer_result
    question='Show the dehydration reaction of ethanol to ethene. Draw the molecular structures of the reactant and products, and explain the reaction conditions.'
    client=Mock();client.generate.side_effect=AssertionError('The supported reaction is complete locally.')
    answer=generate_answer_result(question,'Chemistry',client=client,prefer_local=True)
    teaching=' '.join([answer['concept'],*answer['steps'],answer['final_answer']])
    assert answer['status']=='ok' and answer['visual_validation']['valid']
    assert 'C2H6O → C2H4 + H2O' in teaching
    assert 'double bond' in teaching and 'elimination' in teaching and '170 °C' in teaching
    assert 'esterification' not in teaching.casefold()
    assert all('esterification' not in item.casefold() for item in build_visual(question).spec.assumptions)
    client.generate.assert_not_called()


def test_organic_prose_conflicts_are_detected():
    from visual_learning.contracts import answer_contract,agreement_check
    from question_tasks import requested_outputs
    question='Draw ethanol and highlight its alcohol functional group.'
    contract=answer_contract(question,requested_outputs(question))
    draft=dict(contract.candidate,concept='Ethanol molecular formula is C2H4O.')
    assert any(issue['code']=='visual_formula_conflict' for issue in agreement_check(draft,contract)['issues'])
    reaction='Show the dehydration reaction of ethanol to ethene and explain the conditions.'
    contract=answer_contract(reaction,requested_outputs(reaction))
    draft=dict(contract.candidate,steps=['This is reversible esterification.'])
    assert any(issue['code']=='visual_reaction_conflict' for issue in agreement_check(draft,contract)['issues'])


def test_broader_chemistry_reasoning_is_not_claimed_as_solved_by_the_diagram():
    from visual_learning.contracts import answer_contract
    from question_tasks import requested_outputs
    q='Draw ethanol and explain its boiling point.'
    assert build_visual(q).spec is not None
    assert answer_contract(q,requested_outputs(q)) is None


def test_wrong_bond_description_cannot_pass_with_correct_numbers():
    from visual_learning.contracts import answer_contract,agreement_check
    from question_tasks import requested_outputs
    q='Draw the molecular structure of ethanol.';contract=answer_contract(q,requested_outputs(q))
    draft=dict(contract.candidate,outputs=dict(contract.candidate['outputs']))
    draft['outputs']['molecule_1']=draft['outputs']['molecule_1'].replace('(single)','(double)')
    assert not agreement_check(draft,contract)['valid']


@pytest.mark.parametrize('question',[
    'Draw the molecular structure of ethanol and highlight its alcohol group.',
    'Show ethanoic acid and ethanol esterification.',
    'Show mole ratios for 2H2 + O2 -> 2H2O.',
    'Show the balanced chemical equation 2H2 + O2 -> 2H2O.'])
def test_student_streamlit_runs_original_answer_workflow_and_downloads(monkeypatch,question):
    import streamlit as st
    import classification,answer_generator
    from answer_quality import parse_answer
    from streamlit.testing.v1 import AppTest
    st.cache_resource.clear();st.cache_data.clear()
    engine=Mock();engine.classify.return_value=dict(subject='Chemistry',chapter='Organic Chemistry',difficulty='Easy',confidence=.9,
        chapter_method='test',difficulty_method='test',warnings=[],timings={})
    monkeypatch.setattr(classification,'load_models',lambda *_:object())
    monkeypatch.setattr(classification,'Classifier',lambda *_:engine)
    answer=parse_answer(json.dumps(dict(concept='Chemistry explanation',steps=['Existing explanation.'],final_answer='Original answer preserved.',uncertainty='Not independently certified.',status='ok')))
    generate=Mock(return_value=answer);monkeypatch.setattr(answer_generator,'generate_answer_result',generate)
    path=Path(__file__).resolve().parents[1]/'01_educational_models/src/unified_classifier_app.py'
    app=AppTest.from_file(str(path)).run(timeout=30)
    app.text_area[0].input(question).run();app.button(key='submit_question').click().run(timeout=60)
    assert not app.exception and app.image and assert_visual_downloads(app)
    assert any('Original answer preserved' in x.value for x in app.markdown)
    engine.classify.assert_called_once();generate.assert_called_once()
    st.cache_resource.clear();st.cache_data.clear()

@pytest.mark.parametrize('verb', ['Show', 'Draw', 'Visualize', 'Illustrate', 'Sketch', 'Diagram of'])
@pytest.mark.parametrize('prompt,key,equation,conditions,teaching', [
    ('ethanol dehydration to ethene', 'ethanol_dehydration', 'C2H6O → C2H4 + H2O',
     'concentrated H2SO4, 170 °C', 'double bond forms in ethene'),
    ('ethene hydrogenation to ethane', 'ethene_hydrogenation', 'C2H4 + H2 → C2H6',
     'nickel catalyst, about 150 °C', 'bond becomes a single bond in ethane'),
    ('ethanoic acid and ethanol esterification', 'esterification', 'C2H4O2 + C2H6O ⇌ C4H8O2 + H2O',
     'concentrated H2SO4 catalyst; heat', 'ethyl ethanoate and water'),
])
def test_explicit_reaction_verbs_use_same_validated_answer(verb, prompt, key, equation, conditions, teaching):
    from answer_generator import generate_answer_result

    question = f'{verb} {prompt}.'
    visual = build_visual(question)
    assert visual.status == 'ready' and visual.requested
    assert visual.spec.kind == 'organic_reaction' and visual.spec.data['reaction'] == key
    client = Mock()
    client.generate.side_effect = AssertionError('Validated diagram should not request Qwen.')
    answer = generate_answer_result(question, 'Chemistry', client=client, prefer_local=True)
    assert answer['status'] == 'ok' and answer['visual_validation']['valid']
    assert answer['answer_source'] == 'validated local calculation'
    assert equation in answer['final_answer'] and conditions in answer['final_answer']
    assert prompt.casefold() not in answer['final_answer'].casefold()
    assert teaching in ' '.join(answer['steps'])
    assert any('Overall reaction only' in warning for warning in visual.spec.assumptions)
    assert any('reversible' in warning for warning in visual.spec.assumptions) == (key == 'esterification')
    client.generate.assert_not_called()


@pytest.mark.parametrize('question', [
    'Show why nickel catalyzes ethene hydrogenation.',
    'Show how the catalyst changes the rate of ethene hydrogenation.',
    'Draw ethene hydrogenation and explain the surface chemistry.',
    'Illustrate ethanoic acid and ethanol esterification and explain how to shift the equilibrium.',
    'Visualize ethanol dehydration and explain the structures in the transition state.',
    'Show ethene hydrogenation to ethane; what changes if more hydrogen is added?',
    'Explain ethene hydrogenation. Studies show that nickel is a catalyst.',
    'Show ethanol dehydration to propene.',
    'Illustrate ethene hydrogenation with rhodium.',
    'Show that the sum of two even integers is even.',
])
def test_non_diagram_requests_still_route_to_qwen(question):
    from answer_generator import generate_answer_result
    from question_tasks import requested_outputs
    from visual_learning.contracts import answer_contract

    assert answer_contract(question, requested_outputs(question)) is None
    client = Mock()
    client.generate.side_effect = RuntimeError('Reached model route.')
    with pytest.raises(RuntimeError, match='Reached model route'):
        generate_answer_result(question, client=client, prefer_local=True)
    client.generate.assert_called_once()


def test_reaction_diagram_accepts_polite_request_and_covered_details():
    from question_tasks import requested_outputs
    from visual_learning.contracts import answer_contract

    question = 'Could you please show me ethene hydrogenation to ethane and explain the reaction conditions?'
    contract = answer_contract(question, requested_outputs(question))
    assert contract.spec.kind == 'organic_reaction'
    assert contract.candidate['outputs']['reaction_equation'] == 'C2H4 + H2 → C2H6'


def test_prior_reaction_answer_is_refreshed_without_reclassifying():
    from answer_generator import generate_answer_result
    from workflow import ANSWER_RESULT_REVISION, run_workflow

    question = 'Show ethene hydrogenation to ethane.'
    info = {'subject': 'Chemistry', 'chapter': 'Hydrocarbons', 'difficulty': 'Easy'}
    state = {'workflow_result': {'question': question, 'classification': info,
                                'answer': {'final_answer': 'Previous Qwen answer'},
                                'answer_revision': 'phase7-permission-rag-v1+organic-20261107'}}
    classifier, client = Mock(), Mock()
    generate = Mock(side_effect=lambda *args: generate_answer_result(*args, client=client, prefer_local=True))

    result = run_workflow(question, classifier, generate, state)
    assert result['classification'] is info and result['answer_revision'] == ANSWER_RESULT_REVISION
    assert 'C2H4 + H2 → C2H6' in result['answer']['final_answer']
    assert run_workflow(question, classifier, generate, state) is result
    generate.assert_called_once()
    classifier.classify.assert_not_called()
    client.generate.assert_not_called()

