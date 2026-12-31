"""Reproducible read-only model/data audit and bounded answer diagnostics.

Machine-readable experiment evidence only. Historical tests are opt-in and
cannot feed the candidate trainer. Automated checks never assert educator gold.
"""
import argparse
from collections import Counter
import csv
from dataclasses import asdict
import json
from pathlib import Path
import platform
import re
import time

from annotation_data import RELEASE, REPORT, ROOT, SUBJECTS, digest, load_release
from evaluation_utils import metrics
from phase6_experiments import (ReadOnlyReviews, compare_candidates,
                               experiment_directory, write_json)
from training_baseline import TrainingConfig

BASE = ROOT/'01_educational_models'
TASKS = {
    'subject': ('mmlu/classifier_splits', 'train.csv', 'subject', 'mmlu_distilbert/model.safetensors'),
    'mathematics_chapter': ('jee/topic/clean/splits/mathematics', 'train.csv', 'topic', 'jee_math_topic_balanced_logistic_regression.joblib'),
    'physics_chapter': ('jee/topic/clean/splits/physics', 'train.csv', 'topic', 'jee_physics_topic_balanced.joblib'),
    'difficulty': ('jee/difficulty_splits', 'train_final.csv', 'difficulty', 'jee_difficulty_balanced.joblib'),
}
ANSWER_CASES = {
    'ethanol_structure': ('Chemistry', 'Alcohols, Phenols and Ethers', 'Draw ethanol and highlight its alcohol functional group. Explain the structure.'),
    'ethanol_dehydration': ('Chemistry', 'Alcohols, Phenols and Ethers', 'Show the dehydration reaction of ethanol to ethene. Draw the molecular structures of the reactant and products, and explain the reaction conditions.'),
    'unsupported_organic': ('Chemistry', 'Organic Chemistry', 'Draw the oxidation mechanism of ethanol with every intermediate.'),
    'math': ('Mathematics', 'Quadratic Equations', 'Plot y=x^2-6*x+8 with roots, vertex and tangent at x=4.'),
    'parallel': ('Physics', 'Current Electricity', 'Draw the parallel circuit of 6 ohm and 3 ohm resistors across a 12 V power supply. Calculate equivalent resistance, total current and both branch currents.'),
    'genetics': ('Biology', 'Principles of Inheritance and Variation', 'Two heterozygous pea plants (Tt × Tt) are crossed, where T is dominant for tallness. Show the Punnett square, genotype and phenotype ratios and probability of a short offspring.'),
    'equilibrium': ('Chemistry', 'Equilibrium', 'At constant temperature, does increasing pressure change the equilibrium position and K for N2(g) + 3H2(g) ⇌ 2NH3(g)? Explain.'),
    'dna': ('Biology', 'Molecular Basis of Inheritance', 'Compare DNA replication and transcription: identify the template and product of each process.'),
    'sql': ('Computer Science', 'SQL', 'Write an SQL query to find departments with more than three employees and display each department name and its average salary, ordered by average salary descending. Assume a table employees(department, salary).'),
    'sorting': ('Computer Science', 'Algorithms', 'Given the array [5, 2, 8, 1, 3], show the array after each pass of bubble sort in ascending order, using left-to-right comparisons.'),
    'missing_sort': ('Computer Science', 'Algorithms', 'Visualize bubble sort and move the sorting slider.'),
    'missing_energy': ('Chemistry', 'Thermodynamics', 'Show the reaction-energy diagram with supplied energy values.'),
}


def read_csv(path):
    with Path(path).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def preservation_snapshot():
    paths = [p for folder in (BASE/'models', BASE/'data') for p in folder.rglob('*') if p.is_file()]
    paths += [REPORT/'annotation/reviews.sqlite3', RELEASE/'manifest.json',
              BASE/'src/inference_policy.py', BASE/'src/answer_generator.py']
    return {p.relative_to(ROOT).as_posix():digest(p) for p in sorted(paths) if p.exists()}


