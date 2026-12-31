"""Check a numerical solution's structure and explicit math, not its truth."""
import re

from math_rendering import math_segments

STAGES = ('formula', 'substitute', 'calculate', 'interpret')


def prepare_code_blocks(answer, question):
    """Preserve a complete SQL query, including one supplied only in steps."""
    from sql_verification import extract_query, normalize_sql_whitespace,recover_math_query
    if re.search(r'\bsql\b',question,re.I):
        for key in ('final_answer',):
            recovered=recover_math_query(answer[key],question)
            if recovered:
                answer['presentation_normalization']={'kind':'Math text wrappers removed after restricted read-only SQL validation','original_final_answer':answer[key]}
                answer[key]=recovered
        if 'sql_query' in answer.get('outputs',{}):
            original=answer['outputs']['sql_query'];recovered=recover_math_query(original,question)
            if recovered:
                answer['outputs']['sql_query']=recovered
                answer['final_answer']=answer['final_answer'].replace(original,recovered)
        answer['steps']=[recover_math_query(step,question) or step for step in answer['steps']]
        for key in ('final_answer',): answer[key]=normalize_sql_whitespace(answer[key])
        answer['steps']=[normalize_sql_whitespace(step) for step in answer['steps']]
        if 'sql_query' in answer.get('outputs',{}):
            answer['outputs']['sql_query']=normalize_sql_whitespace(answer['outputs']['sql_query'])
    final = answer['final_answer'].strip()
    if re.search(r'\bsql\b', question, re.I) and final.startswith('$') and final.endswith('$'):
        candidate = final.strip('$').strip()
        # Remove only balanced presentation wrappers. Refuse other TeX or SQL
        # strings with braces rather than guessing a query transformation.
        for _ in range(12):
            unwrapped = re.sub(r'\\(?:text|mathrm)\{([^{}]*)\}', r'\1', candidate)
            if unwrapped == candidate:
                break
            candidate = unwrapped
        if ('\\' not in candidate and '{' not in candidate and '}' not in candidate
                and re.match(r'^(SELECT|WITH)\b', candidate, re.I)):
            answer['presentation_normalization'] = {'kind': 'Removed balanced math text wrappers around SQL', 'original_final_answer': final}
            final = answer['final_answer'] = candidate
    if re.search(r'\bsql\b', question, re.I) and extract_query(final) is None:
        query = extract_query('\n'.join(answer['steps']))
        if query:
            final += '\n\n```sql\n' + query + '\n```'
            answer['final_answer'] = final
            answer['presentation_normalization'] = {'kind': 'Preserved complete SQL from solution steps'}
    if (re.search(r'\bsql\b', question, re.I) and re.match(r'^(SELECT|WITH)\b', final, re.I)
            and not final.endswith('.') and '```' not in final):
        answer['final_answer'] = '```sql\n' + final + '\n```'
        answer.setdefault('presentation_normalization', {'kind': 'SQL code fencing only', 'original_final_answer': final})
    if re.search(r'\bsql\b', question, re.I) and '```' not in answer['final_answer']:
        query = answer.get('outputs', {}).get('sql_query', '').strip()
        if query and re.match(r'^(SELECT|WITH)\b', query, re.I) and not query.endswith('.'):
            answer['final_answer'] = answer['final_answer'].replace(query, '```sql\n' + query + '\n```')
    if re.search(r'\bsql\b',question,re.I):
        query=extract_query(answer['final_answer'])
        if query and not query.endswith('.'):
            fenced='```sql\n'+query+'\n```'
            # Normalize presentation only. Query bytes between the fences are
            # preserved, including JOINs, identifiers, literals and comments.
            closed=re.findall(r'```sql[ \t]*\n([\s\S]*?)```',answer['final_answer'],re.I)
            if not any(block.strip()==query for block in closed) or answer['final_answer'].count('```')%2:
                original=answer['final_answer']
                position=original.find(query)
                if position<0: return answer
                prefix,suffix=original[:position],original[position+len(query):]
                prefix=re.sub(r'(?im)(?:^|\n)[ \t]*(?:sql_code_format|sql(?: query)?[ :]*|```(?:sql)?)[ \t]*\n?$', '',prefix)
                suffix=re.sub(r'^\s*```[ \t]*(?:\n|$)','',suffix)
                answer['final_answer']=((prefix.rstrip()+'\n\n') if prefix.strip() else '')+fenced+((('\n\n'+suffix.lstrip()) if suffix.strip() else ''))
                answer['presentation_normalization']={'kind':'SQL statement preserved; surrounding presentation normalized','original_final_answer':original}
            if 'sql_query' in answer.get('outputs',{}): answer['outputs']['sql_query']=fenced
    return answer


def check_solution_presentation(answer, required=False, question=''):
    issues = []
    sql_requested = bool(re.search(r'\bsql\b', question, re.I))
    if (not required and not sql_requested) or answer['status'] not in ('ok', 'uncertain'):
        return {'checked': False, 'issues': issues}
    steps = answer['steps']
    if required:
        labels = [re.match(r'^\s*(?:\*\*)?(Formula|Substitute|Calculate|Interpret)\s*:', step, re.I) for step in steps]
        if [match[1].lower() if match else None for match in labels] != list(STAGES):
            issues.append({'code': 'calculation_stages', 'message': 'Use four steps with the exact prefixes Formula:, Substitute:, Calculate:, Interpret:, in that order.'})
        if len(steps) < 3 or not all(any(kind == 'latex' for kind, value in math_segments(step)) for step in steps[:3]):
            issues.append({'code': 'math_delimiters', 'message':
                'The Formula, Substitute and Calculate steps must each contain a complete equation in $...$ or $$...$$. Plain text equations do not render as mathematical formulas. Rewrite those equations as LaTeX, keeping division as a fraction and units inside the math delimiters.'})
    # A request to explain SQL need not end in code. Check only responses that
    # actually present a SELECT/WITH query, without editing its source text.
    final = answer['final_answer']
    code = re.findall(r'```(?:sql)?\s*\n([\s\S]*?)```', final, re.I)
    query_present = re.search(r'\b(?:SELECT\s+.+\s+FROM|WITH\s+\w+\s+AS)\b', final, re.I)
    if sql_requested and query_present and (not code or any(block.rstrip().endswith('.') for block in code)):
        issues.append({'code': 'sql_code_format', 'message': 'Put the runnable final SQL query in a fenced sql code block. End the statement with a semicolon, not an English sentence period. Keep explanation and punctuation outside code.'})
    return {'checked': True, 'issues': issues,
            'coverage': 'Solution stages, math delimiters and SQL code formatting only; these do not certify concepts, reasoning or general code correctness.'}
