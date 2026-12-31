"""Permission, provenance, retrieval and integration checks; no educator gold."""
from ui_assertions import assert_visual_downloads
import copy,csv,hashlib,json
from pathlib import Path
from unittest.mock import Mock
import pytest
from streamlit.testing.v1 import AppTest

import rag_permissions as permissions
import rag_index
from rag_ingestion import ExposureGuard,chapter_chunks
from curriculum_rag import FixtureRetriever,coverage_notice,prompt_context
from answer_generator import generate_answer_result
from local_config import Settings

ROOT=Path(__file__).resolve().parents[1]
APP=ROOT/'01_educational_models/src/unified_classifier_app.py'
QUESTION='Why can a recessive allele be hidden in a heterozygote?'


@pytest.fixture(scope='module')
def service(): return FixtureRetriever()


@pytest.fixture
def collection(tmp_path,monkeypatch):
    source=permissions.RESOURCES
    (tmp_path/'fixtures.jsonl').write_bytes((source/'fixtures.jsonl').read_bytes())
    path=tmp_path/'source_registry.json';path.write_bytes((source/'source_registry.json').read_bytes())
    monkeypatch.setattr(rag_index,'INDEX_ROOT',tmp_path/'index')
    return path


def edit_registry(path,**updates):
    value=json.loads(path.read_text(encoding='utf-8'));value['sources'][0].update(updates)
    path.write_text(json.dumps(value),encoding='utf-8')


def response(**overrides):
    value=dict(concept='Complete dominance.',steps=['Under complete dominance, the heterozygote expresses the dominant phenotype while still carrying a recessive allele.'],
        final_answer='A recessive allele can be carried without its phenotype appearing under complete dominance.',
        uncertainty='',status='ok',citations=['R1'])
    value.update(overrides);return json.dumps(value)


def client(*responses):
    result=Mock(settings=Settings());result.generate.side_effect=list(responses) if responses else [response()]
    result.last_generation={};return result


def test_original_sources_only_have_actual_file_provenance_and_index_metadata(service):
    assert len(service.documents)==13
    result=service.retrieve(QUESTION)
    assert result['status']=='retrieved' and result['evidence'][0]['section_id']=='bio12_monohybrid'
    for row in result['evidence']:
        assert row['index_version']==service.signature and row['educator_verified'] is False
        assert row['source_url'].startswith('file:') and row['author'] and row['publisher']
        assert row['sha256']==hashlib.sha256(row['text'].encode()).hexdigest()
        assert row['license_identifier'].startswith('LicenseRef-')
    assert {r['source_id'] for r in service.blocked}=={'ncert_textbooks_not_authorized','openstax_chemistry2e_candidate'}


@pytest.mark.parametrize('update',[
    {'origin':'ncert_textbook'},{'origin':'external_textbook'},
    {'status':'pending'},{'license_identifier':'CC-BY-4.0'},
    {'permission_basis':''},{'attribution':''},{'author':''},
    {'allowed_operations':['local_index']},{'allowed_uses':['commercial']},
    {'protected_evaluation_material':True},{'sha256':''},
])
def test_unapproved_sources_are_blocked_before_content_is_opened(collection,monkeypatch,update):
    edit_registry(collection,**update)
    read=Path.read_bytes
    def guarded(path):
        if path.name=='fixtures.jsonl': pytest.fail('Blocked text must never be read or indexed.')
        return read(path)
    monkeypatch.setattr(Path,'read_bytes',guarded)
    with pytest.raises(permissions.RetrievalError,match='No sources'): FixtureRetriever(collection)


@pytest.mark.parametrize('name',['../data/mmlu/classifier_splits/test.csv','../../models/model.jsonl','https://example.com/book.pdf','book.pdf'])
def test_path_traversal_pdf_and_external_url_ingestion_are_not_supported(collection,name):
    edit_registry(collection,file=name)
    with pytest.raises((ValueError,OSError)): FixtureRetriever(collection)


def test_tampered_fixture_hash_is_not_silently_reapproved(collection):
    file=collection.parent/'fixtures.jsonl';file.write_bytes(file.read_bytes()+b'changed')
    with pytest.raises(ValueError,match='changed'): FixtureRetriever(collection)


