"""Bounded deterministic checks. Unsupported forms abstain."""
import ast
import operator
import re
from fractions import Fraction

from math_support import validate_math, polynomial_expression, safe_expression
from numerical_verification import reference_calculation, check_scalar_final

NUM = r"[+-]?(?:\d+(?:\.\d+)?|\.\d+)(?:\s*/\s*\d+)?"

def linear_check(question, final):
    import sympy as sp
    matches = re.findall(r"(?<![\w.])([0-9x\s+*/().^−-]*x[0-9x\s+*/().^−-]*)=([0-9x\s+*/().^−-]+)", question)
    if len(matches) != 1:
        return None
    try:
        left, right = matches[0]
        expr = polynomial_expression(left.strip()) - polynomial_expression(right.strip().rstrip("."))
        x = sp.Symbol("x")
        poly = sp.Poly(expr, x)
        if poly.degree() != 1:
            return None
        expected = -poly.nth(0) / poly.nth(1)
        values = re.findall(r"\bx\s*=\s*(" + NUM + r")(?!\w|\.\d)", final)
        if not values:
            return None
        actual = [safe_expression(v.replace(" ", ""), symbolic=True) for v in values]
        a, b = poly.nth(1), poly.nth(0)
        derivation = [
            "Move all terms to the left. $" + sp.latex(poly.as_expr()) + " = 0$.",
            "Isolate the variable term. $" + sp.latex(a*x) + " = " + sp.latex(-b) + "$.",
            "Divide by the nonzero coefficient. $x = " + sp.latex(expected) + "$."
        ]
        return {"kind": "linear equation", "valid": all(sp.simplify(v-expected)==0 for v in actual),
                "expected": str(expected), "derivation": derivation}
    except (ValueError, SyntaxError, TypeError, ZeroDivisionError, OverflowError, sp.PolynomialError):
        return None

def _number(node, env):
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        value = Fraction(str(node.value))
    elif isinstance(node, ast.Name) and node.id in env:
        value = env[node.id]
    elif isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        value = _number(node.operand, env) * (-1 if isinstance(node.op, ast.USub) else 1)
    elif isinstance(node, ast.BinOp) and type(node.op) in (ast.Add, ast.Sub, ast.Mult, ast.Div):
        fn = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}[type(node.op)]
        value = fn(_number(node.left, env), _number(node.right, env))
    else:
        raise ValueError("Unsupported arithmetic expression")
    if abs(value) > 10**9 or value.denominator > 10**9:
        raise ValueError("Arithmetic outside bounds")
    return value

def example_check(question, answer):
    """Interpret only a single arithmetic return expression against user-supplied doctests."""
    examples = re.findall(r"(?m)^\s*>>>\s*(\w+)\(([^()\n]*)\)\s*\n\s*(" + NUM + r")\s*$", question)
    fence = chr(96)*3
    blocks = re.findall(fence + r"(?:python|py)\s*\n([\s\S]*?)" + fence, answer, re.I)
    if not examples or not blocks or len(examples)>10:
        return None
    results = []
    for block in blocks[:3]:
        if len(block)>1500:
            continue
        try:
            tree=ast.parse(block)
            if len(list(ast.walk(tree)))>80 or len(tree.body)!=1:
                continue
            fn=tree.body[0]
            if not isinstance(fn, ast.FunctionDef) or fn.decorator_list or fn.args.defaults or fn.args.kwonlyargs or fn.args.vararg or fn.args.kwarg:
                continue
            if len(fn.body)!=1 or not isinstance(fn.body[0], ast.Return):
                continue
            for name, args, expected in examples:
                if name!=fn.name:
                    continue
                values=[_number(ast.parse(a.strip(), mode="eval").body,{}) for a in args.split(",")] if args.strip() else []
                names=[a.arg for a in fn.args.args]
                if len(values)!=len(names):
                    continue
                actual=_number(fn.body[0].value,dict(zip(names,values)))
                want=_number(ast.parse(expected.replace(" ",""),mode="eval").body,{})
                results.append(actual==want)
        except (ValueError, SyntaxError, TypeError, ZeroDivisionError, OverflowError):
            continue
    return {"kind":"arithmetic function examples","valid":all(results),"cases":len(results)} if results else None