def dataset_audit(output):
    """Reuse detailed family audit only when its pinned inputs/outputs match."""
    manifest = json.loads((RELEASE/'manifest.json').read_text(encoding='utf-8'))
    mismatches = [name for name,h in manifest['input_files'].items()
                  if not (ROOT/name).is_file() or digest(ROOT/name)!=h]
    changed_outputs = [name for name,h in manifest['output_sha256'].items()
                       if not (RELEASE/name).is_file() or digest(RELEASE/name)!=h]
    known = set(manifest['input_files'])
    unlisted = [p for p in (BASE/'data').rglob('*')
                 if p.is_file() and p.suffix in ('.csv','.json','.jsonl','.parquet')
                 and p.relative_to(ROOT).as_posix() not in known]
    auxiliary_metadata=[]
    new_files=[]
    for path in unlisted:
        # This pre-existing holdout manifest contains counts/hashes, no training
        # records. Check its binding rather than treating it as new questions.
        if path == BASE/'data/evaluation/prototype_v2/freeze.json':
            metadata=json.loads(path.read_text(encoding='utf-8'))
            if metadata.get('sha256') == digest(path.with_name('heldout_v2.csv')):
                auxiliary_metadata.append(dict(path=str(path),sha256=digest(path),kind='holdout_freeze_metadata'))
                continue
        new_files.append(path.relative_to(ROOT).as_posix())
    if mismatches or changed_outputs or new_files:
        raise ValueError('Re-audit required; inputs or audit outputs changed: '+
                         str(dict(inputs=mismatches, outputs=changed_outputs, new_files=new_files)))
    data = load_release()
    store = ReadOnlyReviews(REPORT/'annotation/reviews.sqlite3', data)
    with store.connect() as db:
        annotation = dict(events=db.execute('SELECT count(*) FROM events').fetchone()[0],
            approved_records=db.execute("SELECT count(*) FROM items WHERE state='approved'").fetchone()[0])
    annotation['validated_gold_records'] = len(store.approved_records())
    result = dict(pinned_release=data.version, fingerprint=data.fingerprint,
        all_manifest_hashes_match=True, annotation=annotation,
        auxiliary_metadata=auxiliary_metadata,
        inventory=read_csv(RELEASE/'inventory.csv'),
        summary=json.loads((RELEASE/'summary.json').read_text(encoding='utf-8')),
        split_roles=dict(Counter(r['proposed_role'] for r in data.records.values())),
        chapter_coverage=read_csv(RELEASE/'taxonomy_coverage_and_collection.csv'),
        label_counts=read_csv(RELEASE/'inventory_label_counts.csv'),
        leakage=read_csv(RELEASE/'historical_split_leakage.csv'),
        missing_labels=read_csv(RELEASE/'missing_labels_by_file.csv'),
        sources=json.loads((ROOT/'reports/phase3_dataset/sources.json').read_text(encoding='utf-8')),
        reuse='Existing exact/near-family audit reused only after checking every input and output hash.',
        active_training_splits={}, training_gates=[])
    for name,(folder,train,target,checkpoint) in TASKS.items():
        splits={}
        for split in ('train','validation','test'):
            path=BASE/'data'/folder/(train if split=='train' else split+'.csv')
            rows=read_csv(path)
            splits[split]=dict(path=str(path), rows=len(rows), sha256=digest(path),
                unique_normalized_questions=len({' '.join(r['question'].casefold().split()) for r in rows}),
                labels=dict(Counter(r[target] for r in rows)),
                subjects=dict(Counter(r['subject'] for r in rows)))
        result['active_training_splits'][name]=splits
    for mode in ('gold','provisional'):
        for task,subject in [('subject',''),('difficulty','')]+[('chapter',s) for s in SUBJECTS]:
            run=compare_candidates(data,store,TrainingConfig(task,subject,mode),
                output/'candidates'/f'{mode}_{task}_{subject.replace(" ","_") or "all"}')
            result['training_gates'].append(dict(config=run['config'], status=run['status'],checks=run['checks']))
    write_json(output/'audit.json',result)
    return result


