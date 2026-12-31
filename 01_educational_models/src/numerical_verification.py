"""Narrow, auditable reference calculations, never arbitrary text evaluation."""
import math
import re

from math_support import polynomial_expression, safe_expression

NUMBER = r'[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?'


def bounded_result(kind, expected, unit):
    if not math.isfinite(expected) or abs(expected) > 1e15:
        return None
    return {'kind': kind, 'expected': expected, 'unit': unit}


def reference_calculation(question):
    text = question.strip()
    direct = re.fullmatch(r'(?:what is|calculate|compute|evaluate)\s+(.+?)[?.]?\s*', text, re.I)
    if direct:
        expression = direct[1].rstrip('?. ').lower()
        for words, symbol in [('multiplied by', '*'), ('multiplied', '*'), ('divided by', '/'), ('plus', '+'), ('minus', '-')]:
            expression = expression.replace(words, symbol)
        if re.fullmatch(r'[\d\s+*/().^\-]+', expression):
            try:
                return {'kind': 'arithmetic', 'expected': float(safe_expression(expression)), 'unit': '', 'expression': expression}
            except (ValueError, SyntaxError, ZeroDivisionError, OverflowError):
                pass
    # Only explicit net force, one scalar force and one mass; no guessed forces.
    changing = re.search(r'\b(chang\w*|increas\w*|decreas\w*|vari\w*|angle|component|inclined|time|initial|final|average|relativ\w*)\b', text, re.I)
    if re.search(r'\bacceleration\b', text, re.I) and re.search(r'\bnet force\b', text, re.I) and not changing:
        force = re.findall(r'(' + NUMBER + r')\s*N\b', text)
        mass = re.findall(r'(' + NUMBER + r')\s*kg\b', text, re.I)
        if len(force) == len(mass) == 1 and len(re.findall(NUMBER, text)) == 2 and float(mass[0]) > 0:
            return bounded_result('net force / mass', float(force[0]) / float(mass[0]), 'm/s^2')
    if re.search(r'\bmolarity\b', text, re.I) and not re.search(r'\b(mix|dilut|react|dissociat|solvent|water)', text, re.I):
        amount = re.findall(r'(' + NUMBER + r')\s*(?:mol|moles)\b', text, re.I)
        volume = re.findall(r'(' + NUMBER + r')\s*(mL|L|litres?|liters?)\b', text, re.I)
        if len(amount) == len(volume) == 1 and len(re.findall(NUMBER, text)) == 2:
            value, unit = volume[0]
            litres = float(value) / 1000 if unit.lower() == 'ml' else float(value)
            if litres > 0 and float(amount[0]) >= 0:
                return bounded_result('amount / solution volume', float(amount[0]) / litres, 'mol/L')
    # Explicit rest-to-bottom translational gravity problems only. Do not infer
    # rolling, springs, added work, unknown g or a missing vertical height.
    if (re.search(r'\b(?:frictionless|without friction|smooth)\b', text, re.I)
            and re.search(r'\b(?:starts?|released|initially)\s+(?:from\s+|at\s+)?rest\b', text, re.I)
            and re.search(r'\bspeed\b', text, re.I) and re.search(r'\bbottom\b', text, re.I)
            and not re.search(r'roll|rotat|spring|pulley|colli|resistan|applied|work done|initial speed', text, re.I)):
        height = re.findall(r'(?:vertical\s+)?height\s*(?:of|=)?\s*(' + NUMBER + r')\s*m\b(?!\s*/)', text, re.I)
        gravity = re.findall(r'\bg\s*=\s*(' + NUMBER + r')\s*m\s*/\s*s\s*(?:\^\s*2|²)', text, re.I)
        if len(height) == len(gravity) == 1:
            h, g = float(height[0]), float(gravity[0])
            if 0 <= h <= 1e6 and 0 < g <= 1e4:
                result = bounded_result('translational gravitational energy from rest', math.sqrt(2*g*h), 'm/s')
                if result:
                    result.update(height_m=h, gravity_m_s2=g, expression='v = sqrt(2*g*h)', rel_tol=.001)
                    return result
    integral = re.fullmatch(r'(?:evaluate|calculate|find)\s+(?:the\s+)?definite integral of\s+(.+?)\s+from\s+(?:x\s*=\s*)?(' + NUMBER + r')\s+to\s+(?:x\s*=\s*)?(' + NUMBER + r')[.?]?\s*', text, re.I)
    if integral:
        try:
            import sympy as sp
            expr = polynomial_expression(integral[1])
            low, high = sp.Rational(integral[2]), sp.Rational(integral[3])
            if abs(float(low)) <= 1e6 and abs(float(high)) <= 1e6:
                value = sp.integrate(expr, (sp.Symbol('x'), low, high))
                if abs(float(value)) <= 1e15:
                    return {'kind': 'definite polynomial integral', 'expected': float(value), 'exact': str(value), 'unit': ''}
        except (ValueError, SyntaxError, TypeError, ZeroDivisionError, OverflowError):
            pass
    return None


def check_scalar_final(reference, final_answer):
    if reference is None:
        return {'checked': False, 'reason': 'No supported unambiguous scalar calculation was recognized.'}
    # An exact fractional final value is common for integrals and arithmetic.
    value_text = final_answer.rsplit('=', 1)[-1].strip().strip('$').strip().rstrip('. ')
    fraction = re.fullmatch(r'\\frac\{(' + NUMBER + r')\}\{(' + NUMBER + r')\}', value_text)
    if fraction is None:
        # A single exact rational is a scalar too. Do not mine a ratio, a list
        # of results or arbitrary surrounding prose for a convenient number.
        fraction = re.fullmatch(r'(' + NUMBER + r')\s*/\s*(' + NUMBER + r')', value_text)
    if fraction:
        if float(fraction[2]) == 0:
            return {'checked': False, 'reason': 'Final fraction has a zero denominator.'}
        actual = float(fraction[1]) / float(fraction[2])
    else:
        # Remove conventional unit exponents before reading a scalar value.
        value_text = re.sub(r'(?<=s)\s*\^\s*\{?[-+]?\d+\}?|[²³]', '', value_text)
        values = re.findall(r'(?<![\w^.+-])' + NUMBER + r'(?![\w.])', value_text)
        if len(values) != 1:
            return {'checked': False, 'expected': reference['expected'], 'reason': 'The final response does not contain exactly one identifiable scalar.'}
        actual = float(values[0])
    if not math.isfinite(actual):
        return {'checked': False, 'reason': 'Final scalar exceeds finite checking limits.'}
    expected = reference['expected']
    return {'checked': True, 'kind': reference['kind'] + ' value check', 'valid': math.isclose(actual, expected, rel_tol=reference.get('rel_tol',1e-5), abs_tol=1e-8),
            'expected': expected, 'actual': actual, 'expected_unit': reference['unit'],
            'coverage': 'Numerical value only; units and the complete reasoning are not certified.'}