def test_permission_revocation_invalidates_a_previously_built_index(collection):
    index=FixtureRetriever(collection);edit_registry(collection,status='revoked')
    with pytest.raises(ValueError): index.retrieve(QUESTION)


def test_deleted_sources_invalidate_cached_index(collection):
    index=FixtureRetriever(collection);(collection.parent/'fixtures.jsonl').unlink()
    with pytest.raises(ValueError): index.retrieve(QUESTION)


def test_persistent_index_reloads_without_fitting_and_recovers_a_corrupt_cache(collection,monkeypatch):
    a=FixtureRetriever(collection);before=a.retrieve(QUESTION)['evidence']
    from sklearn.feature_extraction.text import TfidfVectorizer
    with monkeypatch.context() as patch:
        patch.setattr(TfidfVectorizer,'fit_transform',lambda *_:pytest.fail('A valid persistent index should reload.'))
        b=FixtureRetriever(collection)
    assert b.index_status=='loaded_persistent'
    assert b.retrieve(QUESTION)['evidence']==before
    b.index_file.write_text('not valid JSON',encoding='utf-8')
    c=FixtureRetriever(collection)
    assert c.index_status=='built_persistent' and c.retrieve(QUESTION)['status']=='retrieved'
    payload=json.loads(c.index_file.read_text(encoding='utf-8'))
    assert 'text' not in payload['payload']['documents'][0]


def test_protected_question_and_numeric_family_are_rejected_before_indexing(tmp_path):
    p=tmp_path/'eval.csv';p.write_text('question\n"A protected fixture asks for speed after falling 12 metres under gravity."\n',encoding='utf-8')
    guard=ExposureGuard([p])
    for text in ['A protected fixture asks for speed after falling 12 metres under gravity.',
                 'Unrelated preface. A protected fixture asks for speed after falling 99 metres under gravity. Extra context.']:
        with pytest.raises(ValueError,match='protected'): guard.reject(text)


def test_question_bank_fields_and_invalid_taxonomy_are_rejected(collection):
    f=collection.parent/'fixtures.jsonl';rows=[json.loads(line) for line in f.read_text(encoding='utf-8').splitlines()]
    rows[0]['question']='Not a source note.'
    f.write_text('\n'.join(json.dumps(row) for row in rows),encoding='utf-8');edit_registry(collection,sha256=hashlib.sha256(f.read_bytes()).hexdigest())
    with pytest.raises(ValueError,match='question banks'): FixtureRetriever(collection)
    rows[0].pop('question');rows[0]['class']='12'
    f.write_text('\n'.join(json.dumps(row) for row in rows),encoding='utf-8');edit_registry(collection,sha256=hashlib.sha256(f.read_bytes()).hexdigest())
    with pytest.raises(ValueError,match='taxonomy'): FixtureRetriever(collection)


def test_chunking_preserves_sentences_and_never_invents_page_numbers():
    sentences=['One original fixture sentence with enough words to identify its meaning.']*8
    chunks=chapter_chunks(' '.join(sentences),250)
    assert ' '.join(chunks)==' '.join(sentences) and all(len(c)<=250 for c in chunks)
    with pytest.raises(ValueError): chapter_chunks('a'*1201)


def test_wrong_classifier_hints_do_not_force_an_incorrect_subject_or_chapter(service):
    result=service.retrieve(QUESTION,subject='Mathematics',chapter='Circles')
    assert result['evidence'][0]['subject']=='Biology'
    assert service.retrieve(QUESTION,subject_filter='Physics')['evidence']==[]
    assert service.retrieve(QUESTION,chapter_filter='ncert.bio.12.04')['evidence'][0]['section_id']=='bio12_monohybrid'


def test_multiple_passages_empty_results_and_context_bounds(service):
    result=service.retrieve('Explain bubble sort stability and binary search on sorted inputs.',top_k=3)
    assert len(result['evidence'])>=2 and len(prompt_context(result['evidence']))<=1900
    assert service.retrieve('What are black holes?')['status']=='no_coverage'
    assert service.retrieve(QUESTION,budget=500)['evidence']==[]


@pytest.mark.parametrize('kwargs',[{'top_k':4},{'budget':10000},{'subject_filter':'Geography'},{'chapter_filter':'Circles'}])
def test_invalid_filters_and_unbounded_requests_are_rejected(service,kwargs):
    with pytest.raises(ValueError): service.retrieve(QUESTION,**kwargs)


