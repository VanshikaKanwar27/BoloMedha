import streamlit as st
from multilingual.streamlit_ui import canonical_question,localized_explanation
from multilingual.config import LanguagePreferences
p=LanguagePreferences(input_language='hi',explanation_language='hi')
q,ready=canonical_question(st,'x^2-4=0 के मूल निकालो।',p)
st.write('READY='+str(ready))
st.session_state.setdefault('answer',dict(concept='Roots',steps=['Factorize.'],final_answer='-2 and 2',uncertainty='',status='ok'))
localized_explanation(st,st.session_state['answer'],p)
