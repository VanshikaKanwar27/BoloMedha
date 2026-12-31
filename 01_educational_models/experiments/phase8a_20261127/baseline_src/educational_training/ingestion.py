"""Versioned publisher imports, conservative family exclusion and split gates."""
import argparse
import ast
from collections import Counter, defaultdict
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path
import re
import unicodedata

from annotation_data import RELEASE, SUBJECTS, load_release
from rag_permissions import _protected_paths
from .rights import ROOT, REGISTRY, load_acquisition, sha, within, write_json


def jsonl_rows(path):
    # Unicode U+0085/U+2028 can occur inside valid JSON strings. splitlines()
    # would split those characters and corrupt a valid publisher record.
    return [json.loads(line) for line in Path(path).read_text(encoding='utf-8').split('\n') if line.strip()]


def normalize(text, family=False):
    text = unicodedata.normalize('NFKC', text).casefold().replace('−', '-')
    if family:
        text = re.sub(r'\d+(?:[.,]\d+)*', '#', text)
    return ' '.join(re.findall(r'\w+|[^\w\s]', text))


def map_chapter(label,subject,class_level=None):
    """Map an explicit source label, never infer a chapter from question words."""
    if not label: return dict(status='missing',chapter_id=None,candidates=[])
    candidates=[]
    for key,row in load_release().taxonomy.items():
        if row['subject']!=subject or class_level and row['class']!=str(class_level): continue
        names=[key,row['chapter'],*row.get('aliases',[])]
        if normalize(label) in {normalize(name) for name in names}: candidates.append(key)
    return dict(status='exact_source_label_mapping' if len(candidates)==1 else 'human_review_required',
                chapter_id=candidates[0] if len(candidates)==1 else None,candidates=sorted(candidates))


def safe_number(expression):
    """Arithmetic only; source annotations are data, never executable Python."""
    tree = ast.parse(expression.replace(',', '').strip(), mode='eval')
    if len(list(ast.walk(tree))) > 40:
        raise ValueError('Arithmetic expression too large.')
    def value(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            if len(str(node.value)) > 50:
                raise ValueError('Number too large.')
            result = Decimal(str(node.value))
        elif isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            result = value(node.operand) * (-1 if isinstance(node.op, ast.USub) else 1)
        elif isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult, ast.Div)):
            a, b = value(node.left), value(node.right)
            result = a+b if isinstance(node.op, ast.Add) else a-b if isinstance(node.op, ast.Sub) else a*b if isinstance(node.op, ast.Mult) else a/b
        else:
            raise ValueError('Not a supported scalar arithmetic annotation.')
        if not result.is_finite() or abs(result) > Decimal('1e30'):
            raise ValueError('Arithmetic outside bounded range.')
        return result
    return value(tree.body)


def arithmetic_reference_check(explanation):
    annotations = re.findall(r'<<([^<>]+)>>', explanation)
    if not annotations:
        return False
    try:
        for annotation in annotations:
            if annotation.count('=') != 1:
                return False
            left, right = annotation.split('=')
            if abs(safe_number(left)-safe_number(right)) > Decimal('0.000001'):
                return False
    except (ValueError, SyntaxError, ArithmeticError, InvalidOperation):
        return False
    return True


def imported_rows(acquisition):
    acquisition = Path(acquisition).resolve()
    manifest = load_acquisition(acquisition)
    rows = []
    def add(key, local_id, question, answer, explanation, split, **extra):
        source = manifest['sources'][key]['metadata']
        row = dict(question_id=key+':'+str(local_id), question=question.strip(),
            answer_options=[], correct_answer=answer, worked_explanation=explanation,
            subject='Mathematics' if key == 'gsm8k' else 'Computer Science',
            chapter=None, chapter_id=None, difficulty=None, exam_type=None, **{'class': None},
            source=key, source_url=source['source_url'], license=source['license'],
            permissions=dict(commercial_training=True, noncommercial_training=True),
            attribution=source['attribution'], verification_status='publisher_reference_not_local_educator_gold',
            label_provenance={'subject':'Publisher explicitly scopes this original collection to mathematics/Python programming; no item-level educator subject review.'},
            answer_verification='not_locally_verified', source_paper_id=None,
            publisher_split=split, split=split, quality_flags=[], **extra)
        if not row['question'] or len(row['question']) > 4000 or not row['correct_answer']:
            row['quality_flags'].append('missing_or_unbounded_essential_field')
        if re.search(r'\[image\]|(?:see|shown in|following) (?:the )?(?:figure|diagram)|which of the following', question, re.I):
            row['quality_flags'].append('possible_missing_context_or_options')
        rows.append(row)
    for split in ('train', 'test'):
        path = acquisition/'gsm8k'/(split+'.jsonl')
        for i, source in enumerate(jsonl_rows(path)):
            explanation = source['answer']
            final = re.search(r'####\s*([-+]?\d[\d,.]*(?:/\d+)?)\s*$', explanation)
            family = sha(normalize(source['question'], True).encode())
            role = 'validation' if split == 'train' and int(family[:8], 16) % 5 == 0 else split
            add('gsm8k', split+':'+str(i), source['question'], final[1] if final else '', explanation, role)
            rows[-1]['publisher_split'] = split
            rows[-1]['answer_verification'] = ('publisher_human_reference_arithmetic_annotations_checked'
                if final and arithmetic_reference_check(explanation) else 'publisher_reference_arithmetic_check_incomplete')
    for source in json.loads((acquisition/'mbpp_sanitized/sanitized.json').read_text(encoding='utf-8')):
        n = source['task_id']
        split = 'train' if 601 <= n <= 974 else 'validation' if 511 <= n <= 600 else 'test' if 11 <= n <= 510 else 'prompt_excluded'
        add('mbpp_sanitized', n, source['prompt'], source['code'], '', split,
            reference_code=source['code'], reference_tests=source['test_list'],
            reference_imports=source.get('test_imports', []))
    return rows


