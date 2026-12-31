"""Integrity-checked licensed SVGs and fixed, visually inspected highlight regions."""
from copy import deepcopy
import hashlib
import base64
import binascii
from io import BytesIO
from branding import NAME
import json
import math
from pathlib import Path
import re
import textwrap
import xml.etree.ElementTree as ET

ASSETS = Path(__file__).with_name('anatomy_assets')
SVG = 'http://www.w3.org/2000/svg'
# Do not register a global XML default namespace: the chemistry renderer owns
# its own root namespace and a global registration would duplicate xmlns there.
LICENSES = {'CC0-1.0':'https://creativecommons.org/publicdomain/zero/1.0/','CC-BY-SA-3.0': 'https://creativecommons.org/licenses/by-sa/3.0/',
            'CC-BY-2.5': 'https://creativecommons.org/licenses/by/2.5/',
            'CC-BY-4.0': 'https://creativecommons.org/licenses/by/4.0/',
            'CC-BY-SA-4.0': 'https://creativecommons.org/licenses/by-sa/4.0/',
            'CC-BY-3.0': 'https://creativecommons.org/licenses/by/3.0/',
            'public-domain': 'https://creativecommons.org/publicdomain/mark/1.0/'}
SAFE_TAGS = {'svg','g','path','rect','circle','ellipse','polygon','polyline','line','defs',
    'linearGradient','radialGradient','stop','filter','feGaussianBlur','feBlend','feComposite',
    'feColorMatrix','feOffset','feFlood','feMerge','feMergeNode','clipPath','mask','marker',
    'text','tspan','title','desc','style','use','switch','metadata','pattern','feSpecularLighting','feDistantLight','image'}


class AssetUnavailable(ValueError):
    pass


def safe_tree(raw):
    if len(raw) > 1800000 or b'<!DOCTYPE' in raw.upper() or b'<!ENTITY' in raw.upper():
        raise AssetUnavailable('Unsupported SVG size or document declaration.')
    try:
        tree = ET.fromstring(raw)
    except ET.ParseError as exc:
        raise AssetUnavailable('The anatomy SVG is malformed.') from exc
    if tree.tag != '{'+SVG+'}svg':
        raise AssetUnavailable('The anatomy resource must be an SVG.')
    for element in tree.iter():
        if not element.tag.startswith('{'+SVG+'}') or element.tag.split('}')[-1] not in SAFE_TAGS:
            raise AssetUnavailable('The anatomy SVG contains an unsupported element.')
        embedded=None
        if element.tag=='{'+SVG+'}image':
            from PIL import Image
            embedded=element.get('href',element.get('{http://www.w3.org/1999/xlink}href',''))
            if not embedded.startswith('data:image/png;base64,'):raise AssetUnavailable('Only bounded local embedded PNG anatomy resources are allowed.')
            try:
                payload=base64.b64decode(embedded.split(',',1)[1],validate=True)
                if len(payload)>1000000:raise ValueError('Embedded resource too large.')
                with Image.open(BytesIO(payload)) as im:
                    if im.format!='PNG' or im.width*im.height>4000000:raise ValueError('Invalid embedded anatomy dimensions.')
                    im.verify()
            except (ValueError,OSError,binascii.Error,Image.DecompressionBombError) as exc:raise AssetUnavailable('Invalid embedded anatomy PNG.') from exc
        for key, value in element.attrib.items():
            local = key.split('}')[-1].lower()
            if local.startswith('on') or local == 'href' and not value.startswith('#') and value!=embedded:
                raise AssetUnavailable('External or active SVG content is forbidden.')
            if any(not url.strip(' \"\'').startswith('#') for url in re.findall(r'url\(([^)]+)\)', value, re.I)):
                raise AssetUnavailable('External SVG resources are forbidden.')
        if element.tag.endswith('}style') and element.text:
            if '@import' in element.text.lower() or any(not url.strip(' \"\'').startswith('#') for url in re.findall(r'url\(([^)]+)\)', element.text, re.I)):
                raise AssetUnavailable('External SVG styles are forbidden.')
    return tree


