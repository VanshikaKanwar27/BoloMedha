from pathlib import Path
D=Path(r'C:\Users\vansh\Documents\Codex\robovaani-model-research')
p=D/'01_educational_models/src/ui_design/styles.css'
text=p.read_text('utf-8')
text+='''
/* Native Streamlit header icons otherwise retain their light-theme colour. */
button[kind="headerNoPadding"] [data-testid="stIconMaterial"],
[data-testid="stTooltipIcon"] {color:var(--bm-muted)!important;}
[data-testid="stTooltipIcon"] svg {fill:var(--bm-muted);}
[data-testid="stCheckbox"] label,[data-testid="stRadio"] label {min-height:44px;align-items:center;}
[data-baseweb="select"]>div {min-height:44px;}
'''
p.write_text(text,encoding='utf-8')
print('Fixed native dark navigation contrast and expanded native choice target sizes.')
