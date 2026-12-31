"""Small expression grammar -> constructed SymPy objects, never text eval."""
import ast
import re
import numpy as np
import sympy as sp
from .specs import VisualError, VisualSpec

X = sp.Symbol('x',real=True)
NUM = r'[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?'


def parse_expression(text):
    if not isinstance(text,str) or len(text)>160 or '__' in text: raise VisualError('Unsupported function expression.')
    normalized=text.strip().replace('−','-').replace('^','**')
    normalized=re.sub(r'(?<=\d)(?=x\b|\()', '*', normalized)
    normalized=re.sub(r'(?<=x)(?=\()|(?<=\))(?=\()', '*', normalized)
    try: tree=ast.parse(normalized,mode='eval')
    except SyntaxError as exc: raise VisualError('Invalid function expression.') from exc
    if len(list(ast.walk(tree)))>55: raise VisualError('Expression is too complex.')
    def visit(n):
        if isinstance(n,ast.Constant) and type(n.value) in (int,float):
            if abs(n.value)>10000 or not np.isfinite(n.value): raise VisualError('Expression constant is too large.')
            return sp.Rational(str(n.value))
        if isinstance(n,ast.Name) and n.id in ('x','pi'): return X if n.id=='x' else sp.pi
        if isinstance(n,ast.UnaryOp) and isinstance(n.op,(ast.UAdd,ast.USub)):
            v=visit(n.operand); return v if isinstance(n.op,ast.UAdd) else -v
        if isinstance(n,ast.BinOp):
            a,b=visit(n.left),visit(n.right)
            if isinstance(n.op,ast.Add): return a+b
            if isinstance(n.op,ast.Sub): return a-b
            if isinstance(n.op,ast.Mult): return a*b
            if isinstance(n.op,ast.Div) and not b.free_symbols and b!=0: return a/b
            if isinstance(n.op,ast.Pow) and b in (0,1,2): return a**b
        if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id in ('sin','cos','tan') and len(n.args)==1 and not n.keywords:
            arg=visit(n.args[0])
            if arg.is_polynomial(X) and sp.degree(arg,X)<=1 and abs(float(sp.diff(arg,X)))<=5 and abs(float(arg.subs(X,0)))<=10000:
                return {'sin':sp.sin,'cos':sp.cos,'tan':sp.tan}[n.func.id](arg,evaluate=False)
        raise VisualError('Only bounded linear/quadratic expressions and sin/cos/tan of a linear argument are supported.')
    expr=visit(tree.body)
    if expr.has(sp.zoo,sp.nan,sp.oo,-sp.oo) or sp.count_ops(expr)>30: raise VisualError('Invalid expression domain.')
    trig=expr.atoms(sp.sin,sp.cos,sp.tan)
    if trig:
        # Only a pure basic trig function, avoiding unvalidated combinations.
        if len(trig)!=1 or expr not in trig: raise VisualError('Use one basic trigonometric function at a time.')
    elif not expr.is_polynomial(X) or sp.degree(expr,X)>2:
        raise VisualError('Polynomial degree must be at most two.')
    elif any(abs(float(c))>1e8 for c in sp.Poly(expr,X).all_coeffs()):
        raise VisualError('Polynomial coefficients are outside plotting bounds.')
    return expr


def sample_expression(expr, xs):
    """Vector evaluator for constructed symbolic nodes, without lambdify/eval."""
    if expr==X: return xs
    if not expr.free_symbols: return np.full_like(xs,float(expr),dtype=float)
    args=[sample_expression(a,xs) for a in expr.args]
    if expr.func==sp.Add: return np.sum(args,axis=0)
    if expr.func==sp.Mul: return np.prod(args,axis=0)
    if expr.func==sp.Pow: return args[0]**args[1]
    if expr.func in (sp.sin,sp.cos,sp.tan):
        y={sp.sin:np.sin,sp.cos:np.cos,sp.tan:np.tan}[expr.func](args[0])
        if expr.func==sp.tan:
            cosine=np.cos(args[0]); y[np.abs(cosine)<.035]=np.nan
            # Break lines crossing poles even if no sample lands near a pole.
            crossings=np.flatnonzero(cosine[:-1]*cosine[1:]<0)
            y[crossings]=np.nan; y[crossings+1]=np.nan
        return y
    raise VisualError('Unsupported symbolic sampling operation.')


