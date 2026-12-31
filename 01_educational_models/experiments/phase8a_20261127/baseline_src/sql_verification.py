"""Read-only SQL execution against fixed, disposable in-memory fixtures.

Never opens user databases or executes generated schema, writes, pragmas or Python.
Passing fixtures is not a proof of equivalence on every possible database/dialect.
"""
import re
import sqlite3
import time

FUNCTIONS = {'count', 'sum', 'avg', 'min', 'max', 'coalesce', 'nullif', 'round', 'abs', 'lower', 'upper', 'length'}
FIXTURES = {
    'Students': ('CREATE TABLE Students (name TEXT, marks INTEGER)',
                 [('Zoe', 80), ('Ana', 95), ('Ben', 79), ('Cara', None), ('Dana', 100), ('Ana', 80)]),
    'Employees': ('CREATE TABLE Employees (department TEXT, salary REAL)',
                  [('A', 40000), ('A', 80000), ('B', 50000), ('B', 50000), ('C', None), ('D', 90000), ('D', 90000)]),
    'Sales': ('CREATE TABLE Sales (region TEXT, amount REAL)',
              [('East', 10), ('East', 20), ('West', 30), ('West', None), ('North', 5), ('East', 10)]),
}


def normalize_sql_whitespace(text):
    """Decode double-escaped line separators outside SQL quoted values only."""
    if not isinstance(text,str) or len(text)>32000: return text
    start=re.search(r'(?:^|\\n|\n)([ \t]*(?:SELECT|WITH)\b)',text,re.I)
    if not start: return text
    offset=start.start(1)
    prefix=text[:offset].replace('\\r\\n','\n').replace('\\n','\n')
    body=text[offset:];result=[];quote=None;comment=None;i=0
    while i<len(body):
        c=body[i]
        if comment:
            result.append(c)
            if comment=='line' and c=='\n': comment=None
            elif comment=='block' and body.startswith('*/',i):
                result.append('/');i+=1;comment=None
        elif quote:
            result.append(c)
            if c==quote:
                if i+1<len(body) and body[i+1]==quote: result.append(body[i+1]);i+=1
                else: quote=None
        elif body.startswith('--',i): result.extend('--');i+=1;comment='line'
        elif body.startswith('/*',i): result.extend('/*');i+=1;comment='block'
        elif c in "'\"`[":
            quote=']' if c=='[' else c;result.append(c)
        elif body.startswith('\\r\\n',i): result.append('\n');i+=3
        elif body.startswith('\\n',i): result.append('\n');i+=1
        else: result.append(c)
        i+=1
    return prefix+''.join(result)


def extract_query(text):
    """Extract one statement without changing SQL tokens or guessing clauses.

    Presentation labels and broken fences may surround a complete statement.
    Multiple statements/alternatives remain ambiguous, including destructive
    trailing statements; never turn those into an apparently safe SELECT.
    """
    if not isinstance(text,str) or len(text)>32000: return None
    text=normalize_sql_whitespace(text)
    blocks=re.findall(r'```(?:sql)?[ \t]*\n([\s\S]*?)```',text,re.I)
    if blocks:
        outside=re.sub(r'```(?:sql)?[ \t]*\n[\s\S]*?```','',text,flags=re.I)
        if re.search(r'(?im)^\s*(?:SELECT|WITH|INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|ATTACH|PRAGMA)\b',outside): return None
        if any(re.match(r'^\s*(?:INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|ATTACH|PRAGMA)\b',b,re.I) for b in blocks): return None
    regions=blocks or [text]
    candidates=[]
    for region in regions:
        starts=list(re.finditer(r'(?m)^[ \t]*(?:SELECT|WITH)\b',region,re.I))
        if not starts: continue
        # Nested SELECT lines inside one CTE are not independent alternatives.
        start=starts[0].start();body=region[start:].strip()
        endings=[i+1 for i,c in enumerate(body) if c==';' and sqlite3.complete_statement(body[:i+1])]
        if endings:
            end=endings[0];query=body[:end]
            tail=body[end:]
            uncommented=re.sub(r'--[^\n]*|/\*[\s\S]*?\*/','',tail)
            if re.search(r'\b(?:SELECT|WITH|INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|ATTACH|PRAGMA|REPLACE)\b',uncommented,re.I):
                return None
            # English text outside a fence is presentation. Inside a closed
            # fence preserve invalid punctuation/tokens so checks can reject it.
            if blocks and tail.strip(): query=body
        else:
            query=re.split(r'\n\s*```',body,maxsplit=1)[0].strip()
            if len(starts)>1: return None
        candidates.append(query)
    unique=list(dict.fromkeys(candidates))
    return unique[0] if len(unique)==1 else None


