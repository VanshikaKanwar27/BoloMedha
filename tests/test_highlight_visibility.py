"""Visible selections preserve data and clear back to the original pixels."""
from io import BytesIO
import numpy as np
from PIL import Image,ImageChops
import pytest
from visual_learning.interaction_rendering import render_interactive
from visual_learning.visual_elements import build_context
from visual_learning.visual_geometry import register,measure
from visual_learning.highlight_style import HIGHLIGHT
from test_universal_visual_commands import DATA,spec


@pytest.mark.parametrize('kind',sorted(DATA))
def test_all_visual_kinds_have_visible_highlights_and_clear_restores_original(kind):
    s=spec(kind);context=build_context(s)
    target=next(e for e in context.elements if e.id=='main:vertices_0') if kind=='function' else context.elements[0]
    plain=render_interactive(s);marked=render_interactive(s,selected=(target.id,));cleared=render_interactive(s,selected=())
    assert plain.facts==marked.facts==cleared.facts
    before=Image.open(BytesIO(plain.png)).convert('RGB')
    after=Image.open(BytesIO(marked.png)).convert('RGB')
    reset=Image.open(BytesIO(cleared.png)).convert('RGB')
    assert before.size==after.size==reset.size
    assert ImageChops.difference(before,after).getbbox() is not None
    assert ImageChops.difference(before,reset).getbbox() is None
    assert b'<svg' in marked.svg and marked.regions[target.targets[0]]


def test_matplotlib_markers_curves_and_clear_keep_exact_data_labels_and_axes():
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    fig=Figure();FigureCanvasAgg(fig);ax=fig.subplots()
    line=register(ax.plot([-2,0,2],[0,-4,0],lw=2,label='y=x^2-4')[0],'curve')
    point=register(ax.scatter([0],[-4],s=36,c='purple'),'vertex')
    label=ax.annotate('vertex (0, -4)',(0,-4),xytext=(5,-18),textcoords='offset points')
    unselected=register(ax.scatter([2],[0],s=20),'other_point')
    label_style=(label.get_zorder(),label.get_path_effects());other_z=unselected.get_zorder()
    ax.set(xlim=(-5,5),ylim=(-6,6),xlabel='x',ylabel='y')
    original=(line.get_color(),line.get_linewidth(),point.get_sizes().copy(),point.get_edgecolor().copy(),line.get_zorder(),point.get_zorder(),point.get_path_effects(),line.get_path_effects())
    data=line.get_xydata().copy();offsets=point.get_offsets().copy();limits=(ax.get_xlim(),ax.get_ylim())
    measure(fig,['curve','vertex'])
    assert line.get_color()==HIGHLIGHT and line.get_linewidth()>=4.5
    assert min(point.get_sizes())>=180 and len(point.get_path_effects())>=2
    assert np.array_equal(line.get_xydata(),data) and np.array_equal(point.get_offsets(),offsets)
    assert (ax.get_xlim(),ax.get_ylim())==limits and label.get_text()=='vertex (0, -4)'
    assert label.get_zorder()>point.get_zorder()>line.get_zorder()
    assert unselected.get_zorder()>line.get_zorder()
    measure(fig,[])
    assert (line.get_color(),line.get_linewidth(),line.get_zorder(),point.get_zorder())==(original[0],original[1],original[4],original[5])
    assert np.array_equal(point.get_sizes(),original[2]) and np.array_equal(point.get_edgecolor(),original[3])
    assert point.get_path_effects()==original[6] and line.get_path_effects()==original[7]
    assert (label.get_zorder(),label.get_path_effects())==label_style and unselected.get_zorder()==other_z


def test_repeated_measure_does_not_accumulate_size_or_stroke_and_switch_restores():
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    fig=Figure();FigureCanvasAgg(fig);ax=fig.subplots()
    left=register(ax.scatter([0],[0],s=28),'left');right=register(ax.plot([0,1],[0,1],lw=2)[0],'right')
    second=register(ax.scatter([1],[0],s=22),'second')
    second_edge=second.get_edgecolor().copy()
    measure(fig,['left']);size=left.get_sizes().copy()
    measure(fig,['left']);assert np.array_equal(left.get_sizes(),size)
    measure(fig,['right']);assert list(left.get_sizes())==[28] and right.get_linewidth()>=4.5
    measure(fig,['second']);assert min(second.get_sizes())>=180
    measure(fig,[]);assert right.get_linewidth()==2
    assert list(second.get_sizes())==[22] and np.array_equal(second.get_edgecolor(),second_edge)


@pytest.mark.parametrize('key',['heart','ear','nervous'])
def test_detailed_anatomy_keeps_verified_regions_and_uses_contrasting_halo(key):
    import xml.etree.ElementTree as ET
    s=spec('anatomy',diagrams=[key]);context=build_context(s);target=context.elements[0]
    plain=ET.fromstring(render_interactive(s).svg);marked=ET.fromstring(render_interactive(s,selected=(target.id,)).svg)
    def group(root):return next(n for n in root.iter() if n.get('id')==target.targets[0])
    old=list(group(plain))[-1];new=list(group(marked))[-1]
    assert all(old.get(k)==new.get(k) for k in ('cx','cy','rx','ry'))
    assert new.get('stroke')==HIGHLIGHT and float(new.get('stroke-width'))>=4
    assert float(new.get('fill-opacity'))>.13
    assert len(list(group(marked)))==len(list(group(plain)))+1


def test_molecular_double_bond_selection_preserves_chemistry_and_atom_ids():
    s=spec('molecule',molecules=['ethene']);context=build_context(s)
    double=next(e for e in context.elements if e.name.startswith('Double bond'))
    plain=render_interactive(s);marked=render_interactive(s,selected=(double.id,))
    assert plain.facts==marked.facts and marked.regions.keys()==plain.regions.keys()
    assert plain.png!=marked.png and b'bond-' in marked.svg
