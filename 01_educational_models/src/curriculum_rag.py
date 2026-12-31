"""Answer-facing local RAG interface; never downloads external documents."""
import json,re
from urllib.parse import urlparse
from rag_permissions import RetrievalError,REGISTRY,PURPOSE,snapshot
from rag_index import FixtureRetriever,get_retriever,prompt_context

def local_context_destination(client):
    from local_config import Settings
    settings=getattr(client,'settings',None)
    return isinstance(settings,Settings) and urlparse(settings.ollama_url).hostname in ('localhost','127.0.0.1','::1')


def citation_issues(answer,retrieval,question):
    allowed={e['citation_id'] for e in retrieval['evidence']}
    citations=answer.get('citations',[])
    text=' '.join([answer['concept'],*answer['steps'],answer['final_answer']])
    mentioned=set(re.findall(r'\[(R\d+)\]',text))
    issues=[]
    if retrieval.get('origin') == 'uploaded_pdf':
        pages = {e['page'] for e in retrieval['evidence']}
        if any(int(n) not in pages for n in re.findall(r'\bpage\s+(\d+)\b', text, re.I)):
            issues.append(dict(code='pdf_unknown_page', message='Use the retrieved citation IDs and their actual page numbers only.'))
    if set(citations)-allowed or mentioned-allowed:
        issues.append(dict(code='rag_unknown_citation',message='Use only retrieved citation IDs; do not invent sources.'))
    if answer['status']=='ok' and not citations:
        issues.append(dict(code='rag_missing_citation',message='Identify the retrieved note IDs supporting the response in citations.'))
    if any(url not in question for url in re.findall(r'https?://[^\s<>]+',text)):
        issues.append(dict(code='rag_invented_url',message='Use supplied note IDs for references; do not invent external source links.'))
    return issues


def coverage_notice(reason,status='no_coverage'):
    from answer_quality import parse_answer
    from answer_reliability import uncertain_draft
    result=parse_answer(json.dumps(uncertain_draft('Local-note mode could not supply permitted supporting material. '+reason+' Turn off local-note mode to use the standard answer workflow.')))
    result.update(rag=dict(status=status,evidence=[],cited_ids=[],reason=reason),
        verification=dict(status='not_checked',checks_applied=[],issues=[],coverage='No grounded solution was generated.'),
        quality_repair=dict(generation_attempts=0,correction_attempts=0,initial_issues=[]),
        answer_source='Local-note coverage notice',generation_trace=[])
    return result
