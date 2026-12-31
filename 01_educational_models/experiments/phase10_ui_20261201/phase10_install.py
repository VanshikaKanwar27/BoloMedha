from pathlib import Path
import shutil,json,hashlib,ast
D=Path(r'C:\Users\vansh\Documents\Codex\robovaani-model-research')
S=D/'01_educational_models/src';R=Path(__file__).parent
E=D/'01_educational_models/experiments/phase10_ui_20261201';E.mkdir(exist_ok=True)
inventory={str(p.relative_to(D)):hashlib.sha256(p.read_bytes()).hexdigest() for p in S.rglob('*.py') if '__pycache__' not in p.parts}
benchmark=D/'01_educational_models/experiments/phase9a_20261130/full_responses.jsonl'
inventory[str(benchmark.relative_to(D))]=hashlib.sha256(benchmark.read_bytes()).hexdigest()
(E/'source_before.json').write_text(json.dumps(inventory,indent=2),encoding='utf-8')
for rel in ('unified_classifier_app.py','ui_components.py','multilingual/streamlit_ui.py'):
 dest=E/'baseline_src'/rel;dest.parent.mkdir(exist_ok=True,parents=True);shutil.copyfile(S/rel,dest)
for source in (R/'phase10_stage/ui_design').iterdir():
 dest=S/'ui_design'/source.name;dest.parent.mkdir(exist_ok=True);shutil.copyfile(source,dest)

p=S/'multilingual/streamlit_ui.py';text=p.read_text('utf-8');start=text.index('def preferences(');end=text.index('\ndef canonical_question',start)
text=text[:start]+'''def preferences(st,*,compact=False):
    from contextlib import nullcontext
    if compact:
        explanation=st.selectbox('Explanation language',TEXT_LANGUAGES,format_func=label,key='bm_explanation_language',help='Choose the language of an optional explanation. Hindi/Hinglish remain experimental; the English original is retained.')
        st.caption('English supported · हिन्दी / Hinglish experimental')
    panel=st.sidebar if compact else st
    with panel.expander('Language preferences / भाषा प्राथमिकताएँ'):
        input_lang=st.selectbox('Input language',['auto',*TEXT_LANGUAGES],format_func=label,key='bm_input_language')
        if not compact:
            explanation=st.selectbox('Explanation language',TEXT_LANGUAGES,format_func=label,key='bm_explanation_language')
        interface=st.selectbox('Interface language',TEXT_LANGUAGES,format_func=label,key='bm_interface_language')
        speech=st.selectbox('Speech recognition language',['en'],format_func=label,key='bm_speech_language')
        st.selectbox('Speech synthesis',['off'],format_func=lambda _: 'Unavailable — no TTS model configured',key='bm_tts_language')
        st.caption('Hindi/Hinglish text is experimental. Non-English questions require your confirmation of an English interpretation. Scientific checks apply to that English question and answer, not to translation meaning. Voice currently uses the existing English Vosk model only. No model downloads occur.')
        if interface!='en':st.caption(SAFETY_NOTICE[interface])
    return LanguagePreferences(input_lang,explanation,speech,'off',interface)
''' +text[end:]
# Both language-safety functions must remain byte-identical to the Phase 9A checkpoint.
old=(E/'baseline_src/multilingual/streamlit_ui.py').read_text('utf-8')
assert text[text.index('def canonical_question'):]==old[old.index('def canonical_question'):]
p.write_text(text,encoding='utf-8')

p=S/'ui_components.py';text=p.read_text('utf-8')
text=text.replace("    st.metric('Subject', 'Needs review' if subject_conflict else info['subject'])\n    difficulty, confidence = st.columns(2)","    subject, difficulty, confidence = st.columns([2,1,1])\n    subject.metric('Subject', 'Needs review' if subject_conflict else info['subject'])")
start=text.index("    if answer['steps']:\n");end=text.index('    with st.container(border=True):',start)
text=text[:start]+"    from ui_design.components import reading_steps\n    reading_steps(st,answer['steps'])\n"+text[end:]
p.write_text(text,encoding='utf-8')

