"""Bounded, local Ollama calls with explicit transport and response validation."""
import json
import re
import time
from threading import local,BoundedSemaphore

_REQUEST_LIMITER=BoundedSemaphore(1)

import requests

from local_config import get_settings


class OllamaError(RuntimeError):
    pass


class OllamaChapterError(OllamaError):
    """A completed response failed exact chapter selection, not transport."""


class OllamaTruncatedError(OllamaError):
    """Preserve evidence for a bounded answer repair without accepting a fragment."""
    def __init__(self, response, metadata):
        super().__init__('Ollama output was truncated. Retry with a shorter question.')
        self.response = response
        self.metadata = metadata
    pass


def parse_json_object(text):
    if not isinstance(text, str):
        raise OllamaError('Ollama JSON response must be text.')
    cleaned = re.sub(r'^```(?:json)?\s*|\s*```$', '', text.strip(), flags=re.IGNORECASE)
    try:
        value = json.loads(cleaned)
    except (ValueError, TypeError) as exc:
        raise OllamaError('Ollama returned malformed JSON. Retry the request.') from exc
    if not isinstance(value, dict):
        raise OllamaError('Ollama returned JSON without an object.')
    return value


class OllamaClient:
    def __init__(self, settings=None):
        self.settings = settings or get_settings()
        self._telemetry = local()

    @property
    def last_generation(self):
        return getattr(self._telemetry, 'value', {})

    def generate(self, prompt, *, json_mode=False, answer=False, schema=None, max_tokens=None):
        started = time.perf_counter()
        self._telemetry.value = {}
        payload = {'model': self.settings.ollama_model, 'prompt': prompt, 'stream': False,
                   'options': {'temperature': 0, 'seed': 42, 'num_ctx': 4096, 'num_predict': 900 if answer else 120}}
        if max_tokens is not None:
            if type(max_tokens) is not int or not 1 <= max_tokens <= 2000:
                raise ValueError('max_tokens must be an integer between 1 and 2000.')
            payload['options']['num_predict'] = max_tokens
        if schema is not None:
            payload['format'] = schema
        elif json_mode:
            payload['format'] = 'json'
        from beta_security import beta_enabled,charge_inference,SecurityError
        try:charge_inference()
        except SecurityError as exc:raise OllamaError(str(exc)) from None
        queue_start=time.perf_counter()
        acquired=(_REQUEST_LIMITER.acquire(blocking=False) if beta_enabled() else
                  _REQUEST_LIMITER.acquire(timeout=self.settings.ollama_queue_timeout))
        if not acquired:
            raise OllamaError('The local tutor is busy. Please retry shortly.')
        queued=time.perf_counter()-queue_start
        try:
            # Explicitly ignore HTTP proxy environment variables for local traffic.
            with requests.Session() as session:
                session.trust_env = False
                response = session.post(self.settings.ollama_url + '/api/generate', json=payload,
                                        timeout=(5, self.settings.answer_timeout if answer else self.settings.chapter_timeout),
                                        allow_redirects=False)
            if response.status_code == 404:
                raise OllamaError(f'Local model {self.settings.ollama_model} is missing. Install it with ollama pull {self.settings.ollama_model}.')
            if 300 <= response.status_code < 400:
                raise OllamaError('Ollama redirected the request; redirects are disabled to keep inference local.')
            response.raise_for_status()
            envelope = response.json()
        except requests.Timeout as exc:
            raise OllamaError('Ollama timed out. Your question is unchanged; retry explicitly or shorten it.') from exc
        except requests.ConnectionError as exc:
            raise OllamaError('Cannot connect to local Ollama. Start it with ollama serve.') from exc
        except requests.RequestException as exc:
            raise OllamaError('Ollama request failed. Check service availability and access configuration.') from exc
        except ValueError as exc:
            raise OllamaError('Ollama returned an invalid JSON envelope.') from exc
        finally:
            _REQUEST_LIMITER.release()
        if not isinstance(envelope, dict):
            raise OllamaError('Ollama returned an invalid response envelope.')
        if envelope.get('error'):
            raise OllamaError('Ollama reported a service error. Check the local service configuration.')
        self._telemetry.value = {key: envelope.get(key) for key in
            ('done', 'done_reason', 'prompt_eval_count', 'eval_count', 'total_duration', 'load_duration', 'prompt_eval_duration', 'eval_duration')}
        self._telemetry.value.update({'elapsed_seconds': time.perf_counter() - started,
            'model': self.settings.ollama_model, 'options': payload['options'].copy(), 'prompt_chars': len(prompt),
            'queue_wait_seconds':queued})
        text = envelope.get('response')
        if isinstance(text,str) and (envelope.get('done') is not True or envelope.get('done_reason') == 'length'):
            raise OllamaTruncatedError(text, self.last_generation.copy())
        if not isinstance(text, str) or not text.strip():
            raise OllamaError('Ollama returned an empty answer.')
        return text.strip()

    def chapter(self, prompt, chapters):
        schema = {'type': 'object', 'properties': {'chapter': {'type': 'string', 'enum': list(chapters) + ['Uncertain chapter']}},
                  'required': ['chapter'], 'additionalProperties': False}
        result = parse_json_object(self.generate(prompt, schema=schema))
        chapter = result.get('chapter')
        if chapter not in chapters or not isinstance(chapter, str):
            raise OllamaChapterError('Ollama did not select an exact supported chapter label.')
        return chapter
