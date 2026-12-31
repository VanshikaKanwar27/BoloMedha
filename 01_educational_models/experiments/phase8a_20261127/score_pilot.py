"""Fixed narrow result oracles. No LLM judge; no educator/full-reasoning score."""
from pathlib import Path
from collections import Counter
from math import gcd,isclose
from functools import reduce
from io import StringIO
import ast,json,re,sqlite3,time,importlib.util,hashlib
stage=Path(__file__).parent
def load(name,file):
    spec=importlib.util.spec_from_file_location(name,file);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
fixed_math=load('fixed_oracle_math',stage/'baseline_src/math_support.py')
fixed_sql=load('fixed_oracle_sql',stage/'baseline_src/sql_verification.py')
def plain(text):
    t=text.translate(str.maketrans('₀₁₂₃₄₅₆₇₈₉−²³','0123456789-23'))
    t=re.sub(r'\\(?:text|mathrm|mathbf|boxed)\{([^{}]*)\}',r'\1',t)
    t=re.sub(r'\\frac\{([^{}]*)\}\{([^{}]*)\}',r'(\1)/(\2)',t)
    t=re.sub(r'_\{(\d+)\}|_(\d+)',lambda m:m[1] or m[2],t)
    for a,b in [(r'\left',''),(r'\right',''),(r'\leq','<='),(r'\le','<='),(r'\geq','>='),(r'\ge','>='),(r'\in','in'),(r'\Omega','ohm'),(r'\rightarrow','->'),(r'\cdot',' '),(r'\,',' '),(r'\;',' '),(r'\%','%'),('$','')]:t=t.replace(a,b)
    return t
N=r'[-+]?(?:\d+(?:\.\d*)?|\.\d+)'
ENERGY_UNIT=r'(?:J\b|joules?\b|kg\s*\*?\s*m\s*\^?\s*2\s*/\s*s\s*\^?\s*2\b)'
def scalar(text):
    t=plain(text).rsplit('=',1)[-1].strip().rstrip('. ')
    if re.fullmatch(r'\(?'+N+r'\)?\s*/\s*\(?'+N+r'\)?',t):
        a,b=map(float,re.findall(N,t));return a/b if b else None
    # Repeated equivalent forms (3/4 or 0.75) represent one result, not three
    # unrelated integers. Normalize finite numeric fractions symmetrically.
    def fraction(m):
        a,b=map(float,re.findall(N,m[0]));return str(a/b) if b else 'undefined'
    t=re.sub(r'(?<![\w.])\(?'+N+r'\)?\s*/\s*\(?'+N+r'\)?(?![\w.])',fraction,t)
    t=re.sub(r'(?:s|m)\s*\^?\s*2\b','unit',t)
    values=[float(v) for v in re.findall(r'(?<![\w.])'+N+r'(?![\w.])',t)]
    values=list(dict.fromkeys(values));return values[0] if len(values)==1 else None
def equation(text):
    t=plain(text).replace('→','->');species=r'(?:[1-9]\d*)?\s*(?:[A-Z][a-z]?\d*)+'
    matches=re.findall(species+r'(?:\s*\+\s*'+species+r')*\s*->\s*'+species+r'(?:\s*\+\s*'+species+r')*',t)
    if len(matches)!=1:return None
    sides=[];atoms=[];coeff=[]
    for side in matches[0].split('->'):
        terms=[];counts=Counter()
        for term in side.split('+'):
            m=re.fullmatch(r'\s*([1-9]\d*)?\s*((?:[A-Z][a-z]?\d*)+)\s*',term)
            if not m:return None
            c=int(m[1] or 1);coeff.append(c);terms.append((m[2],c))
            for symbol,n in re.findall(r'([A-Z][a-z]?)(\d*)',m[2]):counts[symbol]+=c*int(n or 1)
        sides.append(tuple(sorted(terms)));atoms.append(counts)
    return tuple(sides),atoms[0]==atoms[1],reduce(gcd,coeff)
