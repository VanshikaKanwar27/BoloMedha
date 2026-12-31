"""Conservative checks for clear unsupported requests and incomplete force problems.

These checks cover explicit patterns, not general semantic scope or sufficiency.
Unmatched questions still require the tutor's own scope and uncertainty checks.
"""
import re

from answer_quality import notice_answer


def preflight_answer(question):
    from visual_learning.contracts import visual_input_notice
    missing=visual_input_notice(question)
    if missing is not None: return missing
    if '[image]' in question.casefold():
        return _notice('insufficient_information','There is insufficient information to solve the question without the image details. Provide all diagram labels, values and relationships as text.')
    text = question.casefold().strip()
    text = re.sub(r'\\(?:mathrm|text)\{([^{}]*)\}', r'\1', text).replace('$', '')
    text = re.sub(r'\\[,;! ]', ' ', text)
    # Only standalone geography requests: programming/string manipulation and
    # scientific questions mentioning a place must remain available.
    geography = re.fullmatch(
        r"(?:what(?:'s| is)|name|tell me|which (?:city|place) is)\s+(?:me\s+)?(?:the\s+)?"
        r"(?:capital(?: city)? of|country (?:is|containing)|president of)\s+[a-z .'-]+[?!.]*", text)
    explicit_requests = re.match(
        r"^(?:book (?:me |a |an )?(?:flight|hotel|taxi)|write (?:me )?(?:a )?(?:poem|love letter)|"
        r"(?:what(?:'s| is)|tell me) (?:the )?(?:weather|stock price)\b)", text)
    if geography or explicit_requests:
        return _notice('out_of_scope',
                       'Please ask an educational question in Mathematics, Physics, Chemistry, Biology or Computer Science. This request is outside that scope.')

    asks_acceleration = re.search(r'\b(?:calculate|find|determine|compute)\b.{0,45}\bacceleration\b', text)
    force_problem = re.search(r'\bforce\b', text)
    alternative = re.search(r'\b(?:velocity|speed|time|displacement|free fall|freefall|gravity|gravitational|weight|electric|magnetic|density|volume|derive|symbolic|formula|expression|terms of)\b', text)
    if asks_acceleration and force_problem and not alternative:
        number = r'[-+]?\d+(?:\.\d+)?(?:\s*[eE][-+]?\d+)?\s*'
        has_force = re.search(number + r'(?:n\b|newtons?\b)', text) or re.search(r'\bforce\s+(?:of\s+)?f\b', text)
        has_mass = re.search(number + r'(?:kg\b|kilograms?\b|grams?\b|g\b)', text) or re.search(r'\bmass\s+(?:of\s+)?m\b', text)
        if not has_force or not has_mass:
            missing = ' and '.join(name for present, name in ((has_force, 'net force (with units)'), (has_mass, 'mass (with units)')) if not present)
            return _notice('insufficient_information',
                           'A numerical acceleration cannot be calculated: provide the ' + missing + '. Newton\'s second law gives $a = F_{\\mathrm{net}}/m$. No values have been assumed.')
    return None


def _notice(status, message):
    result = notice_answer(status, message)
    result['quality_repair'] = {'generation_attempts': 0, 'initial_issues': []}
    result['preflight'] = {'matched': True, 'coverage': 'Explicit request patterns only; not a general scope or sufficiency guarantee.'}
    return result
