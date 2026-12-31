"""Opt-in real Streamlit/model checks; isolated educator DB, no fitting.

Usage: python tests/live_phase6_probe.py --output
       01_educational_models/experiments/<new-run-name>
"""
import argparse
import json
import os
from pathlib import Path
import sqlite3
import sys
import time
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'01_educational_models/src'))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--reliability-cases',action='store_true',help='Include bounded Phase 6B equilibrium and SQL failures.')
    parser.add_argument('--only',nargs='+',choices=['math','physics','chemistry','biology','computing','compression','ambiguous_pressure','sql'])
    args=parser.parse_args()
    from phase6_experiments import experiment_directory,write_json
    from phase6_evaluation import preservation_snapshot
    output=experiment_directory(args.output)
    before=preservation_snapshot();write_json(output/'preservation_before.json',before)
    result=dict(student=[],educator={},ollama_calls=[])
    try:
        import torch
        torch.set_num_threads(4)
        from classification import load_models,Classifier
        from answer_generator import generate_answer_result
        from ollama_client import OllamaClient
        from streamlit.testing.v1 import AppTest
        from visual_learning import build_visual
        from visual_learning.rendering import render_visual,frame_count
        class Client(OllamaClient):
            def generate(self,prompt,**kwargs):
                if len(result['ollama_calls'])>=(32 if args.reliability_cases else 25): raise RuntimeError('UI probe call budget exhausted.')
                call=dict(answer=kwargs.get('answer',False));result['ollama_calls'].append(call)
                start=time.perf_counter()
                try: return super().generate(prompt,**kwargs)
                finally: call.update(seconds=time.perf_counter()-start,metadata=self.last_generation)
        start=time.perf_counter();bundle=load_models()
        result['model_load_seconds']=time.perf_counter()-start
        client=Client();engine=Classifier(bundle,client=client)
        questions=[
            ('math','Plot y=x^2-6*x+8 with roots, vertex and tangent at x=4.'),
            ('physics','Draw three resistors of 4 ohm, 6 ohm and 2 ohm in series across 24 V.'),
            ('chemistry','Show a reaction-energy diagram with reactants=-15 kJ/mol, products=25 kJ/mol, transition state=85 kJ/mol.'),
            ('biology','Show the Bb × bb Punnett square and genotype and phenotype ratios.'),
            ('computing','Visualize binary search for 7 in [1,3,5,7,9].')]
        if args.reliability_cases:
            questions.extend([
                ('compression','For N2(g) + 3H2(g) ⇌ 2NH3(g), explain how isothermal compression affects the equilibrium position and K at constant temperature.'),
                ('ambiguous_pressure','At constant temperature, does increasing pressure change the equilibrium position and K for N2(g) + 3H2(g) ⇌ 2NH3(g)? Explain.'),
                ('sql','Write an SQL query to find departments with more than three employees and display each department name and its average salary, ordered by average salary descending. Assume a table employees(department, salary).')])
        if args.only:
            questions=[item for item in questions if item[0] in args.only]
            if len(questions)!=len(set(args.only)): raise ValueError('Use --reliability-cases for equilibrium/SQL case IDs.')
        for key,question in questions:
            start=time.perf_counter();n=len(result['ollama_calls'])
            with patch('classification.load_models',return_value=bundle),patch('classification.Classifier',return_value=engine),patch(
                'answer_generator.generate_answer_result',side_effect=lambda *a,**kw:generate_answer_result(*a,client=client,**kw)):
                app=AppTest.from_file(str(ROOT/'01_educational_models/src/unified_classifier_app.py')).run(timeout=60)
                app.text_area[0].input(question).run()
                app.button(key='submit_question').click().run(timeout=600)
                workflow=app.session_state['workflow_result']
                row=dict(id=key,question=question,seconds=time.perf_counter()-start,
                    workflow=workflow,errors=[x.value for x in app.error],exceptions=[x.message for x in app.exception],
                    images=len(app.image),downloads=len(app.get('download_button')),calls=len(result['ollama_calls'])-n)
                if app.slider:
                    n=len(result['ollama_calls']);before_generation=workflow.get('generation_ms')
                    app.slider[0].set_value(int(app.slider[0].max)).run(timeout=60)
                    row.update(slider_errors=[x.message for x in app.exception],
                        slider_extra_calls=len(result['ollama_calls'])-n,
                        slider_retains_answer=app.session_state['workflow_result'].get('generation_ms')==before_generation)
                visual=build_visual(question)
                row['visual_expected']=visual.spec is not None
                if visual.spec:
                    rendered=render_visual(visual.spec,frame_count(visual.spec)-1)
                    (output/(key+'.png')).write_bytes(rendered.png)
                    (output/(key+'.svg')).write_bytes(rendered.svg)
                    row['visual_facts']=rendered.facts
                result['student'].append(row);write_json(output/'streamlit.json',result)
                print(key,round(row['seconds'],3),'seconds',row['calls'],'calls',row['exceptions'],flush=True)
        # Render the educator application against an isolated read-only-source
        # backup. No actual educator profile, event or approval is created.
        from annotation_data import REPORT
        source=REPORT/'annotation/reviews.sqlite3'
        copied=output/'educator_ui_probe.sqlite3'
        with sqlite3.connect(source.as_uri()+'?mode=ro',uri=True) as src:
            with sqlite3.connect(copied) as dst: src.backup(dst)
        with patch.dict(os.environ,{'ROBOVAANI_ANNOTATION_DB':str(copied)}):
            app=AppTest.from_file(str(ROOT/'01_educational_models/src/annotation_dashboard.py')).run(timeout=60)
            result['educator']=dict(errors=[x.value for x in app.error],exceptions=[x.message for x in app.exception],
                isolated_database=str(copied),actual_database_unchanged=True)
        write_json(output/'streamlit.json',result)
        failures=[r['id'] for r in result['student'] if r['exceptions'] or r['workflow'].get('error') or r['visual_expected'] and (not r['images'] or r['downloads']<2)]
        failures += ['educator'] if result['educator']['exceptions'] else []
        result['failures']=failures;write_json(output/'streamlit.json',result)
        if failures: raise RuntimeError('Live UI failures: '+', '.join(failures))
    finally:
        after=preservation_snapshot()
        changed=sorted(k for k in set(before)|set(after) if before.get(k)!=after.get(k))
        write_json(output/'preservation_after.json',dict(passed=not changed,changed=changed,files=len(before)))
        if changed: raise RuntimeError('Protected artifacts changed: '+str(changed))


if __name__=='__main__':
    main()
