"""Closed, deterministic paraxial optics; no model-generated coordinates."""
import math,re
from .specs import VisualError,VisualSpec,number

FAMILIES={'convex_lens':('Convex lens',1,1),'concave_lens':('Concave lens',-1,1),
          'concave_mirror':('Concave mirror',1,-1),'convex_mirror':('Convex mirror',-1,-1)}
CATEGORIES=('infinity','beyond_2f','at_2f','between_f_2f','at_f','inside_f','numerical')
SOURCE='https://openstax.org/books/university-physics-volume-3/pages/2-4-thin-lenses'
MIRROR_SOURCE='https://openstax.org/books/college-physics-2e/pages/25-7-image-formation-by-mirrors'
N=r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?'
CONVENTION=('Real-is-positive convention: real object distance d_o>0; f>0 for a converging lens/concave mirror and f<0 for a diverging lens/convex mirror; d_i>0 real, d_i<0 virtual; m=-d_i/d_o. Diagram x coordinates are spatial coordinates, distinct from signed optical distances.')

def family(question):
    patterns={'convex_lens':r'\b(?:convex|converging)\s+lens\b','concave_lens':r'\b(?:concave|diverging)\s+lens\b',
              'concave_mirror':r'\b(?:concave|converging)\s+mirror\b','convex_mirror':r'\b(?:convex|diverging)\s+mirror\b'}
    found=[key for key,p in patterns.items() if re.search(p,question,re.I)]
    if len(found)>1:raise VisualError('Request one lens or mirror at a time.')
    return found[0] if found else None

def solve(data):
    k=data['family'];f=data['focal_length'];do=data['object_distance'];h=data['object_height']
    if not isinstance(k,str) or k not in FAMILIES:raise VisualError('Choose a supported ideal lens or spherical mirror.')
    number(f,-1e6,1e6);number(h,1e-6,1e4)
    if abs(f)<1e-3 or math.copysign(1,f)!=FAMILIES[k][1]:raise VisualError('The signed focal length conflicts with the selected optical element.')
    if data['unit']!='cm' or data['category'] not in CATEGORIES:raise VisualError('Invalid optical units or object-position category.')
    if not isinstance(data['illustrative'],list) or any(not isinstance(x,str) or x not in ('focal_length','object_distance','object_height') for x in data['illustrative']) or len(set(data['illustrative']))!=len(data['illustrative']):raise VisualError('Invalid illustrative-value disclosure.')
    if do is not None:number(do,1e-3,1e6)
    af=abs(f)
    if do is None:di=f;m=0.;at_infinity=False
    elif f>0 and math.isclose(do,f,rel_tol=1e-12,abs_tol=1e-12):di=None;m=None;at_infinity=True
    else:
        di=1/(1/f-1/do);m=-di/do;at_infinity=False
        if not math.isfinite(di) or abs(di)>1e8:raise VisualError('The finite image is outside the supported drawing scale; use an object-position category or less near-focal distances.')
    actual=('infinity' if do is None else 'at_2f' if math.isclose(do,2*af,rel_tol=1e-10) else
            'at_f' if math.isclose(do,af,rel_tol=1e-10) else 'beyond_2f' if do>2*af else 'between_f_2f' if do>af else 'inside_f')
    if data['category']!='numerical' and data['category']!=actual:raise VisualError('The numerical object distance conflicts with the requested object-position category.')
    direction=FAMILIES[k][2];image_x=None if di is None else direction*di
    if at_infinity:position='at infinity';orientation='inverted in the real-image limit from outside F';size='unbounded enlargement in that limit';nature='at infinity'
    else:
        orientation='point-image limit' if do is None else 'inverted' if m<0 else 'upright'
        size='highly diminished point-image limit' if do is None else 'same size' if math.isclose(abs(m),1,rel_tol=1e-9) else 'diminished' if abs(m)<1 else 'enlarged'
        nature='real' if di>0 else 'virtual'
        if do is None:position='at F'
        elif k=='concave_mirror' and di<0:position='behind the mirror'
        elif abs(di)<af and not math.isclose(abs(di),af):position='between F and the optical element'
        elif math.isclose(abs(di),af,rel_tol=1e-9):position='at F'
        elif math.isclose(abs(di),2*af,rel_tol=1e-9):position='at 2F'
        elif abs(di)<2*af:position='between F and 2F'
        else:position='beyond 2F'
    side=('opposite side of the lens' if image_x is not None and image_x>0 else 'object side of the lens') if direction==1 else ('in front of the mirror' if image_x is not None and image_x<0 else 'behind the mirror')
    if at_infinity:side='outgoing rays are parallel; no finite intersection'
    return dict(focal_length=f,object_distance=do,image_distance=di,magnification=m,
        object_height=h,image_height=None if m is None else m*h,image_x=image_x,object_x=None if do is None else -do,
        image_at_infinity=at_infinity,object_at_infinity=do is None,nature=nature,orientation=orientation,size=size,
        position=position,side=side,category=actual,family=k,convention=CONVENTION)

