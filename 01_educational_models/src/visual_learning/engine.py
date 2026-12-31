"""Request detection and conservative selection, without language-model calls."""
from dataclasses import dataclass
from functools import lru_cache
import re
from .specs import VisualSpec, VisualError

VISUAL_REVISION='mentor-learning-specialists-v3'
REQUEST=re.compile(r'\b(?:graph|graphs|plot|plots|diagram|diagrams|chart|charts|flowchart|flowcharts|visuali[sz]e|visualisation|visualization|draw|sketch)\b',re.I)


# Only direct commands qualify for the organic reaction shorthand.
REACTION_VISUAL_COMMAND = re.compile(
    r"^\s*(?:(?:can|could|would) you\s+)?(?:please\s+)?"
    r"(?:(?:show|draw|visuali[sz]e|illustrate|display|sketch)\s+(?:me\s+)?|"
    r"(?:(?:a|the)\s+)?(?:diagram|sketch)\s+of\s+)",
    re.I,
)


@dataclass(frozen=True)
class VisualResult:
    status: str
    requested: bool
    spec: VisualSpec | None = None
    reason: str = ''


def select_family(question):
    q=question.lower()
    candidates=[]
    from .ray_optics import family as optical_family
    if optical_family(question):candidates.append('ray_optics')
    if re.search(r'\b(?:bubble|selection|insertion|merge|quick)\s*sort\b|\b(?:binary|linear)\s*search\b',q): candidates.append('algorithm')
    if re.search(r'\b[A-Za-z]{2}\s*[×xX*]\s*[A-Za-z]{2}\b',question) and re.search(r'punnett|monohybrid|allele|heterozyg|homozyg|genotyp|phenotyp|offspring|cross',q): candidates.append('punnett')
    if (re.search(r'\bDNA\b',question,re.I) and (re.search(r'transcription',q) and re.search(r'translation|replication',q)
            or all(re.search(r'\b'+w+r'\b',question,re.I) for w in ('RNA','protein')))): candidates.append('information_flow')
    if re.search(r'\bresistors?\b|\bresistances?\b',q) and re.search(r'\bseries\b|\bparallel\b',q): candidates.append('circuit')
    elif re.search(r"ohm.?s law|\bI[ -]V\b|\bV[ -]I\b|current (?:versus|vs|against) voltage|voltage (?:versus|vs|against) current",question,re.I): candidates.append('ohm')
    if re.search(r'(?:distance|velocity)(?:[ –-]| versus | vs\.? )time',q): candidates.append('motion')
    if re.search(r'\bphotosynthesis\b',q): candidates.append('photosynthesis')
    if re.search(r'free[ -]body|force diagram',q) and re.search(r'box|block|object',q): candidates.append('free_body')
    from .anatomy import detect
    if detect(question) and (REQUEST.search(question) or re.search(r'\b(show|illustrate|illustration|image|label|highlight)\b', q)):
        candidates.append('anatomy')
    from .organic import mentioned
    if (re.search(r'electronegativ|periodic trend|reaction[ -]energy|energy (?:profile|diagram)|stoichiometr|mole ratios?|balanced.*equation|chemical equation|molecular structure|structural formula|functional group|\bSMILES\b',q,re.I)
            or mentioned(question) or re.search(r'->|→|⇌|<=>',question) and re.search(r'balanc\w*|reaction|equation|coefficients?|\((?:g|s|l|aq)\)',question,re.I)):
        candidates.append('chemistry')
    # A labelled explicit function is useful even when no graph was requested.
    if re.search(r'\b(?:y|[fg]\(x\))\s*=|\bdifferentiate\b|\bderivative of|\b(?:plot|graph)\s+(?:sin|cos|tan|x|\d)',question,re.I): candidates.append('maths')
    if len(candidates)>1: raise VisualError('This question contains multiple visual families. Ask for one supported visual family at a time; no requested diagram is silently omitted.')
    return candidates[0] if candidates else None


def build_visual(question):
    # Immutable results are safe to reuse; spec.data returns a fresh dict.
    if not isinstance(question,str):
        return VisualResult('unsupported',False,reason='Provide a complete question of at most 4,000 characters.')
    from .anatomy import detect
    from .detailed_anatomy import cache_revision
    revision = cache_revision() if detect(question) else ''
    return _build_visual(question, revision)


@lru_cache(maxsize=64)
def _build_visual(question, anatomy_revision=''):
    requested=bool(REQUEST.search(question) or re.search(r'\b(?:show|display|illustrate)\b.*(?:reaction|equation|mole ratio|molecule|structure|functional group)',question,re.I)) if isinstance(question,str) else False
    if not isinstance(question,str) or not question.strip() or len(question)>4000:
        return VisualResult('unsupported',requested,reason='Provide a complete question of at most 4,000 characters.')
    try:
        family=select_family(question)
        if family is None:
            return VisualResult('unsupported' if requested else 'not_needed',requested,
                reason='No validated template supports this requested visual. Try an explicit function, ideal resistor circuit, specified motion/energy data, balanced stoichiometry, monohybrid cross or supported algorithm.')
        # Refuse explicitly incompatible visual requests, even if incidental
        # words elsewhere match a supported educational topic.
        if re.search(r'3D|three.dimensional|pie chart|histogram|box plot|pedigree|double helix|reaction.rate (?:graph|plot)',question,re.I):
            raise VisualError('This requested representation is unsupported; no structure, distribution or 3-D geometry is invented.')
        from .anatomy import build_anatomy
        from .maths import build_math
        from .physics import build_circuit, build_ohm, build_motion
        from .ray_optics import build_ray_optics
        from .biology import build_punnett, build_information_flow
        from .chemistry import build_chemistry
        from .algorithms import build_algorithm
        builder={'anatomy':build_anatomy,'algorithm':build_algorithm,'punnett':build_punnett,'information_flow':build_information_flow,
                 'circuit':build_circuit,'ohm':build_ohm,'motion':build_motion,'chemistry':build_chemistry,'maths':build_math,'ray_optics':build_ray_optics}.get(family)
        if family in ('photosynthesis','free_body'):
            from .teaching_diagrams import build_process_or_force
            spec=build_process_or_force(question)
        else:
            spec = builder(question)
        if spec.kind in ('anatomy', 'organic_reaction','ray_optics') and REACTION_VISUAL_COMMAND.match(question):
            requested = True
        return VisualResult('ready', requested, spec)
    except (VisualError,ValueError,TypeError,OverflowError,ZeroDivisionError) as exc:
        return VisualResult('unsupported',requested,reason=str(exc))
    except Exception:
        # A parser defect must not take down the answer workflow or leak text.
        return VisualResult('error',requested,reason='Visual generation could not validate this input. The original answer is still available.')
