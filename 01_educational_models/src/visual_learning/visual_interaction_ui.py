"""Shared session-local controls; commands never call Qwen or classifiers."""
import hashlib,os,time
from .interaction_types import MAX_SELECTION
from .visual_commands import parse_visual_command


def controls(context,root_key,surface,initial=()):
    from app_security import public_demo_enabled
    public_demo = public_demo_enabled()
    state=surface.session_state;store='visual_interaction_state'
    saved=state.get(store)
    if not isinstance(saved,dict) or saved.get('root')!=root_key:
        saved=dict(root=root_key,selections={},zoom={},explained={},epoch=0)
        state[store]=saved
    saved.setdefault('vocabulary',{})
    views=dict(context.views)
    view_key='visual_active_'+root_key
    if state.get(view_key) not in views:state[view_key]=next(iter(views))
    with surface.expander('Visual controls' if public_demo else 'Voice and typed visual commands',expanded=True):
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
                if result.action in ('next_frame','previous_frame','first_frame'):
                    saved['frame_action']=result.action
                if result.action in ('view','detail','labels'):
                    saved['navigation']=dict(action=result.action,target=result.targets[0],source=source,transcript=text)
                state[widget]=list(result.selected);saved['selections'][scope]=list(result.selected)
                if result.action=='zoom':saved['zoom'][scope]=list(result.targets)
                if result.action=='explain':saved['explained'][scope]=list(result.targets)
                if result.action=='reset':
                    saved['zoom'].pop(scope,None);saved['explained'].pop(scope,None);saved['reset_zoom']=True
            saved['status']=dict(valid=result.valid,message=result.message,source=source,scope=scope)
        examples=[e.name for e in entries[:2]]
        if examples:surface.caption('Examples: â€œHighlight '+examples[0]+'â€, â€œExplain '+examples[-1]+'â€, â€œClear highlightsâ€.')
        text=surface.text_input('Typed visual command',key='visual_command_'+root_key,max_chars=256)
        if surface.button('Apply visual command',key='visual_apply_'+root_key) is True:apply(text,'typed')
        if surface.button('Clear highlights',key='visual_clear_'+root_key) is True:apply('Clear highlights','clear')
        from .recorded_commands import take_recording
        from .visual_speech import VisualSpeechRecognizer, readiness, vocabulary_report
        from .visual_commands import visual_speech_phrases
        ready,message=readiness()
        if not ready:surface.warning(message)
        phrases=visual_speech_phrases(context,active)
        with surface.expander('Voice details'):
            if surface.button('Check speech vocabulary',key='visual_vocabulary_'+root_key,disabled=not ready) is True and ready:
                try:saved['vocabulary'][scope]=vocabulary_report(phrases)
                except Exception:surface.warning('Could not check speech vocabulary. Typed commands remain available.')
            report=saved['vocabulary'].get(scope)
            if report:
                missing=[w for w in report['missing_words'] if not w.isdigit()]
                if missing:surface.warning('Some names may not be recognized. Try a typed command.')
                if not report.get('unknown_token_supported'):
                    ready=False;surface.warning('This speech model cannot safely reject unknown words. Use typed commands.')
                if missing:surface.caption('Unavailable words: '+', '.join(missing[:12])+'.')
            surface.caption('English voice recognition. Recordings up to 15 seconds and 512 KiB are sent to the app server for in-memory processing and are not saved by this feature.')
        if ready:surface.caption('Record a command, then stop to apply it.')
        recording=surface.audio_input('Record a visual command',sample_rate=16000,key='visual_audio_'+root_key+'_'+str(saved['epoch']),disabled=not ready)
        submission=take_recording(recording,saved) if ready and recording is not None else None
        if submission is not None:
            saved.pop('transcript',None);saved.pop('confidence',None)
            try:
                if submission['error']:
                    saved['status']=dict(valid=False,message=submission['error'],source='voice',scope=scope)
                else:
                    raw=submission['raw'];started=time.perf_counter()
                    with surface.spinner('Processing voice commandâ€¦'):
                        recognized=VisualSpeechRecognizer().transcribe(raw,phrases=phrases)
                    saved.update(transcript=recognized.transcript,confidence=recognized.confidence,transcription_ms=round(1000*(time.perf_counter()-started),1),transcript_scope=scope)
                    if recognized.status not in ('invalid_audio','silence','unavailable','error'):
                        try:saved['vocabulary'][scope]=vocabulary_report(phrases)
                        except Exception:pass  # Recognition already performed its mandatory grammar checks.
                    if recognized.status=='ok':apply(recognized.transcript,'voice')
                    else:saved['status']=dict(valid=False,message=recognized.message,source='voice',scope=scope)
            except Exception:saved['status']=dict(valid=False,message='Voice recognition failed. Highlights were not changed; use the typed command.',source='voice',scope=scope)
            saved['epoch']+=1;state[store]=saved;surface.rerun()
        if surface.button('Discard recording and transcript',key='visual_discard_'+root_key) is True:
            for field in ('transcript','confidence','transcription_ms','status'):saved.pop(field,None)
            saved['epoch']+=1;surface.rerun()
        if saved.get('transcript') and saved.get('transcript_scope')==scope:
            surface.caption('Recognized transcript');surface.text(saved['transcript'])
        status=saved.get('status',{})
        if status.get('scope')==scope:
            (surface.success if status['valid'] else surface.warning)(('Applied: ' if status['valid'] else '')+status['message'])
        selected=surface.multiselect('Highlights',list(lookup),format_func=lambda i:lookup[i].name,max_selections=MAX_SELECTION,key=widget)
        saved['selections'][scope]=list(selected)
        saved['last_selected']=list(selected)
        with surface.expander('Available visual elements'):
            surface.write(', '.join(e.name for e in entries))
        details=[i for i in dict.fromkeys([*selected,*saved['explained'].get(scope,[])]) if i in lookup]
        if details:
            with surface.expander('About highlighted elements'):
                for i in details:surface.write(lookup[i].name+': '+lookup[i].description)
    all_selected=[]
    for view in views:
        all_selected.extend(saved['selections'].get(context.key+':'+view,[]))
    reset=saved.pop('reset_zoom',False)
    return dict(selected=tuple(dict.fromkeys(all_selected)),zoom=tuple(saved['zoom'].get(scope,[])),active=active,reset_zoom=reset,navigation=saved.pop('navigation',None),frame_action=saved.pop('frame_action',None))
