"""Bounded detection of obvious output loops and unfinished presentation."""
from collections import Counter
import re


def content_issues(answer):
    issues=[]
    fields=[answer.get('concept',''),*answer.get('steps',[]),answer.get('final_answer',''),
            *answer.get('outputs',{}).values()]
    normalized_steps=[' '.join(re.findall(r'\w+',s.casefold())) for s in answer.get('steps',[])
                      if len(re.findall(r'\w+',s))>=8]
    repeated_step=any(n>=3 for n in Counter(normalized_steps).values())
    repeated_run=False
    for field in fields:
        text=re.sub(r'```[\s\S]*?```','',field)
        words=re.findall(r'\w+',text.casefold())[:6000]
        # Adjacent repeated phrases are distinct from repeated legitimate
        # quantities, four Punnett cells, sorting frames or fenced source code.
        for width in range(8,25):
            if repeated_run: break
            for i in range(max(0,len(words)-3*width+1)):
                if words[i:i+width]==words[i+width:i+2*width]==words[i+2*width:i+3*width]:
                    repeated_run=True;break
    if repeated_step or repeated_run:
        issues.append(dict(code='repetitive_answer',message='The draft repeats the same substantive passage without progress. Return one concise complete explanation and preserve the requested results.'))
    if any(field.count('```')%2 for field in fields):
        issues.append(dict(code='unfinished_code_block',message='The answer contains an unfinished code block. Supply complete code with balanced Markdown fences.'))
    final=answer.get('final_answer','').strip()
    if re.search(r'(?:\b(?:therefore|the answer is)|[=+,:])\s*$',final,re.I):
        issues.append(dict(code='unfinished_final',message='The final answer ends before supplying a complete result.'))
    return issues


def uncertain_draft(message, query=None):
    final=message
    if query: final+='\n\nUnverified SQL retained from the generated draft:\n\n```sql\n'+query+'\n```'
    return dict(concept='A complete reliable explanation was not obtained.',
        steps=['The generated draft did not pass the listed checks. Request clarification or educator review.'],
        final_answer=final,status='uncertain',uncertainty=message)