class Families:
    def __init__(self, n): self.parent = list(range(n))
    def find(self, x):
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]; x = self.parent[x]
        return x
    def join(self, a, b): self.parent[self.find(a)] = self.find(b)


def group_families(rows, threshold=.92):
    """Threshold fixed before acquisition. Near families are joined transitively."""
    import numpy as np
    from sklearn.feature_extraction.text import TfidfVectorizer
    groups = Families(len(rows)); exact = {}; family = {}; papers = {}
    for i, row in enumerate(rows):
        for index, key in ((exact, normalize(row['question'])), (family, normalize(row['question'], True))):
            if key in index: groups.join(i, index[key])
            else: index[key] = i
        if row.get('source_paper_id'):
            key = (row['source'], row['source_paper_id'])
            if key in papers: groups.join(i, papers[key])
            else: papers[key] = i
    matrix = TfidfVectorizer(analyzer='char_wb', ngram_range=(3, 5), max_features=30000,
                             dtype=np.float32).fit_transform([normalize(r['question'], True) for r in rows])
    near_pairs = 0
    for start in range(0, len(rows), 128):
        block = (matrix[start:start+128] @ matrix.T).tocoo()
        for a, b in zip(block.row[block.data >= threshold], block.col[block.data >= threshold]):
            a = int(a)+start; b = int(b)
            if a < b:
                groups.join(a, b); near_pairs += 1
    members = defaultdict(list)
    for i in range(len(rows)): members[groups.find(i)].append(i)
    for indices in members.values():
        identity = sha('|'.join(sorted(rows[i]['question_id'] for i in indices)).encode())
        roles = {rows[i]['split'] for i in indices}
        subjects = {rows[i]['subject'] for i in indices}
        answers = defaultdict(set)
        for i in indices: answers[normalize(rows[i]['question'])].add(rows[i]['correct_answer'])
        conflict = len(subjects) > 1 or any(len(a) > 1 for a in answers.values())
        for i in indices:
            rows[i]['question_family_id'] = identity
            if len(roles) > 1: rows[i]['quality_flags'].append('family_crosses_publisher_or_reserved_split')
            if conflict: rows[i]['quality_flags'].append('conflicting_exact_question_or_subject_labels')
    return dict(families=len(members), near_pairs=near_pairs,
                exact_duplicate_occurrences=len(rows)-len(exact), numeric_family_occurrences=len(rows)-len(family))


def protected_questions():
    import csv
    paths = set(_protected_paths())
    data = load_release()
    texts = [r['question'] for r in data.records.values()
             if r.get('protected_reasons') or r['proposed_role'] != 'train_pending_review']
    for path in paths:
        with path.open(encoding='utf-8-sig', newline='') as f:
            texts.extend(r['question'] for r in csv.DictReader(f) if r.get('question'))
    return texts


def protected_signature():
    return sha(json.dumps(sorted(sha(normalize(q).encode()) for q in protected_questions())).encode())


def mark_protected(rows):
    import numpy as np
    from sklearn.feature_extraction.text import HashingVectorizer
    protected = list(dict.fromkeys(normalize(q, True) for q in protected_questions()))
    vectorizer = HashingVectorizer(analyzer='char_wb', ngram_range=(3,5), n_features=2**18,
                                  alternate_sign=False, dtype=np.float32)
    matrix = vectorizer.transform(protected)
    blocked = set(); exact = set(protected)
    for start in range(0, len(rows), 128):
        texts = [normalize(r['question'], True) for r in rows[start:start+128]]
        scores = (vectorizer.transform(texts) @ matrix.T).tocoo()
        blocked.update(start+int(i) for i in scores.row[scores.data >= .90])
        blocked.update(start+i for i,q in enumerate(texts) if q in exact)
    families = {rows[i]['question_family_id'] for i in blocked}
    for row in rows:
        if row['question_family_id'] in families: row['quality_flags'].append('protected_or_exposed_evaluation_family')
    return dict(direct_overlap=len(blocked), excluded_families=len(families),
                method='Exact, numeric-family and >=0.90 hashed character-cosine screening; not a semantic contamination guarantee.')


