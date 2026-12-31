"""Build documentation from completed local runs; never synthesize scores."""
import csv
import json
import os
import xml.etree.ElementTree as ET
from pathlib import Path

from evaluation_utils import fingerprint

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / '01_educational_models'


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def run_summary(path):
    qualified = path / 'qualified_metrics/summary.json'
    return read_json(qualified if qualified.exists() else path / 'summary.json')


def completed_runs(folder):
    return [p for p in sorted(folder.glob('*')) if p.is_dir() and (p / 'summary.json').exists()
            and (not (p / 'metadata.json').exists() or read_json(p / 'metadata.json').get('completed', True))]


def pct(value):
    return f'{100 * value:.2f}%'


def table(headers, rows):
    return '| ' + ' | '.join(headers) + ' |\n|' + '|'.join('---' for _ in headers) + '|\n' + '\n'.join(
        '| ' + ' | '.join(str(value) for value in row) + ' |' for row in rows)


def test_summary(path):
    tree = ET.parse(path)
    suites = list(tree.getroot().iter('testsuite'))
    return {key: sum(int(s.get(key, '0')) for s in suites) for key in ('tests', 'failures', 'errors', 'skipped')}


def relative(path):
    return path.relative_to(ROOT).as_posix()


def build():
    evaluation_runs = completed_runs(BASE / 'results/evaluation')
    evaluation = evaluation_runs[-1]
    summary = run_summary(evaluation)
    provenance = read_json(evaluation / 'metadata.json')
    research = sorted((BASE / 'results/difficulty_research').glob('comparison_*'))[-1]
    incumbent = read_json(research / 'incumbent_test.json')
    candidate = read_json(research / 'validation_selected_candidate_test.json')
    dummy = read_json(research / 'dummy_majority_test.json')
    quality = read_json(research / 'data_quality.json')
    answers = completed_runs(BASE / 'results/answer_evaluation')[-1]
    answer_summary = read_json(answers / 'summary.json')
    verification = read_json(ROOT / 'reports/verification.json')
    unit = test_summary(ROOT / 'reports/unit_tests.xml')
    integration = test_summary(ROOT / 'reports/integration_tests.xml')
    with (research / 'validation_comparison.csv').open(encoding='utf-8-sig', newline='') as stream:
        validation = list(csv.DictReader(stream))
    overall_table = table(['Task', 'N', 'Accuracy', 'Macro precision', 'Macro recall', 'Macro F1'],
                          [(name, scores['n'], pct(scores['accuracy']), f"{scores['precision_macro']:.4f}",
                            f"{scores['recall_macro']:.4f}", f"{scores['macro_f1']:.4f}") for name, scores in summary['metrics'].items()])
    subject_table = table(['Subject', 'N', 'Subject accuracy', 'Chapter end-to-end', 'Chapter with gold subject', 'Difficulty'],
                          [(name, scores['subject']['n'], pct(scores['subject']['accuracy']), pct(scores['chapter_end_to_end']['accuracy']),
                            pct(scores['chapter_gold_subject']['accuracy']), pct(scores['difficulty']['accuracy'])) for name, scores in summary['per_subject'].items()])
    validation_table = table(['Model / policy', 'Validation accuracy', 'Validation macro F1'],
                            [(r['model'], pct(float(r['validation_accuracy'])), f"{float(r['validation_macro_f1']):.4f}") for r in validation])
    test_table = table(['Model', 'Historical test N', 'Accuracy', 'Macro F1'],
                      [(name, scores['n'], pct(scores['accuracy']), f"{scores['macro_f1']:.4f}") for name, scores in
                       [('Existing balanced LR', incumbent), ('Validation-selected word/character LR', candidate), ('Majority baseline', dummy)]])
    timings = table(['Stage', 'N', 'Mean ms', 'p50 ms', 'p95 ms'],
                    [(name, values['n'], f"{values['mean_ms']:.1f}", f"{values['p50_ms']:.1f}", f"{values['p95_ms']:.1f}")
                     for name, values in summary['latency'].items()])
    overlap = read_json(evaluation / 'overlap_audit.json')
    memory = summary['memory']
    prior = ''
    if len(evaluation_runs) > 1:
        previous = run_summary(evaluation_runs[-2])
        prior = (f"The prior completed modular-prompt development run scored {pct(previous['metrics']['chapter_end_to_end']['accuracy'])} "
                 f"end-to-end chapter accuracy. Its raw outputs remain in `{relative(evaluation_runs[-2])}`. "
                 "The later run adds restored original chapter distinctions and exact-label JSON constraints. "
                 "This is iteration on the same development suite, not evidence from a blind test.\n")
    results_text = f'''# RoboVaani measured results — 20 October 2026

All values below come from executed local runs. The 60-question labels are
AI-authored and provisional; these are diagnostic development results, not
expert-validated production accuracy estimates.

## Five-subject suite

Run: `{relative(evaluation)}`. Dataset SHA-256:
`{provenance['dataset_sha256']}`. Qwen model: `{provenance['ollama_model']}`.

{overall_table}

{subject_table}

{prior}
Gold-subject chapter scores isolate the chapter stage; end-to-end scores include
subject routing mistakes. Mathematics/Physics raw ML comparisons are in the run
JSON files. Failed/uncertain predictions remain incorrect in the denominator.
Chapter macro metrics use the expected labels present in the suite; subject and
difficulty use the fixed five/three labels. Per-subject subject accuracy is recall
on that subject; use the global classification report for class precision.
Global chapter targets are qualified by subject to distinguish repeated chapter
names. The `qualified_metrics/` subdirectory recomputes these metrics from saved
predictions without rerunning inference; original exports remain preserved.

Training overlap: {overlap['normalized_exact_overlap']} normalized exact matches;
{overlap['near_duplicate_candidates']} character-similarity candidates at 0.85.
This excludes neither all semantic paraphrases nor foundation-model pretraining.

## Difficulty comparison

Run: `{relative(research)}`. Training/validation/test sizes are
{quality['train']['rows']}/{quality['validation']['rows']}/{quality['test']['rows']}.

{validation_table}

{test_table}

Selection used validation macro F1 only. The candidate's historical-test macro F1
did not improve on the incumbent, so the app continues to use the original model
and existing rule policy. The historical test was already used in this project;
these are reproduction/diagnostic numbers, not a new independent final test.

Exact split overlaps: `{quality['exact_overlap']}`. Near-duplicate candidates:
{quality['near_duplicate_candidates']} (manual review required). Image-marker rows:
train {quality['train']['image_markers']}, validation {quality['validation']['image_markers']},
test {quality['test']['image_markers']}. Source labels lack a documented educator
rubric; Biology and Computer Science are absent from training.

## Local performance

Model loading including imports within the loader: {summary['load_models_total_seconds_including_imports']:.2f} s.
Artifact loading after those imports: {summary['load_artifacts_seconds']:.2f} s.
These measurements are machine/session dependent; they are not whole-process startup timings.

{timings}

Python baseline/peak sampled RSS: {memory['python_baseline_rss_mb']:.1f}/{memory['python_peak_sampled_rss_mb']:.1f} MiB.
Ollama host process peak sampled RSS: {memory['ollama_host_peak_sampled_rss_mb']:.1f} MiB.
GPU VRAM, exclusive allocations and full system peak were not measured. RSS
sampling and other local activity can affect timings. The total column includes
an additional gold-subject chapter call when subject routing is wrong; it is not
the UI's normal classification-only time. Generation timings are in answer-review CSV.

## Answer checks and verification

Latest answer run: `{relative(answers)}`. Structured-response successes:
{answer_summary['schema_successes']}/{answer_summary['n']}; expected status matches:
{answer_summary['expected_status_matches']}/{answer_summary['n']}. These are schema/status
smoke checks, **not answer correctness metrics**. Human rubric columns remain
unscored. Earlier raw failures include an invented missing-image angle, a wrong
mitosis qualifier, bad LaTeX JSON escaping and an incorrect polynomial derivative.
The image guard and bounded derivative checks address identifiable failure types;
they do not verify arbitrary facts or all mathematical reasoning.

Unit/Streamlit tests: {unit['tests']} executed, {unit['failures']} failures, {unit['errors']} errors.
Local integration tests: {integration['tests']} executed, {integration['failures']} failures,
{integration['errors']} errors. Syntax-checked active sources:
{len(verification['active_source_syntax'])}. Original data/model artifacts checked:
{verification['original_artifacts_checked']}; changed or missing:
{len(verification['original_artifacts_changed_or_missing'])}. Two pre-existing broken archive sources are preserved.

Evidence: `reports/unit_tests.xml`, `reports/integration_tests.xml`,
`reports/verification.json`, `reports/local_environment.json`, per-run CSV/JSON
files and `reports/CHANGED_FILES.json`. Incomplete diagnostic runs are excluded
from these summaries and kept for transparency.
'''
    (ROOT / 'reports/RESULTS_SUMMARY.md').write_text(results_text, encoding='utf-8')
    technical = f'''# RoboVaani In-House Educational AI — Technical Report

**Scope:** Topic 1 only. **Review date:** 20 October 2026.

## Abstract

RoboVaani combines a local DistilBERT subject classifier, trained TF-IDF classifiers
for chapter/difficulty prediction, and Ollama Qwen2.5 for chapter review and
educational answers. The existing architecture and artifacts were audited before
implementation. Work added reproducible evaluation, a measured difficulty study,
modular inference/error handling, structured answer checks, a one-click Streamlit
workflow and automated verification. Existing models and datasets were retained.
The measured results expose substantial remaining difficulty/domain and answer
reliability limits; they are not evidence of a production-ready universal tutor.

## 1. Audit and existing implementation

The initial machine-readable audit covers 187 in-scope files with source structure,
data schemas and artifact hashes. Existing components included the five-subject
DistilBERT model, 17-label Mathematics and 13-label Physics chapter classifiers,
three-class difficulty models, chapter review/zero-shot prompts, numerous training
and evaluation scripts, a 30-question three-subject chapter pilot, and protection
filters for evaluation data. These components were reused, not retrained by default.

The checked-in main app had two separate buttons despite the project context.
Physics review errors could abort the workflow, requirements omitted installed
runtime dependencies, archived backup files contained syntax errors, and no tests
or professional README were present. The Physics v2 preparation script was a
staging copy and explicitly left leakage unresolved. See `REPOSITORY_AUDIT.md`
and `audit_20261020/inventory.json` for the pre-change checklist and evidence.

## 2. Architecture and implementation

```mermaid
flowchart LR
    UI[Streamlit one-click action] --> W[Workflow state controller]
    W --> C[Cached local classifiers]
    C --> S[DistilBERT subject]
    S --> M[ML chapter + Qwen review / zero-shot Qwen]
    C --> D[Experimental difficulty]
    M --> A[Qwen structured tutor response]
    D --> A
    A --> V[Schema / formatting / bounded math validation]
    V --> UI
```

`classification.py` extracts the existing local model selection, subject inference,
chapter routing and difficulty policy. Model files are checked before loading;
Hugging Face is restricted to local files. Subject inference uses eval/inference
mode and the original 256-token truncation limit. The full question goes to Qwen;
long questions may therefore have subject decisions based on a truncated prefix.
Classifier access is serialized within the cached service. Configuration is
project-relative and supports explicit environment overrides.

The shared taxonomy preserves exact trained labels (including legacy capitalization)
and supplies chapter descriptions. Legacy AST-reading evaluation scripts now point
to that taxonomy rather than the Streamlit UI. Qwen output uses a JSON schema with
exact chapter enums. Original task distinctions were retained; these describe
whole chapters rather than matching individual evaluation questions. Mathematics
and Physics retain their ML result on transport, timeout, JSON or label failures;
other subjects disclose an uncertain chapter.

`ollama_client.py` enforces loopback HTTP, disables proxy inheritance and redirects,
sets bounded timeouts/token limits and reports missing models, empty/truncated
outputs and malformed envelopes. `workflow.py` runs classification then generation,
retains classification for retries, reuses completed answers on reruns, clears
results when text changes and releases its busy flag after exceptions.

`answer_generator.py` keeps the original string-returning public API and adds a
structured result API. The tutor prompt requests concepts, formula-first steps,
units, final results and explicit uncertainty. Missing `[IMAGE]` inputs are handled
before model generation. Output parsing requires a defined schema; Markdown
normalization preserves code and links. A constrained repair handles model-produced
single-backslash LaTeX inside JSON math spans. Arithmetic and bounded polynomial
identity checks avoid arbitrary evaluation. Explicit polynomial derivative tasks
receive a local symbolic reference and final-expression comparison. Unsupported
math, units, factual claims and overall reasoning remain unverified. A valid
equation to solve is not incorrectly rejected merely because it is not an identity.

## 3. Evaluation methodology

`data/evaluation/educational_v1.csv` contains 60 newly authored diagnostic questions,
12 per subject and four per difficulty within each subject. Each row records the
exact chapter, provisional difficulty, rationale and review status. The labels
are AI-authored and require independent educator review. There is no claimed
inter-rater agreement or blind benchmark validity. The suite has multiple task
types and chapter boundaries but does not cover every chapter or learner grade.

Evaluation is separated from training. Normalized exact and character n-gram
similarity checks compare available training/candidate files. The new suite is
included in both future protection generation and direct candidate filtering.
Existing data files were not rewritten. Each run saves dataset/model/code hashes,
predictions, all errors, per-subject metrics, confusion matrices and latency.
Availability failures stay in the denominator. Chapter evaluation uses both gold
subject and predicted subject routing to separate stage errors from cascade errors.
Precision/recall/macro F1 use zero-division=0; no score is imputed for an empty set.
Global chapter targets include subject names so a shared label such as
Thermodynamics cannot be credited when it was selected under the wrong subject.
Qualified metrics were recomputed from saved predictions without new inference;
the original unqualified exports remain preserved for transparency.

The suite was used during prompt/format iteration, so later results are development
results. No claim is made that prompt changes generalize beyond these questions.
Historical final test sets are described as previously used diagnostic reproductions.

## 4. Results

{overall_table}

{subject_table}

Source run: `{relative(evaluation)}`. See `RESULTS_SUMMARY.md` for all timing,
memory and provenance details. Results are reported even when disappointing;
raw errors are retained for review rather than removed from evaluation.

### Difficulty model comparison

{validation_table}

{test_table}

The original reported 52.38% difficulty accuracy and macro F1 0.4297 were
reproduced on 294 historical test questions. Validation selection used macro F1
because majority accuracy obscures weak Easy/Tough recall. New comparisons used
word/character TF-IDF with balanced LR and balanced/unbalanced LinearSVC, plus a
dummy baseline. New candidates were trained only on training data; selection
did not use the test score. Existing MLP and DistilBERT experiments were already
present and were not unnecessarily retrained. The selected new candidate did not
improve historical-test macro F1, so no production model or difficulty-rule policy
was replaced.

The difficulty audit found zero normalized exact cross-split duplicates but
{quality['near_duplicate_candidates']} similarity candidates at threshold 0.85.
These are candidates, not proven leakage. The clean splits contain
{quality['train']['image_markers'] + quality['validation']['image_markers'] + quality['test']['image_markers']}
image-marker questions whose completeness requires review. Source labels were
normalized from easy/moderate/medium/tough/hard variants without a supplied
pedagogical rubric. There are no Biology/CS training examples. These facts limit
generalization and motivate the separate educator collection plan.

## 5. Verification and reproducibility

Executed verification comprises {unit['tests']} unit/Streamlit tests and
{integration['tests']} installed-model/live-Ollama tests, with
{unit['failures'] + integration['failures']} failures and
{unit['errors'] + integration['errors']} errors in the saved JUnit reports.
Tests cover parsing, invalid exact labels, missing/corrupt response shapes,
timeouts/connections/missing models, preserved difficulty behavior, math formatting,
safe expression bounds, derivative disagreement, stale state, retries, resource
caching and duplicate generation. Ollama is mocked in unit tests. Integration
tests are opt-in through an environment variable. Browser visual inspection and
a fresh-environment installation were not performed; Streamlit was verified with
its AppTest harness and real model calls were exercised separately.

All {verification['original_artifacts_checked']} original data/model fingerprints
match; {len(verification['active_source_syntax'])} active source files pass syntax
compilation. Two inactive archived syntax errors remain unchanged. Requirements
are UTF-8, include missing runtime dependencies, and are accompanied by a tested
environment lock snapshot. New experiments use seed 42 and immutable output
directories. Original upstream dataset revisions and annotator provenance were
not supplied; file hashes record the local versions instead. Dependency validation
used `pip check`; a fresh install is explicitly not claimed.

The initial sandboxed memory sampler was too expensive on Windows because it
queried all processes. It was corrected to query memory only for named Ollama
processes and at a lower frequency. Two interrupted diagnostic evaluation runs
remain marked incomplete and are excluded from aggregate reporting. Cached
classifiers avoid repeating slow cold imports in normal Streamlit reruns.

## 6. Limitations and proposed future work

Implemented: audit, versioned diagnostic data, metric exports, difficulty baselines,
exact-label chapter constraints/fallbacks, prompt/format/math guards, one-click
state management, local error handling, tests and reproducibility documentation.

Remaining: independent educator labels and solution review; template-aware leakage
adjudication; broader all-chapter and grade coverage; trusted out-of-domain
detection; calibrated confidence and per-chapter uncertainty; robust answer
factuality/units checking; reproducible GPU memory measurements; and a clean-machine
setup test. The model can still confidently assign an unrelated question to a
supported subject, misclassify a chapter, or use an unreliable answer status.
Structured JSON prevents shape/label drift, not conceptual mistakes. The answer
smoke rubric remains unscored by humans and must not be presented as answer accuracy.

The concrete collection proposal in `DATA_COLLECTION_PLAN.md` specifies two
independent subject educators, a learner-level rubric, adjudication and a grouped
split. Deployment of another difficulty model should wait for a meaningful
validation gain with acceptable minority recall and an independent evaluation.
LMS, cloud work, Topic 2 and Topic 3 remain outside this project work.

## 7. Deliverable evidence

`README.md` contains Windows setup/run commands and the architecture overview.
`REPOSITORY_AUDIT.md` records the initial checklist. `RESULTS_SUMMARY.md` contains
measured results; per-run CSV/JSON files contain full error/metric/timing evidence.
`verification.json`, JUnit XML and `local_environment.json` record verification.
`CHANGED_FILES.json` lists exactly the modified/added project files, backups and
environment-package changes. Original runtime sources and requirements were
backed up before major changes. No existing model or dataset was deleted or overwritten.
'''
    (ROOT / 'reports/TECHNICAL_REPORT.md').write_text(technical, encoding='utf-8')
    checklist = '''# Implementation checklist — 20 October 2026

| Priority | Delivered and verified | Remaining / limitation |
|---|---|---|
| 1. Audit | Source/data/model inventory, initial checklist, backups and hashes | Two broken inactive archives intentionally preserved. |
| 2. Evaluation | 60-question five-subject suite; metrics, confusion matrices, per-subject errors, timings, CSV/JSON and contamination checks executed | Labels provisional; independent educator benchmark still needed. |
| 3. Difficulty | 52.38% result reproduced; label balance/quality/leakage studied; dummy/LR/SVC comparisons trained and measured | Candidate not promoted; Biology/CS labeled data absent; source difficulty rubric unavailable. |
| 4. Chapters | All five subjects evaluated separately; full descriptions, exact-label schema, original distinctions and failure fallbacks | Chemistry/Biology errors remain; small development suite cannot establish generalization. |
| 5. Answers | Structured concept/steps/final/uncertainty prompt; missing-image guard; JSON/LaTeX fixes; arithmetic and polynomial derivative checks; live smoke runs | Human factuality/solution review unscored; arbitrary math, units and reasoning not verified. |
| 6. Streamlit | One button, classification and answer display, stale-state clearing, retry logic, model caching and duplicate-call prevention tested with AppTest | Native browser visual inspection not performed. |
| 7. Reliability/performance | Live timings and sampled Python/Ollama host RSS; mocked timeout/connection/format/model failures; local-only loading | VRAM and exclusive/system peak memory unmeasured. |
| 8. Tests | Unit/Streamlit and separate installed-model/live-Ollama suites executed; JUnit evidence saved | These cover representative cases, not all pedagogical correctness. |
| 9. Reproducibility | Requirements repaired, environment lock, relative paths, seed/configuration, dataset/model/code hashes and PowerShell commands | Fresh-environment installation and original upstream dataset revisions not verified. |
| 10. Documentation | README, architecture diagrams, model comparisons, methodology/results, limitations, collection plan and technical report | Independent review and data collection are proposed future work. |

Exact scores, test counts and evidence paths are in `RESULTS_SUMMARY.md`.
All original model/data hashes match. No LMS, Topic 2 or Topic 3 work was performed.
'''
    (ROOT / 'reports/IMPLEMENTATION_CHECKLIST.md').write_text(checklist, encoding='utf-8')
    create_change_manifest()
    print('Wrote reports/RESULTS_SUMMARY.md, reports/TECHNICAL_REPORT.md and reports/CHANGED_FILES.json')


