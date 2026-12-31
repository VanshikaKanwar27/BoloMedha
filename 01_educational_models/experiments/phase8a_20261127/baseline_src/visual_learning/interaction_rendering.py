"""Highlight existing renderer objects; optional focus uses measured bounds."""
import math,re
import xml.etree.ElementTree as ET
from dataclasses import replace
from .specs import VisualError
from .visual_elements import build_context


def render_interactive(spec,frame=0,selected=()):
    from .rendering import render_visual
    context=build_context(spec,frame);lookup={e.id:e for e in context.elements}
    if not isinstance(selected,(list,tuple)) or any(not isinstance(i,str) or i not in lookup for i in selected):
        raise VisualError('Unknown element in the current visual; interaction rejected.')
    if len(set(selected))>8*len(context.views):raise VisualError('Too many interactive selections.')
    targets=tuple(dict.fromkeys(t for i in selected for t in lookup[i].targets))
    by_diagram={view:[] for view,_ in context.views}
    if spec.kind=='anatomy':
        for i in selected:by_diagram[lookup[i].visual_id].append(lookup[i].name)
    rendered=render_visual(spec,frame,highlight_targets=targets if spec.kind!='anatomy' else (),anatomy_highlights=by_diagram if spec.kind=='anatomy' else None)
    missing={t for e in context.elements for t in e.targets if t not in rendered.regions}
    if missing:raise VisualError('Renderer geometry is unavailable for registered elements: '+', '.join(sorted(missing)))
    return replace(rendered,interaction_key=context.key)


def focused_svg(rendered,context,element_ids):
    """Viewing-only crop. Full downloads retain complete diagrams and credits."""
    lookup={e.id:e for e in context.elements}
    if rendered.interaction_key!=context.key:raise VisualError('The zoom context does not match the current visual.')
    if not element_ids:return rendered.svg
    if len(element_ids)>8 or any(i not in lookup for i in element_ids):raise VisualError('Invalid zoom target.')
    regions=[rendered.regions[t] for i in element_ids for t in lookup[i].targets]
    raw=re.sub(rb'<\?xml[^>]*\?>|<!DOCTYPE[^>]*>',b'',rendered.svg)
    root=ET.fromstring(raw);vx,vy,vw,vh=map(float,root.get('viewBox').split())
    x0=min(b[0] for b in regions);y0=min(b[1] for b in regions)
    x1=max(b[0]+b[2] for b in regions);y1=max(b[1]+b[3] for b in regions)
    pad=max(8,.08*max(x1-x0,y1-y0));width=max(x1-x0+2*pad,.12*vw);height=max(y1-y0+2*pad,.12*vh)
    width=min(vw,width);height=min(vh,height)
    x=max(vx,min(vx+vw-width,(x0+x1-width)/2));y=max(vy,min(vy+vh-height,(y0+y1-height)/2))
    if not all(math.isfinite(n) for n in (x,y,width,height)) or min(width,height)<=0:raise VisualError('Invalid measured zoom bounds.')
    root.set('viewBox',f'{x} {y} {width} {height}')
    from .detailed_anatomy import svg_bytes
    return svg_bytes(root)
