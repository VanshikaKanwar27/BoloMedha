"""Text-only follow-ups for the public BoloMedha demo."""
import hashlib
import streamlit as st
from answer_speech import answer_text
def _set_question(text):
    st.session_state["question_input"] = text
    st.session_state["bm_input_language"] = "en"
def show_followup(previous_question, answer, displayed_text=None):
    shown = displayed_text or answer_text(answer)
    repeat_key = hashlib.sha256(
        (previous_question + "\0" + shown).encode("utf-8")
    ).hexdigest()
    def submit(text=None):
        if text is None:
            text = st.session_state.get("bm_followup_input", "")
        if text.strip().casefold().rstrip(".!?") in (
            "repeat", "repeat the answer", "repeat that",
            "say that again", "repeat answer"
        ):
            st.session_state["bm_repeat_answer"] = repeat_key
            return
        question = text.strip()
        if not question or len(question) > 1800:
            st.session_state["bm_followup_error"] = (
                "Enter a follow-up under 1,800 characters."
            )
            return
        st.session_state.pop("bm_followup_error", None)
        st.session_state["bm_pending_followup"] = True
        _set_question(question)
        st.session_state["bm_regenerate_requested"] = True
    with st.expander("Continue learning"):
        st.text_area(
            "Follow-up question",
            key="bm_followup_input",
            max_chars=1800
        )
        st.button(
            "Ask follow-up",
            on_click=submit,
            key="bm_ask_followup"
        )
        st.button(
            "Explain more simply",
            on_click=submit,
            args=("Explain the previous answer more simply.",),
            key="bm_simple_followup"
        )
        st.button(
            "Clarify the explanation",
            on_click=submit,
            args=("Clarify the reasoning in the previous answer.",),
            key="bm_clarify_followup"
        )
        if st.button("Repeat answer", key="bm_repeat_button"):
            st.session_state["bm_repeat_answer"] = repeat_key
        if st.session_state.get("bm_repeat_answer") == repeat_key:
            st.write(shown)
        if st.session_state.get("bm_followup_error"):
            st.warning(st.session_state["bm_followup_error"])
