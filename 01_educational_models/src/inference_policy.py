"""Development-selected local inference policy; original artifacts remain unchanged."""

DIFFICULTY_REVIEW = True
SHORTLIST_SUBJECTS = ('Chemistry', 'Biology')
SELECTION_ID = 'phase2_development_20261022'

# Selected on provisional development data; held-out was not rerun. Wider
# Chemistry review was rejected because it broke an existing correct case.
SUBJECT_REVIEW_POLICY = 'top_two_margin'
CHAPTER_REVIEW_POLICIES = {'Biology': 'taxonomy_four'}
CLASSIFICATION_REVISION = 'phase2-20261022+validated-context-20261027'
