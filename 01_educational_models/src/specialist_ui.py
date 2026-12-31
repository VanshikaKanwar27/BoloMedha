"""Explicit, optional access to the existing specialist tools."""
import streamlit as st

def show_specialist_tools(question, load_classifier):
    from beta_security import request_scope
    from app_security import safe_error
    from ui_components import show_answer, show_classification
    with st.expander("Optional specialist tools"):
        st.caption("Specialist coverage is limited to the original academic subjects.")
        cached = st.session_state.get("bm_specialist_result")
        if cached and cached["question"] != question:
            cached = None
        if st.button("Run specialist analysis", key="bm_specialist_run"):
            try:
                with request_scope():
                    info = load_classifier().classify(question)
                cached = {"question": question, "classification": info}
                st.session_state["bm_specialist_result"] = cached
            except Exception as exc:
                st.error(safe_error(exc))
        if cached:
            info = cached["classification"]
            show_classification(info)
            if st.button("Run specialist solution", key="bm_specialist_solution"):
                try:
                    from answer_generator import generate_answer_result
                    with request_scope():
                        result = generate_answer_result(question, info["subject"], info["chapter"],
                                                        info["difficulty"], prefer_local=True)
                    cached["answer"] = result
                    st.session_state["bm_specialist_result"] = cached
                except Exception as exc:
                    st.error(safe_error(exc))
            if cached.get("answer"):
                show_answer(cached["answer"], include_developer_details=False)
