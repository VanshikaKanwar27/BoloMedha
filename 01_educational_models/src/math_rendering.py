"""Split explicit math from Markdown without interpreting mathematical meaning.

LaTeX is passed intact to Streamlit's native renderer. Code, links, ordinary
prose and escaped dollar signs remain Markdown. No division signs are guessed.
"""
import re

from math_support import format_math_answer


def math_segments(text):
    text = format_math_answer(text)
    # Code is an opaque token so dollars/backslashes within programs survive.
    token = re.compile(r'```[\s\S]*?```|`[^`\n]*`|(?<!\\)\$\$[\s\S]*?(?<!\\)\$\$|(?<![\\$])\$(?!\$)(?:\\.|[^$\n])+(?<!\\)\$(?!\$)')
    segments, start = [], 0
    for match in token.finditer(text):
        value = match[0]
        if value.startswith('`'):
            continue
        if match.start() > start:
            segments.append(('markdown', text[start:match.start()]))
        delimiter = 2 if value.startswith('$$') else 1
        segments.append(('latex', value[delimiter:-delimiter].strip()))
        start = match.end()
    if start < len(text):
        segments.append(('markdown', text[start:]))
    return [(kind, value) for kind, value in segments if value.strip()]


def render_math(text, surface):
    """Display equations natively; keep short inline symbols in their sentence."""
    parts, paragraph = math_segments(text), ''
    for index, (kind, value) in enumerate(parts):
        block = kind == 'latex' and (len(parts) == 1 or '=' in value or
                    re.search(r'\\(?:frac|dfrac|tfrac|sqrt|int|sum|prod|begin)\b', value))
        if block:
            if paragraph.strip():
                surface.markdown(paragraph)
            paragraph = ''
            # Keep sentence punctuation beside the display equation rather than
            # creating a paragraph containing just a full stop.
            if index + 1 < len(parts) and parts[index + 1][0] == 'markdown':
                punctuation = re.match(r'^([.,;:!?])(?=\s|$)', parts[index + 1][1])
                if punctuation:
                    value += r'\text{' + punctuation[1] + '}'
                    parts[index + 1] = ('markdown', parts[index + 1][1][1:])
            surface.latex(value)
        else:
            paragraph += '$' + value + '$' if kind == 'latex' else value
    if paragraph.strip():
        surface.markdown(paragraph)


def difficulty_summary(label):
    # Presentation only: never changes the predicted label or stored reasoning.
    return {
        'Easy': 'Usually needs a familiar concept and a few direct steps.',
        'Moderate': 'Usually needs several linked steps or an application of a concept.',
        'Tough': 'Usually needs multiple concepts, a derivation or extended reasoning.',
    }.get(label, 'Difficulty is an estimate; check the full reasoning under prediction details.')
