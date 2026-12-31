"""Transactional local review history. No automatic approvals or model calls."""
import json
import sqlite3
from datetime import datetime, timezone
from contextlib import contextmanager
from pathlib import Path

from annotation_data import (DIFFICULTIES,HARD_FLAGS,LABEL_FLAGS,ROLES,SUBJECTS,
                             digest,json_text,validate_boundaries)


class ReviewError(ValueError):
    pass


class ReviewStore:
    def __init__(self, path, data):
        self.path, self.data = Path(path), data
        self.path.parent.mkdir(parents=True,exist_ok=True)
        with self.connect() as db:
            db.executescript('''
              CREATE TABLE IF NOT EXISTS metadata (key TEXT PRIMARY KEY,value TEXT NOT NULL);
              CREATE TABLE IF NOT EXISTS reviewers (id TEXT PRIMARY KEY,profile TEXT NOT NULL);
              CREATE TABLE IF NOT EXISTS items (id TEXT PRIMARY KEY,revision INTEGER NOT NULL DEFAULT 0,
                 state TEXT NOT NULL DEFAULT 'draft',approval_event INTEGER);
              CREATE TABLE IF NOT EXISTS events (seq INTEGER PRIMARY KEY AUTOINCREMENT,item_id TEXT NOT NULL,
                 revision INTEGER NOT NULL,actor TEXT NOT NULL,action TEXT NOT NULL,payload TEXT NOT NULL,
                 created_at TEXT NOT NULL,UNIQUE(item_id,revision));
              CREATE TRIGGER IF NOT EXISTS immutable_event_update BEFORE UPDATE ON events
                 BEGIN SELECT RAISE(ABORT,'Review history is append-only'); END;
              CREATE TRIGGER IF NOT EXISTS immutable_event_delete BEFORE DELETE ON events
                 BEGIN SELECT RAISE(ABORT,'Review history is append-only'); END;
            ''')
            value = db.execute("SELECT value FROM metadata WHERE key='release'").fetchone()
            if value and value[0] != data.fingerprint: raise ReviewError('Database belongs to a different pinned release.')
            db.execute("INSERT OR IGNORE INTO metadata VALUES ('release',?)",(data.fingerprint,))
            db.executemany('INSERT OR IGNORE INTO items(id) VALUES (?)',[(key,) for key in data.records])

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path,timeout=10)
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA foreign_keys=ON')
        try:
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

    def register(self, reviewer_id, name, expertise, qualifications, educator):
        reviewer_id = reviewer_id.strip().casefold()
        if type(educator) is not bool: raise ReviewError('Educator declaration must be boolean.')
        if not reviewer_id.strip() or not name.strip(): raise ReviewError('Reviewer ID and name are required.')
        if not expertise or not set(expertise) <= set(SUBJECTS): raise ReviewError('Select supported subject expertise.')
        if not qualifications.strip(): raise ReviewError('Record qualifications/role; identity is self-declared locally.')
        profile = dict(id=reviewer_id.strip(),name=name.strip(),expertise=sorted(set(expertise)),
                       qualifications=qualifications.strip(),educator=bool(educator))
        with self.connect() as db:
            old = db.execute('SELECT profile FROM reviewers WHERE id=?',(profile['id'],)).fetchone()
            if old and json.loads(old[0]) != profile: raise ReviewError('Reviewer ID already has a different profile; contact the local administrator.')
            db.execute('INSERT OR IGNORE INTO reviewers VALUES (?,?)',(profile['id'],json_text(profile)))
        return profile

    def _profile(self, db, actor):
        found = db.execute('SELECT profile FROM reviewers WHERE id=?',(actor,)).fetchone()
        if not found: raise ReviewError('Register a reviewer profile first.')
        return json.loads(found[0])

    def snapshot(self, key):
        if key not in self.data.records: raise ReviewError('Unknown question.')
        with self.connect() as db:
            item = dict(db.execute('SELECT * FROM items WHERE id=?',(key,)).fetchone())
            events = [dict(r) for r in db.execute('SELECT * FROM events WHERE item_id=? ORDER BY revision',(key,))]
        for event in events: event['payload'] = json.loads(event['payload'])
        return dict(item,history=events)

    def states(self):
        with self.connect() as db: return {r['id']:r['state'] for r in db.execute('SELECT id,state FROM items')}

    def validate_labels(self, payload):
        chapter = self.data.taxonomy.get(payload.get('chapter_id'))
        if not chapter or chapter['subject'] != payload.get('subject') or chapter['class'] != str(payload.get('class')):
            raise ReviewError('Subject/class/chapter must match the pinned taxonomy.')
        if payload.get('difficulty') not in DIFFICULTIES: raise ReviewError('Choose a valid difficulty.')
        if type(payload.get('complete')) is not bool: raise ReviewError('Completeness must be an explicit boolean.')
        for field in ('rationale','reference','completeness_notes'):
            if not isinstance(payload.get(field),str) or not payload[field].strip(): raise ReviewError(f'Missing {field}.')
        if not isinstance(payload.get('resolved_flags',{}),dict): raise ReviewError('Resolved flags must be a reason mapping.')
        if payload.get('exam_type','') not in ('','JEE Main','JEE','NEET','Olympiad'): raise ReviewError('Unsupported exam category.')
        return chapter

    @staticmethod
    def _latest(events):
        latest = {}
        last_reopen = max((e['revision'] for e in events if e['action'] in ('reopen','flag')),default=0)
        for event in events:
            if event['revision']>last_reopen and event['action'] in ('draft','submit'): latest[event['actor']] = event
        return [e for e in latest.values() if e['action']=='submit']

    @staticmethod
    def _signature(payload):
        return tuple(payload.get(k) for k in ('subject','class','chapter_id','difficulty','complete','paper_id','exam_type'))

    def _approvable(self, row, payload):
        self.validate_labels(payload)
        if not payload['complete']: raise ReviewError('Incomplete questions cannot be approved.')
        if HARD_FLAGS.intersection(row['quality_flags']):
            raise ReviewError('Recover missing context in a new dataset version before approval.')
        for field in ('rights_evidence','paper_id','paper_evidence'):
            if not isinstance(payload.get(field),str) or not payload[field].strip(): raise ReviewError(f'Approval requires {field}.')
        if payload.get('paper_verified') is not True: raise ReviewError('Explicit paper/source-group authentication is required.')
        if payload.get('exam_type') and not str(payload.get('exam_evidence','')).strip():
            raise ReviewError('Exam category requires explicit authenticated exam evidence.')
        outstanding = set(row['quality_flags']) - LABEL_FLAGS - {'source_paper_unknown'}
        if any(not str(payload.get('resolved_flags',{}).get(flag,'')).strip() for flag in outstanding):
            raise ReviewError('Resolve every outstanding identity/context warning with evidence.')

    def act(self, key, actor, action, payload, expected_revision):
        actor = actor.strip().casefold()
        if action not in ('draft','submit','approve','reopen','flag'): raise ReviewError('Unknown review action.')
        row = self.data.records.get(key)
        if not row: raise ReviewError('Unknown question.')
        if row['proposed_role'] not in ROLES or row.get('protected_reasons'):
            raise ReviewError('Protected legacy evaluation is read-only; it cannot be reviewed into training.')
        payload = json.loads(json_text(payload))  # detach caller-owned mutable state
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            profile = self._profile(db,actor)
            item = db.execute('SELECT * FROM items WHERE id=?',(key,)).fetchone()
            if item['revision'] != expected_revision: raise ReviewError('Record changed in another session. Reload before saving.')
            if item['state']=='approved' and action!='reopen': raise ReviewError('Explicitly reopen the approved record before editing.')
            events = [dict(r) for r in db.execute('SELECT * FROM events WHERE item_id=? ORDER BY revision',(key,))]
            for event in events: event['payload'] = json.loads(event['payload'])
            if action in ('submit','approve'):
                self.validate_labels(payload)
                if not profile['educator'] or payload['subject'] not in profile['expertise']:
                    raise ReviewError('Submission/approval requires declared educator expertise in this subject.')
            if action == 'draft':
                # A third person's draft must not hide conflicting submissions.
                remaining = [e for e in self._latest(events) if e['actor'] != actor]
                signatures = [self._signature(e['payload']) for e in remaining]
                state = 'needs-adjudication' if any(s != signatures[0] for s in signatures[1:]) else 'draft'
            elif action == 'flag':
                if not str(payload.get('reason','')).strip(): raise ReviewError('Explain the context/taxonomy issue to adjudicate.')
                state = 'needs-adjudication'
            elif action == 'submit':
                previous = [e for e in self._latest(events) if e['actor'] != actor]
                state = 'needs-adjudication' if any(self._signature(e['payload']) != self._signature(payload) for e in previous) else 'submitted'
            elif action == 'reopen':
                if item['state'] != 'approved' or not str(payload.get('reason','')).strip():
                    raise ReviewError('Reopening requires an approved record and a reason.')
                if not profile['educator']: raise ReviewError('Only a declared educator may reopen approval.')
                state = 'draft'
            else:
                # Reviews before a reopen are not recycled into a new approval.
                last_reopen = max((e['revision'] for e in events if e['action']=='reopen'),default=0)
                submitted = [e for e in self._latest(events) if e['revision'] > last_reopen]
                selected = payload.get('review_event_ids',[])
                if not isinstance(selected,list) or len(selected)!=2 or len(set(selected))!=2:
                    raise ReviewError('Choose exactly two independent submitted reviews.')
                reviews = [e for e in submitted if e['seq'] in selected]
                if len(reviews)!=2 or len({e['actor'] for e in reviews})!=2 or actor in {e['actor'] for e in reviews}:
                    raise ReviewError('Approval requires two current independent reviewers and a separate adjudicator.')
                self._approvable(row,payload)
                for review in reviews: self._approvable(row,review['payload'])
                if not str(payload.get('adjudication_reason','')).strip(): raise ReviewError('An adjudication rationale is required.')
                # A newly authenticated paper must not bridge an existing split.
                paper = payload['paper_id'].strip().casefold()
                for other in self.data.records.values():
                    if other['proposed_role'] != row['proposed_role'] and paper in {p.strip().casefold() for p in other['source_papers']}:
                        raise ReviewError('Authenticated paper belongs to a protected/different split.')
                # Exposure cannot be undone by revoking an approval. Reserve
                # authenticated papers from the append-only approval history,
                # including records subsequently reopened or re-approved.
                for approved in db.execute("SELECT payload,item_id AS id FROM events WHERE action='approve'"):
                    p = json.loads(approved['payload'])
                    if p['paper_id'].strip().casefold()==paper and self.data.records[approved['id']]['proposed_role'] != row['proposed_role']:
                        raise ReviewError('Authenticated paper would cross split roles.')
                payload['reviewers'] = [dict(actor=e['actor'],event_id=e['seq'],created_at=e['created_at']) for e in reviews]
                payload['adjudicator'] = actor
                state = 'approved'
            revision = item['revision']+1
            cursor = db.execute('INSERT INTO events(item_id,revision,actor,action,payload,created_at) VALUES (?,?,?,?,?,?)',
                (key,revision,actor,action,json_text(payload),datetime.now(timezone.utc).isoformat()))
            db.execute('UPDATE items SET revision=?,state=?,approval_event=? WHERE id=?',
                (revision,state,cursor.lastrowid if action=='approve' else None,key))
        return self.snapshot(key)

    def approved_records(self):
        result = []
        with self.connect() as db:
            events = [dict(r) for r in db.execute("SELECT e.* FROM events e JOIN items i ON e.seq=i.approval_event WHERE i.state='approved' ORDER BY item_id")]
        for event in events:
            original = self.data.records[event['item_id']]
            payload = json.loads(event['payload'])
            self._approvable(original,payload)
            if original['proposed_role'] not in ROLES: raise ReviewError('Protected record in export.')
            chapter = self.data.taxonomy[payload['chapter_id']]
            row = dict(original,subject=payload['subject'],**{'class':str(payload['class'])},
                unit=chapter['unit'],chapter=chapter['chapter'],chapter_id=chapter['chapter_id'],
                difficulty=payload['difficulty'],exam_type=payload.get('exam_type',''),
                verification_status='educator_verified',gold=True,training_ready=True,
                quality_flags=[],authenticated_paper_id=payload['paper_id'].strip().casefold(),
                paper_independence_verified=True,approval_event_id=event['seq'],approval_revision=event['revision'],
                approved_at=event['created_at'],approval=payload,release_fingerprint=self.data.fingerprint)
            row['source_papers'] = sorted(set(row['source_papers']) | {row['authenticated_paper_id']})
            row['label_provenance'] = dict(original['label_provenance'],status='educator_verified_explicit_local_declarations',
                original_assertion_status=original['label_provenance'].get('status','unverified'),
                annotation='explicit_two_reviewers_and_adjudicator',
                verified_labels={field:row[field] for field in ('subject','class','unit','chapter','chapter_id','difficulty','exam_type')},
                original_quality_flags=original['quality_flags'],approval_event_id=event['seq'])
            with self.connect() as db:
                row['source_review_events'] = [dict(actor=r['actor'],created_at=r['created_at'],payload=json.loads(r['payload']))
                    for review in payload['reviewers'] for r in db.execute('SELECT * FROM events WHERE seq=?',(review['event_id'],))]
                row['educator_declarations'] = [self._profile(db,actor) for actor in
                    [*(r['actor'] for r in payload['reviewers']),payload['adjudicator']]]
            result.append(row)
        validate_boundaries(result)
        return result

    def export_gold(self, directory):
        directory = Path(directory)
        rows = self.approved_records()  # check ALL approved roles before exporting
        directory.mkdir(parents=True,exist_ok=False)
        for role in ROLES:
            split = role.split('_')[0]
            (directory/f'{split}.jsonl').write_text(''.join(json_text(r)+'\n' for r in rows if r['proposed_role']==role),encoding='utf-8')
        (directory/'manifest.json').write_text(json_text(dict(release_fingerprint=self.data.fingerprint,
            rows=len(rows),roles={role:sum(r['proposed_role']==role for r in rows) for role in ROLES},
            sha256={name:digest(directory/name) for name in ('train.jsonl','validation.jsonl','test.jsonl')},
            authority='Explicit local educator declarations; reviewer authentication is operational, not provided by this app.',
            note='Empty files mean no explicit approvals; AI/source labels never auto-approved.')),encoding='utf-8')
        return rows