def function_data(spec):
    d=spec.data; exprs=[parse_expression(e) for e in d['expressions']]
    xs=np.linspace(*d['domain'],401)
    curves=[(str(e),sample_expression(e,xs)) for e in exprs]
    roots=[]; intersections=[]; vertices=[]
    for index,e in enumerate(exprs):
        if e.is_polynomial(X) and sp.degree(e,X)==2:
            a,b,_=sp.Poly(e,X).all_coeffs();h=-b/(2*a);k=e.subs(X,h)
            if d['domain'][0]<=float(h)<=d['domain'][1]: vertices.append((index,float(h),float(k)))
        if e.is_polynomial(X) and e!=0:
            for root in sp.solve(e,X):
                if root.is_real and d['domain'][0]<=float(root)<=d['domain'][1]: roots.append((index,float(root),0.0))
    if len(exprs)==2:
        diff=sp.expand(exprs[0]-exprs[1])
        if diff!=0:
            for root in sp.solve(diff,X):
                if root.is_real and d['domain'][0]<=float(root)<=d['domain'][1]: intersections.append((float(root),float(exprs[0].subs(X,root))))
    tangent=None
    if d['tangent'] is not None:
        x0=d['tangent']; y0=float(exprs[0].subs(X,x0)); slope=float(sp.diff(exprs[0],X).subs(X,x0))
        if not np.isfinite(y0+slope): raise VisualError('The requested tangent is undefined.')
        tangent=dict(x=x0,y=y0,slope=slope,values=y0+slope*(xs-x0))
    if d['derivative']:
        derivative=sp.diff(exprs[0],X)
        curves.append(('derivative: '+str(derivative),sample_expression(derivative,xs)))
    y_intercepts=[]
    if d['domain'][0]<=0<=d['domain'][1]:
        for i,expression in enumerate(exprs):
            value=expression.subs(X,0)
            if value.is_real and value.is_finite and abs(float(value))<=1e8:y_intercepts.append((i,0.0,float(value)))
    return dict(x=xs,curves=curves,roots=roots,vertices=vertices,intersections=intersections,tangent=tangent,y_intercepts=y_intercepts,
                trig=any(e.has(sp.sin,sp.cos,sp.tan) for e in exprs))


def _extract(question):
    starts=[m.end() for m in re.finditer(r'\b(?:y|[fg]\(x\))\s*=\s*',question,re.I)]
    if not starts:
        m=re.search(r'\b(?:plot|graph|differentiate|derivative of)\s+(?:the function\s+)?',question,re.I)
        if m: starts=[m.end()]
    expressions=[]
    token=re.compile(r'\s*(?:sin\b|cos\b|tan\b|pi\b|x\b|(?:\d+(?:\.\d+)?|\.\d+)(?:[eE][-+]?\d+)?|[+*/^()\-])')
    for start in starts:
        end=start
        while True:
            m=token.match(question,end)
            if not m: break
            end=m.end()
        expression=question[start:end].strip()
        tail=question[end:].lstrip()
        if not expression or tail.startswith(('__','[','.','=')) and not re.match(r'^\.(?:\s|$)',tail):
            raise VisualError('Use explicit safe function notation such as y=x^2-4.')
        if tail and tail[0] not in ';,.?!\n' and not re.match(r'(?:and|from|at|with|for|over|on|then|show|mark)\b',tail,re.I):
            raise VisualError('Unsupported trailing expression syntax; separate the expression from instructions.')
        parse_expression(expression); expressions.append(expression)
    if not expressions: raise VisualError('Supply a function such as y=2*x+1 or y=sin(x).')
    if len(expressions)>2: raise VisualError('At most two functions can be shown together.')
    return expressions


