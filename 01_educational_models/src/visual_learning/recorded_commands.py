"""Bounded, session-local audio submissions; no inference or permanent storage."""
import hashlib
from .anatomy_speech import MAX_AUDIO_BYTES


def take_recording(recording, saved):
    """Claim each uploaded recording once, including rejected submissions.

    Streamlit file IDs distinguish intentional new recordings with identical
    audio. The bounded digest fallback also supports in-memory adapters.
    Only digests are retained, never recordings or upload identifiers.
    """
    file_id=getattr(recording,'file_id',None)
    file_id=file_id if isinstance(file_id,str) else ''
    size=getattr(recording,'size',MAX_AUDIO_BYTES+1)
    raw=b'';error=None
    try:
        if not isinstance(size,int) or size>MAX_AUDIO_BYTES:
            error='Recording exceeds 512 KiB. Highlights were not changed.'
        else:
            recording.seek(0)
            raw=recording.read(MAX_AUDIO_BYTES+1)
            if not isinstance(raw,bytes):raise ValueError('Invalid audio buffer')
            if len(raw)>MAX_AUDIO_BYTES:error='Recording exceeds 512 KiB. Highlights were not changed.'
    except Exception:
        error='The recording could not be read. Highlights were not changed; use the typed command.'
    token=hashlib.sha256((file_id+':'+str(size)+':').encode()+raw).hexdigest()
    seen=saved.setdefault('processed_recordings',[])
    if token in seen:return None
    saved['processed_recordings']=[*seen,token][-8:]
    return dict(raw=raw if not error else None,error=error)
