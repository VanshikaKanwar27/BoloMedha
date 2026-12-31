"""Local-only configuration. Environment overrides contain no personal paths."""
import os
import math
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

BASE = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class Settings:
    models: Path = BASE / 'models'
    ollama_url: str = 'http://localhost:11434'
    ollama_model: str = 'qwen2.5:3b'
    chapter_timeout: float = 90
    answer_timeout: float = 180
    max_question_chars: int = 4000
    allow_remote_ollama: bool = False
    ollama_queue_timeout: float = 180

    def __post_init__(self):
        url = urlparse(self.ollama_url)
        local=url.hostname in ('localhost','127.0.0.1','::1')
        from beta_security import beta_enabled
        if beta_enabled() and not local:raise ValueError('Restricted beta requires loopback-only Ollama.')
        if (url.scheme not in ('http','https') or not url.hostname or (not local and (not self.allow_remote_ollama or url.scheme!='https'))
                or url.username or url.password or url.query or url.fragment or url.path not in ('', '/')):
            raise ValueError('Ollama URL must be a local HTTP loopback address, e.g. http://localhost:11434.')
        if (not math.isfinite(self.chapter_timeout) or not math.isfinite(self.answer_timeout)
                or self.chapter_timeout <= 0 or self.answer_timeout <= 0 or not math.isfinite(self.ollama_queue_timeout) or self.ollama_queue_timeout<=0):
            raise ValueError('Timeouts must be positive.')


def get_settings():
    raw_models=Path(os.getenv('ROBOVAANI_MODELS_DIR',str(BASE/'models'))).expanduser()
    if not raw_models.is_absolute(): raw_models=BASE.parent/raw_models
    return Settings(models=raw_models.resolve(),
                    ollama_url=os.getenv('ROBOVAANI_OLLAMA_URL', 'http://localhost:11434').rstrip('/'),
                    ollama_model=os.getenv('ROBOVAANI_OLLAMA_MODEL', 'qwen2.5:3b'),
                    chapter_timeout=float(os.getenv('ROBOVAANI_CHAPTER_TIMEOUT', '90')),
                    answer_timeout=float(os.getenv('ROBOVAANI_ANSWER_TIMEOUT', '180')),
                    allow_remote_ollama=os.getenv('ROBOVAANI_ALLOW_REMOTE_OLLAMA')=='1',
                    ollama_queue_timeout=float(os.getenv('ROBOVAANI_OLLAMA_QUEUE_TIMEOUT','180')))
