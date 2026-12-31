"""Groq-hosted inference adapter compatible with the BoloMedha tutor."""
import os
import time
from threading import local, BoundedSemaphore
import requests
from ollama_client import OllamaError, OllamaTruncatedError
_REQUEST_LIMITER = BoundedSemaphore(2)
MODEL = "openai/gpt-oss-20b"
ENDPOINT = "https://api.groq.com/openai/v1/chat/completions"
def _api_key():
    key = os.getenv("GROQ_API_KEY")
    if key:
        return key
    try:
        import streamlit as st
        key = st.secrets.get("GROQ_API_KEY", "")
    except Exception:
        key = ""
    if not isinstance(key, str) or not key.strip():
        raise OllamaError("Hosted AI is not configured. Please contact the administrator.")
    return key.strip()
class GroqClient:
    def __init__(self, model=MODEL, timeout=90):
        self.model = model
        self.timeout = timeout
        self._telemetry = local()
    @property
    def last_generation(self):
        return getattr(self._telemetry, "value", {})
    def generate(self, prompt, *, json_mode=False, answer=False,
                 schema=None, max_tokens=None):
        if not isinstance(prompt, str) or not prompt.strip():
            raise OllamaError("The AI request was empty.")
        if max_tokens is not None:
            if type(max_tokens) is not int or not 1 <= max_tokens <= 2000:
                raise ValueError("max_tokens must be an integer between 1 and 2000.")
        started = time.perf_counter()
        self._telemetry.value = {}
        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.00000001,
            "max_completion_tokens": max_tokens or (1000 if answer else 300),
        }
        if schema is not None:
            payload["response_format"] = {
                "type": "json_schema",
                "json_schema": {
                    "name": "tutor_response",
                    "strict": True,
                    "schema": schema,
                },
            }
        elif json_mode:
            payload["response_format"] = {"type": "json_object"}
        from beta_security import charge_inference, SecurityError
        try:
            charge_inference()
        except SecurityError as exc:
            raise OllamaError(str(exc)) from None
        acquired = _REQUEST_LIMITER.acquire(timeout=10)
        if not acquired:
            raise OllamaError("The AI service is busy. Please retry shortly.")
        try:
            headers = {
                "Authorization": "Bearer " + _api_key(),
                "Content-Type": "application/json",
            }
            with requests.Session() as session:
                response = session.post(
                    ENDPOINT,
                    headers=headers,
                    json=payload,
                    timeout=(10, self.timeout),
                    allow_redirects=False,
                )
            if response.status_code == 429:
                raise OllamaError(
                    "The free AI request limit has been reached. Please try again later."
                )
            if response.status_code in (401, 403):
                raise OllamaError(
                    "Hosted AI authentication failed. Please contact the administrator."
                )
            if response.status_code == 404:
                raise OllamaError(
                    "The configured AI model is unavailable. Please contact the administrator."
                )
            if response.status_code >= 500:
                raise OllamaError(
                    "The hosted AI service is temporarily unavailable. Please retry later."
                )
            if 300 <= response.status_code < 400:
                raise OllamaError("The hosted AI service returned an unexpected redirect.")
            response.raise_for_status()
            try:
                envelope = response.json()
            except ValueError as exc:
                raise OllamaError("The hosted AI service returned an invalid response.") from exc
        except requests.Timeout as exc:
            raise OllamaError("The AI request timed out. Please retry with a shorter question.") from exc
        except requests.ConnectionError as exc:
            raise OllamaError("Cannot connect to the hosted AI service. Please retry later.") from exc
        except requests.RequestException as exc:
            raise OllamaError("The hosted AI request failed. Please retry later.") from exc
        finally:
            _REQUEST_LIMITER.release()
        try:
            choice = envelope["choices"][0]
            message = choice["message"]
            text = message["content"]
            finish_reason = choice.get("finish_reason")
        except (KeyError, IndexError, TypeError):
            raise OllamaError("The hosted AI service returned an invalid response.") from None
        usage = envelope.get("usage", {})
        self._telemetry.value = {
            "done": True,
            "done_reason": finish_reason,
            "prompt_eval_count": usage.get("prompt_tokens"),
            "eval_count": usage.get("completion_tokens"),
            "elapsed_seconds": time.perf_counter() - started,
            "model": self.model,
            "prompt_chars": len(prompt),
        }
        if finish_reason == "length":
            raise OllamaTruncatedError(text or "", self.last_generation.copy())
        if not isinstance(text, str) or not text.strip():
            raise OllamaError("The hosted AI service returned an empty answer.")
        return text.strip()
