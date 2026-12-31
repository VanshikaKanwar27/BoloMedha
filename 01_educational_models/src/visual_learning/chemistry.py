"""Balanced formula counts, supplied energy levels and a sourced static table."""
from collections import Counter
import re
from .specs import VisualError, VisualSpec
from .maths import NUM

# PubChem PUG REST periodic table, Electronegativity column; inspected 2026-10-27.
# Values are dimensionless Pauling electronegativities; no value for Ne or Ar.
PERIODIC_SOURCE='https://pubchem.ncbi.nlm.nih.gov/rest/pug/periodictable/JSON'
ELEMENTS=set('H He Li Be B C N O F Ne Na Mg Al Si P S Cl Ar K Ca Sc Ti V Cr Mn Fe Co Ni Cu Zn Ga Ge As Se Br Kr Rb Sr Y Zr Nb Mo Tc Ru Rh Pd Ag Cd In Sn Sb Te I Xe Cs Ba La Ce Pr Nd Pm Sm Eu Gd Tb Dy Ho Er Tm Yb Lu Hf Ta W Re Os Ir Pt Au Hg Tl Pb Bi Po At Rn Fr Ra Ac Th Pa U Np Pu Am Cm Bk Cf Es Fm Md No Lr Rf Db Sg Bh Hs Mt Ds Rg Cn Nh Fl Mc Lv Ts Og'.split())
ELECTRONEGATIVITY={2:[('Li',3,.98),('Be',4,1.57),('B',5,2.04),('C',6,2.55),('N',7,3.04),('O',8,3.44),('F',9,3.98)],
                 3:[('Na',11,.93),('Mg',12,1.31),('Al',13,1.61),('Si',14,1.90),('P',15,2.19),('S',16,2.58),('Cl',17,3.16)]}


def parse_equation(equation):
    if not isinstance(equation,str) or len(equation)>240: raise VisualError('Equation is too large.')
    equation=equation.translate(str.maketrans('₀₁₂₃₄₅₆₇₈₉','0123456789'))
    parts=re.split(r'\s*(?:->|→|⇌|<=>)\s*',equation.strip())
    if len(parts)!=2: raise VisualError('Supply one chemical equation with an arrow.')
    sides=[]; balances=[]
    for text in parts:
        terms=[]; atoms=Counter()
        for item in re.split(r'\s*\+\s*',text):
            m=re.fullmatch(r'([1-9]\d*)?\s*((?:[A-Z][a-z]?\d*)+)(?:\s*\((g|s|l|aq)\))?',item.strip())
            if not m: raise VisualError('Only simple formulas, integer coefficients and optional physical states are supported; charges/complex groups are not parsed.')
            coefficient=int(m[1] or 1)
            if coefficient>50: raise VisualError('Stoichiometric coefficient is too large.')
            for element,n in re.findall(r'([A-Z][a-z]?)(\d*)',m[2]):
                if element not in ELEMENTS: raise VisualError('Unknown element symbol in the equation.')
                count=int(n or 1)
                if not 1<=count<=100: raise VisualError('Invalid atom count.')
                atoms[element]+=coefficient*count
            terms.append(dict(formula=m[2],coefficient=coefficient,state=m[3]))
        if not 1<=len(terms)<=6: raise VisualError('Use up to six species on each side.')
        sides.append(terms); balances.append(atoms)
    if balances[0]!=balances[1]: raise VisualError('The supplied equation is not balanced by element counts; no balancing or missing species are invented.')
    return dict(reactants=sides[0],products=sides[1],atoms=dict(balances[0]))


def extract_equation(question):
    question=question.translate(str.maketrans('₀₁₂₃₄₅₆₇₈₉','0123456789'))
    species=r'(?:[1-9]\d*\s*)?(?:[A-Z][a-z]?\d*)+(?:\s*\((?:g|s|l|aq)\))?'
    side=species+r'(?:\s*\+\s*'+species+r')*'
    matches=list(re.finditer(r'(?<![\w.])'+side+r'\s*(?:->|→|⇌|<=>)\s*'+side,question))
    if len(matches)!=1: raise VisualError('Supply exactly one explicit balanced equation.')
    m=matches[0]
    if re.search(r'\+\s*$',question[:m.start()]) or re.match(r'\s*[+(]',question[m.end():]):
        raise VisualError('Part of this equation uses unsupported formula notation.')
    equation=m[0].strip(); parse_equation(equation)
    return equation


