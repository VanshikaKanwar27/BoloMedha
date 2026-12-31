"""Closed, immutable visual targets. No language model supplies geometry."""
from dataclasses import dataclass
import hashlib,json,re,unicodedata

MAX_SELECTION=8
MAX_COMMAND_CHARS=256
INTERACTION_REVISION='universal-visual-interaction-20261125-v1'


def normalize(text):
    return re.sub(r'\s+',' ',unicodedata.normalize('NFKC',text).casefold().replace('’',"'").replace('-',' ')).strip()


@dataclass(frozen=True)
class VisualElement:
    id:str
    name:str
    aliases:tuple
    subject:str
    visual_type:str
    visual_id:str
    targets:tuple
    description:str=''
    operations:tuple=('highlight','remove','explain','zoom')


@dataclass(frozen=True)
class VisualInteractionContext:
    key:str
    visual_type:str
    frame:int
    views:tuple
    elements:tuple
    reason:str=''

    def available(self,view):
        if view not in dict(self.views):raise ValueError('Choose an available active visual.')
        return tuple(e for e in self.elements if e.visual_id==view)


@dataclass(frozen=True)
class VisualCommand:
    valid:bool
    selected:tuple
    action:str=''
    targets:tuple=()
    message:str=''


def context_key(spec,frame=0,revision=''):
    return hashlib.sha256((spec.to_json()+str(frame)+INTERACTION_REVISION+revision).encode()).hexdigest()
