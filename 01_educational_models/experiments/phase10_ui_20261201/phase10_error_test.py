from pathlib import Path
D=Path(r'C:\Users\vansh\Documents\Codex\robovaani-model-research')
p=D/'tests/test_phase10_ui.py';text=p.read_text('utf-8')
text+='''

def test_service_failure_retains_classification_and_allows_explicit_retry(configured_app):
 generate,loader=configured_app
 answer=generate.return_value
 generate.side_effect=[RuntimeError('Synthetic local model outage'),answer]
 app=AppTest.from_file(str(APP)).run(timeout=40)
 app.text_area(key='question_input').input('Find work done by 6 N over 4 m.').run()
 app.button(key='submit_question').click().run(timeout=40)
 assert not app.exception and app.error
 assert {m.label:m.value for m in app.metric}['Subject']=='Physics'
 assert not app.button(key='submit_question').disabled
 app.button(key='submit_question').click().run(timeout=40)
 assert not app.exception and not app.error and generate.call_count==2
 assert any('24 J' in m.value for m in app.markdown)
 assert loader.call_count==1
'''
p.write_text(text,encoding='utf-8')
