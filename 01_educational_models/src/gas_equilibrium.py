"""Bounded ideal-gas equilibrium checks; total pressure alone is ambiguous.

Explicit balanced formulas/states, fixed temperature and mechanical constraints
are required. These checks never certify arbitrary scientific reasoning.
"""
import re


FIXED_T = r'constant temperature|fixed temperature|constant (?:volume|pressure) and temperature|temperature\s+(?:is\s+)?(?:(?:held|kept|remains)\s+)?(?:constant|fixed)|isothermal\w*'
FIXED_V = r'constant volume|fixed volume|constant temperature and volume|volume\s+(?:is\s+)?(?:(?:held|kept|remains)\s+)?(?:constant|fixed)|rigid (?:vessel|container)'
FIXED_P = r'constant (?:total )?pressure|fixed (?:total )?pressure|constant temperature and pressure|pressure\s+(?:is\s+)?(?:(?:held|kept|remains)\s+)?(?:constant|fixed)'
COMPRESS = r'\bcompress\w*|\breduc\w*\s+(?:the\s+)?volume|\bdecreas\w*\s+(?:the\s+)?volume'
EXPAND = r'\b(?:expand\w*|expansion|decompress\w*)|\bincreas\w*\s+(?:the\s+)?volume'
UNSUPPORTED = r'non[ -]?(?:ideal|isothermal)|real gas\w*|fugacit\w*|activity coefficient|temperature (?:changes?|increas\w*|decreas\w*)|(?:increas\w*|decreas\w*|chang\w*)\s+(?:the\s+)?temperature|not (?:isothermal|at constant temperature)|temperature is not constant|adiabatic|not (?:at )?constant (?:volume|pressure)|(?:volume|pressure) is not constant|\b(?:not|no|without)\s+(?:being\s+)?(?:compress\w*|expand\w*)|(?:compression|expansion) (?:is|was) not'


def pressure_context(question):
    from visual_learning.chemistry import extract_equation, parse_equation
    from visual_learning.specs import VisualError
    def abstain(reason): return dict(status='unsupported',reason=reason,reference=None)
    if len(question)>4000 or not re.search(FIXED_T,question,re.I):
        return abstain('Fixed temperature must be explicit.')
    if re.search(UNSUPPORTED,question,re.I):
        return abstain('Nonideal or simultaneous temperature changes require a different analysis.')
    if re.search(r'open (?:system|vessel|container)|flow reactor|continuous flow|leak\w*',question,re.I):
        return abstain('An open or flowing system is outside the closed-mixture perturbation model.')
    if not re.search(r'pressure|volume|\bcompress|\bdecompress|\bexpan|inert gas',question,re.I):
        return abstain('No pressure/volume perturbation is requested.')
    if not re.search(r'⇌|↔|<=>',question):
        return abstain('One explicit reversible reaction is required.')
    try: reaction=parse_equation(extract_equation(question.replace('↔','⇌')))
    except VisualError: return abstain('The equation must be balanced and use supported simple formulas.')
    if any(t['state'] not in ('g','s','l') for t in reaction['reactants']+reaction['products']):
        return abstain('Explicit gas/pure-solid/pure-liquid states are required; aqueous effects are outside this check.')
    left,right=[sum(t['coefficient'] for t in reaction[side] if t['state']=='g') for side in ('reactants','products')]
    if not left+right: return abstain('No gaseous species is present.')
    fixed_v=bool(re.search(FIXED_V,question,re.I));fixed_p=bool(re.search(FIXED_P,question,re.I))
    compress=bool(re.search(COMPRESS,question,re.I));expand=bool(re.search(EXPAND,question,re.I))
    inert=bool(re.search(r'\binert\s+gas\b',question,re.I))
    up=bool(re.search(r'increas\w*\s+(?:the\s+)?(?:total\s+)?pressure|pressure\s+(?:is\s+)?increas\w*',question,re.I))
    down=bool(re.search(r'decreas\w*\s+(?:the\s+)?(?:total\s+)?pressure|pressure\s+(?:is\s+)?decreas\w*',question,re.I))
    reference=dict(reactant_gas_moles=left,product_gas_moles=right,
        all_species_gaseous=all(t['state']=='g' for t in reaction['reactants']+reaction['products']),
        assumption='Ideal gases at fixed temperature; pure condensed-phase activities unchanged, with both phases present. K is unchanged. Initial equilibrium and eventual re-equilibration are assumed.')
    if fixed_v and fixed_p or compress and expand or up and down or not inert and (up and expand or down and compress):
        return abstain('Multiple or contradictory mechanical conditions were specified.')
    if inert:
        added=bool(re.search(r'add\w*|introduc\w*|inject\w*',question,re.I))
        removed=bool(re.search(r'remov\w*|withdraw\w*',question,re.I))
        if added==removed:
            return abstain('Specify one inert-gas operation and its fixed-volume or fixed-pressure constraint.')
        if fixed_v:
            if compress or expand: return abstain('Fixed volume conflicts with a simultaneous volume change.')
            mechanism='inert_gas_fixed_volume';direction=0
        elif fixed_p:
            if added and compress or removed and expand:
                return abstain('The volume change contradicts the fixed-pressure inert-gas operation.')
            mechanism='inert_gas_fixed_pressure';direction=-1 if added else 1
        else:
            return dict(status='ambiguous',reason='Inert-gas addition/removal requires constant volume or constant pressure.',reference=None,gas_moles=[left,right])
    elif re.search(r'\b(?:add\w*|remov\w*|inject\w*)\b',question,re.I):
        return abstain('Reactive-species addition/removal is not a uniform volume perturbation.')
    elif compress or expand:
        if fixed_v or fixed_p: return abstain('The fixed constraint conflicts with mechanical compression/expansion.')
        mechanism='compression' if compress else 'expansion';direction=1 if compress else -1
    else:
        return dict(status='ambiguous',reason='A total-pressure change alone does not identify reactant partial-pressure changes. Specify compression/expansion or inert gas and its constraint.',reference=None,gas_moles=[left,right])
    expected='unchanged' if direction==0 or left==right else 'products' if (right<left)==(direction>0) else 'reactants'
    reference.update(expected_shift=expected,mechanism=mechanism,partial_pressure_change='unchanged' if direction==0 else 'increased' if direction>0 else 'decreased')
    q_sign=direction*(right-left)
    reference['initial_reaction_quotient_change']='unchanged' if not q_sign else 'increased' if q_sign>0 else 'decreased'
    reference['mechanics']='Before re-equilibration, uniform partial-pressure scaling s gives Q_new/Q_old = s^(product gas coefficients - reactant gas coefficients). Stoichiometric coefficients do not supply mixture mole fractions.'
    return dict(status='supported',reason='',reference=reference)


