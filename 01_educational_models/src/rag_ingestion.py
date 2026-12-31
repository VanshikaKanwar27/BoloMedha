"""Original-note extraction and protected-family exclusion; no PDF readers."""
from collections import defaultdict
import csv,json,re
from pathlib import Path
from rag_permissions import RetrievalError,_sha,_read_json,TAXONOMY,_protected_paths

def _tokens(text,family=False):
    words=re.findall(r'[a-z]+|\d+(?:\.\d+)?|[+*/=×-]',text.casefold().replace('−','-'))
    return ['#' if re.fullmatch(r'\d+(?:\.\d+)?',w) else w for w in words] if family else words


class ExposureGuard:
    """Hash-only exclusion lookup; protected text is never retrieval material."""
    def __init__(self,paths):
        self.exact=defaultdict(set);self.family=defaultdict(set)
        for p in paths:
            with Path(p).open(encoding='utf-8-sig',newline='') as f:
                for row in csv.DictReader(f):
                    text=row.get('question','').strip()
                    if not text: continue
                    for family,index in [(False,self.exact),(True,self.family)]:
                        tokens=_tokens(text,family)
                        if tokens: index[len(tokens)].add(_sha(' '.join(tokens).encode()))

    def reject(self,text):
        for family,index in [(False,self.exact),(True,self.family)]:
            tokens=_tokens(text,family)
            for length,hashes in index.items():
                if length>len(tokens): continue
                # Short common phrases are not evidence of copying a record;
                # exact whole-note matches are still rejected at every length.
                offsets=range(len(tokens)-length+1) if length>=6 else ([0] if length==len(tokens) else [])
                if any(_sha(' '.join(tokens[i:i+length]).encode()) in hashes for i in offsets):
                    raise RetrievalError('A proposed passage overlaps protected evaluation text or a numeric variant.')


def chapter_chunks(text,maximum=800):
    """Sentence-aware bounded chunks; each input section belongs to one chapter."""
    if type(maximum) is not int or not 250<=maximum<=1200: raise RetrievalError('Invalid chunk bound.')
    pieces=re.split(r'(?<=[.!?])\s+|\n\s*\n',text.strip());chunks=[];current=''
    for sentence in pieces:
        if len(sentence)>maximum: raise RetrievalError('A fixture sentence is too long; curate it without truncating its meaning.')
        proposed=(current+' '+sentence).strip()
        if current and len(proposed)>maximum: chunks.append(current);current=sentence
        else: current=proposed
    if current: chunks.append(current)
    return chunks


def ingest_sources(allowed,registry):
    taxonomy={r['chapter_id']:r for r in _read_json(TAXONOMY)['chapters']}
    guard=ExposureGuard(_protected_paths());documents=[];ids=set()
    for source,body in allowed:
        for line in body.decode('utf-8').splitlines():
            if not line.strip(): continue
            row=json.loads(line)
            if set(row)!={'id','title','subject','class','chapter_id','text'}:
                raise RetrievalError('Only original explanatory notes are accepted, not question banks or dataset records.')
            if any(not isinstance(v,str) for v in row.values()): raise RetrievalError('Passage fields must be text.')
            if not re.fullmatch(r'[a-z0-9_]{1,80}',row['id']) or row['id'] in ids: raise RetrievalError('Invalid passage identity.')
            if not 80<=len(row['text'])<=1600 or not 1<=len(row['title'])<=150: raise RetrievalError('Use bounded curated passages.')
            tax=taxonomy.get(row['chapter_id'])
            if not tax or tax['subject']!=row['subject'] or tax['class']!=row['class']:
                raise RetrievalError('Passage metadata does not match the frozen taxonomy.')
            guard.reject(row['text']);ids.add(row['id'])
            for i,chunk in enumerate(chapter_chunks(row['text'])):
                documents.append(dict(row,id=row['id']+'_'+str(i),section_id=row['id'],text=chunk,
                    chapter=tax['chapter'],source_id=source['source_id'],source_title=source['title'],author=source['author'],
                    publisher=source.get('publisher',source['author']),attribution=source['attribution'],
                    license_identifier=source['license_identifier'],
                    license_url=Path(registry).as_uri()+'#'+source['source_id'],
                    source_url=(Path(registry).parent/source['file']).resolve().as_uri()+'#'+row['id'],
                    locator=source['file']+'#'+row['id']+':'+str(i),sha256=_sha(chunk.encode()),educator_verified=False))
    if not 1<=len(documents)<=100: raise RetrievalError('Accepts 1–100 original fixture chunks.')
    return documents,taxonomy


