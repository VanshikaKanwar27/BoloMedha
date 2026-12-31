"""Actual app workflow smoke run. Software checks do not measure answer accuracy."""
import json
import time

from answer_generator import generate_answer_result
from classification import Classifier, load_models
from evaluation_utils import fingerprint, latency, new_run, save_csv, save_json
from local_config import BASE, get_settings
from performance import MemoryMonitor
from prototype_cases import CASES
from prototype_answer_checks import check_students_query
from workflow import clear_stale, reset_workflow, run_workflow


def run(cases=CASES):
    output = new_run(BASE / 'results/prototype_v2/end_to_end', 'live')
    settings = get_settings()
    save_json(output / 'metadata.json', {'completed': False, 'ollama_model': settings.ollama_model,
              'case_source_sha256': fingerprint(BASE / 'src/prototype_cases.py'),
              'source_sha256': {name: fingerprint(BASE / 'src' / name) for name in
                  ('classification.py', 'inference_policy.py', 'focused_review.py', 'subject_review.py', 'answer_generator.py',
                   'answer_quality.py', 'math_support.py', 'numerical_verification.py', 'workflow.py', 'ollama_client.py')},
              'smoke_check_source_sha256': fingerprint(BASE / 'src/prototype_answer_checks.py'),
              'reference_notes_sha256': fingerprint(BASE / 'src/reference_notes.py'),
              'reference_validation_sha256': fingerprint(BASE / 'src/reference_validation.py'),
              'case_ids': [case[0] for case in cases],
              'preflight_sha256': fingerprint(BASE / 'src/answer_preflight.py'),
              'sampling': 'Selected existing smoke cases; see case_ids. This is not a classification accuracy evaluation.',
              'interpretation': 'Reference text is for review. Software/schema/status checks are not answer accuracy.'})
    rows, raw = [], {}
    with MemoryMonitor() as memory:
        start = time.perf_counter()
        engine = Classifier(load_models(settings))
        load_seconds = time.perf_counter() - start
        for identifier, subject, question, expected_status, reference in cases:
            state, calls = {}, []
            def answer(*args):
                calls.append(args)
                return generate_answer_result(*args)
            start = time.perf_counter()
            result = run_workflow(question, engine, answer, state)
            total_ms = (time.perf_counter() - start) * 1000
            classification = result.get('classification') or {}
            generated = result.get('answer') or {}
            example_check = check_students_query(generated['final_answer']) if identifier == 'E05' and generated else {'checked': False}
            result['example_check'] = example_check
            raw[identifier] = result
            save_json(output / (identifier + '.json'), result)
            calls_before_repeat = len(calls)
            repeated = run_workflow(question, engine, answer, state)
            # Preflight missing-input/scope notices legitimately use zero calls.
            # Deduplication means the repeated request adds no callback calls.
            deduplicated = repeated is result and len(calls) == calls_before_repeat
            clear_stale(state, 'A new question')
            stale_cleared = 'workflow_result' not in state
            reset_workflow(state)
            row = {'id': identifier, 'expected_subject': subject, 'question': question, 'reference_for_review': reference,
                   'expected_status': expected_status, 'subject': classification.get('subject'), 'chapter': classification.get('chapter'),
                   'difficulty': classification.get('difficulty'), 'status': generated.get('status', 'ERROR'),
                   'raw_subject': classification.get('raw_subject'), 'confidence': classification.get('confidence'),
                   'raw_difficulty': classification.get('raw_difficulty'),
                   'subject_method': classification.get('subject_method'), 'chapter_method': classification.get('chapter_method'),
                   'difficulty_method': classification.get('difficulty_method'),
                   'subject_matches': classification.get('subject') == subject if subject else None,
                   'status_matches': generated.get('status') == expected_status,
                   'final_answer': generated.get('final_answer', ''), 'error': result.get('error'),
                   'schema_success': bool(generated), 'duplicate_prevented': deduplicated, 'stale_cleared': stale_cleared,
                   'answer_callback_calls': calls_before_repeat, 'repeat_answer_callback_calls': len(calls)-calls_before_repeat,
                   'total_ms': total_ms, 'generation_ms': result.get('generation_ms'),
                   **classification.get('timings', {}),
                   'deterministic_disagreement': generated.get('math_validation', {}).get('incorrect'),
                   'example_check_checked': example_check['checked'], 'example_check_valid': example_check.get('valid'),
                   'reference_conflicts': len(generated.get('fact_validation', {}).get('issues', [])),
                   'generation_attempts': generated.get('quality_repair', {}).get('generation_attempts', 1),
                   'reviewer': '', 'concept_review': '', 'steps_review': '', 'final_answer_review': '', 'review_notes': ''}
            rows.append(row)
            save_csv(output / 'answer_review.csv', rows)
            print(f"{identifier}: {row['subject']} | {row['chapter']} | {row['difficulty']} | {row['status']} | {row['final_answer'] or row['error']}", flush=True)
        invalid = []
        for question in ('', '   ', '???', 'x' * 4001):
            try:
                run_workflow(question, engine, generate_answer_result, {})
                invalid.append({'length': len(question), 'rejected': False})
            except ValueError as exc:
                invalid.append({'length': len(question), 'rejected': True, 'message': str(exc)})
    summary = {'n': len(rows), 'schema_successes': sum(r['schema_success'] for r in rows),
               'status_matches': sum(r['status_matches'] for r in rows),
               'deduplication_passes': sum(r['duplicate_prevented'] for r in rows),
               'stale_clear_passes': sum(r['stale_cleared'] for r in rows),
               'invalid_inputs': invalid, 'load_models_seconds_including_imports': load_seconds,
               'memory': memory.result(), 'latency': {key: latency(r[key] for r in rows if r.get(key) is not None) for key in
                                                    ('total_ms', 'subject_ms', 'chapter_ms', 'difficulty_ms', 'generation_ms')},
               'per_subject': {s: {'n': sum(r['expected_subject'] == s for r in rows),
                                  'subject_matches': sum(r['expected_subject'] == s and bool(r['subject_matches']) for r in rows),
                                  'schema_successes': sum(r['expected_subject'] == s and r['schema_success'] for r in rows)} for s in
                               ('Mathematics', 'Physics', 'Chemistry', 'Biology', 'Computer Science')},
               'answer_accuracy': None, 'interpretation': 'No educator-scored answer accuracy. Inspect saved steps and final answers; deterministic checks cover only a subset.'}
    save_json(output / 'summary.json', summary)
    metadata = json.loads((output / 'metadata.json').read_text(encoding='utf-8'))
    metadata['completed'] = True
    save_json(output / 'metadata.json', metadata)
    save_json(BASE / 'results/prototype_v2/live_latest.json', {'run': output.relative_to(BASE).as_posix()})
    print(output, flush=True)
    return output, rows


if __name__ == '__main__':
    import sys
    sys.stdout.reconfigure(encoding='utf-8')
    if '--short-smoke' in sys.argv:
        # One real workflow per supported subject, plus the two latest failures.
        run([case for case in CASES if case[0] in ('E01', 'E02', 'E03', 'E05', 'E11', 'E14', 'E15')])
    else:
        run()