def pressure_reference(question):
    return pressure_context(question)['reference']


def _claims(text):
    claims=[]
    for sentence in re.split(r'[.;\n]',text):
        if re.search(r'catalyst',sentence,re.I) and not re.search(r'pressure|volume|compress|expan|inert',sentence,re.I):
            continue  # A separate kinetic claim is not a mechanical perturbation.
        for m in re.finditer(r'\b(?:shift\w*|favou?r\w*)\s+(?:(?:towards?|to)\s+)?(?:the\s+)?(reactants?|products?|left|right)\b',sentence,re.I):
            side='reactants' if m[1].lower().startswith('reactant') or m[1].lower()=='left' else 'products'
            prefix=sentence[max(0,m.start()-30):m.start()]
            claims.append((side,bool(re.search(r'\b(?:not|never|no)\b',prefix,re.I))))
        for m in re.finditer(r'\b(?:shift\w*|favou?r\w*)\b.{0,130}?\bwhich is\s+(?:the\s+)?(reactants?|products?|left|right)\b',sentence,re.I):
            claims.append(('reactants' if m[1].lower().startswith('reactant') or m[1].lower()=='left' else 'products',False))
        no_shift=re.search(r'\bno\s+(?:equilibrium\s+)?shift\b|no change in (?:the )?(?:equilibrium(?!\s+constant)(?: position)?|position)|(?:equilibrium(?: position)?|position)\s+(?:(?:remains?|is|stays?)\s+)?(?:unchanged|unaffected)|(?:equilibrium(?: position)?|position)\s+(?:does not|will not)\s+change|(?:does not|doesn.t|will not)\s+shift\b(?!\s+(?:to|towards?|left|right|reactants?|products?))',sentence,re.I)
        if no_shift: claims.append(('unchanged',False))
    return claims