def wilson_interval(correct, n):
    # Describes observed row agreement only; correlated/source-noisy rows violate
    # the independence assumptions required for a generalization interval.
    import math
    z=1.959963984540054
    p=correct/n; d=1+z*z/n
    center=(p+z*z/(2*n))/d
    half=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return [center-half,center+half]


def baseline_evaluation(output):
    import torch
    import psutil
    from classification import load_models
    from importlib.metadata import version
    torch.set_num_threads(4)
    start=time.perf_counter()
    models=load_models()
    load_seconds=time.perf_counter()-start
    process=psutil.Process()
    historic=json.loads((ROOT/'reports/final_submission_20261023/evidence/evaluation.json').read_text(encoding='utf-8'))['active_raw_tests']
    result=dict(status='Reproduced historical, exposed source-label agreement; not independent educator gold.',
        checkpoint_load_seconds=load_seconds, models={},
        python=platform.python_version(), cpu_count=psutil.cpu_count(), ram_bytes=psutil.virtual_memory().total,
        cuda_available=torch.cuda.is_available(), torch_threads=torch.get_num_threads(),
        versions={n:version(n) for n in ('torch','transformers','scikit-learn','numpy','joblib')})
    for name,(folder,_,target,checkpoint) in TASKS.items():
        path=BASE/'data'/folder/'test.csv'; rows=read_csv(path)
        start=time.perf_counter()
        if name=='subject':
            predicted=[]
            for i in range(0,len(rows),8):
                batch=models.tokenizer([r['question'] for r in rows[i:i+8]],padding=True,
                    truncation=True,max_length=256,return_tensors='pt')
                with torch.inference_mode(): ids=models.subject(**batch).logits.argmax(dim=-1).tolist()
                predicted.extend(models.subject.config.id2label[j] for j in ids)
            model=models.subject
            labels=sorted(model.config.id2label.values())
        else:
            model=getattr(models,{'mathematics_chapter':'mathematics','physics_chapter':'physics','difficulty':'difficulty'}[name])
            predicted=list(map(str,model.predict([r['question'] for r in rows])))
            labels=list(map(str,model.classes_))
        elapsed=time.perf_counter()-start
        score=metrics([r[target] for r in rows],predicted,labels)
        correct=sum(r[target]==p for r,p in zip(rows,predicted))
        weights=BASE/'models'/checkpoint
        score.update(correct=correct, seconds=elapsed, mean_inference_ms=1000*elapsed/len(rows),
            checkpoint_path=str(weights),checkpoint_sha256=digest(weights),size_bytes=weights.stat().st_size,
            test_path=str(path),test_sha256=digest(path),historical_accuracy=historic[name]['accuracy'],
            matches_historical_accuracy=abs(score['accuracy']-historic[name]['accuracy'])<1e-12,
            row_wilson95=wilson_interval(correct,len(rows)),
            uncertainty_caveat='Row-binomial descriptive interval; family/paper correlations, source noise and historical exposure prevent independent generalization claims.',
            by_subject={s:metrics([r[target] for r in rows if r['subject']==s],
                                 [p for r,p in zip(rows,predicted) if r['subject']==s],labels)
                        for s in sorted({r['subject'] for r in rows})},
            predictions=[dict(row=i+2,question_sha256=__import__('hashlib').sha256(r['question'].encode()).hexdigest(),
                              expected=r[target],predicted=p) for i,(r,p) in enumerate(zip(rows,predicted))])
        result['models'][name]=score
        write_json(output/'baseline.json',result)
        print(name,dict(n=score['n'],accuracy=score['accuracy'],macro_f1=score['macro_f1'],seconds=elapsed),flush=True)
    result.update(total_seconds=load_seconds+sum(x['seconds'] for x in result['models'].values()),
                  process_rss_after_bytes=process.memory_info().rss)
    write_json(output/'baseline.json',result)
    return result