def sql_result(query,identifier,variant):
    db=sqlite3.connect(':memory:');db.enable_load_extension(False)
    if identifier=='S04':
        db.execute('CREATE TABLE employees(department TEXT,salary REAL)')
        rows=[('A',40000),('A',60000),('A',70000),('A',90000),('B',90000),('B',90000),('B',90000),('C',10000),('C',20000),('C',30000),('C',None)]
        if variant:rows += [('D',80000)]*5+[('B',10000)]
        db.executemany('INSERT INTO employees VALUES (?,?)',rows)
        reference='SELECT department,AVG(salary) FROM employees GROUP BY department HAVING COUNT(*)>3 ORDER BY AVG(salary) DESC'
    else:
        db.executescript('CREATE TABLE departments(id INTEGER,name TEXT); CREATE TABLE employees(id INTEGER,dept_id INTEGER,salary REAL);')
        db.executemany('INSERT INTO departments VALUES (?,?)',[(1,'A'),(2,'B'),(3,'C'),(4,'D')])
        rows=[(1,1,50000),(2,1,70000),(3,1,10000),(4,2,50000),(5,2,50000),(6,3,90000),(7,4,70000),(8,4,90000),(9,999,999999)]
        if variant:rows += [(10,3,80000),(11,2,30000),(12,1,None)]
        db.executemany('INSERT INTO employees VALUES (?,?,?)',rows)
        reference='SELECT d.name,AVG(e.salary) FROM employees e JOIN departments d ON e.dept_id=d.id WHERE e.salary>=30000 GROUP BY d.id,d.name HAVING COUNT(*)>=2 AND AVG(e.salary)>50000 ORDER BY AVG(e.salary) DESC'
    expected=db.execute(reference).fetchall();db.execute('PRAGMA query_only=ON')
    def authorizer(action,arg1,arg2,*_):
        if action==sqlite3.SQLITE_SELECT:return sqlite3.SQLITE_OK
        if action==sqlite3.SQLITE_READ and arg1 in ('employees','departments'):return sqlite3.SQLITE_OK
        if action==sqlite3.SQLITE_FUNCTION and (arg2 or arg1 or '').casefold() in ('avg','count'):return sqlite3.SQLITE_OK
        return sqlite3.SQLITE_DENY
    db.set_authorizer(authorizer);deadline=time.monotonic()+.25;db.set_progress_handler(lambda:int(time.monotonic()>deadline),100)
    try:return db.execute(query).fetchmany(100)==expected
    finally:db.close()
