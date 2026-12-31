"""General textual structure features; these do not assign difficulty labels."""
import re

import numpy as np
from scipy.sparse import csr_matrix


def question_structure(frame):
    rows = []
    for text in frame['question'].fillna('').astype(str):
        words = text.split()
        rows.append([np.log1p(len(text)), np.log1p(len(words)),
                     np.log1p(len(re.findall(r'\d+(?:\.\d+)?', text))),
                     np.log1p(sum(text.count(c) for c in '+-*/=^∫∑')),
                     np.log1p(text.count('?')), np.log1p(text.count(';')),
                     np.log1p(len(re.findall(r'\b(?:and|or|if|given|then)\b', text, re.I))),
                     float('[image]' in text.casefold())])
    return csr_matrix(np.asarray(rows, dtype=float))