def build_ray_optics(question):
    k=family(question)
    if k is None:raise VisualError('Specify convex/concave lens or concave/convex mirror.')
    q=question.casefold().replace('∞','infinity').replace('−','-').replace('2 f','2f')
    if re.search(r'\b(?:thick lens|compound|two lenses|lens combination|virtual object|aberration|snell|refractive index|prism|diffraction)\b',q):raise VisualError('This renderer supports one ideal thin lens or paraxial spherical mirror with a real object, not this optical system.')
    cats=[]
    patterns={'infinity':r'object.{0,25}at infinity|object at infinity|parallel (?:incident |incoming )?rays',
       'beyond_2f':r'beyond\s+(?:2f|twice\s+(?:the\s+)?focal)',
       'at_2f':r'(?:object.{0,25})?\bat\s+(?:2f|twice\s+(?:the\s+)?focal)',
       'between_f_2f':r'between\s+(?:f\s+and\s+2f|2f\s+and\s+f|(?:one\s+and\s+two|focal.{0,18}twice).{0,20}focal)',
       'at_f':r'\b(?:object.{0,20})?at\s+(?:f\b|(?:the\s+)?focal (?:point|plane|length))',
       'inside_f':r'between\s+(?:the\s+)?(?:f\s+and\s+(?:the\s+)?(?:lens|mirror)|(?:the\s+)?(?:lens|mirror)\s+and\s+f|focal point\s+and\s+(?:the\s+)?(?:lens|mirror))|inside\s+(?:the\s+)?focal length'}
    for c,p in patterns.items():
        if re.search(p,q):cats.append(c)
    if len(cats)>1:raise VisualError('The requested object-position categories conflict. Request one case.')
    def quantities(pattern):
        return [(float(m[1]),m[2],m[1]) for m in re.finditer(pattern+r'\s*('+N+r')\s*(cm|mm|m)\b',q)]
    focals=quantities(r'\b(?:focal length|f)\s*(?:is|of|=|:)??\s*')
    objects=quantities(r'\b(?:object distance|d_o|do|distance of (?:the )?object)\s*(?:is|of|=|:)??\s*')
    if not objects:objects=quantities(r'\bobject\s*(?:is\s+)?(?:placed\s+|located\s+)?(?:at\s+)?')
    heights=quantities(r'\b(?:object height|height|h_o|ho)\s*(?:is|of|=|:)??\s*')
    if max(len(focals),len(objects),len(heights))>1:raise VisualError('Supply one focal length, one object distance and at most one object height.')
    scale={'cm':1.,'mm':.1,'m':100.};illustrative=[]
    if focals:
        raw,unit,spelling=focals[0];f=raw*scale[unit]
        if f<=0 and FAMILIES[k][1]>0:raise VisualError('Converging elements require positive f in the stated real-positive convention.')
        if FAMILIES[k][1]<0:
            if raw>0 and re.search(r'\bf\s*=',q):raise VisualError('For this diverging element f is negative in the stated convention; provide its magnitude as focal length or use a negative f.')
            f=-abs(f)
    else:f=10.*FAMILIES[k][1];illustrative.append('focal_length')
    cat=cats[0] if cats else 'numerical';af=abs(f)
    if objects:
        do=objects[0][0]*scale[objects[0][1]]
        if do<=0:raise VisualError('Supply a positive real object distance; this diagram explicitly uses the real-positive convention.')
    elif cats:
        do={'infinity':None,'beyond_2f':3*af,'at_2f':2*af,'between_f_2f':1.5*af,'at_f':af,'inside_f':.5*af}[cat]
        if do is not None:illustrative.append('object_distance')
    else:raise VisualError('Specify the object-position category, or provide focal length and real object distance with units. No object position is assumed.')
    if not focals and not cats:raise VisualError('A numerical object distance also requires the focal length. No numerical focal length is assumed.')
    if heights:h=heights[0][0]*scale[heights[0][1]]
    else:h=min(.15*af,.08*do) if do is not None else .15*af;illustrative.append('object_height')
    data=dict(family=k,focal_length=f,object_distance=do,object_height=h,unit='cm',illustrative=illustrative,category=cat)
    facts=solve(data)
    return VisualSpec.create('ray_optics',FAMILIES[k][0]+': image formation',
        ('Illustrative example: ' if illustrative else '')+f"{facts['position']}; {facts['nature']}; {facts['orientation']}; {facts['size']}. "+('Illustrative scale values are individually labelled and were not supplied by the student.' if illustrative else 'Calculated from supplied numerical distances.'),data,
        assumptions=(CONVENTION,'Single ideal thin lens or paraxial spherical mirror; no aberrations or finite-aperture prediction.','At infinity uses an on-axis parallel-ray/point-object limit, not a finite extended object.'),sources=(SOURCE if 'lens' in k else MIRROR_SOURCE,))