def assess_answer(question, answer):
    """Recheck explicit claims, including raw drafts; not a full semantic judge."""
    from answer_preflight import preflight_answer
    from answer_quality import answer_markdown
    from answer_verification import task_references, verify_tasks, check_units
    from math_support import validate_math
    from numerical_verification import reference_calculation
    from question_tasks import requested_outputs, check_completeness
    from reference_validation import check_reference_claims
    from visual_learning.contracts import answer_contract, agreement_check
    notice=preflight_answer(question)
    if notice:
        valid=answer.get('status')==notice['status']
        return dict(missing_input_behavior='passed' if valid else 'failed',
                    educator_reviewed=False, full_reasoning_correctness='not_assessed')
    tasks=requested_outputs(question);contract=answer_contract(question,tasks)
    if contract is not None: tasks=list(contract.tasks)
    text=answer_markdown(answer)
    # Limited plain numeric equalities can be embedded in prose as well as
    # math spans. Exclude code, names, chained equations and unbounded syntax.
    clean=re.sub(r'```[\s\S]*?```','',text)
    numeric=r'[+\-]?\d+(?:\.\d+)?'
    pattern=rf'(?<![\w.=])({numeric}(?:\s*[+*/^\-]\s*{numeric}){{1,8}}\s*=\s*{numeric})(?!\w|\.\d|\s*=)'
    equations=[m.group(1) for m in re.finditer(pattern,clean) if len(m.group(1))<=160]
    arithmetic=validate_math(text+'\n'+'\n'.join('$'+e+'$' for e in equations))
    checks=dict(requested_results=check_completeness(answer,tasks),
        task_results=verify_tasks(question,answer,tasks,task_references(question,tasks)),
        explicit_arithmetic=arithmetic,
        limited_scientific_claims=check_reference_claims(question,answer),
        independent_gas_equilibrium=independent_gas_equilibrium(question,answer),
        numerical_units=check_units(reference_calculation(question),answer['final_answer']),
        visual_facts=agreement_check(answer,contract))
    issues=[i for v in checks.values() for i in v.get('issues',[])]
    if checks['explicit_arithmetic'].get('incorrect'): issues.append({'code':'arithmetic'})
    return dict(checks=checks,detected_issues=issues,automated_checks_failed=bool(issues),
        displayed_status=answer.get('status'), claimed_verification=answer.get('verification'),
        uncertainty_disclosed=bool(answer.get('uncertainty','').strip()),
        educator_reviewed=False,full_reasoning_correctness='not_assessed',
        hallucinated_facts='Only explicit covered claims checked; unrecognized values/claims not assessed.',
        limitation='Uses existing bounded validators; shared implementation is not an independent correctness oracle.')


