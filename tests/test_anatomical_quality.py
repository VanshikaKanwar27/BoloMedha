import xml.etree.ElementTree as ET
from io import BytesIO
import pytest
from PIL import Image
from visual_learning import build_visual
from visual_learning.anatomy_atlas import views,spec_for,supported_levels
from visual_learning.visual_elements import build_context
from visual_learning.visual_commands import parse_visual_command
from visual_learning.interaction_rendering import render_interactive
from visual_learning.detailed_anatomy import load_asset,SVG
from visual_learning.specs import VisualError

def plate():return spec_for(build_visual('Draw the brain.').spec,'lateral','intermediate')

def test_shaded_source_is_selected_not_newer_schematic():
 assert views()['lateral'][0]=='brain'
 assert supported_levels('brain')==('basic','intermediate')
 with pytest.raises(VisualError,match='Advanced'):spec_for(build_visual('Draw the brain.').spec,'lateral','advanced')
 c=build_context(plate())
 assert not parse_visual_command('Show advanced anatomy',c,'brain').valid
 assert parse_visual_command('Show the sagittal view',c,'brain').valid

def test_no_silent_unmapped_cortical_substitution():
 v=build_visual('Draw the brain and highlight the central sulcus.')
 assert not v.spec and 'not mapped' in v.reason
 v=build_visual('Draw the brain lateral landmark schematic and highlight the central sulcus.')
 assert v.spec.data['diagrams']==['brain_lateral_atlas']
 assert parse_visual_command('Highlight the central sulcus',build_context(v.spec),'brain_lateral_atlas').valid

def test_original_anatomical_paths_and_readable_layout():
 item,raw=load_asset('brain');out=render_interactive(plate())
 old=ET.fromstring(raw).find(".//{"+SVG+"}g[@id='licensed-brain-drawing']")
 new=ET.fromstring(out.svg).find(".//{"+SVG+"}g[@id='nih-shaded-brain-source']")
 assert [e.get('d') for e in old.iter('{'+SVG+'}path')]==[e.get('d') for e in new.iter('{'+SVG+'}path')]
 facts=out.facts['brain'];assert facts['layout']['label_font']>=19
 assert facts['layout']['drawing_box'][2]/facts['layout']['canvas'][0]>.67
 assert max(p['leader_length'] for p in facts['layout']['labels'])<340
 assert Image.open(BytesIO(out.png)).width==1800
 assert item['author'] in ' '.join(ET.fromstring(out.svg).itertext())

def test_multiple_highlights_are_temporary_and_clear_restores_pixels():
 spec=plate();c=build_context(spec);ids=[e.id for e in c.elements if e.name in ('Frontal lobe','Cerebellum')]
 base=render_interactive(spec);marked=render_interactive(spec,selected=ids)
 assert base.png!=marked.png and render_interactive(spec,selected=[]).png==base.png
 regions=[e for e in ET.fromstring(marked.svg).iter() if e.get('data-region-kind')=='approximate-location']
 assert len(regions)==2 and all(e.get('fill-opacity')=='.10' for e in regions)
 assert all(t in marked.regions for e in c.elements for t in e.targets)

def test_missing_shaded_source_never_selects_schematic(monkeypatch):
 import visual_learning.detailed_anatomy as da
 from visual_learning.engine import _build_visual
 original=da.available
 monkeypatch.setattr(da,'available',lambda key:None if key=='brain' else original(key))
 _build_visual.cache_clear()
 v=build_visual('Draw the human brain.')
 assert not v.spec and 'will not be substituted' in v.reason
 _build_visual.cache_clear()
