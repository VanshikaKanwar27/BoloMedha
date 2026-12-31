
"""One-click state transitions, independent of Streamlit and safe on reruns."""
import time

from classification import validate_question

# Bump when answer correctness changes; retain classification while invalidating
# results produced before the current answer implementation.
ANSWER_RESULT_REVISION = 'universal-visual-learning-v3'


def reset_workflow(state):
    """Clear current and legacy result keys; callable from a widget callback."""
    for key in ('workflow_result', 'workflow_busy', 'last_classification', 'generated_answer'):
        state.pop(key, None)
    state['question_input'] = ''


def clear_stale(state, question, classification_revision=None, answer_context_revision=None):
    result = state.get('workflow_result')
    if result and result['question'] != question.strip():
        state.pop('workflow_result', None)
    elif result and classification_revision is not None and result.get('classification_revision') != classification_revision:
        # A routing policy change invalidates both the old classification and
        # its conditioned answer. The independent Phase 1 answer revision below
        # continues to retain classification for answer-only changes.
        state.pop('workflow_result', None)
    elif result and result.get('answer') is not None and (
        result.get('answer_revision') != ANSWER_RESULT_REVISION or
        answer_context_revision is not None and
        result.get('answer_context_revision') != answer_context_revision
    ):
        result.update(answer=None, error=None)
        result.pop('generation_ms', None)


def needs_classification_retry(info):
    if info is None or info.get('chapter') == 'Uncertain chapter':
        return True
    return any(
        'fallback' in info.get(key, '').casefold()
        for key in ('chapter_method', 'difficulty_method')
    )


def run_workflow(
    question, classifier, answer_fn, state, progress=None, *,
    classification_revision=None, classifier_factory=None,
    answer_context_revision=None, universal=False
):
    question = validate_question(question)
    clear_stale(state, question, classification_revision, answer_context_revision)
    previous = state.get('workflow_result')

    if previous and previous.get('answer') is not None:
        return previous
    if state.get('workflow_busy'):
        return previous

    owner = state.get('_security_owner')
    state['workflow_busy'] = True
    result = previous or {
        'question': question,
        'classification': None,
        'answer': None,
        'error': None
    }
    state['workflow_result'] = result

    if classification_revision is not None:
        result['classification_revision'] = classification_revision
    if answer_context_revision is not None:
        result['answer_context_revision'] = answer_context_revision

    result['error'] = None

    try:
        # Apply missing-information checks before either workflow starts.
        from answer_preflight import preflight_answer
        notice = preflight_answer(question)

        if notice is not None:
            result.update(
                classification=None,
                answer=notice,
                answer_revision=ANSWER_RESULT_REVISION,
                generation_ms=0
            )
            return result

        if universal:
            if progress:
                progress('Generating the tutor response…')

            start = time.perf_counter()
            candidate = answer_fn(question)

            from beta_security import beta_enabled, session_expired
            if (
                state.get('_security_owner') != owner or
                beta_enabled() and session_expired(state)
            ):
                from beta_security import SecurityError
                raise SecurityError('The session changed; submit the question again.')

            result.update(
                answer=candidate,
                answer_revision=ANSWER_RESULT_REVISION,
                generation_ms=(time.perf_counter() - start) * 1000
            )
            return result

        if progress:
            progress('Identifying the subject, chapter and difficulty…')

        if needs_classification_retry(result['classification']):
            if classifier_factory is not None:
                classifier = classifier_factory()
            result['classification'] = classifier.classify(question)

        info = result['classification']

        if progress:
            progress('Generating the explanation, solution and final answer…')

        start = time.perf_counter()
        conflicted = info.get('visual_consistency', {}).get('status') == 'needs_review'
        uncertain = info.get('routing_uncertainty', {})
        subject_conflict = (
            uncertain.get('subject', False) or
            conflicted and info['visual_consistency'].get('conflict_scope', 'subject') == 'subject'
        )

        candidate = answer_fn(
            question,
            'General' if subject_conflict else info['subject'],
            'Uncertain chapter' if conflicted or uncertain.get('chapter', False) else info['chapter'],
            info['difficulty']
        )

        from beta_security import beta_enabled, session_expired
        if (
            state.get('_security_owner') != owner or
            beta_enabled() and session_expired(state)
        ):
            from beta_security import SecurityError
            raise SecurityError('The session changed; submit the question again.')

        result['answer'] = candidate
        result['answer_revision'] = ANSWER_RESULT_REVISION
        result['generation_ms'] = (time.perf_counter() - start) * 1000

    except Exception as exc:
        from app_security import safe_error
        result['error'] = safe_error(exc)

    finally:
        state['workflow_busy'] = False

    return result
