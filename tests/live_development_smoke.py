"""Bounded real-model Streamlit profiling; outputs go to a temporary directory.

Run directly with --source and --output. These exposed development examples
are not an accuracy evaluation and are never added to a training dataset.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import time
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
QUESTIONS=[
    ('mathematics','Plot y=x^2-4 with roots and tangent at x=1.'),
    ('physics','Draw the parallel circuit of 6 Ω and 3 Ω resistors across a 12 V power supply.'),
    ('chemistry','Show a reaction-energy diagram with reactants=10 kJ/mol, products=-20 kJ/mol, transition state=50 kJ/mol.'),
    ('biology','Show the Tt × Tt Punnett square.'),
    ('computer_science','Visualize binary search for target=8 in [1,3,5,8,10].'),
]
EXTRA_QUESTIONS=[
    ('sql','Write an SQL query to find departments with more than three employees and display each department name and its average salary, ordered by average salary descending. Assume employees(department, salary).'),
    ('equilibrium','For N2(g) + 3H2(g) ⇌ 2NH3(g), explain the effect of increasing pressure on equilibrium position and K at constant temperature.'),
    ('dna','Compare the products of DNA replication and transcription. Does transcription directly produce a protein?'),
]


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--source',type=Path,default=ROOT/'01_educational_models/src')
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--extra-only',action='store_true')
    parser.add_argument('--case',choices=[q[0] for q in QUESTIONS+EXTRA_QUESTIONS])
    args=parser.parse_args()
    if args.output.exists(): raise RuntimeError('Refusing to replace an earlier measurement')
    sys.path.insert(0,str(args.source))
    os.environ['ROBOVAANI_MODELS_DIR']=str(ROOT/'01_educational_models/models')
    import_start=time.perf_counter()
    import torch
    from streamlit.testing.v1 import AppTest
    from classification import Classifier,load_models
    from answer_generator import generate_answer_result
    from ollama_client import OllamaClient,OllamaError
    from visual_learning import build_visual
    from visual_learning.rendering import render_visual,frame_count
    torch.set_num_threads(4)
    class Recorder(OllamaClient):
        def __init__(self): super().__init__(); self.calls=[]
        def generate(self,prompt,**kwargs):
            if len(self.calls)>=28: raise OllamaError('Bounded development smoke call limit reached')
            row=dict(stage='answer' if kwargs.get('answer') else '/'.join((kwargs.get('schema') or {}).get('properties',{})),prompt_chars=len(prompt))
            start=time.perf_counter()
            try:
                response=super().generate(prompt,**kwargs);row['response']=response;return response
            except Exception as exc: row['error']=str(exc);raise
            finally:
                row.update(seconds=time.perf_counter()-start,metadata=self.last_generation);self.calls.append(row)
    record=dict(import_seconds=time.perf_counter()-import_start,rows=[],calls=[],
        source_sha256={p.relative_to(args.source).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in args.source.rglob('*.py') if '__pycache__' not in p.parts})
    start=time.perf_counter();models=load_models();record['load_seconds']=time.perf_counter()-start
    record['models']=dict(subject=dict(architecture=type(models.subject).__name__,labels=models.subject.config.id2label,
        label2id=models.subject.config.label2id,training=models.subject.training,uncased=models.tokenizer.do_lower_case),
        fitted={name:dict(type=type(getattr(models,name)).__name__,classes=list(getattr(models,name).classes_),
                          vocabulary=len(getattr(models,name)[0].vocabulary_)) for name in ('mathematics','physics','difficulty')})
    client=Recorder();engine=Classifier(models,client=client)
    selected=[q for q in QUESTIONS+EXTRA_QUESTIONS if q[0]==args.case] if args.case else EXTRA_QUESTIONS if args.extra_only else QUESTIONS
    for ident,question in selected:
        print('Live profiling:',ident,flush=True);start=time.perf_counter();call_start=len(client.calls)
        with patch('classification.load_models',return_value=models),patch('classification.Classifier',return_value=engine),patch(
            'answer_generator.generate_answer_result',side_effect=lambda *a,**kw:generate_answer_result(*a,client=client,**kw)):
            app=AppTest.from_file(str(args.source/'unified_classifier_app.py')).run(timeout=90)
            app.text_area[0].input(question).run(timeout=30)
            app.button(key='submit_question').click().run(timeout=600)
            row=dict(id=ident,question=question,result=app.session_state['workflow_result'],
                errors=[e.value for e in app.error],exceptions=[e.message for e in app.exception],warnings=[w.value for w in app.warning],
                metrics={m.label:m.value for m in app.metric},images=len(app.image),downloads=len(app.get('download_button')))
            if app.slider:
                n=len(client.calls); app.slider[0].set_value(int(app.slider[0].max)).run(timeout=60)
                row['slider']=dict(last_frame=app.slider[0].value,extra_calls=len(client.calls)-n,exceptions=[e.message for e in app.exception])
        row.update(seconds=time.perf_counter()-start,calls=len(client.calls)-call_start)
        visual=build_visual(question)
        if visual.spec:
            start=time.perf_counter();rendered=render_visual(visual.spec,frame_count(visual.spec)-1)
            folder=args.output.parent/(args.output.stem+'_images');folder.mkdir(exist_ok=True)
            (folder/(ident+'.png')).write_bytes(rendered.png);(folder/(ident+'.svg')).write_bytes(rendered.svg)
            row.update(visual_facts=rendered.facts,render_seconds=time.perf_counter()-start)
        record['rows'].append(row);record['calls']=client.calls
        args.output.write_text(json.dumps(record,ensure_ascii=False,indent=2,default=str),encoding='utf-8')
        c=row['result'].get('classification') or {};a=row['result'].get('answer') or {}
        print(json.dumps(dict(id=ident,seconds=round(row['seconds'],2),calls=row['calls'],subject=c.get('subject'),chapter=c.get('chapter'),status=a.get('status'),verification=a.get('verification'),error=row['result'].get('error')),ensure_ascii=True),flush=True)


if __name__=='__main__': main()
