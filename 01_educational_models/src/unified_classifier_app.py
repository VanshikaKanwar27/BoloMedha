
"""BoloMedha educational application. Start with streamlit run this file."""
import os
import streamlit as st

from app_security import public_demo_enabled

from branding import NAME, DESCRIPTION, TAGLINE, SUBJECTS, STUDENT_TITLE, LANGUAGE_NOTICE
from classification import Classifier, load_models as load_local_models
from inference_policy import CLASSIFICATION_REVISION
from local_config import get_settings
from ui_components import show_answer, show_developer_details, show_answer_notices
from workflow import clear_stale, reset_workflow, run_workflow, ANSWER_RESULT_REVISION
from multilingual.streamlit_ui import preferences, canonical_question, localized_explanation
from multilingual.config import UI


@st.cache_resource(show_spinner=False)
def load_classifier(settings, policy_revision=CLASSIFICATION_REVISION):
    # Explicit cache key also refreshes imported policy dependencies on reruns.
    return Classifier(load_local_models(settings))


def new_question():
    for key in (
        "bm_tutor_history",
        "bm_pending_followup",
        "bm_specialist_result",
        "bm_active_conversation",
        "bm_replay_context",
    ):
        st.session_state.pop(key, None)
    reset_workflow(st.session_state)


def generate_student_answer(
    *args,
    retrieval=None,
    retrieval_filters=None,
    conversation=(),
):
    from universal_tutor import generate_tutor_answer

    if public_demo_enabled():
        from groq_client import GroqClient

        return generate_tutor_answer(
            *args,
            client=GroqClient(),
            conversation=conversation,
            grounding=False,
            verify=True,
        )

    options = (
        {"retrieval": retrieval, "retrieval_filters": retrieval_filters}
        if retrieval is not None
        else {}
    )

    return generate_tutor_answer(
        *args,
        conversation=conversation,
        **options,
    )


