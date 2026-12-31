"""Browser fixture: native rendering of saved real answers; never calls models."""
import json
import sys
from pathlib import Path

import streamlit as st

BASE = Path(__file__).resolve().parents[2] / '01_educational_models'
sys.path.insert(0, str(BASE / 'src'))
from ui_components import show_answer, show_classification

st.set_page_config(page_title='RoboVaani formula verification', layout='centered')
st.title('RoboVaani formula verification')
pointer = BASE / 'results/presentation/live_latest.json'
if pointer.exists():
    run = BASE / json.loads(pointer.read_text(encoding='utf-8'))['run']
    subject = st.selectbox('Saved real subject example', ['Physics', 'Chemistry', 'Mathematics', 'Biology', 'Computer Science'])
    targeted = BASE / 'results/presentation/targeted_latest.json'
    if targeted.exists():
        candidate = BASE / json.loads(targeted.read_text(encoding='utf-8'))['run']
        if (candidate / (subject.replace(' ', '_') + '.json')).exists():
            run = candidate
    example = json.loads((run / (subject.replace(' ', '_') + '.json')).read_text(encoding='utf-8'))
    st.caption('Saved real Ollama output rendered through the production UI components. No inference occurs on this page.')
    st.write(example['question'])
    show_classification(example['result']['classification'])
    show_answer(example['result']['answer'])
else:
    st.info('Run test_presentation_live.py first to create the saved real examples.')
