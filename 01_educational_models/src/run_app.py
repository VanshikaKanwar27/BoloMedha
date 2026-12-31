"""Portable launcher/readiness checks. Does not install or download models."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
from local_config import BASE,get_settings
from app_security import access_policy,safe_error,auth_ready


def readiness(app,probe_ollama=True):
    errors=[];warnings=[];settings=get_settings()
    for name in ('streamlit',)+ (('sympy','matplotlib','torch','transformers','sklearn','joblib','requests') if app=='student' else ()):
        if importlib.util.find_spec(name) is None: errors.append('Missing dependency: '+name)
    if errors: return dict(app=app,ready=False,can_start=False,errors=errors,warnings=warnings)
    if app=='student':
        from classification import MODEL_FILES,SUBJECTS
        paths=[settings.models/name for name in MODEL_FILES.values()]+[settings.models/'mmlu_distilbert'/name for name in ('config.json','tokenizer.json','model.safetensors')]
        if any(not path.is_file() for path in paths): errors.append('One or more required classifier files are missing.')
        else:
            try:
                config=json.loads((settings.models/'mmlu_distilbert/config.json').read_text())
                if not isinstance(config,dict) or not isinstance(config.get('id2label'),dict) or set(config['id2label'].values())!=set(SUBJECTS): errors.append('Subject checkpoint label mapping is incompatible.')
            except (ValueError,KeyError,TypeError): errors.append('Subject checkpoint configuration is invalid.')
        if probe_ollama:
            import requests
            try:
                with requests.Session() as session:
                    session.trust_env=False
                    result=session.get(settings.ollama_url+'/api/tags',timeout=(3,5),allow_redirects=False)
                    result.raise_for_status()
                    names={m.get('name') for m in result.json().get('models',[])}
                    if settings.ollama_model not in names: warnings.append('The configured Ollama model is not available; generative features are degraded.')
            except (requests.RequestException,ValueError,TypeError): warnings.append('Ollama readiness could not be confirmed; local calculations remain available.')
    else:
        from annotation_data import load_release
        try: load_release()
        except (ValueError,OSError,KeyError): errors.append('The pinned annotation release is unavailable or changed.')
        path=Path(os.getenv('ROBOVAANI_ANNOTATION_DB',str(BASE.parent/'reports/phase3b_20261023/annotation/reviews.sqlite3'))).expanduser()
        if not path.is_absolute(): path=BASE.parent/path
        parent=path.parent
        while not parent.exists(): parent=parent.parent
        if not os.access(parent,os.W_OK): errors.append('Annotation storage is not writable.')
    return dict(app=app,ready=not errors and not warnings,can_start=not errors,errors=errors,warnings=warnings)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--app',choices=('student','educator'),default='student')
    parser.add_argument('--host',default=os.getenv('ROBOVAANI_STREAMLIT_HOST','127.0.0.1'))
    parser.add_argument('--port',type=int);parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    try:
        os.chdir(BASE.parent)
        protected=access_policy(args.host,args.app)
        from beta_security import beta_enabled,validate_beta_runtime,verify_ollama_listener
        if beta_enabled():
            import streamlit as st
            keys=('server.enableCORS','server.enableXsrfProtection','server.enableStaticServing','server.maxUploadSize','server.disconnectedSessionTTL')
            validate_beta_runtime(get_settings(),{k:st.get_option(k) for k in keys})
            verify_ollama_listener(get_settings())
        if protected and not auth_ready(args.host): raise ValueError('OIDC configuration is incomplete; startup refused.')
        port=args.port if args.port is not None else int(os.getenv('ROBOVAANI_STREAMLIT_PORT','8501' if args.app=='student' else '8502'))
        if not 1<=port<=65535: raise ValueError('Port must be between 1 and 65535.')
        result=readiness(args.app)
        if args.check: print(json.dumps(result));return 0 if result['ready'] else 1
        if not result['can_start']: print(json.dumps(result));return 1
        if result['warnings']: print(json.dumps(result))
        target=BASE/'src'/('unified_classifier_app.py' if args.app=='student' else 'annotation_dashboard.py')
        command=[sys.executable,'-m','streamlit','run',str(target),'--server.address='+args.host,'--server.port='+str(port)]
        if beta_enabled():
            from urllib.parse import urlparse
            public=urlparse(os.environ['ROBOVAANI_BETA_PUBLIC_URL'])
            command.extend(['--browser.serverAddress='+public.hostname,'--browser.serverPort='+str(public.port or 443)])
        return subprocess.call(command,cwd=BASE.parent)
    except (ValueError,OSError,RuntimeError) as exc: print(safe_error(exc));return 1


if __name__=='__main__': raise SystemExit(main())
