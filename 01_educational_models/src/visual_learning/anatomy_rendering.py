"""Render original schematic shapes and fixed anatomical labels locally."""
from io import BytesIO
import textwrap
from .anatomy import CATALOG


def _schematic(spec):
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.patches import Ellipse, Polygon
    from .rendering import RenderedVisual
    from .visual_geometry import register,measure

    keys = spec.data['diagrams']
    figure = Figure(figsize=(12, 7 * len(keys)), layout='constrained')
    FigureCanvasAgg(figure)
    axes = figure.subplots(len(keys), 2, squeeze=False, gridspec_kw={'width_ratios': [1, 1.15]})
    facts = {}
    for row, key in enumerate(keys):
        item = CATALOG[key]
        ax, legend = axes[row]
        ax.set(xlim=(-.3, 10), ylim=(-.3, 10), aspect='equal', title='SIMPLIFIED DIAGRAM: '+item['title'])
        ax.axis('off')
        legend.axis('off')
        if key == 'heart':
            ax.add_patch(Polygon([[4.7, 1.2], [1.1, 4.6], [1.1, 7.3], [2.8, 8.5],
                                  [4.7, 7.8], [6.7, 8.5], [8.5, 7.3], [8.1, 4.7]],
                                 facecolor='#fff2f0', edgecolor='#b66e6e', linewidth=1.3))
        if key == 'digestive':
            # A continuous tract joins the schematic organ regions. Accessory ducts are omitted.
            for xs, ys in [([4.5, 5.7], [6.6, 6.6]), ([5.7, 6.6, 6.6, 3], [5.2, 4.6, 4, 4]),
                           ([4.5, 4.5, 2.2, 2.2], [2.2, 1.8, 1.8, 2])]:
                ax.plot(xs, ys, color='#315785', lw=3)
        centers = []
        for index, p in enumerate(item['parts']):
            color = '#f8c94e' if p['label'] in spec.data['highlights'] else '#dbe7f4'
            coords = p['coordinates']
            if p['shape'] == 'ellipse':
                x, y, width, height = coords
                register(ax.add_patch(Ellipse((x, y), width, height, facecolor=color, edgecolor='#243b53', lw=2)),f'anatomy_{key}_{index}')
            elif p['shape'] == 'polygon':
                register(ax.add_patch(Polygon(coords, facecolor=color, edgecolor='#243b53', lw=2)),f'anatomy_{key}_{index}')
                x = sum(c[0] for c in coords) / len(coords)
                y = sum(c[1] for c in coords) / len(coords)
            else:
                # A None pair marks a gap between paired, disconnected structures.
                register(ax.plot([c[0] for c in coords], [c[1] for c in coords], color='#d09c17' if p['label'] in spec.data['highlights'] else '#315785', lw=5, solid_capstyle='round')[0],f'anatomy_{key}_{index}')
                x, y = coords[0]
            centers.append((x, y))
            marker = {
                ('eye', 'Sclera'): (4.7, 8),
                ('kidney', 'Renal cortex'): (2.1, 6.7),
                ('nephron', 'Bowman’s capsule'): (1, 8),
                ('neuron', 'Cell body (soma)'): (2, 5.5),
                ('ear', 'Tympanic membrane'): (3.7, 4.3),
                ('ear', 'Ossicles'): (4.4, 5.8),
            }.get((key, p['label']))
            if marker is not None:
                x, y = marker
            ax.text(x, y, str(index + 1), ha='center', va='center', fontsize=10,
                    bbox=dict(boxstyle='circle,pad=.18', fc='white', ec='#243b53'), zorder=10)
        for a, b in item['links']:
            start, end = centers[a], centers[b]
            ax.annotate('', xy=end, xytext=start, arrowprops=dict(arrowstyle='->', color='#ac4545', lw=2, shrinkA=24, shrinkB=24))
        for index, p in enumerate(item['parts']):
            y = .97 - index * .108
            legend.text(0, y, f"{index+1}. {p['label']}", weight='bold', fontsize=10, va='top')
            legend.text(0, y-.035, textwrap.fill(p['function'], 62), fontsize=9, va='top')
        ax.text(.02, -.04, textwrap.fill(item['view'], 65), transform=ax.transAxes, fontsize=9, va='top')
        facts[key] = dict(labels=[p['label'] for p in item['parts']], functions={p['label']: p['function'] for p in item['parts']}, links=item['links'], quality='simplified_schematic', review='source_checked_educator_pending')
    targets=[f'anatomy_{key}_{i}' for key in keys for i,p in enumerate(CATALOG[key]['parts']) if p['label'] in spec.data['highlights']]
    regions=measure(figure,targets)
    png, svg = BytesIO(), BytesIO()
    figure.savefig(png, format='png', dpi=120)
    figure.savefig(svg, format='svg')
    figure.clear()
    return RenderedVisual(png.getvalue(), svg.getvalue(), 1, facts,regions)


