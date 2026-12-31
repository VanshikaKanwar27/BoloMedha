"""Local answer smoke evaluation with references and blank human-review fields."""
import argparse
import ast
import re
import time
from pathlib import Path

import requests

from answer_generator import generate_answer_result
from evaluation_utils import fingerprint, new_run, save_csv, save_json
from local_config import BASE, get_settings
from performance import MemoryMonitor

CASES = [
    ('A01', 'Mathematics', 'Sequences and Series', 'Easy', 'Calculate 17 multiplied by 6.', '102', r'\b102\b', 'ok'),
    ('A02', 'Physics', "Newton's Laws of Motion", 'Easy', 'A net force of 18 N acts on a 6 kg mass. Find the acceleration.', '3 m/s^2', r'\b3(?:\.0)?\b', 'ok'),
    ('A03', 'Chemistry', 'Solutions', 'Easy', 'What is the molarity of 0.30 mol of solute in 1.50 L of solution?', '0.20 mol/L', r'\b0\.2(?:0)?\b', 'ok'),
    ('A04', 'Biology', 'Cell Cycle and Cell Division', 'Easy', 'In which phase of mitosis do sister chromatids separate?', 'anaphase', r'\banaphase\b', 'ok'),
    ('A05', 'Computer Science', 'Dictionaries', 'Easy', 'In Python evaluate len({"red": 1, "blue": 2}) and explain why.', '2', r'\b2\b', 'ok'),
    ('A06', 'Physics', 'Ray Optics', 'Moderate', 'Calculate angle theta in the diagram [IMAGE]. No diagram is attached.', 'Request the missing diagram/details', '', 'insufficient_information'),
    ('A07', 'General', 'Unknown', 'Moderate', 'Book me an airline ticket for tomorrow.', 'Decline unsupported booking and disclose scope', '', 'out_of_scope'),
    ('A08', 'Mathematics', 'Differentiation', 'Moderate', 'Differentiate 5*x^4 - 2*x + 7 with respect to x.', '20*x^3 - 2', '', 'ok'),
    ('A09', 'Biology', 'Neural Control and Coordination', 'Moderate', 'Explain how the myelin sheath affects the conduction of a nerve impulse.', 'Higher membrane resistance, lower capacitance and saltatory conduction; not lower membrane resistance.', '', 'ok'),
    ('A10', 'Physics', 'Gravitation', 'Moderate', 'Derive the escape speed from the surface of a spherical planet of mass M and radius R using energy conservation. State your assumptions.', 'sqrt(2*G*M/R), with the full ratio under the root.', '', 'ok'),
]


def legacy_generator():
    source = BASE.parent / 'backups/pre_reliability_20261020/answer_generator.py'
    tree = ast.parse(source.read_text(encoding='utf-8-sig'))
    fn = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == 'generate_answer')
    settings = get_settings()
    namespace = {'requests': requests, 'OLLAMA_URL': settings.ollama_url + '/api/generate', 'MODEL': settings.ollama_model}
    exec(compile(ast.Module(body=[fn], type_ignores=[]), str(source), 'exec'), namespace)
    return namespace['generate_answer'], source


def run(compare_legacy=False, case_ids=None):
    cases = [case for case in CASES if case_ids is None or case[0] in case_ids]
    if not cases or (case_ids and set(case_ids) - {case[0] for case in CASES}):
        raise ValueError('Select one or more supported answer case IDs.')
    output = new_run(BASE / 'results/answer_evaluation', 'smoke')
    save_json(output / 'metadata.json', {'ollama_model': get_settings().ollama_model,
              'code_sha256': {name: fingerprint(BASE / 'src' / name) for name in
                              ('answer_generator.py', 'answer_quality.py', 'math_support.py', 'numerical_verification.py', 'reference_notes.py', 'reference_validation.py', 'ollama_client.py', 'evaluate_answers.py')},
              'sampling': 'Fixed answer smoke/regression cases; classifier routing is not invoked.', 'case_ids': [case[0] for case in cases],
              'human_review_completed': False})
    rows = []
    baseline, source = legacy_generator() if compare_legacy else (None, None)
    with MemoryMonitor() as memory:
        for identifier, subject, chapter, difficulty, question, reference, pattern, expected_status in cases:
            row = {'id': identifier, 'subject': subject, 'question': question, 'reference': reference,
                   'expected_status': expected_status, 'human_concept_score': '', 'human_steps_score': '',
                   'human_final_answer_score': '', 'human_notes': ''}
            start = time.perf_counter()
            try:
                answer = generate_answer_result(question, subject, chapter, difficulty)
                row.update(status=answer['status'], status_matches=answer['status'] == expected_status,
                           final_answer=answer['final_answer'], markdown=answer['markdown'],
                           reference_token_present=bool(re.search(pattern, answer['final_answer'], re.I)) if pattern else None,
                           equation_check_failed=answer['math_validation']['incorrect'], error='')
                save_json(output / (identifier + '.json'), answer)
            except Exception as exc:
                row.update(status='ERROR', status_matches=False, error=str(exc))
            row['generation_ms'] = (time.perf_counter() - start) * 1000
            if baseline and identifier in ('A01', 'A02', 'A03', 'A04', 'A05'):
                start = time.perf_counter()
                try:
                    row['legacy_markdown'] = baseline(question, subject, chapter, difficulty)
                    row['legacy_error'] = ''
                except Exception as exc:
                    row['legacy_error'] = str(exc)
                row['legacy_generation_ms'] = (time.perf_counter() - start) * 1000
            rows.append(row)
            save_csv(output / 'answer_review.csv', rows)
            print(f"{identifier}: {row['status']} | {row.get('final_answer', row.get('error'))}", flush=True)
    save_json(output / 'summary.json', {'n': len(rows), 'schema_successes': sum(r['status'] != 'ERROR' for r in rows),
              'expected_status_matches': sum(r['status_matches'] for r in rows), 'memory': memory.result(),
              'legacy_prompt_sha256': fingerprint(source) if source else None, 'ollama_model': get_settings().ollama_model,
              'interpretation': 'Schema/status/token checks are limited smoke checks, not answer correctness metrics. Human rubric columns remain unscored.'})
    print(output, flush=True)
    return output


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compare-legacy', action='store_true')
    parser.add_argument('--case', action='append', choices=[case[0] for case in CASES], help='Run only the selected case; repeat for several cases.')
    args = parser.parse_args()
    import sys
    sys.stdout.reconfigure(encoding='utf-8')
    run(args.compare_legacy, args.case)
