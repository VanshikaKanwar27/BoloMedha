"""BoloMedha local educational prototype. Start with streamlit run this file."""
import streamlit as st
from branding import NAME, DESCRIPTION, TAGLINE, SUBJECTS, STUDENT_TITLE, LANGUAGE_NOTICE

from answer_generator import generate_answer_result
from classification import Classifier, load_models as load_local_models
from inference_policy import CLASSIFICATION_REVISION
from local_config import get_settings
from ui_components import show_answer, show_classification
from workflow import clear_stale, reset_workflow, run_workflow,ANSWER_RESULT_REVISION
from multilingual.streamlit_ui import preferences, canonical_question, localized_explanation
from multilingual.config import UI


@st.cache_resource(show_spinner=False)
def load_classifier(settings, policy_revision=CLASSIFICATION_REVISION):
    # Explicit cache key also refreshes imported policy dependencies on reruns.
    return Classifier(load_local_models(settings))


def new_question():
    reset_workflow(st.session_state)


def generate_student_answer(*args,retrieval=None,retrieval_filters=None):
    options={'retrieval':retrieval,'retrieval_filters':retrieval_filters} if retrieval is not None else {}
    return generate_answer_result(*args,prefer_local=True,**options)


def main():
    st.set_page_config(page_title=STUDENT_TITLE, page_icon='📚', layout='centered')
    from app_security import require_access
    require_access('student')
    st.title(NAME)
    st.write(DESCRIPTION)
    st.caption(SUBJECTS)
    st.caption(TAGLINE)
    with st.expander('Current language support'):
        st.info(LANGUAGE_NOTICE)
    language_preferences = preferences(st)
    language_ui = UI[language_preferences.interface_language]
    st.write('Ask a question to see its subject, chapter and difficulty, followed by a worked solution.')
    from rag_streamlit import controls,source_view,show_sources
    source_view()
    rag=controls()
    from multimodal_ui import controls as document_controls
    documents = document_controls()
    if documents['enabled']:
        # Explicit document mode takes precedence over the optional fixture notes.
        rag = documents
    rag['revision'] = rag['revision'] + documents['revision']
    question = st.text_area(language_ui['question'], key='question_input', height=160,
                            placeholder='Include the complete problem, known values and any answer choices.')
    raw_question = question
    question, language_ready = canonical_question(st, raw_question, language_preferences)
    clear_stale(st.session_state, question, CLASSIFICATION_REVISION,rag['revision'])
    result = st.session_state.get('workflow_result')
    complete = bool(result and result.get('answer'))
    busy = st.session_state.get('workflow_busy', False)
    primary, secondary = st.columns([3, 1])
    submit = primary.button(language_ui['submit'], key='submit_question', type='primary',
                            disabled=complete or busy or not language_ready, use_container_width=True)
    secondary.button(language_ui['reset'], key='reset_question', on_click=new_question, disabled=busy,
                     use_container_width=True)
    if complete:
        st.caption('Edit your question or choose New question to start another solution.')
    if submit:
        if not question.strip():
            st.warning('Please enter a question.')
        else:
            try:
                with st.status('Working on your question locally…', expanded=True) as status:
                    if rag['enabled'] and rag['error']:
                        from curriculum_rag import coverage_notice
                        result={'question':question.strip(),'classification':None,'answer':coverage_notice(rag['error'],'unavailable'),
                                'error':None,'answer_revision':ANSWER_RESULT_REVISION,'answer_context_revision':rag['revision']}
                        st.session_state['workflow_result']=result
                    else:
                        result = run_workflow(question, None,lambda *args:generate_student_answer(*args,retrieval=rag['service'],retrieval_filters=rag['filters']), st.session_state, progress=st.write,
                                              classification_revision=CLASSIFICATION_REVISION,answer_context_revision=rag['revision'],
                                              classifier_factory=lambda:load_classifier(get_settings(), CLASSIFICATION_REVISION))
                    status.update(label=('Solution ready' if result['answer']['status'] == 'ok' else 'Response needs attention') if result and result.get('answer') else 'The request needs attention',
                                  state='complete' if result and result.get('answer') else 'error', expanded=False)
            except Exception as exc:
                st.error(f'Could not process the question: {exc}')
    result = st.session_state.get('workflow_result')
    if result:
        info = result.get('classification')
        if info and (result.get('answer') or {}).get('status') != 'out_of_scope':
            show_classification(info)
        if result.get('error'):
            st.error(result['error'])
            st.info('Press Classify & Generate Answer to retry. Available classification results are retained.')
            if not result.get('answer'):
                try:
                    from visual_learning.streamlit_ui import show_visual_explanation
                    from multimodal_ui import show_image_controls
                    show_visual_explanation(question, {'status': 'uncertain'})
                    show_image_controls(question)
                except Exception:
                    st.info('The independent visual is unavailable for this request.')
        if result.get('answer'):
            show_answer(result['answer'])
            localized_explanation(st, result['answer'], language_preferences)
            show_sources(result['answer'])
            # Optional visual failures must never prevent the original answer.
            try:
                from visual_learning.streamlit_ui import show_visual_explanation
                show_visual_explanation(question,result['answer'])
                if result['answer'].get('status') != 'out_of_scope':
                    from multimodal_ui import show_image_controls
                    show_image_controls(question)
            except Exception:
                st.info('Visual Explanation unavailable. Your original answer is still available.')
            with st.expander('Verification and local inference timing'):
                st.json(result['answer']['math_validation'])
                if result['answer'].get('fact_validation', {}).get('reference_ids'):
                    st.json(result['answer']['fact_validation'])
                st.json(dict((info or {}).get('timings',{}), answer_total_ms=result.get('generation_ms'),
                             answer_breakdown=result['answer'].get('timings',{})))
    st.divider()
    st.caption(NAME + ' · Runs on your computer · DistilBERT + trained classifiers + Ollama Qwen2.5 · AI answers can contain errors')


if __name__ == '__main__':
    main()