def independent_gas_equilibrium(question, answer):
    """Separate coefficient-based diagnostic, not a production routing rule.

    Known physical-state/balanced-formula validation is reused, but the expected
    shift and the missing no-shift assertion check are derived here separately.
    This intentionally does not grant general scientific verification.
    """
    from visual_learning.chemistry import extract_equation, parse_equation
    from visual_learning.specs import VisualError
    if not re.search(r'equilibrium',question,re.I) or not re.search(
            r'constant temperature|fixed temperature|temperature.*constant',question,re.I):
        return dict(checked=False,issues=[])
    if re.search(r'inert|non.?ideal|partial pressure|temperature changes?',question,re.I):
        return dict(checked=False,issues=[])
    up=bool(re.search(r'increas\w*\s+(?:the\s+)?pressure|compress\w*|reduc\w*\s+(?:the\s+)?volume',question,re.I))
    down=bool(re.search(r'decreas\w*\s+(?:the\s+)?pressure|expand\w*|increas\w*\s+(?:the\s+)?volume',question,re.I))
    if up==down: return dict(checked=False,issues=[])
    try: reaction=parse_equation(extract_equation(question))
    except VisualError: return dict(checked=False,issues=[])
    if any(not t['state'] for side in ('reactants','products') for t in reaction[side]):
        return dict(checked=False,issues=[])
    left,right=[sum(t['coefficient'] for t in reaction[side] if t['state']=='g')
                for side in ('reactants','products')]
    if not left+right: return dict(checked=False,issues=[])
    expected='unchanged' if left==right else 'products' if (right<left)==up else 'reactants'
    text=' '.join([answer.get('concept',''),*answer.get('steps',[]),answer.get('final_answer',''),
                   *answer.get('outputs',{}).values()])
    text=text.translate(str.maketrans('₀₁₂₃₄₅₆₇₈₉','0123456789'))
    assertions=[]
    for sentence in re.split(r'[.;\n]',text):
        if re.search(r'(?:position|equilibrium).{0,45}(?:remains?\s+unchanged|does not (?:change|shift)|no (?:change|shift))|(?:does not|doesn.t)\s+shift',sentence,re.I):
            assertions.append('unchanged')
        if not re.search(r'\b(?:not|never|no|if)\b',sentence,re.I):
            for m in re.finditer(r'\b(?:shift\w*|favou?r\w*)\s+(?:(?:towards?|to)\s+)?(?:the\s+)?(reactants?|products?|left|right)\b',sentence,re.I):
                assertions.append('reactants' if m[1].lower().startswith('reactant') or m[1].lower()=='left' else 'products')
    issues=[]
    if any(a!=expected for a in assertions):
        issues.append(dict(code='independent_equilibrium_direction',message=
            f'Balanced gaseous coefficients are {left} -> {right}; ideal-gas isothermal pressure/volume change favors {expected}, contradicting an explicit position claim. K remains unchanged.'))
    return dict(checked=True,valid=not issues if assertions else None,issues=issues,
        expected_shift=expected,gas_coefficients=[left,right],recognized_assertions=assertions,
        assumption='Closed ideal-gas mixture at fixed temperature; pressure change interpreted as compression/expansion, not inert gas addition.',
        coverage='Explicit named directions and no-shift assertions only; unrecognized reasoning is not assessed.')


def rescore_answers(source, output):
    """Apply new diagnostics to saved traces without repeating model calls."""
    from answer_quality import parse_answer
    source=Path(source)
    saved=json.loads(source.read_text(encoding='utf-8'))
    result=dict(source=str(source.resolve()),source_sha256=digest(source),
                evaluator_sha256=digest(Path(__file__)),additional_ollama_calls=0,rows=[])
    for row in saved['rows']:
        score=dict(id=row['id'])
        if row.get('answer'):
            score['final_checks']=assess_answer(row['question'],row['answer'])
            trace=row['answer'].get('generation_trace',[])
            if trace and trace[0]['kind']=='ollama':
                try: score['raw_qwen_checks']=assess_answer(row['question'],parse_answer(trace[0]['response']))
                except Exception as exc: score['raw_qwen_checks']=dict(format_error=str(exc),educator_reviewed=False)
        else: score['error']=row.get('error','No answer')
        result['rows'].append(score)
    write_json(output/'answer_rescore.json',result)
    return result


