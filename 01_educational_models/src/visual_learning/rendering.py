"""Local Agg/SVG rendering of validated specifications, never submitted code."""
from dataclasses import dataclass,field
from io import BytesIO
from threading import RLock
import numpy as np
from .specs import VisualSpec, VisualError, validate_spec
from .algorithms import sort_states, search_states
from .visual_geometry import register,measure

RENDER_LOCK=RLock()
BLUE='#3157cf'; ORANGE='#d47616'; GREEN='#20835a'; GREY='#9ca8bc'


@dataclass(frozen=True)
class RenderedVisual:
    png: bytes
    svg: bytes
    frames: int
    facts: dict
    regions: dict=field(default_factory=dict)
    interaction_key: str=''


def frame_count(spec):
    validate_spec(spec); d=spec.data
    if spec.kind=='sorting': return len(sort_states(d['values'],d['algorithm'],d['descending']))
    if spec.kind=='binary_search': return len(search_states(d['values'],d['target']))
    if spec.kind=='linear_search':
        from .teaching_diagrams import linear_states
        return len(linear_states(d['values'],d['target']))
    return 1


def _arrow(ax,a,b,label='',color=BLUE):
    artist=ax.annotate('',xy=b,xytext=a,arrowprops=dict(arrowstyle='->',lw=1.7,color=color))
    if label: ax.text((a[0]+b[0])/2,(a[1]+b[1])/2+.1,label,ha='center',fontsize=9)
    return artist


def _box(ax,x,y,label,width=2.3,height=.65,decision=False):
    from matplotlib.patches import FancyBboxPatch, Polygon
    patch=Polygon([(x-width/2,y),(x,y+height/2),(x+width/2,y),(x,y-height/2)],closed=True,
                  facecolor='#fff2cf',edgecolor=ORANGE) if decision else FancyBboxPatch(
                  (x-width/2,y-height/2),width,height,boxstyle='round,pad=0.04',facecolor='#eef2ff',edgecolor=BLUE)
    ax.add_patch(patch); ax.text(x,y,label,ha='center',va='center',fontsize=10)
    return patch


def _circuit(ax,d):
    from matplotlib.patches import Rectangle, Circle
    from .physics import circuit_values
    metrics=circuit_values(d); n=len(d['resistors']); width=2*n+2
    def wire(xs,ys): return ax.plot(xs,ys,color='#27354d',lw=1.8)[0]
    def source(x,y):
        if d['voltage'] is None:
            register(ax.plot([x,x],[y+.35,y-.35],'o',color=BLUE,linestyle='none')[0],'source')
            ax.text(x-.15,y,'V not\nspecified',ha='right',va='center',fontsize=9)
        else:
            register(ax.add_patch(Circle((x,y),.35,fill=False,color=BLUE,lw=1.8)),'source')
            ax.text(x,y,'+\n−',ha='center',va='center',fontsize=12)
            ax.text(x-.45,y,f"{d['voltage']:g} V DC",ha='right',va='center',fontsize=10)
    if d['topology']=='parallel':
        register(wire([0,width],[3,3]),'node_a'); register(wire([0,width],[0,0]),'node_b'); source(0,1.5)
        wire([0,0],[0,1.15]); wire([0,0],[1.85,3])
        for i,r in enumerate(d['resistors']):
            x=2*(i+1); register(wire([x,x],[0,1.12]),'wire_bottom_'+str(i)); register(wire([x,x],[1.88,3]),'wire_top_'+str(i))
            register(ax.add_patch(Rectangle((x-.18,1.12),.36,.76,fill=False,edgecolor=BLUE,lw=2)),'resistor_'+str(i))
            label=f'R{i+1} = {r:g} Ω'
            if metrics['currents'] is not None: label+=f"\nI{i+1} = {metrics['currents'][i]:.5g} A"
            ax.text(x+.3,1.5,label,fontsize=9,va='center')
            ax.plot([x,x],[0,3],'o',color=BLUE,ms=4)
        ax.text(width,3.1,'Node A',ha='right'); ax.text(width,-.3,'Node B',ha='right')
    else:
        wire([0,0],[0,1.15]); wire([0,0],[1.85,3]); wire([width,width],[0,3])
        source(0,1.5)
        cursor=0
        for i,r in enumerate(d['resistors']):
            x=2*(i+1); wire([cursor,x-.45],[3,3])
            register(ax.add_patch(Rectangle((x-.45,2.8),.9,.4,fill=False,edgecolor=BLUE,lw=2)),'resistor_'+str(i))
            label=f'R{i+1} = {r:g} Ω'
            if metrics['voltage_drops'] is not None: label+=f"\nΔV{i+1} = {metrics['voltage_drops'][i]:.5g} V"
            ax.text(x,3.35,label,ha='center',fontsize=9); cursor=x+.45
        wire([cursor,width],[3,3]); wire([0,width],[0,0])
        ax.text(width/2,-.35,'Same current through every resistor',ha='center',fontsize=10)
    summary=f"Equivalent resistance = {metrics['equivalent_resistance']:.6g} Ω"
    if metrics['total_current'] is not None: summary+=f"; supply current = {metrics['total_current']:.6g} A"
    ax.text(width/2,-.9,summary,ha='center',fontsize=11,color=BLUE)
    ax.set(xlim=(-2,width+1),ylim=(-1.4,4.3)); ax.set_aspect('equal'); ax.axis('off')
    return metrics


