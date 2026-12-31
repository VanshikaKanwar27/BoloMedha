import json
from unittest.mock import Mock

import pytest
from streamlit.testing.v1 import AppTest

from answer_generator import generate_answer_result
from answer_quality import parse_answer
from math_rendering import difficulty_summary, math_segments, render_math


@pytest.mark.parametrize('source, expected', [
    (r'$a = \frac{F}{m}$', r'a = \frac{F}{m}'),
    (r'\(c = \frac{0.6\,\mathrm{mol}}{2\,\mathrm{L}}\)', r'c = \frac{0.6\,\mathrm{mol}}{2\,\mathrm{L}}'),
    (r'$$v = \frac{\Delta x}{\Delta t}\quad [\mathrm{m\,s^{-1}}]$$', r'v = \frac{\Delta x}{\Delta t}\quad [\mathrm{m\,s^{-1}}]'),
    (r'$\frac{1}{1+\frac{1}{x^{2}}}$', r'\frac{1}{1+\frac{1}{x^{2}}}'),
    ('$$\nE = mc^{2}\n$$', 'E = mc^{2}'),
])
def test_fraction_power_and_unit_tokens_reach_native_latex_intact(source, expected):
    surface = Mock()
    render_math(source, surface)
    surface.latex.assert_called_once_with(expected)
    surface.markdown.assert_not_called()


def test_math_segmentation_preserves_prose_code_links_and_currency():
    text = r'Use $x^{2}$, see [notes](https://example.test). `price = "$5"`' + '\n```python\nprint("$x$")\n```\n' + r'Cost: \$5.'
    parts = math_segments(text)
    assert [value for kind, value in parts if kind == 'latex'] == ['x^{2}']
    markdown = ''.join(value for kind, value in parts if kind == 'markdown')
    assert '```python\nprint("$x$")\n```' in markdown
    assert '[notes](https://example.test)' in markdown
    assert r'\$5' in markdown
    # Ambiguous products are never turned into quotients by formatting code.
    assert math_segments('a=Fm') == [('markdown', 'a=Fm')]


def test_short_inline_math_stays_in_its_sentence_and_equation_punctuation_is_attached():
    surface = Mock()
    render_math(r'The acceleration is $4\,\mathrm{m\,s^{-2}}$.', surface)
    surface.markdown.assert_called_once_with(r'The acceleration is $4\,\mathrm{m\,s^{-2}}$.')
    surface.latex.assert_not_called()
    surface.reset_mock()
    render_math(r'Calculate: $a=\frac{20}{5}=4$.', surface)
    surface.latex.assert_called_once_with(r'a=\frac{20}{5}=4\text{.}')
    assert all(call.args[0].strip() != '.' for call in surface.markdown.call_args_list)


def test_raw_single_and_double_json_escapes_keep_fraction_arguments():
    raw = r'{"concept":"Ratio", "steps":["Formula: $a = \frac{F}{m}$", "Substitute: $a=\\frac{20\\,\\mathrm{N}}{5\\,\\mathrm{kg}}$", "Calculate: $a=4\\,\\mathrm{m\\,s^{-2}}$", "Interpret: Velocity changes by 4 metres per second each second."], "final_answer":"$4\\,\\mathrm{m\\,s^{-2}}$", "uncertainty":"", "status":"ok"}'
    answer = parse_answer(raw)
    assert math_segments(answer['steps'][0])[-1] == ('latex', r'a = \frac{F}{m}')
    assert math_segments(answer['steps'][1])[-1] == ('latex', r'a=\frac{20\,\mathrm{N}}{5\,\mathrm{kg}}')
    assert len(answer['steps']) == 4


def test_bare_latex_normalization_covers_stored_spacing_issue_and_other_formulas():
    # A previous real Chemistry response had this shape, without math delimiters.
    assert ('latex', r'0.30 \, mol/L') in math_segments(r'M = 0.30 \, mol/L')
    assert math_segments(r'\frac{p^{2}+q^{2}}{r^{3}}') == [('latex', r'\frac{p^{2}+q^{2}}{r^{3}}')]
    assert math_segments(r'`\frac{p}{q}`') == [('markdown', r'`\frac{p}{q}`')]


def test_native_streamlit_components_render_formulas_and_keep_full_difficulty_reason():
    app = AppTest.from_string(r'''
from answer_quality import parse_answer
from ui_components import show_answer, show_classification
import json
info = {'subject': 'Chemistry', 'chapter': 'Solutions', 'difficulty': 'Easy', 'confidence': .95,
        'difficulty_reason': 'FULL_REASON: ' + 'Original detailed reasoning. ' * 20,
        'chapter_method': 'unchanged', 'difficulty_method': 'unchanged', 'warnings': []}
show_classification(info)
show_answer(parse_answer(json.dumps({'concept': 'Molarity',
    'steps': [r'Formula: $c=\frac{n}{V}$', r'Substitute: $c=\frac{0.6\,\mathrm{mol}}{2\,\mathrm{L}}$',
              r'Calculate: $c=0.3\,\mathrm{mol\,L^{-1}}$', 'Interpret: Each litre contains 0.3 mol of solute.'],
    'final_answer': r'$0.3\,\mathrm{mol\,L^{-1}}$', 'uncertainty': '', 'status': 'ok'})))
''').run(timeout=30)
    assert not app.exception
    formulas = [element.value for element in app.latex]
    assert any(r'\frac{n}{V}' in value for value in formulas)
    assert any(r'\frac{0.6\,\mathrm{mol}}{2\,\mathrm{L}}' in value for value in formulas)
    assert any(r'L^{-1}' in value for value in formulas)
    visible_caption = next(c.value for c in app.caption if c.value.startswith('Difficulty:'))
    assert len(visible_caption) < 130 and 'FULL_REASON' not in visible_caption
    assert any('FULL_REASON' in item.value for item in app.expander[0].markdown)
    assert {metric.label: metric.value for metric in app.metric}['Difficulty'] == 'Easy'


