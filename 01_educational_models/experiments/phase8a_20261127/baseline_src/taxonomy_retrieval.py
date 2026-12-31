"""Curriculum-description retrieval baseline; no evaluation questions are fitted."""
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import FeatureUnion

from chapter_taxonomy import DESCRIPTIONS


class TaxonomyRetriever:
    def __init__(self, subject, labels, descriptions=None):
        self.labels = tuple(labels)
        descriptions = DESCRIPTIONS.get(subject, {}) if descriptions is None else descriptions
        docs = [label + '. ' + descriptions.get(label, '') for label in self.labels]
        self.features = FeatureUnion([
            ('word', TfidfVectorizer(ngram_range=(1, 2), stop_words='english')),
            ('char', TfidfVectorizer(analyzer='char_wb', ngram_range=(3, 5)))])
        self.matrix = self.features.fit_transform(docs)

    def rank(self, text):
        vector = self.features.transform([text])
        scores = (self.matrix @ vector.T).toarray().ravel() / 2
        order = np.argsort(-scores, kind='stable')
        return [(self.labels[i], float(scores[i])) for i in order]

    def align_exact_concept(self, concept, proposed):
        lookup = {label.casefold(): label for label in self.labels}
        return lookup.get(concept.strip().rstrip('.').casefold(), proposed)