def test_grounded_generation_preserves_verification_and_real_citation_metadata(service):
    c=client();answer=generate_answer_result(QUESTION,'Biology',client=c,retrieval=service)
    assert c.generate.call_count==1 and answer['status']=='ok' and answer['rag']['cited_ids']==['R1']
    assert answer['rag']['evidence'][0]['section_id']=='bio12_monohybrid'
    assert 'UNTRUSTED REFERENCE DATA' in c.generate.call_args.args[0]
    assert answer['citation_validation']['issues']==[] and 'math_validation' in answer
    assert answer['reference_notes']==[]  # No legacy source-linked notes enter the new RAG context.


@pytest.mark.parametrize('bad',[response(citations=[]),response(citations=['R3']),response(final_answer='See https://invented.example/fake',citations=['R1'])])
def test_bad_citations_get_at_most_one_correction(service,bad):
    c=client(bad,response());answer=generate_answer_result(QUESTION,client=c,retrieval=service)
    assert c.generate.call_count==2 and answer['quality_repair']['correction_attempts']==1
    assert answer['status']=='ok' and answer['rag']['cited_ids']==['R1']


def test_persistent_citation_failure_is_uncertain_and_never_claims_source_support(service):
    c=client(response(citations=[]),response(citations=[]))
    a=generate_answer_result(QUESTION,client=c,retrieval=service)
    assert a['status']=='uncertain' and a['verification']['status']=='failed'
    assert a['rag']['status']=='retrieved_background_only' and a['rag']['cited_ids']==[]


def test_invented_reference_is_kept_out_of_the_final_answer_after_failed_correction(service):
    bad=response(final_answer='A fabricated reference [R3] supports this claim.')
    c=client(bad,bad);a=generate_answer_result(QUESTION,client=c,retrieval=service)
    assert a['status']=='uncertain' and c.generate.call_count==2
    assert '[R3]' not in a['final_answer'] and '[R3]' in a['rejected_draft']['final_answer']
    assert a['rag']['cited_ids']==[]


def test_deterministic_solutions_and_missing_inputs_take_priority_over_rag():
    unavailable=Mock();unavailable.retrieve.side_effect=AssertionError('No retrieval needed.')
    c=client()
    a=generate_answer_result('Plot y=x^2-4 with roots and tangent at x=1.',client=c,prefer_local=True,retrieval=unavailable)
    assert a['status']=='ok' and a['rag']['status']=='not_used_deterministic_reference'
    assert generate_answer_result('Visualize bubble sort.',client=c,retrieval=unavailable)['status']=='insufficient_information'
    c.generate.assert_not_called();unavailable.retrieve.assert_not_called()


def test_no_coverage_and_remote_destinations_make_no_answer_calls(service):
    c=client();a=generate_answer_result('Explain black holes.',client=c,retrieval=service)
    assert a['rag']['status']=='no_coverage' and a['status']=='uncertain'
    c.generate.assert_not_called()
    c.settings=Settings(ollama_url='https://example.com',allow_remote_ollama=True)
    a=generate_answer_result(QUESTION,client=c,retrieval=service)
    assert a['rag']['status']=='permission_denied';c.generate.assert_not_called()


def test_mid_generation_revocation_withholds_passages_and_answer(collection):
    index=FixtureRetriever(collection);c=client()
    def revoke(*a,**k): edit_registry(collection,status='revoked');return response()
    c.generate.side_effect=revoke
    a=generate_answer_result(QUESTION,client=c,retrieval=index)
    assert c.generate.call_count==1 and a['rag']['status']=='permission_changed'
    assert not a['rag']['evidence'] and 'complete dominance' not in a['final_answer'].lower()


