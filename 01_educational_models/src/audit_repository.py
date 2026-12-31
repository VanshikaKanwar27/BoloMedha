"""Read-only source/data/model inventory. Never imports legacy training scripts."""
import ast
import csv
import hashlib
import importlib.metadata
import json
import platform
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
ROOT = BASE.parent


def sha256(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def normalize(text):
    return ' '.join(str(text).casefold().split())


def audit(output):
    output.mkdir(parents=True, exist_ok=False)
    inventory = []
    for folder in (BASE, ROOT / 'reports', ROOT / 'notebooks'):
        for path in sorted(folder.rglob('*')):
            if not path.is_file() or '__pycache__' in path.parts:
                continue
            item = {'path': path.relative_to(ROOT).as_posix(), 'bytes': path.stat().st_size,
                    'sha256': sha256(path)}
            if path.suffix == '.py':
                try:
                    tree = ast.parse(path.read_text(encoding='utf-8-sig'))
                    item['functions'] = [n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))]
                    item['imports'] = [ast.unparse(n) for n in ast.walk(tree) if isinstance(n, (ast.Import, ast.ImportFrom))]
                    item['syntax'] = 'ok'
                except (SyntaxError, UnicodeError) as exc:
                    item['syntax'] = str(exc)
            if path.suffix == '.csv':
                with path.open(encoding='utf-8-sig', newline='') as stream:
                    reader = csv.DictReader(stream)
                    rows = list(reader)
                    item['columns'] = reader.fieldnames
                item['rows'] = len(rows)
                questions = [normalize(r.get('question', '')) for r in rows]
                item['empty_questions'] = sum(not q for q in questions)
                item['duplicate_questions'] = len(questions) - len(set(questions))
                item['labels'] = {k: dict(Counter(r.get(k, '') for r in rows))
                                  for k in ('subject', 'topic', 'chapter', 'difficulty', 'split', 'review_status')
                                  if rows and k in rows[0]}
            inventory.append(item)
    packages = {}
    for name in ('numpy', 'pandas', 'scikit-learn', 'joblib', 'torch', 'transformers',
                 'streamlit', 'requests', 'pytest', 'sympy', 'psutil', 'datasets'):
        try:
            packages[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            packages[name] = None
    result = {'python': platform.python_version(), 'packages': packages, 'files': inventory}
    (output / 'inventory.json').write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding='utf-8')
    # Data/model fingerprints let a later verification prove originals were preserved.
    originals = {r['path']: r['sha256'] for r in inventory if '/data/' in r['path'] or '/models/' in r['path']}
    (output / 'original_artifacts.json').write_text(json.dumps(originals, indent=2), encoding='utf-8')
    print(json.dumps({'files': len(inventory), 'packages': packages, 'output': str(output)}, indent=2))


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    audit(parser.parse_args().output)
