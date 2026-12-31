"""Five short real workflows, with raw output and presentation checks saved.

No training or classification-accuracy evaluation. Run explicitly with Python.
"""
import json
import re
import time

from answer_generator import generate_answer_result
from classification import Classifier, load_models
from evaluation_utils import fingerprint, new_run, save_json
from local_config import BASE
from math_rendering import math_segments
from ollama_client import OllamaClient
from prototype_answer_checks import check_students_query
from workflow import clear_stale, run_workflow

CASES = [
    ('Mathematics', 'Evaluate the definite integral of 3*x^2 from 0 to 2.', '8'),
    ('Physics', 'A net force of 20 N acts on a mass of 5 kg. Find the acceleration.', '4 m/s^2'),
    ('Chemistry', 'Find the molarity of 0.6 mol of solute in 2 L of solution.', '0.3 mol/L'),
    ('Biology', 'In which phase of mitosis do sister chromatids separate?', 'Anaphase'),
    ('Computer Science', 'Write an SQL query to select name from a Students table where marks are at least 80, ordered alphabetically by name.', 'SELECT name FROM Students WHERE marks >= 80 ORDER BY name;'),
]


class RecordingClient(OllamaClient):
    def __init__(self):
        super().__init__()
        self.responses = []

    def generate(self, prompt, **kwargs):
        raw = super().generate(prompt, **kwargs)
        self.responses.append({'prompt': prompt, 'raw_response': raw})
        return raw


def run(cases=CASES):
    output = new_run(BASE / 'results/presentation', 'live')
    source_sha256 = {name: fingerprint(BASE / 'src' / name) for name in
                    ('classification.py', 'inference_policy.py', 'focused_review.py', 'subject_review.py', 'answer_generator.py',
                     'answer_quality.py', 'math_support.py', 'math_rendering.py', 'solution_presentation.py', 'ui_components.py')}
    engine, rows = Classifier(load_models()), []
    for subject, question, reference in cases:
        client, state = RecordingClient(), {}
        def answer(*args):
            return generate_answer_result(*args, client=client)
        start = time.perf_counter()
        result = run_workflow(question, engine, answer, state)
        elapsed = time.perf_counter() - start
        generated = result.get('answer') or {}
        fields = [generated.get('concept', ''), *generated.get('steps', []), generated.get('final_answer', '')]
        segments = [math_segments(field) for field in fields]
        checks = {'subject_matches': (result.get('classification') or {}).get('subject') == subject,
                  'status_ok': generated.get('status') == 'ok',
                  'math_disagreement': generated.get('math_validation', {}).get('incorrect', True),
                  'duplicate_prevented': run_workflow(question, engine, answer, state) is result and len(client.responses) <= 2}
        if subject in ('Mathematics', 'Physics', 'Chemistry'):
            steps = generated.get('steps', [])
            stages = [re.match(r'^\s*(?:\*\*)?(Formula|Substitute|Calculate|Interpret)\s*:', step, re.I) for step in steps]
            checks['four_ordered_stages'] = [m[1].lower() if m else None for m in stages] == ['formula', 'substitute', 'calculate', 'interpret']
            checks['equations_in_first_three_steps'] = all(any(kind == 'latex' for kind, value in math_segments(step)) for step in steps[:3]) and len(steps) >= 3
            checks['scalar_verified'] = generated.get('math_validation', {}).get('scalar_check', {}).get('valid') is True
        if subject == 'Computer Science':
            checks['sql_verified'] = check_students_query(generated.get('final_answer', '')).get('valid') is True
        if subject == 'Biology':
            checks['phase_present'] = 'anaphase' in generated.get('final_answer', '').casefold() and 'anaphase ii' not in generated.get('final_answer', '').casefold()
        clear_stale(state, 'A new question')
        checks['stale_cleared'] = 'workflow_result' not in state
        passed = all(value for key, value in checks.items() if key != 'math_disagreement') and not checks['math_disagreement']
        save_json(output / (subject.replace(' ', '_') + '.json'), {'question': question, 'reference_for_review': reference,
                  'result': result, 'recorded_generation': client.responses, 'render_segments': segments, 'checks': checks,
                  'passed': passed, 'elapsed_seconds': elapsed})
        rows.append({'subject': subject, 'checks': checks, 'passed': passed, 'elapsed_seconds': elapsed,
                     'final_answer': generated.get('final_answer'), 'error': result.get('error')})
        print(json.dumps(rows[-1], ensure_ascii=False), flush=True)
    save_json(output / 'summary.json', {'n': len(rows), 'passes': sum(row['passed'] for row in rows), 'cases': rows,
              'source_sha256_at_start': source_sha256,
              'source_unchanged_during_run': all(fingerprint(BASE / 'src' / name) == digest for name, digest in source_sha256.items()),
              'interpretation': 'Smoke and presentation checks, not general classification or answer accuracy.'})
    pointer = 'live_latest.json' if len(cases) == len(CASES) else 'targeted_latest.json'
    save_json(BASE / 'results/presentation' / pointer, {'run': output.relative_to(BASE).as_posix()})
    print(output, flush=True)
    if not all(row['passed'] for row in rows):
        raise SystemExit(1)


if __name__ == '__main__':
    import sys
    import argparse
    sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--subject', choices=[case[0] for case in CASES])
    selected = parser.parse_args().subject
    run([case for case in CASES if case[0] == selected] if selected else CASES)