def load_asset(key):
    """Recheck bytes at every boundary; no runtime network requests or automatic downloads."""
    try:
        registry = json.loads((ASSETS/'registry.json').read_text('utf-8'))
        item = registry['assets'][key]
        if item['license'] not in LICENSES or item['license_url'] != LICENSES[item['license']]:
            raise AssetUnavailable('The anatomy license is unsupported.')
        if not item['author'] or not item['changes'] or not (item['source_url'].startswith('https://commons.wikimedia.org/wiki/File:') or re.fullmatch(r'https://bioart\.niaid\.nih\.gov/bioart/[0-9]+', item['source_url'])):
            raise AssetUnavailable('The anatomy provenance is incomplete.')
        blobs = []
        for field, hash_field in [('file','sha256'), ('original_file','original_sha256')]:
            path = (ASSETS/item[field]).resolve()
            if not path.is_relative_to(ASSETS.resolve()) or path.stat().st_size > 1800000:
                raise AssetUnavailable('Invalid anatomy resource path or size.')
            raw = path.read_bytes()
            if hashlib.sha256(raw).hexdigest() != item[hash_field]:
                raise AssetUnavailable('An anatomy asset failed its integrity check.')
            blobs.append(raw)
        safe_tree(blobs[0])
        view = list(map(float,safe_tree(blobs[0]).get('viewBox','').split()))
        if len(view) != 4 or not all(math.isfinite(n) for n in view) or not 100 <= view[2] <= 2000 or not 100 <= view[3] <= 2500:
            raise AssetUnavailable('Invalid anatomy drawing dimensions.')
        if len({p['id'] for p in item['structures']}) != len(item['structures']):
            raise AssetUnavailable('Anatomy identifiers must be unique.')
        if not item['structures'] or len(item['structures']) > 40:
            raise AssetUnavailable('Invalid anatomy structure count.')
        for part in item['structures']:
            if not re.fullmatch(r'anatomy-[a-z0-9-]+',part['id']) or not part['label'] or not part['function']:
                raise AssetUnavailable('Invalid anatomy structure metadata.')
            if len(part['region']) != 4 or any(type(n) not in (int,float) or not math.isfinite(n) for n in part['region']) or min(part['region'][2:]) <= 0:
                raise AssetUnavailable('Invalid anatomy highlight region.')
            cx,cy,rx,ry=part['region']
            if not view[0] <= cx-rx <= cx+rx <= view[0]+view[2] or not view[1] <= cy-ry <= cy+ry <= view[1]+view[3]:
                raise AssetUnavailable('The highlight lies outside the source drawing.')
        return deepcopy(item), blobs[0]
    except (OSError, KeyError, TypeError, ValueError) as exc:
        raise AssetUnavailable('No approved detailed asset is ready for this diagram.') from exc


def available(key):
    try:
        import resvg_py
        return load_asset(key)[0]
    except (ImportError, AssetUnavailable):
        return None


def cache_revision():
    """Include registry, drawing and original bytes so edits invalidate cached exports."""
    digest = hashlib.sha256()
    for path in sorted(ASSETS.rglob('*')):
        if path.is_file():
            digest.update(path.relative_to(ASSETS).as_posix().encode())
            digest.update(path.read_bytes())
    return digest.hexdigest()


def _text(parent, x, y, text, size=7, **attrs):
    node = ET.SubElement(parent, '{'+SVG+'}text', dict(x=str(x), y=str(y),
        fill='#172840', style=f'font-family:Arial,sans-serif;font-size:{size}px', **attrs))
    node.text = text


