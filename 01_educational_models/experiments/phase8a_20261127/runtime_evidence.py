import sys,json,platform,importlib.metadata
from pathlib import Path
import requests
stage=Path(__file__).parent;result={'python':sys.version,'executable':sys.executable,'platform':platform.platform()}
result['packages']={n:importlib.metadata.version(n) for n in ['torch','transformers','scikit-learn','streamlit','vosk','sympy','matplotlib','rdkit']}
with requests.Session() as session:
    session.trust_env=False
    for endpoint in ['version','tags','ps']:
        try:
            r=session.get('http://127.0.0.1:11434/api/'+endpoint,timeout=10);r.raise_for_status();result['ollama_'+endpoint]=r.json()
        except Exception as exc:result['ollama_'+endpoint]={'error':str(exc)}
(stage/'runtime_evidence.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