def reference_check(case,answer):
    key=case['id'];final=answer.get('final_answer','');t=plain(final);combined=plain('\n'.join([answer.get('concept',''),*answer.get('steps',[]),final]))
    result=dict(checked=False,matched=None,scope='Fixed final-result/claim screen only; full reasoning and semantic correctness are NOT VERIFIED.',educator_approved=False)
    def done(value,scope=None):return dict(result,checked=True,matched=bool(value),**({'scope':scope} if scope else {}))
    scalars={'M01':102,'M04':9,'P01':3,'P02':3,'P03':25,'C01':.2,'B05':.75}
    if key in scalars:
        actual=scalar(final)
        if key=='P03':
            quantities=re.findall('('+N+r')\s*'+ENERGY_UNIT,t,re.I)
            actual=float(quantities[0]) if len(quantities)==1 else None
        if key=='B05' and re.search(r'75\s*(?:%|percent)',t,re.I):actual=.75
        if actual is None:return dict(result,reason='No unambiguous scalar could be read.')
        units={'P01':r'm\s*/\s*s\s*(?:\^?\s*2)','P02':r'\bA\b|ampere','P03':ENERGY_UNIT,'C01':r'mol\s*/\s*L|mol\s*L\s*\^?-1'}
        okay=isclose(actual,scalars[key],rel_tol=1e-5,abs_tol=1e-8)
        if key in units:okay=okay and bool(re.search(units[key],t,re.I if key=='P03' else 0))
        return done(okay,'One identifiable final scalar and required unit spelling; no whole-solution proof.')
    if key=='M02':
        # Bind results to x rather than counting coefficients in a repeated input equation.
        nums=[float(v) for v in re.findall(r'\bx\s*=\s*('+N+r')(?![\w.])',t)]
        if not nums:return dict(result,reason='No explicit x=value root assignments could be read.')
        return done(set(nums)=={2,3},'Explicit final x=value root assignments; repeated input coefficients are ignored.')
    if key=='M03':
        spans=re.findall(r'\$+([^$]+)\$+',final) or [final]
        for span in reversed(spans):
            try:
                expression=fixed_math.polynomial_expression(span.rsplit('=',1)[-1]);expected=fixed_math.polynomial_expression('20*x**3-2')
                import sympy as sp
                return done(sp.expand(expression-expected)==0,'Final polynomial expression equivalence using a frozen safe parser and independent expected derivative.')
            except (ValueError,SyntaxError,TypeError,ZeroDivisionError):pass
        return result
    if key=='M05':return done(bool(re.search(r'2\s*<=\s*x\s*<=\s*3|\[\s*2\s*,\s*3\s*\]',t)),'Inclusive interval notation presence; proof remains ungraded.')
    if key=='M06':
        points=[tuple(map(float,p)) for p in re.findall(r'\(\s*('+N+r')\s*,\s*('+N+r')\s*\)',t)]
        return done(set(points)=={(-1,1),(3,9)},'Two explicitly parsed final coordinate pairs.') if points else result
    if key=='P04':
        patterns=[r'2(?:\.0)?\s*(?:ohm|Ω)',r'6(?:\.0)?\s*A\b',r'2(?:\.0)?\s*A\b',r'4(?:\.0)?\s*A\b']
        return done(all(re.search(p,t,re.I) for p in patterns),'Requested quantity/unit occurrence screen; branch identity and complete explanation require review.')
    if key=='P05':return done(bool(re.search(r'10(?:\.0)?\s*m\s*/\s*s\b',t)) and bool(re.search(r'100(?:\.0)?\s*J\b',t)),'Final speed/energy value-unit occurrence screen.')
    if key=='P06':return done(bool(re.search(r'(?<![-\d])\+?2(?:\.0)?\s*m\s*/\s*s\b',t)) and bool(re.search(r'12(?:\.0)?\s*J\b',t)),'Signed final-velocity and energy-loss value/unit occurrence screen.')
    if key in ('C02','C03'):
        parsed=equation(final);expected=equation(case['reference_answer'])
        return done(parsed==expected,'Fixed species/coefficient match plus independent neutral-formula atom accounting and smallest integer coefficients.') if parsed else result
    if key=='C04':return done(bool(re.search(r'O2',t)) and bool(re.search(r'3(?:\.0)?\s*mol',t)) and bool(re.search(r'1(?:\.0)?\s*mol',t)),'Limiting-species and quantity occurrence screen only; semantic binding requires review.')
    if key in ('C05','C06'):return dict(result,reason='Source-checked qualitative reference retained for review; no independent full semantic grader.')
    if key=='B01':return done(bool(re.search(r'\banaphase\b',t,re.I)) and not re.search(r'\banaphase\s+II\b',t,re.I),'Phase term screen; explanatory reasoning not scored.')
    if key=='B02':return done(bool(re.search(r'\b(?:[mrt]?RNA|ribonucleic acid)\b',t,re.I)) and not re.search(r'transcription\s+produces?\s+protein',combined,re.I),'RNA product term and one explicit contradiction screen; not full factual entailment.')
    if key=='B03':return done(bool(re.search(r'replication[^.;\n]{0,130}\bDNA\b',t,re.I)) and bool(re.search(r'transcription[^.;\n]{0,130}\b(?:[mrt]?RNA)\b',t,re.I)),'Process/product term binding screen; biochemical mechanism ungraded.')
    if key=='B04':
        ratios=bool(re.search(r'1\s*:\s*2\s*:\s*1',t)) and bool(re.search(r'3\s*:\s*1',t))
        probability=bool(re.search(r'25\s*(?:%|percent)|0\.25|1\s*/\s*4',t,re.I))
        square=[g for line in combined.splitlines() if '|' in line for g in re.findall(r'\b(?:TT|Tt|tt)\b',line)]
        if not square:return dict(result,reason='Punnett grid not independently parseable; ratios/probability alone do not establish a correct square.')
        return done(ratios and probability and Counter(square)==Counter(['TT','Tt','Tt','tt']),'Ratios/probability and four Markdown Punnett cells, under specified dominance assumptions.')
    if key=='B06':
        values=[float(n) for n in re.findall('('+N+r')\s*%',t)]
        return done(values==[40,40,10,10],'Ordered final percentage screen only; genotype-class binding requires review.') if values else result
    if key=='S01':
        claims=re.findall(r'(?:length|len\([^\n]*?\))[^\n.]{0,180}?(?:is|=)\s*(\d+)\b',t,re.I)
        return done(all(int(c)==2 for c in claims),'Explicit dictionary-length result against a fixed two-key literal.') if claims else (done(scalar(t)==2) if scalar(t) is not None else result)
    if key in ('S02','S03'):
        arrays=[]
        for literal in re.findall(r'\[[0-9,\s.+-]{1,140}\]',final):
            try:arrays.append(ast.literal_eval(literal))
            except (ValueError,SyntaxError):pass
        initial=[5,2,8,1,3] if key=='S02' else [64,25,12,22,11];a=initial[:];passes=[]
        for i in range(len(a)-1):
            if key=='S02':
                for j in range(len(a)-1-i):
                    if a[j]>a[j+1]:a[j],a[j+1]=a[j+1],a[j]
            else:
                j=min(range(i,len(a)),key=a.__getitem__);a[i],a[j]=a[j],a[i]
            passes.append(a[:])
        if not arrays:return result
        return done(any(arrays[i:i+4]==passes for i in range(max(0,len(arrays)-3))),'All four actual execution states in order; includes unchanged passes.')
    if key in ('S04','S05'):
        query=fixed_sql.extract_query(final)
        if not query:return dict(result,reason='No single complete final SELECT query could be recovered.')
        if len(query)>8192 or not re.match(r'^SELECT\b',query,re.I):return result
        try:return done(all(sql_result(query,key,v) for v in (0,1)),'Read-only SQLite result equivalence on two fixed fixtures only; not proof for every database/dialect.')
        except (sqlite3.Error,ValueError) as exc:return dict(done(False),error=str(exc))
    if key=='S06':return done(bool(re.search(r'(?:recursion\s*stack|active|gr[ae]y)',t,re.I)) and bool(re.search(r'O\s*\(\s*V\s*\+\s*E\s*\)',t)),'Required algorithm invariant/complexity term screen; proof and implementation need review.')
    return result
