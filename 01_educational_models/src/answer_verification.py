"""Deterministic checks for explicitly recognized educational tasks only."""
import ast
from collections import Counter
from fractions import Fraction
from functools import reduce
from math import gcd, isclose, isfinite
import re

from numerical_verification import NUMBER, reference_calculation, check_scalar_final
from sql_verification import check_sql
from gas_equilibrium import pressure_reference, direction_issues, pressure_context, FIXED_T, UNSUPPORTED


def plain(text):
    text = re.sub(r'\\(?:mathrm|text|mathbf)\{([^{}]*)\}', r'\1', text)
    text = re.sub(r'\\(?:mathrm|text|mathbf)\s*\{', '', text)
    text = re.sub(r'\\frac\{([^{}]*)\}\{([^{}]*)\}', r'(\1)/(\2)', text)
    for source, target in [(r'\Omega', 'ohm'), ('Ω', 'ohm'), ('²', '^2'), ('³', '^3'), (r'\cdot', ' '), (r'\,', ' '), (r'\;', ' ')]:
        text = text.replace(source, target)
    return text.replace('$', '').replace('{', '').replace('}', '').replace('**', '')


def issue(code, message):
    return {'code': code, 'message': message}


def portion(answer, key, label_pattern):
    if answer.get('outputs', {}).get(key):
        return plain(answer['outputs'][key])
    text = plain(answer['final_answer'])
    match = re.search(label_pattern, text, re.I)
    if not match:
        return ''
    return re.split(r';|\n', text[match.start():], maxsplit=1)[0][:200]


def quantities(text):
    # Long unit spellings first; do not mistake A in prose for a unit.
    pattern = (r'(?<![\w.])(' + NUMBER + r')\s*(k?ohms?|mA|mV|mohm|m/s\s*\^\s*[-+]?2|m\s*s\s*\^\s*-2|m/s(?!\s*\^)|mol\s*/\s*L|mol\s*L\s*\^\s*-1|N|kg|A|V|M)\b')
    found = []
    for m in re.finditer(pattern, plain(text), re.I):
        spelling = re.sub(r'\s+', '', m[2])
        # SI prefixes and M (molar) are case-sensitive. Lowercase m denotes
        # metres, not mol/L; megaohms must not become milliohms.
        if spelling == 'm':
            continue
        value, raw = float(m[1]), spelling.lower()
        dimension, scale = {'a': ('current', 1), 'ma': ('current', .001), 'v': ('voltage', 1), 'mv': ('voltage', .001),
            'ohm': ('resistance', 1), 'ohms': ('resistance', 1), 'kohm': ('resistance', 1000), 'kohms': ('resistance', 1000),
            'mohm': ('resistance', .001), 'm/s^2': ('acceleration', 1), 'm/s^+2': ('acceleration', 1), 'ms^-2': ('acceleration', 1),
            'm/s': ('speed', 1), 'mol/l': ('concentration', 1), 'moll^-1': ('concentration', 1), 'm': ('concentration', 1),
            'n': ('force', 1), 'kg': ('mass', 1)}.get(raw, ('unknown', 1))
        if spelling.startswith('M') and raw in ('mohm', 'mohms'):
            dimension, scale = 'resistance', 1_000_000
        if isfinite(value):
            found.append({'value': value * scale, 'dimension': dimension, 'unit': m[2]})
    return found


def parallel_reference(question):
    text = plain(question)
    if not re.search(r'parallel', text, re.I) or not re.search(r'resistor|resistance', text, re.I):
        return None
    if re.search(r'\b(?:series|capacitor|inductor|AC|alternating|internal)\b', text, re.I):
        return None
    values = quantities(text)
    resistors = [x['value'] for x in values if x['dimension'] == 'resistance']
    volts = [x['value'] for x in values if x['dimension'] == 'voltage']
    if len(resistors) != 2 or len(volts) != 1 or min(resistors) <= 0 or volts[0] < 0:
        return None
    r1, r2 = resistors
    voltage = volts[0]
    req = 1 / (1 / r1 + 1 / r2)
    return {'equivalent_resistance': {'value': req, 'dimension': 'resistance', 'unit': 'ohm'},
            'total_current': {'value': voltage / req, 'dimension': 'current', 'unit': 'A'},
            'branch_current_1': {'value': voltage / r1, 'dimension': 'current', 'unit': 'A', 'resistance': r1, 'voltage': voltage},
            'branch_current_2': {'value': voltage / r2, 'dimension': 'current', 'unit': 'A', 'resistance': r2, 'voltage': voltage}}


