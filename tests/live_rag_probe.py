"""Opt-in RAG measurements. Outputs experiment JSON, never evaluation gold."""
import argparse,csv,json,sys,time,sqlite3,os
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'01_educational_models/src'))


def cases():
    with (ROOT/'tests/fixtures/rag_retrieval_cases.csv').open(encoding='utf-8-sig',newline='') as f: return list(csv.DictReader(f))


def retrieval_measurements(output):
    from curriculum_rag import FixtureRetriever
    start=time.perf_counter();r=FixtureRetriever();initial=time.perf_counter()-start
    rows=[]
    for row in cases():
        start=time.perf_counter();result=r.retrieve(row['question']);elapsed=time.perf_counter()-start
        sections=[e['section_id'] for e in result['evidence']]
        expected=row['expected_section'];rank=sections.index(expected)+1 if expected in sections else None
        rows.append(dict(row,result=result,latency_ms=1000*elapsed,rank=rank,
            top1_correct=bool(expected and sections and sections[0]==expected),
            chapter_correct=bool(expected and result['evidence'] and result['evidence'][0]['chapter_id']==row['expected_chapter']),
            correctly_rejected=not expected and not sections))
    positives=[v for v in rows if v['expected_section']];negatives=[v for v in rows if not v['expected_section']]
    import numpy as np
    result=dict(status='Fixed author-designed synthetic retrieval checks; not educator gold or general accuracy.',
        corpus_sources=len({d['source_id'] for d in r.documents}),chunks=len(r.documents),
        sections=len({d['section_id'] for d in r.documents}),chapter_coverage=sorted({(d['subject'],d['class'],d['chapter']) for d in r.documents}),
        supported_questions=len(positives),unsupported_questions=len(negatives),
        top1_hits=sum(v['top1_correct'] for v in positives),chapter_top1_hits=sum(v['chapter_correct'] for v in positives),
        top2_hits=sum(v['rank'] is not None for v in positives),mrr=sum(1/v['rank'] if v['rank'] else 0 for v in positives)/len(positives),
        irrelevant_rejections=sum(v['correctly_rejected'] for v in negatives),
        constructor_seconds=initial,index_status=r.index_status,index_version=r.signature,index_bytes=r.index_file.stat().st_size,
        sparse_array_bytes=sum(a.nbytes for a in (r.matrix.data,r.matrix.indices,r.matrix.indptr)),features=r.matrix.shape[1],
        retrieval_p50_ms=float(np.percentile([v['latency_ms'] for v in rows],50)),retrieval_p95_ms=float(np.percentile([v['latency_ms'] for v in rows],95)),
        blocked_sources=r.blocked,rows=rows,
        limitation='One original fixture collection. Lexical relevance, source attribution and chapter labels are not factual-entailment or educator accuracy measurements.')
    save(output/'retrieval.json',result)
    print(json.dumps({k:v for k,v in result.items() if k not in ('rows','chapter_coverage')},indent=2),flush=True)


def save(path,value): path.write_text(json.dumps(value,indent=2,ensure_ascii=False,default=str,allow_nan=False),encoding='utf-8')


def client():
    from ollama_client import OllamaClient
    class Recorder(OllamaClient):
        def __init__(self): super().__init__();self.calls=[]
        def generate(self,prompt,**kwargs):
            if len(self.calls)>=12: raise RuntimeError('Bounded comparison call budget exhausted.')
            event=dict(answer=kwargs.get('answer',False));self.calls.append(event);start=time.perf_counter()
            try: return super().generate(prompt,**kwargs)
            finally: event.update(seconds=time.perf_counter()-start,metadata=self.last_generation)
    return Recorder()


