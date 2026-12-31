"""Deterministic registries for the visual types actually implemented locally."""
import re
from .interaction_types import VisualElement,VisualInteractionContext,context_key,normalize
from .specs import validate_spec

WORDS=('zero','one','two','three','four','five','six','seven','eight','nine','ten','eleven','twelve','thirteen','fourteen','fifteen','sixteen','seventeen','eighteen','nineteen')


def numbered(label,index):
    word=WORDS[index] if 0<=index<20 else ('twenty','thirty','forty','fifty','sixty','seventy','eighty','ninety')[index//10-2]+(' '+WORDS[index%10] if index%10 else '') if 20<=index<100 else 'one hundred' if index==100 else str(index)
    return tuple(dict.fromkeys((f'{label} {index}',f'{label} {word}')))


def build_context(spec,frame=0):
    validate_spec(spec)
    from .rendering import frame_count
    if type(frame) is not int or not 0<=frame<frame_count(spec):raise ValueError('Invalid interaction frame.')
    d=spec.data;k=spec.kind;elements=[];views=[];revision=''
    subject={'linear_search':'Computer Science','photosynthesis':'Biology','free_body':'Physics','function':'Mathematics','circuit':'Physics','ohm':'Physics','motion':'Physics','ray_optics':'Physics',
        'reaction_energy':'Chemistry','stoichiometry':'Chemistry','chemical_equation':'Chemistry','periodic_trend':'Chemistry','molecule':'Chemistry','organic_reaction':'Chemistry',
        'anatomy':'Biology','punnett':'Biology','information_flow':'Biology','sorting':'Computer Science','binary_search':'Computer Science','flowchart':'Computer Science'}[k]
    def view(key,title):views.append((key,title))
    def add(key,name,aliases=(),targets=None,description='',v='main',operations=('highlight','remove','explain','zoom')):
        elements.append(VisualElement(v+':'+key,name,tuple(dict.fromkeys(normalize(a) for a in aliases)),subject,k,v,tuple(targets or (key,)),description,operations))
    def axes(x='x',y='y'):
        add('x_axis',x+' axis',('x axis','horizontal axis',x+' axis'),description='The horizontal axis: '+x+'.')
        add('y_axis',y+' axis',('y axis','vertical axis',y+' axis'),description='The vertical axis: '+y+'.')
    if k=='ray_optics':
        from .ray_optics import interactive_elements
        view('main',spec.title)
        for key,name,aliases,targets,description in interactive_elements(d):add(key,name,aliases,targets,description)
    elif k=='anatomy':
        from .anatomy import CATALOG,parts_for
        from .anatomy_commands import ALIASES
        from .detailed_anatomy import cache_revision
        revision=cache_revision()
        for diagram in d['diagrams']:
            view(diagram,CATALOG[diagram]['title'])
            from .anatomy_atlas import visible_parts
            for index,p in enumerate(parts_for(diagram)):
                if p not in visible_parts(diagram,d.get('detail','advanced')):continue
                target=p.get('id') or f'anatomy_{diagram}_{index}'
                add(str(index),p['label'],(*ALIASES.get(p['label'],()),*p.get('aliases',())),(target,),p['function'],diagram)
    elif k in ('molecule','organic_reaction'):
        from .organic import molecule,molecule_facts,reaction_facts,MOLECULES,toolkit
        facts=reaction_facts(d['reaction']) if k=='organic_reaction' else None
        keys=facts['reactants']+facts['products'] if facts else d['molecules']
        if facts:
            view('main','Reaction overview')
            add('reactants','Reactants',('reactant','reactant molecules'),tuple('mol_'+str(i) for i in range(len(facts['reactants']))),'The supplied reactant molecules.')
            add('products','Products',('product','product molecules'),tuple('mol_'+str(i) for i in range(len(facts['reactants']),len(keys))),'The validated product molecules; no yield is predicted.')
            add('reaction_arrow','Reaction arrow',('arrow',),'reaction_arrow'.split(),'Separates reactants and products; the selected template determines reversibility.')
            add('conditions','Reaction conditions',('conditions','condition label'),description=facts['conditions'])
            if 'catalyst' in facts['conditions'].lower():
                add('catalyst','Catalyst condition',('catalyst',),('conditions',),'The catalyst is named in the condition label, not drawn as a separate molecule. '+facts['conditions'])
        for index,key in enumerate(keys):
            v='molecule_'+str(index);prefix='mol_'+str(index)
            role=('Reactant' if index<len(facts['reactants']) else 'Product')+': ' if facts else ''
            title=role+MOLECULES[key][0];view(v,title)
            add('molecule',MOLECULES[key][0],MOLECULES[key][3],(prefix,),MOLECULES[key][2]+'; curated SMILES validated by RDKit.',v)
            mol=toolkit().AddHs(molecule(key));mf=molecule_facts(key)
            atom_target=lambda i:prefix+'_atom_'+str(i)
            for atom in mol.GetAtoms():
                i=atom.GetIdx();name={1:'Hydrogen',6:'Carbon',8:'Oxygen'}[atom.GetAtomicNum()]
                add('atom_'+str(i),f'{name} atom {i+1}',(name+' atom',name,*(numbered('atom',i+1)),*(numbered(name.lower()+' atom',i+1))),
                    (atom_target(i),),f'{name}; atom ID {i+1} in this validated structure.',v)
            for bond in mol.GetBonds():
                i=bond.GetIdx();order='aromatic' if bond.GetIsAromatic() else {1.0:'single',2.0:'double',3.0:'triple'}[bond.GetBondTypeAsDouble()]
                add('bond_'+str(i),f'{order.capitalize()} bond {i+1}',(order+' bond',*numbered('bond',i+1)),(prefix+'_bond_'+str(i),),
                    f'{order.capitalize()} bond between atom IDs {bond.GetBeginAtomIdx()+1} and {bond.GetEndAtomIdx()+1}.',v)
            def group(key,name,atoms,aliases=()):
                chosen=set(atoms)
                bonds=[b.GetIdx() for b in mol.GetBonds() if b.GetBeginAtomIdx() in chosen and b.GetEndAtomIdx() in chosen]
                add('group_'+key,name,aliases,tuple(atom_target(i) for i in sorted(chosen))+tuple(prefix+'_bond_'+str(i) for i in bonds),
                    'Validated substructure in '+MOLECULES[key0][0]+'.',v)
            key0=key
            for group_name,indices in mf['groups'].items():
                atoms=set(indices)
                atoms.update(a.GetIdx() for i in indices for a in mol.GetAtomWithIdx(i).GetNeighbors() if a.GetAtomicNum()==1)
                name='Hydroxyl (alcohol) group' if group_name=='alcohol' else group_name.capitalize()+' group'
                aliases=('hydroxyl group','alcohol group','alcohol') if group_name=='alcohol' else (group_name,group_name+' group','carboxyl group') if group_name=='carboxylic acid' else (group_name,group_name+' group')
                group(group_name,name,atoms,aliases)
            if key=='benzene':
                group('ring','Benzene ring',next(iter(mol.GetRingInfo().AtomRings())),('ring','aromatic ring'))
    else:
        view('main',spec.title)
        if k=='function':
            from .maths import function_data,parse_expression,X
            import sympy as sp
            f=function_data(spec);axes()
            if not d['domain'][0]<=0<=d['domain'][1]:elements[:]=[e for e in elements if e.id!='main:y_axis']
            for i,(name,_) in enumerate(f['curves']):
                expression=parse_expression(d['expressions'][i]) if i<len(d['expressions']) else None
                quadratic=expression is not None and expression.is_polynomial(X) and sp.degree(expression,X)==2
                curve_alias='parabola' if quadratic else next((label+' curve' for token,label in [('sin(','sine'),('cos(','cosine'),('tan(','tangent')] if name.startswith(token)),'function curve')
                add('curve_'+str(i),'Curve '+str(i+1),(name,*numbered('curve',i+1),curve_alias),description='The plotted function '+name+'.')
            for feature,label in [('roots','Root'),('vertices','Vertex'),('intersections','Intersection'),('y_intercepts','Y intercept')]:
                targets=[]
                for i,point in enumerate(f[feature]):
                    target=feature+'_'+str(i);targets.append(target)
                    add(target,label+' '+str(i+1),(label.lower(),*numbered(label.lower(),i+1)),description='Plotted point: '+str(tuple(point[-2:]))+'.')
                if targets:add(feature,feature.replace('_',' ').capitalize(),(feature,'x intercepts') if feature=='roots' else (feature.replace('_',' '),),targets,'All displayed '+feature.replace('_',' ')+'.')
            if d['domain'][0]<=0<=d['domain'][1]:add('origin','Origin',('coordinate origin',),description='The coordinate point (0, 0).')
            if f['tangent']:
                add('tangent','Tangent line',('tangent',),description='Slope '+str(f['tangent']['slope'])+' at the supplied x coordinate.')
                add('tangent_point','Tangent point',('point of tangency',),description=str((f['tangent']['x'],f['tangent']['y'])))
        elif k=='circuit':
            if d['topology']=='parallel':
                add('node_a','Node A',('upper node','top node'),description='The upper common connection in this parallel diagram.')
                add('node_b','Node B',('lower node','bottom node'),description='The lower common connection in this parallel diagram.')
            for i,resistance in enumerate(d['resistors']):
                add('resistor_'+str(i),'Resistor R'+str(i+1),(f'r{i+1}',*numbered('r',i+1),*numbered('resistor',i+1),*numbered('resistor r',i+1),'resistor'),description=f'R{i+1} = {resistance:g} ohm.')
                if d['topology']=='parallel':add('branch_'+str(i),'Parallel branch '+str(i+1),('parallel branch','branch',*numbered('branch',i+1)),('resistor_'+str(i),'wire_top_'+str(i),'wire_bottom_'+str(i)),f'Parallel branch containing R{i+1}.')
            if d['voltage'] is not None:add('source','DC voltage source',('battery','source','power supply','voltage source'),description=f"Specified ideal DC source: {d['voltage']:g} V. The symbol is a voltage source, not a battery-cell drawing.")
            else:add('source','Unspecified source terminals',('terminals','source terminals'),description='No supply voltage or battery has been specified.')
        elif k in ('ohm','motion'):
            x='Voltage' if k=='ohm' and d['current_on_y'] else 'Current' if k=='ohm' else 'Time'
            y='Current' if k=='ohm' and d['current_on_y'] else 'Voltage' if k=='ohm' else d['quantity'].capitalize()
            axes(x,y);add('curve','Plotted relation',('curve','line','motion graph','ohms law plot'),description=spec.caption)
            if k=='motion':
                if len(d['times'])>16:
                    for start in range(0,len(d['times']),16):view('samples_'+str(start//16),f'Samples {start+1}–{min(start+16,len(d["times"]))}')
                for i,(t,value) in enumerate(zip(d['times'],d['values'])):add('sample_'+str(i),'Sample '+str(i+1),numbered('point',i+1),description=f't={t:g} s; {d["quantity"]}={value:g}.',v='samples_'+str(i//16) if len(d['times'])>16 else 'main')
        elif k=='reaction_energy':
            axes('Reaction coordinate','Potential energy')
            for key,name,aliases in [('reactants','Reactant energy',('reactants','reactant')),('products','Product energy',('products','product')),('transition','Transition state',('transition','energy peak'))]:
                add('energy_'+key,name,aliases,description=f'{d[key]:g} kJ/mol; supplied energy level.')
            add('profile','Energy profile',('reaction profile','energy curve'),('profile_left','profile_right'),description='Schematic curve through the three supplied energies, not a predicted reaction mechanism.')
        elif k in ('stoichiometry','chemical_equation'):
            from .chemistry import parse_equation
            terms=parse_equation(d['equation']);ordered=terms['reactants']+terms['products'];cut=len(terms['reactants'])
            for i,term in enumerate(ordered):
                role='Reactant' if i<cut else 'Product';number=i+1 if i<cut else i-cut+1
                add('species_'+str(i),role+' '+str(number)+': '+term['formula'],(term['formula'],*numbered(role.lower(),number)),description=f"{role}: {term['formula']}, coefficient {term['coefficient']}. Coefficients are ratios, not measured amounts.")
            add('reactants','Reactants',('reactant species',),tuple('species_'+str(i) for i in range(cut)),'The supplied reactant species.')
            add('products','Products',('product species',),tuple('species_'+str(i) for i in range(cut,len(ordered))),'The supplied product species.')
            if k=='stoichiometry':axes('Species','Coefficient')
            else:add('reaction_arrow','Reaction arrow',('arrow',),description='The supplied reaction representation; not proof of feasibility.')
        elif k=='periodic_trend':
            from .chemistry import ELECTRONEGATIVITY
            names=dict(Li='Lithium',Be='Beryllium',B='Boron',C='Carbon',N='Nitrogen',O='Oxygen',F='Fluorine',Na='Sodium',Mg='Magnesium',Al='Aluminium',Si='Silicon',P='Phosphorus',S='Sulfur',Cl='Chlorine')
            axes('Element','Electronegativity');add('curve','Trend line',('curve','line'),description=spec.caption)
            for i,(element,z,value) in enumerate(ELECTRONEGATIVITY[d['period']]):add('element_'+str(i),names[element],(element,names[element]+' point'),description=f'{element}: Z={z}; Pauling electronegativity {value:g}.')
        elif k=='punnett':
            from .biology import cross_data
            f=cross_data(d['parents']);views=[]
            view('square','Punnett square');view('genotypes','Genotype probabilities');view('phenotypes','Phenotype probabilities')
            for i,cell in enumerate(f['cells']):
                row,col=divmod(i,2)
                add('cell_'+str(i),f'Offspring row {row+1} column {col+1}: {cell}',(f'row {WORDS[row+1]} column {WORDS[col+1]}',('top' if row==0 else 'bottom')+' '+('left' if col==0 else 'right')+' cell',cell),('punnett_cell_'+str(i),),f'Genotype {cell}; this cell has probability one quarter.','square')
            for i,(label,p) in enumerate(zip(f['labels'],f['genotypes'])):
                term=('Dominant homozygous','Heterozygous','Recessive homozygous')[i]
                add('genotype_'+str(i),term+' genotype: '+label,(label,term,term+' genotype',*numbered('genotype bar',i+1)),('genotype_'+str(i),),f'Expected genotype probability {p:.0%}.','genotypes')
            for prefix,v in [('genotype','genotypes'),('phenotype','phenotypes')]:
                add(prefix+'_x_axis',prefix.capitalize()+' axis',('x axis','horizontal axis'),description='The displayed '+prefix+' classes.',v=v)
                add(prefix+'_y_axis','Probability axis',('y axis','vertical axis','probability axis'),description='Expected probabilities under the stated inheritance assumptions.',v=v)
            for i,(name,p) in enumerate(zip(('Dominant','Recessive'),f['phenotypes'])):add('phenotype_'+str(i),name+' phenotype',(name.lower(),name.lower()+' offspring'),('phenotype_'+str(i),),f'Expected probability {p:.0%}, under complete dominance.','phenotypes')
        elif k=='information_flow':
            for target,name,aliases,desc in [('dna','DNA',('deoxyribonucleic acid',),'DNA stores genetic information.'),('rna','RNA',('ribonucleic acid',),'RNA is the transcription product.'),('protein','Polypeptide',('protein',),'Translation produces a polypeptide.'),('transcription','Transcription',(),'DNA-to-RNA transcription.'),('translation','Translation',(),'RNA-to-polypeptide translation.'),('replication','Replication',(),'DNA-to-DNA replication.')]:add('flow_'+target,name,aliases,description=desc)
        elif k in ('photosynthesis','free_body'):
            labels=([('light','Sunlight','Light supplies energy.'),('co2','Carbon dioxide','Carbon dioxide enters the leaf.'),('water','Water','Water is supplied to the plant.'),('chloroplast','Chloroplast','Photosynthesis occurs in chloroplasts.'),('sugar','Sugars','Carbon fixation contributes to sugar production.'),('oxygen','Oxygen','Oxygen is released from water during the light reactions.'),('light_arrow','Light input','Light supplies energy.'),('co2_arrow','Carbon dioxide input','Carbon dioxide enters the leaf.'),('water_arrow','Water input','Water is supplied to the plant.'),('sugar_arrow','Sugar output','Sugars are produced.'),('oxygen_arrow','Oxygen output','Oxygen is released.')]
                if k=='photosynthesis' else [('box','Box','The object being studied.'),('surface','Surface','The contact surface.'),('normal','Normal force','The surface pushes perpendicular to the surface.'),('weight','Weight','Gravity acts downward.'),('push','Applied force','The horizontal push.'),('friction','Friction','Friction opposes motion or its tendency.')])
            for key,name,desc in labels:add(key,name,(key.replace('_',' '),),description=desc)
        elif k=='linear_search':
            from .teaching_diagrams import linear_states
            state=linear_states(d['values'],d['target'])[frame]
            for i,value in enumerate(d['values']):
                add('item_'+str(i),f'Index {i}: value {value:g}',(*numbered('index',i),*numbered('bar',i)),description=f'Position {i}, value {value:g}.')
            if state['index'] is not None:
                add('current','Current comparison',('current element','current index'),('item_'+str(state['index']),),f"Comparing index {state['index']} with target {d['target']:g}.")
        elif k in ('sorting','binary_search'):
            from .algorithms import sort_states,search_states
            values=sort_states(d['values'],d['algorithm'],d['descending'])[frame] if k=='sorting' else d['values']
            axes('Array index','Value')
            for i,value in enumerate(values):add('item_'+str(i),f'Index {i}: value {value:g}',(*numbered('index',i),*numbered('bar',i),f'value {value:g}'),description=f'Zero-based array position {i}; current value {value:g}.')
            minimum=[i for i,v in enumerate(values) if v==min(values)]
            for i in minimum:add('minimum_'+str(i),'Smallest element at index '+str(i),('smallest element','minimum element'),('item_'+str(i),),'A smallest value in the current frame. Duplicate minima require a specific index.')
            if k=='binary_search':
                state=search_states(d['values'],d['target'])[frame]
                for role,key in [('Middle element','mid'),('Lower bound','lo'),('Upper bound','hi')]:
                    i=state[key]
                    if i is not None and state['lo']<=i<=state['hi'] and 0<=i<len(values):add('search_'+key,role,(role.lower(),),('item_'+str(i),),f'Current {key} index: {i}.')
        elif k=='flowchart':
            nodes=[('start','Start node',('start',),'Algorithm entry.')]
            if d['algorithm']=='binary_search':nodes += [('init','Initialisation',('initialization',),'Initial lower and upper bounds.'),('range','Range decision',('decision node','range test'),'Checks whether the interval is nonempty.'),('mid','Middle index calculation',('middle index',),'Computes the current midpoint.'),('match','Match decision',('decision node','match test'),'Checks whether the middle value equals the target.'),('update','Bounds update',('update node',),'Changes the search bounds.'),('found','Found end node',('end node','found node'),'Returns the matching index.'),('not_found','Not-found end node',('end node','not found node'),'Reports an empty search interval.')]
            else:nodes += [('decision','Decision node',('decision','loop condition'),'Checks whether another full pass is needed.'),('action','Comparison node',('comparison','action node'),'Performs this algorithm’s comparison and swap step.'),('record','Record node',('record pass',),'Records the full-pass array.'),('increment','Increment node',('increment',),'Advances the pass index.'),('stop','End node',('end','stop node','stop'),'Algorithm termination.')]
            for key,name,aliases,desc in nodes:add('node_'+key,name,aliases,description=desc)
    ids=[e.id for e in elements]
    if len(ids)!=len(set(ids)) or any(not e.targets for e in elements):raise ValueError('Invalid renderer element registry.')
    context=VisualInteractionContext(context_key(spec,frame,revision),k,frame,tuple(views),tuple(elements))
    from .anatomy_atlas import add_navigation
    return add_navigation(context,spec)