def score_arm(arm):
    rows=[]
    for path in sorted((stage/arm).glob('*.json')):
        if path.name=='metadata.json':continue
        r=json.loads(path.read_text(encoding='utf-8'));a=r.get('answer',{});case=r['case']
        row=dict(id=case['id'],subject=case['subject'],difficulty=case['difficulty'],seconds=r['seconds'],error=r.get('error'),status=a.get('status'),verification=a.get('verification',{}),reference=reference_check(case,a) if a else dict(checked=False,matched=None),calls=len(r['calls']),quality_repair=a.get('quality_repair'),final_answer=a.get('final_answer'),uncertainty=a.get('uncertainty'),reasoning_quality='NOT EDUCATOR SCORED')
        rows.append(row)
    def stats(group):
        assessed=[r for r in group if r['reference'].get('checked')]
        return dict(n=len(group),errors=sum(bool(r['error']) for r in group),reference_screens_assessed=len(assessed),reference_screens_matched=sum(r['reference'].get('matched') is True for r in group),not_assessed=len(group)-len(assessed),uncertain=sum(r['status']=='uncertain' for r in group),verification_limited=sum(r['verification'].get('status')=='passed_limited' for r in group),verification_failed=sum(r['verification'].get('status')=='failed' for r in group),verification_not_checked=sum(r['verification'].get('status')=='not_checked' for r in group),ollama_calls=sum(r['calls'] for r in group),mean_seconds=sum(r['seconds'] for r in group)/len(group) if group else None)
    return dict(rows=rows,overall=stats(rows),by_subject={subject:stats([r for r in rows if r['subject']==subject]) for subject in sorted({r['subject'] for r in rows})},qualification='Counts are narrow fixed-reference/result screens, not full answer accuracy or human reasoning scores.')
if __name__=='__main__':
    result={arm:score_arm(arm) for arm in ('baseline','after') if (stage/arm).exists()}
    (stage/'scores.json').write_text(json.dumps(result,indent=2));print(json.dumps({arm:r['overall'] for arm,r in result.items()},indent=2))
