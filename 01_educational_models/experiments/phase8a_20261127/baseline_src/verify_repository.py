"""Verify original artifact preservation and active-source syntax without execution."""
import ast
import json
from pathlib import Path

from evaluation_utils import fingerprint, save_json

ROOT = Path(__file__).resolve().parents[2]
ARCHIVES = {'unified_classifier_app_backup.py', 'unified_classifier_backup_before_encoding_fix.py'}


def verify(output=None):
    manifest = json.loads((ROOT / 'reports/audit_20261020/original_artifacts.json').read_text(encoding='utf-8'))
    differences = [name for name, digest in manifest.items() if not (ROOT / name).is_file() or fingerprint(ROOT / name) != digest]
    syntax, archived = {}, {}
    paths = list((ROOT / '01_educational_models/src').glob('*.py')) + list((ROOT / 'tests').glob('*.py'))
    paths += [ROOT / 'prepare_chemistry_fresh.py']
    for path in paths:
        try:
            compile(path.read_text(encoding='utf-8-sig'), str(path), 'exec')
            status = 'ok'
        except (SyntaxError, UnicodeError) as exc:
            status = str(exc)
        (archived if path.name in ARCHIVES else syntax)[path.relative_to(ROOT).as_posix()] = status
    result = {'original_artifacts_checked': len(manifest), 'original_artifacts_changed_or_missing': differences,
              'active_source_syntax': syntax, 'preserved_archived_syntax_errors': archived}
    save_json(output or ROOT / 'reports/verification.json', result)
    print(json.dumps({'original_artifacts_checked': len(manifest), 'artifact_differences': differences,
                      'active_sources_checked': len(syntax), 'active_syntax_errors': [p for p, status in syntax.items() if status != 'ok'],
                      'archive_errors_preserved': len(archived)}, indent=2))
    if differences or any(status != 'ok' for status in syntax.values()):
        raise SystemExit(1)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    verify(parser.parse_args().output)
