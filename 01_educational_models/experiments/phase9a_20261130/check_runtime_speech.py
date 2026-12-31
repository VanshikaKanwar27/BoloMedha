from pathlib import Path
import sys,os,json,time,platform,importlib.metadata,importlib.util,io,wave,random,array
import psutil
import vosk
vosk.SetLogLevel(-1)
D=Path(r'C:\Users\vansh\Documents\Codex\robovaani-model-research');E=D/'01_educational_models/experiments/phase9a_20261130'
sys.path.insert(0,str(D/'01_educational_models/src'))
from visual_learning import build_visual
from visual_learning.visual_elements import build_context
from visual_learning.visual_commands import visual_speech_phrases
from visual_learning.visual_speech import vocabulary_report
from visual_learning.anatomy_speech import LocalSpeechRecognizer,readiness,MAX_AUDIO_BYTES,MAX_SECONDS,MIN_WORD_CONFIDENCE
from local_config import get_settings
out=dict(hardware=dict(cpu=platform.processor(),logical_cpus=psutil.cpu_count(),physical_cpus=psutil.cpu_count(logical=False),ram_bytes=psutil.virtual_memory().total,available_ram_snapshot_bytes=psutil.virtual_memory().available),
 packages={p:bool(importlib.util.find_spec(p)) for p in ('vosk','whisper','faster_whisper','torchaudio','TTS','pyttsx3')},
 versions={p:importlib.metadata.version(p) for p in ('streamlit','torch','transformers','vosk','matplotlib')},
 settings=dict(model=get_settings().ollama_model,url=get_settings().ollama_url),
 speech=dict(readiness=readiness(),limits=dict(bytes=MAX_AUDIO_BYTES,seconds=MAX_SECONDS,min_word_confidence=MIN_WORD_CONFIDENCE)),
 qualification='Native offline English backend/vocabulary and synthetic audio only. No real microphone, Hindi ASR or TTS verification.')
questions=['Plot y=x^2-4.','Draw the parallel circuit of 6 ohm and 3 ohm resistors across 12 V.','Draw ethanol and highlight its alcohol group.','Draw the human heart.','Visualize bubble sort for [5,3,8,1,2].']
out['vocabulary']=[]
for q in questions:
 try:
  v=build_visual(q);c=build_context(v.spec);view=c.views[0][0];p=visual_speech_phrases(c,view)
  out['vocabulary'].append(dict(question=q,report=vocabulary_report(p)))
 except Exception as exc:out['vocabulary'].append(dict(question=q,error=type(exc).__name__+': '+str(exc)))
def wav(samples):
 stream=io.BytesIO()
 with wave.open(stream,'wb') as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(16000);w.writeframes(array.array('h',samples).tobytes())
 return stream.getvalue()
phrases=visual_speech_phrases(build_context(build_visual('Draw the human heart.').spec),'heart')
out['synthetic_audio']=[]
for name,samples in [('silence',[0]*32000),('seeded_white_noise',[random.Random(81+i).randint(-1500,1500) for i in range(32000)])]:
 t=time.perf_counter()
 r=LocalSpeechRecognizer().transcribe(wav(samples),phrases=phrases)
 out['synthetic_audio'].append(dict(name=name,status=r.status,transcript=r.transcript,confidence=r.confidence,seconds=time.perf_counter()-t))
(E/'runtime_and_speech.json').write_text(json.dumps(out,indent=2,ensure_ascii=False),encoding='utf-8')
print(json.dumps(out,indent=2,ensure_ascii=False)[:4500])