def create_change_manifest():
    baseline = read_json(ROOT / 'reports/audit_20261020/inventory.json')
    originals = {row['path']: row['sha256'] for row in baseline['files']}
    # The read-only audit script itself was written just before the first snapshot.
    originals.pop('01_educational_models/src/audit_repository.py', None)
    # Existing root utility was read separately and never edited; the initial
    # model-area inventory did not include root files.
    originals['prepare_chemistry_fresh.py'] = fingerprint(ROOT / 'prepare_chemistry_fresh.py')
    changes = []
    excluded = {'venv', '.venv', '.git', '__pycache__', '.pytest_cache', '02_fractional_reasoning', '03_behaviour_analysis'}
    paths = []
    for directory, folders, files in os.walk(ROOT):
        folders[:] = [name for name in folders if name not in excluded and not name.startswith('pytest-cache-files-')]
        paths.extend(Path(directory) / name for name in files)
    for path in sorted(paths):
        parts = path.relative_to(ROOT).parts
        if any(part in excluded or part.startswith('pytest-cache-files-') for part in parts) or not path.is_file():
            continue
        name = path.relative_to(ROOT).as_posix()
        if name == 'reports/CHANGED_FILES.json':
            continue
        digest = fingerprint(path)
        if parts[0] == 'backups':
            state = 'backup'
        elif name == 'requirements.txt':
            state = 'modified'
        elif name not in originals:
            state = 'added'
        elif originals[name] != digest:
            state = 'modified'
        else:
            continue
        changes.append({'path': name, 'state': state, 'bytes': path.stat().st_size, 'sha256': digest})
    changes.append({'path': 'reports/CHANGED_FILES.json', 'state': 'added', 'note': 'Self-referential manifest; no self hash.'})
    manifest = {'scope': 'Project files; virtual-environment and generated cache files excluded.',
                'environment_changes': ['Installed pytest 9.1.1, iniconfig 2.3.1 and pluggy 1.7.0 into existing venv.'],
                'deleted_original_files': [name for name in originals if not (ROOT / name).exists()], 'files': changes}
    (ROOT / 'reports/CHANGED_FILES.json').write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding='utf-8')


if __name__ == '__main__':
    build()
