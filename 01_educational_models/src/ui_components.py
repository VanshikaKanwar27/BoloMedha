"""Native Streamlit presentation; no inference or session-state mutations."""
import streamlit as st
import re
from branding import NAME

from math_rendering import render_math, difficulty_summary


def show_classification(info):
    st.subheader('Question classification')
    # Full width keeps Computer Science readable on the centered/narrow layout.
    routing=info.get('routing_uncertainty',{})
    conflict=info.get('visual_consistency',{}).get('status')=='needs_review'
    subject_conflict=routing.get('subject',False) or conflict and info['visual_consistency'].get('conflict_scope','subject')=='subject'
    subject, difficulty = st.columns([2,1])
    subject.metric('Subject', 'Needs review' if subject_conflict else info['subject'])
    difficulty.metric('Difficulty', info['difficulty'])
    reviewed = info.get('subject_method', '').endswith('Qwen review')
    st.markdown('**Chapter:** ' + ('Needs review' if conflict or routing.get('chapter',False) else info['chapter']))
    if conflict:
        st.warning('The suggested classification needs review. Check the subject and chapter with an educator.')
    elif routing.get('subject',False):
        st.warning(routing.get('reason') or 'Subject review is unresolved. The initial label is tentative.')
    if info.get('chapter') == 'Uncertain chapter':
        st.warning('Chapter is uncertain. Include more context or check the prediction.')
    if info.get('chapter_concept'):
        st.caption('Concept: ' + info['chapter_concept'])
    if info.get('difficulty_reason'):
        st.caption('Difficulty: ' + difficulty_summary(info['difficulty']))
    with st.expander('Prediction methods and limitations'):
        st.metric('Initial DistilBERT confidence' if reviewed or subject_conflict else 'Subject confidence', f"{info['confidence'] * 100:.1f}%")
        if reviewed: st.caption(f"Initial label: {info['raw_subject']}. Subject confidence is not calibrated.")
        if info.get('subject_review_reason'): st.write(info['subject_review_reason'])
        if conflict: st.write(info['visual_consistency']['reason'])
        st.caption(f"Chapter: {info['chapter_method']} | Difficulty: {info['difficulty_method']}")
        if info.get('difficulty_reason'):
            st.write('Full difficulty explanation: ' + info['difficulty_reason'])
        for warning in info.get('warnings', []):
            st.warning(warning)


def show_answer_notices(answer):
    """Keep unresolved scientific uncertainty visible in either language."""
    if answer.get('status')!='ok':st.warning('Answer status: '+answer.get('status','uncertain').replace('_',' '))
    if answer.get('uncertainty'):
        caveat=re.split(r'Limited checks applied:|Correctness has not been independently verified|Unresolved after one bounded correction attempt:|The local reference did not pass all checks:',answer['uncertainty'])[0].strip()
        if answer.get('visual_validation',{}).get('kind')=='ray_optics' and answer.get('status')=='ok' and caveat.startswith('Validated ideal-model geometry and image properties;'):caveat=''
        if caveat and not caveat.startswith(('A deterministic calculation replaced','Reference calculations cover')): st.warning(caveat)
        if answer.get('verification',{}).get('status')=='failed':
            st.warning('Some checks failed. Treat this answer as uncertain and ask an educator to review it.')
    if answer.get('math_validation',{}).get('incorrect'):
        st.error('A deterministic math check disagrees with the generated solution. Review the check before using this answer.')


