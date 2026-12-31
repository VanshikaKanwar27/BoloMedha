"""Reviewed source catalogue. A public URL is never a training permission."""
from pathlib import Path
import hashlib
import json
import re

ROOT = Path(__file__).resolve().parents[3]
WORK = ROOT / '01_educational_models/training'
REGISTRY = WORK / 'dataset_registry.json'
MODEL_REVISIONS = {
    'Qwen/Qwen2.5-1.5B-Instruct': '989aa7980e4cf806f80c7fef2b1adb7bc71aa306',
    'Qwen/Qwen2.5-3B-Instruct': 'aa8e72537993ba99e69dfaafa59ed015b17504d1',
}


def sha(value):
    return hashlib.sha256(value).hexdigest()


def read_catalog():
    return json.loads(REGISTRY.read_text(encoding='utf-8'))


def permitted(source):
    return (source.get('status') == 'approved_original_publisher_release'
        and source.get('license') in ('MIT', 'CC-BY-4.0')
        and source.get('commercial_training') is True
        and source.get('noncommercial_training') is True
        and source.get('original_content') is True
        and bool(source.get('license_evidence_url'))
        and bool(source.get('attribution')))


def within(path, root=WORK):
    path, root = Path(path).resolve(), Path(root).resolve()
    if path == root or not path.is_relative_to(root):
        raise ValueError('Use a separate experiment path within the training workspace.')
    return path


def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2, ensure_ascii=False,
                                  allow_nan=False, default=str), encoding='utf-8')


def load_acquisition(directory):
    directory = within(directory)
    manifest = json.loads((directory / 'acquisition.json').read_text(encoding='utf-8'))
    catalog = read_catalog()
    if manifest['catalog_sha256'] != sha(REGISTRY.read_bytes()):
        raise ValueError('The rights catalogue changed; review and acquire a new version.')
    for key, source in manifest['sources'].items():
        if key not in catalog['datasets'] or not permitted(catalog['datasets'][key]):
            raise ValueError('Source is not currently permitted.')
        for name, entry in source['files'].items():
            if not re.fullmatch(r'[a-z0-9_.-]+', name):
                raise ValueError('Invalid acquired filename.')
            path = within(directory / key / name, directory)
            if sha(path.read_bytes()) != entry['sha256']:
                raise ValueError('An acquired input changed.')
    return manifest