p=S/'unified_classifier_app.py';text=p.read_text('utf-8');start=text.index('def main():');end=text.index("\n\nif __name__",start)
main='''def main():
    st.set_page_config(page_title=STUDENT_TITLE, page_icon='📚', layout='wide', initial_sidebar_state='auto')
    from app_security import require_access
    require_access('student')
    from ui_design import components as design
    from ui_design.theme import apply_theme
    design.sidebar(st)
    apply_theme(st,st.session_state.get('bm_theme','Light'))
    design.identity(st,NAME,DESCRIPTION,SUBJECTS,TAGLINE)
    busy=st.session_state.get('workflow_busy',False)
    if st.session_state.get('bm_nav','Explore')=='Explore':design.explore(st,busy)
    else:
        st.header('Your AI tutor workspace')
        st.caption('One question. A worked explanation. A new way to see it.')
    from rag_streamlit import controls,source_view,show_sources
    source_view()
    with st.sidebar:
        with st.expander('Learning resources'):
            rag=controls()
            from multimodal_ui import controls as document_controls
            documents=document_controls()
        with st.expander('Current language support'):
            st.info(LANGUAGE_NOTICE)
    if documents['enabled']:rag=documents
    rag['revision']=rag['revision']+documents['revision']
    with st.container(key='bm_question_panel'):
        st.subheader('Ask BoloMedha')
        language_preferences=preferences(st,compact=True)
        language_ui=UI[language_preferences.interface_language]
        question=st.text_area(language_ui['question'],key='question_input',height=150,
            placeholder='What are you curious about? Include the known values, complete question and any answer choices.')
        raw_question=question
        with st.container(key='bm_interpretation_panel'):
            question,language_ready=canonical_question(st,raw_question,language_preferences)
        clear_stale(st.session_state,question,CLASSIFICATION_REVISION,rag['revision'])
        result=st.session_state.get('workflow_result')
        complete=bool(result and result.get('answer'))
        busy=st.session_state.get('workflow_busy',False)
        primary,secondary=st.columns([3,1])
        submit=primary.button(language_ui['submit'],key='submit_question',type='primary',
            disabled=complete or busy or not language_ready,use_container_width=True,
            on_click=lambda:st.session_state.update(bm_nav='Tutor'))
        secondary.button(language_ui['reset'],key='reset_question',on_click=new_question,disabled=busy,use_container_width=True)
        st.caption('English microphone commands are inside supported visuals. Voice question dictation and read-aloud are not configured.')
    requested_again=st.session_state.pop('bm_regenerate_requested',False)
    if submit or requested_again:
        if not language_ready:
            st.warning('Review and confirm the English interpretation before solving.')
        elif not question.strip():
            st.warning('Please enter a question.')
        else:
            design.remember(st.session_state,raw_question)
            try:
                with st.status('Working on your question locally…',expanded=True) as status:
                    if rag['enabled'] and rag['error']:
                        from curriculum_rag import coverage_notice
                        result={'question':question.strip(),'classification':None,'answer':coverage_notice(rag['error'],'unavailable'),
                            'error':None,'answer_revision':ANSWER_RESULT_REVISION,'answer_context_revision':rag['revision']}
                        st.session_state['workflow_result']=result
                    else:
                        result=run_workflow(question,None,lambda *args:generate_student_answer(*args,retrieval=rag['service'],retrieval_filters=rag['filters']),st.session_state,
                            progress=lambda message:st.write(message.replace('â€¦','…')),
                            classification_revision=CLASSIFICATION_REVISION,answer_context_revision=rag['revision'],
                            classifier_factory=lambda:load_classifier(get_settings(),CLASSIFICATION_REVISION))
                    status.update(label=('Solution ready' if result['answer']['status']=='ok' else 'Response needs attention') if result and result.get('answer') else 'The request needs attention',
                        state='complete' if result and result.get('answer') else 'error',expanded=False)
            except Exception as exc:
                st.error(f'Could not process the question: {exc}')
    result=st.session_state.get('workflow_result')
    if result:
        info=result.get('classification')
        if info and (result.get('answer') or {}).get('status')!='out_of_scope':show_classification(info)
        if result.get('error'):
            st.error(result['error'])
            st.info('Use Classify & Generate Answer to retry, or edit the question. Available classification results are retained.')
            if not result.get('answer'):
                try:
                    from visual_learning.streamlit_ui import show_visual_explanation
                    from multimodal_ui import show_image_controls
                    with st.container(key='bm_visual_panel'):show_visual_explanation(question,{'status':'uncertain'})
                    show_image_controls(question)
                except Exception:st.info('The independent visual is unavailable for this request.')
        if result.get('answer'):
            with st.container(key='bm_solution_panel'):
                show_answer(result['answer'])
                localized_explanation(st,result['answer'],language_preferences)
                show_sources(result['answer'])
                design.answer_tools(st,result['answer'],busy)
            try:
                from visual_learning.streamlit_ui import show_visual_explanation
                with st.container(key='bm_visual_panel'):show_visual_explanation(question,result['answer'])
                if result['answer'].get('status')!='out_of_scope':
                    from multimodal_ui import show_image_controls
                    show_image_controls(question)
            except Exception:st.info('Visual Explanation unavailable. Your original answer is still available.')
            with st.expander('Verification and local inference timing'):
                st.json(result['answer']['math_validation'])
                if result['answer'].get('fact_validation',{}).get('reference_ids'):st.json(result['answer']['fact_validation'])
                st.json(dict((info or {}).get('timings',{}),answer_total_ms=result.get('generation_ms'),answer_breakdown=result['answer'].get('timings',{})))
            with st.expander('Keep exploring · example questions'):
                st.caption('Prepared examples, not an adaptive assessment. Choosing one fills the question box without generating an answer.')
                design.suggestions(st,(info or {}).get('subject',st.session_state.get('bm_subject','Mathematics')),busy)
    design.footer(st)
'''
text=text[:start]+main+text[end:];p.write_text(text,encoding='utf-8')
for p in [S/'unified_classifier_app.py',S/'ui_components.py',S/'multilingual/streamlit_ui.py',*(S/'ui_design').glob('*.py')]:ast.parse(p.read_text('utf-8'))
shutil.copyfile(R/'phase10_before_home.jpg',E/'before_home.jpg')
shutil.copyfile(R/'phase9a_hindi_highlight.jpg',E/'before_visual_workspace.jpg')
print('Installed presentation components; preserved canonical_question and localized_explanation functions exactly.')
