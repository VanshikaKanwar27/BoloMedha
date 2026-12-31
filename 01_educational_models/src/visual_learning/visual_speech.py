"""Shared facade over the unchanged offline anatomy speech backend."""
from .anatomy_speech import LocalSpeechRecognizer as VisualSpeechRecognizer
from .anatomy_speech import readiness,MAX_AUDIO_BYTES,MIN_WORD_CONFIDENCE


def vocabulary_report(phrases):
    from .anatomy_speech import local_model,_model
    path=local_model()
    if not readiness()[0] or path is None:return dict(available=False,missing_words=[],usable_phrases=0)
    stat=(path/'am/final.mdl').stat()
    model=_model(str(path),(stat.st_size,stat.st_mtime_ns))
    words={w for phrase in phrases for w in phrase.split()}
    missing={w for w in words if model.vosk_model_find_word(w)<0}
    return dict(available=True,missing_words=sorted(missing),usable_phrases=sum(not missing.intersection(p.split()) for p in phrases),
                unknown_token_supported='[unk]' not in missing)
