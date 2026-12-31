"""Seven bounded real-Ollama answer checks; never trains or evaluates classifiers."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time

import requests

from answer_generator import generate_answer_result
from local_config import BASE, get_settings
from ollama_client import OllamaClient
from evaluation_utils import new_run, save_json

CASES = [
    ('arithmetic', 'Mathematics', 'Calculate (14 + 2) / 4.', 'scalar'),
    ('parallel', 'Physics', 'Two resistors R1 = 6 ohm and R2 = 3 ohm are connected in parallel across 12 V. Find the equivalent resistance, total current and both branch currents.', 'parallel'),
    ('monohybrid', 'Biology', 'For Tt × Tt, with T dominant for tall and t recessive for short, show the Punnett square, genotype ratio, phenotype ratio and probability of short offspring.', 'monohybrid'),
    ('bubble_sort', 'Computer Science', 'Use bubble sort in ascending order on [5, 1, 4, 2, 8]. Show the array after every pass.', 'sorting'),
    ('sql_aggregation', 'Computer Science', 'Write an SQL aggregation query for Employees(department, salary) returning each department and its average salary, only where the average salary is greater than 50000.', 'sql'),
    ('equilibrium', 'Chemistry', 'Explain how increasing pressure by compression affects a gas equilibrium position and K at constant temperature.', 'concepts'),
    ('molecular_products', 'Biology', 'Compare the products of DNA replication and transcription.', 'concepts'),
]


class RecordingClient(OllamaClient):
    def __init__(self):
        super().__init__()
        self.records = []

    def generate(self, prompt, **kwargs):
        response, error = None, None
        try:
            response = super().generate(prompt, **kwargs)
            return response
        except Exception as exc:
            response, error = getattr(exc, 'response', None), str(exc)
            raise
        finally:
            self.records.append({'prompt': prompt, 'response': response, 'error': error, 'metadata': self.last_generation.copy()})


def run(selected=None):
    settings = get_settings()
    with requests.Session() as session:
        session.trust_env = False
        response = session.get(settings.ollama_url + '/api/version', timeout=5)
        response.raise_for_status()
        version = response.json()
    output = new_run(BASE / 'results/phase1', 'smoke')
    rows = []
    sources = list((BASE / 'src').glob('*.py'))
    hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}
    for identifier, subject, question, check_name in CASES:
        if selected and identifier not in selected:
            continue
        client, result, error = RecordingClient(), None, None
        started = time.perf_counter()
        try:
            result = generate_answer_result(question, subject, client=client)
        except Exception as exc:
            error = str(exc)
        elapsed = time.perf_counter() - started
        check = ((result or {}).get('math_validation', {}).get('scalar_check', {}) if check_name == 'scalar'
                 else (result or {}).get('task_verification', {}).get('checks', {}).get(check_name, {}))
        passed = bool(result and result['status'] == 'ok' and not result['verification']['issues'] and check.get('valid'))
        row = {'id': identifier, 'subject': subject, 'passed': passed, 'status': (result or {}).get('status'),
               'error': error, 'elapsed_seconds': elapsed, 'attempts': len(client.records),
               'correction_attempts': (result or {}).get('quality_repair', {}).get('correction_attempts', 0),
               'repair_method': (result or {}).get('quality_repair', {}).get('method'),
               'generation': [r['metadata'] for r in client.records], 'final_answer': (result or {}).get('final_answer'),
               'issues': (result or {}).get('verification', {}).get('issues', [])}
        row['non_model_processing_seconds'] = elapsed - sum(r['metadata'].get('elapsed_seconds', 0) for r in client.records)
        save_json(output / (identifier + '.json'), {'question': question, 'result': result, 'recorded_generation': client.records, 'summary': row})
        rows.append(row)
        print(json.dumps(row, ensure_ascii=False), flush=True)
    protected_path = BASE.parent / 'reports/phase1_20261021/protected_baseline.json'
    protected = json.loads(protected_path.read_text())
    preserved = {p: hashlib.sha256((BASE.parent / p).read_bytes()).hexdigest() == h for p, h in protected.items()}
    summary = {'n': len(rows), 'passes': sum(r['passed'] for r in rows), 'cases': rows, 'ollama_version': version,
        'settings': {'model': settings.ollama_model, 'temperature': 0, 'num_ctx': 4096, 'default_answer_tokens': 900},
        'source_sha256': hashes, 'source_unchanged_during_run': all(hashlib.sha256(p.read_bytes()).hexdigest() == hashes[p.name] for p in sources),
        'protected_artifacts_unchanged': preserved,
        'interpretation': 'Task-specific answer smoke checks only. Given subject labels isolate answer behavior; no classifier accuracy or general answer accuracy is measured.'}
    save_json(output / 'summary.json', summary)
    save_json(BASE / 'results/phase1/latest.json', {'run': output.relative_to(BASE).as_posix()})
    print(str(output), flush=True)
    return bool(rows) and all(r['passed'] for r in rows) and all(preserved.values()) and summary['source_unchanged_during_run']


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--case', action='append', choices=[c[0] for c in CASES])
    args = parser.parse_args()
    raise SystemExit(0 if run(args.case) else 1)
