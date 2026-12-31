"""Bounded request inventory and final-result preservation, independent of routing.

Coverage is structural/lexical, not a proof that a natural-language answer is true.
Unsupported wording stays visible in the original question for the tutor to assess.
"""
import re


def task(key, label, pattern):
    return {'id': key, 'request': label, 'pattern': pattern}


def requested_outputs(question):
    q = question.lower()
    tasks = []
    if 'parallel' in q and re.search(r'resistor|resistance|ohm|Ω', question, re.I):
        if re.search(r'equivalent|effective|combined|total resistance', q):
            tasks.append(task('equivalent_resistance', 'Equivalent resistance', r'equivalent|effective|combined|total resistance|r_?eq'))
        if re.search(r'total current|supply current|current drawn', q):
            tasks.append(task('total_current', 'Total current', r'total current|supply current|current drawn|i_?(?:total|t)'))
        if re.search(r'branch|each resistor|both.*current|currents? through', q):
            tasks.extend([task('branch_current_1', 'Current through the first resistor (R1)', r'branch.{0,12}1|first resistor|r_?1|i_?1'),
                          task('branch_current_2', 'Current through the second resistor (R2)', r'branch.{0,12}2|second resistor|r_?2|i_?2')])
    cross = re.search(r'\b([A-Za-z]{2})\s*[×xX*]\s*([A-Za-z]{2})\b', question)
    if cross and len(set((cross[1] + cross[2]).lower())) == 1:
        from genetics_scope import single_offspring_scope
        single=single_offspring_scope(question)
        if re.search(r'genotyp|ratio|punnett', q):
            tasks.append(task('genotype_ratio', 'Genotype ratio (dominant homozygote : heterozygote : recessive homozygote)', r'genotyp|[A-Z]{2}\s*[:=]'))
        if re.search(r'phenotyp|tall|short|dominant|recessive', q) and (single or re.search(r'phenotyp\w*\s+ratio|ratio\s+of\s+phenotyp',q)):
            tasks.append(task('phenotype_ratio', 'Phenotype ratio under stated complete-dominance assumption', r'phenotyp|tall.*short|dominant.*recessive'))
        if re.search(r'probab|percent|chance|short offspring|short plants', q):
            # A probability request is not necessarily about the recessive
            # phenotype (it may ask for tallness or a particular genotype).
            # Only bind the deterministic recessive result to an explicit
            # target; preserve other requests without guessing their meaning.
            recessive_target = re.search(
                r'(?:probability|chance|percentage)(?:\s+(?:of|an?|the|offspring|being|a|plant|is))*\s+(?:short|recessive)\b'
                r'|\b(?:short|recessive)\s+(?:offspring|plants?)\s+(?:probability|percentage|chance)\b', q)
            other_target = re.search(r'\b(?:tall|dominant|heterozygous|homozygous)\s+offspring\b',
                                     re.split(r'probability|chance|percentage', q)[-1])
            if single and recessive_target and not other_target:
                tasks.append(task('recessive_probability', 'Probability of recessive/short offspring', r'probab|percent|chance|short|recessive'))
            else:
                tasks.append(task('genetics_probability', 'Requested offspring probability (identify the target phenotype or genotype)', r'probab|percent|chance|%'))
        if re.search(r'punnett|square', q):
            tasks.append(task('punnett_square', 'Punnett square with the four offspring combinations', r'punnett|square|\|'))
        # These supporting results form one consistency bundle, even when the
        # question names only ratios/probability and the tutor displays a square.
        if single and tasks and not any(t['id'] == 'punnett_square' for t in tasks):
            tasks.append(task('punnett_square', 'Punnett square with the four offspring combinations', r'punnett|square|\|'))
    if re.search(r'\bbubble\s*sort\b|\binsertion\s*sort\b|\bselection\s*sort\b', q):
        if re.search(r'pass|trace|step', q):
            tasks.append(task('sorting_passes', 'Array after every full sorting pass, in order', r'pass\s*1|iteration\s*1'))
        if re.search(r'code|implement|algorithm|function', q):
            tasks.append(task('sorting_algorithm', 'Requested sorting algorithm or implementation', r'```|swap|for |while |compare'))
        if re.search(r'complexity', q):
            tasks.append(task('time_complexity', 'Time complexity with assumptions', r'complexity|O\('))
        if not tasks:
            tasks.append(task('sorted_array', 'Sorted array', r'\['))
    if re.search(r'\bsql\b', q) and re.search(r'query|select|aggregate|aggregation', q):
        tasks.append(task('sql_query', 'Complete executable SQL query', r'\bSELECT\b|\bWITH\b'))
        if re.search(r'\bexplain\b', q):
            tasks.append(task('sql_explanation', 'Explanation of the SQL result and grouping/filtering', r'group|filter|row|return|select'))
    if 'equilibrium' in q and re.search(r'pressure|compress|volume', q):
        tasks.append(task('equilibrium_position', 'Effect of the specified pressure/volume change on equilibrium position', r'shift|position|fewer|moles|unchanged|no change'))
        if re.search(r'constant|\bK[cp]?\b', question):
            tasks.append(task('equilibrium_constant', 'Effect on K at the stated temperature', r'constant|\bK[cp]?\b'))
    if re.search(r'\breplication\b', q) and re.search(r'\btranscription\b', q):
        tasks.extend([task('replication_product', 'Product of DNA replication', r'replication|DNA'),
                      task('transcription_product', 'Product of transcription', r'transcription|RNA')])
    # Retain explicitly enumerated subquestions even alongside recognized types.
    enumerated = re.split(r'(?:^|\s)\((?:[a-f]|[1-9])\)\s*|(?:^|\n)\s*(?:[a-f]|[1-9])[).]\s+', question)
    if len(enumerated) > 2:
        clauses = enumerated[1:]
    elif not tasks:
        clauses = re.split(r'(?<=[?;])\s+|\s+and\s+(?=(?:explain|compare|calculate|find|state|describe|justify|derive|give|show)\b)', question, flags=re.I)
        if len(clauses) == 1:
            listed = re.search(r'\b(?:find|calculate|compute|determine|give|state|list|report|what are)\s+(?:the\s+)?(.+?)(?=\s+(?:of|for|in)\b|[?.]?$)', question, re.I)
            if listed:
                nouns = re.split(r'\s*,\s*|\s+and\s+', listed[1])
                if 1 < len(nouns) <= 8:
                    clauses = [n.strip() for n in nouns if n.strip()]
    else:
        clauses = []
    for clause in clauses[:12]:
        clause = clause.strip()
        if re.match(r'^(?:using|by|via)\b',clause,re.I):
            continue  # A requested method is retained in the question, not a separate result slot.
        if not clause or (len(clauses) == 1):
            continue
        target = re.sub(r'^(?:show|draw|construct|give|provide|find|calculate|determine|state)\s+', '', clause, flags=re.I)
        target = re.sub(r'^(?:the|a|an)\s+', '', target, flags=re.I).rstrip('.?! ')
        aliases = {'punnett_square': r'punnett(?: square)?', 'genotype_ratio': r'genotyp(?:e|ic) ratios?',
                   'phenotype_ratio': r'phenotyp(?:e|ic) ratios?',
                   'recessive_probability': r'(?:probability|chance|percentage) of (?:an? |the )?(?:short|recessive) offspring'}
        if any(t['id'] in aliases and re.fullmatch(aliases[t['id']], target, re.I) for t in tasks):
            continue
        words = re.findall(r'[a-z]{4,}', clause.lower())
        meaningful = [w for w in words if w not in ('what', 'which', 'explain', 'calculate', 'find', 'state', 'describe', 'give', 'show', 'then', 'with', 'from', 'that', 'this')]
        pattern = '|'.join(re.escape(w) for w in meaningful[:6]) or r'\w'
        tasks.append(task('part_' + str(len(tasks) + 1), clause, pattern))
    if not tasks:
        tasks = [task('answer', question, r'\w')]
    return tasks


