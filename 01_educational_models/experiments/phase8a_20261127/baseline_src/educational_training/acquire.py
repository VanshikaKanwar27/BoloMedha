"""Bounded, explicit acquisition from reviewed, pinned publisher URLs only."""
import argparse
import json
from urllib.request import urlopen
from .rights import REGISTRY, permitted, read_catalog, sha, within, write_json


def fetch(url, maximum=12000000):
    if not url.startswith(('https://raw.githubusercontent.com/', 'https://huggingface.co/')):
        raise ValueError('Unapproved download host.')
    with urlopen(url, timeout=60) as response:
        if not response.geturl().startswith(('https://raw.githubusercontent.com/', 'https://huggingface.co/')):
            raise ValueError('Unexpected redirect.')
        body = response.read(maximum + 1)
    if len(body) > maximum:
        raise ValueError('Bounded dataset or metadata size exceeded.')
    return body


def acquire(output):
    output = within(output)
    output.mkdir(parents=True, exist_ok=False)
    catalog = read_catalog()
    result = dict(catalog_sha256=sha(REGISTRY.read_bytes()), sources={}, checkpoint_downloaded=False)
    for key in ('gsm8k', 'mbpp_sanitized'):
        source = catalog['datasets'][key]
        if not permitted(source):
            raise ValueError('Dataset permission gate failed before download.')
        revision = source['revision']
        base = 'https://raw.githubusercontent.com/'
        if key == 'gsm8k':
            base += 'openai/grade-school-math/' + revision + '/'
            urls = {'train.jsonl': base+'grade_school_math/data/train.jsonl',
                    'test.jsonl': base+'grade_school_math/data/test.jsonl',
                    'license.txt': base+'LICENSE', 'publisher_readme.txt': base+'README.md'}
        else:
            base += 'google-research/google-research/' + revision + '/mbpp/'
            meta = json.loads(fetch('https://huggingface.co/api/datasets/google-research-datasets/mbpp', 200000))
            card_revision = meta['sha']
            urls = {'sanitized.json': base+'sanitized-mbpp.json', 'publisher_readme.txt': base+'README.md',
                    'license_card.txt': 'https://huggingface.co/datasets/google-research-datasets/mbpp/resolve/'+card_revision+'/README.md'}
        path = output/key
        path.mkdir()
        files = {}
        for name, url in urls.items():
            body = fetch(url)
            if name == 'license.txt' and b'MIT License' not in body:
                raise ValueError('Publisher licence evidence no longer matches.')
            if name == 'license_card.txt' and b'cc-by-4.0' not in body:
                raise ValueError('Dataset-specific licence evidence no longer matches.')
            (path/name).write_bytes(body)
            files[name] = dict(url=url, sha256=sha(body), bytes=len(body))
        result['sources'][key] = dict(metadata=source, files=files)
        write_json(output/'acquisition.json', result)
        print(key, 'acquired', sum(v['bytes'] for v in files.values()), 'bytes', flush=True)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True)
    parser.add_argument('--download', action='store_true', required=True)
    args = parser.parse_args()
    acquire(args.output)