def comparison(output):
    from curriculum_rag import FixtureRetriever
    from answer_generator import generate_answer_result
    r=FixtureRetriever();c=client();rows=[]
    for row in [x for x in cases() if x['id'] in ('RP1','RB1')]:
        tax=r.taxonomy[row['expected_chapter']]
        for mode in ('baseline','rag'):
            start=time.perf_counter();n=len(c.calls)
            try:
                answer=generate_answer_result(row['question'],tax['subject'],tax['chapter'],client=c,prefer_local=True,
                    **({'retrieval':r} if mode=='rag' else {}))
                item=dict(id=row['id'],mode=mode,question=row['question'],answer=answer)
            except Exception as exc: item=dict(id=row['id'],mode=mode,error=str(exc))
            item.update(seconds=time.perf_counter()-start,calls=len(c.calls)-n)
            rows.append(item);save(output/'comparison.json',dict(rows=rows,calls=c.calls,
                method='Matched question/context, same local Qwen/options; baseline then RAG. No test tuning. Two developer-authored prompts; no educator-reviewed accuracy claim.',
                factual_consistency='Full reasoning requires manual review; listed deterministic checks and citation identifiers only.'))
            print(row['id'],mode,round(item['seconds'],3),'seconds',item['calls'],'calls',item.get('error'),flush=True)


def streamlit_probe(output):
    import torch
    torch.set_num_threads(4)
    from classification import Classifier,load_models
    from answer_generator import generate_answer_result
    from curriculum_rag import get_retriever
    from streamlit.testing.v1 import AppTest
    r=get_retriever();c=client();start=time.perf_counter();bundle=load_models();load_seconds=time.perf_counter()-start
    engine=Classifier(bundle,client=c);q=next(v['question'] for v in cases() if v['id']=='RB1')
    start=time.perf_counter()
    with patch('classification.load_models',return_value=bundle),patch('classification.Classifier',return_value=engine),patch(
        'answer_generator.generate_answer_result',side_effect=lambda *a,**kw:generate_answer_result(*a,client=c,**kw)):
        app=AppTest.from_file(str(ROOT/'01_educational_models/src/unified_classifier_app.py')).run(timeout=60)
        default=app.checkbox(key='use_rag').value
        app.checkbox(key='use_rag').check().run(timeout=60)
        app.text_area[0].input(q).run();app.button(key='submit_question').click().run(timeout=600)
        answer=app.session_state['workflow_result'];n=len(c.calls)
        evidence=answer.get('answer',{}).get('rag',{}).get('evidence',[])
        if evidence:
            app.query_params['rag_source']=evidence[0]['id'];app.query_params['rag_index']=r.signature
            app.run(timeout=60)
        result=dict(default_rag=default,workflow=answer,calls=c.calls,seconds=time.perf_counter()-start,
            model_load_seconds=load_seconds,source_view_extra_calls=len(c.calls)-n,
            source_view_visible=any('At a single autosomal locus' in x.value for x in app.text),
            errors=[x.value for x in app.error],exceptions=[x.message for x in app.exception])
        from annotation_data import REPORT
        copied=output/'educator_probe.sqlite3'
        with sqlite3.connect((REPORT/'annotation/reviews.sqlite3').as_uri()+'?mode=ro',uri=True) as src:
            with sqlite3.connect(copied) as dst: src.backup(dst)
        with patch.dict(os.environ,{'ROBOVAANI_ANNOTATION_DB':str(copied)}):
            teacher=AppTest.from_file(str(ROOT/'01_educational_models/src/annotation_dashboard.py')).run(timeout=60)
            result['educator']=dict(errors=[x.value for x in teacher.error],exceptions=[x.message for x in teacher.exception],isolated_database=str(copied))
        save(output/'streamlit.json',result)
        print('Streamlit',round(result['seconds'],3),'seconds',len(c.calls),'calls',result['exceptions'],flush=True)
        if result['exceptions'] or answer.get('error') or result['educator']['exceptions']: raise RuntimeError('Live application workflow failed.')


def live(output):
    for name,action in [('compare',comparison),('streamlit',streamlit_probe)]:
        path=output/name;path.mkdir();action(path)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['retrieval','compare','streamlit','live'])
    parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    from phase6_experiments import experiment_directory
    output=experiment_directory(args.output)
    {'retrieval':retrieval_measurements,'compare':comparison,'streamlit':streamlit_probe,'live':live}[args.action](output)


if __name__=='__main__':main()