def show_answer(answer, *, show_notices=True, include_developer_details=True):
    st.divider()
    st.header('Answer')
    if answer.get('answer_source')=='validated local calculation':
        st.caption('Calculated from the values in your question.')
    if show_notices:show_answer_notices(answer)
    original=answer
    from ui_design.answer_view import learning_view
    answer=learning_view(answer)
    st.subheader('Key idea')
    concept=NAME + ' supports educational questions in five subjects.' if answer['concept']=='RoboVaani supports educational questions in five subjects.' else answer['concept']
    render_math(concept,st)
    from ui_design.components import reading_steps
    reading_steps(st,answer['steps'])
    with st.container(border=True):
        st.subheader('Result' if answer['status'] == 'ok' else 'Response')
        render_math(answer['final_answer'], st)
    if answer.get('verified_reference'):
        with st.expander('Verified reference calculation'):
            st.caption(answer['verified_reference']['scope'])
            render_math(answer['verified_reference']['final_answer'], st)
    if answer.get('rejected_draft'):
        with st.expander('Rejected generated draft — invalid'):
            st.warning('This draft failed verification. Do not use it as a corrected solution.')
            render_math(answer['rejected_draft']['concept'], st)
            for step in answer['rejected_draft']['steps']:
                render_math(step, st)
            render_math(answer['rejected_draft']['final_answer'], st)
    if answer.get('status')=='uncertain' and len(answer.get('retained_sql_drafts',[]))>1:
        with st.expander('Unverified SQL drafts'):
            st.warning('These differing drafts are retained for review. No complete verified replacement was obtained.')
            for query in answer['retained_sql_drafts']: st.code(query,language='sql')
    if answer.get('unverified_source_links'):
        st.caption('Links in the generated explanation have not been independently verified. Check the original sources; local reference notes are listed separately.')
    anatomy=answer.get('visual_validation',{}).get('kind')=='anatomy'
    if answer.get('student_summary') or (not anatomy and original.get('learning_assumptions')):
        with st.expander('Detailed calculations and assumptions'):
            if answer.get('student_summary'):
                for step in original['steps']:render_math(step,st)
                render_math(original['final_answer'],st)
            if not anatomy:
                for assumption in original.get('learning_assumptions',[]):st.caption(assumption)
    if include_developer_details:
        with st.expander('Technical verification details'):
            if anatomy:
                for assumption in answer.get('learning_assumptions',[]): st.caption(assumption)
            if original.get('uncertainty'): st.write(original['uncertainty'])
            st.json(answer.get('verification',{}))
            st.json(answer.get('quality_repair',{}).get('initial_issues',[]))
        if (answer.get('quality_repair', {}).get('generation_attempts', 1) > 1
                or answer.get('quality_repair', {}).get('correction_attempts', 0)):
            with st.expander('Correction history'):
                st.caption('One draft was revised after a limited validation check. The complete answer is still not certified.')
    if answer.get('reference_notes'):
        with st.expander('Reference notes'):
            for note in answer['reference_notes']:
                st.write(note['fact'])
                for source in note['sources']:
                    st.markdown(f"[{source['title']}]({source['url']})")
            st.caption('These notes cover specific concepts; they do not certify the complete answer.')
    if include_developer_details:
        with st.expander('Scope of verification'):
            st.caption('Reference checks cover the listed anatomy facts; independent educator review is pending.' if anatomy else 'Check results describe only the expressions they could verify; they do not certify the full answer.')


def show_developer_details(st,result):
    """Keep routing, confidence and diagnostic timing out of the student view."""
    with st.expander('Developer details'):
        info=result.get('classification') or {}
        answer=result.get('answer') or {}
        if info:show_classification(info)
        if answer:
            with st.expander('Technical verification details'):
                if answer.get('uncertainty'):st.write(answer['uncertainty'])
                st.json(answer.get('math_validation',{}))
                if answer.get('fact_validation',{}):st.json(answer['fact_validation'])
                st.json(answer.get('verification',{}))
                st.json(answer.get('quality_repair',{}).get('initial_issues',[]))
                if answer.get('visual_validation',{}):st.json(answer['visual_validation'])
            timings=dict(info.get('timings',{}),answer_total_ms=result.get('generation_ms'),
                         answer_breakdown=answer.get('timings',{}))
            st.json(timings)
            with st.expander('Scope of verification'):
                kind=answer.get('visual_validation',{}).get('kind')
                st.caption('Visual checks apply only to the supported diagram facts.' if kind else
                           'Checks cover only the expressions and facts they can evaluate; they do not certify the complete answer.')