def recover_query_from_response(raw):
    """Recover only complete JSON string fields, or literal SQL/Markdown.

    An unfinished JSON string is not unescaped or reconstructed. The recovered
    query remains an unverified draft when the surrounding answer is malformed.
    """
    import json
    if not isinstance(raw,str) or len(raw)>32000: return None
    decoder=json.JSONDecoder();queries=[]
    if raw.lstrip().startswith('{'):
        for match in re.finditer(r'"(?:final_answer|sql_query)"\s*:\s*(?=")',raw):
            try: value,_=decoder.raw_decode(raw,match.end())
            except ValueError: continue
            query=extract_query(value)
            if query: queries.append(query)
    else:
        query=extract_query(raw)
        if query: queries.append(query)
    unique=list(dict.fromkeys(queries))
    return unique[0] if len(unique)==1 else None


def recover_math_query(text,question):
    """Remove known math text wrappers only after isolated SQL validation.

    No SQL clauses, identifiers or quoted values are inserted or repaired.
    Unsupported schemas, unknown TeX commands and invalid SQL abstain.
    """
    table=fixture_for_question(question)
    if not table or not isinstance(text,str) or len(text)>8000: return None
    value=text.strip()
    if not value.startswith('$') or not value.endswith('$'): return None
    value=value.strip('$').strip();result=[];quote=None;seen=False;i=0
    while i<len(value):
        c=value[i]
        if quote:
            result.append(c)
            if c==quote:
                if i+1<len(value) and value[i+1]==quote: result.append(value[i+1]);i+=1
                else: quote=None
        elif c in "'\"`[":
            quote=']' if c=='[' else c;result.append(c)
        elif match:=re.match(r'\\+(?:text|mathrm)\s*\{',value[i:]):
            seen=True;i+=len(match[0])-1
        elif c=='}' and seen: pass  # Presentation braces, including a model's surplus brace.
        elif c in '\\{': return None
        else: result.append(c)
        i+=1
    if not seen or quote: return None
    query=normalize_sql_whitespace(''.join(result).strip())
    return query if safe_select(query,table)['valid'] else None


def safe_select(query, table, variant=0):
    if table not in FIXTURES or not isinstance(query, str) or len(query) > 6000 or not re.match(r'^\s*(SELECT|WITH)\b', query, re.I):
        return {'valid': False, 'reason': 'Expected one bounded SELECT/WITH query and a supported fixture.'}
    ddl, rows = FIXTURES[table]
    # Vary order, cardinality and values to exercise aggregation, NULLs and bounds.
    if variant:
        rows = list(reversed(rows)) + {'Students': [('Eve', 80), ('Fred', 0)],
                    'Employees': [('B', 150000), ('E', 50000), ('A', None)],
                    'Sales': [('North', 100), ('South', 0), ('West', 30)]}[table]
    started = time.monotonic()
    with sqlite3.connect(':memory:') as db:
        db.execute(ddl)
        db.executemany(f'INSERT INTO {table} VALUES (?, ?)', rows)
        db.commit()
        db.enable_load_extension(False)
        db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 1_000_000)
        db.setlimit(sqlite3.SQLITE_LIMIT_SQL_LENGTH, 8000)
        db.setlimit(sqlite3.SQLITE_LIMIT_COLUMN, 64)
        db.setlimit(sqlite3.SQLITE_LIMIT_ATTACHED, 0)
        db.setlimit(sqlite3.SQLITE_LIMIT_EXPR_DEPTH, 40)
        ticks = 0
        def progress():
            nonlocal ticks
            ticks += 1
            return int(ticks > 200 or time.monotonic() - started > 1)
        db.set_progress_handler(progress, 1000)
        def authorize(action, arg1, arg2, *_):
            if action == sqlite3.SQLITE_SELECT:
                return sqlite3.SQLITE_OK
            if action == sqlite3.SQLITE_READ and (arg1 or '').lower() == table.lower():
                return sqlite3.SQLITE_OK
            if action == sqlite3.SQLITE_FUNCTION and (arg2 or '').lower() in FUNCTIONS:
                return sqlite3.SQLITE_OK
            return sqlite3.SQLITE_DENY
        db.set_authorizer(authorize)
        try:
            cursor = db.execute(query)
            actual = cursor.fetchmany(201)
            if len(actual) > 200:
                return {'valid': False, 'reason': 'Result exceeds the 200-row verification bound.'}
            return {'valid': True, 'rows': actual, 'columns': [c[0] for c in cursor.description]}
        except sqlite3.Error as exc:
            return {'valid': False, 'reason': str(exc)}


def fixture_for_question(question):
    q = question.lower()
    for name in FIXTURES:
        if re.search(r'\b' + name.lower() + r'\b', q):
            return name
    return None


