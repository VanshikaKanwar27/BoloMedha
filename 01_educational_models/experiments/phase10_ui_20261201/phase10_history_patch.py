from pathlib import Path
D=Path(r'C:\Users\vansh\Documents\Codex\robovaani-model-research')
p=D/'01_educational_models/src/ui_design/components.py';text=p.read_text('utf-8')
start=text.index("  with st.expander('Recent prompts · this session'):")
end=text.index('  st.divider()',start)
block=text[start:end];text=text[:start]+text[end:]
pos=text.index('\ndef identity(')
text=text[:pos]+'\ndef recent_prompts(st):\n with st.sidebar:\n'+block+'\n'+text[pos:]
p.write_text(text,encoding='utf-8')
p=D/'01_educational_models/src/unified_classifier_app.py';text=p.read_text('utf-8').replace('    design.footer(st)','    design.recent_prompts(st)\n    design.footer(st)');p.write_text(text,encoding='utf-8')
print('Recent prompts now render after submission, so newly submitted questions appear immediately.')
