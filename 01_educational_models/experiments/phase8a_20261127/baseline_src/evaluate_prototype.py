"""Evaluate the selected app pipeline with frozen source and dataset provenance."""
import argparse
import json
from pathlib import Path

from evaluate_local import run
from evaluation_utils import fingerprint, save_json
from local_config import BASE

RESULTS = BASE / 'results/prototype_v2'
SELECTION = RESULTS / 'selection.json'


def check_selection(split):
    selection = json.loads(SELECTION.read_text(encoding='utf-8'))
    for name, digest in selection['source_sha256'].items():
        if fingerprint(BASE / 'src' / name) != digest:
            raise ValueError(f'Selected inference source changed: {name}. Review and explicitly record a new selection before testing.')
    if split == 'heldout':
        if selection['stage'] != 'final-before-heldout':
            raise ValueError('Verify the full development pipeline and finalize selection before held-out inference.')
        dataset = BASE / 'data/evaluation/prototype_v2/heldout_v2.csv'
        frozen = json.loads((dataset.parent / 'freeze.json').read_text(encoding='utf-8'))
        if fingerprint(dataset) != selection['heldout_sha256'] or fingerprint(dataset) != frozen['sha256']:
            raise ValueError('Frozen held-out dataset hash mismatch.')
        from select_prototype import runtime_snapshot
        from local_config import get_settings
        if runtime_snapshot() != selection['runtime']:
            raise ValueError('Ollama model digest or runtime configuration changed since final selection.')
        for name, digest in selection['model_sha256'].items():
            if fingerprint(get_settings().models / name) != digest:
                raise ValueError('Selected local artifact changed: ' + name)
    else:
        dataset = BASE / 'data/evaluation/educational_v1.csv'
    return dataset, selection


def main(split, baseline=False):
    dataset, selection = check_selection(split)
    name = split + '_baseline' if baseline else split
    output = run(dataset, output_parent=RESULTS / 'evaluation', run_name=name, enhanced=not baseline,
                 provenance={'split': split, 'comparison_policy': 'Original decision policy through shared reliability layer' if baseline else 'Selected prototype policy',
                             'selection_sha256': fingerprint(SELECTION),
                             'selected_source_sha256': selection['source_sha256'],
                             'caveat': 'AI-authored provisional labels, not educator reviewed. Held-out questions were frozen before candidate selection; foundation pretraining overlap is unknown.'})
    save_json(RESULTS / (name + '_latest.json'), {'run': output.relative_to(BASE).as_posix()})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--split', choices=['development', 'heldout'], required=True)
    parser.add_argument('--baseline', action='store_true', help='Evaluate the preserved original decision policy without enhanced chapter, subject or difficulty reviews.')
    args = parser.parse_args()
    main(args.split, args.baseline)
