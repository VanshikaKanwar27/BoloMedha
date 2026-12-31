"""Local lexical index, metadata filters and versioned persistence."""
from functools import lru_cache
from pathlib import Path
import json,re
from threading import RLock
import uuid
from rag_permissions import ROOT,REGISTRY,PURPOSE,REVISION,RetrievalError,snapshot,_sha,_read_json,TAXONOMY,_protected_paths
from rag_ingestion import ingest_sources

INDEX_ROOT=ROOT/'01_educational_models/rag_index'
INDEX_LOCK=RLock()
INDEX_FORMAT='tfidf-json-csr-v1'

class FixtureRetriever:
    def __init__(self,registry=REGISTRY,purpose=PURPOSE):
        self.registry=Path(registry).resolve();self.purpose=purpose
        signature,allowed,self.blocked=snapshot(self.registry,purpose)
        self.signature=signature
        self.documents,self.taxonomy=ingest_sources(allowed,self.registry)
        from sklearn.feature_extraction.text import TfidfVectorizer
        self.vectorizer=TfidfVectorizer(ngram_range=(1,2),sublinear_tf=True,stop_words='english',max_features=10000)
        from importlib.metadata import version
        self.index_file=INDEX_ROOT/(self.signature+'_'+version('scikit-learn').replace('.','_'))/'index.json'
        with INDEX_LOCK:
            try:
                self._load_index();self.index_status='loaded_persistent'
            except (OSError,ValueError,KeyError,TypeError):
                self.matrix=self.vectorizer.fit_transform([' '.join([r['title'],r['chapter'],r['text']]) for r in self.documents])
                self._save_index();self.index_status='built_persistent'

    def _save_index(self):
        base=INDEX_ROOT.resolve();path=self.index_file.resolve()
        if not path.is_relative_to(base): raise RetrievalError('Index path escaped the separate cache directory.')
        payload=dict(format=INDEX_FORMAT,signature=self.signature,
            documents=[(r['id'],r['sha256']) for r in self.documents],
            vocabulary={k:int(v) for k,v in self.vectorizer.vocabulary_.items()},idf=self.vectorizer.idf_.tolist(),
            matrix=dict(data=self.matrix.data.tolist(),indices=self.matrix.indices.tolist(),indptr=self.matrix.indptr.tolist(),shape=list(self.matrix.shape)))
        encoded=json.dumps(payload,sort_keys=True,separators=(',',':'))
        envelope=json.dumps(dict(sha256=_sha(encoded.encode()),payload=payload),sort_keys=True,separators=(',',':'))
        path.parent.mkdir(parents=True,exist_ok=True)
        temporary=path.with_name('index_'+uuid.uuid4().hex+'.tmp')
        temporary.write_text(envelope,encoding='utf-8');temporary.replace(path)

    def _load_index(self):
        import numpy as np
        from scipy.sparse import csr_matrix
        if self.index_file.stat().st_size>5000000: raise RetrievalError('Index cache is too large.')
        envelope=_read_json(self.index_file,5000000);p=envelope['payload']
        encoded=json.dumps(p,sort_keys=True,separators=(',',':'))
        if envelope['sha256']!=_sha(encoded.encode()) or p['format']!=INDEX_FORMAT or p['signature']!=self.signature:
            raise RetrievalError('Invalid index version or checksum.')
        if p['documents']!=[[r['id'],r['sha256']] for r in self.documents]: raise RetrievalError('Index documents do not match permitted content.')
        vocab=p['vocabulary'];idf=np.asarray(p['idf'],dtype=float);matrix=p['matrix']
        if not isinstance(vocab,dict) or not 1<=len(vocab)<=10000 or any(type(v)is not int for v in vocab.values()) or set(vocab.values())!=set(range(len(vocab))): raise RetrievalError('Invalid feature mapping.')
        canonical_tokens={t for r in self.documents for t in self.vectorizer.build_analyzer()(' '.join([r['title'],r['chapter'],r['text']]))}
        if set(vocab)-canonical_tokens: raise RetrievalError('Cached features are not from the permitted passages.')
        if idf.shape!=(len(vocab),) or not np.isfinite(idf).all() or (idf<=0).any(): raise RetrievalError('Invalid IDF weights.')
        shape=tuple(matrix['shape']);data=np.asarray(matrix['data'],dtype=float)
        indices=np.asarray(matrix['indices']);indptr=np.asarray(matrix['indptr'])
        if shape!=(len(self.documents),len(vocab)) or len(data)>100000 or len(indices)!=len(data): raise RetrievalError('Invalid index shape.')
        if indices.dtype.kind not in 'iu' or indptr.dtype.kind not in 'iu' or len(indptr)!=shape[0]+1 or indptr[0]!=0 or indptr[-1]!=len(data) or (np.diff(indptr)<0).any(): raise RetrievalError('Invalid sparse index.')
        if not np.isfinite(data).all() or (data<0).any() or (indices<0).any() or (indices>=len(vocab)).any(): raise RetrievalError('Invalid sparse weights.')
        self.matrix=csr_matrix((data,indices,indptr),shape=shape)
        if not np.allclose(np.sqrt(self.matrix.multiply(self.matrix).sum(axis=1)).A.ravel(),1,atol=1e-6): raise RetrievalError('Invalid normalization.')
        self.vectorizer.vocabulary_=vocab;self.vectorizer.fixed_vocabulary_=True;self.vectorizer.idf_=idf

    def assert_current(self):
        try: current,*_=snapshot(self.registry,self.purpose)
        except (OSError,ValueError,TypeError,KeyError) as exc:
            raise RetrievalError('Current source permissions/content could not be validated.') from exc
        if current!=self.signature: raise RetrievalError('Source permissions or content changed; rebuild retrieval before use.')

    def retrieve(self,question,subject='',chapter='',top_k=2,budget=1900,subject_filter='',chapter_filter=''):
        self.assert_current()
        if not isinstance(question,str) or not 1<=len(question)<=4000: raise RetrievalError('Invalid retrieval question.')
        if type(top_k) is not int or not 1<=top_k<=3 or type(budget) is not int or not 500<=budget<=2400:
            raise RetrievalError('Invalid bounded retrieval limits.')
        if subject_filter and subject_filter not in {r['subject'] for r in self.taxonomy.values()}: raise RetrievalError('Unknown subject filter.')
        if chapter_filter and chapter_filter not in self.taxonomy: raise RetrievalError('Use a canonical chapter ID for an explicit chapter filter.')
        scores=(self.matrix@self.vectorizer.transform([question]).T).toarray().ravel()
        ranked=sorted(range(len(scores)),key=lambda i:(-(float(scores[i])+.025*(self.documents[i]['subject']==subject)+.015*(self.documents[i]['chapter']==chapter)),self.documents[i]['id']))
        evidence=[]
        for i in ranked:
            if subject_filter and self.documents[i]['subject']!=subject_filter: continue
            if chapter_filter and self.documents[i]['chapter_id']!=chapter_filter: continue
            if scores[i]<.18: continue  # A heuristic relevance floor, not a probability or evaluated accuracy.
            doc=dict(self.documents[i],citation_id='R'+str(len(evidence)+1),relevance=float(scores[i]),index_version=self.signature,
                     citation_url='?rag_source='+self.documents[i]['id']+'&rag_index='+self.signature)
            proposed=evidence+[doc]
            if len(prompt_context(proposed))>budget: continue  # Never truncate a source into a misleading fragment.
            evidence=proposed
            if len(evidence)==top_k: break
        return dict(status='retrieved' if evidence else 'no_coverage',evidence=evidence,
            fingerprint=self.signature,blocked_sources=self.blocked,index_status=self.index_status,
            coverage='Small original AI-assisted fixture collection; not NCERT textbook content or educator gold.',
            score_meaning='TF-IDF lexical relevance, not classifier confidence or factual correctness.')


def prompt_context(evidence):
    return json.dumps([dict(id=e['citation_id'],title=e['title'],subject=e['subject'],chapter=e['chapter'],passage=e['text'], **({'page': e['page']} if 'page' in e else {})) for e in evidence],ensure_ascii=False)


@lru_cache(maxsize=4)
def _cached(registry,signature):
    result=FixtureRetriever(registry)
    if result.signature!=signature: raise RetrievalError('Collection changed while building the local index.')
    return result


def get_retriever():
    signature,*_=snapshot()
    return _cached(str(REGISTRY.resolve()),signature)


