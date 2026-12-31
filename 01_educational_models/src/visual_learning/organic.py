"""Curated SMILES and reaction identities; never accept model-generated structures."""
from collections import Counter
import re
from .specs import VisualError,VisualSpec

# Neutral, bounded teaching catalogue. Formulas are independently checked by RDKit.
MOLECULES={
 'methane':('Methane','C','CH4',('methane','CH4')),
 'ethane':('Ethane','CC','C2H6',('ethane','C2H6')),
 'ethene':('Ethene','C=C','C2H4',('ethene','ethylene','C2H4')),
 'ethyne':('Ethyne','C#C','C2H2',('ethyne','acetylene','C2H2')),
 'ethanol':('Ethanol','CCO','C2H6O',('ethanol','ethyl alcohol','C2H5OH','CH3CH2OH')),
 'ethanoic_acid':('Ethanoic acid','CC(=O)O','C2H4O2',('ethanoic acid','acetic acid','CH3COOH')),
 'benzene':('Benzene','c1ccccc1','C6H6',('benzene','C6H6')),
 'propanone':('Propanone','CC(=O)C','C3H6O',('propanone','acetone','CH3COCH3')),
 'ethanal':('Ethanal','CC=O','C2H4O',('ethanal','acetaldehyde','CH3CHO')),
 'ethyl_ethanoate':('Ethyl ethanoate','CCOC(C)=O','C4H8O2',('ethyl ethanoate','ethyl acetate')),
 'water':('Water','O','H2O',('water','H2O')),
 'hydrogen':('Hydrogen','[H][H]','H2',('hydrogen','H2'))}
PUBLIC=tuple(k for k in MOLECULES if k not in ('water','hydrogen','ethyl_ethanoate'))
REACTIONS={
 'ethanol_dehydration':dict(title='Ethanol dehydration',reactants=['ethanol'],products=['ethene','water'],
    conditions='Example: concentrated H2SO4, 170 °C',reversible=False,
    source='https://www.chemguide.co.uk/organicprops/alcohols/dehydration.html'),
 'ethene_hydrogenation':dict(title='Ethene hydrogenation',reactants=['ethene','hydrogen'],products=['ethane'],
    conditions='Example: nickel catalyst, about 150 °C',reversible=False,
    source='https://www.chemguide.co.uk/organicprops/alkenes/hydrogenation.html'),
 'esterification':dict(title='Ethanoic acid + ethanol esterification',reactants=['ethanoic_acid','ethanol'],
    products=['ethyl_ethanoate','water'],conditions='Example: concentrated H2SO4 catalyst; heat',reversible=True,
    source='https://www.chemguide.co.uk/organicprops/alcohols/esterification.html')}


def toolkit():
    try:
        from rdkit import Chem
        return Chem
    except ImportError as exc:
        raise VisualError('Organic structures require RDKit. Install the project chemistry dependency and restart Streamlit.') from exc


def validated_smiles(smiles):
    if not isinstance(smiles,str) or not 1<=len(smiles)<=100 or any(c in smiles for c in '\n\r<>|'):
        raise VisualError('Use one bounded, plain SMILES representation.')
    Chem=toolkit()
    from rdkit import rdBase
    with rdBase.BlockLogs(): mol=Chem.MolFromSmiles(smiles)
    if mol is None: raise VisualError('Invalid SMILES or chemically invalid valence.')
    if (mol.GetNumAtoms()>32 or len(Chem.GetMolFrags(mol))!=1
            or any(a.GetAtomicNum() not in (1,6,8) or a.GetFormalCharge()!=0 or a.GetNumRadicalElectrons() for a in mol.GetAtoms())):
        raise VisualError('Only small neutral closed-shell C/H/O molecules are supported.')
    return mol


def molecule(key):
    if key not in MOLECULES: raise VisualError('This molecule is outside the curated structure catalogue.')
    mol=validated_smiles(MOLECULES[key][1])
    from rdkit.Chem.rdMolDescriptors import CalcMolFormula
    if CalcMolFormula(mol)!=MOLECULES[key][2]: raise VisualError('Curated molecule failed its formula check.')
    return mol


