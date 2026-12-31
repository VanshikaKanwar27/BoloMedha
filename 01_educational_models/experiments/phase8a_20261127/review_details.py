from pathlib import Path
import json,sys
s=Path(__file__).parent
for key in sys.argv[2:]:
    p=s/sys.argv[1]/(key+'.json')
    if not p.exists():print(key,'not complete');continue
    r=json.loads(p.read_text());a=r.get('answer',{})
    print(json.dumps({'id':key,'question':r['case']['question'],'answer':{k:a.get(k) for k in ['concept','steps','final_answer','uncertainty','status','verification']},'calls':len(r['calls'])},ensure_ascii=False,indent=2))