def answer_evaluation(output, case_ids, *, mode='qwen', with_routing=False):
    from answer_generator import generate_answer_result
    from answer_quality import parse_answer
    from ollama_client import OllamaClient
    from visual_learning import build_visual
    from visual_learning.rendering import render_visual,frame_count
    from local_config import get_settings
    if not case_ids or len(case_ids)!=len(set(case_ids)) or any(k not in ANSWER_CASES for k in case_ids):
        raise ValueError('Choose distinct supported diagnostic case IDs.')
    if mode not in ('qwen','application'): raise ValueError('Unsupported answer mode.')
    class BoundedClient(OllamaClient):
        def __init__(self):
            super().__init__(); self.calls=[]
        def generate(self,prompt,**kwargs):
            if len(self.calls)>=min(30,6*len(case_ids)):
                raise RuntimeError('Diagnostic call budget exceeded.')
            start=time.perf_counter();event=dict(answer=kwargs.get('answer',False))
            self.calls.append(event)
            try: return super().generate(prompt,**kwargs)
            finally: event.update(seconds=time.perf_counter()-start,metadata=self.last_generation)
    settings=get_settings();client=BoundedClient();classifier=None
    if with_routing:
        import torch
        from classification import load_models,Classifier
        torch.set_num_threads(4);classifier=Classifier(load_models(),client=client)
    result=dict(mode=mode,teacher_approved_cases=0,
        diagnostic_only=True,not_a_population_accuracy_estimate=True,
        settings=asdict(settings),rows=[],calls=client.calls,
        evaluator_sha256=digest(Path(__file__)),
        cases_sha256=__import__('hashlib').sha256(json.dumps(ANSWER_CASES,sort_keys=True).encode()).hexdigest())
    for key in case_ids:
        subject,chapter,question=ANSWER_CASES[key]
        start=time.perf_counter();n=len(client.calls)
        row=dict(id=key,question=question,author_proposed_context=dict(subject=subject,chapter=chapter),
                 context_provenance='Diagnostic author expectations; not educator gold; never used for fitting.')
        try:
            info=classifier.classify(question) if classifier else None
            row['classification']=info
            # Qwen-only diagnostics use fixed declared hints. Application mode
            # uses the actual workflow's uncertainty handling and local solvers.
            if mode=='application' and classifier:
                from workflow import run_workflow
                workflow=run_workflow(question,classifier,
                    lambda *a:generate_answer_result(*a,client=client,prefer_local=True),{})
                answer=workflow['answer']
                if answer is None: raise RuntimeError(workflow.get('error'))
            else:
                answer=generate_answer_result(question,subject,chapter,client=client,prefer_local=mode=='application')
            row['answer']=answer;row['final_checks']=assess_answer(question,answer)
            trace=answer.get('generation_trace',[])
            if trace and trace[0]['kind']=='ollama':
                try: row['raw_qwen_checks']=assess_answer(question,parse_answer(trace[0]['response']))
                except Exception as exc: row['raw_qwen_checks']=dict(format_error=str(exc),educator_reviewed=False)
            visual=build_visual(question)
            row['visual_status']=visual.status
            if visual.spec:
                rendered=render_visual(visual.spec,frame_count(visual.spec)-1)
                row['visual_facts']=rendered.facts
                row['rendered_bytes']=dict(png=len(rendered.png),svg=len(rendered.svg))
        except Exception as exc:
            row['error']=str(exc)
        row.update(seconds=time.perf_counter()-start,calls=len(client.calls)-n)
        result['rows'].append(row);write_json(output/'answers.json',result)
        print(key,dict(seconds=round(row['seconds'],3),calls=row['calls'],error=row.get('error')),flush=True)
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['audit','baseline','answers','rescore'])
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--acknowledge-historical-exposure',action='store_true')
    parser.add_argument('--cases',nargs='+',choices=list(ANSWER_CASES),default=list(ANSWER_CASES))
    parser.add_argument('--mode',choices=['qwen','application'],default='qwen')
    parser.add_argument('--with-routing',action='store_true')
    parser.add_argument('--source',type=Path,help='Saved answer diagnostic JSON for rescore; no model calls.')
    args=parser.parse_args()
    if args.action=='baseline' and not args.acknowledge_historical_exposure:
        parser.error('Historical test exposure must be explicitly acknowledged; never use these scores for candidate selection.')
    if args.action=='rescore' and not args.source: parser.error('--source is required for rescore.')
    output=experiment_directory(args.output)
    before=preservation_snapshot();write_json(output/'preservation_before.json',before)
    try:
        if args.action=='audit': dataset_audit(output)
        elif args.action=='baseline': baseline_evaluation(output)
        elif args.action=='answers': answer_evaluation(output,args.cases,mode=args.mode,with_routing=args.with_routing)
        else: rescore_answers(args.source,output)
    finally:
        after=preservation_snapshot()
        changed=sorted(k for k in set(before)|set(after) if before.get(k)!=after.get(k))
        write_json(output/'preservation_after.json',dict(passed=not changed,changed=changed,files=len(before)))
        if changed: raise RuntimeError('Protected artifacts changed: '+str(changed))


if __name__=='__main__':
    main()
