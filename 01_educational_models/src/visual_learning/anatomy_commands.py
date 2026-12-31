"""Bounded anatomy-only commands; no model calls, fuzzy guesses or side effects."""
from dataclasses import dataclass
import re
import unicodedata
from .anatomy import parts_for, validate_anatomy
from .interaction_types import normalize as _shared_normalize

MAX_SELECTION = 8
MAX_COMMAND_CHARS = 256

# Aliases name existing regions; they never add structures to a diagram.
ALIASES = {
 'Mitral valve': ('mitral','bicuspid valve','left atrioventricular valve','valve'),
 'Tricuspid valve': ('tricuspid','right atrioventricular valve','valve'),
 'Aortic valve': ('aortic semilunar valve','valve'),
 'Pulmonary valve': ('pulmonary semilunar valve','valve'),
 'Pulmonary artery': ('pulmonary arteries',),
 'Superior vena cava': ('svc','superior caval vein','vena cava'),
 'Inferior vena cava': ('ivc','inferior caval vein','vena cava'),
 'Right atrium': ('right atrial chamber','atrium'),
 'Left atrium': ('left atrial chamber','atrium'),
 'Right ventricle': ('right ventricular chamber','ventricle'),
 'Left ventricle': ('left ventricular chamber','ventricle'),
 'Interventricular septum': ('ventricular septum',),
 'Brainstem': ('brain stem',),
 'Spinal cord': ('spinal cord',),
 'Pinna': ('auricle',),
 'Ear canal': ('external auditory canal','auditory canal'),
 'Tympanic membrane': ('eardrum','ear drum'),
 'Ossicles': ('auditory ossicles','ear bones'),
 'Auditory tube': ('eustachian tube','pharyngotympanic tube'),
 'Semicircular canals': ('semicircular canal',),
 'Oesophagus': ('esophagus',),
 'Bowman’s capsule': ("bowman's capsule",'bowman capsule'),
 'Cell body (soma)': ('cell body','soma'),
}


def normalize(text):
    return _shared_normalize(text)


def structures(spec):
    validate_anatomy(spec.data)
    entries=[]
    for diagram in spec.data['diagrams']:
        for part in parts_for(diagram):
            label=part['label']
            entries.append(dict(id=part.get('id') or 'schematic:'+diagram+':'+normalize(label),label=label,
                diagram=diagram,aliases=tuple(dict.fromkeys([normalize(label),*(normalize(a) for a in ALIASES.get(label,()))]))))
    return entries


@dataclass(frozen=True)
class CommandResult:
    valid: bool
    labels: tuple
    structure_ids: tuple = ()
    action: str = ''
    message: str = ''


def parse_command(text,spec,current=()):
    """Backward-compatible anatomy facade over the shared exact parser."""
    entries=structures(spec)
    labels=set(e['label'] for e in entries)
    if not isinstance(current,(list,tuple)) or any(not isinstance(label,str) for label in current):
        return CommandResult(False,(),message='The current selection is invalid. Select a supported diagram again.')
    initial=tuple(dict.fromkeys(current))
    if any(label not in labels for label in initial) or len(initial)>MAX_SELECTION:
        return CommandResult(False,initial,message='The current selection is unavailable. Select a supported diagram again.')
    from .interaction_types import VisualElement,VisualInteractionContext,context_key
    from .visual_commands import parse_visual_command
    elements=tuple(VisualElement(e['id'],e['label'],e['aliases'],'Biology','anatomy','legacy',(e['id'],)) for e in entries)
    context=VisualInteractionContext(context_key(spec),'anatomy',0,(('legacy','Anatomical structures'),),elements)
    current_ids=tuple(e['id'] for label in initial for e in entries if e['label']==label)
    result=parse_visual_command(text,context,'legacy',current_ids)
    if not result.valid:return CommandResult(False,initial,message=result.message)
    lookup={e['id']:e['label'] for e in entries}
    selected=tuple(dict.fromkeys(lookup[i] for i in result.selected))
    ids=tuple(e['id'] for e in entries if e['label'] in selected)
    return CommandResult(True,selected,ids,'add' if result.action=='highlight' else result.action,result.message)


def speech_phrases(spec):
    """Build recognition context from all unambiguous active labels, not test questions.

    Boundary phrases supply the bigrams needed for conjunctions without an
    exponential enumeration of multi-structure combinations. The parser still
    checks the entire transcript and enforces its existing selection limit.
    """
    by_alias={}
    for entry in structures(spec):
        for alias in entry['aliases']:by_alias.setdefault(alias,set()).add(entry['id'])
    phrases={'clear highlights','clear the highlights','clear all highlights','remove all highlights','[unk]'}
    for alias,identifiers in by_alias.items():
        if len(identifiers)!=1:continue
        phrases.update((alias+' and','and '+alias,'and the '+alias))
        for verb in ('highlight','show','circle','select','add','remove','unselect','deselect','unhighlight'):
            phrases.update((verb+' '+alias,verb+' the '+alias))
        phrases.update(('remove '+alias+' highlight','remove the '+alias+' highlight'))
    if len(phrases)>4096:raise ValueError('The current diagram has too many speech phrases.')
    return tuple(sorted(phrases))
