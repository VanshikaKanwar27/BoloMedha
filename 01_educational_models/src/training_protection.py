"""Read-only collection of nested evaluation questions for training exclusion."""
import csv
import hashlib


def question_hash(text):
    return hashlib.sha256(' '.join(text.casefold().split()).encode('utf-8')).hexdigest()


def evaluation_hashes(directory):
    protected = set()
    for path in directory.rglob('*.csv'):
        with path.open(encoding='utf-8-sig', newline='') as stream:
            for row in csv.DictReader(stream):
                question = row.get('question', '').strip()
                if question:
                    protected.add(question_hash(question))
    return protected
