"""Mendelian probabilities and a deliberately simplified information-flow map."""
from collections import Counter
import re
from .specs import VisualError, VisualSpec


def cross_data(parents):
    if not isinstance(parents,list) or len(parents)!=2 or any(not isinstance(p,str) or not re.fullmatch(r'[A-Za-z]{2}',p) for p in parents):
        raise VisualError('Provide two diploid, single-locus allele pairs, e.g. Tt × Tt.')
    if len(set(''.join(parents).lower()))!=1: raise VisualError('Only a single biallelic locus is supported.')
    gene=parents[0][0].upper(); labels=[gene*2,gene+gene.lower(),gene.lower()*2]
    cells=[''.join(sorted((a,b),key=lambda c:(c.islower(),c))) for b in parents[1] for a in parents[0]]
    counts=Counter(cells); probabilities=[counts[label]/4 for label in labels]
    return dict(cells=cells,labels=labels,genotypes=probabilities,phenotypes=[sum(probabilities[:2]),probabilities[2]])


def build_punnett(question):
    if re.search(r'incomplete dominance|codominan|sex.link|lethal|dihybrid|multiple alleles',question,re.I):
        raise VisualError('This visual supports one autosomal locus under complete dominance only.')
    crosses=list(re.finditer(r'\b([A-Za-z]{2})\s*[×xX*]\s*([A-Za-z]{2})\b',question))
    if len(crosses)!=1: raise VisualError('Supply exactly one explicit monohybrid cross, e.g. Tt × Tt.')
    parents=[crosses[0][1],crosses[0][2]]
    return VisualSpec.create('punnett','Monohybrid cross: '+' × '.join(parents),
        'Four equally likely allele combinations determine genotype probabilities; phenotype probabilities additionally use complete dominance.',
        dict(parents=parents),assumptions=('One autosomal biallelic locus; equal segregation; uppercase allele is dominant; no viability or penetrance effects.',
                                         'Probabilities are expectations, not guaranteed counts in four offspring.'))


def build_information_flow(question):
    if re.search(r'reverse transcript|retrovir|RNA virus|prion',question,re.I):
        raise VisualError('The simple protein-coding information-flow diagram does not cover reverse transcription or other exceptions.')
    return VisualSpec.create('information_flow','Information flow in a protein-coding gene',
        'DNA is transcribed to RNA; a protein-coding RNA can be translated into a polypeptide. DNA replication copies DNA.',{},
        assumptions=('Simplified cellular protein-coding pathway, not a universal description of every gene or organism.',
                     'Many RNAs are functional without translation; transcription does not directly produce protein.'))
