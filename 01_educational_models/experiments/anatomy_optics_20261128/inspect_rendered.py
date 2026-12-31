from pathlib import Path
import sys,json,time,re,xml.etree.ElementTree as ET
R=Path(__file__).parent;D=Path(r'C:\Users\vansh\Documents\Codex\robovaani-model-research');sys.path.insert(0,str(D/'01_educational_models/src'))
from visual_learning import build_visual
from visual_learning.specs import VisualSpec
from visual_learning.interaction_rendering import render_interactive
from visual_learning.visual_elements import build_context
from visual_learning import detailed_anatomy as da
O=R/'inspection';O.mkdir(exist_ok=True);result=[]
for key in ('brain','brain_sagittal','digestive','respiratory','skeletal','eye','nephron','animal_cell','plant_cell'):
 spec=VisualSpec.create('anatomy',key,'Licensed education; educator review pending.',dict(diagrams=[key],highlights=[]))
 c=build_context(spec)
 names={'brain':['Frontal lobe','Cerebellum'],'brain_sagittal':['Thalamus','Hypothalamus','Pons'],'digestive':['Stomach'],'respiratory':['Trachea'],'skeletal':['Femur'],'eye':['Lens'],'nephron':['Glomerulus'],'animal_cell':['Nucleus'],'plant_cell':['Chloroplast']}[key]
 start=time.perf_counter();selected=[e.id for e in c.elements if e.name in names];r=render_interactive(spec,selected=selected)
 (O/(key+'_highlighted.png')).write_bytes(r.png);(O/(key+'_highlighted.svg')).write_bytes(r.svg)
 root=ET.fromstring(r.svg);ids={e.get('id') for e in root.iter() if e.get('id')};references=set()
 for node in root.iter():
  for attr,value in node.attrib.items():
   if attr.endswith('href') and value.startswith('#'):references.add(value[1:])
   references.update(re.findall(r'url\(#([^)]*)\)',value))
  if node.tag.endswith('}style') and node.text:references.update(re.findall(r'url\(#([^)]*)\)',node.text))
 result.append(dict(key=key,seconds=time.perf_counter()-start,selected=names,unresolved_references=sorted(references-ids),png_bytes=len(r.png),svg_bytes=len(r.svg)))
for family in ('convex_lens','concave_lens','concave_mirror','convex_mirror'):
 for pos in ('beyond 2F','at F','between F and the lens' if 'lens' in family else 'between F and the mirror','at infinity'):
  q='Draw a '+family.replace('_',' ')+' with object '+pos+'.';v=build_visual(q);assert v.spec,v.reason
  c=build_context(v.spec);selected=[e.id for e in c.elements if e.name in ('Image','Central ray','Pole ray')]
  start=time.perf_counter();r=render_interactive(v.spec,selected=selected);key=family+'_'+pos.replace(' ','_')
  (O/(key+'.png')).write_bytes(r.png);(O/(key+'.svg')).write_bytes(r.svg)
  result.append(dict(key=key,seconds=time.perf_counter()-start,facts=r.facts,png_bytes=len(r.png),svg_bytes=len(r.svg)))
(R/'render_evidence.json').write_text(json.dumps(result,indent=2),encoding='utf-8');print(json.dumps(result,indent=2))
