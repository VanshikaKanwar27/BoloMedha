"""Structured answer parsing and deterministic formatting."""
import re
from branding import NAME
from math_support import format_math_answer, validate_math
from ollama_client import OllamaError, parse_json_object
from question_tasks import normalize_final

STATUSES = ('ok', 'uncertain', 'insufficient_information', 'out_of_scope')


def normalize_uncertainty(text):
    """Remove only standalone model placeholders, never meaningful caveats."""
    if re.fullmatch(r'\s*(?:none|null|n/?a|not applicable|no uncertainty)\s*[.!]?\s*',text,re.I):
        return ''
    return text.strip()


def remove_model_images(text):
    """Only app-generated images are displayed; ordinary citation links stay."""
    replacement='[External/generated image omitted; use the validated local visual when available.]'
    cleaned=re.sub(r'!\[[^\]]*\]\([^\n]*?\)',replacement,text)
    cleaned=re.sub(r'!\[[^\]]*\](?:\[[^\]]*\])?',replacement,cleaned)
    cleaned=re.sub(r'<img\b[^>]*>',replacement,cleaned,flags=re.I)
    def url(match):
        value=match[0]
        image=bool(re.search(r'codecogs\.|quicklatex\.|latex\.[^/]+/|\.(?:png|jpe?g|gif|svg|webp)(?:[?/#]|$)',value,re.I))
        return replacement if image else value
    return re.sub(r'https?://[^\s<>]+',url,cleaned)


def generated_links(answer):
    """Identify response links without fetching them or implying source support."""
    text='\n'.join([answer['concept'],*answer['steps'],answer['final_answer'],*answer.get('outputs',{}).values()])
    text=re.sub(r'```[\s\S]*?```|`[^`\n]*`','',text)
    return sorted({url.rstrip('.,;:!?') for url in re.findall(r'https?://[^\s<>\])]{1,2048}',text)})[:16]


def repair_math_json(text):
    """Repair singly escaped LaTeX only inside explicit math in JSON strings.

    JSON interprets a model's single-backslash \\frac as a form feed and \\text
    as a tab. Repair before decoding; already doubled escapes stay unchanged.
    Ordinary JSON newlines, prose, and fenced/inline code retain their escapes.
    """
    if not isinstance(text, str):
        return text
    commands = ('frac|dfrac|tfrac|text|mathrm|mathbf|mathit|mathbb|sqrt|cdot|times|div|'
                'left|right|boxed|begin|end|alpha|beta|gamma|delta|theta|lambda|mu|pi|rho|'
                'sigma|tau|phi|omega|nu|nabla|infty|int|sum|prod|partial|sin|cos|tan|log|ln|'
                'exp|approx|equiv|leq|geq|neq|ne|rightarrow|rangle|implies|binom|overline|vec|hat|quad|qquad|'
                'operatorname|Delta|Gamma|Theta|Lambda|Sigma|Phi|Omega')
    pattern = re.compile(r'(?<!\\)\\(' + commands + r')\b')
    brace_command = re.compile(r'(?<!\\)\\(frac|dfrac|tfrac|text|mathrm|mathbf|mathit|mathbb|sqrt|boxed|operatorname)\b(?=\s*\{)')
    def string_token(match):
        token = match[0]
        parts = re.split(r'(```[\s\S]*?```|`[^`]*`)', token)
        for i in range(0, len(parts), 2):
            # Normalize single-backslash delimiters to valid JSON escapes first.
            part = re.sub(r'(?<!\\)\\([\[\]()])', lambda m: '\\\\' + m[1], parts[i])
            # Strong LaTeX signatures also occur when the model omits $...$.
            part = brace_command.sub(lambda m: '\\\\' + m[1], part)
            part = re.sub(r'\$+([\s\S]*?)\$+|\\\\\([\s\S]*?\\\\\)|\\\\\[[\s\S]*?\\\\\]',
                          lambda m: pattern.sub(lambda c: '\\\\' + c[1], m[0]), part)
            parts[i] = part
        return ''.join(parts)
    return re.sub(r'"(?:\\.|[^"\\])*"', string_token, text)


