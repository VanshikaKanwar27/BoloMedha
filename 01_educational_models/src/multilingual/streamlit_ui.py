"""Experimental language boundary; the existing English solver remains intact."""
import hashlib
from .config import LanguagePreferences,TEXT_LANGUAGES,label,REVISION,SAFETY_NOTICE
from .text import detect_language,signature
from .translation import translate_text,question_form
from .terminology import concepts_preserved

def preferences(st,*,compact=False):
    from contextlib import nullcontext
    if compact:
        explanation=st.selectbox('Explanation language',TEXT_LANGUAGES,format_func=label,key='bm_explanation_language',help='The selected explanation is prepared automatically once. Hindi/Hinglish remain experimental; the English original is retained.')
        st.caption('English supported · हिन्दी / Hinglish experimental')
    panel=st.sidebar if compact else st
    with panel.expander('Language preferences / भाषा प्राथमिकताएँ'):
        input_lang=st.selectbox('Input language',['auto',*TEXT_LANGUAGES],format_func=label,key='bm_input_language')
        if not compact:
            explanation=st.selectbox('Explanation language',TEXT_LANGUAGES,format_func=label,key='bm_explanation_language')
        interface=st.selectbox('Interface language',TEXT_LANGUAGES,format_func=label,key='bm_interface_language')
        speech=st.selectbox('Speech recognition language',['en'],format_func=label,key='bm_speech_language')
        synthesis=st.selectbox('Speech synthesis',['match','off'],format_func=lambda x: 'Match displayed explanation' if x=='match' else 'Off',key='bm_tts_language')
        st.caption('Hindi/Hinglish text is experimental. Non-English questions require your confirmation of an English interpretation. Scientific checks apply to that English question and answer, not to translation meaning. Voice currently uses the existing English Vosk model only. No model downloads occur.')
        if interface!='en':st.caption(SAFETY_NOTICE[interface])
    return LanguagePreferences(input_lang,explanation,speech,synthesis,interface)

def canonical_question(st,question,prefs):
    detection=detect_language(question)
    if question.strip() and detection.language=='unknown':
        st.warning('This script is not supported by the text prototype. Supply an English, Hindi or Hinglish question; no automatic language conversion was attempted.')
        return question,False
    effective=detection.language if prefs.input_language=='auto' else prefs.input_language
    if detection.language in ('hi','hi-Latn') and effective=='en':effective=detection.language
    if not question.strip() or effective=='en':return question,True
    if effective=='unknown':
        st.warning('Input language is uncertain or unsupported. Select English, Hindi or Hinglish explicitly, or supply an English question.')
        return question,False
    key=hashlib.sha256((question+effective+REVISION).encode()).hexdigest()
    store=st.session_state.setdefault('bm_interpretations',{})
    if len(store)>8:
        for old in list(store)[:-8]:store.pop(old,None)
    st.caption('Detected/input language: '+label(effective)+'. '+detection.evidence)
    with st.expander('English interpretation for classifiers and scientific tools',expanded=True):
        st.info('The original question is preserved. Translation may change meaning even when numbers match. Read and confirm the English interpretation before solving; no classifier runs on an unconfirmed translation.')
        if st.button('Prepare English interpretation',key='bm_prepare_'+key):
            try:
                with st.spinner('Preparing an experimental English interpretation locally…'):
                    draft=translate_text(question,'en')
                if not concepts_preserved(question,draft['text']):raise ValueError('An optical identity or condition changed.')
                if not question_form(draft['text']): raise ValueError('English interpretation is a fragment or lacks a requested task.')
                store[key]=draft
            except Exception as exc:store[key]={'error':'The local English interpretation was rejected or unavailable. Enter an English question or retry explicitly.','detail':type(exc).__name__}
        draft=store.get(key)
        if not draft:return question,False
        if 'error' in draft:
            st.warning(draft['error'])
            st.caption('Automatic translation failed. You may type a complete English interpretation below, then review and confirm it. The original question stays unchanged.')
        edited=st.text_area('Review the English interpretation',value=draft.get('text',''),key='bm_draft_'+key,max_chars=4000)
        if not edited.strip():return question,False
        same=signature(question)==signature(edited)
        same_concepts=concepts_preserved(question,edited)
        if not same_concepts:st.warning('An optical identity or position condition changed. Restore the original lens/mirror and object-position terms before confirming.')
        if not same:st.warning('A protected number, formula, equation, unit or code span changed. Correct the interpretation or edit the original question.')
        has_question_form=question_form(edited)
        if not has_question_form:st.warning('The interpretation must still contain a question or requested task. Restore the question intent before confirming.')
        approval_key=hashlib.sha256((key+edited).encode()).hexdigest()
        approved=st.checkbox('I confirm that this English interpretation preserves my question, conditions and requested results.',key='bm_approve_'+approval_key,disabled=not (same and same_concepts and has_question_form))
        if approved and same and same_concepts and has_question_form:
            st.caption('Using your confirmed English interpretation for classification, deterministic verification, RAG/PDF retrieval and visuals.')
            return edited,True
    return question,False

def localized_explanation(st,answer,prefs):
    """Render once per answer/language; failed attempts need an explicit retry."""
    if prefs.explanation_language=='en':return False
    from answer_quality import answer_markdown
    from math_rendering import render_math
    from ui_design.answer_view import explanation_source
    source=explanation_source(answer)
    key=hashlib.sha256((source+prefs.explanation_language+REVISION+'student-view-v2-optical-labels').encode()).hexdigest()
    store=st.session_state.setdefault('bm_localized_answers',{})
    if len(store)>8:
        for old in list(store)[:-8]:store.pop(old,None)
    result=store.get(key)
    if result is None:
        # Claim before inference so an interrupted rerun cannot launch it again.
        store[key]={'error':'Language rendering was interrupted. Retry explicitly or use the English original.'}
        try:
            with st.spinner('Preparing '+label(prefs.explanation_language)+' explanation locally…'):
                from ui_design.answer_view import optical_hindi
                translated=optical_hindi(answer,source) if prefs.explanation_language=='hi' else None
                if translated is None:translated=translate_text(source,prefs.explanation_language)
            if not isinstance(translated.get('text'),str) or not translated['text'].strip():
                raise ValueError('Empty language result')
            store[key]=translated
        except Exception as exc:
            from ollama_client import OllamaTruncatedError,OllamaError
            if isinstance(exc,OllamaTruncatedError):reason='The language response was incomplete and was rejected.'
            elif isinstance(exc,OllamaError):reason='Local language inference failed or timed out.'
            elif isinstance(exc,ValueError):reason='The translation failed language or scientific-content preservation checks.'
            else:reason='Local language rendering was unavailable.'
            store[key]={'error':reason+' The original English answer is retained; retry explicitly if needed.','detail':type(exc).__name__}
        result=store[key]
    if 'error' in result:
        st.warning(label(prefs.explanation_language)+': '+result['error'])
        st.button('Retry preferred-language explanation',key='bm_translate_'+key,on_click=lambda:store.pop(key,None))
        return False
    st.session_state['bm_displayed_localized_text']=result['text']
    st.subheader('Explanation in '+label(prefs.explanation_language))
    render_math(result['text'],st)
    st.caption('Hindi optical labels follow the validated calculation; independent educator review is pending. The English original is available below.' if result.get('method') else 'Experimental translation: technical spans are checked; translation meaning still needs review. The English original is available below.')
    with st.expander('Developer details · translation'):
        if result.get('method'):st.caption(result['method'])
        st.caption(f"Local language rendering: {result['seconds']:.2f} s. Cached for this answer and language; visual commands do not repeat it.")
    return True
