"""Question dictation, contextual follow-ups and answer playback."""
import hashlib
import os
import time
import streamlit as st
from visual_learning.anatomy_speech import LocalSpeechRecognizer, readiness
from visual_learning.recorded_commands import take_recording
from answer_speech import answer_text, synthesize, SpeechUnavailable


def _set_question(text):
    st.session_state["question_input"] = text
    st.session_state["bm_input_language"] = "en"


def voice_input(scope, target):
    """Use the same local-only microphone boundary as diagram commands."""
    from app_security import local_host
    local = local_host(st.get_option("server.address")) and os.getenv("ROBOVAANI_ALLOW_NONLOCAL") != "1"
    ready, message = readiness()
    key = "bm_voice_" + scope
    state = st.session_state.setdefault(key, {"epoch": 0})
    with st.expander("Ask with your voice" if scope == "question" else "Speak a follow-up"):
        if not local:
            st.info("Microphone input is available only in the local application.")
        elif not ready:
            st.caption(message)
        st.caption("English dictation · up to 15 seconds. Review the transcript before using it.")
        recording = st.audio_input("Record your question" if scope == "question" else "Record your follow-up",
            sample_rate=16000, key=key + "_audio_" + str(state["epoch"]), disabled=not (local and ready))
        submission = take_recording(recording, state) if local and ready and recording is not None else None
        if submission is not None:
            if submission["error"]:
                state["message"] = submission["error"]
                state.pop("text", None)
            else:
                result = LocalSpeechRecognizer().transcribe(submission["raw"])
                state["message"] = result.message
                state.pop("text", None)
                if result.status == "ok":
                    state["text"] = result.transcript
            state["epoch"] += 1
            st.rerun()
        if state.get("message"):
            st.caption(state["message"])
        if state.get("text"):
            st.write(state["text"])
            if scope == "question":
                st.button("Use transcript as question", key=key+"_use",
                          on_click=_set_question, args=(state["text"],))
            else:
                def use_followup(text):
                    st.session_state[target] = text
                st.button("Use transcript as follow-up", key=key+"_use",
                          on_click=use_followup, args=(state["text"],))
        if st.button("Discard voice transcript", key=key+"_discard"):
            state.pop("text", None)
            state.pop("message", None)
            state["epoch"] += 1
            st.rerun()


def followup_question(previous_question, answer, followup):
    followup = followup.strip()
    if not followup:
        raise ValueError("Enter a follow-up question.")
    # Keep the follow-up intact and bound the context to the workflow's limit.
    if len(followup) > 1800:
        raise ValueError("Keep the follow-up under 1,800 characters.")
    prefix = "Follow-up question: " + followup + "\nPrevious question: " + previous_question[:1000]
    remaining = 4000 - len(prefix) - len("\nPrevious answer excerpt: ")
    return prefix + "\nPrevious answer excerpt: " + answer_text(answer)[:max(0, remaining)]


def show_followup(previous_question, answer, displayed_text=None):
    shown = displayed_text or answer_text(answer)
    repeat_key = hashlib.sha256((previous_question + "\0" + shown).encode("utf-8")).hexdigest()
    def submit(text=None):
        if text is None:
            text = st.session_state.get("bm_followup_input", "")
        if text.strip().casefold().rstrip(".!?") in ("repeat", "repeat the answer", "repeat that", "say that again", "repeat answer"):
            st.session_state["bm_repeat_answer"] = repeat_key
            return
        question = text.strip()
        if not question or len(question) > 1800:
            st.session_state["bm_followup_error"] = "Enter a follow-up under 1,800 characters."
            return
        st.session_state.pop("bm_followup_error", None)
        st.session_state["bm_pending_followup"] = True
        _set_question(question)
        st.session_state["bm_regenerate_requested"] = True
    with st.expander("Continue learning"):
        voice_input("followup", "bm_followup_input")
        text = st.text_area("Follow-up question", key="bm_followup_input", max_chars=1800)
        st.button("Ask follow-up", on_click=submit, key="bm_ask_followup")
        st.button("Explain more simply", on_click=submit, args=("Explain the previous answer more simply.",),
                  key="bm_simple_followup")
        st.button("Clarify the explanation", on_click=submit, args=("Clarify the reasoning in the previous answer.",),
                  key="bm_clarify_followup")
        if st.button("Repeat answer", key="bm_repeat_button"):
            st.session_state["bm_repeat_answer"] = repeat_key
        if st.session_state.get("bm_repeat_answer") == repeat_key:
            st.write(shown)
            st.caption("Use Listen to the answer to replay the audio.")
        if st.session_state.get("bm_followup_error"):
            st.warning(st.session_state["bm_followup_error"])


def show_spoken_answer(answer, language, localized_text=None, enabled=True):
    if not enabled:
        return
    text = localized_text if localized_text else answer_text(answer)
    lang = language if localized_text else "en"
    token = hashlib.sha256((lang + "\0" + text).encode("utf-8")).hexdigest()
    with st.expander("Listen to the answer"):
        if lang == "hi-Latn":
            st.info("A matching Hinglish voice is unavailable. Select English or Hindi for playback.")
            return
        st.caption("Audio is synthesized locally. Use the player to play, pause, resume or replay.")
        if st.button("Prepare audio", key="bm_prepare_audio_" + token):
            try:
                with st.spinner("Preparing local speech…"):
                    result = synthesize(text, lang)
                st.session_state["bm_answer_audio"] = (token, result.audio)
                st.session_state.pop("bm_audio_error", None)
            except SpeechUnavailable as exc:
                st.session_state["bm_audio_error"] = (token, str(exc))
                st.session_state.pop("bm_answer_audio", None)
        error = st.session_state.get("bm_audio_error")
        if error and error[0] == token:
            st.warning(error[1])
        saved = st.session_state.get("bm_answer_audio")
        if saved and saved[0] == token:
            st.audio(saved[1], format="audio/wav")
