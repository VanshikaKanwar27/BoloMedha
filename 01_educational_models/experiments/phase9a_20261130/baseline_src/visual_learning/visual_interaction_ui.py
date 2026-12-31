"""Shared session-local controls; commands never call Qwen or classifiers."""
import hashlib,os,time
from .interaction_types import MAX_SELECTION
from .visual_commands import parse_visual_command,visual_speech_phrases
from .visual_speech import VisualSpeechRecognizer,readiness,vocabulary_report,MAX_AUDIO_BYTES


def controls(context,root_key,surface,initial=()):
    state=surface.session_state;store='visual_interaction_state'
    saved=state.get(store)
    if not isinstance(saved,dict) or saved.get('root')!=root_key:
        saved=dict(root=root_key,selections={},zoom={},explained={},epoch=0)
        state[store]=saved
    saved.setdefault('vocabulary',{})
    views=dict(context.views)
    view_key='visual_active_'+root_key
    if state.get(view_key) not in views:state[view_key]=next(iter(views))
    with surface.expander('Voice and typed visual commands'):
        active=surface.selectbox('Active visual',list(views),format_func=views.get,key=view_key)
        entries=context.available(active);lookup={e.id:e for e in entries}
        scope=context.key+':'+active
        if saved.get('last_scope')!=scope:
            saved['epoch']+=1
            for field in ('transcript','confidence','transcription_ms','status'):saved.pop(field,None)
            state['visual_command_'+root_key]=''
            saved['last_scope']=scope
        widget='visual_selected_'+hashlib.sha256((root_key+scope).encode()).hexdigest()[:20]
        if scope not in saved['selections']:
            seed=saved['last_selected'] if context.visual_type=='anatomy' and 'last_selected' in saved else initial
            saved['selections'][scope]=[i for i in seed if i in lookup]
        if widget not in state:state[widget]=list(saved['selections'][scope])
        def apply(text,source):
            result=parse_visual_command(text,context,active,state.get(widget,()))
            if result.valid:
                if result.action in ('view','detail','labels'):
                    saved['navigation']=dict(action=result.action,target=result.targets[0],source=source,transcript=text)
                state[widget]=list(result.selected);saved['selections'][scope]=list(result.selected)
                if result.action=='zoom':saved['zoom'][scope]=list(result.targets)
                if result.action=='explain':saved['explained'][scope]=list(result.targets)
                if result.action=='reset':
                    saved['zoom'].pop(scope,None);saved['explained'].pop(scope,None);saved['reset_zoom']=True
            saved['status']=dict(valid=result.valid,message=result.message,source=source,scope=scope)
        surface.caption('Commands affect only the active visual and current frame. Other panels retain their own highlights. Contrasting outlines and halos identify selected renderer elements; they are not image segmentation.')
        examples=[e.name for e in entries[:2]]
        if examples:surface.caption('Examples: “Highlight '+examples[0]+'”, “Explain '+examples[-1]+'”, “Clear highlights”.')
        text=surface.text_input('Typed visual command',key='visual_command_'+root_key,max_chars=256)
        if surface.button('Apply visual command',key='visual_apply_'+root_key) is True:apply(text,'typed')
        if surface.button('Clear highlights',key='visual_clear_'+root_key) is True:apply('Clear highlights','clear')
        from app_security import local_host
        local=local_host(surface.get_option('server.address')) and os.getenv('ROBOVAANI_ALLOW_NONLOCAL')!='1'
        ready,message=readiness();ready=ready and local
        surface.info(message if local else 'Microphone capture is available only in the loopback-only local application. Typed commands remain available.')
        phrases=visual_speech_phrases(context,active)
        if surface.button('Check speech vocabulary',key='visual_vocabulary_'+root_key,disabled=not ready) is True and ready:
            try:
                saved['vocabulary'][scope]=vocabulary_report(phrases)
            except Exception:
                surface.warning('Local speech vocabulary could not be inspected. Typed commands remain available.')
        report=saved['vocabulary'].get(scope)
        if report:
            missing=[w for w in report['missing_words'] if not w.isdigit()]
            if missing:surface.caption('Some speech vocabulary is unavailable: '+', '.join(missing[:12])+'. Use another available name or the typed command. No missing words are substituted.')
            if not report.get('unknown_token_supported'):ready=False;surface.warning('The local speech model cannot reject unknown words; use typed controls.')
        elif ready:surface.caption('Speech vocabulary is checked when you submit a recording, or choose Check speech vocabulary. Opening a visual does not load the speech model.')
        surface.caption('Record up to 15 seconds and 512 KiB: mono 16-bit PCM WAV at 16 kHz. Longer audio is rejected, not automatically stopped. Audio stays in memory on this computer; no external speech service or permanent recording is used. The browser/Streamlit may retain audio temporarily.')
        recording=surface.audio_input('Record a visual command',sample_rate=16000,key='visual_audio_'+root_key+'_'+str(saved['epoch']),disabled=not ready)
        if surface.button('Transcribe and apply',key='visual_transcribe_'+root_key,disabled=not ready or recording is None) is True and ready and recording is not None:
            saved.pop('transcript',None);saved.pop('confidence',None)
            try:
                if getattr(recording,'size',MAX_AUDIO_BYTES+1)>MAX_AUDIO_BYTES:
                    saved['status']=dict(valid=False,message='Recording exceeds 512 KiB. Highlights were not changed.',source='voice',scope=scope)
                else:
                    recording.seek(0);raw=recording.read(MAX_AUDIO_BYTES+1);started=time.perf_counter()
                    with surface.spinner('Transcribing locally; your student answer is unchanged…'):
                        recognized=VisualSpeechRecognizer().transcribe(raw,phrases=phrases)
                    saved.update(transcript=recognized.transcript,confidence=recognized.confidence,transcription_ms=round(1000*(time.perf_counter()-started),1),transcript_scope=scope)
                    if recognized.status not in ('invalid_audio','silence','unavailable','error'):
                        try:saved['vocabulary'][scope]=vocabulary_report(phrases)
                        except Exception:pass  # Recognition already performed its mandatory grammar checks.
                    if recognized.status=='ok':apply(recognized.transcript,'voice')
                    else:saved['status']=dict(valid=False,message=recognized.message,source='voice',scope=scope)
            except Exception:saved['status']=dict(valid=False,message='Local recognition failed. Highlights were not changed; use the typed command.',source='voice',scope=scope)
            saved['epoch']+=1;state[store]=saved;surface.rerun()
        if surface.button('Discard recording and transcript',key='visual_discard_'+root_key) is True:
            for field in ('transcript','confidence','transcription_ms','status'):saved.pop(field,None)
            saved['epoch']+=1;surface.rerun()
        if saved.get('transcript') and saved.get('transcript_scope')==scope:
            surface.caption('Recognized transcript');surface.text(saved['transcript'])
            if saved.get('confidence') is not None:surface.caption(f"Minimum word confidence: {saved['confidence']:.2f} (an uncalibrated recognizer score).")
            surface.caption(f"Local transcription: {saved['transcription_ms']:.0f} ms.")
        status=saved.get('status',{})
        if status.get('scope')==scope:
            (surface.success if status['valid'] else surface.warning)('Visual command status: '+status['message'])
            surface.caption('Last command source: '+status['source']+'.')
        selected=surface.multiselect('Highlight visual elements (up to 8)',list(lookup),format_func=lambda i:lookup[i].name,max_selections=MAX_SELECTION,key=widget)
        saved['selections'][scope]=list(selected)
        saved['last_selected']=list(selected)
        with surface.expander('Available visual elements'):
            surface.write(', '.join(e.name for e in entries))
        for i in dict.fromkeys([*selected,*saved['explained'].get(scope,[])]):
            if i in lookup:surface.write(lookup[i].name+': '+lookup[i].description)
    all_selected=[]
    for view in views:
        all_selected.extend(saved['selections'].get(context.key+':'+view,[]))
    reset=saved.pop('reset_zoom',False)
    return dict(selected=tuple(dict.fromkeys(all_selected)),zoom=tuple(saved['zoom'].get(scope,[])),active=active,reset_zoom=reset,navigation=saved.pop('navigation',None))
