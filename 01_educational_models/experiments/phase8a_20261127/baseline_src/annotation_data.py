"""Pinned Phase 3A inputs and conservative annotation-pilot selection."""
import csv
import hashlib
import json
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RELEASE = ROOT/'reports/phase3_dataset/versions/phase3a_20261022_v1'
REPORT = ROOT/'reports/phase3b_20261023'
SUBJECTS = ('Biology','Chemistry','Computer Science','Mathematics','Physics')
ROLES = ('train_pending_review','validation_pending_review','test_pending_review')
DIFFICULTIES = ('Easy','Moderate','Tough')
JSON_FIELDS = ('source','label_provenance','chapter_candidates','chapter_suggestions','choices',
               'answer_assertions','source_papers','source_question_ids','license_metadata','quality_flags',
               'protected_reasons','raw_occurrence_ids')
# These defects cannot be repaired merely by checking a completeness checkbox.
# Recover a new versioned source item instead of approving its broken local text.
HARD_FLAGS = frozenset({'unresolved_image_placeholder',
    'possible_missing_figure_or_context','possible_option_dependent_stem','unbalanced_markup',
    'short_stem_context_review','lossy_stem_identity_requires_review','malformed_or_empty_choices',
    'possible_encoding_corruption','existing_provisional_incompleteness_flag',
    'possible_answer_or_OCR_contamination','empty_question'})
LABEL_FLAGS = frozenset({'missing_ambiguous_or_conflicted_chapter','missing_or_conflicted_class',
    'missing_or_conflicted_subject','missing_or_conflicted_difficulty','chapter_alias_requires_disambiguation',
    'unmapped_or_out_of_scope_source_chapter','conflicting_chapter_labels','conflicting_class_labels',
    'conflicting_subject_labels','conflicting_difficulty_labels','class_chapter_mismatch',
    'existing_AI_review_not_human_verified'})


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''): h.update(block)
    return h.hexdigest()


def json_text(value):
    return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)


@dataclass
class ReleaseData:
    records: dict
    taxonomy: dict
    fingerprint: str
    version: str


def validate_boundaries(rows):
    roles = defaultdict(set)
    for r in rows:
        role = r['proposed_role']
        if role not in (*ROLES,'protected_legacy_evaluation'): raise ValueError('Unknown split role.')
        if r.get('protected_reasons') and role != 'protected_legacy_evaluation':
            raise ValueError('Protected data cannot become training/evaluation candidates.')
        if r.get('prior_training_exposure') and role in ROLES[1:]:
            raise ValueError('Prior-training exposure in new evaluation.')
        for field in ('family_group_id','leakage_group_id'):
            if not r.get(field): raise ValueError('Missing leakage group.')
            roles[(field,r[field])].add(role)
        for paper in r.get('source_papers',[]): roles[('paper',paper)].add(role)
    if any(len(v)>1 for v in roles.values()): raise ValueError('Family or paper crosses split roles.')


def load_release(directory=RELEASE):
    directory = Path(directory)
    manifest = json.loads((directory/'manifest.json').read_text(encoding='utf-8'))
    for name in ('human_review_queue.csv','taxonomy.json'):
        if digest(directory/name) != manifest['output_sha256'][name]:
            raise ValueError(f'Pinned Phase 3A file changed: {name}. Create a reviewed new release.')
    records = {}
    with (directory/'human_review_queue.csv').open(encoding='utf-8-sig',newline='') as f:
        for raw in csv.DictReader(f):
            row = dict(raw)
            for field in JSON_FIELDS: row[field] = json.loads(row[field])
            row['prior_training_exposure'] = row['prior_training_exposure'] == 'True'
            if row['question_id'] in records: raise ValueError('Duplicate question ID.')
            records[row['question_id']] = row
    validate_boundaries(records.values())
    catalog = json.loads((directory/'taxonomy.json').read_text(encoding='utf-8'))
    taxonomy = {r['chapter_id']:r for r in catalog['chapters']}
    if len(taxonomy) != len(catalog['chapters']): raise ValueError('Duplicate taxonomy ID.')
    fingerprint = hashlib.sha256(json_text({name:digest(directory/name) for name in
        ('manifest.json','human_review_queue.csv','taxonomy.json')}).encode('utf-8')).hexdigest()
    return ReleaseData(records,taxonomy,fingerprint,manifest['dataset_version'])


def release_signature(directory=RELEASE):
    """Cheap cache invalidation; load_release still verifies full SHA-256s."""
    directory=Path(directory)
    return tuple((str((directory/name).resolve()),(directory/name).stat().st_mtime_ns,(directory/name).stat().st_size)
                 for name in ('manifest.json','human_review_queue.csv','taxonomy.json'))


def pilot_reason(row):
    if row['proposed_role'] != 'train_pending_review': return 'not_training_candidate'
    if row.get('protected_reasons'): return 'protected'
    if HARD_FLAGS.intersection(row['quality_flags']): return 'missing_or_ambiguous_context'
    if 'source_id_text_or_choice_collision' in row['quality_flags']: return 'source_identity_collision'
    if row['subject'] not in SUBJECTS: return 'subject_missing'
    # Missing source options alone do not make an independently answerable stem
    # unreviewable. They remain a mandatory explicit resolution at approval.
    # Option-dependent stems are still rejected by HARD_FLAGS above.
    return ''


def make_pilot(data, per_subject=30):
    if type(per_subject) is not int or not 1 <= per_subject <= 30: raise ValueError('Pilot is capped at 150 items.')
    selected, seen = [], set()
    available, excluded = Counter(), Counter()
    # Stable, family-diverse sample; no raw question-random re-splitting.
    candidates = sorted(data.records.values(),key=lambda r:hashlib.sha256(('pilot42|'+r['question_id']).encode()).hexdigest())
    for row in candidates:
        reason = pilot_reason(row)
        if reason:
            excluded[reason] += 1
            continue
        available[row['subject']] += 1
        if sum(r['subject']==row['subject'] for r in selected) >= per_subject: continue
        if row['family_group_id'] in seen: continue
        selected.append(row)
        seen.add(row['family_group_id'])
    summary = dict(target_per_subject=per_subject,maximum=per_subject*5,selected=len(selected),seed=42,
        by_subject={s:sum(r['subject']==s for r in selected) for s in SUBJECTS},
        eligible_before_family_sampling={s:available[s] for s in SUBJECTS},
        shortages={s:per_subject-sum(r['subject']==s for r in selected) for s in SUBJECTS},
        exclusion_reasons=dict(excluded),split='train_pending_review only',gold_labels=0,
        status='eligible_for_human_review_only; completeness and labels not certified')
    return selected,summary
