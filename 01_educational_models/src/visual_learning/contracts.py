"""Missing-input gates and shared, bounded answer/visual facts.

The tutor still gets at most one correction; these references replace a failed
draft only when the complete requested visual task has a local solver.
"""
from dataclasses import dataclass
import hashlib
import ast
import re
import sympy as sp
from .engine import REACTION_VISUAL_COMMAND, build_visual
from .specs import VisualSpec
from .maths import NUM, X, parse_expression, function_data
from question_tasks import task


def visual_input_notice(question):
    """Explicit instance requests only; code/theory/flowchart requests remain."""
    q=question.lower()
    asks_instance=bool(re.search(r'visuali[sz]|diagram|slider|after.*pass|every pass|trace|\b(draw|sketch|plot|graph|show|illustrate)\b',q))
    sorting=bool(re.search(r'\b(bubble|selection)\s*sort\b|binary\s*search',q))
    energy=bool(re.search(r'reaction[ -]energy|energy (?:profile|diagram)',q))
    circuit=bool(re.search(r'resistor|circuit',q) and re.search(r'\bseries\b|\bparallel\b',q))
    cross=bool(re.search(r'punnett|monohybrid',q))
    motion=bool(re.search(r'(?:distance|velocity)(?:[ –-]| versus | vs\.? )time',q))
    function=bool(re.search(r'\b(plot|graph|draw|sketch)\b',q) and re.search(r'linear|quadratic|parabola|function|tangent',q)
                  and not re.search(r'\by\s*=|[fg]\(x\)\s*=|\d',question,re.I))
    if not asks_instance or re.search(r'flow\s*chart|\bcode\b|pseudocode|complexity',q): return None
    from .ray_optics import family as optical_family
    try: optical=optical_family(question) is not None
    except ValueError: optical=False
    # A missing-input diagram request must not become an invitation to invent
    # distances. Broad optical concepts and unsupported systems retain Qwen.
    optical=optical and not re.search(r'\b(?:why|how|explain|derive|principles?|working|theory|compare|applications?|aberration|experiment|thick|compound|combination)\b',q)
    if not (sorting or energy or circuit or cross or motion or function or optical): return None
    # An explicit empty sorting array is complete input, although the visual
    # renderer requires at least one bar. Retain the existing no-passes solver.
    if sorting and 'binary' not in q and re.search(r'\[\s*\]',question) and question.count('[')==question.count(']')==1: return None
    visual=build_visual(question)
    if visual.spec is not None:
        if circuit and visual.spec.kind=='circuit' and visual.spec.data['voltage'] is None and re.search(r'calculate|find|determine|compute',q) and re.search(r'current|voltage drop',q):
            visual_reason='A numerical current or voltage drop requires the supply voltage; it was not supplied.'
        else: return None
    else: visual_reason=visual.reason
    # Unsupported representations remain eligible for a text explanation;
    # this preflight only stops missing/invalid template inputs.
    if re.search(r'incomplete dominance|codominan|sex.link|lethal|dihybrid|multiple alleles|\bAC\b|current source|bridge|3D',question,re.I): return None
    from answer_quality import notice_answer
    if sorting: message='Please supply exactly one numeric input array in square brackets (and a target for binary search). No array has been assumed.'
    elif energy: message='Please supply numeric reactant, product and transition-state energies, each in kJ/mol. All three are required; no energy values have been assumed.'
    elif circuit: message='Please supply one unambiguous series or parallel resistor group, each resistance with units, and the supply voltage when a numerical current is requested. No circuit values have been assumed.'
    elif cross: message='Please supply the two parental allele pairs for a supported single-locus cross. No parental genotypes have been assumed.'
    elif optical: message='Please specify one object-position category (such as beyond 2F), or supply a focal length and a positive real object distance with units. Illustrative distances are used only for a specified category and are explicitly labelled; no object position has been assumed.'
    elif function: message='Please supply the explicit function to plot, for example using y= followed by your expression. No function or numerical coefficients have been assumed.'
    else: message='Please supply time/value data or the supported motion parameters with units and duration. No motion values have been assumed.'
    # An invalid rather than absent input is not repaired by inventing numbers.
    if visual_reason: message+=' Input validation: '+visual_reason
    answer=notice_answer('insufficient_information',message)
    answer.update(quality_repair={'generation_attempts':0,'correction_attempts':0,'initial_issues':[]},
                  preflight={'matched':True,'visual_inputs':True,'reason':visual_reason},
                  verification={'status':'not_checked','checks_applied':[],'issues':[],
                                'coverage':'No completed solution claimed; required visual inputs are missing or invalid.'})
    return answer