def svg_bytes(root):
    """Serialize an inline-compatible SVG without changing global XML state."""
    raw = ET.tostring(root, encoding='utf-8', xml_declaration=True)
    binding = re.search(rb'xmlns:(\w+)="http://www.w3.org/2000/svg"', raw)
    if binding:
        prefix = binding[1]
        raw = raw.replace(binding[0], b'xmlns="http://www.w3.org/2000/svg"')
        raw = re.sub(rb'(<\/?)'+prefix+rb':', rb'\1', raw)
    return raw


def render_one(key, highlights, *,detail='advanced',show_labels=True):
    import resvg_py
    from .rendering import RenderedVisual

    item, raw = load_asset(key)
    if key=='brain':
        from .brain_lateral_rendering import render_lateral
        return render_lateral(item,raw,highlights,detail,show_labels)
    from .anatomy_atlas import LEVELS
    if detail not in LEVELS or type(show_labels) is not bool:raise AssetUnavailable('Invalid atlas display settings.')
    item['structures']=[p for p in item['structures'] if LEVELS.index(p.get('detail','basic'))<=LEVELS.index(detail)]
    root = safe_tree(raw)
    label_midpoint=float(root.get('viewBox').split()[2])/2
    if key in ('brain','brain_sagittal'):
        vx,vy,vw,vh=map(float,root.get('viewBox').split())
        root.set('viewBox',f'{vx} {vy} {vw+180} {vh}')
    visible={p['label'] for p in item['structures']}
    for parent in root.iter():
        for node in list(parent):
            if node.get('id','').startswith('asset-label-'):
                label_node=node.find('{'+SVG+'}text')
                text=''.join(label_node.itertext()).strip() if label_node is not None else ''
                if key.startswith('brain') or not show_labels or text not in visible:parent.remove(node)
    if key.startswith('brain') and show_labels:
        _,_,vw,vh=map(float,root.get('viewBox').split())
        for side in ('left','right'):
            entries=sorted([p for p in item['structures'] if ('left' if p['region'][0]<label_midpoint else 'right')==side],key=lambda p:p['region'][1])
            for index,p in enumerate(entries):
                y=38+(vh-70)*index/max(1,len(entries)-1);x=5 if side=='left' else vw-153
                ex=150 if side=='left' else vw-158;cx,cy,_,_=p['region']
                group=ET.SubElement(root,'{'+SVG+'}g',{'id':'atlas-label-'+p['id']})
                ET.SubElement(group,'{'+SVG+'}polyline',dict(points=f'{ex},{y-3} {cx},{cy}',fill='none',stroke='#496579',**{'stroke-width':'.65'}))
                for line_index,line in enumerate(textwrap.wrap(p['label'],width=29)):
                    _text(group,x,y+10*line_index,line,size=8)
    x, y, width, height = map(float, root.get('viewBox').split())
    if not 100 <= width <= 2000 or not 100 <= height <= 2500:
        raise AssetUnavailable('The anatomy drawing has unsupported dimensions.')
    # Prefix source IDs before adding our own stable structure identifiers.
    names = {e.get('id'): 'source-'+key+'-'+e.get('id') for e in root.iter() if e.get('id')}
    for node in root.iter():
        for name, value in list(node.attrib.items()):
            if name == 'id':
                node.set(name, names[value])
            elif name.endswith('href') and value.startswith('#'):
                node.set(name, '#'+names.get(value[1:], value[1:]))
            elif 'url(#' in value:
                node.set(name, re.sub(r'url\(#([^)]*)\)', lambda m: 'url(#'+names.get(m[1],m[1])+')', value))
    # Reserve space for wrapped credits even on narrow source drawings.
    foot = height + (155 if key == 'heart' else 110)
    root.set('viewBox', f'{x} {y} {width} {foot}')
    root.set('width', str(int(width)))
    root.set('height', str(int(foot)))
    background = ET.Element('{'+SVG+'}rect', dict(x=str(x), y=str(y), width=str(width), height=str(foot), fill='white'))
    root.insert(0, background)
    for structure in item['structures']:
        group = ET.SubElement(root, '{'+SVG+'}g', {'id':structure['id'], 'data-anatomical-label':structure['label']})
        ET.SubElement(group, '{'+SVG+'}title').text = structure['label'] + '. ' + structure['function']
        cx, cy, rx, ry = structure['region']
        selected = structure['label'] in highlights
        from .highlight_style import HIGHLIGHT,HIGHLIGHT_FILL
        if selected:
            ET.SubElement(group, '{'+SVG+'}ellipse', dict(cx=str(cx), cy=str(cy), rx=str(rx), ry=str(ry),
                fill='none',stroke='white',**{'stroke-width':'7','stroke-opacity':'1','pointer-events':'none'}))
        ET.SubElement(group, '{'+SVG+'}ellipse', dict(cx=str(cx), cy=str(cy), rx=str(rx), ry=str(ry),
            fill=HIGHLIGHT_FILL, **{'fill-opacity':'.23' if selected else '0', 'stroke':HIGHLIGHT,
            'stroke-width':'4', 'stroke-opacity':'1' if selected else '0', 'pointer-events':'all'}))
    # Source paths may extend beyond their original viewBox. Keep credits clear.
    ET.SubElement(root, '{'+SVG+'}rect', dict(x=str(x),y=str(y+height),width=str(width),height=str(foot-height),fill='white'))
    footer = ET.SubElement(root, '{'+SVG+'}g', {'id':'anatomy-'+key+'-attribution'})
    _text(footer, x+6, y+height+13, 'Region halos identify structures; they are not precise tissue boundaries.', size=6.5)
    line_y = y+height+25
    if key == 'heart':
        routes = [
            'Systemic veins → right atrium → tricuspid valve → right ventricle → pulmonary valve → pulmonary arteries → lungs.',
            'Lungs → pulmonary veins → left atrium → mitral valve → left ventricle → aortic valve → aorta → body.',
            'Blue indicates lower-oxygen pathways; pulmonary arteries are blue. Blood itself is never blue.',
        ]
        for route in routes:
            _text(footer, x+6, line_y, route, size=6.1)
            line_y += 10
    selected_names = ', '.join(label for label in highlights if label in {p['label'] for p in item['structures']})
    if selected_names:
        for line in textwrap.wrap('Highlighted: '+selected_names,width=int(width/4.5)):
            _text(footer, x+6, line_y, line, size=7)
            line_y += 11
    for line in textwrap.wrap(f"{item['title']} — {item['author']} — {item['license']}. Modified by {NAME}: region halos, credit footer and sanitization.", width=int(width/4.5)):
        _text(footer, x+6, line_y, line, size=6)
        line_y += 9
    _text(footer, x+6, line_y, item['license_url'], size=6)
    line_y += 9
    # Source metadata travels with both downloadable formats as a visible credit or SVG metadata.
    _text(footer, x+6, line_y, item['source_url'], size=5.2)
    ET.SubElement(root, '{'+SVG+'}metadata', {'id':'anatomy-provenance-'+key}).text = json.dumps(
        {k:item[k] for k in ('title','author','source_url','license','license_url','changes','sha256')})
    svg = svg_bytes(root)
    safe_tree(svg)
    png = resvg_py.svg_to_bytes(svg_string=svg.decode('utf-8'), width=1300, background='white')
    facts = dict(labels=[p['label'] for p in item['structures']], functions={p['label']:p['function'] for p in item['structures']},
        related={p['label']:p['related'] for p in item['structures']}, quality=item.get('quality','licensed_detailed_illustration'),
        attribution={k:item[k] for k in ('title','author','source_url','license','license_url','changes')},
        review='source_and_regions_visually_checked_educator_pending')
    regions={p['id']:[p['region'][0]-p['region'][2],p['region'][1]-p['region'][3],2*p['region'][2],2*p['region'][3]] for p in item['structures']}
    return RenderedVisual(png, svg, 1, {key:facts},regions)
