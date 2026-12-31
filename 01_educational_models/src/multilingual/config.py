"""Language capabilities are independent; a registry entry is not a support claim."""
from dataclasses import dataclass

# Invalidate earlier experimental translations after stricter terminology guards.
REVISION = 'phase9a-20261202-v6-fail-closed-translation'
LANGUAGES = {
    'en': ('English', 'available'),
    'hi': ('हिन्दी (Hindi)', 'experimental_text'),
    'hi-Latn': ('Hinglish', 'experimental_text'),
    **{code: (name, 'planned') for code, name in (
        ('pa','Punjabi'),('bn','Bengali'),('mr','Marathi'),('ta','Tamil'),
        ('te','Telugu'),('gu','Gujarati'),('kn','Kannada'),('ml','Malayalam'))},
}
TEXT_LANGUAGES = ('en', 'hi', 'hi-Latn')

@dataclass(frozen=True)
class LanguagePreferences:
    input_language: str = 'auto'
    explanation_language: str = 'en'
    speech_recognition_language: str = 'en'
    speech_synthesis_language: str = 'off'
    interface_language: str = 'en'

    def __post_init__(self):
        if self.input_language not in ('auto', *TEXT_LANGUAGES):
            raise ValueError('Input language is not implemented.')
        if self.explanation_language not in TEXT_LANGUAGES or self.interface_language not in TEXT_LANGUAGES:
            raise ValueError('Text language is not implemented.')
        if self.speech_recognition_language != 'en' or self.speech_synthesis_language not in ('off', 'match'):
            raise ValueError('Speech recognition requires English; synthesis must be off or match the displayed language.')

UI = {
    'en': dict(question='Your educational question',submit='✨ Classify & Generate Answer',reset='↺ New question'),
    'hi': dict(question='आपका शैक्षिक प्रश्न',submit='✨ वर्गीकरण और उत्तर',reset='↺ नया प्रश्न'),
    'hi-Latn': dict(question='Aapka educational sawaal',submit='✨ Classify karein aur uttar paayein',reset='↺ Naya sawaal'),
}

def label(code):
    return 'Auto (heuristic)' if code == 'auto' else LANGUAGES[code][0]

def speech_capabilities():
    return dict(recognition_languages=('en',), synthesis_languages=('en','hi'),
                question_dictation=True, multilingual_microphone_verified=False,
                note='English recognition requires local Vosk. Playback requires a matching installed local voice; Hinglish synthesis is unavailable.')

SAFETY_NOTICE = {
    'en': 'Hindi/Hinglish text is experimental. Confirm the English interpretation before solving. Voice currently uses the existing English Vosk model only.',
    'hi': 'हिन्दी/Hinglish पाठ प्रयोगात्मक है। हल करने से पहले अंग्रेज़ी रूप जाँचकर पुष्टि करें। आवाज़ पहचान अभी केवल अंग्रेज़ी Vosk मॉडल से होती है।',
    'hi-Latn': 'Hindi/Hinglish text experimental hai. Solve karne se pehle English interpretation check aur confirm karein. Voice abhi English Vosk model par hai.',
}
