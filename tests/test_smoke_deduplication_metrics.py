"""Smoke reporting must count zero-call preflight results as deduplicated."""
from types import SimpleNamespace
from unittest.mock import Mock
import pytest
import test_prototype_live as smoke
from prototype_cases import CASES

@pytest.mark.parametrize('identifier',['E11','E12','E15','normal'])
def test_smoke_report_tracks_additional_calls_not_an_assumed_initial_call(monkeypatch,tmp_path,identifier):
    (tmp_path/'results/prototype_v2').mkdir(parents=True)
    monkeypatch.setattr(smoke,'BASE',tmp_path)
    output=tmp_path/'run';output.mkdir()
    monkeypatch.setattr(smoke,'new_run',lambda *_:output)
    monkeypatch.setattr(smoke,'fingerprint',lambda *_:'unit-fixture')
    monkeypatch.setattr(smoke,'get_settings',lambda:SimpleNamespace(ollama_model='unit-fixture'))
    monkeypatch.setattr(smoke,'load_models',lambda *_:object())
    classifier=Mock();classifier.classify.return_value=dict(subject='Biology',chapter='Photosynthesis in Higher Plants',difficulty='Easy',timings={})
    monkeypatch.setattr(smoke,'Classifier',lambda *_:classifier)
    generated=Mock(return_value=dict(status='ok',final_answer='Photosynthesis converts light energy into chemical energy.'))
    monkeypatch.setattr(smoke,'generate_answer_result',generated)
    class Monitor:
        def result(self):return {}
        def __enter__(self):return self
        def __exit__(self,*_):pass
    monkeypatch.setattr(smoke,'MemoryMonitor',Monitor)
    case=next(c for c in CASES if c[0]==identifier) if identifier!='normal' else ('normal','Biology','Explain photosynthesis.','ok','Unit fixture.')
    _,rows=smoke.run([case]);row=rows[0]
    assert row['duplicate_prevented'] and row['stale_cleared'] and row['status_matches']
    assert row['answer_callback_calls']==(1 if identifier=='normal' else 0)
    assert row['repeat_answer_callback_calls']==0
    assert generated.call_count==(1 if identifier=='normal' else 0)
