from pathlib import Path
D=Path(r'C:\Users\vansh\Documents\Codex\robovaani-model-research')
p=D/'01_educational_models/src/ui_design/styles.css';text=p.read_text('utf-8')
text+='''
/* Keep native copy discoverable on touch and keyboard; do not require hover. */
.st-key-bm_solution_panel [data-testid="stCode"] button[kind="elementToolbar"] {
 visibility:visible!important;opacity:1!important;pointer-events:auto;
 color:var(--bm-text)!important;background:var(--bm-surface)!important;
}
.st-key-bm_solution_panel [data-testid="stCode"] pre {padding-top:3.2rem!important;}
'''
p.write_text(text,encoding='utf-8')
print('Made the native copy action persistently visible inside explanation exports.')