def ray_data(data):
    f=solve(data);af=abs(data['focal_length']);do=f['object_distance'];h=f['object_height'];direction=FAMILIES[data['family']][2]
    xi=f['image_x'];yi=f['image_height'];foci=(-af,af) if direction==1 else (-data['focal_length'],)
    finite=[0.,-3*af,3*af,*foci]
    if do is not None:finite.append(-do)
    if xi is not None:finite.append(xi)
    lo,hi=min(finite),max(finite);pad=.12*(hi-lo);xmin,xmax=lo-pad,hi+pad
    end=xmax if direction==1 else xmin;segments=[]
    def add(name,a,b,role,description):segments.append(dict(id=name,a=list(a),b=list(b),role=role,description=description))
    def outgoing(name,y,slope):
        add(name+'_outgoing',(0,y),(end,y+slope*end),'outgoing','Refracted ray' if direction==1 else 'Reflected ray')
        if f['nature']=='virtual':add(name+'_virtual',(0,y),(xi,yi),'virtual','Dashed backward extension; not a physical light ray.')
        if xi is not None and not math.isclose(y+slope*xi,yi,rel_tol=1e-8,abs_tol=1e-8):raise VisualError('Ray intersection is inconsistent with the optical equation.')
    if do is None:
        for name,y in [('parallel',h),('axis',0.),('lower',-h)]:
            add('ray_'+name+'_incident',(xmin*.85,y),(0,y),'incident','Parallel incident ray from an on-axis distant object.')
            outgoing('ray_'+name,y,(-1 if direction==1 else 1)*y/data['focal_length'])
    else:
        tip=(-do,h)
        add('ray_parallel_incident',tip,(0,h),'incident','Incident ray parallel to the principal axis.')
        outgoing('ray_parallel',h,(-1 if direction==1 else 1)*h/data['focal_length'])
        add('ray_central_incident',tip,(0,0),'incident','Ray to the optical centre.' if direction==1 else 'Ray to the mirror pole.')
        outgoing('ray_central',0.,(-1 if direction==1 else 1)*h/do)
        if not math.isclose(do,data['focal_length'],rel_tol=1e-12,abs_tol=1e-12):
            y=-h*data['focal_length']/(do-data['focal_length'])
            add('ray_focal_incident',tip,(0,y),'incident','Ray associated with the appropriate focal point; it emerges parallel to the axis.')
            outgoing('ray_focal',y,0.)
    ys=[0.,h,-h]
    if yi is not None:ys.append(yi)
    ys.extend(p for seg in segments for p in (seg['a'][1],seg['b'][1]))
    # Keep extreme off-image ray ends clipped; every object/image and focal
    # intercept remains in view. Clipping is a viewport, not a new intersection.
    height=max(.6*af,abs(h)*1.5,abs(yi or 0)*1.35)
    return dict(facts=f,segments=segments,xlim=[xmin,xmax],ylim=[-height,height],foci=list(foci))

