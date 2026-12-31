from pathlib import Path
from unittest.mock import Mock
import pytest
from branding import NAME,FULL_TITLE,DESCRIPTION,TAGLINE,download_name

def test_official_identity_and_export_names():
 assert NAME=='BoloMedha' and FULL_TITLE==NAME+': '+DESCRIPTION
 assert TAGLINE=='Speak. Explore. Understand.'
 assert download_name('anatomy','svg')=='BoloMedha_anatomy.svg'
 with pytest.raises(ValueError):download_name('../bad','png')

def test_both_app_identities():
 from streamlit.testing.v1 import AppTest
 import answer_generator
 root=Path(answer_generator.__file__).parent
 for script,title in [('unified_classifier_app.py','BoloMedha'),('annotation_dashboard.py','BoloMedha educator review')]:
  app=AppTest.from_file(str(root/script)).run(timeout=60)
  assert not app.exception and any(t.value==title for t in app.title)
  assert app.get('main')[0] is not None

def test_new_exports_and_physics_reference():
 from answer_generator import generate_answer_result
 from visual_learning import build_visual
 from visual_learning.rendering import render_visual
 c=Mock();c.generate.side_effect=AssertionError('Use validated local calculation')
 r=generate_answer_result('Draw the parallel circuit of 6 ohm and 3 ohm resistors across a 12 V power supply.','Physics',client=c,prefer_local=True)
 assert r['status']=='ok';c.generate.assert_not_called()
 v=build_visual('Draw the human brain.');image=render_visual(v.spec)
 assert b'BoloMedha' in image.svg and b'Modified by RoboVaani:' not in image.svg
 assert image.png.startswith(b'\x89PNG')


def test_brand_cache_refresh_keeps_existing_interaction_identity(monkeypatch):
 from unittest.mock import MagicMock
 import hashlib
 from visual_learning import streamlit_ui as ui
 from visual_learning import visual_interaction_ui as commands
 from visual_learning.engine import VISUAL_REVISION
 from visual_learning.highlight_style import HIGHLIGHT_REVISION
 display=MagicMock()
 display.slider.return_value=100
 display.columns.return_value=[MagicMock(),MagicMock()]
 monkeypatch.setattr(ui,'st',display)
 controls=MagicMock(return_value=dict(selected=(),zoom=(),reset_zoom=False))
 monkeypatch.setattr(commands,'controls',controls)
 question='Draw the parallel circuit of 6 ohm and 3 ohm resistors across 12 V.'
 ui.show_visual_explanation(question,{})
 controls.assert_called_once()
 old_key=hashlib.sha256((question+VISUAL_REVISION).encode()).hexdigest()[:16]+'_'+(VISUAL_REVISION+HIGHLIGHT_REVISION)[-12:]
 assert controls.call_args.args[1]==old_key
 png=display.columns.return_value[0].download_button
 assert png.call_args.kwargs['file_name']=='BoloMedha_circuit.png'