def visual_check(question, answer):
    spec_json=answer.get("learning_plot")
    if not spec_json:
        return None
    try:
        import sympy as sp
        from visual_learning.specs import VisualSpec
        from visual_learning.maths import parse_expression, X
        spec=VisualSpec.from_json(spec_json)
        if spec.kind!="function" or len(spec.data["expressions"])!=1:
            return None
        expr=parse_expression(spec.data["expressions"][0])
        if not expr.is_polynomial(X) or sp.degree(expr,X)!=2:
            return None
        text=" ".join([answer["concept"],*answer["steps"],answer["final_answer"]])
        match=re.search(r"vertex[^().\n]{0,45}\(\s*(" + NUM + r")\s*,\s*(" + NUM + r")\s*\)",text,re.I)
        if not match:
            return None
        x0,y0=(safe_expression(v.replace(" ",""),symbolic=True) for v in match.groups())
        a,b,_=sp.Poly(expr,X).all_coeffs()
        vx=-b/(2*a); vy=expr.subs(X,vx)
        return {"kind":"plot vertex","valid":bool(x0==vx and y0==vy),"expected":str((vx,vy))}
    except (ValueError, TypeError, ImportError, KeyError, OverflowError):
        return None

def factual_consistency_check(text):
    """Check a small set of explicit scientific assertions; abstain on other forms."""
    normalized = text.lower().replace("’", "'")
    issues = []
    if re.search(r"\bwater\b|\bh2o\b", normalized):
        oxygen_positive = r"partial positive(?: charge)? (?:on|at|near) (?:the )?oxygen"
        hydrogen_negative = r"partial negative(?: charges?)? (?:on|at|near) (?:the )?hydrogens?"
        if re.search(oxygen_positive, normalized) or re.search(hydrogen_negative, normalized):
            issues.append({"kind":"water polarity", "valid":False,
                           "detail":"In a water molecule oxygen is partially negative and hydrogen partially positive."})
    for sentence in re.split(r"[.!?\n]", normalized):
        if (re.search(r"(?:consecutive|adjacent) (?:nodes|antinodes)", sentence)
                and re.search(r"\b(?:one|a|1) (?:full )?wavelength\b", sentence)
                and not re.search(r"half|1/2|½|lambda/2", sentence)):
            issues.append({"kind":"standing wave spacing", "valid":False,
                           "detail":"Adjacent nodes or adjacent antinodes are half a wavelength apart in a simple standing wave."})
    for sentence in re.split(r"[.!?\n]", normalized):
        if (re.search(r"wavelengths? of (?:the )?harmonics", sentence)
                and re.search(r"(?:integer |whole[- ]number )?multiples? of (?:the |this )?(?:fundamental|wavelength)", sentence)):
            issues.append({"kind":"harmonic wavelengths", "valid":False,
                           "detail":"At fixed wave speed, harmonic wavelengths are the fundamental wavelength divided by the harmonic number."})
    return issues

def verify_answer(question, answer):
    text="\n".join([answer["concept"],*answer["steps"],answer["final_answer"]])
    checks=factual_consistency_check(text)
    result=validate_math(text)
    if result["checks"]:
        checks.append({"kind":"explicit equalities","valid":not result["incorrect"],
                       "count":len(result["checks"])})
    if (re.search(r"\b(?:prove|derive|explain using|show (?:the )?steps)\b", question, re.I)
            and not answer["steps"]
            and not ("\n" in answer["final_answer"] and answer["final_answer"].count("=") >= 2)):
        checks.append({"kind":"requested reasoning missing","valid":False,
                       "detail":"Provide substantive intermediate reasoning for the requested derivation."})
    linear=linear_check(question,answer["final_answer"])
    if linear: checks.append(linear)
    ref=reference_calculation(question)
    if ref:
        scalar=check_scalar_final(ref,answer["final_answer"])
        if scalar.get("checked"):
            checks.append({"kind":"numerical reference","valid":scalar["valid"],
                           "expected":str(scalar["expected"])})
    for check in (example_check(question,text),visual_check(question,answer)):
        if check: checks.append(check)
    return checks
