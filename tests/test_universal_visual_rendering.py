"""Actual geometry, unchanged scientific facts and both export formats."""
from functools import lru_cache
from io import BytesIO
import xml.etree.ElementTree as ET
from PIL import Image
import pytest
from visual_learning.interaction_rendering import render_interactive,focused_svg
from visual_learning.visual_elements import build_context
from visual_learning.specs import VisualError
from test_universal_visual_commands import DATA,spec


@pytest.mark.parametrize('kind',sorted(DATA))
def test_every_registered_target_has_actual_geometry_and_exports(kind):
    s=spec(kind);context=build_context(s);plain=render_interactive(s)
    assert all(t in plain.regions for e in context.elements for t in e.targets)
    marked=render_interactive(s,selected=(context.elements[0].id,))
    assert marked.facts==plain.facts
    with Image.open(BytesIO(marked.png)) as image:image.verify()
    root=ET.fromstring(marked.svg)
    assert root.tag.endswith('}svg')
    for x,y,w,h in marked.regions.values():assert min(w,h)>0
    focused=ET.fromstring(focused_svg(marked,context,(context.elements[0].id,)))
    assert focused.get('viewBox')!=root.get('viewBox')
    assert b'<script' not in marked.svg and b'foreignObject' not in marked.svg


def test_zoom_cannot_use_a_previous_visual_context():
    s=spec('circuit');rendered=render_interactive(s);other=build_context(spec('function'))
    with pytest.raises(VisualError):focused_svg(rendered,other,(other.elements[0].id,))
    with pytest.raises(VisualError):render_interactive(s,selected=('invented:target',))


def test_r1_highlight_retains_circuit_values_and_only_marks_its_geometry():
    s=spec('circuit');r=render_interactive(s,selected=('main:resistor_0',))
    assert r.facts['equivalent_resistance']==2 and r.facts['total_current']==6
    assert r.facts['currents']==[2,4]
    assert r.regions['resistor_0']!=r.regions['resistor_1']


@pytest.mark.parametrize('diagram',['brain','digestive','respiratory','skeletal','circulatory','kidney','nephron','neuron','eye','ear','nervous','heart'])
def test_all_existing_anatomy_regions_reused_without_new_coordinates(diagram):
    s=spec('anatomy',diagrams=[diagram]);context=build_context(s)
    r=render_interactive(s,selected=(context.elements[0].id,))
    assert diagram in r.facts
    assert all(t in r.regions for e in context.elements for t in e.targets)


def test_multi_anatomy_selection_stays_in_its_panel():
    s=spec('anatomy',diagrams=['brain','nervous']);context=build_context(s)
    target=next(e for e in context.elements if e.visual_id=='brain' and e.name=='Brainstem')
    r=render_interactive(s,selected=(target.id,))
    # Mapped selections target one panel, even where labels overlap.
    assert r.regions[target.targets[0]][1]<r.regions[next(e.targets[0] for e in context.elements if e.visual_id=='nervous')][1]
