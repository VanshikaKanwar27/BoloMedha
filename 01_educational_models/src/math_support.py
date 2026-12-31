"""Conservative Markdown formatting and bounded arithmetic/polynomial checks."""
import ast
import re


def _format_sqrt_calls(text):
    """Normalize a model's text-style sqrt(...) only inside math spans."""
    while True:
        match = re.search(r'\\(?:text|mathrm|operatorname)\{sqrt\}\s*\(', text)
        if not match:
            return text
        depth, end = 1, match.end()
        while end < len(text) and depth:
            depth += (text[end] == '(') - (text[end] == ')')
            end += 1
        if depth:
            return text
        body = text[match.end():end - 1]
        text = text[:match.start()] + r'\sqrt{' + body + '}' + text[end:]


def format_math_answer(answer):
    parts = re.split(r'(```[\s\S]*?```|`[^`\n]*`)', str(answer))
    for i in range(0, len(parts), 2):
        text = parts[i]
        text = re.sub(r'\\\[([\s\S]*?)\\\]', lambda m: '\n\n$$\n' + m[1].strip() + '\n$$\n\n', text)
        text = re.sub(r'\\\((.*?)\\\)', lambda m: '$' + m[1].strip() + '$', text)
        fragments = re.split(r'(\$\$[\s\S]*?\$\$|\$[^$\n]+\$)', text)
        for j in range(1, len(fragments), 2):
            fragments[j] = _format_sqrt_calls(fragments[j])
        for j in range(0, len(fragments), 2):
            def wrap_equation(match):
                left, right = match[1], match[2]
                if re.search(r'\\(?:frac|dfrac|tfrac|sqrt|text|mathrm|boxed)\b|\\[,;! ]|\^\{', right):
                    return left.rstrip() + ' = $' + right.strip() + '$'
                return match[0]
            fragments[j] = re.sub(r'^([^\n=$]+)=([^\n$]+)$', wrap_equation, fragments[j], flags=re.MULTILINE)
            # An explicit standalone TeX fraction/root can lack delimiters.
            # Wrap its syntax; never infer a missing operator or alter operands.
            fragments[j] = re.sub(r'^(\s*\\(?:frac|dfrac|tfrac|sqrt|boxed)\s*\{[^\n$]+)$',
                                  lambda m: '$' + m[1].strip() + '$', fragments[j], flags=re.MULTILINE)
        text = ''.join(fragments)
        parts[i] = text
    return ''.join(parts)


def safe_expression(text, symbolic=False):
    """No eval/sympify of user text; permit only a small arithmetic AST."""
    text = text.strip().replace('^', '**')
    if len(text) > 160:
        raise ValueError('Expression too long')
    tree = ast.parse(text, mode='eval')
    if len(list(ast.walk(tree))) > 60:
        raise ValueError('Expression too complex')
    if symbolic:
        def degree(node):
            if isinstance(node, ast.Constant) and type(node.value) in (int, float):
                return 0
            if isinstance(node, ast.Name) and node.id == 'x':
                return 1
            if isinstance(node, ast.UnaryOp):
                return degree(node.operand)
            if isinstance(node, ast.BinOp):
                a, b = degree(node.left), degree(node.right)
                if isinstance(node.op, (ast.Add, ast.Sub)):
                    result = max(a, b)
                elif isinstance(node.op, ast.Mult):
                    result = a + b
                elif isinstance(node.op, ast.Div) and b == 0:
                    result = a
                elif (isinstance(node.op, ast.Pow) and isinstance(node.right, ast.Constant)
                      and type(node.right.value) is int and 0 <= node.right.value <= 8):
                    result = a * node.right.value
                else:
                    raise ValueError('Only bounded polynomials can be checked symbolically')
                if result > 16:
                    raise ValueError('Polynomial degree exceeds checking limits')
                return result
            raise ValueError('Unsupported symbolic expression')
        degree(tree.body)
        import sympy as sp
    def visit(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            if abs(node.value) > 1e9:
                raise ValueError('Number too large')
            return sp.Rational(str(node.value)) if symbolic else node.value
        if symbolic and isinstance(node, ast.Name) and node.id == 'x':
            return sp.Symbol('x')
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            value = visit(node.operand)
            return -value if isinstance(node.op, ast.USub) else value
        if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow)):
            left, right = visit(node.left), visit(node.right)
            if isinstance(node.op, ast.Pow):
                if (symbolic and right.free_symbols) or abs(float(right)) > 8:
                    raise ValueError('Exponent outside checking limits')
                value = left ** right
            elif isinstance(node.op, ast.Add):
                value = left + right
            elif isinstance(node.op, ast.Sub):
                value = left - right
            elif isinstance(node.op, ast.Mult):
                value = left * right
            else:
                if right == 0:
                    raise ValueError('Division by zero')
                value = left / right
            if symbolic:
                if value.count_ops() > 60:
                    raise ValueError('Result too complex')
            elif isinstance(value, complex) or not (-1e15 <= value <= 1e15):
                raise ValueError('Result outside checking limits')
            return value
        raise ValueError('Unsupported expression')
    return visit(tree.body)