def teaching(data):
    f=solve(data);lens=FAMILIES[data['family']][2]==1
    values=f"f={data['focal_length']:g} cm"+(' ; object at infinity' if f['object_at_infinity'] else f"; d_o={data['object_distance']:g} cm; h_o={data['object_height']:g} cm")
    disclosure=('Illustrative (not student-supplied): '+', '.join(data['illustrative']).replace('_',' ')+'. ') if data['illustrative'] else ''
    steps=[CONVENTION,disclosure+values+'.',
        'Use 1/f = 1/d_o + 1/d_i and m = -d_i/d_o = h_i/h_o.',
        'Ray 1: parallel to the principal axis; a converging element sends it through its image-side real focus, while a diverging element makes it appear to come from its virtual focus.',
        'Ray 2: associated with the other appropriate focal point; after refraction/reflection it is parallel to the principal axis.',
        'Ray 3: passes through the optical centre without deviation under the ideal thin-lens approximation.' if lens else 'Ray 3: strikes the mirror pole and reflects with equal incidence/reflection angles about the principal-axis normal. It does not pass undeviated through a mirror.']
    if f['image_at_infinity']:
        steps+=['At d_o=f the reciprocal image distance is zero. Outgoing rays are parallel; no finite image intersection or finite magnification is drawn. The focal-ray construction is degenerate and omitted.']
        final='The image is at infinity. Approaching F from beyond gives the real, inverted, unbounded-enlargement limit. At F itself there is no finite image intersection, height or magnification in this ideal model.'
    else:
        if f['object_at_infinity']:steps+=['Parallel on-axis incident rays meet at the real focus, or their backward extensions meet at the virtual focus. This is a point-object limiting illustration.']
        else:steps+=[f"d_i=1/(1/({data['focal_length']:g})-1/({data['object_distance']:g}))={f['image_distance']:.8g} cm; m=-({f['image_distance']:.8g})/({data['object_distance']:g})={f['magnification']:.8g}; h_i={f['image_height']:.8g} cm."]
        where=f['position'] if f['position']==f['side'] else f['position']+', '+f['side']
        if 'object_distance' in data['illustrative'] and data['family']=='convex_lens' and f['category']=='inside_f':where='on the object side of the lens, farther from the lens than the object'
        final=f"The image forms {where}. It is {f['nature']}, {f['orientation']} and {f['size']}."
        if not f['object_at_infinity']:
            label='For the explicitly illustrative distance example' if any(k in data['illustrative'] for k in ('focal_length','object_distance')) else 'Calculated from the supplied distances'
            final+=f" {label}: signed image distance d_i={f['image_distance']:.8g} cm; magnification m={f['magnification']:.8g}."
    if data['illustrative']:final+=' Marked illustrative inputs: '+', '.join(data['illustrative']).replace('_',' ')+'. They are not student-supplied values.'
    if f['object_at_infinity']:
        steps=steps[:3]+['Three representative incident rays are parallel to the principal axis; the outgoing rays or their dashed backward extensions meet at the calculated focus.',
            'The axial ray passes through the optical centre without deviation for a thin lens; for a mirror it is reflected back along the principal axis.',
            'No finite object arrow or finite object distance is invented. An extended distant scene with nonzero angular size is outside this point-object illustration.']
    elif lens:
        steps[4]=('Ray 2: the incident line passes through the object-side (left) focal point, or its backward extension does so when the object is inside F; after refraction it is parallel to the principal axis.' if data['focal_length']>0 else
                  'Ray 2: the incident ray is directed toward the far (right) focal point; after refraction it is parallel to the principal axis.')
    elif not f['object_at_infinity']:
        steps[4]=('Ray 2: the incident line passes through the real focal point in front of the concave mirror, or its backward extension does so for an object inside F; the reflected ray is parallel to the principal axis.' if data['focal_length']>0 else
                  'Ray 2: the incident ray is directed toward the virtual focal point behind the convex mirror; the reflected ray is parallel to the principal axis.')
    if f['image_at_infinity']:steps[4]='The focal-associated construction is degenerate for an object in the focal plane. Two independent principal rays are shown; their outgoing directions are parallel.'
    return dict(concept=FAMILIES[data['family']][0]+' image formation under the ideal paraxial model.',steps=steps,final_answer=final,uncertainty='Validated ideal-model geometry and image properties; this is not a thick-lens, aberration or experimental ray-tracing calculation.',status='ok')

