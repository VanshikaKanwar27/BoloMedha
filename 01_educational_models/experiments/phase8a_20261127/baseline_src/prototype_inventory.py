"""Exact prototype-phase source changes and generated artifacts; no packaging."""
import json
from datetime import datetime
from pathlib import Path

from evaluation_utils import fingerprint, save_json
from local_config import BASE


def main():
    root = BASE.parent
    baseline = json.loads((root / 'prototype_v2_baseline.json').read_text(encoding='utf-8-sig'))
    def entry(path):
        return {'path': path.relative_to(root).as_posix(), 'absolute_path': str(path.resolve()), 'sha256': fingerprint(path)}
    modified, missing = [], []
    for name, digest in baseline['files'].items():
        path = root / name
        if not path.is_file():
            missing.append(name)
        elif fingerprint(path) != digest:
            modified.append(entry(path))
    sources = list((BASE / 'src').glob('*.py')) + list((root / 'tests').glob('*.py'))
    added = [entry(p) for p in sources if p.relative_to(root).as_posix() not in baseline['files']]
    configuration = root / '.streamlit/config.toml'
    datasets = [entry(p) for p in (BASE / 'data/evaluation/prototype_v2').rglob('*') if p.is_file()]
    output = BASE / 'results/prototype_v2/changed_files.json'
    phase_start = datetime.strptime(Path(baseline['backup']).name.rsplit('_', 1)[-1], '%Y%m%dT%H%M%SZ')
    extra_runs = []
    for directory in (BASE / 'results/answer_evaluation').glob('smoke_*'):
        try:
            timestamp = datetime.strptime(directory.name.rsplit('_', 1)[-1], '%Y%m%dT%H%M%S%fZ')
        except ValueError:
            continue
        if timestamp >= phase_start:
            extra_runs.append(directory)
    paths = {p for p in (BASE / 'results/prototype_v2').rglob('*') if p.is_file() and p != output}
    for directory in extra_runs:
        paths.update(p for p in directory.rglob('*') if p.is_file())
    file_list = BASE / 'results/prototype_v2/changed_files.txt'
    listed = modified + added + [entry(configuration)] + datasets
    file_list.write_text('Prototype-v2 modified/added source, tests, configuration and evaluation data:\n\n' +
                         '\n'.join(item['absolute_path'] for item in listed) +
                         '\n\nGenerated result artifacts and hashes are listed in changed_files.json.\n', encoding='utf-8')
    paths.add(file_list)
    artifacts = [entry(p) for p in sorted(paths)]
    save_json(output, {'scope': 'Changes since the prototype-v2 baseline; earlier work is preserved in its own historical manifests.',
              'baseline': 'prototype_v2_baseline.json', 'backup': baseline['backup'],
              'modified_existing_files': modified, 'missing_existing_files': missing,
              'added_source_and_tests': added, 'added_configuration': [entry(configuration)],
              'added_evaluation_data': datasets, 'generated_result_artifacts': artifacts,
              'additional_answer_runs': [p.relative_to(root).as_posix() for p in extra_runs],
              'volatile_cache_files_excluded': True,
              'manifest_excludes_its_own_hash': True,
              'models_and_original_datasets': 'See verification.json; research candidates exist only within results, not the deployed model directory.'})
    print(json.dumps({'modified': len(modified), 'added_source_and_tests': len(added),
                      'configuration': 1, 'evaluation_files': len(datasets), 'result_artifacts': len(artifacts),
                      'missing_existing_files': missing}))
    print(output)


if __name__ == '__main__':
    main()
