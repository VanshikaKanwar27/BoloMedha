"""Bounded checks for smoke examples, not a general answer correctness metric."""
import re
import sqlite3


def check_students_query(final_answer):
    blocks = re.findall(r'```(?:sql)?\s*([\s\S]*?)```', final_answer, re.I)
    query = blocks[0].strip() if len(blocks) == 1 else final_answer.strip()
    if len(query) > 1200 or not re.match(r'^SELECT\b', query, re.I):
        return {'checked': False, 'reason': 'No single bounded SELECT query was identifiable.'}
    with sqlite3.connect(':memory:') as database:
        database.execute('CREATE TABLE Students (name TEXT, marks INTEGER)')
        database.executemany('INSERT INTO Students VALUES (?, ?)',
                             [('Zoe', 80), ('Ana', 95), ('Ben', 79), ('Cara', None), ('Dana', 100), ('Ana', 80)])
        database.commit()
        # No model-supplied writes, attachment, pragmas or functions. Only the
        # controlled in-memory table is readable; abort expensive queries.
        database.set_authorizer(lambda action, *_: sqlite3.SQLITE_OK if action in
                                (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ) else sqlite3.SQLITE_DENY)
        database.set_progress_handler(lambda: 1, 10000)
        try:
            actual = database.execute(query).fetchmany(10)
        except sqlite3.Error as exc:
            return {'checked': True, 'valid': False, 'reason': str(exc), 'query': query,
                    'coverage': 'Restricted SQLite SELECT smoke example; unsupported SQL dialects/functions may be rejected.'}
    expected = [('Ana',), ('Ana',), ('Dana',), ('Zoe',)]
    return {'checked': True, 'valid': actual == expected, 'actual': actual, 'expected': expected, 'query': query,
            'coverage': 'One in-memory table with boundary marks, a missing mark and duplicate names; not a proof of query equivalence.'}