@pytest.mark.parametrize('label', ['Easy', 'Moderate', 'Tough', 'Unknown'])
def test_difficulty_caption_is_brief(label):
    summary = difficulty_summary(label)
    assert len(summary) < 130 and summary.count('.') <= 2


def test_generation_prompt_requests_ordered_educational_steps_and_safe_math():
    client = Mock()
    steps = [r'Formula: $a=\frac{F}{m}$', r'Substitute: $a=\frac{20}{5}$',
             r'Calculate: $a=4\,\mathrm{m\,s^{-2}}$', 'Interpret: Velocity increases by 4 m/s each second along the force.']
    client.generate.return_value = json.dumps({'concept': 'Newton second law', 'steps': steps,
        'final_answer': r'$4\,\mathrm{m\,s^{-2}}$', 'uncertainty': '', 'status': 'ok'})
    result = generate_answer_result('A net force of 20 N acts on a mass of 5 kg. Find the acceleration.', client=client)
    prompt = client.generate.call_args.args[0]
    assert prompt.index('1. "Formula:') < prompt.index('2. "Substitute:') < prompt.index('3. "Calculate:') < prompt.index('4. "Interpret:')
    assert 'explicit math delimiters' in prompt and 'both arguments in braces' in prompt
    assert result['steps'] == steps and result['math_validation']['scalar_check']['valid']


def test_missing_math_delimiters_trigger_one_bounded_correction():
    client = Mock()
    payload = {'concept': 'Acceleration', 'steps': ['Formula: a=F/m', 'Substitute: a=20/5',
              'Calculate: a=4 m/s^2', 'Interpret: Velocity changes each second.'],
              'final_answer': '4 m/s²', 'uncertainty': '', 'status': 'ok'}
    corrected = dict(payload, steps=[r'Formula: $a=\frac{F}{m}$', r'Substitute: $a=\frac{20}{5}$',
                                   r'Calculate: $a=4\,\mathrm{m\,s^{-2}}$', payload['steps'][3]])
    client.generate.side_effect = [json.dumps(payload), json.dumps(corrected)]
    result = generate_answer_result('A net force of 20 N acts on a mass of 5 kg. Find the acceleration.', client=client)
    assert result['status'] == 'ok' and client.generate.call_count == 2
    assert result['quality_repair']['initial_issues'][0]['code'] == 'math_delimiters'
    assert not result['presentation_validation']['issues']
    client.reset_mock()
    client.generate.side_effect = None
    client.generate.return_value = json.dumps(payload)
    result = generate_answer_result('A net force of 20 N acts on a mass of 5 kg. Find the acceleration.', client=client)
    assert result['status'] == 'uncertain' and client.generate.call_count == 2


def test_sql_punctuation_is_corrected_without_rewriting_query_text():
    from solution_presentation import check_solution_presentation
    bad = {'concept': 'SQL', 'steps': ['Filter and sort.'], 'final_answer': 'SELECT name FROM Students ORDER BY name ASC.', 'uncertainty': '', 'status': 'ok'}
    question = 'Write an SQL query to select student names alphabetically.'
    assert check_solution_presentation(bad, question=question)['issues'][0]['code'] == 'sql_code_format'
    correct = dict(bad, final_answer='```sql\nSELECT name FROM Students ORDER BY name ASC;\n```')
    client = Mock()
    client.generate.side_effect = [json.dumps(bad), json.dumps(correct)]
    result = generate_answer_result(question, 'Computer Science', client=client)
    assert result['status'] == 'ok' and result['final_answer'] == correct['final_answer']
    assert client.generate.call_count == 2
    assert not check_solution_presentation(dict(bad, final_answer='SQL is a database query language.'), question='What is SQL?')['issues']


def test_valid_plain_sql_is_fenced_without_an_unnecessary_retry():
    client = Mock()
    query = 'SELECT name FROM Students ORDER BY name ASC;'
    client.generate.return_value = json.dumps({'concept': 'SQL', 'steps': ['Select and sort names.'],
        'final_answer': query, 'uncertainty': '', 'status': 'ok'})
    result = generate_answer_result('Write an SQL query to list student names alphabetically.', 'Computer Science', client=client)
    assert result['status'] == 'ok' and client.generate.call_count == 1
    assert result['final_answer'] == '```sql\n' + query + '\n```'
    assert result['presentation_normalization']['original_final_answer'] == query
