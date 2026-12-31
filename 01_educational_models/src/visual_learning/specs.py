"""Immutable JSON specifications, validated again at the renderer boundary."""
from dataclasses import dataclass
import json
import math


class VisualError(ValueError):
    """Missing, ambiguous, unsupported or invalid visual inputs."""


KINDS = {'function','circuit','ohm','motion','reaction_energy','stoichiometry',
         'linear_search','photosynthesis','free_body','anatomy','periodic_trend','punnett','information_flow','sorting','binary_search','flowchart','chemical_equation','molecule','organic_reaction','ray_optics'}
ALGORITHMS = {'bubble','selection','binary_search'}
SORT_ALGORITHMS = {'bubble','selection','insertion','merge','quick'}


def number(value, low=-1e8, high=1e8):
    if type(value) not in (int,float) or not low <= value <= high or not math.isfinite(value):
        raise VisualError('Expected a finite number within supported bounds.')
    return value


def vector(values, maximum=100):
    if not isinstance(values,list) or not 1 <= len(values) <= maximum:
        raise VisualError(f'Provide 1–{maximum} numeric entries.')
    return [number(v) for v in values]


@dataclass(frozen=True)
class VisualSpec:
    kind: str
    title: str
    caption: str
    payload: str
    assumptions: tuple = ()
    sources: tuple = ()

    @property
    def data(self):
        return json.loads(self.payload)

    def to_json(self):
        return json.dumps(dict(kind=self.kind,title=self.title,caption=self.caption,payload=self.payload,
            assumptions=self.assumptions,sources=self.sources),sort_keys=True,allow_nan=False)

    @classmethod
    def create(cls, kind, title, caption, data, assumptions=(), sources=()):
        try: payload=json.dumps(data,sort_keys=True,allow_nan=False)
        except (ValueError,TypeError) as exc: raise VisualError('Visual data must be finite JSON-compatible values.') from exc
        spec = cls(kind,title,caption,payload,tuple(assumptions),tuple(sources))
        validate_spec(spec)
        return spec

    @classmethod
    def from_json(cls, text):
        if not isinstance(text,str) or len(text)>32000: raise VisualError('Visual specification is too large.')
        try:
            raw = json.loads(text)
            spec = cls(**dict(raw,assumptions=tuple(raw.get('assumptions',())),sources=tuple(raw.get('sources',()))))
        except (ValueError,TypeError,AttributeError) as exc: raise VisualError('Invalid visual specification JSON.') from exc
        validate_spec(spec)
        return spec