def parse_answer(text, *, require_steps=True):
    value = parse_json_object(repair_math_json(text))
    try:
        value['final_answer'] = normalize_final(value.get('final_answer'))
    except ValueError as exc:
        raise OllamaError(str(exc)) from exc
    for key in ('concept', 'final_answer', 'uncertainty'):
        if not isinstance(value.get(key), str):
            raise OllamaError(f'Answer response is missing the text field {key}.')
    steps = value.get('steps')
    if not isinstance(steps, list) or not all(isinstance(step, str) and step.strip() for step in steps):
        raise OllamaError('Answer steps must be a list of non-empty strings.')
    for key in ('concept', 'final_answer', 'uncertainty'):
        value[key] = value[key].replace('\r\n', '\n')
    steps = [step.replace('\r\n', '\n') for step in steps]
    value['steps'] = steps
    if any(re.search(r'[\x00-\x08\x0b-\x1f]', item)
           for item in [value['concept'], value['final_answer'], value['uncertainty'], *steps]):
        raise OllamaError('Answer contains unescaped control characters in math or text. Please retry.')
    if value.get('status') not in STATUSES or not value['final_answer'].strip():
        raise OllamaError('Answer response has an invalid status or empty final answer.')
    if value['status'] == 'ok' and (not value['concept'].strip() or require_steps and not steps):
        raise OllamaError('A complete answer must contain a concept and solution steps.')
    result = {key: value[key] for key in ('concept', 'steps', 'final_answer', 'uncertainty', 'status')}
    if 'citations' in value:
        citations=value['citations']
        if not isinstance(citations,list) or len(citations)>3 or not all(isinstance(c,str) and re.fullmatch(r'R[1-3]',c) for c in citations) or len(citations)!=len(set(citations)):
            raise OllamaError('Citation identifiers must be a distinct bounded list of retrieved IDs.')
        result['citations']=citations
    if 'outputs' in value:
        outputs = value['outputs']
        if not isinstance(outputs, dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in outputs.items()):
            raise OllamaError('Requested outputs must be an object of text results.')
        if any(re.search(r'[\x00-\x08\x0b-\x1f]', v) for v in outputs.values()):
            raise OllamaError('Requested outputs contain unescaped control characters.')
        result['outputs'] = outputs
    result['uncertainty']=normalize_uncertainty(result['uncertainty'])
    removed=False
    for key in ('concept','final_answer','uncertainty'):
        safe=remove_model_images(result[key]); removed=removed or safe!=result[key]; result[key]=safe
    safe_steps=[remove_model_images(s) for s in result['steps']]
    removed=removed or safe_steps!=result['steps']; result['steps']=safe_steps
    if 'outputs' in result:
        safe_outputs={k:remove_model_images(v) for k,v in result['outputs'].items()}
        removed=removed or safe_outputs!=result['outputs']; result['outputs']=safe_outputs
    result['presentation_safety']={'issues':[{'code':'external_image','message':'Use the validated local diagram; do not insert model-generated external image links.'}] if removed else []}
    result['unverified_source_links']=generated_links(result)
    # A refusal must not be displayed as a successful educational solution just
    # because the model used "ok" in its status field. This reconciles its own
    # explicit response; it is not an independent out-of-domain detector.
    refusal = re.search(r'^(?:the|this|your)\s+(?:request|question)\b[\s\S]{0,350}?(?:not\s+(?:a\s+)?(?:valid\s+)?(?:request\s+for\s+)?educational|outside[\s\S]{0,50}(?:scope|subjects))', result['final_answer'], re.I)
    if result['status'] == 'ok' and refusal:
        result['status'] = 'out_of_scope'
        result['uncertainty'] = result['uncertainty'] or 'The generated response explicitly declines a request outside the educational scope.'
    result['markdown'] = answer_markdown(result)
    result['math_validation'] = validate_math(result['markdown'])
    if result['math_validation']['incorrect']:
        result['status'] = 'uncertain'
        result['uncertainty'] = (result['uncertainty'] + ' A deterministic check detected an incorrect equation; verify the solution.').strip()
        result['markdown'] = answer_markdown(result)
    return result


def notice_answer(status, message):
    if status not in ('out_of_scope', 'insufficient_information'):
        raise ValueError('Notice status must describe scope or missing information.')
    result = {'concept': 'This request needs clarification.' if status == 'insufficient_information' else NAME + ' supports educational questions in five subjects.',
              'steps': ['Provide a complete educational question, including relevant values and context.'],
              'final_answer': message, 'uncertainty': message, 'status': status}
    result['markdown'] = answer_markdown(result)
    result['math_validation'] = validate_math(result['markdown'])
    return result


def answer_markdown(result):
    steps = '\n\n'.join(f'{i}. {step}' for i, step in enumerate(result['steps'], 1))
    content = f"### Concept\n\n{result['concept']}\n\n### Step-by-step solution\n\n{steps}\n\n### Final answer\n\n{result['final_answer']}"
    if result['uncertainty']:
        content += '\n\n**Uncertainty:** ' + result['uncertainty']
    if result.get('verified_reference'):
        content += '\n\n### Verified reference — supported cross only\n\n' + result['verified_reference']['scope'] + '\n\n' + result['verified_reference']['final_answer']
    if result.get('rejected_draft'):
        content += '\n\nThe invalid generated draft is stored separately; it is not the final solution.'
    if result.get('reference_notes'):
        sources = {source['url']: source['title'] for note in result['reference_notes'] for source in note['sources']}
        content += '\n\n### Local reference context\n\n' + '\n'.join(f'- [{title}]({url})' for url, title in sources.items())
        content += '\n\nThese locally stored notes support specific concepts; they do not certify the complete generated answer.'
    return format_math_answer(content)
