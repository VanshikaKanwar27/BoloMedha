"""Worked algebra/calculus for the existing bounded graph grammar."""
import re
import sympy as sp
from .maths import X,parse_expression,function_data
from question_tasks import task


def graph_solution(spec,question):
    q=question.lower();data=function_data(spec)
    if data['trig']: return None
    tasks=[];outputs={};steps=[]
    facts=dict(roots=data['roots'],vertices=data['vertices'],intersections=data['intersections'],tangent=None)
    def add(key,label,value):
        tasks.append(task(key,label,r'\w|[-\d(]'));outputs[key]=value
    for i,text in enumerate(spec.data['expressions']):
        e=parse_expression(text);label='f' if i==0 else 'g'
        steps.append(f'The supplied function is ${label}(x)={sp.latex(e)}$.')
        if re.search(r'roots?',q):
            if e==0: return None
            factor=sp.factor(e)
            if factor!=e: steps.append(f'Factor and set to zero: ${sp.latex(e)}={sp.latex(factor)}=0$. Each zero factor gives a root.')
            elif sp.degree(e,X)==2:
                a,b,c=sp.Poly(e,X).all_coeffs();disc=sp.expand(b*b-4*a*c)
                steps.append(f'Use $x=(-b\\pm\\sqrt{{b^2-4ac}})/(2a)$ with $a={sp.latex(a)}, b={sp.latex(b)}, c={sp.latex(c)}$; the discriminant is $({sp.latex(b)})^2-4({sp.latex(a)})({sp.latex(c)})={sp.latex(disc)}$.')
            else: steps.append(f'Solve ${sp.latex(e)}=0$ for $x$.')
            roots=[float(r) for r in sp.solve(e,X) if r.is_real]
            key='real_roots' if len(spec.data['expressions'])==1 else f'real_roots_{i+1}'
            add(key,f'Real roots of {label}',', '.join(f'{r:.8g}' for r in roots) if roots else 'No real roots in the displayed window.')
            steps.append('The real roots are '+outputs[key]+'. Markers outside the supplied plotting bounds are not drawn.')
        if re.search(r'vertex|vertices',q):
            if sp.degree(e,X)!=2: return None
            a,b,_=sp.Poly(e,X).all_coeffs();h=-b/(2*a);k=e.subs(X,h)
            c=sp.Poly(e,X).all_coeffs()[2]
            steps.append(f'Vertex: $h=-b/(2a)=-({sp.latex(b)})/(2({sp.latex(a)}))={sp.latex(h)}$; substitute $k={label}({sp.latex(h)})=({sp.latex(a)})({sp.latex(h)})^2+({sp.latex(b)})({sp.latex(h)})+({sp.latex(c)})={sp.latex(k)}$.')
            add('vertex' if len(spec.data['expressions'])==1 else f'vertex_{i+1}',f'Vertex of {label}',f'({float(h):.8g}, {float(k):.8g})')
    if re.search(r'intersect',q):
        if len(spec.data['expressions'])!=2: return None
        f,g=[parse_expression(e) for e in spec.data['expressions']]
        steps.append(f'At an intersection, $f(x)=g(x)$, so solve ${sp.latex(sp.expand(f-g))}=0$ and substitute each real solution into either function.')
        points=[(float(r),float(f.subs(X,r))) for r in sp.solve(f-g,X) if r.is_real] if f!=g else []
        add('intersections','Real intersections (markers follow plotting bounds)','; '.join(f'({x:.8g}, {y:.8g})' for x,y in points) if f!=g else 'The curves coincide: every point is an intersection.')
        if f!=g and not points: outputs['intersections']='No real intersections in the displayed window.'
    if data['tangent']:
        t=data['tangent'];e=parse_expression(spec.data['expressions'][0]);derivative=sp.diff(e,X)
        line=sp.expand(sp.Rational(str(t['y']))+sp.Rational(str(t['slope']))*(X-sp.Rational(str(t['x']))))
        facts['tangent']=dict(x=t['x'],y=t['y'],slope=t['slope'],expression=str(line))
        steps += [f"Differentiate the first function: $f'(x)={sp.latex(derivative)}$.",
                  f"Substitute $x_0={t['x']:g}$: $y_0=f({t['x']:g})={t['y']:.8g}$ and $m=f'({t['x']:g})={t['slope']:.8g}$.",
                  f"Point-slope equation: $y-y_0=m(x-x_0)$, so $y-({t['y']:.8g})={t['slope']:.8g}(x-({t['x']:g}))$; hence $y={sp.latex(line)}$."]
        add('tangent_point','Tangent point',f"({t['x']:.8g}, {t['y']:.8g})")
        add('tangent_equation','Tangent equation',f'$y={sp.latex(line)}$')
    if not tasks: return None
    candidate=dict(concept='Use algebra to locate graph features and the derivative to find a tangent slope.',steps=steps,outputs=outputs,final_answer='Results:',status='ok',uncertainty='Coordinates use the supplied functions. Only markers inside the stated plotting window are drawn.')
    return tuple(tasks),candidate,facts