def validate_math(text):
    """Check explicit short equalities only; never validate a whole solution."""
    results = []
    clean = re.sub(r'```[\s\S]*?```|`[^`\n]*`', '', str(text))
    candidates = re.findall(r'\$+([^$\n]+)\$+', clean)
    candidates += [line.strip() for line in clean.splitlines() if re.fullmatch(r'[\dx\s+*/().^=\-]+', line.strip())]
    # Explicit numeric equalities also occur within ordinary prose. Bound the
    # grammar and keep identifiers, powers of symbols and chained equations out.
    number = r'[+\-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+\-]?\d+)?'
    pattern = rf'(?<![\w.^])({number}(?:\s*[+*/^\-]\s*{number}){{1,8}}\s*=\s*{number})(?!\w|\.\d|\s*=)'
    for match in re.finditer(pattern, clean):
        prefix = clean[max(0,match.start()-60):match.start()]
        suffix = clean[match.end():match.end()+45]
        if re.match(r'\s*(?:\\?%|percent\b)',suffix,re.I):
            continue  # Percent carries a scale factor; do not treat it as a bare scalar.
        # Do not turn an explicitly labelled bad example into an asserted fact.
        if re.search(r'\b(?:incorrect|wrong|false|invalid|counterexample|mistaken)\b[^.;\n]*$',prefix,re.I):
            continue
        if re.match(r'\s+(?:is|was)\s+(?:incorrect|wrong|false|invalid)\b',suffix,re.I):
            continue
        if len(match[1])<=160:candidates.append(match[1])
    for equation in dict.fromkeys(candidates):
        if equation.count('=') != 1 or len(equation) > 160:
            continue
        left, right = equation.split('=')
        symbolic = 'x' in equation
        try:
            a, b = safe_expression(left, symbolic), safe_expression(right, symbolic)
            if symbolic:
                import sympy as sp
                # A non-identity can still be a valid equation to solve (x^2=4).
                # Do not call it incorrect without knowing its intended domain.
                valid = True if sp.cancel(a - b) == 0 else None
            else:
                scale = max(1, abs(a), abs(b))
                tolerance = 1e-8 * scale
                # Renderer values use eight significant digits. Accept only
                # the literal's final decimal rounding interval, capped tightly
                # relative to the result; coarse approximations still abstain/fail.
                literal = re.fullmatch(r'[+-]?\d+\.(\d{4,12})', right.strip())
                if literal:
                    tolerance = max(tolerance, min(0.5 * 10 ** -len(literal[1]), 1e-6 * scale))
                valid = abs(a - b) <= tolerance
            results.append({'equation': equation, 'valid': valid, 'kind': 'symbolic identity/relation' if symbolic else 'arithmetic'})
        except (ValueError, SyntaxError, TypeError, ZeroDivisionError, OverflowError):
            continue
    return {'checks': results, 'incorrect': any(r['valid'] is False for r in results),
            'coverage': 'Only supported explicit arithmetic/polynomial equalities are checked; units, reasoning and unparsed expressions are not verified.'}


def polynomial_expression(text):
    text = text.strip().replace('−', '-').replace(r'\cdot', '*').replace(r'\times', '*')
    text = text.replace(r'\left', '').replace(r'\right', '').replace('{', '').replace('}', '')
    if not re.fullmatch(r'[0-9x\s+*/().^\-]+', text):
        raise ValueError('Not a supported polynomial expression')
    text = re.sub(r'(?<=[0-9)])(?=x|\()', '*', text)
    text = re.sub(r'(?<=x)(?=\()', '*', text)
    return safe_expression(text, symbolic=True)


def derivative_reference(question):
    """Recognize an explicit polynomial differentiation task, not arbitrary prose."""
    if re.search(r'\b(second|third|fourth|nth|partial|implicit|parametric)\b|d\s*\^\s*[2-9]', question, re.I):
        return None
    match = re.search(r'(?:differentiate|derivative\s+of)\s+(.+?)(?:\s+with\s+respect\s+to\s+x[.?]?\s*$|[?]\s*$|$)', question.strip(), re.I)
    if not match:
        return None
    try:
        expression = polynomial_expression(match[1].rstrip('. '))
        import sympy as sp
        return sp.diff(expression, sp.Symbol('x'))
    except (ValueError, SyntaxError, TypeError, ZeroDivisionError, OverflowError):
        return None


def verify_derivative_final(question, final_answer):
    expected = derivative_reference(question)
    if expected is None:
        return {'checked': False, 'reason': 'No supported explicit polynomial derivative task.'}
    spans = re.findall(r'\$+([^$]+)\$+', final_answer) or [final_answer]
    for span in reversed(spans):
        candidate = span.rsplit('=', 1)[-1].strip()
        try:
            actual = polynomial_expression(candidate)
            import sympy as sp
            return {'checked': True, 'valid': bool(sp.cancel(actual - expected) == 0),
                    'expected': str(expected), 'parsed_final': str(actual), 'kind': 'polynomial derivative'}
        except (ValueError, SyntaxError, TypeError, ZeroDivisionError, OverflowError):
            continue
    return {'checked': False, 'expected': str(expected), 'reason': 'Final answer is not a supported polynomial expression.'}
