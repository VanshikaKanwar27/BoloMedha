"""Separate local annotation dashboard; never imports the student model pipeline."""
import json
import os
import sqlite3
import hashlib
from datetime import datetime, timezone
from pathlib import Path

import streamlit as st
from branding import NAME, EDUCATOR_TITLE

from annotation_data import (DIFFICULTIES,HARD_FLAGS,REPORT,ROLES,SUBJECTS,load_release,make_pilot,release_signature)
from annotation_store import ReviewError,ReviewStore


@st.cache_resource
def resources(database_path,release_revision):
    data = load_release()
    return data,ReviewStore(database_path,data)


def main():
    st.set_page_config(page_title=EDUCATOR_TITLE,page_icon='📝',layout='wide')
    from app_security import require_access,safe_error
    principal=require_access('educator')
    if principal: principal='oidc:'+hashlib.sha256(principal.encode()).hexdigest()
    st.title(NAME + ' educator review')
    st.caption('Separate local annotation workspace · source/AI suggestions are unverified · no model training or inference')
    path = os.getenv('ROBOVAANI_ANNOTATION_DB',str(REPORT/'annotation/reviews.sqlite3'))
    storage=Path(path).expanduser()
    if not storage.is_absolute(): storage=REPORT.parents[1]/storage
    path=str(storage.resolve())
    try:
        data,store = resources(path,release_signature())
    except (ValueError,OSError,sqlite3.Error) as exc:
        st.error(safe_error(exc))
        return
    pilot,summary = make_pilot(data)
    with st.sidebar:
        st.subheader('Reviewer identity')
        st.caption('Authenticated reviewer identity.' if principal else 'Local self-declared identity. Use a distinct real account identifier for each educator. This app does not authenticate identities.')
        actor = st.text_input('Reviewer ID',value=principal or '',key='reviewer_id',disabled=bool(principal)).strip().casefold()
        if principal: actor=principal.casefold()
        name = st.text_input('Reviewer name',key='reviewer_name')
        expertise = st.multiselect('Subject expertise',SUBJECTS,key='expertise')
        qualifications = st.text_input('Qualifications / educator role',key='qualifications')
        educator = st.checkbox('I am a subject educator and attest to this identity',key='educator')
        if st.button('Register reviewer',key='register_reviewer'):
            try:
                store.register(actor,name,expertise,qualifications,educator)
                st.success('Reviewer registered. An existing ID retains its original profile.')
            except ReviewError as exc: st.error(safe_error(exc))
        st.divider()
        full = st.checkbox('Browse full queue',key='browse_full')
        subject_filter = st.selectbox('Filter asserted subject',['All',*SUBJECTS,'(missing)'])
        role_filter = st.selectbox('Filter split',['All',*ROLES,'protected_legacy_evaluation'])
        state_filter = st.selectbox('Filter state',['All','draft','submitted','needs-adjudication','approved'])
    states = store.states()
    st.write(f"Pilot: {summary['selected']} / {summary['maximum']} target items; missing subject quotas are reported below.")
    with st.expander('Pilot selection and shortages'): st.json(summary)
    rows = list(data.records.values()) if full else pilot
    rows = [r for r in rows if (subject_filter=='All' or (r['subject'] or '(missing)')==subject_filter)
            and (role_filter=='All' or r['proposed_role']==role_filter)
            and (state_filter=='All' or states[r['question_id']]==state_filter)]
    st.caption('Full queue browsing preserves existing train/validation/test/protected boundaries. Pilot contains training candidates only.')
    if not rows:
        st.info('No eligible questions match these filters. Source coverage has not been fabricated.')
        return
    by_id = {r['question_id']:r for r in rows}
    key = st.selectbox('Question',list(by_id),format_func=lambda q:f"{by_id[q]['subject'] or 'Unknown'} · {q} · {by_id[q]['question'][:85]}")
    row,snapshot = by_id[key],store.snapshot(key)
    st.metric('Review state',snapshot['state'])
    if 'review_flash' in st.session_state: st.success(st.session_state.pop('review_flash'))
    st.subheader('Question and retained answers')
    st.code(row['question'],language=None,wrap_lines=True)
    for index,choice in enumerate(row['choices']): st.write(f'{index+1}. {choice}')
    st.write('Source answer assertions (unverified):',row['answer_assertions'] or 'Unavailable')
    if row['quality_flags']: st.warning('Review warnings: '+', '.join(row['quality_flags']))
    st.caption(f"Family: {row['family_group_id']} · Leakage group: {row['leakage_group_id']} · Split: {row['proposed_role']}")
    with st.expander('Source and provenance (unverified proposals)'):
        st.json({field:row[field] for field in ('source','source_question_ids','source_papers','license_metadata',
            'label_provenance','chapter_suggestions','quality_flags','raw_occurrence_ids')})
    protected = row['proposed_role'] not in ROLES
    if protected: st.info('Protected legacy evaluation: read-only. It cannot be annotated into the training pilot or gold training export.')
    own = next((e['payload'] for e in reversed(snapshot['history']) if e['actor']==actor and e['action'] in ('draft','submit')), {})
    prefix = key+'|'+actor+'|'
    def choose(label,options,field):
        value = own.get(field,'')
        return st.selectbox(label,options,index=options.index(value) if value in options else 0,key=prefix+field)
    subject = choose('Reviewed subject',['',*SUBJECTS],'subject')
    grade = choose('NCERT class',['','11','12'],'class')
    chapters = {cid:r for cid,r in data.taxonomy.items() if r['subject']==subject and r['class']==grade}
    chapter_options = ['',*chapters]
    chapter = st.selectbox('Reviewed chapter',chapter_options,
        index=chapter_options.index(own.get('chapter_id','')) if own.get('chapter_id','') in chapter_options else 0,
        format_func=lambda cid:chapters[cid]['chapter'] if cid else 'Choose chapter',key=prefix+'chapter_id')
    difficulty = choose('Reviewed difficulty',['',*DIFFICULTIES],'difficulty')
    st.caption('Easy: routine recall/one step · Moderate: connected familiar steps · Tough: nonroutine reasoning. Record prerequisites and reference solution.')
    submitted = store._latest(snapshot['history'])
    with st.form(prefix+'review_form'):
        complete = st.checkbox('I checked the complete stem, options and required context',value=own.get('complete',False))
        rationale = st.text_area('Label rationale and learner prerequisites',value=own.get('rationale',''))
        completeness_notes = st.text_area('Completeness checks / unresolved issues',value=own.get('completeness_notes',''))
        reference = st.text_area('Reference solution / curriculum evidence',value=own.get('reference',''))
        rights = st.text_area('Source rights / attribution evidence',value=own.get('rights_evidence',''))
        paper_id = st.text_input('Authenticated source paper or author/template group ID',value=own.get('paper_id',''))
        paper_evidence = st.text_area('Paper/group authentication evidence',value=own.get('paper_evidence',''))
        paper_verified = st.checkbox('I authenticated this paper/source group against the evidence',value=own.get('paper_verified',False))
        exam = st.selectbox('Authenticated exam category',['','JEE Main','JEE','NEET','Olympiad'],
            index=['','JEE Main','JEE','NEET','Olympiad'].index(own.get('exam_type','')))
        exam_evidence = st.text_input('Exam/year/session evidence (required if category selected)',value=own.get('exam_evidence',''))
        resolved_text = st.text_area('Resolved warning evidence (JSON mapping from warning to reason)',
                                   value=json.dumps(own.get('resolved_flags',{}),ensure_ascii=False))
        review_ids = st.multiselect('Submitted reviews to adjudicate (choose exactly two)',
            [e['seq'] for e in submitted],format_func=lambda seq:next(f"{e['actor']} · event {seq}" for e in submitted if e['seq']==seq))
        adjudication = st.text_area('Adjudication rationale (required for explicit approval)')
        disabled = protected or not actor or snapshot['state']=='approved'
        draft = st.form_submit_button('Save draft',disabled=disabled)
        submit = st.form_submit_button('Submit review',disabled=disabled)
        flag = st.form_submit_button('Request adjudication / context recovery',disabled=disabled)
        approve = st.form_submit_button('Approve after adjudication',disabled=disabled or bool(HARD_FLAGS.intersection(row['quality_flags'])))
    if draft or submit or approve or flag:
        try:
            payload = dict(subject=subject,**{'class':grade},chapter_id=chapter,difficulty=difficulty,
                complete=complete,rationale=rationale,completeness_notes=completeness_notes,reference=reference,
                rights_evidence=rights,paper_id=paper_id,paper_evidence=paper_evidence,paper_verified=paper_verified,
                exam_type=exam,exam_evidence=exam_evidence,resolved_flags=json.loads(resolved_text),
                review_event_ids=review_ids,adjudication_reason=adjudication,reason=completeness_notes or rationale)
            store.act(key,actor,'draft' if draft else 'submit' if submit else 'flag' if flag else 'approve',payload,snapshot['revision'])
            st.session_state['review_flash'] = 'Saved persistently. Only explicitly adjudicated approvals qualify for gold.'
            st.rerun()
        except (ReviewError,ValueError) as exc: st.error(safe_error(exc))
    if snapshot['state']=='approved':
        reason = st.text_input('Reason to reopen approval')
        if st.button('Reopen approved record',disabled=protected or not actor):
            try:
                store.act(key,actor,'reopen',dict(reason=reason),snapshot['revision'])
                st.rerun()
            except ReviewError as exc: st.error(safe_error(exc))
    with st.expander('Review history'):
        st.caption('Keep independent reviews blind operationally until submission. Adjudication requires a separate educator.')
        st.json(snapshot['history'])
    st.divider()
    if st.button('Export explicitly approved gold snapshots'):
        try:
            # A custom review database is an isolated workspace. Its synthetic
            # or alternate-release exports must not enter the default workspace.
            output = Path(path).resolve().parent/'exports'/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
            approved = store.export_gold(output)
            st.success(f'Exported {len(approved)} explicitly approved examples. Empty splits contain no verified labels.' if principal else f'Exported {len(approved)} explicitly approved examples to {output}. Empty splits contain no verified labels.')
        except (ValueError,OSError) as exc: st.error(safe_error(exc))


if __name__=='__main__':
    main()
