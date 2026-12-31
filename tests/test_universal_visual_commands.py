"""Closed targets, exact commands, ambiguity and frame/subject isolation."""
import pytest
from visual_learning.specs import VisualSpec,KINDS
from visual_learning.visual_elements import build_context
from visual_learning.visual_commands import parse_visual_command,visual_speech_phrases

DATA={
 'ray_optics':dict(family='convex_lens',focal_length=10,object_distance=30,object_height=1.5,unit='cm',illustrative=[],category='beyond_2f'),
 'function':dict(expressions=['x**2-4'],domain=[-5,5],tangent=1,derivative=False),
 'circuit':dict(topology='parallel',resistors=[6,3],voltage=12),
 'ohm':dict(resistance=6,max_voltage=12,current_on_y=True),
 'motion':dict(times=[0,1,2],values=[0,2,4],quantity='distance'),
 'reaction_energy':dict(reactants=10,products=-20,transition=40,unit='kJ/mol'),
 'stoichiometry':dict(equation='2H2 + O2 -> 2H2O'),
 'chemical_equation':dict(equation='2H2 + O2 -> 2H2O'),
 'periodic_trend':dict(period=2),
 'anatomy':dict(diagrams=['heart'],highlights=[]),
 'punnett':dict(parents=['Tt','Tt']), 'information_flow':{},
 'sorting':dict(algorithm='bubble',values=[5,2,8,1,3],descending=False),
 'binary_search':dict(values=[1,3,5,7,9],target=5),
 'linear_search':dict(values=[3,1,9,4],target=9),
 'photosynthesis':{}, 'free_body':dict(direction='right'),
 'flowchart':dict(algorithm='bubble',descending=False),
 'molecule':dict(molecules=['ethanol']),
 'organic_reaction':dict(reaction='ethene_hydrogenation'),
}


def spec(kind,**changes):return VisualSpec.create(kind,kind,'Validated test visual.',dict(DATA[kind],**changes))


def command(kind,text,current=(),view=None,**changes):
    context=build_context(spec(kind,**changes))
    return parse_visual_command(text,context,view or context.views[0][0],current)


def test_registry_inventory_covers_existing_kinds():assert set(DATA)==KINDS


@pytest.mark.parametrize('kind',sorted(DATA))
def test_registered_elements_and_vocab_are_closed_and_scoped(kind):
    context=build_context(spec(kind))
    assert context.elements and len({e.id for e in context.elements})==len(context.elements)
    for view,_ in context.views:
        phrases=visual_speech_phrases(context,view)
        assert '[unk]' in phrases and 1<=len(phrases)<=4096
        assert all(e.subject and e.visual_type==kind and e.targets for e in context.available(view))


@pytest.mark.parametrize('prefix',['Highlight','Circle','Show','Select','Please highlight','Could you highlight'])
def test_equivalent_verbs_share_exact_targets(prefix):
    result=command('circuit',prefix+' resistor R1.')
    assert result.valid and result.selected==('main:resistor_0',)


def test_multiselect_remove_clear_explain_zoom_reset():
    first=command('circuit','Highlight R1 and the battery')
    assert first.valid and len(first.selected)==2
    removed=command('circuit','Remove the r one highlight',first.selected)
    assert removed.valid and removed.selected==('main:source',)
    assert command('circuit','Clear highlights',removed.selected).selected==()
    explained=command('circuit','Explain resistor R1',first.selected)
    assert explained.valid and explained.selected==first.selected and explained.action=='explain'
    assert command('circuit','Zoom into R1').action=='zoom'
    assert command('circuit','Reset visual',first.selected).selected==()


@pytest.mark.parametrize('text',['Highlight resistor','Circle the parallel branch','Highlight a switch','Show current direction','Highlight R1 and the switch','Highlight R1; run code','rm -rf all','Highlight <script>','Show the mitral valve'])
def test_ambiguous_unsupported_and_outside_commands_are_atomic(text):
    result=command('circuit',text,('main:source',))
    assert not result.valid and result.selected==('main:source',)


def test_missing_source_is_not_renamed_as_battery():
    assert not command('circuit','Show battery',voltage=None).valid
    assert command('circuit','Show source terminals',voltage=None).valid


def test_mathematical_features_must_exist():
    assert command('function','Circle the vertex').valid
    assert command('function','Highlight the x-intercepts').valid
    assert command('function','Show origin').valid
    assert not command('function','Highlight hypotenuse').valid
    assert not command('function','Circle the vertex',expressions=['2*x+1'],tangent=None).valid
    assert not command('function','Show origin',domain=[1,5]).valid
    assert command('function','Show y intercept').valid
    mixed=build_context(spec('function',expressions=['2*x+1','x**2'],tangent=None))
    result=parse_visual_command('Highlight parabola',mixed,'main')
    assert result.valid and result.selected==('main:curve_1',)


def test_molecule_aliases_and_validated_bond_order():
    assert command('molecule','Highlight the hydroxyl group',view='molecule_0').valid
    assert command('molecule','Show the oxygen atom',view='molecule_0').valid
    assert not command('molecule','Show carbon atom',view='molecule_0').valid
    assert not command('molecule','Highlight double bond',view='molecule_0').valid
    assert command('molecule','Highlight double bond',view='molecule_0',molecules=['ethene']).valid
    assert command('molecule','Circle the benzene ring',view='molecule_0',molecules=['benzene']).valid


def test_reaction_has_no_invented_catalyst_molecule():
    context=build_context(spec('organic_reaction'))
    result=parse_visual_command('Highlight catalyst',context,'main')
    assert result.valid and result.targets==('main:catalyst',)
    target=next(e for e in context.elements if e.id=='main:catalyst')
    assert target.targets==('conditions',) and 'condition label' in target.description
    assert not parse_visual_command('Highlight oxygen atom',context,'main').valid


def test_flowchart_ambiguity_and_absent_trees():
    assert command('flowchart','Highlight the decision node').valid
    assert command('flowchart','Show start node').valid
    assert not command('flowchart','Show root node').valid
    assert not command('flowchart','Highlight decision node',algorithm='binary_search').valid


def test_duplicates_are_not_resolved_by_guessing():
    assert not command('sorting','Show smallest element',values=[2,1,1]).valid
    assert not command('sorting','Show value 1',values=[2,1,1]).valid
    assert command('sorting','Highlight index one',values=[2,1,1]).valid
    cross=build_context(spec('punnett'))
    assert not parse_visual_command('Show TT',cross,'genotypes').valid
    assert parse_visual_command('Show heterozygous genotype',cross,'genotypes').valid


def test_cross_visual_cross_subject_and_frame_keys():
    heart=build_context(spec('anatomy'));graph=build_context(spec('function'))
    assert 'highlight the aorta' in visual_speech_phrases(heart,'heart')
    assert 'highlight the aorta' not in visual_speech_phrases(graph,'main')
    assert not parse_visual_command('Highlight aorta',graph,'main').valid
    assert build_context(spec('sorting'),0).key!=build_context(spec('sorting'),1).key
    with pytest.raises(ValueError):graph.available('heart')


def test_invalid_state_rejected():
    assert not command('circuit','Show R1',current=[{}]).valid
    assert not command('circuit','Show R1',current=['heart:0']).valid


def test_large_motion_samples_have_bounded_explicit_vocabulary_views():
    context=build_context(spec('motion',times=list(range(100)),values=list(range(100))))
    assert len(context.views)>1
    assert all(len(visual_speech_phrases(context,view))<=4096 for view,_ in context.views)
    last=context.views[-1][0]
    assert parse_visual_command('Show point one hundred',context,last).valid
