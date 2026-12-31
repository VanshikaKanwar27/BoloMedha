"""Session-owned upload controls and optional illustration display."""
import hashlib
import json
import streamlit as st
from branding import download_name
from session_documents import DocumentError, DocumentRetriever, SessionDocuments, TesseractOCR, extract_pdf


def controls():
    from rag_streamlit import local_display_allowed

    if 'pdf_session' not in st.session_state:
        st.session_state['pdf_session'] = SessionDocuments()
    session = st.session_state['pdf_session']
    service, error = None, None
    enabled = False
    with st.expander('Learn from your PDFs'):
        local = local_display_allowed()
        if not local:
            st.info('PDF processing is available only with the local-only server configuration.')
        permission = st.checkbox('I have permission to process these documents locally.', key='pdf_permission', disabled=not local)
        files = st.file_uploader('Choose up to four PDFs (10 MiB each)', type=['pdf'],
                                accept_multiple_files=True, key='pdf_files_'+str(st.session_state.get('pdf_upload_revision', 0)), max_upload_size=10, disabled=not local)
        ocr = st.checkbox('Use optional local OCR for scanned pages', value=False, key='pdf_ocr', disabled=not local)
        if st.button('Load selected PDFs', key='load_pdfs', disabled=not files or not permission or not local):
            try:
                if not local or not permission:raise DocumentError('Processing permission and local-only access are required.')
                if len(files) > 4 or sum(f.size for f in files) > 20 * 1024 * 1024:
                    raise DocumentError('Select at most four PDFs totalling at most 20 MiB.')
                documents = []
                with st.spinner('Extracting PDF text locally…'):
                    for uploaded in files:
                        documents.append(extract_pdf(uploaded.name, uploaded.getvalue(), permitted=True,
                                                     ocr=TesseractOCR() if ocr else None))
                # Apply the batch after all files parse, retaining the prior session on failure.
                if len(set(session.documents) | {d.id for d in documents}) > 4:
                    raise DocumentError('Clear the prior PDFs before adding more than four documents.')
                for doc in documents:
                    session.add(doc)
            except (DocumentError, ImportError):
                st.error('PDF loading failed. Check permission, supported size, encryption, searchable text and optional extraction/OCR dependencies.')
        if session.documents:
            for doc in session.documents.values():
                st.caption(f'{doc.name} · {doc.total_pages} pages')
                for warning in doc.warnings:
                    st.info(warning)
            selected = st.multiselect('Documents to search', list(session.documents),
                                      default=list(session.documents), key='pdf_selection',
                                      format_func=lambda key: session.documents[key].name)
            enabled = st.checkbox('Answer from selected PDFs', key='use_pdfs', disabled=not local) and local
            summary = st.checkbox('Summary mode (bounded sample of selected documents)', key='pdf_summary')
            if enabled:
                if not permission:
                    error = 'Confirm processing permission to use uploaded documents.'
                else:
                    try:
                        # Rebuild only when this session's content, selection or mode changes.
                        key = (session.signature(), tuple(sorted(selected)), summary)
                        if st.session_state.get('pdf_retriever_key') != key:
                            st.session_state['pdf_retriever'] = DocumentRetriever(session, selected, summary=summary)
                            st.session_state['pdf_retriever_key'] = key
                        service = st.session_state['pdf_retriever']
                    except DocumentError as exc:
                        error = str(exc)
            if st.button('Clear uploaded documents', key='clear_pdfs'):
                session.clear()
                st.session_state['pdf_upload_revision'] = st.session_state.get('pdf_upload_revision', 0) + 1
                for key in ('pdf_retriever', 'pdf_retriever_key', 'workflow_result'):
                    st.session_state.pop(key, None)
                service, enabled = None, False
                st.rerun()
        st.caption('PDF text and indexes stay in this browser session’s server memory. Closing a session may not immediately release memory. No upload is added to training or the curriculum index. OCR requires separate local tools.')
        if error:
            st.info(error)
    revision = hashlib.sha256(json.dumps([session.signature(), enabled,
        getattr(service, 'selected', None), getattr(service, 'summary', None), permission, error]).encode()).hexdigest()
    return dict(enabled=enabled, service=service, error=error, filters={}, revision=revision)


def show_document_sources(answer):
    data = answer.get('rag', {})
    if data.get('origin') != 'uploaded_pdf':
        return
    session = st.session_state.get('pdf_session')
    if session is None or session.signature() != data['fingerprint']:
        st.info('Uploaded sources changed or were cleared. Submit again for page citations.')
        return
    st.subheader('Uploaded PDF evidence')
    st.caption('Voice highlighting is unavailable for PDF figures without validated region annotations. OCR text alone does not locate an object or anatomical structure.')
    st.caption(data.get('coverage', ''))
    st.caption('Page references identify retrieved text. They do not independently verify the model’s claims. The anatomy diagrams use separate fixed references.')
    for evidence in data.get('evidence', []):
        doc = session.documents.get(evidence['document_id'])
        if doc is None:
            continue
        with st.expander(f"{evidence['citation_id']} · {doc.name} · page {evidence['page']}"):
            st.text(evidence['text'])


def show_image_controls(question):
    from educational_images import ImageProviderError, configured_provider, create_illustration, requested
    from visual_learning import build_visual

    if not requested(question):
        return
    if build_visual(question).spec is not None:
        st.caption('A supported deterministic diagram is provided in Visual Explanation.')
        return
    st.subheader('Educational illustration')
    st.caption('Generative illustrations can contain incorrect labels, anatomy or scientific detail.')
    try:
        provider = configured_provider()
    except ImageProviderError as exc:
        st.info(str(exc))
        return
    if provider is None:
        st.info('No image backend is configured. Set ROBOVAANI_IMAGE_URL to a compatible local image service to enable generation.')
        return
    token = hashlib.sha256(question.encode()).hexdigest()
    if st.button('Generate AI illustration', key='generate_image'):
        try:
            with st.spinner('Generating an illustration with the configured local provider…'):
                result = create_illustration(question, provider)
            st.session_state['generated_illustration'] = (token, result)
        except ImageProviderError as exc:
            st.info(str(exc))
    saved = st.session_state.get('generated_illustration')
    if saved and saved[0] == token:
        result = saved[1]
        st.image(result.png, caption=result.disclosure)
        st.caption('Voice highlighting is unavailable for this unstructured image: no validated element regions were supplied. No bounding boxes or object locations are inferred.')
        st.download_button('Download AI illustration PNG', result.png, download_name('ai_illustration','png'), 'image/png', key='download_ai_image')