@dataclass(frozen=True)
class VisualContract:
    spec: VisualSpec
    tasks: tuple
    candidate: dict
    facts: dict

# Additional requests that the same diagram and reaction facts can answer.
REACTION_DIAGRAM_DETAIL = re.compile(
    r"(?:draw|show|visuali[sz]e|illustrate|display|label|identify|explain|state|describe|include)"
    r"\s+(?:the\s+)?(?:overall (?:reaction|equation)|(?:balanced |chemical )?equation|"
    r"(?:molecular )?structures?(?: of (?:the )?(?:reactants? and products?|reactants?|products?))?|"
    r"reactants? and products?|products?|reactants?|(?:example |reaction )?conditions?)",
    re.I,
)


def _reaction_diagram_only(question, reaction):
    """Accept one validated reaction and requests covered by its diagram."""
    from .organic import MOLECULES, REACTIONS

    command = REACTION_VISUAL_COMMAND.match(question)
    if command is None:
        return False
    clauses = re.split(
        r"[;.!?]\s+|,?\s+and\s+(?=draw\b|show\b|visuali[sz]e\b|illustrate\b|display\b|"
        r"label\b|identify\b|explain\b|state\b|describe\b|include\b)",
        question[command.end():].strip().rstrip(".!?"),
        flags=re.I,
    )
    if any(not REACTION_DIAGRAM_DETAIL.fullmatch(clause.strip(" ,")) for clause in clauses[1:]):
        return False
    template = REACTIONS[reaction]
    residual = clauses[0].casefold().translate(str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789"))
    aliases = [alias.casefold() for species in template["reactants"] + template["products"]
               for alias in MOLECULES[species][3]]
    for alias in sorted(aliases, key=len, reverse=True):
        residual = re.sub(r"(?<!\w)" + re.escape(alias) + r"(?!\w)", " ", residual)
    # The builder already rejected conflicting reaction conditions.
    residual = re.sub(r"\b\d+\s*(?:°\s*c|degrees?\s*c)\b", " ", residual)
    reaction_name = reaction.split("_")[-1]
    catalyst = r"nickel|ni" if reaction == "ethene_hydrogenation" else r"h2so4|sulfuric acid|sulphuric acid"
    return re.fullmatch(
        rf"(?:[\s,:+→⇌]|->|<=>|\b(?:the|a|an|of|and|with|between|from|to|into|producing|yielding|"
        rf"reaction|diagram|equation|overall|balanced|chemical|{reaction_name}|"
        rf"using|in|presence|at|about|catalyst|concentrated|{catalyst}|"
        r"heat|heated|heating)\b)*",
        residual,
    ) is not None


def answer_contract(question,original_tasks):
    visual=build_visual(question)
    if visual.spec is None: return None
    spec=visual.spec; d=spec.data; ids={t['id'] for t in original_tasks}; q=question.lower()
    if spec.kind=='ray_optics':
        from .ray_optics import ray_contract
        return ray_contract(question,original_tasks,visual)
    if spec.kind=='punnett':
        from genetics_scope import single_offspring_scope
        if not single_offspring_scope(question):return None
    if spec.kind=='function' and re.search(r'\b(domain|range|integral|integrate|area|volume|curvature|normal|maximum|minimum|axis|inverse|limit|arc length)\b',q): return None
    if spec.kind=='circuit' and re.search(r'\b(energy|charge|efficiency|frequency|time|heat)\b',q): return None
    explicit=visual.requested or bool(re.search(r'\b(show|display|illustrate)\b.*(?:square|punnett|pass|trace)',q))
    if not explicit or re.search(r'\b(prove|derive|code|implement|complexity|why|linkage|tolerance|temperature|integral|integrate|area|volume|curvature|normal|maximum|minimum)\b|\bpower\b(?!\s+supply)|\([a-f]\)',q): return None
    outputs={}; steps=[]; facts={}; tasks=[]
    def add(key,label,value,pattern):
        tasks.append(task(key,label,pattern)); outputs[key]=value
    if spec.kind == 'anatomy':
        from .anatomy import CATALOG, parts_for
        residual = q
        for key in d['diagrams']:
            phrases = [*CATALOG[key]['aliases'], *(a for p in parts_for(key) for a in p.get('aliases',())), *(re.sub(r'\s*\(.*?\)', '', p['label']).lower() for p in parts_for(key))]
            if key.startswith('brain'):
                phrases += [*CATALOG['brain']['aliases'],'lateral','sagittal','midsagittal','coronal','superior','inferior','cross section','section','basic','intermediate','advanced','anatomy','atlas','views','view']
            for phrase in sorted(phrases, key=len, reverse=True):
                residual = re.sub(r'(?<!\w)' + re.escape(phrase) + r'(?!\w)', ' ', residual)
        if not re.fullmatch(
            r'(?:[\s,.?!]|\b(?:draw|show|illustrate|visualize|visualise|label|highlight|explain|describe|'
            r'the|a|an|human|its|their|and|with|of|each|all|four|chambers|functions?|organs?|structures?|diagram)\b)*',
            residual,
        ):
            return None
        facts = {key: {p['label']: p['function'] for p in parts_for(key)} for key in d['diagrams']}
        from .anatomy_teaching import educational_answer
        candidate=educational_answer(spec)
        for index, key in enumerate(d['diagrams'], 1):
            tasks.append(task('anatomy_'+str(index),CATALOG[key]['title'],r'\w'))
        return VisualContract(spec,tuple(tasks),candidate,facts)
    elif spec.kind in ('molecule','organic_reaction'):
        # Complete only a bounded diagram/identity request. Additional chemistry
        # explanations retain the original model workflow and uncertainty.
        if spec.kind == 'organic_reaction':
            if not _reaction_diagram_only(question, d['reaction']):
                return None
        elif ids != {'answer'} or re.search(
            r'\b(discuss|compare|properties|boiling|melting|solubility|calculate|mechanism|yield|equilibrium constant|'
            r'resonance|hybridi[sz]ation|orbital|synthesis|preparation|oxidation|combustion)\b', q
        ):
            return None
        from .organic import molecule_facts,reaction_facts
        if spec.kind=='molecule':
            facts=dict(molecules=[molecule_facts(k) for k in d['molecules']])
            for i,m in enumerate(facts['molecules']):
                atoms=m['atoms'];names=[a['label'] for a in atoms]
                bonds=', '.join(names[b['a']]+'–'+names[b['b']]+' ('+('aromatic' if b['aromatic'] else {1.0:'single',2.0:'double',3.0:'triple'}[b['order']])+')' for b in m['bonds']) or 'No heavy-atom bonds'
                hydrogens=', '.join(a['label']+': '+str(a['hydrogens'])+' H' for a in atoms)
                groups=', '.join(m['groups']) or 'none of the highlighted functional groups'
                text=f"{m['name']}: molecular formula {m['formula']}. Bonds: {bonds}. Hydrogens: {hydrogens}. Functional groups: {groups}."
                add(f'molecule_{i+1}',m['name']+' structure',text,r'\w')
            steps=['Read the molecular formula to count each kind of atom.',
                   'Follow the bonds in the diagram to see how the atoms are connected.',
                   'Identify the highlighted functional group, which helps determine the molecule family.']
            if d['molecules']==['ethanol']:
                steps=['Ethanol has formula C2H6O: two carbon atoms, six hydrogen atoms and one oxygen atom.',
                       'Its connectivity is CH3–CH2–OH: the two carbon atoms form a chain and the oxygen is bonded at one end.',
                       'The –OH group is a hydroxyl group attached to a saturated carbon. This makes ethanol an alcohol.']
        else:
            facts=reaction_facts(d['reaction'])
            add('reaction_equation','Overall reaction',facts['equation'],r'\w')
            add('conditions','Validated example conditions',facts['conditions'],r'\w')
            steps=['Identify the reactants and products in the balanced equation: '+facts['equation']+'.',
                   'The atom counts are conserved on both sides of the equation.',
                   facts['conditions']+'.',
                   'These conditions describe a supported example, not a predicted yield or a laboratory procedure.']
            if d['reaction']=='ethanol_dehydration':
                steps[1]='Ethanol loses the elements of water: H and OH leave adjacent atoms, and a carbon–carbon double bond forms in ethene. This is an elimination reaction.'
            elif d['reaction']=='ethene_hydrogenation':
                steps[1]='Hydrogen adds across the carbon–carbon double bond in ethene. Each carbon gains one hydrogen and the C=C bond becomes a single bond in ethane.'
            else:
                steps[1]='Ethanoic acid and ethanol form the ester ethyl ethanoate and water. The double arrow shows that the reaction is reversible.'
    elif spec.kind=='circuit' and d['topology']=='parallel' and len(d['resistors'])==2 and d['voltage'] is not None:
        if not ids<={'answer','equivalent_resistance','total_current','branch_current_1','branch_current_2'}: return None
        from .physics import circuit_values
        facts=circuit_values(d); r1,r2=d['resistors']; v=d['voltage']; eq=facts['equivalent_resistance']
        add('equivalent_resistance','Equivalent resistance',f'{eq:.8g} ohm',r'equivalent|resistance')
        add('total_current','Total current',f"{facts['total_current']:.8g} A",r'total current')
        for i in range(2): add(f'branch_current_{i+1}',f'Current through resistor R{i+1}',f"{facts['currents'][i]:.8g} A",r'current|branch')
        add('branch_voltages','Voltage across both parallel branches',f'R1 and R2 each have {v:.8g} V.',r'voltage|V')
        steps=[f'The supply is an ideal {v:g} V voltage source. Both parallel branches connect to the same two nodes, so each has {v:g} V.',
               f'Equivalent resistance: $R_{{eq}}=1/(1/{r1:g}+1/{r2:g})={eq:.8g}\\,\\Omega$.',
               f"Total current: $I_{{total}}=V/R_{{eq}}={v:g}/{eq:.8g}={facts['total_current']:.8g}\\,\\mathrm{{A}}$.",
               f"First branch: $I_1=V/R_1={v:g}/{r1:g}={facts['currents'][0]:.8g}\\,\\mathrm{{A}}$.",
               f"Second branch: $I_2=V/R_2={v:g}/{r2:g}={facts['currents'][1]:.8g}\\,\\mathrm{{A}}$.",
               f"Current conservation: {facts['currents'][0]:.8g} A + {facts['currents'][1]:.8g} A = {facts['total_current']:.8g} A."]
    elif spec.kind=='punnett':
        allowed={'genotype_ratio','phenotype_ratio','recessive_probability','punnett_square'}
        if not ids<=allowed: return None
        from .biology import cross_data
        from answer_verification import monohybrid_reference,deterministic_repair
        refs=monohybrid_reference(' × '.join(d['parents']))
        names=[('genotype_ratio','Genotype ratio'),('phenotype_ratio','Phenotype ratio under complete dominance'),
               ('recessive_probability','Recessive offspring probability'),('punnett_square','Punnett square')]
        tasks=[task(k,label,r'\w|\|') for k,label in names]
        candidate=deterministic_repair(tasks,dict(parallel=None,monohybrid=refs,sorting=None))
        calculated=cross_data(d['parents'])
        counts=[calculated['cells'].count(label) for label in calculated['labels']]
        candidate['steps'] += ['Count the four cells in '+':'.join(calculated['labels'])+' order: '+':'.join(map(str,counts))+'.',
            f"The recessive phenotype has {counts[2]} of 4 equally likely combinations: {counts[2]}/4 = {calculated['phenotypes'][1]:.8g} = {100*calculated['phenotypes'][1]:.8g}%. The other {4-counts[2]}/4 combinations express the dominant phenotype under complete dominance."]
        return VisualContract(spec,tuple(tasks),candidate,calculated)
    elif spec.kind=='circuit':
        if not ids<={'answer','equivalent_resistance','total_current','branch_current_1','branch_current_2'}: return None
        from .physics import circuit_values
        facts=circuit_values(d);eq=facts['equivalent_resistance'];v=d['voltage'];rs=d['resistors']
        add('equivalent_resistance','Equivalent resistance',f'{eq:.8g} ohm',r'resistance|ohm')
        formula='+'.join(f'{r:g}' for r in rs) if d['topology']=='series' else '1/('+ '+'.join(f'1/{r:g}' for r in rs)+')'
        steps=[f"Student resistor values: {rs} ohm, connected in {d['topology']}.",f'Equivalent resistance: $R_{{eq}}={formula}={eq:.8g}\\,\\Omega$.']
        if v is None:
            add('unspecified_source','Supply/current information','Supply voltage was not specified; numerical currents and voltage drops cannot be determined.',r'not specified|cannot')
            steps.append('Only the resistance and topology were supplied; no source voltage or numerical current is assumed.')
        else:
            add('total_current','Total current',f"{facts['total_current']:.8g} A",r'current|A')
            steps.append(f"Total current: $I=V/R_{{eq}}={v:g}/{eq:.8g}={facts['total_current']:.8g}\\,\\mathrm{{A}}$.")
            for i,(r,current,drop) in enumerate(zip(rs,facts['currents'],facts['voltage_drops']),1):
                add(f'branch_current_{i}',f'Current through R{i}',f'{current:.8g} A',r'current|A')
                add(f'voltage_drop_{i}',f'Voltage across R{i}',f'{drop:.8g} V',r'voltage|V')
                steps.append(f'Resistor {i}: $I_{i}={current:.8g}\\,\\mathrm{{A}}$, $V_{i}=I_{i}R_{i}={current:.8g}\\times {r:g}={drop:.8g}\\,\\mathrm{{V}}$.')
            steps.append('In series the current is common and voltage drops sum to the supply.' if d['topology']=='series' else 'In parallel both ends share the same two nodes: every branch has the full supply voltage, and branch currents sum to the supply current.')
    elif spec.kind=='sorting':
        if not ids<={'sorted_array','sorting_passes','answer'}: return None
        from .algorithms import sort_states
        states=sort_states(d['values'],d['algorithm'],d['descending']); facts=dict(states=states)
        add('sorting_passes','Array after each full pass','\n'.join(f'Pass {i}: {a}' for i,a in enumerate(states[1:],1)) or f'No passes are required: {states[0]}.',r'pass|No passes')
        steps=[f"Student input: {states[0]}.",f"Execute {d['algorithm']} sort with left-to-right comparisons and the specified direction.",f'Final sorted array: {states[-1]}.']
        steps += [f'After full pass {i}: {state}. The selected extreme of the remaining segment is now in its final position.' for i,state in enumerate(states[1:],1)]
    elif spec.kind=='binary_search':
        if not ids<={'answer'} or re.search(r'first occurrence|last occurrence|all occurrences|recursive',q): return None
        from .algorithms import search_states
        states=search_states(d['values'],d['target']);found=states[-1]['found'];index=states[-1]['mid'] if found else None
        facts=dict(states=states,found=found,index=index)
        add('search_result','Binary search result',f"Target {d['target']:g} found at zero-based index {index}." if found else f"Target {d['target']:g} is not present.",r'index|not present')
        steps=[f"Student array: {d['values']}; target: {d['target']:g}. Indices are zero-based."]
        steps += [f"Comparison {i}: low={state['lo']}, high={state['hi']}, mid={state['mid']}, value={state['value']}." if state['mid'] is not None else f"Search interval is empty: low={state['lo']}, high={state['hi']}." for i,state in enumerate(states,1)]
        steps += [f"At comparison {i}, {s['value']} {'equals' if s['found'] else 'is less than' if s['value']<d['target'] else 'is greater than'} target {d['target']:g}; "+('stop at this index.' if s['found'] else f"continue with indices above {s['mid']}." if s['value']<d['target'] else f"continue with indices below {s['mid']}.") for i,s in enumerate(states,1) if s['mid'] is not None]
        steps.append('At each unsuccessful comparison retain only the half that can contain the target. '+outputs['search_result'])
    elif spec.kind=='reaction_energy':
        if not ids<= {'answer'}: return None
        facts=dict(delta_h=d['products']-d['reactants'],activation_forward=d['transition']-d['reactants'],activation_reverse=d['transition']-d['products'])
        add('delta_h','Reaction energy change ΔH',f"{facts['delta_h']:g} kJ/mol",r'ΔH|energy|kJ')
        add('activation_forward','Forward activation energy',f"{facts['activation_forward']:g} kJ/mol",r'activation|kJ')
        add('activation_reverse','Reverse activation energy',f"{facts['activation_reverse']:g} kJ/mol",r'activation|kJ')
        steps=["Reaction energy change is the product-minus-reactant level. Activation energy is the rise from each starting level to the transition state; these differences describe a single specified barrier.",f"Supplied energies: reactants {d['reactants']:g}, products {d['products']:g}, transition state {d['transition']:g} kJ/mol.",
               f"ΔH = {d['products']:g} − {d['reactants']:g} = {facts['delta_h']:g} kJ/mol.",
               f"Forward Ea = {d['transition']:g} − {d['reactants']:g} = {facts['activation_forward']:g} kJ/mol; reverse Ea = {d['transition']:g} − {d['products']:g} = {facts['activation_reverse']:g} kJ/mol.",
               'The local plot uses these exact levels; horizontal reaction-coordinate spacing and curve shape are schematic, not time or a predicted mechanism.']
    elif spec.kind=='function':
        if not ids<={'answer'}: return None
        from .worked_math import graph_solution
        solution=graph_solution(spec,question)
        if solution is None: return None
        math_tasks,candidate,math_facts=solution
        return VisualContract(spec,math_tasks,candidate,math_facts)
    else: return None
    if not tasks: return None
    concept=('Ethanol is a two-carbon alcohol with a hydroxyl (–OH) group.' if spec.kind=='molecule' and d['molecules']==['ethanol'] else
             'Dehydration removes water from ethanol to form the alkene ethene.' if spec.kind=='organic_reaction' and d['reaction']=='ethanol_dehydration' else spec.title)
    candidate=dict(concept=concept,steps=steps,final_answer='Results:',outputs=outputs,
                   status='ok',uncertainty='Reference calculations cover the stated visual assumptions, not every possible interpretation.')
    if spec.kind=='sorting': candidate['final_answer']=outputs['sorting_passes']
    return VisualContract(spec,tuple(tasks),candidate,facts)


def agreement_check(answer,contract):
    """Conservative output comparison; unreadable/mismatched drafts get repair."""
    if contract is None: return {'checked':False,'issues':[]}
    issues=[]
    if answer['status'] in ('out_of_scope','insufficient_information'):
        issues.append(dict(code='validated_visual_declined',message='The explicit inputs form a validated local visual; provide its supported results without guessing.'))
    expected=contract.candidate['outputs']; actual=answer.get('outputs',{})
    from answer_verification import plain
    for key,wanted in expected.items():
        text=plain(actual.get(key,'')); target=plain(wanted)
        if contract.spec.kind in ('anatomy','molecule','organic_reaction','ray_optics'):
            if ' '.join(text.split()).casefold()!=' '.join(target.split()).casefold():
                issues.append(dict(code='visual_optics_identity' if contract.spec.kind=='ray_optics' else 'visual_chemical_identity',message='Preserve the canonical validated visual facts for '+key+': '+wanted))
            continue
        if key=='sorting_passes':
            try:
                pairs=re.findall(r'Pass\s*(\d+)\s*:\s*(\[[^\[\]]*\])',actual.get(key,''),re.I)
                valid=[(int(i),ast.literal_eval(a)) for i,a in pairs]==list(enumerate(contract.facts['states'][1:],1))
                if len(contract.facts['states'])==1:
                    valid=actual.get(key)==wanted
            except (ValueError,SyntaxError): valid=False
            if not valid: issues.append(dict(code='visual_sorting_trace',message='Preserve every actual deterministic full-pass array.'))
            continue
        if key=='search_result':
            valid=text==target
            if not valid: issues.append(dict(code='visual_search_result',message='Preserve the deterministic search result and zero-based index.'))
            continue
        if key in ('punnett_square','genotype_ratio','phenotype_ratio','recessive_probability'):
            # Existing task-specific validators assess these structures.
            continue
        if key=='tangent_equation':
            try:
                expression=text.rsplit('=',1)[-1].strip().rstrip('. ').replace(' ','')
                valid=sp.expand(parse_expression(expression)-parse_expression(contract.facts['tangent']['expression']))==0
            except (ValueError,TypeError): valid=False
        elif key.startswith('real_roots') and 'No real roots' in wanted:
            valid='no real roots' in text.lower()
        elif key=='intersections' and not re.search(NUM,target):
            valid=text.casefold()==target.casefold()
        else:
            values=[float(v) for v in re.findall(NUM,text)]; wanted_values=[float(v) for v in re.findall(NUM,target)]
            if key.startswith('real_roots'): values.sort(); wanted_values.sort()
            valid=len(values)==len(wanted_values) and all(abs(a-b)<=1e-6*max(1,abs(b)) for a,b in zip(values,wanted_values))
        if key in ('delta_h','activation_forward','activation_reverse'):
            # Numeric equality alone must not accept J/mol as kJ/mol. Keep the
            # bounded output format explicit; alternate unreadable units repair.
            valid=valid and bool(re.search(r'\bkJ\s*/\s*mol\b',text))
        elif key=='branch_voltages':
            from answer_verification import quantities
            volts=[v['value'] for v in quantities(text) if v['dimension']=='voltage']
            valid=valid and bool(volts) and all(abs(v-contract.spec.data['voltage'])<=1e-8 for v in volts)
        elif contract.spec.kind=='circuit' and key in expected and key!='unspecified_source':
            from answer_verification import quantities
            dimensions='resistance' if key=='equivalent_resistance' else 'voltage' if key.startswith('voltage_drop') else 'current'
            units=[v for v in quantities(text) if v['dimension']==dimensions]
            expected_units=[v for v in quantities(target) if v['dimension']==dimensions]
            valid=valid and len(units)==len(expected_units)==1 and abs(units[0]['value']-expected_units[0]['value'])<=1e-6*max(1,abs(expected_units[0]['value']))
        elif key=='unspecified_source':
            valid=valid and 'not specified' in text.lower() and 'cannot' in text.lower()
        if not valid: issues.append(dict(code='visual_answer_mismatch',message=f'Preserve the validated {key} result: {wanted}.'))
    if contract.spec.kind=='ray_optics':
        # This is a closed teaching contract. Checking output slots alone lets
        # a correct result conceal contradictory ray rules in the worked steps.
        normalize=lambda value:' '.join(plain(value).split()).casefold()
        if normalize(answer['concept'])!=normalize(contract.candidate['concept']) or [normalize(s) for s in answer['steps']]!=[normalize(s) for s in contract.candidate['steps']]:
            issues.append(dict(code='visual_optics_explanation',message='Use the bounded ideal-optics teaching steps as well as their image properties. Broader optical explanations are not certified by this contract.'))
    text='\n'.join([answer['concept'],*answer['steps'],answer['final_answer']])
    if contract.spec.kind=='molecule':
        for molecule in contract.facts['molecules']:
            for claimed in re.findall(r'\b'+re.escape(molecule['name'])+r'\b[^.\n]{0,70}?\b(?:molecular )?formula\s*(?:is|:|=)?\s*([A-Z][A-Za-z0-9]*)',text,re.I):
                if claimed.casefold()!=molecule['formula'].casefold():
                    issues.append(dict(code='visual_formula_conflict',message='The stated molecular formula contradicts the validated structure.'))
    if contract.spec.kind=='organic_reaction' and contract.spec.data['reaction']=='ethanol_dehydration':
        if re.search(r'\breversible esterification\b|\bethanol\s+(?:forms|produces|yields)\s+ethanoic acid\b',text,re.I):
            issues.append(dict(code='visual_reaction_conflict',message='The prose describes a different reaction from ethanol dehydration.'))
    if contract.spec.kind=='function':
        # Structured output slots cannot conceal contradictory explicit prose.
        for key in ('vertex','tangent_point'):
            name='vertex' if key=='vertex' else 'tangent point'
            if key not in expected: continue
            target=[float(n) for n in re.findall(NUM,expected[key])]
            for m in re.finditer(name+r'\s*(?:is|:|=)?\s*\(\s*('+NUM+r')\s*,\s*('+NUM+r')\s*\)',text,re.I):
                if any(abs(float(n)-v)>1e-6 for n,v in zip(m.groups(),target)):
                    issues.append(dict(code='visual_display_conflict',message='A displayed '+name+' contradicts the calculated coordinates.'))
        if 'real_roots' in expected:
            target=[float(n) for n in re.findall(NUM,expected['real_roots'])]
            for m in re.finditer(r'roots?\s+(?:are|is|:)\s*('+NUM+r'(?:\s*(?:,|and)\s*'+NUM+r')*)',text,re.I):
                claimed=[float(n) for n in re.findall(NUM,m[1])]
                if any(not any(abs(n-v)<1e-6 for v in target) for n in claimed):
                    issues.append(dict(code='visual_display_conflict',message='A displayed root contradicts the supplied function.'))
    if contract.spec.kind=='circuit' and (re.search(r'current source',text,re.I) or contract.spec.data['topology']=='parallel' and re.search(r'voltage[ -]divider',text,re.I)):
        issues.append(dict(code='parallel_source_law',message='Use the stated voltage source and equal voltage across parallel branches, not a current source or voltage-divider calculation.'))
    return dict(checked=True,valid=not issues,issues=issues,kind=contract.spec.kind,
                coverage='Only the specified visual task and listed output facts are checked; full prose reasoning is not certified.')


def attach_reference(answer,question,contract):
    if contract:
        answer['visual_reference']=dict(question_sha256=hashlib.sha256(question.strip().encode()).hexdigest(),
                                        spec=contract.spec.to_json(),facts=contract.facts)
