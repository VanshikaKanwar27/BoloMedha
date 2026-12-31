"""Display identity only; legacy paths, environment keys and protocols stay stable."""
NAME = 'BoloMedha'
FULL_TITLE = "BoloMedha: India's Multilingual Voice AI-Powered Intelligent Tutoring Platform for K-12 Students"
DESCRIPTION = "India's Multilingual Voice AI-Powered Intelligent Tutoring Platform for K-12 Students"
TAGLINE = 'Speak. Explore. Understand.'
SUBJECTS = 'Mathematics · Physics · Chemistry · Biology · Computer Science'
STUDENT_TITLE = NAME + ' • Educational AI'
EDUCATOR_TITLE = NAME + ' • Educator review'
BRAND_REVISION = 'bolomedha-20261130-v1'
LANGUAGE_NOTICE = 'Current prototype: English interface and offline English voice commands. Multilingual support is the product vision; regional-language tutoring and translation are not validated features.'
def download_name(kind,extension):
    import re
    if not re.fullmatch(r'[a-z_]+',kind) or extension not in ('png','svg'):raise ValueError('Unsupported branded export name.')
    return NAME + '_' + kind + '.' + extension
def display_credit(text):
    # Visible adaptation credit only. Never rewrite licensed source bytes or IDs.
    return text.replace('RoboVaani',NAME).replace('RoboVani',NAME)
