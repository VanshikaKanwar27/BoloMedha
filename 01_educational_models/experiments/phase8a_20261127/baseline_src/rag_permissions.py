"""Permission-gated local fixture retrieval; no downloads or textbook ingestion.

Only original project fixtures are supported by this version. External license
metadata never authorizes ingestion. TF-IDF retrieval changes no classifier.
"""
import hashlib
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[2]
RESOURCES=ROOT/'01_educational_models/rag_resources'
REGISTRY=RESOURCES/'source_registry.json'
TAXONOMY=ROOT/'reports/phase3_dataset/versions/phase3a_20261022_v1/taxonomy.json'
PROTECTED=(ROOT/'reports/phase3_dataset/versions/phase3a_20261022_v1/protected_legacy_evaluation.csv',
           ROOT/'01_educational_models/data/expanded/protected_evaluation_questions.csv')
PURPOSE='local_educational_prototype'
REVISION='phase7-fixture-retrieval-v1'
OPERATIONS={'local_index','local_qwen_context','local_display'}


class RetrievalError(ValueError): pass


def _sha(value): return hashlib.sha256(value).hexdigest()


def _read_json(path,limit=200000):
    if path.stat().st_size>limit: raise RetrievalError('Metadata is too large.')
    value=json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(value,dict): raise RetrievalError('Expected a metadata object.')
    return value


def authorized(source,purpose=PURPOSE):
    if not isinstance(source,dict) or not isinstance(source.get('allowed_uses'),list) or not isinstance(source.get('allowed_operations'),list): return False
    if any(not isinstance(source.get(k),str) or not source[k].strip() for k in ('title','author','publisher','attribution','permission_basis')): return False
    return (purpose==PURPOSE and source.get('origin')=='original_project_fixture'
        and source.get('status')=='allowed_local_fixture'
        and source.get('protected_evaluation_material') is False
        and source.get('educator_verified') is False
        and source.get('commercial_use') is False
        and source.get('redistribution_authorized') is False
        and source.get('license_identifier')=='LicenseRef-RoboVaani-Original-Prototype-Fixture'
        and PURPOSE in source.get('allowed_uses',[])
        and OPERATIONS<=set(source.get('allowed_operations',[]))
        and bool(source.get('permission_basis')) and bool(source.get('attribution'))
        and bool(source.get('author')) and isinstance(source.get('sha256'),str)
        and bool(re.fullmatch(r'[a-f0-9]{64}',source['sha256'])) and isinstance(source.get('file'),str))


def _protected_paths():
    return (*PROTECTED,*sorted((ROOT/'01_educational_models/data/evaluation').rglob('*.csv')),
            *sorted((ROOT/'tests/fixtures').glob('rag_*.csv')))


def snapshot(registry=REGISTRY,purpose=PURPOSE):
    """Authorize before touching source files; hash-check permitted bytes."""
    registry=Path(registry).resolve();meta=_read_json(registry)
    if meta.get('intended_use')!=purpose or purpose!=PURPOSE:
        raise RetrievalError('This collection is restricted to the local educational prototype.')
    sources=meta.get('sources')
    if not isinstance(sources,list) or len(sources)>25: raise RetrievalError('Invalid source registry.')
    seen=set();allowed=[];blocked=[]
    for source in sources:
        if not isinstance(source,dict): raise RetrievalError('Invalid source metadata.')
        key=source.get('source_id')
        if not isinstance(key,str) or not re.fullmatch(r'[a-z0-9_]{1,80}',key) or key in seen:
            raise RetrievalError('Duplicate or invalid source identity.')
        seen.add(key)
        if not authorized(source,purpose):
            blocked.append(dict(source_id=key,status=source.get('status','unapproved')))
            continue  # No content path is resolved, opened, embedded or copied.
        name=source.get('file','')
        if not isinstance(name,str) or not name: raise RetrievalError('Missing fixture file.')
        path=(registry.parent/name).resolve()
        if (not isinstance(name,str) or not name or not path.is_relative_to(registry.parent)
                or path==registry or path.suffix!='.jsonl' or path.stat().st_size>64000):
            raise RetrievalError('Only bounded original JSONL fixture files inside this collection are accepted.')
        body=path.read_bytes()
        if _sha(body)!=source.get('sha256'): raise RetrievalError('An allowed source changed; review its hash before use.')
        allowed.append((source,body))
    if not allowed: raise RetrievalError('No sources have permission for this use.')
    protected_hashes=[]
    for p in _protected_paths():
        if not p.is_file(): raise RetrievalError('Protected evaluation exclusion metadata is unavailable.')
        protected_hashes.append((str(p),_sha(p.read_bytes())))
    payload=dict(registry=_sha(registry.read_bytes()),taxonomy=_sha(TAXONOMY.read_bytes()),
                 allowed=[(s['source_id'],_sha(body)) for s,body in allowed],protected=protected_hashes,revision=REVISION)
    return _sha(json.dumps(payload,sort_keys=True).encode()),allowed,blocked