def molecule_facts(key):
    Chem=toolkit();mol=molecule(key)
    patterns={'alcohol':('[OX2H][CX4]',(0,)),
        'carboxylic acid':('[CX3](=O)[OX2H1]',(0,1,2)),
        'aldehyde':('[CX3H1](=O)[#6]',(0,1)),
        'ketone':('[#6][CX3](=O)[#6]',(1,2)),
        'ester':('[CX3](=O)[OX2][#6]',(0,1,2))}
    groups={}
    for name,(smarts,positions) in patterns.items():
        atoms=sorted({match[i] for match in mol.GetSubstructMatches(Chem.MolFromSmarts(smarts)) for i in positions})
        if atoms: groups[name]=atoms
    return dict(name=MOLECULES[key][0],formula=MOLECULES[key][2],smiles=Chem.MolToSmiles(mol),
        atoms=[dict(label=a.GetSymbol()+str(a.GetIdx()+1),hydrogens=a.GetTotalNumHs(includeNeighbors=True)) for a in mol.GetAtoms()],
        groups=groups,bonds=[dict(a=b.GetBeginAtomIdx(),b=b.GetEndAtomIdx(),order=b.GetBondTypeAsDouble(),aromatic=b.GetIsAromatic()) for b in mol.GetBonds()])


def reaction_facts(key):
    if key not in REACTIONS: raise VisualError('Unsupported organic reaction template.')
    r=REACTIONS[key];counts=[]
    for side in ('reactants','products'):
        count=Counter()
        for name in r[side]:
            m=toolkit().AddHs(molecule(name))
            count.update(a.GetSymbol() for a in m.GetAtoms())
        counts.append(count)
    if counts[0]!=counts[1]: raise VisualError('Reaction template does not conserve atoms.')
    return dict(r,atoms=dict(counts[0]),equation=' + '.join(MOLECULES[k][2] for k in r['reactants'])+
                (' ⇌ ' if r['reversible'] else ' → ')+' + '.join(MOLECULES[k][2] for k in r['products']))


def mentioned(question):
    q=question.translate(str.maketrans('₀₁₂₃₄₅₆₇₈₉','0123456789'))
    found=[]
    for key in PUBLIC:
        if any(re.search(r'(?<!\w)'+re.escape(alias)+r'(?!\w)',q,re.I) for alias in MOLECULES[key][3]): found.append(key)
    return found


