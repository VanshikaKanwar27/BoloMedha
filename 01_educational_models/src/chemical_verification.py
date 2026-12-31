"""Final-equation atom accounting using the existing bounded visual parser.

This does not predict products, chemical feasibility, conditions or ionic charge.
Unsupported notation is an abstention, never evidence of chemical correctness.
"""
import re


def check_chemical_equation(question, answer):
    final=answer.get('final_answer','')
    requested=bool(re.search(r'\bbalanc\w*\b',question,re.I) and re.search(r'->|→|⇌|<=>|\\rightarrow',question))
    asserted=bool(re.search(r'\bbalanced\s+(?:chemical\s+)?(?:equation|reaction)\b',final,re.I))
    coverage='Element conservation in one explicit simple neutral final equation only; no product, mechanism, condition, charge or feasibility certification.'
    def result(checked=False,issues=None,**details):
        issues=issues or []
        return dict(checked=checked,valid=not issues if checked else None,issues=issues,coverage=coverage,**details)
    if not (requested or asserted):return result(reason='No explicit balancing request or final balanced-equation claim.')
    text=re.sub(r'```[\s\S]*?```|`[^`\n]*`','',final)
    if re.search(r'\b(?:unbalanced|initial|given|incorrect|wrong)\b|not\s+balanced',text,re.I):
        return result(reason='Final text discusses an input or incorrect equation; claim scope needs review.')
    text=re.sub(r'\\(?:mathrm|text|ce)\{([^{}]*)\}',r'\1',text)
    text=re.sub(r'_\{(\d{1,3})\}|_(\d{1,3})',lambda m:m[1] or m[2],text)
    text=text.replace(r'\longrightarrow','->').replace(r'\rightarrow','->').replace(r'\rightleftharpoons','⇌').replace('$','')
    from visual_learning.chemistry import extract_equation,parse_equation
    from visual_learning.specs import VisualError
    try:
        equation=extract_equation(text)
        data=parse_equation(equation)
        return result(True,equation=equation,atom_totals=data['atoms'])
    except VisualError as exc:
        message=str(exc)
        if message.startswith('The supplied equation is not balanced'):
            return result(True,[dict(code='chemical_atom_balance',message='The displayed final equation does not conserve element counts. Correct coefficients without inventing species; no chemical feasibility is implied.')])
        if message in ('Unknown element symbol in the equation.','Invalid atom count.'):
            return result(True,[dict(code='chemical_formula',message='The displayed final equation contains an unknown element symbol or invalid atom count. Supply a supported valid formula or disclose the limitation.')])
        return result(reason='Final equation is absent, ambiguous or outside the simple neutral formula parser: '+message)
