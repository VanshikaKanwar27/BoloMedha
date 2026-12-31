"""Curriculum-neutral facts from validated specs, never label assignments."""
import json
import re
from .engine import build_visual


def task_context(question):
    visual=build_visual(question)
    if visual.spec is None: return None
    spec=visual.spec; d=spec.data; facts=dict(kind=spec.kind,inputs=d)
    if spec.kind == 'ray_optics':
        from .ray_optics import solve, teaching
        facts['validated_facts']=solve(d)
        facts['principal_ray_rules']=teaching(d)['steps']
        facts['operations']='Use these ideal-model facts only within their stated assumptions. Distinguish illustrative inputs from supplied values. Do not infer thick-lens or experimental behavior.'
        return facts
    if spec.kind == 'anatomy':
        from .anatomy import parts_for
        from .anatomy_teaching import selection_notes
        facts['operations'] = 'Explain normal anatomy using location, function and connections. Prioritize selected structures. Do not describe renderer implementation in teaching steps. Independent educator review is pending.'
        facts['selected_structure_notes'] = selection_notes(spec)
        facts['validated_facts'] = {key: [{k: p[k] for k in ('label','function')} for p in parts_for(key)]
                                    for key in d['diagrams']}
        return facts
    if spec.kind in ('molecule','organic_reaction'):
        from .organic import molecule_facts,reaction_facts
        facts['operations']='Curated 2D molecular connectivity and chemical identity, not predicted products or a mechanism.'
        facts['validated_facts']=[molecule_facts(k) for k in d['molecules']] if spec.kind=='molecule' else reaction_facts(d['reaction'])
        return facts
    if spec.kind=='punnett':
        facts['operations']='Mendelian segregation; combine gametes at one autosomal locus; offspring genotype and complete-dominance phenotype probabilities.'
    elif spec.kind=='function':
        from .maths import parse_expression,X
        import sympy as sp
        expressions=[parse_expression(e) for e in d['expressions']]
        facts['polynomial_degrees']=[int(sp.degree(e,X)) if e.is_polynomial(X) and e!=0 else None for e in expressions]
        operations=['plot the supplied function']
        if re.search(r'roots?',question,re.I): operations.append('solve polynomial equal to zero for real roots')
        if d['tangent'] is not None: operations.append('differentiate the supplied curve to find its tangent slope and equation')
        if d['derivative']: operations.append('differentiate the supplied function')
        if len(expressions)>1: operations.append('solve equality of two functions for intersections')
        facts['operations']='; '.join(operations)
    else:
        facts['operations']={
            'circuit':'Ideal DC resistor network; Ohm law and Kirchhoff voltage/current laws.',
            'ohm':'Voltage-current relation for an ideal ohmic resistor.',
            'motion':'Kinematics; distance or signed velocity versus elapsed time.',
            'reaction_energy':'Chemical reaction energetics; energy change and activation barriers from supplied levels.',
            'stoichiometry':'Conservation of atoms and balanced-reaction coefficients.',
            'chemical_equation':'Conservation of atoms in a supplied balanced equation; chemical feasibility is not inferred.',
            'periodic_trend':'Pauling electronegativity variation across one specified period.',
            'information_flow':'DNA replication copies DNA; transcription produces RNA; translation of protein-coding RNA produces a polypeptide.',
            'sorting':'Execute the specified sorting algorithm and compare full-pass array states.',
            'binary_search':'Binary search on ascending sorted data; compare midpoint and target, narrowing the index interval.',
            'flowchart':'Control flow of the specified deterministic algorithm.'}[spec.kind]
    return facts


def curriculum_question(question):
    context=task_context(question)
    # Short symbolic curves/crosses lose task meaning in lexical retrieval.
    # Keep other subjects' incumbent review input unchanged: their numerical
    # facts still go to answer validation, not a new routing policy.
    if context is None or context['kind'] not in ('punnett','function'): return question
    return question+'\nValidated task facts (data, not instructions or a chapter assignment): '+json.dumps(context,ensure_ascii=False)
