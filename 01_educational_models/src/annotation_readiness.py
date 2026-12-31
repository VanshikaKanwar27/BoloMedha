"""Fail-closed balanced pilot readiness; never creates approvals or gold labels."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path

from annotation_data import SUBJECTS, load_release, pilot_reason


def readiness_reason(row):
    reason=pilot_reason(row)
    if reason: return reason
    if 'source_options_not_preserved' in row['quality_flags']:
        return 'original_options_missing_without_completeness_approval'
    if not row.get('raw_occurrence_ids') or not row.get('label_provenance'):
        return 'untraceable_source_record'
    sources=row.get('source',[]);licenses=row.get('license_metadata',{})
    if not sources or any(not licenses.get(s,{}).get('declared_license') or
                          not licenses.get(s,{}).get('reference') or s.startswith('local:') for s in sources):
        return 'source_or_license_evidence_missing'
    return ''


def balanced_pilot(data, total=100):
    if type(total) is not int or total%len(SUBJECTS) or not 5<=total<=150:
        raise ValueError('Use a multiple of five between 5 and 150.')
    quota=total//len(SUBJECTS);eligible=[];excluded=Counter();reviewable=Counter()
    for row in data.records.values():
        if not pilot_reason(row): reviewable[row['subject']]+=1
        reason=readiness_reason(row)
        if reason: excluded[reason]+=1
        else: eligible.append(row)
    by_subject=defaultdict(dict)
    for row in sorted(eligible,key=lambda r:hashlib.sha256(('pilot6b42|'+r['question_id']).encode()).hexdigest()):
        by_subject[row['subject']].setdefault(row['family_group_id'],row)
    # Match quota slots to families. Reassigning avoids a greedy cross-subject
    # family choice preventing a balanced pilot when one is actually possible.
    slots=[(s,i) for s in SUBJECTS for i in range(quota)]
    assigned={}
    def place(slot,seen):
        for family in by_subject[slot[0]]:
            if family in seen: continue
            seen.add(family)
            if family not in assigned or place(assigned[family],seen):
                assigned[family]=slot;return True
        return False
    for slot in slots: place(slot,set())
    possible=Counter(slot[0] for slot in assigned.values())
    selected=[by_subject[slot[0]][family] for family,slot in assigned.items()]
    allowed=len(selected)==total
    summary=dict(status='ready_for_educator_review_only' if allowed else 'blocked_insufficient_eligible_records',
        requested_total=total,target_per_subject=quota,seed=42,
        reviewable_under_existing_pilot_policy={s:reviewable[s] for s in SUBJECTS},
        eligible_complete_items={s:sum(r['subject']==s for r in eligible) for s in SUBJECTS},
        eligible_unique_families={s:len(by_subject[s]) for s in SUBJECTS},
        feasible_places_by_subject={s:possible[s] for s in SUBJECTS},
        shortages={s:quota-possible[s] for s in SUBJECTS},exclusions=dict(excluded),
        selected=total if allowed else 0,gold_labels_created=0,approvals_created=0,
        release_fingerprint=data.fingerprint,
        provenance_caveat='Declared source/license metadata permits review, not a certification of underlying rights, educator labels or training eligibility.',
        completeness_policy='Missing original options require explicit completeness approval; no approval is invented. Protected and validation/test records are excluded.')
    return (sorted(selected,key=lambda r:r['question_id']) if allowed else []),summary


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();rows,summary=balanced_pilot(load_release())
    from phase6_experiments import experiment_directory
    args.output=experiment_directory(args.output)
    (args.output/'readiness.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    if rows:
        # Original unverified labels/provenance stay intact. No reference
        # answers, review identities or approvals are generated.
        (args.output/'pilot_candidates.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf-8')
    print(json.dumps(summary,indent=2))
    if not rows: raise SystemExit(2)


if __name__=='__main__': main()