def monohybrid_reference(question):
    from genetics_scope import single_offspring_scope
    if not single_offspring_scope(question):return None
    match = re.search(r'\b([A-Za-z]{2})\s*[×xX*]\s*([A-Za-z]{2})\b', question)
    if not match or len(set((match[1] + match[2]).lower())) != 1 or re.search(r'incomplete dominance|codominan|sex.link|lethal', question, re.I):
        return None
    gene = match[1][0].upper()
    labels = [gene * 2, gene + gene.lower(), gene.lower() * 2]
    offspring = [''.join(sorted([a, b], key=lambda c: (c.islower(), c))) for a in match[1] for b in match[2]]
    counts = Counter(offspring)
    genotype = [counts[label] for label in labels]
    divisor = reduce(gcd, genotype)
    phenotype = [genotype[0] + genotype[1], genotype[2]]
    pd = reduce(gcd, phenotype)
    return {'labels': labels, 'cells': offspring, 'genotype_ratio': [n // divisor for n in genotype],
            'phenotype_ratio': [n // pd for n in phenotype], 'recessive_probability': float(Fraction(genotype[2], 4)),
            'parents': [match[1], match[2]],
            'assumptions': f'Mendelian segregation, equal gamete probabilities and complete dominance of {gene}; recessive phenotype requires {labels[2]}.'}


def sorting_reference(question):
    kind = re.search(r'\b(bubble|insertion|selection)\s*sort\b', question, re.I)
    match = re.search(r'\[[\d.,\s+\-]*\]', question)
    if not kind or not match:
        return None
    try:
        values = ast.literal_eval(match[0])
    except (ValueError, SyntaxError):
        return None
    if (not isinstance(values, list) or not 0 <= len(values) <= 16
            or not all(type(v) in (int, float) and isfinite(v) and abs(v) < 1e9 for v in values)):
        return None
    descending = bool(re.search(r'descending|decreasing|largest.*smallest', question, re.I))
    a, passes = values[:], []
    after = (lambda x, y: x < y) if descending else (lambda x, y: x > y)
    for i in range(len(a) - 1):
        if kind[1].lower() == 'bubble':
            for j in range(len(a) - 1 - i):
                if after(a[j], a[j + 1]):
                    a[j], a[j + 1] = a[j + 1], a[j]
        elif kind[1].lower() == 'insertion':
            j = i + 1
            while j and after(a[j - 1], a[j]):
                a[j - 1], a[j] = a[j], a[j - 1]
                j -= 1
        else:
            target = i
            for j in range(i + 1, len(a)):
                if after(a[target], a[j]):
                    target = j
            a[i], a[target] = a[target], a[i]
        passes.append(a[:])
    return {'algorithm': kind[1].lower(), 'initial': values, 'passes': passes, 'sorted': a,
            'convention': 'Bubble: left-to-right adjacent comparisons; insertion: grow the prefix; selection: move the next extreme to the prefix. Report all n-1 passes, including unchanged passes.'}


def task_references(question, tasks=()):
    individual = {t['id']: reference_calculation(t['request']) for t in tasks if t['id'].startswith('part_')}
    return {'parallel': parallel_reference(question), 'monohybrid': monohybrid_reference(question), 'sorting': sorting_reference(question),
            'equilibrium': pressure_reference(question),
            'individual': {k: v for k, v in individual.items() if v is not None}}


def check_quantity_equalities(answer):
    """Check simple quantity=quantity equalities; never infer hidden dimensions."""
    checks, issues = [], []
    text = plain('\n'.join([*answer['steps'], answer['final_answer']]))
    for line in re.split(r'[\n;]', text):
        if line.count('=') != 1:
            continue
        left, right = line.split('=')
        a, b = quantities(left), quantities(right)
        if len(a) != 1 or len(b) != 1 or re.search(r'[*/+]', left + right):
            continue
        # A governing equation such as F=ma is not an equality between a
        # force and a mass. Only compare two complete quantity literals;
        # residual variables/operators or unparsed prose require abstention.
        def literal(side, value):
            side=side.rsplit(':',1)[-1].strip()
            return re.fullmatch(r'\s*'+NUMBER+r'\s*'+re.escape(value['unit'])+r'\s*[.,]?\s*',side) is not None
        if not literal(left,a[0]) or not literal(right,b[0]):
            continue
        # A simple unit spelling m/s^2 includes a slash, so acceleration
        # identities are left to task-specific checks rather than guessed here.
        valid = a[0]['dimension'] == b[0]['dimension'] and isclose(a[0]['value'], b[0]['value'], rel_tol=1e-5, abs_tol=1e-8)
        checks.append({'expression': line, 'valid': valid})
        if not valid:
            issues.append(issue('quantity_equality', 'Correct this numerical value/unit equality: ' + line))
    return {'checked': bool(checks), 'valid': not issues, 'checks': checks, 'issues': issues,
            'coverage': 'Simple recognized quantity equalities only; arbitrary compound dimensional algebra remains unchecked.'}


def check_units(reference, final):
    if not reference or not reference.get('unit'):
        return {'checked': False, 'issues': []}
    dimension = {'m/s^2': 'acceleration', 'm/s': 'speed', 'mol/L': 'concentration'}.get(reference['unit'])
    if not dimension:
        return {'checked': False, 'issues': []}
    found = [q for q in quantities(final) if q['dimension'] == dimension]
    # The corresponding scalar checker handles the numerical value. Here missing
    # or wrong dimensions must never be reported as a unit-consistent result.
    valid = len(found) == 1
    return {'checked': True, 'valid': valid, 'issues': [] if valid else [issue('units', 'Include the final quantity with consistent ' + reference['unit'] + ' units.')],
            'coverage': 'Supported final-result units only, not a complete dimensional analysis of every step.'}


def check_parallel(question, answer, tasks, reference):
    issues, checks = [], []
    patterns = {'equivalent_resistance': r'equivalent|effective|combined|total resistance|r_?(?:eq|equivalent)',
                'total_current': r'total current|supply current|current drawn|i_?(?:total|t)\b',
                'branch_current_1': r'branch(?: current)?\s*1|first resistor|r_?1\b|i_?1\b',
                'branch_current_2': r'branch(?: current)?\s*2|second resistor|r_?2\b|i_?2\b'}
    for t in tasks:
        key = t['id']
        if key not in reference:
            continue
        expected = reference[key]
        text = portion(answer, key, patterns[key])
        found = [q for q in quantities(text) if q['dimension'] == expected['dimension']]
        valid = bool(found) and isclose(found[0]['value'], expected['value'], rel_tol=.005, abs_tol=1e-8)
        checks.append({'task_id': key, 'valid': valid, 'expected': expected, 'actual': found[:1]})
        if not valid:
            issues.append(issue('parallel_result', f"{t['request']} must be {expected['value']:.8g} {expected['unit']} (allowing normal rounding); preserve its label and units."))
        worked = False
        for step in answer['steps']:
            if (re.search(patterns[key], plain(step), re.I) and step.count('=') >= 2
                    and re.search(r'\\frac|/', step) and any(q['dimension'] == expected['dimension']
                        and isclose(q['value'], expected['value'], rel_tol=.005, abs_tol=1e-8) for q in quantities(step))):
                worked = True
                break
        if not worked:
            issues.append(issue('parallel_worked_steps', 'Show the equation, numerical substitution and calculated value with units for ' + t['request'] + ', not an instruction to calculate it.'))
    return {'checked': bool(checks), 'valid': not issues, 'checks': checks, 'issues': issues,
            'coverage': 'Two ideal parallel resistors with one explicit DC voltage; requested values and units, not every reasoning step.'}


def genetic_display_issues(answer, reference):
    """Catch contradictory visible drafts even when structured slots are right."""
    issues = []
    genotype_token = r'\b(?:' + '|'.join(reference['labels']) + r')\b'
    sources = [answer['concept'], *answer['steps'], answer['final_answer']]
    for source in sources:
        tables = re.findall(r'\\begin\{(?:array|tabular)\}[\s\S]*?\\end\{(?:array|tabular)\}', source)
        rows = []
        for line in source.splitlines() + ['']:
            cells = re.findall(genotype_token, line) if '|' in line else []
            if cells:
                rows.extend(cells)
            elif rows:
                tables.append(' '.join(rows)); rows = []
        tables += re.findall(r'(?:Punnett square|offspring (?:cells|combinations))\s*(?:are|is|:)?\s*((?:[A-Za-z]{2}\s*,\s*){3}[A-Za-z]{2})', source, re.I)
        if any(Counter(re.findall(genotype_token, table)) != Counter(reference['cells']) for table in tables):
            issues.append(issue('genetics_display_conflict', 'A displayed Punnett square disagrees with the four computed offspring cells. Replace the entire genetics answer, not just one output slot.'))
        text = plain(source)
        for name, count in [('genotype', 3), ('phenotype', 2)]:
            for ratio in re.findall(name + r'\w*[^\n.]{0,80}?(\d+(?:\s*:\s*\d+){' + str(count - 1) + r'})(?!\s*:\s*\d)', text, re.I):
                values = list(map(int, re.split(r'\s*:\s*', ratio)))
                expected = reference[name + '_ratio']
                if not sum(values) or any(Fraction(x, sum(values)) != Fraction(y, sum(expected)) for x, y in zip(values, expected)):
                    issues.append(issue('genetics_display_conflict', 'A displayed ' + name + ' ratio contradicts the computed offspring cells.'))
        trait = r'(?:short|recessive|(?-i:' + re.escape(reference['labels'][2]) + r'))'
        prefixes = [r'(?:probability|chance|percentage)[^\n.;]{0,50}?' + trait + r'[^\d\n]{0,30}',
                    trait + r'[^\n.;]{0,35}?(?:probability|chance|percentage)[^\d\n]{0,20}',
                    trait + r'\s+offspring\s*(?:\([A-Za-z]{2}\))?\s*[:=]\s*']
        for prefix in prefixes:
            for match in re.finditer(prefix + r'(' + NUMBER + r')\s*(%|percent|/\s*\d+)?', text, re.I):
                value, suffix = float(match[1]), match[2] or ''
                if suffix.startswith('/'):
                    denominator = float(suffix[1:]); value = value / denominator if denominator else float('inf')
                elif suffix:
                    value /= 100
                if not isclose(value, reference['recessive_probability'], abs_tol=1e-6):
                    issues.append(issue('genetics_display_conflict', 'A displayed short/recessive probability contradicts the computed probability ' + str(reference['recessive_probability']) + '.'))
    return issues


def check_monohybrid(question, answer, tasks, reference):
    issues, checks = [], []
    for t in tasks:
        key = t['id']
        if key not in ('genotype_ratio', 'phenotype_ratio', 'recessive_probability', 'punnett_square'):
            continue
        text = portion(answer, key, {'genotype_ratio': r'genotyp', 'phenotype_ratio': r'phenotyp',
                       'recessive_probability': r'probab|short|recessive', 'punnett_square': r'punnett|\|'}[key])
        if key.endswith('ratio'):
            count = 3 if key == 'genotype_ratio' else 2
            ratios = re.findall(r'(?<![\d:])\d+(?:\s*:\s*\d+){' + str(count - 1) + r'}(?!\s*:\s*\d)', text)
            actual = [list(map(int, re.split(r'\s*:\s*', ratio))) for ratio in ratios]
            if key == 'genotype_ratio':
                labeled = [re.search(r'(\d+)\s*' + re.escape(label) + r'\b', text) for label in reference['labels']]
                if all(labeled):
                    actual.append([int(m[1]) for m in labeled])
            expected = reference[key]
            valid = bool(actual) and all(sum(v) > 0 and all(Fraction(x, sum(v)) == Fraction(y, sum(expected)) for x, y in zip(v, expected)) for v in actual)
        elif key == 'recessive_probability':
            percents = re.findall(r'(' + NUMBER + r')\s*(?:%|percent)', text, re.I)
            fractions = re.findall(r'\b(\d+)\s*/\s*(\d+)\b', text)
            actual = [float(v) / 100 for v in percents] + [float(n) / float(d) for n, d in fractions if float(d)]
            actual += [float(v) for v in re.findall(r'(?<![\w.])0\.\d+(?!\s*%)', text)]
            if re.fullmatch(r'\s*[01](?:\.0+)?\s*', text):
                actual.append(float(text))
            expected = reference[key]
            valid = bool(actual) and all(isclose(v, expected, abs_tol=1e-6) for v in actual)
        else:
            source = answer.get('outputs', {}).get(key) or answer['final_answer']
            actual = re.findall(r'\b(?:' + '|'.join(reference['labels']) + r')\b', source)
            expected = reference['cells']
            valid = Counter(actual) == Counter(expected)
        checks.append({'task_id': key, 'valid': valid, 'expected': expected, 'actual': actual})
        if not valid:
            issues.append(issue('monohybrid_result', f"Correct {t['request']}: expected {expected}. State genotype/phenotype label order and dominance assumptions."))
    issues.extend(genetic_display_issues(answer, reference))
    return {'checked': bool(checks), 'valid': not issues, 'checks': checks, 'issues': issues,
            'assumptions': reference['assumptions'], 'coverage': 'One autosomal locus under complete dominance and equal gamete probabilities; not non-Mendelian inheritance.'}


def check_sorting(question, answer, tasks, reference):
    source = plain(answer.get('outputs', {}).get('sorting_passes', '') or answer['final_answer'])
    pairs = re.findall(r'(?:pass|iteration)\s*(\d+)\s*[:=\-]\s*(\[[\d.,\s+\-]+\])', source, re.I)
    actual, issues = [], []
    if any(t['id'] == 'sorting_passes' for t in tasks):
        try:
            actual = [(int(n), ast.literal_eval(v)) for n, v in pairs]
        except (ValueError, SyntaxError):
            actual = []
        expected = list(enumerate(reference['passes'], 1))
        valid = actual == expected
        if not valid:
            issues.append(issue('sorting_trace', 'Show every full pass as "Pass 1: [...]", etc., using the stated convention. Expected: ' + str(expected)))
    else:
        arrays = re.findall(r'\[[\d.,\s+\-]+\]', source)
        actual = [ast.literal_eval(v) for v in arrays]
        valid = reference['sorted'] in actual
        if not valid:
            issues.append(issue('sorted_array', 'Final sorted array must be ' + str(reference['sorted'])))
    return {'checked': True, 'valid': valid, 'actual': actual, 'expected_passes': reference['passes'], 'issues': issues,
            'coverage': 'Deterministic pass arrays for a bounded numeric input and specified pass convention; arbitrary generated code/complexity is not executed or certified.'}


def check_concepts(question, answer):
    q, issues, checked = question.lower(), [], []
    alltext = plain('\n'.join([answer['concept'], *answer['steps'], answer['final_answer']]))
    if 'equilibrium' in q:
        for sentence in re.split(r'(?<=[.!?])\s+|\n',alltext):
            claim=re.search(r'(?:coefficients?|stoichiometr\w*)\b(?P<link>.{0,100}?)\b(?:indicat\w*|impl\w*|show\w*|prov\w*|establish\w*)\b.{0,100}(?:exotherm\w*|endotherm\w*|spontan\w*|favou?red under standard)',sentence,re.I)
            if claim and not re.search(r'\b(?:not|cannot|never|insufficient)\b',claim['link'],re.I):
                issues.append(issue('unsupported_thermochemistry','Balanced coefficients alone do not establish reaction enthalpy, spontaneity or standard-state favourability. Remove that inference; use supplied thermodynamic evidence only.'))
        if re.search(r'\b(?:coefficients?|stoichiometr\w*)\b',alltext,re.I):
            checked.append('limited stoichiometry-to-thermochemistry claim screen')
    if 'equilibrium' in q and re.search(r'pressure|volume|compress|inert|expan', q) and re.search(FIXED_T,q) and not re.search(UNSUPPORTED,q):
        checked.append('ideal-gas equilibrium at fixed temperature')
        part = answer.get('outputs', {}).get('equilibrium_constant', answer['final_answer'])
        correct = re.search(r'(?:\bK[cp]?\b|equilibrium constant).{0,60}(?:unchanged|constant|same|does not change|not change|unaffected|independent)|(?:unchanged|no change).{0,40}(?:\bK[cp]?\b|equilibrium constant)', part, re.I)
        wrong=False
        for sentence in re.split(r'[.;\n]',alltext):
            temperature_exception=re.search(r'changes?\s+(?:only\s+)?with\s+(?:the\s+)?temperature|(?:when|if|as)\s+(?:the\s+)?temperature\s+(?:changes?|increas\w*|decreas\w*)|with\s+a change in\s+temperature',sentence,re.I)
            temperature_exception=temperature_exception and not re.search(FIXED_T,sentence,re.I)
            if temperature_exception: continue
            if re.search(r'(?:\bK[cp]?\b|equilibrium constant)\s+(?:(?:will|would|does|also)\s+)?(?:increase\w*|decrease\w*|changes?\b)|(?:\bK[cp]?\b|equilibrium constant)\s+(?:is not|does not|will not)\s+(?:(?:remain|stay|be)\s+)?(?:constant|unchanged)',sentence,re.I):
                wrong=True
        k_requested=bool(re.search(r'\bK[cp]?\b|equilibrium constant',question,re.I))
        k_mentioned=bool(re.search(r'\bK[cp]?\b|equilibrium constant',alltext,re.I))
        if (k_requested or k_mentioned) and (not correct or wrong):
            issues.append(issue('equilibrium_constant', 'For this school-level ideal-gas model, pressure/volume may shift position, but K is unchanged at constant temperature. Distinguish K from Q.'))
        if re.search(r'compress|reduc\w*.*volume', q):
            reversed_shift = re.search(r'(?:towards?|favou?rs?|shifts? to)\s+(?:the\s+)?side\s+with\s+more\s+(?:gas|gaseous)', alltext, re.I)
            if reversed_shift:
                issues.append(issue('equilibrium_position', 'Compression favors fewer gas molecules, not more, in this ideal-gas model. Equal gas mole counts give no compression-induced shift.'))
        issues.extend(direction_issues(question, alltext))
    molecular_processes=[p for p in ('replication','transcription') if re.search(r'\b'+p+r'\b',q)]
    if molecular_processes and not re.search(r'reverse|retrovir|RNA[ -]virus|RNA[ -]dependent|RNA replication|RNA primers?|primase|telomerase', question, re.I):
        product_requested=len(molecular_processes)==2 or bool(re.search(r'product|produc|makes?|yields?|synthesi[sz]|outputs?|generat',q))
        molecular_checked=product_requested
        for key, process, expected, forbidden in [('replication_product', 'replication', r'\bDNA\b', r'\bRNA\b|protein'),
                                                   ('transcription_product', 'transcription', r'\b(?:[mrt]?RNA|ribonucleic acid)\b', r'protein|\bDNA\b')]:
            if process not in molecular_processes:continue
            part = answer.get('outputs', {}).get(key)
            if not part:
                clauses = re.split(r'[;\n]|(?<=[.!])\s+|,?\s+(?:whereas|while)\s+', answer['final_answer'])
                part = answer['final_answer'] if len(molecular_processes)==1 else ' '.join(c for c in clauses if process in c.lower())
            if product_requested and not re.search(expected, part or '', re.I):
                issues.append(issue('molecular_product', process.capitalize() + ' must explicitly identify its product: ' + ('DNA copies' if process == 'replication' else 'RNA, not protein')))
            clauses = re.split(r'[;\n]|(?<=[.!])\s+|,?\s+(?:whereas|while)\s+', alltext)
            for clause in clauses:
                wrong=re.search(process + r'\s+(?:directly\s+)?(?:produces?|makes?|yields?|results? in)\s+(?:two\s+|an?\s+)?(?:identical\s+|new\s+)?(?:' + forbidden + ')', clause, re.I)
                if wrong and not re.search(r'\b(?:incorrectly|falsely|not)\s+(?:\w+\s+){0,3}$',clause[:wrong.start()],re.I):
                    molecular_checked=True
                    issues.append(issue('molecular_product', 'Correct the product attributed to ' + process + ' throughout the explanation.'))
                    break
        if molecular_checked:checked.append('standard DNA replication/transcription product claims only')
    return {'checked': bool(checked), 'valid': not issues, 'issues': issues, 'topics': checked,
            'gas_equilibrium_context':pressure_context(question) if 'equilibrium' in q and re.search(r'pressure|volume|compress|inert',q) else None,
            'coverage': 'Narrow wording checks for standard school-level concepts; not a general scientific fact checker.'}


def verify_tasks(question, answer, tasks, references):
    from chemical_verification import check_chemical_equation
    from physics_verification import check_physics_results
    checks = {'concepts': check_concepts(question, answer), 'quantity_equalities': check_quantity_equalities(answer),
              'chemical_equation':check_chemical_equation(question,answer),
              'physics_results':check_physics_results(question,answer,tasks)}
    if answer['status'] in ('out_of_scope', 'insufficient_information'):
        return {'checks': {}, 'issues': [], 'coverage': 'No completed solution claimed.'}
    if references['parallel']:
        checks['parallel'] = check_parallel(question, answer, tasks, references['parallel'])
    if references['monohybrid']:
        checks['monohybrid'] = check_monohybrid(question, answer, tasks, references['monohybrid'])
    if references['sorting'] and any(t['id'] in ('sorting_passes', 'sorted_array') for t in tasks):
        checks['sorting'] = check_sorting(question, answer, tasks, references['sorting'])
    for key, reference in references.get('individual', {}).items():
        text = answer.get('outputs', {}).get(key, '')
        value, units = check_scalar_final(reference, text), check_units(reference, text)
        valid = value.get('checked') and value.get('valid') and not units['issues']
        checks[key] = {'checked': True, 'valid': bool(valid), 'value': value, 'units': units,
                       'issues': [] if valid else [issue('multipart_value', 'Supply a separately labeled correct result for ' + key + ': ' + str(reference))]}
    if any(t['id'] == 'sql_query' for t in tasks):
        checks['sql'] = check_sql(question, answer['final_answer'])
    return {'checks': checks, 'issues': [i for c in checks.values() for i in c['issues']],
            'coverage': 'Only explicitly recognized tasks and finite fixtures; all unrecognized reasoning, code and claims remain unverified.'}


def deterministic_repair(tasks, references):
    """One auditable repair only when every requested result has a local solver.

    Replace the entire flawed explanation with a bounded derivation as well as
    computed outputs. Never retain unchecked contradictory model reasoning.
    """
    ids = {t['id'] for t in tasks}
    p, g, s = references['parallel'], references['monohybrid'], references['sorting']
    outputs = None
    if p and ids <= set(p):
        outputs = {key: f"{p[key]['value']:.8g} {p[key]['unit']}" for key in ids}
        concept = 'Two ideal resistors in parallel share the same DC voltage.'
        r1, r2 = p['branch_current_1']['resistance'], p['branch_current_2']['resistance']
        voltage, req = p['branch_current_1']['voltage'], p['equivalent_resistance']['value']
        fmt = lambda n: f'{n:.8g}'
        steps = [r'Equivalent resistance: $R_{eq}=\frac{R_1 R_2}{R_1+R_2}='
                 + r'\frac{' + fmt(r1) + r'\times ' + fmt(r2) + '}{' + fmt(r1) + '+' + fmt(r2) + '}=' + fmt(req) + r'\,\Omega$.',
                 r'Total current: $I_{total}=\frac{V}{R_{eq}}=\frac{' + fmt(voltage) + '}{' + fmt(req) + '}=' + fmt(p['total_current']['value']) + r'\,\mathrm{A}$.',
                 r'First branch: $I_1=\frac{V}{R_1}=\frac{' + fmt(voltage) + '}{' + fmt(r1) + '}=' + fmt(p['branch_current_1']['value']) + r'\,\mathrm{A}$.',
                 r'Second branch: $I_2=\frac{V}{R_2}=\frac{' + fmt(voltage) + '}{' + fmt(r2) + '}=' + fmt(p['branch_current_2']['value']) + r'\,\mathrm{A}$.',
                 r'Current conservation: $I_1+I_2=' + fmt(p['branch_current_1']['value']) + '+' + fmt(p['branch_current_2']['value']) + '=' + fmt(p['total_current']['value']) + r'\,\mathrm{A}=I_{total}$.']
    elif g and ids <= {'genotype_ratio', 'phenotype_ratio', 'recessive_probability', 'punnett_square'}:
        a, b = g['parents']
        cell = lambda x, y: ''.join(sorted([x, y], key=lambda c: (c.islower(), c)))
        square = '| | ' + ' | '.join(a) + ' |\n|---|---|---|\n' + '\n'.join('| ' + y + ' | ' + ' | '.join(cell(x, y) for x in a) + ' |' for y in b)
        all_outputs = {'genotype_ratio': ':'.join(g['labels']) + ' = ' + ':'.join(map(str, g['genotype_ratio'])),
                       'phenotype_ratio': 'Dominant:recessive = ' + ':'.join(map(str, g['phenotype_ratio'])) + ', assuming complete dominance.',
                       'recessive_probability': f"Recessive offspring ({g['labels'][2]}): {g['recessive_probability'] * 100:.8g}%.",
                       'punnett_square': square}
        outputs = {key: all_outputs[key] for key in ids}
        concept = g['assumptions']
        steps = [f'Parental alleles: {a[0]}, {a[1]} and {b[0]}, {b[1]}; each parental allele entry has probability one half.',
                 'Combine one allele from each parent; the four equally likely cells are ' + ', '.join(g['cells']) + '.',
                 'Count genotype classes in the stated order, then combine dominant homozygotes and heterozygotes for the dominant phenotype.',
                 f"The recessive phenotype requires {g['labels'][2]}; its expected probability is {g['recessive_probability'] * 100:.8g}%. These are probabilities, not guaranteed family counts."]
    elif s and ids <= {'sorting_passes', 'sorted_array'}:
        all_outputs = {'sorting_passes': '\n'.join(f'Pass {i}: {v}' for i, v in enumerate(s['passes'], 1)) or 'No passes are required; array is ' + str(s['sorted']) + '.', 'sorted_array': str(s['sorted'])}
        outputs = {key: all_outputs[key] for key in ids}
        concept = s['algorithm'].capitalize() + ' sort with the specified comparison direction.'
        steps = ['Start with ' + str(s['initial']) + '.', s['convention'],
                 'Compute each full pass using that algorithm; preserve repeated values and the input multiset.',
                 'The final sorted array is ' + str(s['sorted']) + '.']
    if outputs is None:
        return None
    return {'concept': concept, 'steps': steps, 'final_answer': 'Computed results for every requested output:',
            'outputs': outputs, 'status': 'ok', 'uncertainty': 'A deterministic calculation replaced the failed model draft; its scope and assumptions are stated.'}
