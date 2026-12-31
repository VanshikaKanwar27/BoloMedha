"""View-aware atlas policy over integrity-checked local anatomical assets.

Detail controls label/interaction density, never invents tissue or segmentation.
"""
from dataclasses import replace
from .specs import VisualSpec,VisualError
from .interaction_types import VisualNavigation

LEVELS=('basic','intermediate','advanced')
BRAIN_VIEWS={'lateral':('brain','Lateral view'),'sagittal':('brain_sagittal','Midsagittal view'),
 'coronal':('brain_coronal','Coronal cross-section'),'superior':('brain_superior','Superior view'),
 'inferior':('brain_inferior','Inferior view')}

def views():
 from .detailed_anatomy import available
 choices=dict(BRAIN_VIEWS)
 # A newer schematic must not automatically replace the shaded medical source.
 return {view:(key,title) for view,(key,title) in choices.items() if available(key)}

def is_brain(spec):return spec.kind=='anatomy' and len(spec.data['diagrams'])==1 and all(k in ({v[0] for v in BRAIN_VIEWS.values()}) for k in spec.data['diagrams'])

def supported_levels(key):
 return ('basic','intermediate') if key=='brain' else LEVELS

def visible_parts(key,level='advanced'):
 from .anatomy import parts_for
 if level not in LEVELS:raise VisualError('Choose Basic, Intermediate or Advanced anatomy.')
 return [p for p in parts_for(key) if LEVELS.index(p.get('detail','basic'))<=LEVELS.index(level)]

def spec_for(base,view,level='intermediate',labels=True):
 if not is_brain(base) or view not in views():raise VisualError('This anatomical perspective has no validated local asset. The current view is preserved.')
 if level not in LEVELS or type(labels) is not bool:raise VisualError('Invalid atlas presentation settings.')
 key=views()[view][0]
 if level not in supported_levels(key):raise VisualError('Advanced landmark selection is unavailable on the shaded lateral illustration. No gyri or sulci will be guessed.')
 names={p['label'] for p in visible_parts(key,level)}
 return VisualSpec.create('anatomy','Brain atlas: '+views()[view][1],
  'Anatomical locations are reviewed engineering mappings, not exact tissue segmentation. Independent anatomical approval is pending.',
  dict(diagrams=[key],highlights=[n for n in base.data['highlights'] if n in names],detail=level,labels=labels),
  assumptions=base.assumptions,sources=base.sources)

def add_navigation(context,spec):
 if not is_brain(spec):return context
 options=[]
 for view,(key,title) in BRAIN_VIEWS.items():
  aliases=(view+' view',title.casefold(),view+' cross section')
  if view=='sagittal':aliases+=('sagittal view','midsagittal view','mid sagittal view')
  options.append(VisualNavigation('view',view,title,aliases,view in views()))
 for level in LEVELS:options.append(VisualNavigation('detail',level,level.capitalize()+' anatomy',(level+' anatomy',level+' detail',level+' level'),level in supported_levels(spec.data['diagrams'][0])))
 options.extend([VisualNavigation('labels','hide','Hide labels',('hide labels',)),VisualNavigation('labels','show','Show labels',('show labels',))])
 # Foreign structures only yield a view suggestion, never a guessed highlight.
 active=set(spec.data['diagrams'])
 for view,(key,title) in views().items():
  for p in visible_parts(key):
   if key not in active:options.append(VisualNavigation('suggest',view,p['label'],(p['label'].casefold(),*p.get('aliases',()))))
   elif p not in visible_parts(key,spec.data.get('detail','advanced')):options.append(VisualNavigation('suggest',view+' / '+p.get('detail','basic')+' detail',p['label'],(p['label'].casefold(),*p.get('aliases',()))))
 return replace(context,navigation=tuple(options))

def controls(spec,question_key,surface):
 """Presentation state only: no classifier/answer/model dependency."""
 if not is_brain(spec):return spec,None
 choices=views();state=surface.session_state;prefix='atlas_'+question_key
 if not choices:
  surface.info('The atlas is unavailable; the original validated fallback is retained.');return spec,None
 pending=state.pop(prefix+'_pending',None)
 if pending:navigate(state,prefix,pending)
 initial=next((v for v,(k,_) in choices.items() if k==spec.data['diagrams'][0]),next(iter(choices)))
 if state.get(prefix+'_view') not in choices:state[prefix+'_view']=initial
 if state.get(prefix+'_detail') not in LEVELS:
  needed=[p.get('detail','basic') for k in spec.data['diagrams'] for p in visible_parts(k) if p['label'] in spec.data['highlights']]
  state[prefix+'_detail']=max(['intermediate',*needed],key=LEVELS.index)
 current=surface.selectbox('Anatomical view',list(choices),format_func=lambda v:choices[v][1],key=prefix+'_view')
 allowed=supported_levels(choices[current][0])
 if state.get(prefix+'_detail') not in allowed:state[prefix+'_detail']=allowed[-1]
 level=surface.selectbox('Anatomical detail',list(allowed),format_func=str.capitalize,key=prefix+'_detail')
 labels=surface.checkbox('Show anatomical labels',value=True,key=prefix+'_labels')
 unavailable=[title for view,(_,title) in BRAIN_VIEWS.items() if view not in choices]
 if unavailable:surface.caption('Unavailable pending licensed asset and region validation: '+', '.join(unavailable)+'.')
 feedback=state.get(prefix+'_navigation_status')
 if feedback:
  surface.success(feedback)
 from .detailed_anatomy import available
 if available(choices[current][0]).get('labels_baked'):
  surface.caption('This source is a labelled 521-pixel raster illustration. The label control hides added labels only; original image labels remain. SVG export contains this raster base.')
 if current=='lateral':
  surface.info('Restored shaded NIH illustration. Advanced individual gyri/sulci selection is unavailable until reliable mappings and a suitable detailed source are approved.')
  with surface.expander('Regional anatomy study',expanded=False):
   if level=='basic':
    surface.write('The cerebrum is the large folded upper region. The cerebellum lies posterior and inferior; the exposed brainstem continues below the cerebrum.')
   else:
    surface.write('The frontal lobe is anterior; the temporal lobe is inferolateral; the parietal lobe lies superior to it; the occipital lobe occupies the posterior end. The visible folds belong to the cerebral cortex. Lobe boundaries and individual sulci are not segmented by the location halos.')
    surface.write('The cortex supports interconnected sensory, motor and cognitive functions; the cerebellum coordinates movement, and the brainstem links higher centres with the spinal cord. Select a structure for its location, function and relationships.')
 else:surface.caption('Existing reference illustration: visual-quality upgrade and user approval are pending for this perspective.')
 surface.caption('Detail levels reveal only registered visible structures; changing views preserves the submitted answer. Region outlines are approximate location aids, not tissue boundaries.')
 return spec_for(spec,current,level,labels),prefix

def navigate(state,prefix,command):
 if not prefix or not isinstance(command,dict):return False
 action,target=command.get('action'),command.get('target')
 if action=='view' and target in views():state[prefix+'_view']=target
 elif action=='detail' and target in supported_levels(views()[state.get(prefix+'_view','lateral')][0]):state[prefix+'_detail']=target
 elif action=='labels' and target in ('show','hide'):state[prefix+'_labels']=target=='show'
 else:return False
 state[prefix+'_navigation_status']='Atlas command ('+str(command.get('source','typed'))+'): '+str(command.get('transcript',target))+'. Applied locally; the submitted answer is unchanged.'
 return True
