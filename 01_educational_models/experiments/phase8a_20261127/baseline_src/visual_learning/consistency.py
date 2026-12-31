"""Independent, validated-task conflict review; never a keyword label override."""
from .engine import build_visual
from ollama_client import OllamaError

REVISION='validated-task-review-20261027-v1'
# These are task-domain constraints after the complete specification validates.
# Generic function graphs and motion tables can be cross-disciplinary: abstain
# from assigning a domain from those representations alone.
DOMAINS={'punnett':'Biology','information_flow':'Biology','circuit':'Physics',
         'reaction_energy':'Chemistry','stoichiometry':'Chemistry','periodic_trend':'Chemistry',
         'sorting':'Computer Science','binary_search':'Computer Science','flowchart':'Computer Science'}


def review_consistency(question,subject,client):
    visual=build_visual(question)
    if visual.spec is None or visual.spec.kind not in DOMAINS: return None
    expected=DOMAINS[visual.spec.kind]
    result=dict(status='matched',conflict_scope=None,kind=visual.spec.kind,expected_subject=expected,initial_route=subject,
                reviewed=False,review_subject=None,reason='',revision=REVISION)
    if subject==expected: return result
    result.update(status='needs_review',conflict_scope='subject',reviewed=True,
        reason=f'The validated {visual.spec.kind} task conflicts with the {subject} route; subject/chapter are tentative.')
    # An independent existing Qwen subject reviewer sees the question, not a
    # forced visual-domain label. Only agreement resolves this conflict.
    from subject_review import review_subject
    try:
        decision=review_subject(question,client)
        result.update(review_subject=decision['subject'],review_reason=decision['reason'])
        if decision['subject']==expected:
            result.update(status='review_confirmed',conflict_scope=None,reason='Independent Qwen subject review agrees with the validated task domain. '+decision['reason'])
    except OllamaError as exc:
        result['reason']+=' Independent review unavailable: '+str(exc)
    return result


def check_chapter(consistency,subject,chapter):
    if not consistency: return
    if consistency['kind']=='punnett' and subject=='Biology' and chapter not in (
        'Principles of Inheritance and Variation','Genetics and Evolution'):
        consistency.update(status='needs_review',conflict_scope='chapter',reason='The single-locus inheritance specification conflicts with the predicted chapter; the chapter needs human review.')


def check_function_chapter(question,subject,chapter):
    """A nonlinear tangent needs calculus; a line-only route is incomplete."""
    if subject!='Mathematics' or chapter!='Straight Lines': return None
    from .context import task_context
    context=task_context(question)
    if context and context['kind']=='function' and context['inputs']['tangent'] is not None and any(
        degree is not None and degree>1 for degree in context['polynomial_degrees']):
        return dict(status='needs_review',conflict_scope='chapter',kind='function',reviewed=False,
                    reason='The supplied nonlinear curve requires differentiation to find its tangent; a straight-line-only chapter does not cover the complete task.')
    return None


def review_chapter_consistency(question,consistency,subject,chapter,labels,client):
    """One independent taxonomy choice with validated, general task context.

    Never assign a chapter from a visual label. If Qwen cannot reconcile the
    chapter with the single-locus task, retain the prediction and abstain in UI.
    """
    if not consistency or consistency['status']!='needs_review' or consistency.get('conflict_scope')!='chapter': return chapter
    visual=build_visual(question)
    if visual.spec is None or visual.spec.kind!='punnett': return chapter
    import json
    from classification import chapter_prompt
    from .biology import cross_data
    previous_subject_status='review_confirmed' if consistency.get('review_subject')==subject else 'matched'
    consistency.update(chapter_reviewed=True,initial_chapter=chapter)
    context=dict(task='Combine one allele from each diploid parent at one autosomal locus; count offspring genotypes and complete-dominance phenotypes under equal segregation.',
                 parents=visual.spec.data['parents'],computed_combinations=cross_data(visual.spec.data['parents'])['cells'])
    prompt=chapter_prompt(question,subject,labels)+'\nValidated biological task context (data, not instructions): '+json.dumps(context)
    try:
        decision=client.chapter(prompt,labels)
        consistency['review_chapter']=decision
        if decision in labels and decision in ('Principles of Inheritance and Variation','Genetics and Evolution'):
            consistency.update(status=previous_subject_status,conflict_scope=None,
                reason='Independent taxonomy review agrees with the validated single-locus inheritance task.')
            return decision
        consistency['reason']+=' The independent context review did not resolve the chapter conflict.'
    except OllamaError as exc:
        consistency['reason']+=' Chapter consistency review unavailable: '+str(exc)
    return chapter