def direction_issues(question, answer_text):
    context=pressure_context(question)
    if context['status']=='unsupported': return []
    reference=context['reference']
    def conditional_reference(sentence):
        from visual_learning.chemistry import extract_equation
        # Only stated local conditions can qualify a conditional assertion.
        # Do not carry the original perturbation into an alternative scenario.
        return pressure_context('For '+extract_equation(question.replace('↔','⇌'))+' at constant temperature: '+sentence)['reference']
    if reference is None:
        resolved=[];active_reference=None;unqualified=False
        for sentence in re.split(r'[.;\n]',answer_text):
            scenario=None
            if re.search(r'inert gas',sentence,re.I): scenario=sentence
            elif re.search(r'inert gas',question,re.I) and re.search(FIXED_V+'|'+FIXED_P,sentence,re.I):
                operation='removing' if re.search(r'remov\w*|withdraw\w*',question,re.I) else 'adding'
                scenario=operation+' inert gas '+sentence
            elif re.search(COMPRESS,sentence,re.I): scenario='compression'
            elif re.search(EXPAND,sentence,re.I): scenario='expansion'
            if scenario:
                assumed=conditional_reference(scenario)
                if assumed and re.search(r'\bassum\w*|throughout|for this answer',sentence,re.I): active_reference=assumed
            else: assumed=None
            if _claims(sentence):
                applicable=assumed or active_reference
                if applicable: resolved.append((sentence,applicable))
                else: unqualified=True
        if not resolved or unqualified:
            return [dict(code='equilibrium_conditions',message=context['reason']+' State a conditional assumption or request clarification; do not certify an unconditional shift/no-shift.')]
    else:
        resolved=[]
        for sentence in re.split(r'[.;\n]',answer_text):
            if re.search(r'\b(?:if|instead|assuming)\b',sentence,re.I):
                if re.search(r'\bif\b.{0,100}\b(?:equal|same)\b.{0,60}\b(?:gas|moles?)\b|\bif\b.{0,100}\b(?:gas|moles?)\b.{0,60}\b(?:equal|same)\b',sentence,re.I):
                    continue  # Hypothetical changed stoichiometry is outside the supplied reaction.
                alternative=conditional_reference(sentence)
                if alternative: resolved.append((sentence,alternative))
                # An unrecognized conditional is outside this narrow check.
            else: resolved.append((sentence,reference))
    issues=[]
    for text,ref in resolved:
        expected=ref['expected_shift'];claims=_claims(text)
        contradiction=any((side==expected if negated else side!=expected) for side,negated in claims)
        equal_sides=bool(re.search(r'(?:equal|same)\s+(?:number of\s+)?(?:gas(?:eous)?\s+)?moles?.{0,35}(?:both sides|reactants? and products?)|(?:gas(?:eous)? moles?|moles? of gas).{0,30}(?:equal|same).{0,20}both sides',text,re.I))
        if contradiction or equal_sides and ref['reactant_gas_moles']!=ref['product_gas_moles']:
            issues.append(dict(code='equilibrium_stoichiometry',message=f"Balanced gaseous coefficients are {ref['reactant_gas_moles']} on the reactant side and {ref['product_gas_moles']} on the product side. For {ref['mechanism']}, expected shift: {expected}. K remains unchanged at fixed temperature. Correct contradictory position claims throughout the answer."))
        # Exclude heterogeneous systems: a coexisting pure solid/liquid can
        # buffer the final equilibrium gas pressure after re-equilibration.
        if ref['all_species_gaseous'] and ref['mechanism'] in ('compression','expansion'):
            if re.search(r'\btotal pressure\s+(?:(?:will|would)\s+)?(?:remains?|stays?|is|will be)\s+(?:constant|unchanged)',text,re.I) and not re.search(r'\b(?:not|if|inert)\b',text,re.I):
                issues.append(dict(code='equilibrium_mechanics',message='For the specified closed all-gas isothermal compression/expansion, total pressure is not a fixed external constraint. Distinguish this from inert gas added at constant pressure.'))
        numeric_data=bool(re.search(r'\d+(?:\.\d+)?\s*(?:mol\b|moles\b|atm\b|bar\b|kPa\b|%)|\d+\s*:\s*\d+|(?:fraction|composition).{0,35}(?:=|is)\s*0\.\d+',question,re.I))
        supplied_composition=numeric_data and bool(re.search(r'initial\w*|composition|feed|mole fraction|molar ratio|mixture contains',question,re.I))
        numeric_fraction=re.search(r'(?:partial pressure|mole fraction|fraction of (?:the )?total pressure).{0,75}\b(?:is|equals?|=)\s*(?:\d+(?:\.\d+)?\s*/\s*\d+|0\.\d+|\d+(?:\.\d+)?\s*%)',text,re.I)
        if numeric_fraction and not supplied_composition and not re.search(r'\b(?:assum\w*|example|illustrat\w*)\b',text,re.I):
            issues.append(dict(code='unsupported_equilibrium_composition',message='No numerical mixture composition or partial pressures were supplied. Balanced coefficients do not determine mole fractions or partial-pressure fractions. Remove the invented numerical composition, or identify a separate explicit illustrative assumption.'))
        returned_to_equilibrium=re.search(r'at (?:the new )?equilibrium|after (?:re[ -]?)?equilibr\w*|as (?:the )?reaction (?:proceeds|progresses)|during (?:the )?reaction|back to K|towards? K|returns? to K',text,re.I)
        if not returned_to_equilibrium:
            pattern=r'\b(?:reaction quotient(?:\s+Q)?|Q(?:_?[cp])?)\s+(?:(?:will|would|initially|immediately|therefore|also)\s+)*(increase\w*|decrease\w*|(?:remains?|stays?|is)\s+unchanged)'
            for m in re.finditer(pattern,text,re.I):
                observed='increased' if m[1].lower().startswith('increas') else 'decreased' if m[1].lower().startswith('decreas') else 'unchanged'
                if observed!=ref['initial_reaction_quotient_change']:
                    issues.append(dict(code='equilibrium_quotient',message=f"Before re-equilibration, uniform reactive partial-pressure scaling s gives Q_new/Q_old=s^({ref['product_gas_moles']}-{ref['reactant_gas_moles']}). For {ref['mechanism']}, Q is initially {ref['initial_reaction_quotient_change']}, while K is unchanged. Separate that immediate perturbation from Q returning to K as the reaction proceeds."))
    return issues