def render(spec,*,highlight_by_diagram=None):
    """Use approved local drawings; retain the original explicit schematic fallback."""
    from .detailed_anatomy import available, render_one, AssetUnavailable, SVG, svg_bytes
    from .specs import VisualSpec, VisualError
    from .rendering import RenderedVisual
    from PIL import Image
    import xml.etree.ElementTree as ET
    import re
    outputs = []
    for key in spec.data['diagrams']:
        labels = spec.data['highlights'] if highlight_by_diagram is None else highlight_by_diagram.get(key,[])
        if available(key):
            try:
                outputs.append(render_one(key, labels,detail=spec.data.get('detail','advanced'),show_labels=spec.data.get('labels',True)))
                continue
            except (AssetUnavailable, RuntimeError, ValueError):
                pass
        if not CATALOG[key]['parts']:
            raise VisualError('The detailed '+key+' asset is unavailable; no anatomy will be invented.')
        fallback_labels = {p['label'] for p in CATALOG[key]['parts']}
        unavailable = [p for p in labels if p not in fallback_labels and len(spec.data['diagrams']) == 1]
        if unavailable:
            raise VisualError('The detailed asset is unavailable; the simplified fallback cannot highlight '+', '.join(unavailable)+'.')
        fallback = VisualSpec.create('anatomy', spec.title, spec.caption,
            dict(diagrams=[key], highlights=[p for p in labels if p in fallback_labels]))
        outputs.append(_schematic(fallback))
    if len(outputs) == 1:
        return outputs[0]
    images = [Image.open(BytesIO(out.png)).convert('RGB') for out in outputs]
    target_width = 1300
    images = [im.resize((target_width, round(im.height*target_width/im.width))) for im in images]
    canvas = Image.new('RGB', (target_width, sum(im.height for im in images)), 'white')
    root = ET.Element('{'+SVG+'}svg', dict(viewBox=f'0 0 {canvas.width} {canvas.height}', width=str(canvas.width), height=str(canvas.height)))
    offset = 0
    facts = {}
    regions = {}
    for index, (im, out) in enumerate(zip(images, outputs)):
        canvas.paste(im, (0, offset))
        node = ET.fromstring(out.svg)
        vx,vy,vw,vh=map(float,node.get('viewBox').split())
        for name,(x,y,width,height) in out.regions.items():
            regions[name]=[(x-vx)*im.width/vw,(y-vy)*im.height/vh+offset,width*im.width/vw,height*im.height/vh]
        ids = {e.get('id'):f'panel{index}-'+e.get('id') for e in node.iter() if e.get('id')}
        for element in node.iter():
            for attr, value in list(element.attrib.items()):
                if attr == 'id': element.set(attr, ids[value])
                elif attr.endswith('href') and value.startswith('#'): element.set(attr, '#'+ids.get(value[1:],value[1:]))
                elif 'url(#' in value: element.set(attr, re.sub(r'url\(#([^)]*)\)', lambda m:'url(#'+ids.get(m[1],m[1])+')',value))
        node.attrib.update(x='0', y=str(offset), width=str(im.width), height=str(im.height))
        root.append(node)
        facts.update(out.facts)
        offset += im.height
    png = BytesIO()
    canvas.save(png, format='PNG')
    return RenderedVisual(png.getvalue(), svg_bytes(root), 1, facts,regions)