def expected_query(question, table):
    """Recognize only explicitly supported tasks; do not guess arbitrary intent."""
    q = question.lower()
    if re.search(r'\b(join|distinct|count|maximum|minimum|highest|lowest|median)\b', q):
        return None
    if re.search(r'\b(?:more|fewer|less) than\s+(?:\d+|one|two|three|four|five)\s+employees\b|\bnumber of employees\b', q):
        # A head-count constraint is not an AVG(salary) threshold. Preserve and
        # execute the query, but do not invent a semantic reference for it.
        return None
    if table == 'Students' and re.search(r'\bnames?\b', q) and 'marks' in q:
        threshold = re.search(r'(?:at least|>=)\s*(\d+(?:\.\d+)?)', q)
        if threshold and not re.search(r'\b(group|average|total|between|less|below)\b', q):
            return f'SELECT name FROM Students WHERE marks >= {float(threshold[1])}' + (' ORDER BY name' if re.search(r'alphabet|order.*name|sort.*name', q) else '')
    aggregate = {'Employees': ('department', 'salary', 'AVG', r'average|\bavg\b'),
                 'Sales': ('region', 'amount', 'SUM', r'total|\bsum\b')}.get(table)
    if aggregate:
        group, column, function, trigger = aggregate
        if re.search(trigger, q) and group in q and column in q:
            # Only one aggregate and its optional strictly-greater group filter.
            if re.search(r'\b(less|below|at least|at most|between|maximum|minimum|only.*(?:east|west|north))\b', q):
                return None
            threshold = re.search(r'(?:greater than|more than|above|exceeds?|>)\s*[$₹]?\s*(\d+(?:\.\d+)?)', q)
            sql = f'SELECT {group}, {function}({column}) FROM {table} GROUP BY {group}'
            if threshold:
                sql += f' HAVING {function}({column}) > {float(threshold[1])}'
            ordering = re.search(r'\b(?:order(?:ed)?|sort(?:ed)?)\s+(?:by\s+)?(.+?)(?:[.;]|$)', q)
            if ordering:
                target = ordering[1].strip()
                direction = ' DESC' if re.search(r'\bdesc(?:ending)?\b', target) else ' ASC'
                # Match the whole ordering phrase. An incidental occurrence of
                # "department" in "length of department" is not the same order.
                suffix = r'(?:\s+(?:asc(?:ending)?|desc(?:ending)?)(?:\s+order)?)?'
                if re.fullmatch(r'(?:the\s+)?' + group + r'(?:\s+name)?' + suffix, target):
                    sql += f' ORDER BY {group}' + direction
                elif re.fullmatch(r'(?:the\s+)?(?:' + ('average|avg' if function == 'AVG' else 'total|sum') + r')\s+' + column + suffix, target):
                    sql += f' ORDER BY {function}({column})' + direction
                else:
                    return None  # Unknown ordering: syntax-only, never certify.
            elif re.search(r'alphabet', q):
                sql += f' ORDER BY {group}'
            return sql
    return None


def check_sql(question, final_answer):
    table = fixture_for_question(question)
    query = extract_query(final_answer)
    coverage = 'Restricted SQLite syntax/execution; semantic comparison only for recognized fixture tasks, on two finite datasets.'
    if not table:
        return {'checked': False, 'issues': [], 'coverage': coverage, 'reason': 'No supported schema fixture was identified in the question.'}
    if not query:
        return {'checked': True, 'valid': False, 'issues': [{'code': 'sql_missing', 'message': 'Preserve one complete SQL query in the final answer.'}], 'coverage': coverage}
    expected = expected_query(question, table)
    checks, issues = [], []
    for variant in range(2):
        result = safe_select(query, table, variant)
        if not result['valid']:
            issues.append({'code': 'sql_execution', 'message': 'Restricted SQLite execution failed: ' + result['reason']})
            checks.append(result)
            break
        if expected:
            reference = safe_select(expected, table, variant)
            ordered = bool(re.search(r'alphabet|\border|\bsort', question, re.I))
            actual_rows, expected_rows = result['rows'], reference['rows']
            valid = actual_rows == expected_rows if ordered else sorted(map(repr, actual_rows)) == sorted(map(repr, expected_rows))
            checks.append({'valid': valid, 'actual': actual_rows, 'expected': expected_rows})
            if not valid:
                issues.append({'code': 'sql_result', 'message': 'The query result disagrees with the requested projection/filter/grouping on a controlled fixture.'})
        else:
            checks.append({'valid': True, 'syntax_execution_only': True})
    return {'checked': True, 'valid': not issues, 'semantics_checked': expected is not None,
            'issues': issues, 'checks': checks, 'query': query, 'coverage': coverage}
