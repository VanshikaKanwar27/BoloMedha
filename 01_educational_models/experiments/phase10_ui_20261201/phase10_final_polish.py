from pathlib import Path
import shutil
D=Path(r'C:\Users\vansh\Documents\Codex\robovaani-model-research')
E=D/'01_educational_models/experiments/phase10_ui_20261201'
R=Path(__file__).parent
if (R/'phase10_workspace_light.jpg').exists():shutil.copyfile(R/'phase10_workspace_light.jpg',E/'initial_workspace_light.jpg')
p=D/'01_educational_models/src/ui_design/styles.css'
text=p.read_text('utf-8');text=text.replace('[data-testid="stTooltipIcon"] svg {fill:var(--bm-muted);}','[data-testid="stTooltipIcon"] svg {fill:none;color:var(--bm-muted);}')
p.write_text(text,encoding='utf-8')
p=D/'01_educational_models/src/ui_design/components.py';text=p.read_text('utf-8')
text=text.replace(" if not question.strip():return\n recent=", " if not isinstance(question,str) or len(question)>4000 or not question.strip():return\n recent=")
p.write_text(text,encoding='utf-8')
p=D/'tests/test_phase10_ui.py';text=p.read_text('utf-8')
text=text.replace(" assert len(state['bm_recent_prompts'])==8 and state['bm_recent_prompts'][0]=='Question 11'", " assert len(state['bm_recent_prompts'])==8 and state['bm_recent_prompts'][0]=='Question 11'\n prior=state['bm_recent_prompts'][:]\n remember(state,'x'*4001)\n assert state['bm_recent_prompts']==prior")
p.write_text(text,encoding='utf-8')
print('Restored outlined help icons and bounded session-history entry length without changing question processing.')