def build_math(question):
    question=question.replace('²','^2').replace('−','-').replace('π','pi')
    expressions=_extract(question)
    exprs=[parse_expression(e) for e in expressions]
    trig=any(e.has(sp.sin,sp.cos,sp.tan) for e in exprs)
    if re.search(r'vertex|vertices',question,re.I) and any(not e.is_polynomial(X) or sp.degree(e,X)!=2 for e in exprs):
        raise VisualError('A quadratic vertex requires a quadratic function; no vertex is invented for another curve.')
    if re.search(r'intersect',question,re.I) and len(exprs)!=2:
        raise VisualError('Supply two explicit functions for intersection markers.')
    if len(exprs)==2 and re.search(r'tangent',question,re.I) and not re.search(r'tangent.{0,20}first (?:function|curve)',question,re.I):
        raise VisualError('Specify the first function for the tangent, or request each curve separately.')
    if trig and (len(exprs)>1 or re.search(r'roots?|intersect|tangent|derivative',question,re.I)):
        raise VisualError('Basic trig plots are supported; trig roots, intersections and tangents are not yet supported.')
    domain=[-2*float(sp.pi),2*float(sp.pi)] if trig else [-5.,5.]
    m=re.search(r'from\s+(?:x\s*=\s*)?('+NUM+r')\s+to\s+(?:x\s*=\s*)?('+NUM+r')',question,re.I)
    if not m: m=re.search(r'x\s*(?:in|∈)\s*\[\s*('+NUM+r')\s*,\s*('+NUM+r')\s*\]',question,re.I)
    if not m and re.search(r'\bdomain\b|\bx\s*(?:in|∈)\s*\[|\bfrom\b.*\bto\b',question,re.I):
        raise VisualError('The specified graph bounds were not understood. Use from -2 to 3 or x in [-2,3]; no substitute bounds were assumed.')
    if m: domain=[float(m[1]),float(m[2])]
    if trig and (domain[1]-domain[0]>8*float(sp.pi) or domain[0]<-100 or domain[1]>100):
        raise VisualError('Basic trig windows are limited to width 8*pi and x between -100 and 100 radians.')
    tangent=None
    if re.search(r'tangent',question,re.I):
        m=re.search(r'at\s+x\s*=\s*('+NUM+r')',question,re.I)
        if not m: raise VisualError('A tangent requires an explicit point, e.g. at x=1.')
        tangent=float(m[1])
    if not trig and not re.search(r'\bfrom\b|\bx\s*(?:in|∈)\s*\[',question,re.I):
        markers=[]
        for e in exprs:
            if re.search(r'roots?',question,re.I) and e!=0: markers.extend(float(r) for r in sp.solve(e,X) if r.is_real)
            if re.search(r'vertex|vertices',question,re.I) and sp.degree(e,X)==2:
                a,b,_=sp.Poly(e,X).all_coeffs();markers.append(float(-b/(2*a)))
        if len(exprs)==2 and re.search(r'intersect',question,re.I) and sp.expand(exprs[0]-exprs[1])!=0:
            markers.extend(float(r) for r in sp.solve(exprs[0]-exprs[1],X) if r.is_real)
        if tangent is not None: markers.append(tangent)
        if markers: domain=[max(-10000,min(domain[0],min(markers)-1)),min(10000,max(domain[1],max(markers)+1))]
    caption=('The basic trigonometric curve is sampled in the displayed window; tangent poles are masked. Trig root/intersection markers are not supported.' if trig
             else 'Curves, real roots and intersections inside the displayed window are computed from the supplied expressions.')
    if any(e==0 for e in exprs): caption+=' The zero function has every x as a root; infinitely many markers are not drawn.'
    if len(exprs)==2 and sp.expand(exprs[0]-exprs[1])==0: caption+=' These curves coincide: every point is an intersection.'
    return VisualSpec.create('function','Function graph',caption,
        dict(expressions=expressions,domain=domain,tangent=tangent,derivative=bool(re.search(r'derivative|differentiat',question,re.I))),
        assumptions=('x is real; trigonometric arguments are in radians. Default windows are illustrative, not given measurements.',
                     'Only roots/markers in the displayed window are shown. Tangent asymptotes are masked.' if trig else 'Polynomials are limited to degree two.'))
