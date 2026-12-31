"""Create an isolated training extension environment without changing production.

Use --create to initialize it. --install adds only the two pinned training
packages. Local torch/Transformers are reused read-only through a .pth file;
cloud jobs instead install the full requirements-sft.txt into a fresh environment.
"""
import argparse
from pathlib import Path
import subprocess
import sys


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--create',action='store_true',required=True)
    parser.add_argument('--install',action='store_true')
    args=parser.parse_args()
    root=Path(__file__).resolve().parents[2]
    directory=Path(__file__).resolve().parent/'.venv-sft'
    subprocess.run([sys.executable,'-m','venv',str(directory)],check=True)
    site=directory/'Lib/site-packages' if sys.platform=='win32' else directory/'lib'/('python'+'.'.join(map(str,sys.version_info[:2])))/'site-packages'
    runtime=root/'venv/Lib/site-packages'
    if sys.platform!='win32' or not runtime.is_dir():
        raise ValueError('This local read-only runtime bootstrap is for the existing Windows project. Use full requirements in a fresh cloud environment.')
    (site/'robovaani_readonly_runtime.pth').write_text(str(runtime)+'\n',encoding='utf-8')
    executable=directory/'Scripts/python.exe'
    if args.install:
        subprocess.run([str(executable),'-m','pip','install','--no-deps','peft==0.21.2','trl==1.17.1'],check=True)
    print(executable)


if __name__=='__main__':main()
