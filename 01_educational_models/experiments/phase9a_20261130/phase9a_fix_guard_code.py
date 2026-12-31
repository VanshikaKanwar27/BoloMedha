from pathlib import Path
p=Path(r'C:\Users\vansh\Documents\Codex\robovaani-model-research\01_educational_models\src\multilingual\translation.py')
text=p.read_text('utf-8')
start=text.index('def question_form(');end=text.index('\ndef translate_text',start)
before=text[start:end]
after=before.replace(",' ',text)",",'[non-prose]',text)").replace(",' ',prose)",",'[non-prose]',prose)")
assert after!=before
p.write_text(text[:start]+after+text[end:],encoding='utf-8')
print('Preserved a non-prose sentinel so stripping a code/quoted prefix cannot manufacture an interrogative.')