def build_organic(question):
    keys=mentioned(question);q=question.lower()
    reaction=None
    if re.search(r'esterif|\breaction\b|\breact\b|\breacts\b',q) and set(keys)=={'ethanol','ethanoic_acid'}: reaction='esterification'
    elif re.search(r'dehydrat',q) and 'ethanol' in keys and set(keys)<={'ethanol','ethene'}: reaction='ethanol_dehydration'
    elif re.search(r'hydrogenat',q) and 'ethene' in keys and set(keys)<={'ethene','ethane'}: reaction='ethene_hydrogenation'
    if reaction:
        target=re.search(r'\b(?:to|into|producing|yielding)\s+([a-z][a-z0-9]*)',q)
        allowed_targets={alias.lower().split()[0] for key in REACTIONS[reaction]['products'] for alias in MOLECULES[key][3]}
        if target and target[1] not in allowed_targets: raise VisualError('The requested product is outside the validated reaction template.')
        if re.search(r'NaOH|HCl|Al2O3|\bUV\b|peroxide|platinum|palladium|\bPt\b|\bPd\b|room temperature|without (?:a )?catalyst|\bcold\b',question,re.I):
            raise VisualError('The supplied conditions are outside this fixed example template; no conditions have been substituted.')
        temperatures=re.findall(r'(-?\d+)\s*(?:°\s*C|degrees?\s*C)',question,re.I)
        if re.search(r'\d\s*(?:°\s*[FK]|degrees?\s*[FK]|K\b)',question,re.I):
            raise VisualError('This template accepts its listed Celsius example only; supplied alternative temperature units are not silently replaced.')
        expected={'ethanol_dehydration':'170','ethene_hydrogenation':'150','esterification':None}[reaction]
        if temperatures and any(t!=expected for t in temperatures): raise VisualError('The supplied temperature differs from the supported example conditions.')
        supplied=re.search(r'\b(?:with|using|in the presence of)\s+(.+)',q)
        if supplied:
            tail=supplied[1]
            accepted=([alias for k in REACTIONS[reaction]['reactants']+REACTIONS[reaction]['products'] for alias in MOLECULES[k][3]]+
                (['nickel','Ni'] if reaction=='ethene_hydrogenation' else ['H2SO4','sulfuric acid','sulphuric acid']))
            for term in sorted(accepted,key=len,reverse=True):tail=re.sub(r'(?<!\w)'+re.escape(term)+r'(?!\w)',' ',tail,flags=re.I)
            tail=re.sub(r'\d+\s*(?:°\s*C|degrees?\s*C)',' ',tail,flags=re.I)
            tail=re.sub(r'\b(?:concentrated|catalyst|and|at|heat|heated|heating|about|a|an|the|to|produce)\b',' ',tail)
            if re.search(r'[a-z0-9]',tail): raise VisualError('Supplied reagents or conditions are outside the fixed validated template.')
        facts=reaction_facts(reaction)
        return VisualSpec.create('organic_reaction',facts['title'],'Validated reactant/product structures and atom conservation. Conditions are a sourced example, not an experimental prediction.',
            dict(reaction=reaction),assumptions=(('Overall reaction only; not a mechanism, laboratory procedure or prediction of yield.',) +
                (('Esterification is reversible.',) if facts['reversible'] else ())),sources=(facts['source'],))
    if re.search(r'\breaction\b|hydrogenat|dehydrat|esterif|combust|oxidation|mechanism',q):
        raise VisualError('Only ethanol dehydration, ethene hydrogenation and ethanoic acid/ethanol esterification diagrams are supported. State one of these transformations.')
    smiles=re.search(r'\bSMILES\s*[:=]\s*(\S+)',question,re.I)
    if smiles:
        Chem=toolkit();target=Chem.MolToSmiles(validated_smiles(smiles[1]))
        matches=[k for k in PUBLIC if Chem.MolToSmiles(molecule(k))==target]
        if not matches: raise VisualError('Valid SMILES, but this molecule is outside the supported catalogue.')
        if keys and set(keys)!=set(matches): raise VisualError('The supplied molecule name and SMILES disagree.')
        keys=matches
    if not keys or len(keys)>4: raise VisualError('Name up to four supported molecules, e.g. methane, ethanol, benzene or propanone. Unrecognized structures are not invented.')
    # Names mentioned alongside an unknown compound must not be silently dropped.
    residual=q
    for key in PUBLIC:
        for alias in sorted(MOLECULES[key][3],key=len,reverse=True):
            residual=re.sub(r'(?<!\w)'+re.escape(alias.lower())+r'(?!\w)','@',residual)
    if re.search(r'(?:\b(?:and|or)\s+|,\s*)(?!(?:highlight|identify|show|label|mark|explain|describe|discuss|its|their|the functional)\b)(?:the\s+|a\s+|an\s+)?[a-z]',residual):
        raise VisualError('One requested molecule is outside the supported catalogue. Request supported molecules separately.')
    for k in keys: molecule_facts(k)
    return VisualSpec.create('molecule','Validated organic molecular structures',
        'Fixed SMILES, RDKit valence/formula checks and explicit hydrogens. Highlighted atoms identify supported functional groups.',
        dict(molecules=keys),assumptions=('A 2D connectivity diagram; bond angles are schematic, not a 3D geometry or molecular-orbital model.',))
