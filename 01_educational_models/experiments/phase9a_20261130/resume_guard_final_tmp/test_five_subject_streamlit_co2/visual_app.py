import streamlit as st
from visual_learning.streamlit_ui import show_visual_explanation
from visual_learning.specs import VisualSpec
from visual_learning.engine import VisualResult
import visual_learning.streamlit_ui as visual_ui
st.session_state.setdefault("workflow_result",{"answer":{"final_answer":"unchanged"}})
show_visual_explanation("Fixture visual",{"status":"ok"})
