"""Session-local command controls feeding the existing anatomy multiselect."""
import os
import time
from .anatomy_commands import parse_command, speech_phrases
from .anatomy_speech import LocalSpeechRecognizer, readiness, MAX_AUDIO_BYTES


def controls(spec,selection_key,surface):
    """Run before constructing the selection widget so state updates are legal."""
    state=surface.session_state
    if selection_key not in state:state[selection_key]=list(spec.data['highlights'])
    scope='anatomy_command_state'
    saved=state.get(scope)
    if not isinstance(saved,dict) or saved.get('scope')!=selection_key:
        saved={'scope':selection_key,'epoch':0}
        state[scope]=saved
    def apply(text,source):
        result=parse_command(text,spec,state.get(selection_key,spec.data['highlights']))
        if result.valid:state[selection_key]=list(result.labels)
        saved['status']=dict(valid=result.valid,message=result.message,source=source)
        state[scope]=saved
    with surface.expander('Voice and typed anatomy commands'):
        surface.caption('Commands affect only this diagram. Try “Highlight the mitral valve”, “Remove the aorta highlight”, or “Clear highlights”.')
        text=surface.text_input('Typed anatomy command',key=selection_key+'_command',max_chars=256)
        if surface.button('Apply anatomy command',key=selection_key+'_apply') is True:
            apply(text,'typed')
        if surface.button('Clear highlights',key=selection_key+'_clear') is True:
            apply('Clear highlights','clear')
        from app_security import local_host
        local=local_host(surface.get_option('server.address')) and os.getenv('ROBOVAANI_ALLOW_NONLOCAL')!='1'
        ready,message=readiness()
        ready=ready and local
        if not local:message='Microphone capture is available only in the loopback-only local application. Typed commands remain available.'
        surface.info(message)
        surface.caption('Record up to 15 seconds (512 KiB), mono 16-bit WAV at 16 kHz. Longer recordings are rejected, not automatically stopped. Audio is processed in memory on this computer, never sent to an external speech service or saved by RoboVaani. The browser/Streamlit may retain it temporarily until discarded or the session closes.')
        audio_key=selection_key+'_audio_'+str(saved['epoch'])
        recording=surface.audio_input('Record an anatomy command',sample_rate=16000,key=audio_key,disabled=not ready)
        if surface.button('Transcribe and apply',key=selection_key+'_transcribe',disabled=not ready or recording is None) is True and ready and recording is not None:
            try:
                if getattr(recording,'size',MAX_AUDIO_BYTES+1)>MAX_AUDIO_BYTES:
                    saved['status']=dict(valid=False,message='Recording exceeds 512 KiB. Highlights were not changed.',source='voice')
                    saved.pop('transcript',None)
                else:
                    recording.seek(0)
                    raw=recording.read(MAX_AUDIO_BYTES+1)
                    started=time.perf_counter()
                    with surface.spinner('Transcribing locally; your student answer is unchanged…'):
                        recognized=LocalSpeechRecognizer().transcribe(raw,phrases=speech_phrases(spec))
                    saved['transcription_ms']=round((time.perf_counter()-started)*1000,1)
                    saved['transcript']=recognized.transcript
                    saved['confidence']=recognized.confidence
                    if recognized.status=='ok':apply(recognized.transcript,'voice')
                    else:saved['status']=dict(valid=False,message=recognized.message,source='voice')
            except Exception:
                saved.pop('transcript',None)
                saved['status']=dict(valid=False,message='The recording could not be processed. Highlights were not changed.',source='voice')
            # Rotate the widget to release the recording without keeping bytes
            # in our state or replaying a command on an unrelated rerun.
            saved['epoch']+=1
            state[scope]=saved
            surface.rerun()
        if surface.button('Discard recording and transcript',key=selection_key+'_discard') is True:
            saved={'scope':selection_key,'epoch':saved['epoch']+1}
            state[scope]=saved
            surface.rerun()
        transcript=saved.get('transcript')
        if transcript:
            surface.caption('Recognized transcript')
            surface.text(transcript)
            if saved.get('confidence') is not None:surface.caption(f"Minimum word confidence: {saved['confidence']:.2f} (an uncalibrated recognizer score).")
            if saved.get('transcription_ms') is not None:surface.caption(f"Local transcription: {saved['transcription_ms']:.0f} ms.")
        status=saved.get('status')
        if status:
            (surface.success if status['valid'] else surface.warning)('Anatomy command status: '+status['message'])
    return state.get(selection_key,list(spec.data['highlights']))
