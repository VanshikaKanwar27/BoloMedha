import json
from pathlib import Path
from score_pilot import reference_check
stage=Path(__file__).parent;cases=json.loads((stage/'frozen_cases.json').read_text());rows=[]
for c in cases:
    good={'final_answer':c['reference_answer'],'concept':'','steps':[]}
    if c['id']=='B04':good['final_answer']+='\n| T | TT | Tt |\n| t | Tt | tt |'
    right=reference_check(c,good);bad=reference_check(c,dict(final_answer='No usable result.',concept='',steps=[]))
    rows.append({'id':c['id'],'fixed_reference':right,'empty_answer':bad})
    assert right.get('matched') is not False,(c['id'],right)
    assert bad.get('matched') is not True,(c['id'],bad)
result={'fixture_checks':len(rows),'automatically_supported_reference_formats':sum(r['fixed_reference']['checked'] for r in rows),'rows':rows,'not_model_evaluation':True}
extra=[]
for key,text,expected in [
    ('M02','The solutions to x^2-5x+6=0 are x=2 and x=3.',True),
    ('M02','The solutions to x^2-5x+6=0 are x=2 and x=4.',False),
    ('P03','The kinetic energy of the 2 kg body at 5 m/s is 25 Joules.',True),
    ('P03','The kinetic energy of the 2 kg body at 5 m/s is 50 Joules.',False),
    ('P03','The kinetic energy is 25 kg*m^2/s^2.',True),
    ('P03','The kinetic energy is 50 kg*m^2/s^2.',False),
    ('B05','The probability is 3/4 or 0.75.',True),
    ('B05','The probability is 1/2 or 0.50.',False),
]:
    c=next(c for c in cases if c['id']==key);check=reference_check(c,dict(final_answer=text,concept='',steps=[]))
    assert check.get('matched') is expected,(key,text,check)
    extra.append(dict(id=key,text=text,expected=expected,result=check))
result['parser_regressions']=extra
conflicting=reference_check(next(c for c in cases if c['id']=='B05'),dict(final_answer='The probability is 3/4 or 0.50.',concept='',steps=[]))
assert not conflicting['checked'],'Conflicting numerical representations must remain unassessed.'
result['conflicting_fraction_abstention']=conflicting
(stage/'scorer_selfcheck.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items() if k!='rows'},indent=2))
