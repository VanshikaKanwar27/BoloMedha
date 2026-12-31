import streamlit as st
from multilingual.streamlit_ui import canonical_question
from multilingual.config import LanguagePreferences
q,ready=canonical_question(st,'12 V और 4 ohm के लिए धारा निकालो।',LanguagePreferences(input_language='hi'))
st.write('READY='+str(ready))
