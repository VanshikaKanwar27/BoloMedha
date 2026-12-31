"""English technical identities retained in experimental language renderings.

This glossary protects existing terminology; it supplies no new answers,
classification overrides, synonyms, or inferred anatomical regions.
"""
PRESERVED_TERMS = (
    "Ohm's law", 'Ohm’s law', "Newton's second law", "Le Chatelier's principle",
    'equilibrium constant', 'activation energy', 'isothermal compression',
    'electric current', 'current', 'voltage', 'resistance', 'potential energy',
    'force', 'energy', 'power', 'mass', 'acceleration', 'speed', 'velocity', 'probability',
    'kinetic energy', 'focal length', 'magnification', 'convex lens',
    'genotype', 'phenotype', 'complete dominance', 'recessive', 'dominant allele',
    'DNA replication', 'transcription', 'translation', 'mitral valve',
    'left ventricle', 'left atrium', 'cerebellum', 'spinal cord',
    'hydroxyl group', 'ethanol', 'ethene', 'ethane', 'ethanoic acid',
    'quadratic equation', 'vertex', 'roots', 'derivative', 'factorization',
    'bubble sort', 'selection sort', 'binary search', 'zero-based index',
    'GROUP BY', 'HAVING', 'SQL', 'DNA', 'RNA', 'ATP',
)


# Canonical optical identities and positional constraints, not routing rules.
# This is a conservative additional guard, not proof of translation semantics.
OPTICAL_CONCEPTS = (
    r'(?:convex|converging)\s+lens|उत्तल\s*लेंस|अभिसारी\s*लेंस|uttal\s+lens',
    r'(?:concave|diverging)\s+lens|अवतल\s*लेंस|अपसारी\s*लेंस|avatal\s+lens',
    r'convex\s+mirror|उत्तल\s*दर्पण|uttal\s+darpan',
    r'concave\s+mirror|अवतल\s*दर्पण|avatal\s+darpan',
    r'beyond\s+2\s*f|2\s*f\s*से\s*परे|2\s*f\s+se\s+pare',
    r'between\s+f\s+and\s+2\s*f|f\s*और\s*2\s*f\s*के\s*बीच',
)


def concepts_preserved(source,target):
    import re
    source_ids={i for i,p in enumerate(OPTICAL_CONCEPTS) if re.search(p,source,re.I)}
    target_ids={i for i,p in enumerate(OPTICAL_CONCEPTS) if re.search(p,target,re.I)}
    return source_ids==target_ids