def validate_spec(spec):
    if not isinstance(spec,VisualSpec) or spec.kind not in KINDS: raise VisualError('Unsupported visual type.')
    if any(not isinstance(t,str) or len(t)>2000 for t in (spec.title,spec.caption,*spec.assumptions,*spec.sources)):
        raise VisualError('Invalid visual labels.')
    if len(spec.payload)>24000: raise VisualError('Visual data is too large.')
    d = spec.data
    allowed = {
        'function':{'expressions','domain','tangent','derivative'}, 'circuit':{'topology','resistors','voltage'},
        'ohm':{'resistance','max_voltage','current_on_y'}, 'motion':{'times','values','quantity'},
        'reaction_energy':{'reactants','products','transition','unit'}, 'stoichiometry':{'equation'},
        'periodic_trend':{'period'}, 'punnett':{'parents'}, 'information_flow':set(),
        'sorting':{'algorithm','values','descending'}, 'binary_search':{'values','target'},
        'flowchart':{'algorithm','descending'},'chemical_equation':{'equation'},
        'anatomy':{'diagrams','highlights'},'molecule':{'molecules'},'organic_reaction':{'reaction'},
        'linear_search':{'values','target'},'photosynthesis':set(),'free_body':{'direction'},
        'ray_optics':{'family','focal_length','object_distance','object_height','unit','illustrative','category'}}[spec.kind]
    if spec.kind=='anatomy' and isinstance(d,dict) and ('detail' in d or 'labels' in d):allowed=allowed|{'detail','labels'}
    if not isinstance(d,dict) or set(d)!=allowed: raise VisualError('Unexpected or missing visual fields.')
    if spec.kind=='ray_optics':
        from .ray_optics import ray_data
        ray_data(d)
    elif spec.kind=='function':
        from .maths import parse_expression
        import sympy as sp
        if not isinstance(d['expressions'],list) or not 1<=len(d['expressions'])<=2: raise VisualError('Use one or two functions.')
        expressions=[parse_expression(expression) for expression in d['expressions']]
        bounds=vector(d['domain'],2)
        if len(bounds)!=2 or not -10000<=bounds[0]<bounds[1]<=10000: raise VisualError('Invalid graph domain.')
        if d['tangent'] is not None:
            number(d['tangent'],bounds[0],bounds[1])
        if type(d['derivative']) is not bool: raise VisualError('Invalid derivative switch.')
        if any(e.has(sp.sin,sp.cos,sp.tan) for e in expressions):
            if len(expressions)>1 or d['tangent'] is not None or d['derivative'] or bounds[1]-bounds[0]>8*float(sp.pi) or bounds[0]<-100 or bounds[1]>100:
                raise VisualError('Only one bounded basic trig plot without derivative/tangent is supported.')
    elif spec.kind in ('circuit','ohm'):
        from .physics import circuit_values
        if spec.kind=='circuit': circuit_values(d)
        else:
            number(d['resistance'],1e-6,1e8); number(d['max_voltage'],1e-6,1e6)
            if type(d['current_on_y']) is not bool: raise VisualError('Invalid Ohm plot axes.')
    elif spec.kind=='motion':
        t,y=vector(d['times']),vector(d['values'])
        if len(t)!=len(y) or len(t)<2 or any(b<=a for a,b in zip(t,t[1:])) or t[0]<0:
            raise VisualError('Motion times must be nonnegative and strictly increasing.')
        if d['quantity'] not in ('distance','velocity'): raise VisualError('Unknown motion quantity.')
        if d['quantity']=='distance' and (min(y)<0 or any(b<a for a,b in zip(y,y[1:]))):
            raise VisualError('Distance travelled cannot decrease.')
    elif spec.kind=='reaction_energy':
        for k in ('reactants','products','transition'): number(d[k],-1e6,1e6)
        if d['unit']!='kJ/mol' or d['transition']<max(d['reactants'],d['products']):
            raise VisualError('Transition energy must be at least both endpoint energies; use kJ/mol.')
    elif spec.kind in ('stoichiometry','chemical_equation'):
        from .chemistry import parse_equation
        parse_equation(d['equation'])
    elif spec.kind=='anatomy':
        from .anatomy import validate_anatomy
        validate_anatomy(d)
    elif spec.kind=='molecule':
        from .organic import PUBLIC,molecule_facts
        if not isinstance(d['molecules'],list) or not 1<=len(d['molecules'])<=4 or any(not isinstance(k,str) or k not in PUBLIC for k in d['molecules']) or len(set(d['molecules']))!=len(d['molecules']):
            raise VisualError('Use one to four distinct supported molecules.')
        for key in d['molecules']: molecule_facts(key)
    elif spec.kind=='organic_reaction':
        from .organic import reaction_facts
        if not isinstance(d['reaction'],str): raise VisualError('Use a supported reaction identifier.')
        reaction_facts(d['reaction'])
    elif spec.kind=='periodic_trend':
        if type(d['period']) is not int or d['period'] not in (2,3): raise VisualError('Only period 2 or 3 electronegativity is supported.')
    elif spec.kind=='punnett':
        from .biology import cross_data
        cross_data(d['parents'])
    elif spec.kind=='free_body':
        if d['direction'] not in ('left','right'): raise VisualError('Unsupported force direction.')
    elif spec.kind=='photosynthesis':
        pass
    elif spec.kind in ('sorting','binary_search','linear_search'):
        values=vector(d['values'],16)
        if spec.kind=='sorting':
            if d['algorithm'] not in SORT_ALGORITHMS or type(d['descending']) is not bool: raise VisualError('Unsupported sort.')
        else:
            number(d['target'])
            if spec.kind=='binary_search' and values!=sorted(values): raise VisualError('Binary search requires an ascending sorted input; it is not silently sorted.')
    elif spec.kind=='flowchart':
        if d['algorithm'] not in ALGORITHMS or type(d['descending']) is not bool: raise VisualError('Unsupported flowchart.')
    return spec
