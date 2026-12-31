"""Explicit local-note controls and permission-checked local source links."""
import hashlib
import json
import os
import re
import streamlit as st


def local_display_allowed():
    from app_security import local_host
    return os.getenv('ROBOVAANI_ALLOW_NONLOCAL')!='1' and local_host(st.get_option('server.address'))


def controls():
    from curriculum_rag import get_retriever
    local=local_display_allowed()
    enabled=st.checkbox('Use local curriculum notes (prototype)',value=False,key='use_rag',disabled=not local) and local
    service=None;error=None;filters={}
    if enabled:
        try:
            service=get_retriever()
            st.caption(f'Index ready: {len(service.documents)} original fixture passages. AI-assisted drafts; educator review pending. No textbook content indexed.')
            with st.expander('Choose notes to search (optional)'):
                subjects=['All subjects']+sorted({r['subject'] for r in service.documents})
                subject=st.selectbox('Subject for notes',subjects,key='rag_subject_filter')
                if subject!='All subjects': filters['subject_filter']=subject
                chapters=['']+sorted({r['chapter_id'] for r in service.documents if subject=='All subjects' or r['subject']==subject})
                if st.session_state.get('rag_chapter_filter','') not in chapters: st.session_state['rag_chapter_filter']=''
                chapter=st.selectbox('Chapter for notes',chapters,format_func=lambda c:service.taxonomy[c]['chapter'] if c else 'Any covered chapter',key='rag_chapter_filter')
                if chapter: filters['chapter_filter']=chapter
                st.caption('These optional filters apply only to note retrieval. Classifier predictions do not force a chapter filter.')
        except (ValueError,OSError,TypeError,KeyError):
            error='No permitted index is ready. Review the local source registry or turn off local-note mode.'
            st.info(error)
    revision=hashlib.sha256(json.dumps(dict(enabled=enabled,index=service.signature if service else None,filters=filters,error=error),sort_keys=True).encode()).hexdigest()
    return dict(enabled=enabled,service=service,filters=filters,error=error,revision=revision)


def _note(note):
    st.subheader(note['title'])
    st.caption(note['subject']+' · Class '+note['class']+' · '+note['chapter'])
    st.text(note['text'])  # Untrusted source text is never HTML, executable code or an external image.
    st.caption(note['attribution'])
    with st.expander('Source and permission details'):
        st.json({k:note[k] for k in ('source_id','source_title','source_url','section_id','author','publisher','license_identifier','license_url','sha256','educator_verified')})


def source_view():
    key=st.query_params.get('rag_source');version=st.query_params.get('rag_index')
    if not key: return
    if not local_display_allowed(): st.info('Local source viewing is not enabled for this server.');return
    if not re.fullmatch(r'[a-z0-9_]{1,90}',key) or not isinstance(version,str) or not re.fullmatch(r'[a-f0-9]{64}',version):
        st.info('Invalid local source reference.');return
    try:
        from curriculum_rag import get_retriever
        service=get_retriever();service.assert_current()
        if version!=service.signature: raise ValueError('Source version changed.')
        note=next(r for r in service.documents if r['id']==key)
    except (ValueError,OSError,StopIteration,TypeError):
        st.info('That source is unavailable or its permission/version has changed.');return
    st.info('Local source view. This is an original fixture, not an NCERT/OpenStax textbook passage.')
    _note(note)


def show_sources(answer):
    if answer.get('rag', {}).get('origin') == 'uploaded_pdf':
        from multimodal_ui import show_document_sources
        show_document_sources(answer)
        return
    data=answer.get('rag')
    if not data: return
    if data['status']=='not_used_deterministic_reference':
        st.caption('An existing calculation/reference path was used; retrieval was not needed.');return
    if not data.get('evidence'):
        st.caption('Local-note status: '+data['status'].replace('_',' '));return
    try:
        from curriculum_rag import get_retriever
        service=get_retriever();service.assert_current()
        if service.signature!=data['fingerprint']: raise ValueError('Changed source version.')
        canonical={r['id']:r for r in service.documents}
        if any(e['id'] not in canonical or e['sha256']!=canonical[e['id']]['sha256'] for e in data['evidence']): raise ValueError('Invalid source reference.')
    except (ValueError,OSError,KeyError,TypeError):
        st.info('Referenced notes changed or are unavailable. Resubmit to recheck permissions.');return
    st.subheader('Retrieved source evidence')
    st.caption('Original AI-assisted fixture notes. Citations identify retrieved material; they do not certify factual entailment or the full explanation. Calculations and visuals are checked separately.')
    if data['status']!='used': st.caption('These notes are background only; the final response was not verified against them.')
    for evidence in data['evidence']:
        note=canonical[evidence['id']]
        title=re.sub(r'([\\`*_{}\[\]()#+.!|>])',r'\\\1',note['title'])
        label=evidence['citation_id']+(' — cited: ' if evidence['citation_id'] in data.get('cited_ids',[]) else ' — retrieved background: ')
        url='?rag_source='+note['id']+'&rag_index='+service.signature
        st.markdown('['+label+title+']('+url+')')
        with st.expander(evidence['citation_id']+' — source passage'):
            _note(note)
