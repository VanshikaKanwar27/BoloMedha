"""Narrow contradiction checks for supplied reference notes, not general fact verification."""
import re


def _negated(text, start):
    prefix = text[max(0, start - 40):start]
    return bool(re.search(r'\b(?:not|never|incorrectly|falsely)\s+(?:\w+\s+){0,2}$|\b(?:rather than|instead of|as opposed to)\s*$', prefix, re.I))


def check_reference_claims(question, answer):
    text = '\n'.join([answer['concept'], *answer['steps'], answer['final_answer']])
    issues, reference_ids = [], []
    # Lower resistance is expected after myelin loss. Counterfactual/comparison
    # questions need broader semantic review and are deliberately outside this check.
    intact_myelin = re.search(r'\bmyelin\w*\b', question, re.I) and not re.search(r'\b(?:demyelin\w*|unmyelin\w*|without|loss|lack|damage\w*|remov\w*|block\w*|compar\w*)\b', question, re.I)
    if intact_myelin:
        reference_ids.append('myelin_conduction_v1')
        modifiers = r'(?:(?:the|its|effective|electrical|axonal|membrane|transmembrane)\s+){0,4}'
        patterns = [
            r'\b(?:reduces?|reducing|reduced|decreases?|decreasing|decreased|lowers?|lowering|lowered)\s+' + modifiers + r'resistance\b',
            r'\b(?:increases?|increasing|increased|raises?|raising|raised)\s+' + modifiers + r'capacitance\b',
            r'\bmembrane\s+resistance\s+(?:is|becomes)\s+(?:reduced|decreased|lowered)\b',
        ]
        if any(not _negated(text, match.start()) for pattern in patterns for match in re.finditer(pattern, text, re.I)):
            issues.append({'code': 'myelin_electrical_direction', 'message': 'The draft reverses a myelin reference claim. Myelin increases resistance ACROSS the membrane and decreases membrane capacitance. Higher membrane resistance reduces ionic leakage; lower capacitance reduces the charge needed for a voltage change. Do not attribute reduced ionic leakage to lower capacitance. Lower INTERNAL axial resistance is a different effect associated with larger axon diameter. Correct the direction and causal explanation in every step and final answer.'})
    if re.search(r'\bmitosis\b', question, re.I) and not re.search(r'\bmeiosis\b', question, re.I):
        reference_ids.append('chromatid_separation_v1')
        final = answer['final_answer']
        for match in re.finditer(r'\banaphase\s+II\b', final, re.I):
            if not _negated(final, match.start()) and not re.search(r'\b(?:meiosis|meiotic)\b', final[match.end():match.end() + 45], re.I):
                issues.append({'code': 'mitotic_phase_name', 'message': 'The final answer names anaphase II for mitosis. Sister chromatids separate in anaphase of mitosis; anaphase II belongs to meiosis II.'})
                break
    return {'reference_ids': reference_ids, 'issues': issues,
            'coverage': 'Only specified wording patterns for intact myelin (excluding loss/comparison questions) and mitotic phase naming are checked. No claim of complete factual verification.'}
