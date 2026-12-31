"""Small source-checked concept notes, stored locally; no runtime web requests.

Coverage is deliberately limited. These are grounding notes, not an answer bank
or educator validation of complete generated answers. Checked 2026-10-21.
"""
from copy import deepcopy
import re

MYELIN = {
    'id': 'myelin_conduction_v1',
    'fact': 'Myelin increases effective resistance across the axonal membrane, reducing ionic current leakage. It decreases membrane capacitance, so less charge is needed for a given voltage change, helping rapid voltage spread. Action potentials regenerate at nodes of Ranvier. Attribute reduced ionic leakage to higher resistance, not to lower capacitance. Internal axial resistance is different and decreases when axon diameter increases.',
    'sources': [
        {'title': 'Myelin electrical properties: original research', 'url': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC3055543/'},
        {'title': 'Neuroscience: conduction and myelination', 'url': 'https://www.ncbi.nlm.nih.gov/books/NBK10921/'},
    ],
}
CELL_DIVISION = {
    'id': 'chromatid_separation_v1',
    'fact': 'In mitosis, sister chromatids separate during anaphase. Anaphase II is a stage of meiosis II. Meiosis I separates homologous chromosomes while sister chromatids remain joined; meiosis II separates sister chromatids.',
    'sources': [
        {'title': 'OpenStax: the cell cycle', 'url': 'https://openstax.org/books/concepts-biology/pages/6-2-the-cell-cycle'},
        {'title': 'OpenStax: meiosis', 'url': 'https://openstax.org/books/concepts-biology/pages/7-2-meiosis'},
    ],
}
ESCAPE_SPEED = {
    'id': 'classical_escape_speed_v1',
    'fact': r'For escape to infinity from radius R around an isolated nonrotating spherical mass M, neglecting drag and other bodies, the classical threshold is v_escape = sqrt(2*G*M/R). Energy balance is m*v_escape^2/2 - G*M*m/R = 0. The entire ratio 2*G*M/R is under the square root: \sqrt{\frac{2GM}{R}}. This is not the circular orbital speed sqrt(G*M/R).',
    'sources': [
        {'title': 'OpenStax: gravitational potential energy and escape speed', 'url': 'https://openstax.org/books/university-physics-volume-1/pages/13-3-gravitational-potential-energy-and-total-energy'},
    ],
}

EQUILIBRIUM = {
    'id': 'ideal_gas_equilibrium_pressure_v1',
    'fact': 'For standard school-level ideal-gas equilibria, K at a fixed temperature is unchanged by compression. Increasing pressure by reducing volume can shift composition toward the side with fewer gas molecules; equal gas mole counts give no such shift. Adding inert gas at fixed volume does not change reacting partial pressures. Distinguish equilibrium position, reaction quotient Q and equilibrium constant K; specify how pressure was changed.',
    'sources': [{'title': 'OpenStax: shifting equilibria', 'url': 'https://openstax.org/books/chemistry-2e/pages/13-3-shifting-equilibria-le-chateliers-principle'}],
}
MOLECULAR_PRODUCTS = {
    'id': 'replication_transcription_products_v1',
    'fact': 'Standard DNA replication produces two double-stranded DNA molecules, each with one parental and one newly synthesized strand. Transcription uses a DNA template to synthesize RNA, including mRNA, rRNA or tRNA depending on the gene. Transcription does not directly produce protein; translation produces a polypeptide using mRNA. Do not describe replication as production of two RNA molecules.',
    'sources': [
        {'title': 'OpenStax: DNA replication', 'url': 'https://openstax.org/books/concepts-biology/pages/9-2-dna-replication'},
        {'title': 'OpenStax: nucleic acids', 'url': 'https://openstax.org/books/biology-2e/pages/3-5-nucleic-acids'},
        {'title': 'OpenStax: cellular transcription', 'url': 'https://openstax.org/books/biology-2e/pages/15-2-prokaryotic-transcription'},
    ],
}
MENDELIAN = {
    'id': 'monohybrid_segregation_v1',
    'fact': 'For a single autosomal locus with equal segregation, form offspring by combining each parental allele. Phenotypes additionally require a dominance model: under complete dominance, heterozygotes express the dominant trait. State this assumption and the mapping of alleles to named traits. Ratios are expected probabilities, not guaranteed counts in a small family.',
    'sources': [{'title': 'OpenStax: laws of inheritance', 'url': 'https://openstax.org/books/concepts-biology/pages/8-2-laws-of-inheritance'}],
}


def reference_notes(question):
    notes = []
    if re.search(r'\b(?:de)?myelin\w*\b', question, re.I):
        notes.append(MYELIN)
    if re.search(r'\b(?:mitosis|mitotic|meiosis|meiotic|chromatids?)\b', question, re.I):
        notes.append(CELL_DIVISION)
    if re.search(r'\bescape\s+(?:speed|velocity)\b', question, re.I):
        notes.append(ESCAPE_SPEED)
    if re.search(r'\bequilibrium\b', question, re.I) and re.search(r'pressure|volume|compress', question, re.I):
        notes.append(EQUILIBRIUM)
    if re.search(r'\b(?:replication|transcription)\b', question, re.I) and not re.search(r'reverse|retrovir|RNA[ -]virus|RNA[ -]dependent|RNA replication|RNA primers?|primase|telomerase', question, re.I):
        notes.append(MOLECULAR_PRODUCTS)
    if re.search(r'punnett|monohybrid|\bTt\s*[×xX*]\s*Tt\b', question, re.I):
        notes.append(MENDELIAN)
    return deepcopy(notes)
