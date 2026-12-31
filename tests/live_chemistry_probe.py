"""Bounded manual invocation: real classifiers/Ollama and real Streamlit visuals."""
import json
from pathlib import Path
import sys
import time
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'01_educational_models/src'))


def main():
    import torch
    torch.set_num_threads(4)
    from classification import Classifier,load_models
    from ollama_client import OllamaClient
    from answer_generator import generate_answer_result
    from streamlit.testing.v1 import AppTest
    from visual_learning import build_visual
    from visual_learning.rendering import render_visual
    import argparse
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--run-name',default='live')
    args=parser.parse_args()
    if not args.run_name.replace('_','').isalnum():raise ValueError('Invalid run name.')
    output=ROOT/'01_educational_models/experiments/chemistry_visuals_20261104'/args.run_name
    output.mkdir(parents=True,exist_ok=False)
    class BoundedClient(OllamaClient):
        def __init__(self):super().__init__();self.calls=[]
        def generate(self,prompt,**kwargs):
            if len(self.calls)>=8:raise RuntimeError('Live smoke call budget exhausted.')
            started=time.perf_counter()
            try:return super().generate(prompt,**kwargs)
            finally:self.calls.append(dict(answer=kwargs.get('answer',False),seconds=time.perf_counter()-started))
    client=BoundedClient();bundle=load_models();engine=Classifier(bundle,client=client);rows=[]
    for key,question in [('ethanol','Draw the molecular structure of ethanol.'),
                         ('parallel','Draw two resistors of 6 ohm and 3 ohm in parallel across 12 V.')]:
        with patch('classification.load_models',return_value=bundle),patch('classification.Classifier',return_value=engine),patch(
            'answer_generator.generate_answer_result',side_effect=lambda *a,**kw:generate_answer_result(*a,client=client,**kw)):
            started=time.perf_counter()
            app=AppTest.from_file(str(ROOT/'01_educational_models/src/unified_classifier_app.py')).run(timeout=60)
            app.text_area[0].input(question).run();app.button(key='submit_question').click().run(timeout=600)
            result=app.session_state['workflow_result'];visual=build_visual(question)
            rendered=render_visual(visual.spec)
            (output/(key+'.png')).write_bytes(rendered.png);(output/(key+'.svg')).write_bytes(rendered.svg)
            rows.append(dict(question=question,workflow=result,seconds=time.perf_counter()-started,
                visual_kind=visual.spec.kind,images=len(app.image),downloads=len(app.get('download_button')),
                exceptions=[e.message for e in app.exception],errors=[e.value for e in app.error]))
            (output/'results.json').write_text(json.dumps(dict(rows=rows,calls=client.calls),indent=2,ensure_ascii=False),encoding='utf-8')
            print(key,round(rows[-1]['seconds'],2),rows[-1]['exceptions'],rows[-1]['errors'],flush=True)
            assert not app.exception and not result.get('error') and app.image and len(app.get('download_button'))==2


if __name__=='__main__':main()