def balance_simple_equation(question):
    """Balance one explicitly supplied neutral, simple-formula equation."""
    import sympy as sp
    q=question.translate(str.maketrans('₀₁₂₃₄₅₆₇₈₉','0123456789'))
    species=r'(?:[1-9]\d*\s*)?(?:[A-Z][a-z]?\d*)+'
    side=species+r'(?:\s*\+\s*'+species+r')*'
    matches=list(re.finditer(r'(?<![\w(])'+side+r'\s*(?:->|→|⇌|<=>)\s*'+side+r'(?![\w(])',q))
    if len(matches)!=1:raise VisualError('Supply one equation with simple neutral formulas.')
    parts=re.split(r'\s*(?:->|→|⇌|<=>)\s*',matches[0].group())
    sides=[re.split(r'\s*\+\s*',part) for part in parts]
    if any(not 1<=len(side)<=6 for side in sides):raise VisualError('Use up to six species on each side.')
    formulas=[];counts=[]
    for side in sides:
        for term in side:
            formula=re.sub(r'^\d+\s*','',term.strip())
            atoms=Counter()
            for element,n in re.findall(r'([A-Z][a-z]?)(\d*)',formula):
                if element not in ELEMENTS or not 1<=int(n or 1)<=100:raise VisualError('Invalid element or atom count.')
                atoms[element]+=int(n or 1)
            formulas.append(formula);counts.append(atoms)
    elements=sorted(set().union(*(set(c) for c in counts)))
    split=len(sides[0])
    matrix=sp.Matrix([[c[e]*(1 if i<split else -1) for i,c in enumerate(counts)] for e in elements])
    basis=matrix.nullspace()
    if len(basis)!=1:raise VisualError('This equation has no unique simple coefficient ratio.')
    v=basis[0];scale=sp.ilcm(*(x.q for x in v)) if len(v)>1 else v[0].q
    values=[int(x*scale) for x in v]
    if all(x<0 for x in values):values=[-x for x in values]
    if not all(x>0 for x in values):raise VisualError('No positive coefficient ratio for these species.')
    divisor=sp.gcd_list(values);values=[int(x//divisor) for x in values]
    if max(values)>50:raise VisualError('Balanced coefficients exceed the supported limit.')
    terms=[(str(n) if n!=1 else '')+f for n,f in zip(values,formulas)]
    equation=' + '.join(terms[:split])+' -> '+' + '.join(terms[split:])
    parse_equation(equation)
    return equation

def build_chemistry(question):
    q=question.lower()
    if 'electronegativ' in q or 'periodic trend' in q:
        if re.search(r'atomic radius|ionization|electron affinity|melting|boiling',q): raise VisualError('Only electronegativity is supported, not other periodic-property plots.')
        if 'electronegativ' not in q: raise VisualError('Only sourced electronegativity trends for periods 2 and 3 are currently supported.')
        period=re.search(r'period\s*([23])\b',question,re.I)
        if len(re.findall(r'period\s*\d+',question,re.I))>1: raise VisualError('Request one period at a time.')
        if not period: raise VisualError('Specify period 2 or period 3 for the electronegativity chart.')
        return VisualSpec.create('periodic_trend','Period '+period[1]+' electronegativity',
            'Known structured Pauling values from PubChem; this is not a model-generated property estimate.',
            dict(period=int(period[1])),assumptions=('Ne/Ar are omitted because this table does not assign them Pauling electronegativity. Other properties/periods are unsupported.',),
            sources=(PERIODIC_SOURCE,))
    if re.search(r'reaction[ -]energy|energy (?:profile|diagram)',q):
        if re.search(r'molecular structure|structural formula|mole ratio|stoichiometr|periodic trend',q):
            raise VisualError('Request one chemistry visual at a time: an energy profile, structure, or stoichiometric chart.')
        energies={}
        for key,pattern in [('reactants',r'(?:reactants?|E_reactants?)'),('products',r'(?:products?|E_products?)'),
                            ('transition',r'(?:transition state|E_transition)')]:
            matches=re.findall(pattern+r'\s*(?:energy\s*)?(?:=|:|at)\s*('+NUM+r')\s*kJ/mol\b',question,re.I)
            if len(matches)!=1: raise VisualError('Give reactant, product and transition-state energies explicitly in kJ/mol, e.g. reactants=10 kJ/mol.')
            energies[key]=float(matches[0])
        return VisualSpec.create('reaction_energy','Single-step reaction energy profile',
            'A schematic curve through supplied energy levels; barrier heights and ΔH are calculated from those levels.',
            dict(energies,unit='kJ/mol'),assumptions=('One specified transition state; reaction-coordinate spacing and curve shape are schematic, not a predicted mechanism.',))
    from .organic import mentioned,build_organic
    # A recognized formula such as CH4 must not turn a balanced coefficient
    # chart into a molecular picture. Explicit equations retain their own path.
    if (mentioned(question) or re.search(r'molecular structure|structural formula|functional group|\bSMILES\b',question,re.I)) and (
            not re.search(r'->|→|⇌|<=>',question) or re.search(r'dehydrat|hydrogenat|esterif',q)):
        return build_organic(question)
    try:
        equation=extract_equation(question)
    except VisualError:
        if not re.search(r'\bbalanc\w*\b',question,re.I):raise
        equation=balance_simple_equation(question)
    if not re.search(r'stoichiometr|mole ratios?|coefficients?|bar chart',q):
        return VisualSpec.create('chemical_equation','Balanced chemical equation',
            'Element counts are conserved. The arrow is a supplied reaction representation, not a prediction of chemical feasibility or yield.',dict(equation=equation),
            assumptions=('Simple neutral formulas only. Unbalanced equations, ionic charges and grouped formulas require a separately supported parser.',))
    return VisualSpec.create('stoichiometry','Balanced reaction: coefficient comparison',
        'Bars are coefficients of the balanced equation, not measured amounts or the composition of an equilibrium mixture.',
        dict(equation=equation),assumptions=('Simple formulas and integer coefficients only; element conservation was checked. No chemical structures or bonds are inferred.',))
