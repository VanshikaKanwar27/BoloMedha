from types import SimpleNamespace
from unittest.mock import Mock

import pytest

import classification
from chapter_taxonomy import CHAPTERS, DESCRIPTIONS
from classification import Classifier, ModelBundle, load_models, predict_difficulty, validate_question
from local_config import Settings
from ollama_client import OllamaError


def model(label, classes=None):
    return SimpleNamespace(predict=Mock(return_value=[label]), classes_=classes or [label])


@pytest.fixture
def models():
    return ModelBundle(None, None, model('Differentiation'), model("Newton's Laws of Motion"), model('Tough'))


@pytest.mark.parametrize('text', ['', '  ', None, '???', '📚'])
def test_invalid_question(text):
    with pytest.raises(ValueError):
        validate_question(text)


def test_question_limit_and_utf8():
    assert validate_question('  Explain कोशिका 🙂  ') == 'Explain कोशिका 🙂'
    with pytest.raises(ValueError, match='shorten'):
        validate_question('x' * 4001)


def test_missing_model_files_fail_before_import(tmp_path):
    with pytest.raises(FileNotFoundError, match='Required local model files'):
        load_models(Settings(models=tmp_path))


@pytest.mark.parametrize('url', ['https://example.com', 'http://192.168.1.2:11434', 'http://localhost@evil.test', 'http://localhost/api'])
def test_local_only_config(url):
    with pytest.raises(ValueError, match='loopback'):
        Settings(ollama_url=url)


@pytest.mark.parametrize('subject', ['Mathematics', 'Physics'])
def test_review_failure_keeps_trained_prediction(models, subject):
    client = Mock()
    client.chapter.side_effect = OllamaError('offline')
    result, method, warnings = Classifier(models, client).predict_chapter('An educational question', subject)
    assert result == getattr(models, subject.lower()).classes_[0]
    assert 'fallback' in method and warnings == ['offline']


@pytest.mark.parametrize('subject', ['Biology', 'Chemistry', 'Computer Science'])
def test_zero_shot_failure_discloses_uncertainty(models, subject):
    client = Mock()
    client.chapter.side_effect = OllamaError('bad JSON')
    result, method, warnings = Classifier(models, client).predict_chapter('A question', subject)
    assert result == 'Uncertain chapter' and warnings


def test_review_agreement_and_correction(models):
    models.mathematics.classes_ = ['Differentiation', 'Quadratic Equations']
    client = Mock()
    client.chapter.return_value = 'Differentiation'
    engine = Classifier(models, client)
    assert engine.predict_chapter('q', 'Mathematics')[1] == 'ML + Qwen agreement'
    client.chapter.return_value = 'Quadratic Equations'
    assert engine.predict_chapter('q', 'Mathematics')[:2] == ('Quadratic Equations', 'Qwen-reviewed Mathematics classifier')


def test_chapter_descriptions_cover_every_label():
    for subject, chapters in CHAPTERS.items():
        assert set(chapters) <= set(DESCRIPTIONS[subject])
        assert all(len(DESCRIPTIONS[subject][chapter]) > 20 for chapter in chapters)


@pytest.mark.parametrize('question,expected', [
    ('Find the derivative of x^3', 'Easy'),
    ('Find the derivative of x using the limit definition', 'Tough'),
    ('What does this function return?', 'Easy'),
    ('Prove this theorem', 'Tough'),
    ('Explain photosynthesis', 'Tough')])
def test_existing_difficulty_policy(question, expected):
    assert predict_difficulty(question, model('Tough')) == expected


def test_classification_warns_for_domain_shift(models, monkeypatch):
    monkeypatch.setattr(classification, 'predict_subject', lambda *_: ('Biology', .45))
    client = Mock()
    client.chapter.return_value = 'Cell: The Unit of Life'
    result = Classifier(models, client).classify('Explain the cell in [IMAGE].')
    # The low-confidence subject review was unavailable/invalid. A chapter
    # conditioned on that unresolved subject must not look accepted.
    assert result['chapter'] == 'Uncertain chapter'
    assert result['routing_uncertainty']['subject'] and result['routing_uncertainty']['chapter']
    client.chapter.assert_not_called()
    assert len(result['warnings']) >= 4
    assert all(value >= 0 for value in result['timings'].values())
