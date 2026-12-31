from pathlib import Path
import shutil,hashlib,json,xml.etree.ElementTree as ET
from PIL import Image

D=Path(r'C:\Users\vansh\Documents\Codex\robovaani-model-research')
E=D/'01_educational_models/experiments/phase9a_20261130'
R=Path(__file__).parent
files={}
for ext in ('png','svg'):
    src=Path.home()/'Downloads'/f'BoloMedha_anatomy.{ext}'
    dest=E/f'browser_highlighted_brain.{ext}'
    shutil.copyfile(src,dest)
    if ext=='png':
        with Image.open(dest) as im:
            im.verify()
    else:
        root=ET.parse(dest).getroot()
        assert root.tag.endswith('svg')
        assert b'anatomy-brain-cerebrum' in dest.read_bytes()
    files[dest.name]={'bytes':dest.stat().st_size,'sha256':hashlib.sha256(dest.read_bytes()).hexdigest()}
for name in ('phase9a_hindi_highlight.jpg','phase9a_hindi_cleared.jpg','phase9a_hindi_preferences.jpg','phase9a_confirmation.jpg'):
    if (R/name).exists():shutil.copyfile(R/name,E/name)
note={
    'date':'2026-12-01','url':'http://127.0.0.1:8533/',
    'original_question':'मानव मस्तिष्क का चित्र दिखाओ।',
    'actual_english_interpretation':'Draw the image of human brain.',
    'classification':{'subject':'Biology','chapter':'Neural Control and Coordination','difficulty':'Easy','subject_confidence_percent':93.5},
    'typed_commands':[
        {'command':'प्रमस्तिष्क को हाइलाइट करो।','status':'Highlighted: Cerebrum.'},
        {'command':'सभी हाइलाइट हटाओ।','status':'Highlights cleared.'},
        {'command':'अनुमस्तिष्क को ज़ूम करो।','status':'Zoomed to: Cerebellum.'}],
    'answer_dom_section_preserved_after_highlight_downloads_and_clearing':True,
    'answer_section_compared_characters':2361,
    'real_microphone_test':False,
    'browser_downloads':files,
    'current_limitations':['Generic drawing instructions rather than a strong educational explanation','Visible None, as the structures and their functions are provided in the validated facts. note','Partial interface localization only'],
    'server_health_after_restart':'HTTP 200 ok',
    'restart_reason':'Prior localhost server was unavailable when this continuation began; no benchmark rerun or thresholds changed.'
}
(E/'final_browser_evidence.json').write_text(json.dumps(note,ensure_ascii=False,indent=2),encoding='utf-8')
p=D/'BOLOMEDHA_PHASE9A_MULTILINGUAL_REPORT.md'
text=p.read_text('utf-8')
text += '''

## 12. Final browser verification on 1 December

The prior localhost server was unavailable at the start of the final continuation. Only the Documents application was restarted on port 8533; its health endpoint returned HTTP 200 `ok`. The complete 150-record benchmark was not rerun. `start_bolomedha.ps1 -CheckOnly` passed with the existing Python runtime, installed dependencies and English Vosk directory.

In the real browser, `मानव मस्तिष्क का चित्र दिखाओ।` produced the local interpretation `Draw the image of human brain.` Solving remained disabled until this test interpretation was reviewed and confirmed. This software test confirmation is not a gold-label or educator approval. The actual result was Biology / Neural Control and Coordination / Easy, 93.5% subject confidence, with the existing lateral brain atlas.

The Hindi typed commands `प्रमस्तिष्क को हाइलाइट करो।`, `सभी हाइलाइट हटाओ।` and `अनुमस्तिष्क को ज़ूम करो।` reported Highlighted: Cerebrum, Highlights cleared, and Zoomed to: Cerebellum respectively. Visual inspection confirmed the cerebrum selection outline and its removal. The non-empty 2,361-character solution DOM section remained identical after highlighting, downloads and clearing. This is a typed-command browser check, not speech recognition. The earlier instrumented five-subject application tests establish the zero-extra-Ollama interaction count; browser state alone is not a call profiler.

Actual browser downloads completed to the local Downloads folder for both `BoloMedha_anatomy.png` (481,400 bytes) and `BoloMedha_anatomy.svg` (439,182 bytes). Copies, integrity checks and hashes are retained as `browser_highlighted_brain.*` and `final_browser_evidence.json`. All five subjects' PNG/SVG renderer and download-control checks were performed through the actual application test harness; only this brain sample was downloaded through the browser in this final check.

Switching the interface to हिन्दी retained the original question, classification, answer and visual state. The question label and primary/reset buttons rendered in Devanagari, while ASR remained English and TTS unavailable. Detailed scientific labels and much explanatory interface text remain English.

The live answer was still generic and included the awkward note “None, as the structures and their functions are provided in the validated facts.” It also described the drawing as completed. This multilingual phase does not establish complete answer correctness or fix the existing educational explanation/uncertainty-formatting backlog. No unrelated anatomy or answer-generator code was changed to hide these observations.

![Hindi interface preferences in the actual application](01_educational_models/experiments/phase9a_20261130/phase9a_hindi_preferences.jpg)

![Brain highlight selected with a Hindi typed command](01_educational_models/experiments/phase9a_20261130/phase9a_hindi_highlight.jpg)

![The same brain after clearing highlights](01_educational_models/experiments/phase9a_20261130/phase9a_hindi_cleared.jpg)
'''
p.write_text(text,encoding='utf-8')
print('Saved real browser evidence, validated both downloads, and appended actual observations.')
