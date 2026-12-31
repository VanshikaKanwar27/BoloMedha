import json
from unittest.mock import Mock

import pytest
import requests

from answer_quality import parse_answer
from ollama_client import OllamaClient, OllamaError, parse_json_object


@pytest.fixture
def response(monkeypatch):
    value = Mock(status_code=200)
    value.json.return_value = {'response': '{"chapter":"SQL"}', 'done': True}
    session = Mock()
    session.__enter__ = Mock(return_value=session)
    session.__exit__ = Mock(return_value=None)
    session.post.return_value = value
    monkeypatch.setattr(requests, 'Session', lambda: session)
    return value, session


def test_valid_local_call(response):
    value, session = response
    assert OllamaClient().chapter('prompt', ['SQL']) == 'SQL'
    assert session.trust_env is False
    assert session.post.call_args.kwargs['allow_redirects'] is False
    assert session.post.call_args.kwargs['json']['stream'] is False


@pytest.mark.parametrize('error,message', [(requests.Timeout(), 'timed out'), (requests.ConnectionError(), 'ollama serve'),
                                          (requests.HTTPError('500'), 'request failed')])
def test_transport_errors(response, error, message):
    response[1].post.side_effect = error
    with pytest.raises(OllamaError, match=message):
        OllamaClient().generate('prompt')


@pytest.mark.parametrize('envelope', [[], {}, {'response': ''}, {'response': None}, {'response': 'ok', 'done': False},
                                      {'response': 'ok', 'done_reason': 'length'}, {'error': 'runner failed'}])
def test_malformed_envelope(response, envelope):
    response[0].json.return_value = envelope
    with pytest.raises(OllamaError):
        OllamaClient().generate('prompt')


def test_invalid_envelope_json(response):
    response[0].json.side_effect = ValueError('bad json')
    with pytest.raises(OllamaError, match='envelope'):
        OllamaClient().generate('prompt')


@pytest.mark.parametrize('status,message', [(404, 'ollama pull'), (302, 'redirect')])
def test_missing_model_and_redirect(response, status, message):
    response[0].status_code = status
    with pytest.raises(OllamaError, match=message):
        OllamaClient().generate('prompt')


@pytest.mark.parametrize('text', ['{"chapter":"invented"}', '{"chapter":null}', '[]', '{oops}', '{"chapter":[]}'])
def test_invalid_chapter(response, text):
    response[0].json.return_value = {'response': text}
    with pytest.raises(OllamaError):
        OllamaClient().chapter('prompt', ['SQL'])


def test_fenced_json():
    assert parse_json_object('```json\n{"chapter":"SQL"}\n```') == {'chapter': 'SQL'}


def answer():
    return json.dumps(dict(concept='Addition', steps=['$2 + 2 = 4$'], final_answer='4', uncertainty='', status='ok'))


def test_answer_structure_and_math():
    result = parse_answer(answer())
    assert result['math_validation']['checks'][0]['valid'] is True
    assert 'Final answer' in result['markdown']


def test_incorrect_equation_disclosed():
    value = json.loads(answer())
    value['steps'] = ['$2 + 2 = 5$']
    result = parse_answer(json.dumps(value))
    assert result['status'] == 'uncertain' and result['math_validation']['incorrect']


@pytest.mark.parametrize('field,value', [('steps', 'a step'), ('steps', []), ('final_answer', ''), ('status', 'invented'), ('concept', 1)])
def test_bad_answer_schema(field, value):
    obj = json.loads(answer())
    obj[field] = value
    with pytest.raises(OllamaError):
        parse_answer(json.dumps(obj))


def test_single_backslash_latex_is_repaired_before_json_decoding():
    raw = r'{"concept":"Division", "steps":["$\\frac{6}{2}=3$"], "final_answer":"$\frac{6}{2}=3\text{ units}$", "uncertainty":"", "status":"ok"}'
    result = parse_answer(raw)
    assert r'\frac' in result['final_answer'] and r'\text' in result['final_answer']
    assert '\x0c' not in result['markdown'] and '\t' not in result['markdown']


def test_json_escape_repair_preserves_code_and_prose():
    from answer_quality import repair_math_json
    raw = json.dumps({'concept': 'Line one\nLine two', 'code': '```python\nprint("\\text $x$")\n```', 'math': r'$\frac{1}{2}$'})
    assert json.loads(repair_math_json(raw)) == json.loads(raw)


def test_json_latex_parenthesized_delimiters():
    raw = r'{"concept":"Division", "steps":["Divide."], "final_answer":"\(\frac{1}{2}\)", "uncertainty":"", "status":"ok"}'
    assert r'$\frac{1}{2}$' in parse_answer(raw)['markdown']


def test_bare_latex_equation_is_repaired_and_rendered():
    raw = r'{"concept":"Molarity", "steps":["Divide moles by volume."], "final_answer":"Molarity = \frac{0.30 \text{ mol}}{1.50 \text{ L}} = 0.20 \text{ M}", "uncertainty":"", "status":"ok"}'
    result = parse_answer(raw)
    assert '\x0c' not in result['markdown'] and '\t' not in result['markdown']
    assert r'Molarity = $\frac' in result['markdown']


def test_generation_token_and_stop_metadata_are_preserved(response):
    response[0].json.return_value = {'response': 'ok', 'done': True, 'done_reason': 'stop',
        'eval_count': 42, 'prompt_eval_count': 150, 'eval_duration': 9000000}
    client = OllamaClient()
    assert client.generate('prompt', answer=True) == 'ok'
    assert client.last_generation['eval_count'] == 42
    assert client.last_generation['options']['num_predict'] == 900
    assert client.last_generation['elapsed_seconds'] >= 0


def test_truncation_retains_raw_fragment_and_evidence(response):
    from ollama_client import OllamaTruncatedError
    response[0].json.return_value = {'response': '{"concept":', 'done': True,
                                    'done_reason': 'length', 'eval_count': 900, 'prompt_eval_count': 1000}
    client = OllamaClient()
    with pytest.raises(OllamaTruncatedError) as error:
        client.generate('prompt', answer=True)
    assert error.value.response == '{"concept":'
    assert error.value.metadata['eval_count'] == 900