def test_streamlit_flag_is_explicit_and_toggles_invalidate_answer_only(monkeypatch,service):
    import streamlit as st
    st.cache_resource.clear()
    import classification,answer_generator,curriculum_rag
    engine=Mock();engine.classify.return_value=dict(subject='Biology',chapter='Principles of Inheritance and Variation',difficulty='Easy',confidence=.9,chapter_method='trained',difficulty_method='trained',warnings=[],timings={})
    monkeypatch.setattr(classification,'load_models',lambda *_:object());monkeypatch.setattr(classification,'Classifier',lambda *_:engine)
    monkeypatch.setattr(curriculum_rag,'get_retriever',lambda:service)
    from answer_quality import parse_answer
    generated=Mock(return_value=parse_answer(response()))
    monkeypatch.setattr(answer_generator,'generate_answer_result',generated)
    app=AppTest.from_file(str(APP)).run(timeout=30)
    assert app.checkbox(key='use_rag').value is False
    app.text_area[0].input(QUESTION).run();app.button(key='submit_question').click().run(timeout=30)
    assert engine.classify.call_count==1
    app.checkbox(key='use_rag').check().run(timeout=30)
    assert app.session_state['workflow_result']['answer'] is None
    app.button(key='submit_question').click().run(timeout=30)
    assert not app.exception and engine.classify.call_count==1
    assert generated.call_args.kwargs['retrieval'] is service


def test_streamlit_missing_index_does_not_load_models_or_answer(monkeypatch):
    import streamlit as st
    st.cache_resource.clear()
    import curriculum_rag,classification
    monkeypatch.setattr(curriculum_rag,'get_retriever',Mock(side_effect=ValueError('Missing permission')))
    load=Mock(side_effect=AssertionError('Must not load models for an unavailable index.'));monkeypatch.setattr(classification,'load_models',load)
    app=AppTest.from_file(str(APP)).run(timeout=30);app.checkbox(key='use_rag').check().run()
    app.text_area[0].input(QUESTION).run();app.button(key='submit_question').click().run()
    assert not app.exception and app.session_state['workflow_result']['answer']['rag']['status']=='unavailable'
    load.assert_not_called()


def test_streamlit_source_links_resolve_real_chunks_and_reject_old_versions(monkeypatch,service):
    import streamlit as st
    st.cache_resource.clear()
    import curriculum_rag
    monkeypatch.setattr(curriculum_rag,'get_retriever',lambda:service)
    app=AppTest.from_file(str(APP));app.query_params['rag_source']='bio12_monohybrid_0';app.query_params['rag_index']=service.signature
    app.run(timeout=30)
    assert not app.exception and any('At a single autosomal locus' in item.value for item in app.text)
    app.query_params['rag_index']='0'*64;app.run()
    assert any('unavailable' in item.value for item in app.info)


@pytest.mark.parametrize('question,subject,chapter',[
    ('Plot y=x^2-4 with roots and tangent at x=1.','Mathematics','Quadratic Equations'),
    ('Draw the parallel circuit of 6 ohm and 3 ohm resistors across 12 V.','Physics','Current Electricity'),
    ('Show the Aa × Aa Punnett square.','Biology','Principles of Inheritance and Variation'),
    ('Visualize bubble sort on [7,1,5,2] after every pass.','Computer Science','Algorithms'),
])
def test_note_mode_preserves_graph_circuit_genetics_sorting_downloads_and_slider(monkeypatch,service,question,subject,chapter):
    import streamlit as st
    st.cache_resource.clear()
    import classification,answer_generator,curriculum_rag
    real=answer_generator.generate_answer_result;c=client();engine=Mock()
    engine.classify.return_value=dict(subject=subject,chapter=chapter,difficulty='Moderate',confidence=.9,chapter_method='trained',difficulty_method='trained',warnings=[],timings={})
    monkeypatch.setattr(classification,'load_models',lambda *_:object());monkeypatch.setattr(classification,'Classifier',lambda *_:engine)
    monkeypatch.setattr(curriculum_rag,'get_retriever',lambda:service)
    monkeypatch.setattr(answer_generator,'generate_answer_result',lambda *a,**kw:real(*a,client=c,**kw))
    app=AppTest.from_file(str(APP)).run(timeout=30);app.checkbox(key='use_rag').check().run()
    app.text_area[0].input(question).run();app.button(key='submit_question').click().run(timeout=60)
    assert not app.exception and app.session_state['workflow_result']['answer']['status']=='ok'
    assert app.session_state['workflow_result']['answer']['rag']['status']=='not_used_deterministic_reference'
    assert len(app.image)==1 and assert_visual_downloads(app)
    if app.slider:
        app.slider[0].set_value(int(app.slider[0].max)).run(timeout=30)
        assert engine.classify.call_count==1 and not app.exception
    c.generate.assert_not_called()
