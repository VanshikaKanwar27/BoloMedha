"""Conservative script/lexical hints and exact technical-span preservation."""
from collections import Counter
from dataclasses import dataclass
import re, unicodedata

@dataclass(frozen=True)
class Detection:
    language: str
    evidence: str
    method: str = 'script/curated lexical heuristic; not calibrated language identification'

ROMAN_HINDI = frozenset('kya ka ki ke hai hain ko karo karein kijiye dikhao batao samjhao samjhaao nikalo nikaalo kitna kitni iska iske aur par hatao saare sabhi banao dikhaiye'.split())

def detect_language(text):
    if not isinstance(text,str) or not text.strip():return Detection('unknown','No text supplied.')
    if re.search(r'[\u0900-\u097f]',text):return Detection('hi','Devanagari script detected; mixed technical English may also be present.')
    words=set(re.findall(r'[a-z]+',text.casefold()))
    if len(words & ROMAN_HINDI)>=2 or words & {'samjhao','dikhao','batao','hatao','nikaalo','hai','hain','hoga','hogi'}:
        return Detection('hi-Latn','Curated Roman-Hindi markers; manual language selection can correct this hint.')
    if any(c.isalpha() and 'LATIN' not in unicodedata.name(c,'') and c not in 'αβγδθλμπρσωΩΔ' for c in text):
        return Detection('unknown','Unsupported or ambiguous script; choose a supported input language or supply English.')
    return Detection('en','Latin script or mathematical text; this does not prove the language is English.')

# Priorities are intentional: never alter code, then explicit math, then equations,
# chemical formulae and numerical/unit literals. These are preservation checks,
# not a scientific parser or a translation-equivalence proof.
PATTERNS = (
    r'```[\s\S]*?```|`[^`\n]+`',
    r'https?://[^\s<>)\]]+',
    r'\$\$[\s\S]*?\$\$|\$[^$\n]+\$|\\\([\s\S]*?\\\)|\\\[[\s\S]*?\\\]',
    r'\bSELECT\b[^;\n]*(?:;|$)',
    r'(?<!\w)(?:\d*\s*)?(?:[A-Z][a-z]?\d*[₀-₉]*)(?:\s*\+\s*\d*\s*(?:[A-Z][a-z]?\d*[₀-₉]*)+)*\s*(?:->|→|⇌|<=>)\s*\d*\s*(?:[A-Z][a-z]?\d*[₀-₉]*)+(?:\s*\+\s*\d*\s*(?:[A-Z][a-z]?\d*[₀-₉]*)+)*',
    r'(?<!\w)(?:[a-zA-Z]\w*(?:\([^()\n]*\))?|\d+)(?:\s*(?:<=|>=|!=|[=+*/^−×<>≤≥-])\s*[a-zA-Z0-9()._²³]+)+',
    r'\b(?:[A-Z][a-z]?[0-9₀-₉]*)(?:[A-Z][a-z]?[0-9₀-₉]*)+\b|\b(?:DNA|RNA|ATP|SQL|pH|SMILES|Tt|TT|tt|Aa|AA|aa)\b',
    r'(?<![\w])[+-]?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?(?:\s*(?:kg|mg|cm|mm|km|mol|Hz|kJ|mL|m/s|g/mol|mol/L|ohms?|volts?|amperes?|newtons?|joules?|watts?|degrees|N|J|W|V|A|K|Ω|%|s|m|g|L)\b)?',
    r'[ΩαβγδθλμπρσωΔ%]|\b(?:kg|cm|mm|mol|Hz|kJ|mL|g/mol|mol/L)\b',
    r'\((?:g|s|l|aq)\)|\b\d+(?:\.\d+)?[A-Za-zΩ][A-Za-z0-9^/]*\b',
    r'\b[A-Za-z]{2}\s*[xX×*]\s*[A-Za-z]{2}\b',
    r'\b(?:[A-Z][a-z]?[0-9₀-₉]*)+[+-](?!\w)',
    r'\bR\d{1,3}\b',
)

def technical_spans(text,terms=()):
    spans=[]
    for pattern in PATTERNS:
        for match in re.finditer(pattern,text,flags=re.I if pattern.startswith(r'\bSELECT') else 0):
            a,b=match.span()
            # Sentence punctuation is not part of an un-delimited expression.
            if pattern.startswith(r'(?<!\w)(?:[a-zA-Z]'):
                while b>a and text[b-1]=='.':b-=1
            spans.append((a,b))
    for term in terms:
        for match in re.finditer(r'(?<!\w)'+re.escape(term)+r'(?!\w)',text,re.I):
            spans.append(match.span())
    merged=[]
    for a,b in sorted(spans):
        if merged and a<=merged[-1][1]:merged[-1]=(merged[-1][0],max(b,merged[-1][1]))
        else:merged.append((a,b))
    return merged

def signature(text):
    return Counter(text[a:b] for a,b in technical_spans(text))

@dataclass(frozen=True)
class ProtectedText:
    masked: str
    values: tuple

    def restore(self,text):
        if not isinstance(text,str) or not text.strip() or len(text)>16000:
            raise ValueError('Empty or oversized language result.')
        tokens=re.findall(r'__BM_LOCK_\d{4}__',text)
        expected=[f'__BM_LOCK_{i:04d}__' for i in range(len(self.values))]
        if tokens!=expected:raise ValueError('Technical content was removed, reordered or duplicated; language result rejected.')
        prose=re.sub(r'__BM_LOCK_\d{4}__','',text)
        if '__BM_' in prose or re.search(r'\d',prose):
            raise ValueError('New numerical content or invalid placeholders appeared; language result rejected.')
        if re.search(r'[\x00-\x08\x0b-\x1f]|!\[|<\s*(?:script|iframe|img)\b|https?://',prose,re.I):
            raise ValueError('Unexpected active content or source links in language result.')
        for token,value in zip(expected,self.values):text=text.replace(token,value)
        return text

def protect(text,terms=()):
    if not isinstance(text,str) or not text.strip() or len(text)>6000 or '__BM_' in text:
        raise ValueError('Use complete text up to 6,000 characters without reserved language placeholders.')
    parts=[];values=[];end=0
    for start,stop in technical_spans(text,terms):
        parts.extend((text[end:start],f'__BM_LOCK_{len(values):04d}__'));values.append(text[start:stop]);end=stop
    parts.append(text[end:])
    return ProtectedText(''.join(parts),tuple(values))
