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
    st.metric('Subject', 'Needs review' if subject_conflict else info['subject'])
    difficulty, confidence = st.columns(2)
    difficulty.metric('Difficulty', info['difficulty'])
    reviewed = info.get('subject_method', '').endswith('Qwen review')
    confidence.metric('Initial DistilBERT confidence' if reviewed or subject_conflict else 'Subject confidence', f"{info['confidence'] * 100:.1f}%")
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
        if reviewed: st.caption(f"Initial label: {info['raw_subject']}. Subject confidence is not calibrated.")
        if info.get('subject_review_reason'): st.write(info['subject_review_reason'])
        if conflict: st.write(info['visual_consistency']['reason'])
        st.caption(f"Chapter: {info['chapter_method']} | Difficulty: {info['difficulty_method']}")
        if info.get('difficulty_reason'):
            st.write('Full difficulty explanation: ' + info['difficulty_reason'])
        for warning in info.get('warnings', []):
            st.warning(warning)


def show_answer(answer):
    st.divider()
    st.header('Your solution')
    if answer.get('answer_source')=='validated local calculation':
        st.caption('Calculated from your inputs using the stated assumptions. This is not an educator review.')
    if answer['status'] != 'ok':
        st.warning('Answer status: ' + answer['status'].replace('_', ' '))
    st.subheader('Concept')
    render_math(NAME + ' supports educational questions in five subjects.' if answer['concept']=='RoboVaani supports educational questions in five subjects.' else answer['concept'], st)
    if answer['steps']:
        st.subheader('Step-by-step solution')
        for index, step in enumerate(answer['steps'], 1):
            st.markdown(f'**Step {index}**')
            render_math(step, st)
    with st.container(border=True):
        st.subheader('Final answer' if answer['status'] == 'ok' else 'Final response')
        render_math(answer['final_answer'], st)
    if answer.get('verified_reference'):
        st.subheader('Local reference calculation — supported cross only')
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
    if answer.get('uncertainty'):
        caveat=re.split(r'Limited checks applied:|Correctness has not been independently verified|Unresolved after one bounded correction attempt:|The local reference did not pass all checks:',answer['uncertainty'])[0].strip()
        if caveat and not caveat.startswith(('A deterministic calculation replaced','Reference calculations cover')): st.warning(caveat)
        if answer.get('verification',{}).get('status')=='failed':
            st.warning('Some checks failed. Treat this answer as uncertain and ask an educator to review it.')
    if answer.get('unverified_source_links'):
        st.caption('Links in the generated explanation have not been independently verified. Check the original sources; local reference notes are listed separately.')
    anatomy=answer.get('visual_validation',{}).get('kind')=='anatomy'
    if not anatomy:
        for assumption in answer.get('learning_assumptions',[]): st.caption(assumption)
    with st.expander('Technical verification details'):
        if anatomy:
            for assumption in answer.get('learning_assumptions',[]): st.caption(assumption)
        if answer.get('uncertainty'): st.write(answer['uncertainty'])
        st.json(answer.get('verification',{}))
        st.json(answer.get('quality_repair',{}).get('initial_issues',[]))
    if (answer.get('quality_repair', {}).get('generation_attempts', 1) > 1
            or answer.get('quality_repair', {}).get('correction_attempts', 0)):
        st.caption('One draft was revised after a limited validation check. The complete answer is still not certified.')
    if answer['math_validation']['incorrect']:
        st.error('A deterministic math check disagrees with the generated solution. Review the check before using this answer.')
    if answer.get('reference_notes'):
        with st.expander('Reference notes'):
            for note in answer['reference_notes']:
                st.write(note['fact'])
                for source in note['sources']:
                    st.markdown(f"[{source['title']}]({source['url']})")
            st.caption('Stored locally and supplied to the model. These notes cover specific concepts; they do not certify the complete answer.')
    st.caption('Reference checks cover the listed anatomy facts; independent educator review is pending.' if anatomy else 'Check results describe only the expressions they could verify; they do not certify the full answer.')
