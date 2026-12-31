"""Bounded mechanics result checks with explicit physical applicability gates."""
import math,re
from numerical_verification import NUMBER

def physics_reference(question):
    q=question.casefold();unsupported=re.search(r'rotat|roll|spring|pulley|air resistance|external work|relativ|rocket',q)
    if unsupported:return None
    if (re.search(r'frictionless|without friction|smooth',q) and re.search(r'(?:starts?|released|initially)\s+(?:from\s+|at\s+)?rest',q)
            and re.search(r'\bbottom\b',q) and not re.search(r'colli|applied force|work done',q)):
        heights=re.findall(r'(?:\bvertical(?:ly)?\s+(?:by\s+)?|\bheight\s*(?:of|=)?\s*)('+NUMBER+r')\s*m\b(?!\s*/)',question,re.I)
        gravity=re.findall(r'\bg\s*=\s*('+NUMBER+r')\s*m\s*/\s*s\s*(?:\^\s*2|²)',question,re.I)
        masses=re.findall(r'('+NUMBER+r')\s*kg\b',question,re.I)
        if len(heights)!=1 or len(gravity)!=1 or len(masses)>1:return None
        h,g=float(heights[0]),float(gravity[0])
        if not (0<=h<=1e6 and 0<g<=1e4):return None
        outputs={}
        if re.search(r'speed|velocity',q):outputs['final_speed']={'value':math.sqrt(2*g*h),'unit':'m/s','label':r'(?:(?:final|bottom)\s+)?(?:speed|velocity)|\bv\b'}
        if re.search(r'kinetic energy|\bKE\b',question,re.I):
            if not masses or not 0<float(masses[0])<=1e9:return None
            outputs['kinetic_energy']={'value':float(masses[0])*g*h,'unit':'J','label':r'kinetic energy|\bKE\b|\bK\b'}
        if outputs:return dict(kind='translational gravitational energy from rest',outputs=outputs,assumptions='One translating body from rest; frictionless path; supplied positive g and vertical drop; no additional work or rotation.',relations='m*g*h = m*v^2/2; v=sqrt(2*g*h); K=m*g*h')
    if (re.search(r'one[ -]dimension|\b1d\b',q) and re.search(r'stick\w*\s+together|perfectly inelastic',q)
            and re.search(r'neglect\w*\s+(?:the\s+)?external impulse|no external impulse|isolated system',q)):
        pairs=re.findall(r'('+NUMBER+r')\s*kg\b[^.;]{0,90}?('+NUMBER+r')\s*m\s*/\s*s\b(?!\s*(?:\^|²))',question,re.I)
        if len(pairs)!=2 or len(re.findall(r'('+NUMBER+r')\s*kg\b',question,re.I))!=2:return None
        (m1,u1),(m2,u2)=[tuple(map(float,p)) for p in pairs]
        if not all(math.isfinite(v) and abs(v)<1e9 for v in (m1,u1,m2,u2)) or min(m1,m2)<=0:return None
        v=(m1*u1+m2*u2)/(m1+m2);loss=(m1*u1*u1+m2*u2*u2-(m1+m2)*v*v)/2;outputs={}
        if re.search(r'\b(?:final|common|combined)\s+speed\b|(?:find|calculate|determine)\s+(?:the\s+)?speed\b',q):
            outputs['final_speed']={'value':abs(v),'unit':'m/s','label':r'(?:(?:final|common|combined)\s+)?speed'}
        if re.search(r'\b(?:final|common|combined)\s+(?:signed\s+)?velocity\b|(?:find|calculate|determine)\s+(?:the\s+)?velocity\b',q):
            outputs['final_velocity']={'value':v,'unit':'m/s','label':r'(?:final\s+(?:signed\s+)?)?velocity|\bv_?f\b'}
        if re.search(r'energy\s+(?:is\s+)?lost|energy loss|loss\s+(?:of|in)\s+(?:kinetic\s+)?energy',q):outputs['kinetic_energy_lost']={'value':max(0,loss),'unit':'J','label':r'(?:kinetic\s+)?energy\s+(?:is\s+)?lost|energy loss|loss\s+(?:of|in)\s+(?:kinetic\s+)?energy|delta\s*K|ΔK'}
        if outputs:return dict(kind='two-body perfectly inelastic one-dimensional collision',outputs=outputs,assumptions='Explicit one-dimensional velocities, two positive masses, bodies stick, negligible external impulse. Momentum is conserved; kinetic energy generally is not.',relations='v=(m1*u1+m2*u2)/(m1+m2); kinetic energy lost=(m1*u1^2+m2*u2^2-(m1+m2)*v^2)/2')
    return None

def check_physics_results(question,answer,tasks=()):
    reference=physics_reference(question)
    coverage='Only final labelled values and SI units for the explicitly gated mechanics model; no full derivation or general dimensional proof.'
    if reference is None:return dict(checked=False,issues=[],coverage=coverage)
    from answer_verification import plain
    text=plain(answer['final_answer']);issues=[];checks=[]
    for key,expected in reference['outputs'].items():
        unit=r'(?:m\s*/\s*s\b(?!\s*\^)|m\s*s\s*\^\s*-1)' if expected['unit']=='m/s' else r'(?:J\b|joules?\b)'
        quantity=re.compile(r'('+NUMBER+r')\s*'+unit,re.I)
        values=[]
        for label in re.finditer(expected['label'],text,re.I):
            if re.search(r'\binitial\s*$',text[max(0,label.start()-12):label.start()],re.I):continue
            m=quantity.search(text[label.end():label.end()+140])
            if m:values.append(float(m[1]))
        for task in tasks:
            if re.search(expected['label'],task['request'],re.I) and task['id'] in answer.get('outputs',{}):
                found=quantity.findall(plain(answer['outputs'][task['id']]))
                if len(found)==1:values.append(float(found[0]))
        valid=bool(values) and all(math.isclose(v,expected['value'],rel_tol=1e-4,abs_tol=1e-7) for v in values)
        checks.append(dict(result=key,expected=expected,observed=values,valid=valid))
        if not valid:issues.append(dict(code='physics_result',message=f"For the explicitly stated {reference['kind']}, give {key.replace('_',' ')} = {expected['value']:.8g} {expected['unit']}. Use {reference['relations']} and retain signs and units."))
    return dict(checked=bool(checks),valid=not issues,checks=checks,issues=issues,coverage=coverage,assumptions=reference['assumptions'])