def interactive_elements(data):
    g=ray_data(data);f=g['facts'];lens='lens' in data['family'];rows=[]
    def add(key,name,aliases,targets,description):rows.append((key,name,tuple(aliases),tuple(targets),description))
    add('optic',FAMILIES[data['family']][0],('lens' if lens else 'mirror','optical element'),('optic',),'The selected ideal thin lens.' if lens else 'The selected paraxial spherical mirror.')
    add('principal_axis','Principal axis',('axis','optical axis'),('principal_axis',),'The horizontal axis through the optical element and its focal point(s).')
    add('optical_centre' if lens else 'pole','Optical centre' if lens else 'Mirror pole',('optical center','centre','center') if lens else ('pole','mirror vertex'),('optical_centre' if lens else 'pole',),'The central thin-lens point; the ideal central ray is undeviated.' if lens else 'The mirror vertex; the pole ray reflects with equal angles, not undeviated.')
    if f['object_x'] is not None:add('object','Object',('object arrow',),('object',),'The real object arrow at the calculated spatial coordinate.')
    if f['image_x'] is not None:add('image','Image',('image arrow',f['nature']+' image'),('image',),f"{f['position']}; {f['nature']}, {f['orientation']}, {f['size']}.")
    if lens:
        for side,aliases in [('left',('near focal point','object side focal point')),('right',('far focal point','image side focal point'))]:
            add('focus_'+side,side.capitalize()+' focal point',('focal point','focus',*aliases),('focus_'+side,),'The '+side+' focal marker. A generic focus command is ambiguous when both markers are present.')
            add('double_focus_'+side,side.capitalize()+' double focal point',('double focal point',side+' 2f','2f '+side),('double_focus_'+side,),'Twice the focal-length magnitude from the lens.')
    else:
        side='left' if data['focal_length']>0 else 'right'
        add('focus','Focal point',('focus',side+' focal point'),('focus',),'The real focus in front of a concave mirror or virtual focus behind a convex mirror.')
        add('double_focus','Centre of curvature',('center of curvature','double focal point','2f','c'),('double_focus',),'The paraxial spherical-mirror centre of curvature at twice the signed focal distance.')
    segments=g['segments'];names=tuple(dict.fromkeys(p['id'].split('_')[1] for p in segments))
    for name in names:
        targets=[p['id'] for p in segments if p['id'].startswith('ray_'+name+'_')]
        title={'parallel':'Parallel ray','central':'Central ray' if lens else 'Pole ray','focal':'Focal ray','axis':'Axial ray','lower':'Lower parallel ray'}[name]
        add('ray_'+name,title,('central ray','optical centre ray','optical center ray') if name=='central' and lens else ('central ray','pole ray') if name=='central' else ('parallel ray',title.lower()) if f['object_at_infinity'] else (title.lower(),),targets,'A complete registered ray construction; dashed portions are backward extensions, not light paths.')
    for p in segments:
        title=p['id'].replace('ray_','').replace('_',' ').capitalize().replace('outgoing','refracted' if lens else 'reflected')+' ray'
        add(p['id'],title,('incident ray',) if p['role']=='incident' else ('virtual extension',) if p['role']=='virtual' else ('refracted ray' if lens else 'reflected ray',),(p['id'],),p['description'])
    virtual=[p['id'] for p in segments if p['role']=='virtual']
    if virtual:add('virtual_extensions','Virtual ray extensions',('backward extensions','all virtual extensions'),virtual,'Dashed construction lines locating a virtual image; no light travels along them.')
    return rows

def ray_contract(question,tasks,visual):
    if not visual.requested or re.search(r'\b(?:why|derive|prove|code|interference|diffraction|wavelength|aberration|refractive index|lensmaker|power|combination|experiment|compare|dispersion|chromatic|history|applications|uses)\b',question,re.I):return None
    from .contracts import VisualContract
    from question_tasks import task
    a=teaching(visual.spec.data)
    outputs={'image_properties':a['final_answer'],'principal_rays':'\n'.join(step for step in a['steps'] if step.startswith(('Ray ','Three representative','The axial ray','The focal-associated')))}
    requested=(task('image_properties','Validated image position, orientation, size and nature',r'image|infinity'),task('principal_rays','Principal-ray construction under the stated ideal model',r'ray|focal|centre|pole'))
    a['outputs']=outputs;a['final_answer']='Validated image formation and ray construction:'
    return VisualContract(visual.spec,requested,a,solve(visual.spec.data))
