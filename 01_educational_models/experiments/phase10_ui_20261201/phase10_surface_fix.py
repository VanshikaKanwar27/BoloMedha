from pathlib import Path
D=Path(r'C:\Users\vansh\Documents\Codex\robovaani-model-research')
p=D/'01_educational_models/src/ui_design/styles.css'
text=p.read_text('utf-8')+'''
/* Expanded/hovered native surfaces must use the active palette as well. */
[data-testid="stExpander"] summary {background:var(--bm-surface)!important;color:var(--bm-text)!important;}
[data-testid="stExpander"] summary [data-testid="stIconMaterial"] {color:var(--bm-muted)!important;}
[data-testid="stFileUploaderDropzone"] {background:var(--bm-code);color:var(--bm-text);border-color:var(--bm-border);}
@media (min-width:641px) and (max-width:1000px) {
 .st-key-bm_subject_cards [data-testid="stHorizontalBlock"]>[data-testid="stColumn"] {flex:1 1 calc(33.333% - 12px);min-width:0;}
}
'''
p.write_text(text,encoding='utf-8')
p=D/'01_educational_models/src/ui_design/components.py';text=p.read_text('utf-8')
target="  with st.expander('Recent prompts · this session'):\n"
text=text.replace(target,target+"   st.caption('Session only. Responses may be lost on disconnect or restart; save an explanation to keep it.')\n")
p.write_text(text,encoding='utf-8')
print('Fixed expanded dark surfaces, balanced tablet cards, and disclosed session-only response retention.')
