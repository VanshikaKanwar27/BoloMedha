from pathlib import Path
import hashlib,json
R=Path(__file__).parent;D=Path(r'C:\Users\vansh\Documents\Codex\robovaani-model-research')
old=json.loads((D/'01_educational_models/experiments/phase8a_20261127/preservation_before.json').read_text('utf-8'))
rows=[]
for path,expected in old['protected'].items():
 p=Path(path);actual=hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None
 rows.append(dict(path=path,unchanged=actual==expected,expected=expected,actual=actual,authorized_registry_extension=path.endswith('anatomy_assets\\registry.json')))
source_before=json.loads((R/'source_before.json').read_text('utf-8'))
changed=[]
for rel,expected in source_before.items():
 p=D/rel;actual=hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None
 if actual!=expected:changed.append(rel)
before_registry=json.loads((R/'before/01_educational_models/src/visual_learning/anatomy_assets/registry.json').read_text('utf-8'))
after_registry=json.loads((D/'01_educational_models/src/visual_learning/anatomy_assets/registry.json').read_text('utf-8'))
preserved_entries={k:before_registry['assets'][k]==after_registry['assets'][k] for k in ('heart','nervous','ear')}
result=dict(protected=rows,unchanged_count=sum(r['unchanged'] for r in rows),authorized_registry_changes=sum(not r['unchanged'] and r['authorized_registry_extension'] for r in rows),unexpected_protected_changes=[r for r in rows if not r['unchanged'] and not r['authorized_registry_extension']],preserved_asset_entries=preserved_entries,existing_source_files_modified=changed)
(R/'preservation.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in result.items() if k!='protected'},indent=2))
assert not result['unexpected_protected_changes'] and all(preserved_entries.values())
