"""Final metric/package contracts; no training or live generation."""
import io
import json
import sys
import zipfile
from pathlib import Path

import pytest

TOOLS=Path(__file__).resolve().parents[1]/'reports/final_submission_20261023/tools'
sys.path.insert(0,str(TOOLS))
from evaluate import OUT,metrics,pipeline_scores
from submission_package import allowed_name,archive_bytes,secret_findings


def test_metrics_confusion_order_and_supported_counts():
    result=metrics(['B','A','A'],['B','B','A'],['A','B'])
    assert result['confusion_matrix']==[[1,1],[0,1]]
    assert result['accuracy']==pytest.approx(2/3)
    assert result['per_class']['A']['support']==2


@pytest.mark.parametrize('truth,pred,labels',[([],[],None),(['A'],[],None),(['A'],['B'],['A'])])
def test_metrics_reject_invalid_inputs(truth,pred,labels):
    with pytest.raises(ValueError): metrics(truth,pred,labels)


@pytest.mark.parametrize('name',[
    'venv/lib/module.py','.env','config/.env.local','.streamlit/secrets.toml','../escape.py',
    '/absolute.txt','models/model.safetensors','reports/reviews.sqlite3','cache/temp.tmp',
    'backups/config.py','01_educational_models/data/questions.csv'])
def test_package_rejects_forbidden_members(name):
    assert not allowed_name(name)


def test_package_contains_only_reproducible_review_files():
    entries={'docs/report.md':b'No gold labels.','src/app.py':b'print("demo")'}
    a,b=archive_bytes(entries),archive_bytes(entries)
    assert a==b
    with zipfile.ZipFile(io.BytesIO(a)) as archive:
        assert archive.testzip() is None
        assert sorted(archive.namelist())==sorted(entries)
        assert all(archive.read(name)==value for name,value in entries.items())
    with pytest.raises(ValueError): archive_bytes({'../secret.txt':b'blocked'})


def test_credential_detection_does_not_need_to_print_credentials():
    synthetic='sk-'+'A'*40
    assert 'api_token' in secret_findings(synthetic)
    assert 'private_key' in secret_findings('-----BEGIN '+'PRIVATE KEY-----')
    assert not secret_findings('Use the installed local Ollama model; no API key required.')


def test_real_metrics_have_consistent_confusion_totals():
    result=json.loads((OUT/'evidence/evaluation.json').read_text(encoding='utf-8'))
    assert 'No independent educator gold' in result['label_status']
    assert {k:v['n'] for k,v in result['active_raw_tests'].items()}=={
        'subject':173,'mathematics_chapter':81,'physics_chapter':52,'difficulty':294}
    for value in result['active_raw_tests'].values():
        matrix=value['confusion_matrix']
        assert sum(map(sum,matrix))==value['n']
        assert sum(row[i] for i,row in enumerate(matrix))/value['n']==value['accuracy']


def test_chapter_evaluation_is_subject_namespaced_and_parent_mapping_explicit(tmp_path,monkeypatch):
    import evaluate
    monkeypatch.setattr(evaluate,'OUT',tmp_path)
    rows=[dict(subject='Biology',chapter='Biomolecules',difficulty='Easy',predicted_subject='Chemistry',
               predicted_chapter='Biomolecules',predicted_difficulty='Easy'),
          dict(subject='Biology',chapter='Genetics and Evolution',difficulty='Moderate',predicted_subject='Biology',
               predicted_chapter='Molecular Basis of Inheritance',predicted_difficulty='Moderate')]
    result=pipeline_scores('synthetic',rows)
    assert result['chapter_exact']['accuracy']==0
    assert result['chapter_legacy_parent']['accuracy']==.5
    assert result['subject_error_propagation']['subject_errors']==1
