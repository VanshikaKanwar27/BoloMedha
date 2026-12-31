"""Optional local Vosk adapter. No network requests, downloads or audio files."""
from array import array
from dataclasses import dataclass
from functools import lru_cache
from io import BytesIO
import importlib.util
import json
import math
import os
from pathlib import Path
import sys
import wave

MAX_AUDIO_BYTES = 512*1024
MAX_SECONDS = 15
SAMPLE_RATE = 16000
MIN_WORD_CONFIDENCE = .75


@dataclass(frozen=True)
class Recognition:
    status: str
    transcript: str = ''
    confidence: float | None = None
    message: str = ''


def local_model():
    value = os.getenv("ROBOVAANI_VOSK_MODEL_DIR", "").strip()
    candidates = []
    if value:
        configured = Path(value).expanduser()
        if configured.is_absolute():
            candidates.append(configured)
    candidates.append(
        Path(__file__).resolve().parent
        / "speech_models"
        / "vosk-model-small-en-us-0.15"
    )
    for path in candidates:
        if not path.is_dir():
            continue
        if not (path / "am/final.mdl").is_file():
            continue
        if not (path / "conf/model.conf").is_file():
            continue
        if not (
            (path / "graph/HCLG.fst").is_file()
            or all(
                (path / name).is_file()
                for name in ("graph/HCLr.fst", "graph/Gr.fst")
            )
        ):
            continue
        return path.resolve()
    return None


def readiness():
    try:
        ready=importlib.util.find_spec('vosk') is not None and local_model() is not None
    except (OSError,ValueError,ImportError):ready=False
    return ready,('Local speech is configured; actual recognition quality still needs microphone testing.' if ready else
        'Voice transcription unavailable: configure the optional Vosk package and ROBOVAANI_VOSK_MODEL_DIR with an existing local model. Typed commands work now. No model is downloaded automatically.')


def validate_audio(raw):
    if not isinstance(raw,bytes) or not 44<=len(raw)<=MAX_AUDIO_BYTES:
        raise ValueError('Record a WAV command up to 15 seconds and 512 KiB.')
    if raw[:4]!=b'RIFF' or raw[8:12]!=b'WAVE':raise ValueError('Only PCM WAV recordings are supported.')
    try:
        with wave.open(BytesIO(raw),'rb') as wav:
            frames=wav.getnframes()
            if wav.getnchannels()!=1 or wav.getsampwidth()!=2 or wav.getframerate()!=SAMPLE_RATE or wav.getcomptype()!='NONE':
                raise ValueError('Record mono, 16-bit PCM WAV at 16 kHz.')
            if not SAMPLE_RATE//6 <= frames <= MAX_SECONDS*SAMPLE_RATE:
                raise ValueError('Record a command between about 0.2 and 15 seconds.')
            pcm=wav.readframes(frames)
            if len(pcm)!=frames*2:raise ValueError('The audio recording is truncated.')
    except (wave.Error,EOFError) as exc:raise ValueError('The WAV recording is malformed.') from exc
    samples=array('h');samples.frombytes(pcm)
    if sys.byteorder!='little':samples.byteswap()
    rms=math.sqrt(sum(int(v)*int(v) for v in samples)/len(samples))
    return pcm,rms


@lru_cache(maxsize=1)
def _model(path,fingerprint):
    from vosk import Model
    # Supplying a concrete directory avoids Vosk language/name auto-downloads.
    return Model(path)


def _decode(pcm,phrases=None):
    from vosk import KaldiRecognizer
    path=local_model()
    if path is None:raise ValueError('No configured model')
    stat=(path/'am/final.mdl').stat()
    model=_model(str(path),(stat.st_size,stat.st_mtime_ns))
    decoder=KaldiRecognizer(model,SAMPLE_RATE)
    if phrases is not None:
        if not isinstance(phrases,(tuple,list)) or not 1<=len(phrases)<=4096 or any(not isinstance(p,str) or not p or len(p)>256 for p in phrases):
            raise ValueError('Invalid speech context')
        if model.vosk_model_find_word('[unk]')<0:
            raise ValueError('This model does not support unknown-word rejection')
        # Exclude complete phrases containing missing model vocabulary; never
        # drop individual words and reinterpret an unsupported anatomical name.
        vocabulary={word:model.vosk_model_find_word(word)>=0 for phrase in phrases for word in phrase.split()}
        supported=sorted({phrase for phrase in phrases if all(vocabulary[word] for word in phrase.split())}|{'[unk]'})
        if len(supported)<2:raise ValueError('No supported speech context')
        decoder.SetGrammar(json.dumps(supported))
    decoder.SetWords(True)
    results=[]
    for offset in range(0,len(pcm),8000):
        if decoder.AcceptWaveform(pcm[offset:offset+8000]):results.append(json.loads(decoder.Result()))
    results.append(json.loads(decoder.FinalResult()))
    text=' '.join(item.get('text','').strip() for item in results).strip()
    words=[word for item in results for word in item.get('result',[])]
    confidences=[word.get('conf') for word in words]
    score=min(confidences) if confidences and all(type(c) in (float,int) and math.isfinite(c) and 0<=c<=1 for c in confidences) else None
    return text,score


class LocalSpeechRecognizer:
    """A small injectable adapter boundary; tests never impersonate real speech."""
    def transcribe(self,raw,*,phrases=None):
        try:pcm,rms=validate_audio(raw)
        except (ValueError,OverflowError) as exc:return Recognition('invalid_audio',message=str(exc))
        if rms<40:return Recognition('silence',message='No usable speech level was detected. Record more clearly or type the command.')
        if not readiness()[0]:return Recognition('unavailable',message=readiness()[1])
        try:
            text,score=_decode(pcm) if phrases is None else _decode(pcm,phrases)
            if not isinstance(text,str) or len(text)>256 or any(ord(c)<32 for c in text):
                return Recognition('error',message='The recognizer returned an invalid transcript. Type the command instead.')
            if not text.strip():return Recognition('no_speech',message='No speech was recognized. Try a quieter setting or type the command.')
            if '[unk]' in text.split():
                return Recognition('unknown_speech',text,score,'Speech included words outside the supported command context. Highlights were not changed; check or type the command.')
            if score is None or type(score) not in (float,int) or not math.isfinite(score) or not MIN_WORD_CONFIDENCE<=score<=1:
                return Recognition('low_confidence',text,score if type(score) in (float,int) and math.isfinite(score) else None,
                    'Recognition confidence is insufficient. Highlights were not changed; check or type the command.')
            return Recognition('ok',text,float(score),'Local transcript ready.')
        except Exception:
            return Recognition('error',message='Local speech recognition failed. Highlights were not changed; use the typed command.')