def render_visual(spec,frame=0,*,highlight_targets=(),anatomy_highlights=None):
    validate_spec(spec)
    frames=frame_count(spec)
    if type(frame) is not int or not 0<=frame<frames: raise VisualError('Invalid visual frame.')
    # No pyplot globals, browser, Graphviz process, TeX process or user code.
    with RENDER_LOCK:
        if spec.kind=='ray_optics':
            from .ray_optics_rendering import render
            return render(spec,highlight_targets=highlight_targets)
        if spec.kind == 'anatomy':
            from .anatomy_rendering import render
            return render(spec,highlight_by_diagram=anatomy_highlights)
        if spec.kind in ('molecule','organic_reaction'):
            from .organic_rendering import render
            return render(spec,highlight_targets=highlight_targets)
        import matplotlib
        from matplotlib.figure import Figure
        from matplotlib.backends.backend_agg import FigureCanvasAgg
        with matplotlib.rc_context({'text.usetex':False,'svg.fonttype':'path','font.size':11,'font.family':'DejaVu Sans'}):
            fig=Figure(figsize=(9,5.5),layout='constrained'); FigureCanvasAgg(fig)
            facts={}; d=spec.data; kind=spec.kind
            if kind=='punnett':
                from .biology import cross_data
                facts=cross_data(d['parents']); axes=fig.subplots(1,3,gridspec_kw={'width_ratios':[1.2,1,1]})
                square=axes[0].table(cellText=[facts['cells'][:2],facts['cells'][2:]],rowLabels=list(d['parents'][1]),colLabels=list(d['parents'][0]),bbox=[.12,.30,.86,.30],cellLoc='center')
                square.auto_set_font_size(False); square.set_fontsize(14); axes[0].axis('off'); axes[0].set_title('Punnett square')
                for i in range(4):register(square.get_celld()[(i//2+1,i%2)],'punnett_cell_'+str(i))
                for ax,labels,values,title in [(axes[1],facts['labels'],facts['genotypes'],'Genotype probability'),
                    (axes[2],['Dominant','Recessive'],facts['phenotypes'],'Phenotype probability')]:
                    bars=ax.bar(labels,values,color=BLUE); ax.set(ylim=(0,1.1),ylabel='Probability',title=title)
                    for i,bar in enumerate(bars):register(bar,('genotype_' if ax is axes[1] else 'phenotype_')+str(i))
                    prefix='genotype' if ax is axes[1] else 'phenotype'
                    register(ax.spines['bottom'],prefix+'_x_axis');register(ax.spines['left'],prefix+'_y_axis')
                    ax.bar_label(bars,labels=[f'{v:.0%}' for v in values]); ax.tick_params(axis='x',labelrotation=30)
            else:
                ax=fig.subplots()
                if kind=='function':
                    from .maths import function_data
                    data=function_data(spec)
                    for i,(label,ys) in enumerate(data['curves']):register(ax.plot(data['x'],ys,label=label,lw=2)[0],'curve_'+str(i))
                    for i,(_,x,y) in enumerate(data['roots']):register(ax.scatter(x,y,c=ORANGE,zorder=5),'roots_'+str(i)); ax.annotate(f'root {x:.4g}',(x,y),xytext=(4,9),textcoords='offset points',fontsize=9)
                    for i,(x,y) in enumerate(data['intersections']):register(ax.scatter(x,y,c=GREEN,marker='D',zorder=6),'intersections_'+str(i)); ax.annotate(f'({x:.4g}, {y:.4g})',(x,y),xytext=(4,-16),textcoords='offset points',fontsize=9)
                    for i,(_,x,y) in enumerate(data['vertices']):
                        register(ax.scatter(x,y,c='#8a3db8',marker='s',zorder=6),'vertices_'+str(i));ax.annotate(f'vertex ({x:.4g}, {y:.4g})',(x,y),xytext=(5,-18),textcoords='offset points',fontsize=9)
                    for i,(_,x,y) in enumerate(data['y_intercepts']):register(ax.scatter(x,y,c=BLUE,s=28,zorder=4),'y_intercepts_'+str(i))
                    if data['tangent']:
                        t=data['tangent']; register(ax.plot(data['x'],t['values'],'--',label=f"tangent at x={t['x']:g}; slope={t['slope']:.4g}")[0],'tangent'); register(ax.scatter(t['x'],t['y'],c=GREEN,zorder=5),'tangent_point')
                        ax.annotate(f"tangent point ({t['x']:.4g}, {t['y']:.4g})",(t['x'],t['y']),xytext=(-12,32),ha='right',textcoords='offset points',fontsize=9,arrowprops=dict(arrowstyle='-',color=GREEN,lw=.7))
                    register(ax.axhline(0,color=GREY,lw=.8),'x_axis'); register(ax.axvline(0,color=GREY,lw=.8),'y_axis')
                    if d['domain'][0]<=0<=d['domain'][1]:register(ax.scatter(0,0,c=GREY,s=12,zorder=3),'origin')
                    ax.set(xlabel='x (radians)' if data['trig'] else 'x',ylabel='y',xlim=d['domain']); ax.legend(fontsize=9); ax.grid(alpha=.2)
                    facts=dict(roots=data['roots'],vertices=data['vertices'],intersections=data['intersections'],tangent=None if data['tangent'] is None else {k:v for k,v in data['tangent'].items() if k!='values'})
                elif kind=='circuit': facts=_circuit(ax,d)
                elif kind=='ohm':
                    voltage=np.linspace(0,d['max_voltage'],101); current=voltage/d['resistance']
                    x,y=(voltage,current) if d['current_on_y'] else (current,voltage)
                    register(ax.plot(x,y,color=BLUE,lw=2)[0],'curve'); ax.set(xlabel='Voltage (V)' if d['current_on_y'] else 'Current (A)',ylabel='Current (A)' if d['current_on_y'] else 'Voltage (V)'); ax.grid(alpha=.2)
                    facts=dict(resistance=d['resistance'],max_current=float(current[-1]))
                elif kind=='motion':
                    register(ax.plot(d['times'],d['values'],'o-',color=BLUE)[0],'curve'); ax.set(xlabel='Elapsed time (s)',ylabel='Distance travelled (m)' if d['quantity']=='distance' else 'Velocity (m/s)'); ax.grid(alpha=.2)
                    for i,(x,y) in enumerate(zip(d['times'],d['values'])):register(ax.scatter(x,y,c=BLUE,s=14),'sample_'+str(i))
                    facts=dict(times=d['times'],values=d['values'])
                elif kind=='reaction_energy':
                    t=np.linspace(0,1,101); ease=t*t*(3-2*t)
                    register(ax.plot(t,d['reactants']+(d['transition']-d['reactants'])*ease,color=BLUE,lw=2)[0],'profile_left')
                    register(ax.plot(1+t,d['transition']+(d['products']-d['transition'])*ease,color=BLUE,lw=2)[0],'profile_right')
                    for key,x,y,label in [('reactants',0,d['reactants'],'Reactants'),('transition',1,d['transition'],'Transition state'),('products',2,d['products'],'Products')]: register(ax.scatter(x,y,c=ORANGE),'energy_'+key); ax.annotate(f'{label}: {y:g}',(x,y),xytext=(0,12),textcoords='offset points',ha='center',fontsize=10)
                    facts=dict(delta_h=d['products']-d['reactants'],activation_forward=d['transition']-d['reactants'],activation_reverse=d['transition']-d['products'])
                    ax.set(xlabel='Reaction coordinate (schematic; not time)',ylabel='Potential energy (kJ/mol)',xlim=(-.3,2.3)); ax.margins(y=.3)
                    ax.text(.02,.02,f"ΔH={facts['delta_h']:g}; Ea forward={facts['activation_forward']:g}; Ea reverse={facts['activation_reverse']:g} kJ/mol",transform=ax.transAxes,fontsize=9)
                elif kind=='stoichiometry':
                    from .chemistry import parse_equation
                    facts=parse_equation(d['equation']); terms=facts['reactants']+facts['products']; cut=len(facts['reactants'])
                    bars=ax.bar(range(len(terms)),[t['coefficient'] for t in terms],color=[BLUE]*cut+[GREEN]*len(facts['products']))
                    for i,bar in enumerate(bars):register(bar,'species_'+str(i))
                    ax.bar_label(bars); ax.set(xticks=range(len(terms)),xticklabels=[('R: ' if i<cut else 'P: ')+t['formula'] for i,t in enumerate(terms)],ylabel='Stoichiometric coefficient (not actual moles)',xlabel='Reactant (R) / product (P) species')
                    ax.set_title(d['equation'],fontsize=12)
                elif kind=='chemical_equation':
                    from .chemistry import parse_equation
                    facts=parse_equation(d['equation']);ax.axis('off')
                    terms=facts['reactants']+facts['products']
                    # Each supplied species is a separately positioned Text
                    # artist, so highlights use its actual measured glyph box.
                    tokens=[];index=0
                    for side in ('reactants','products'):
                        for j,term in enumerate(facts[side]):
                            if j:tokens.append(('+',None))
                            tokens.append(((str(term['coefficient']) if term['coefficient']!=1 else '')+term['formula']+(('('+term['state']+')') if term['state'] else ''),'species_'+str(index)));index+=1
                        if side=='reactants':tokens.append(('⇌' if '⇌' in d['equation'] or '<=>' in d['equation'] else '→','reaction_arrow'))
                    total=sum(len(label)+2 for label,_ in tokens);cursor=.03
                    size=max(8,min(19,360/max(total,1)))
                    for label,gid in tokens:
                        span=.94*(len(label)+2)/total
                        artist=ax.text(cursor+span/2,.65,label,transform=ax.transAxes,ha='center',va='center',fontsize=size,fontfamily='DejaVu Sans Mono')
                        if gid:register(artist,gid)
                        cursor+=span
                    ratio=' : '.join(str(t['coefficient']) for t in terms)
                    ax.text(.5,.36,'Stoichiometric mole ratio: '+ratio,transform=ax.transAxes,ha='center',fontsize=13)
                    ax.text(.5,.2,'Ratio order: '+' : '.join(t['formula'] for t in terms),transform=ax.transAxes,ha='center',fontsize=11)
                elif kind=='periodic_trend':
                    from .chemistry import ELECTRONEGATIVITY
                    rows=ELECTRONEGATIVITY[d['period']]; register(ax.plot([r[1] for r in rows],[r[2] for r in rows],'o-',color=BLUE)[0],'curve')
                    for i,r in enumerate(rows):register(ax.scatter(r[1],r[2],c=BLUE,s=14),'element_'+str(i))
                    ax.set(xticks=[r[1] for r in rows],xticklabels=[f'{r[0]}\nZ={r[1]}' for r in rows],xlabel='Element / atomic number',ylabel='Pauling electronegativity (dimensionless)'); ax.grid(alpha=.2)
                    facts=dict(elements=[r[0] for r in rows],electronegativity=[r[2] for r in rows])
                elif kind in ('photosynthesis','free_body'):
                    from .teaching_diagrams import draw_teaching
                    facts=draw_teaching(ax,kind,d,register)
                elif kind=='linear_search':
                    from .teaching_diagrams import linear_states
                    states=linear_states(d['values'],d['target']);state=states[frame];values=d['values']
                    colors=[GREEN if state['found'] and i==state['index'] else ORANGE if i==state['index'] else GREY if state['index'] is None or i<state['index'] else BLUE for i in range(len(values))]
                    bars=ax.bar(range(len(values)),values,color=colors);ax.bar_label(bars,fmt='%g',padding=3)
                    for i,bar in enumerate(bars):register(bar,'item_'+str(i))
                    label='Not found' if state['index'] is None else f"Compare index {state['index']}: {state['value']:g} with {d['target']:g}"
                    ax.set(xticks=range(len(values)),xlabel='Array index (zero-based)',ylabel='Value',title=label)
                    facts=dict(states=states,current=state)
                elif kind=='information_flow':
                    ax.set(xlim=(0,10),ylim=(0,4)); ax.axis('off')
                    for key,x,label in [('dna',1.5,'DNA'),('rna',5,'RNA'),('protein',8.5,'Polypeptide')]: register(_box(ax,x,2,label),'flow_'+key)
                    register(_arrow(ax,(2.7,2),(3.8,2),'Transcription'),'flow_transcription'); register(_arrow(ax,(6.2,2),(7.3,2),'Translation'),'flow_translation')
                    register(ax.annotate('Replication: DNA → DNA',xy=(1.5,2.4),xytext=(2,3.4),ha='center',arrowprops=dict(arrowstyle='->',connectionstyle='arc3,rad=.5',color=BLUE)),'flow_replication')
                    ax.text(5,.7,'Protein-coding pathway only; many RNAs are not translated.',ha='center',fontsize=10)
                elif kind in ('sorting','binary_search'):
                    if kind=='sorting':
                        states=sort_states(d['values'],d['algorithm'],d['descending']); values=states[frame]; colors=[BLUE]*len(values)
                        subtitle='Input array' if frame==0 else f'After recorded step {frame}'
                        facts=dict(states=states,current=values)
                    else:
                        states=search_states(d['values'],d['target']); state=states[frame]; values=d['values']
                        colors=[GREEN if state['found'] and i==state['mid'] else ORANGE if i==state['mid'] else BLUE if state['lo']<=i<=state['hi'] else '#dce1eb' for i in range(len(values))]
                        subtitle=f"Target {d['target']:g}: "+('found at index '+str(state['mid']) if state['found'] else 'not found' if state['mid'] is None else f"lo={state['lo']}, mid={state['mid']}, hi={state['hi']}")
                        facts=dict(states=states,current=state)
                    bars=ax.bar(range(len(values)),values,color=colors); ax.bar_label(bars,fmt='%g',padding=3)
                    for i,bar in enumerate(bars):register(bar,'item_'+str(i))
                    ax.set(xticks=range(len(values)),xlabel='Array index (zero-based)',ylabel='Value',title=subtitle); ax.axhline(0,color=GREY,lw=.8); ax.margins(y=.2)
                elif kind=='flowchart':
                    ax.set(xlim=(-5,6.6),ylim=(-.6,8)); ax.axis('off')
                    if d['algorithm']=='binary_search':
                        for index,(x,y,label,decision) in enumerate([(0,7.4,'Start: sorted array, target',False),(0,6.3,'lo=0; hi=n−1',False),
                            (0,5.2,'lo ≤ hi?',True),(0,4.1,'mid=(lo+hi)//2',False),(0,3.0,'a[mid] = target?',True),
                            (0,1.6,'If a[mid] < target: lo=mid+1\nOtherwise: hi=mid−1',False),
                            (3.8,3.0,'Return mid\nFOUND',False),(-3.4,.3,'NOT FOUND',False)]):
                            register(_box(ax,x,y,label,width=3.0 if x else 3.8,decision=decision),'node_'+('start','init','range','mid','match','update','found','not_found')[index])
                        for y in (7.4,6.3,5.2,4.1): _arrow(ax,(0,y-.35),(0,y-.75),'yes' if y==5.2 else '')
                        _arrow(ax,(0,2.65),(0,1.95),'no'); _arrow(ax,(1.95,3),(2.3,3),'yes')
                        ax.plot([1.9,5.9,5.9,1.9],[1.6,1.6,5.2,5.2],color=BLUE); _arrow(ax,(5.9,5.2),(1.95,5.2),'repeat')
                        ax.plot([-1.9,-3.4,-3.4],[5.2,5.2,.7],color=BLUE); _arrow(ax,(-3.4,.7),(-3.4,.65),'no')
                    else:
                        action='Compare adjacent items; swap\nif out of order, through suffix' if d['algorithm']=='bubble' else 'Find maximum in suffix; swap with i' if d['descending'] else 'Find minimum in suffix; swap with i'
                        labels=['Start: array; i=0','i < n−1?',action,'Record full-pass array','i=i+1','Stop: sorted array']
                        ys=[6,4.9,3.8,2.7,1.6,.3]
                        for i,(y,label) in enumerate(zip(ys,labels)): register(_box(ax,0,y,label,width=3.8,decision=i==1),'node_'+('start','decision','action','record','increment','stop')[i])
                        for i in range(4): _arrow(ax,(0,ys[i]-.35),(0,ys[i+1]+.35),'yes' if i==1 else '')
                        loop_y=ys[4]; decision_y=ys[1]
                        ax.plot([2,3.2,3.2,2],[loop_y,loop_y,decision_y,decision_y],color=BLUE); _arrow(ax,(3.2,decision_y),(2,decision_y),'repeat')
                        _arrow(ax,(-2,decision_y),(-2,.3),'no'); _arrow(ax,(-2,.3),(-1.95,.3))
                    facts=dict(algorithm=d['algorithm'])
                else: raise VisualError('Renderer is not implemented.')
                if kind in ('ohm','motion','reaction_energy','stoichiometry','periodic_trend','sorting','binary_search'):
                    register(ax.spines['bottom'],'x_axis');register(ax.spines['left'],'y_axis')
            fig.suptitle(spec.title,fontsize=15,fontweight='bold')
            regions=measure(fig,highlight_targets)
            png,svg=BytesIO(),BytesIO()
            fig.savefig(png,format='png',dpi=140); fig.savefig(svg,format='svg')
            svg_output=svg.getvalue()
            if kind=='chemical_equation':
                # Preserve a complete accessible textual equation in addition
                # to separately highlightable species artists.
                import re
                from html import escape
                description=('<desc>'+escape(d['equation'])+'</desc>').encode('utf-8')
                svg_output=re.sub(rb'(<svg\b[^>]*>)',lambda m:m[1]+description,svg_output,count=1)
            fig.clear()
            return RenderedVisual(png.getvalue(),svg_output,frames,facts,regions)
