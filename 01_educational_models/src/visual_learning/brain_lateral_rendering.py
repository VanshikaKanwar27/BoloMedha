"""Readable lateral plate using the original shaded NIH anatomical paths.

Only presentation geometry is transformed. Location halos are not segmentation.
"""
from copy import deepcopy
from branding import NAME
import json,re,textwrap

WIDTH=1000
HEIGHT=820
SCALE=1.65
ORIGIN=(160,110)
LABEL_FONT=19
# Label positions are presentation coordinates. Anchors refer to existing,
# reviewed regions, except the representative superior cerebrum label anchor.
LABELS={
 'Cerebrum':(510,93,'middle',(330,65)),
 'Frontal lobe':(16,252,'start',None),
 'Parietal lobe':(730,133,'middle',None),
 'Temporal lobe':(110,523,'start',None),
 'Occipital lobe':(850,351,'start',None),
 'Cerebellum':(850,548,'start',None),
 'Brainstem':(550,690,'middle',None),
 'Cerebral cortex':(280,102,'middle',None),
}

def render_lateral(item,raw,highlights,detail,show_labels):
 import xml.etree.ElementTree as ET
 import resvg_py
 from .detailed_anatomy import SVG,safe_tree,svg_bytes,_text,AssetUnavailable
 from .rendering import RenderedVisual
 from .highlight_style import HIGHLIGHT,HIGHLIGHT_FILL
 from .anatomy_atlas import visible_parts
 if type(show_labels) is not bool:raise AssetUnavailable('Invalid label visibility.')
 source=safe_tree(raw)
 drawing=source.find(".//{"+SVG+"}g[@id='licensed-brain-drawing']")
 if drawing is None or drawing.get('transform')!='translate(120,30)':
  raise AssetUnavailable('The shaded brain source frame changed; location mappings require review.')
 root=ET.Element('{'+SVG+'}svg',dict(viewBox=f'0 0 {WIDTH} {HEIGHT}',width=str(WIDTH),height=str(HEIGHT)))
 ET.SubElement(root,'{'+SVG+'}rect',dict(width=str(WIDTH),height=str(HEIGHT),fill='white'))
 # Scope source styles so multi-panel exports cannot recolour another organ.
 for defs in source.findall('{'+SVG+'}defs'):
  defs=deepcopy(defs)
  for node in defs.iter():
   if node.tag.endswith('}style') and node.text:
    node.text=re.sub(r'\.cls-(\d+)',r'.nih-brain-cls-\1',node.text)
  root.append(defs)
 body=deepcopy(drawing);body.set('id','nih-shaded-brain-source')
 body.set('transform',f'translate({ORIGIN[0]},{ORIGIN[1]}) scale({SCALE})')
 for node in body.iter():
  if node.get('class'):node.set('class',re.sub(r'\bcls-(\d+)\b',r'nih-brain-cls-\1',node.get('class')))
 root.append(body)
 _text(root,16,32,'Human brain · lateral view',size=25,**{'font-weight':'bold'})
 _text(root,16,58,'Anterior (left) · Posterior (right)',size=13)
 parts=visible_parts('brain',detail);regions={};anchors=[]
 for part in parts:
  cx,cy,rx,ry=part['region'];cx=ORIGIN[0]+SCALE*(cx-120);cy=ORIGIN[1]+SCALE*(cy-30);rx*=SCALE;ry*=SCALE
  regions[part['id']]=[cx-rx,cy-ry,2*rx,2*ry]
  group=ET.SubElement(root,'{'+SVG+'}g',{'id':part['id'],'data-anatomical-label':part['label']})
  ET.SubElement(group,'{'+SVG+'}title').text=part['label']+'. '+part['function']
  if part['label'] in highlights:
   ET.SubElement(group,'{'+SVG+'}ellipse',dict(cx=str(cx),cy=str(cy),rx=str(rx),ry=str(ry),fill='none',stroke='white',**{'stroke-width':'7'}))
   ET.SubElement(group,'{'+SVG+'}ellipse',dict(cx=str(cx),cy=str(cy),rx=str(rx),ry=str(ry),fill=HIGHLIGHT_FILL,stroke=HIGHLIGHT,**{'stroke-width':'3.5','fill-opacity':'.10','data-region-kind':'approximate-location'}))
  if show_labels:
   x,y,align,anchor=LABELS[part['label']]
   ax,ay=(ORIGIN[0]+SCALE*(anchor[0]-120),ORIGIN[1]+SCALE*(anchor[1]-30)) if anchor else (cx,cy)
   endx=x+(min(145,len(part['label'])*LABEL_FONT*.5) if align=='start' and x<500 else -8 if align=='start' else 0)
   endy=y+8 if y<160 or part['label']=='Brainstem' else y-6
   if part['label']=='Brainstem':endy=y-20
   label=ET.SubElement(root,'{'+SVG+'}g',{'id':'atlas-label-'+part['id'],'data-role':'anatomical-label'})
   ET.SubElement(label,'{'+SVG+'}line',dict(x1=str(endx),y1=str(endy),x2=str(ax),y2=str(ay),stroke='#536573',**{'stroke-width':'1.1'}))
   ET.SubElement(label,'{'+SVG+'}circle',dict(cx=str(ax),cy=str(ay),r='2.5',fill='#536573'))
   _text(label,x,y,part['label'],size=LABEL_FONT,**{'text-anchor':align,'font-weight':'600','paint-order':'stroke','stroke':'white','stroke-width':'4','stroke-linejoin':'round'})
   anchors.append(dict(label=part['label'],position=[x,y],anchor=[ax,ay],leader_length=((ax-endx)**2+(ay-endy)**2)**.5))
 _text(root,16,720,'Selection outlines mark approximate locations, not tissue boundaries.',size=12)
 lines=[item['author']+' · Courtesy of NIAID · Public domain. Original shaded anatomy retained.',
        NAME + ': readable labels, uniform scaling and temporary selection overlays.',item['source_url'],item['license_url']]
 for i,line in enumerate(lines):_text(root,16,741+i*17,line,size=11)
 ET.SubElement(root,'{'+SVG+'}metadata',{'id':'anatomy-provenance-brain'}).text=json.dumps({k:item[k] for k in ('title','author','source_url','license','license_url','changes','sha256')})
 svg=svg_bytes(root);safe_tree(svg)
 png=resvg_py.svg_to_bytes(svg_string=svg.decode('utf-8'),width=1800,background='white')
 facts=dict(labels=[p['label'] for p in parts],functions={p['label']:p['function'] for p in parts},related={p['label']:p['related'] for p in parts},
  quality='licensed_shaded_illustration',attribution={k:item[k] for k in ('title','author','source_url','license','license_url','changes')},review='source_and_regions_visually_checked_educator_pending',
  layout=dict(label_font=LABEL_FONT,labels=anchors,drawing_box=[160,110,411.67*SCALE,330.02*SCALE],canvas=[WIDTH,HEIGHT]),
  limitation='Advanced individually mapped gyri and sulci are unavailable on this shaded source. Region halos are approximate.')
 return RenderedVisual(png,svg,1,{'brain':facts},regions)
