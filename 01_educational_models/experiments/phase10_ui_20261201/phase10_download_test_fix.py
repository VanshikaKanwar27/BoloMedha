from pathlib import Path
import ast,shutil,re
D=Path(r'C:\Users\vansh\Documents\Codex\robovaani-model-research')
E=D/'01_educational_models/experiments/phase10_ui_20261201'
helper='''"""Assert the visual export contract independently of other download features."""
def assert_visual_downloads(app):
    buttons=[b for b in app.get('download_button') if (b.key or '').startswith(('visual_png_','visual_svg_'))]
    assert len(buttons)==2, 'Expected exactly two visual export controls'
    assert {b.label for b in buttons}=={'Download visual PNG','Download visual SVG'}, 'Both visual formats must remain available'
    return True
'''
(D/'tests/ui_assertions.py').write_text(helper,encoding='utf-8')
names=['test_visual_learning.py','test_organic_visuals.py','test_multimodal.py','test_curriculum_rag.py','test_anatomy_voice_ui.py','test_anatomy_ray_optics.py','test_anatomy_teaching.py']
changes={}
for name in names:
 p=D/'tests'/name;text=p.read_text('utf-8')
 backup=E/'baseline_tests'/name;backup.parent.mkdir(exist_ok=True);shutil.copyfile(p,backup)
 tree=ast.parse(text);i=0
 if tree.body and isinstance(tree.body[0],ast.Expr) and isinstance(tree.body[0].value,ast.Constant) and isinstance(tree.body[0].value.value,str):i=tree.body[0].end_lineno
 for node in tree.body:
  if isinstance(node,ast.ImportFrom) and node.module=='__future__':i=max(i,node.end_lineno)
 lines=text.splitlines(keepends=True);lines.insert(i,'from ui_assertions import assert_visual_downloads\n');text=''.join(lines)
 text,n=re.subn(r"len\(app\.get\('download_button'\)\)\s*==\s*2",'assert_visual_downloads(app)',text)
 assert n,name
 p.write_text(text,encoding='utf-8');changes[name]=n
for name in ('broad_regression.xml','broad_regression.log','broad_regression_run.json'):
 shutil.copyfile(E/name,E/('initial_'+name))
print('Scoped visual-export assertions, retaining both required formats:',changes)