def question_type(question, tasks, scalar=False):
    ids = {t['id'] for t in tasks}
    if 'sql_query' in ids:
        return 'sql'
    if ids & {'sorting_passes', 'sorting_algorithm', 'sorted_array'}:
        return 'sorting'
    if 'genotype_ratio' in ids:
        return 'genetics'
    if ids & {'equivalent_resistance', 'total_current', 'branch_current_1'}:
        return 'multipart_numerical'
    if scalar:
        return 'scalar_calculation'
    if re.search(r'\bprove|\bproof|\bderive', question, re.I):
        return 'proof'
    if re.search(r'\bcode\b|\bimplement|\bprogram\b', question, re.I):
        return 'programming'
    return 'conceptual'


def normalize_final(value):
    """Preserve complete code/prose/collections; never select the last number."""
    if isinstance(value, str):
        return value
    if isinstance(value, list) and value and all(isinstance(v, str) for v in value):
        return '\n\n'.join(value)
    if isinstance(value, dict) and value and all(isinstance(v, str) for v in value.values()):
        return '\n\n'.join(f'**{key}:** {text}' for key, text in value.items())
    raise ValueError('Final answer must contain text or a nonempty collection of text results.')


def consolidate_outputs(answer, tasks):
    outputs = answer.get('outputs', {})
    if not isinstance(outputs, dict) or not all(isinstance(v, str) for v in outputs.values()):
        raise ValueError('Requested outputs must be an object of text results.')
    additions = []
    for t in tasks:
        value = outputs.get(t['id'], '').strip()
        if value and value not in answer['final_answer']:
            label = t['id'].replace('_', ' ').capitalize()
            additions.append('**' + label + ':**\n\n' + value)
    if additions:
        answer['final_answer'] += '\n\n' + '\n\n'.join(additions)
    return answer


def check_completeness(answer, tasks):
    if answer['status'] in ('out_of_scope', 'insufficient_information'):
        return {'checked': False, 'issues': [], 'coverage': 'The tutor declined to solve; results are not claimed complete.'}
    issues, covered = [], []
    final, outputs = answer['final_answer'], answer.get('outputs', {})
    for t in tasks:
        value = outputs.get(t['id'], '')
        text = value or final
        placeholder = (not text.strip() or bool(re.fullmatch(r'\s*(?:see above|see steps|n/?a|not applicable|to be determined|\.\.\.)[.! ]*', text, re.I))
                       or text.strip().rstrip('.?').casefold() == t['request'].strip().rstrip('.?').casefold())
        plan_only = (re.match(r'^\s*(?:define|explain|analyze|analyse|calculate|find|determine|discuss|outline|state|provide|show)\b', text, re.I)
                     and len(text.split()) <= 12 and not re.search(r'\bis\b|\bmeans\b|\bbecause\b|\bas\b|\bthat\b|\d|[:=]', text, re.I))
        placeholder = placeholder or bool(plan_only)
        if placeholder or (not value and not re.search(t['pattern'], text, re.I)):
            issues.append({'code': 'missing_output', 'message': 'Supply an actual final result for: ' + t['request'], 'task_id': t['id']})
        else:
            covered.append(t['id'])
    return {'checked': True, 'covered': covered, 'requested': [t['id'] for t in tasks], 'issues': issues,
            'coverage': 'Requested-result presence only; prose meaning and correctness require separate verification.'}