def prepare(acquisition, output):
    output = within(output); output.mkdir(parents=True, exist_ok=False)
    rows = imported_rows(acquisition)
    grouping = group_families(rows); contamination = mark_protected(rows)
    seen = set()
    for row in rows:
        key = normalize(row['question'])
        if key in seen: row['quality_flags'].append('duplicate_occurrence')
        seen.add(key)
        if row['quality_flags'] or row['split'] == 'prompt_excluded': row['split'] = 'quarantine'
    # A defect excludes its entire family, so a validation variant cannot leak.
    bad = {r['question_family_id'] for r in rows if r['split'] == 'quarantine'}
    for row in rows:
        if row['question_family_id'] in bad:
            if row['split'] != 'quarantine': row['quality_flags'].append('quarantined_family')
            row['split'] = 'quarantine'
    path = output/'records.jsonl'
    path.write_text(''.join(json.dumps(r, ensure_ascii=False)+'\n' for r in rows), encoding='utf-8')
    result = dict(status='prepared_source_references_not_educator_gold', records=len(rows),
        acquisition=str(Path(acquisition).resolve()), acquisition_sha256=sha((Path(acquisition)/'acquisition.json').read_bytes()),
        catalog_sha256=sha(REGISTRY.read_bytes()), protected_signature=protected_signature(),
        records_sha256=sha(path.read_bytes()), grouping=grouping, contamination=contamination,
        by_subject_split={s:dict(Counter(r['split'] for r in rows if r['subject']==s)) for s in SUBJECTS},
        missing={k:sum(not r.get(k) for r in rows) for k in ('chapter','difficulty','exam_type','source_paper_id','worked_explanation')},
        flags=dict(Counter(f for r in rows for f in r['quality_flags'])), educator_gold=0,
        split_strategy='Preserve official test/prompt boundaries; derive GSM8K validation from training numeric families with seed-free SHA split. Quarantine all cross-boundary families, never move them into training.',
        paper_independence='Unknown: original collections supply no reliable paper IDs. No paper/source-independent accuracy claim.',
        source_independence='One acquired source per subject; source and subject are confounded.')
    write_json(output/'manifest.json', result)
    print(json.dumps(result, indent=2), flush=True)
    return result


def load_prepared(directory):
    directory = within(directory)
    manifest = json.loads((directory/'manifest.json').read_text(encoding='utf-8'))
    if sha((directory/'records.jsonl').read_bytes()) != manifest['records_sha256']:
        raise ValueError('Prepared records changed.')
    if sha(REGISTRY.read_bytes()) != manifest['catalog_sha256'] or protected_signature() != manifest['protected_signature']:
        raise ValueError('Rights or protected evaluation boundaries changed; prepare a new dataset version.')
    acquisition = Path(manifest['acquisition'])
    load_acquisition(acquisition)
    if sha((acquisition/'acquisition.json').read_bytes()) != manifest['acquisition_sha256']:
        raise ValueError('The acquisition manifest changed.')
    rows = jsonl_rows(directory/'records.jsonl')
    canonical = {r['question_id']:r for r in imported_rows(acquisition)}
    validate_id_inventory(rows,canonical)
    for row in rows:
        original = canonical[row['question_id']]
        for field in ('question','subject','chapter','difficulty','exam_type','correct_answer','worked_explanation','publisher_split','source_paper_id','verification_status'):
            if row[field] != original[field]: raise ValueError('An imported source field was manufactured or changed: '+field)
        if row['split'] not in ('train','validation','test','quarantine') or row['split'] != 'quarantine' and (row['split'] != original['split'] or row['quality_flags']):
            raise ValueError('Unapproved split reassignment or incomplete record.')
    validate_splits(rows)
    return rows, manifest


def validate_id_inventory(rows,canonical):
    ids=[r['question_id'] for r in rows]
    if len(set(ids))!=len(ids) or set(ids)!=set(canonical):
        raise ValueError('Prepared inventory must retain every publisher ID exactly once, including quarantined and reserved items.')


def validate_splits(rows):
    groups = defaultdict(set)
    for row in rows:
        if row['split'] == 'quarantine': continue
        groups[('family',row['question_family_id'])].add(row['split'])
        if row.get('source_paper_id'): groups[('paper',row['source'],row['source_paper_id'])].add(row['split'])
    if any(len(roles)>1 for roles in groups.values()): raise ValueError('Family or paper leakage.')


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--acquisition',required=True);parser.add_argument('--output',required=True)
    args=parser.parse_args();prepare(args.acquisition,args.output)
