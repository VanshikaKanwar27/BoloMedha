"""Exact command matching against the active visual; no fuzzy substitution."""
import re
from .interaction_types import MAX_SELECTION,MAX_COMMAND_CHARS,VisualCommand,normalize


def parse_visual_command(text,context,view,current=()):
    entries=context.available(view);lookup={e.id:e for e in entries}
    initial=tuple(dict.fromkeys(current)) if isinstance(current,(list,tuple)) and all(isinstance(i,str) for i in current) else ()
    def reject(message):return VisualCommand(False,initial,message=message)
    if not isinstance(current,(list,tuple)) or any(not isinstance(i,str) for i in current) or any(i not in lookup for i in initial) or len(initial)>MAX_SELECTION:
        return reject('The current selection is unavailable. Choose an available visual again.')
    if not isinstance(text,str) or not text.strip() or len(text)>MAX_COMMAND_CHARS:
        return reject('Enter a short visual command of at most 256 characters.')
    if re.search(r'[\x00-\x1f<>;{}]',text):return reject('Only visual interaction commands are supported.')
    from multilingual.commands import canonical_command
    translated = canonical_command(text)
    if translated is not None:
        text = translated
    value=normalize(text).rstrip('.!?').strip()
    value=re.sub(r'^(?:(?:can|could) you )?(?:please )?','',value)
    value=re.sub(r' please$','',value)
    if context.visual_type in ('binary_search','linear_search','sorting'):
        if value in ('next step','show next step','previous step','show previous step','go back a step','first step'):
            action='next_frame' if 'next' in value else 'first_frame' if value=='first step' else 'previous_frame'
            return VisualCommand(True,initial,action,(),message='Search or sorting frame changed.')
    # Only registered view/detail destinations are actionable; no text eval.
    nav_text=re.sub(r'^(?:show|select|switch to|open) (?:the )?','',value)
    nav=[n for n in context.navigation if n.action!='suggest' and (nav_text in n.aliases or value in n.aliases)]
    if nav:
        if len({(n.action,n.target) for n in nav})!=1:return reject('Ambiguous atlas navigation; use the displayed view or detail name.')
        n=nav[0]
        if not n.available:return reject(n.name+' is unavailable: a licensed asset and reliable structure mapping are required. The current view is unchanged.')
        return VisualCommand(True,initial,n.action,(n.target,),n.name+' selected. The student answer is unchanged.')
    if re.fullmatch(r'(?:clear|remove) (?:all )?(?:the )?highlights?|(?:unhighlight|deselect) all',value):
        return VisualCommand(True,(),action='clear',message='Highlights cleared.')
    if value in ('reset visual','reset the visual','reset diagram','reset the diagram'):
        return VisualCommand(True,(),action='reset',message='Visual highlights and zoom reset.')
    match=re.fullmatch(r'(highlight|show|circle|select|add|remove|unselect|deselect|unhighlight|explain|zoom into|zoom in on) (.+)',value)
    if not match:return reject('Use Highlight, Show, Circle, Select, Remove, Explain, Zoom into, Clear highlights, or Reset visual.')
    action='remove' if match[1] in ('remove','unselect','deselect','unhighlight') else 'explain' if match[1]=='explain' else 'zoom' if match[1].startswith('zoom') else 'highlight'
    remaining=re.sub(r' highlights?$','',match[2]).strip()
    by_alias={}
    for e in entries:
        for alias in set((normalize(e.name),*e.aliases)):
            by_alias.setdefault(alias,[]).append(e)
    aliases=sorted(by_alias,key=len,reverse=True);requested=[]
    while remaining:
        remaining=re.sub(r'^(?:the|me the|me) ','',remaining)
        alias=next((a for a in aliases if remaining==a or any(remaining.startswith(a+s) for s in (' and ', ',',' & '))),None)
        if alias is None:
            destinations=[n for n in context.navigation if n.action=='suggest' and remaining in n.aliases]
            if destinations:return reject('Not visible at this view/detail. Available in: '+', '.join(sorted({n.target+' view' for n in destinations}))+'. Switch to a supported view; nothing was highlighted.')
            return reject('No exact supported element matches this command in the active visual. Nothing was changed.')
        matches=by_alias[alias]
        if len(matches)!=1:return reject('Ambiguous element: '+', '.join(e.name for e in matches)+'. Use its full displayed name. Nothing was changed.')
        e=matches[0]
        if action not in e.operations:return reject('This element does not support '+action+'. Nothing was changed.')
        requested.append(e.id);remaining=remaining[len(alias):].strip()
        if not remaining:break
        remaining=re.sub(r'^(?:and\s+|,\s*(?:and\s+)?|&\s*)','',remaining).strip()
        if not remaining:return reject('Name an element after each separator. Nothing was changed.')
        if len(requested)>MAX_SELECTION:return reject('Select at most eight elements. Nothing was changed.')
    targets=tuple(dict.fromkeys(requested))
    selected=tuple(i for i in initial if i not in targets) if action=='remove' else initial if action in ('explain','zoom') else tuple(dict.fromkeys((*initial,*targets)))
    if len(selected)>MAX_SELECTION or len(targets)>MAX_SELECTION:return reject('Select at most eight elements. Nothing was changed.')
    verb={'highlight':'Highlighted','remove':'Removed','explain':'Explanation','zoom':'Zoomed to'}[action]
    return VisualCommand(True,selected,action,targets,verb+': '+', '.join(lookup[i].name for i in targets)+'.')


def visual_speech_phrases(context,view):
    aliases={}
    for e in context.available(view):
        for alias in set((normalize(e.name),*e.aliases)):aliases.setdefault(alias,set()).add(e.id)
    phrases={'[unk]','clear highlights','clear the highlights','clear all highlights','remove all highlights','reset visual','reset the visual'}
    if context.visual_type in ('binary_search','linear_search','sorting'):
        phrases.update(('next step','show next step','previous step','show previous step','first step'))
    for n in context.navigation:
        for alias in n.aliases:
            if n.action=='suggest':phrases.update(('highlight the '+alias,'show the '+alias))
            elif n.action=='labels':phrases.add(alias)
            else:phrases.update(('show the '+alias,'show '+alias,'select '+alias,'switch to '+alias))
    for alias,ids in aliases.items():
        if len(ids)!=1:continue
        phrases.update((alias+' and','and '+alias,'and the '+alias))
        for verb in ('highlight','show','circle','select','add','remove','unselect','deselect','unhighlight','explain','zoom into'):
            phrases.update((verb+' '+alias,verb+' the '+alias))
        phrases.update(('remove '+alias+' highlight','remove the '+alias+' highlight'))
    if len(phrases)>4096:raise ValueError('Too many speech phrases; use a smaller active visual.')
    return tuple(sorted(phrases))