def main():
    st.set_page_config(
        page_title=STUDENT_TITLE,
        page_icon="ðŸ“š",
        layout="wide",
        initial_sidebar_state="auto",
    )

    from app_security import require_access
    require_access("student")

    public_demo = public_demo_enabled()

    if public_demo:
        st.info(
            "Public demo: answers are AI-generated and may contain mistakes. "
            "Local curriculum sources are not connected. Please do not enter "
            "personal information."
        )

    from ui_design import components as design
    from ui_design.theme import apply_theme

    design.sidebar(st)
    apply_theme(st, st.session_state.get("bm_theme", "Light"))
    public_description = (
        "Voice-guided visual learning and AI tutoring for K-12 learners."
        if public_demo else DESCRIPTION
    )
    public_tagline = TAGLINE
    design.identity(
        st,
        NAME,
        public_description,
        "Voice-guided visuals ? Any subject" if public_demo else "Universal learning ? Any subject",
        public_tagline,
    )

    busy = st.session_state.get("workflow_busy", False)
    design.learning_workspace(st, busy)

    if public_demo:
        rag = {
            "enabled": False,
            "error": None,
            "service": None,
            "filters": None,
            "revision": 0,
        }
        documents = {
            "enabled": False,
            "revision": 0,
        }

        with st.sidebar:
            with st.expander("Current language support"):
                st.info(LANGUAGE_NOTICE)

    else:
        from rag_streamlit import controls, source_view, show_sources

        source_view()

        with st.sidebar:
            with st.expander("Learning resources"):
                rag = controls()

                from multimodal_ui import controls as document_controls
                documents = document_controls()

            with st.expander("Current language support"):
                st.info(LANGUAGE_NOTICE)

        if documents["enabled"]:
            rag = documents

        rag["revision"] = rag["revision"] + documents["revision"]

    with st.container(key="bm_question_panel"):
        st.subheader("Ask BoloMedha")

        language_preferences = preferences(st, compact=True)
        language_ui = UI[language_preferences.interface_language]

        if not public_demo:
            from universal_voice_ui import voice_input
            voice_input("question", "question_input")

        question = st.text_area(
            language_ui["question"],
            key="question_input",
            height=150,
            placeholder=(
                "What are you curious about? Include the known values, "
                "complete question and any answer choices."
            ),
        )

        raw_question = question

        with st.container(key="bm_interpretation_panel"):
            question, language_ready = canonical_question(
                st, raw_question, language_preferences
            )

        clear_stale(
            st.session_state,
            question,
            CLASSIFICATION_REVISION,
            rag["revision"],
        )

        result = st.session_state.get("workflow_result")
        complete = bool(result and result.get("answer"))
        busy = st.session_state.get("workflow_busy", False)

        primary, secondary = st.columns([3, 1])

        submit = primary.button(
            language_ui["submit"],
            key="submit_question",
            type="primary",
            disabled=complete or busy or not language_ready,
            use_container_width=True,
        )

        secondary.button(
            language_ui["reset"],
            key="reset_question",
            on_click=new_question,
            disabled=busy,
            use_container_width=True,
        )

    requested_again = st.session_state.pop("bm_regenerate_requested", False)

    if submit or requested_again:
        if not language_ready:
            st.warning(
                "Review and confirm the English interpretation before solving."
            )
        elif not question.strip():
            st.warning("Please enter a question.")
        else:
            design.remember(st.session_state, raw_question)

            try:
                from app_security import consume_public_request
                consume_public_request(st.session_state)

                from beta_security import request_scope

                with request_scope(), st.status(
                    "Thinking through your question...",
                    expanded=False,
                ) as status:

                    if rag["enabled"] and rag["error"]:
                        from curriculum_rag import coverage_notice

                        result = {
                            "question": question.strip(),
                            "classification": None,
                            "answer": coverage_notice(
                                rag["error"], "unavailable"
                            ),
                            "error": None,
                            "answer_revision": ANSWER_RESULT_REVISION,
                            "answer_context_revision": rag["revision"],
                        }

                        st.session_state["workflow_result"] = result

                    else:
                        followup = st.session_state.pop(
                            "bm_pending_followup", False
                        )
                        replay = st.session_state.pop(
                            "bm_replay_context", False
                        )

                        history = (
                            st.session_state.get(
                                "bm_active_conversation", []
                            )
                            if replay
                            else st.session_state.get(
                                "bm_tutor_history", []
                            )
                            if followup
                            else []
                        )

                        st.session_state["bm_active_conversation"] = history

                        result = run_workflow(
                            question,
                            None,
                            lambda *args: generate_student_answer(
                                *args,
                                retrieval=rag["service"],
                                retrieval_filters=rag["filters"],
                                conversation=history,
                            ),
                            st.session_state,
                            progress=lambda message: st.write(
                                message.replace("Ã¢â‚¬Â¦", "â€¦")
                            ),
                            classification_revision=CLASSIFICATION_REVISION,
                            answer_context_revision=rag["revision"],
                            universal=True,
                        )

                        if result and result.get("answer"):
                            answer = result["answer"]

                            turn = {
                                "question": question[:1800],
                                "answer": answer.get("markdown", "")[:3000],
                            }

                            st.session_state["bm_tutor_history"] = (
                                history + [turn]
                            )[-6:]

                    status.update(
                        label=(
                            "Solution ready"
                            if result
                            and result.get("answer")
                            and result["answer"].get("status") == "ok"
                            else "Response needs attention"
                        ),
                        state=(
                            "complete"
                            if result and result.get("answer")
                            else "error"
                        ),
                        expanded=False,
                    )

            except Exception as exc:
                from app_security import safe_error
                st.error(safe_error(exc))

    result = st.session_state.get("workflow_result")

    if result:
        if result.get("error"):
            st.error(result["error"])
            st.info("Try again or edit your question.")

            if not result.get("answer"):
                try:
                    from visual_learning.streamlit_ui import show_visual_explanation

                    with st.container(key="bm_visual_panel"):
                        show_visual_explanation(
                            question, {"status": "uncertain"}
                        )

                    if not public_demo:
                        from multimodal_ui import show_image_controls
                        show_image_controls(question)

                except Exception:
                    st.info(
                        "The independent visual is unavailable for this request."
                    )

        if result.get("answer"):
            with st.container(key="bm_solution_panel"):
                st.session_state.pop(
                    "bm_displayed_localized_text", None
                )

                translated = localized_explanation(
                    st, result["answer"], language_preferences
                )

                if translated:
                    show_answer_notices(result["answer"])

                    with st.expander(
                        "Original English solution and calculations"
                    ):
                        show_answer(
                            result["answer"],
                            show_notices=False,
                            include_developer_details=False,
                        )
                else:
                    show_answer(
                        result["answer"],
                        include_developer_details=False,
                    )

                if public_demo:
                    from followup_ui import show_followup
                else:
                    from universal_voice_ui import show_followup

                if result["answer"].get("status") in (
                    "ok",
                    "uncertain",
                    "insufficient_information",
                ):
                    if not public_demo:
                        from universal_voice_ui import show_spoken_answer

                        show_spoken_answer(
                            result["answer"],
                            language_preferences.explanation_language,
                            st.session_state.get(
                                "bm_displayed_localized_text"
                            ) if translated else None,
                            enabled=(
                                language_preferences.speech_synthesis_language
                                == "match"
                            ),
                        )

                    show_followup(
                        result["question"],
                        result["answer"],
                        st.session_state.get(
                            "bm_displayed_localized_text"
                        ) if translated else None,
                    )

                if not public_demo:
                    show_sources(result["answer"])

                    from tutor_grounding import show_tutor_grounding
                    show_tutor_grounding(result["answer"])

                design.answer_tools(
                    st, result["answer"], busy
                )

            try:
                from visual_learning.streamlit_ui import show_visual_explanation

                with st.container(key="bm_visual_panel"):
                    show_visual_explanation(
                        result["question"], result["answer"]
                    )

                if (
                    not public_demo
                    and result["answer"].get("status") != "out_of_scope"
                ):
                    from multimodal_ui import show_image_controls
                    show_image_controls(question)

            except Exception:
                st.info(
                    "Visual Explanation unavailable. "
                    "Your original answer is still available."
                )

            if not public_demo:
                from specialist_ui import show_specialist_tools

                show_specialist_tools(
                    result["question"],
                    lambda: load_classifier(
                        get_settings(), CLASSIFICATION_REVISION
                    ),
                )

        if not public_demo:
            show_developer_details(st, result)

    design.recent_prompts(st)
    design.footer(st)


if __name__ == "__main__":
    main()

