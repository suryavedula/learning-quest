"""The one place the app talks to a language model. Swap providers here."""
import json
from typing import Protocol

from app.config import get_settings

TIMEOUT_S = 5  # interactive: fail fast and fall back


class LLMError(Exception):
    pass


class LLM(Protocol):
    def json(self, system: str, user: str, schema: dict) -> dict: ...


class OpenAILLM:
    def __init__(self, api_key: str, model: str):
        from openai import OpenAI

        self._client = OpenAI(api_key=api_key, timeout=TIMEOUT_S, max_retries=0)
        self._model = model

    def json(self, system: str, user: str, schema: dict) -> dict:
        try:
            resp = self._client.responses.create(
                model=self._model,
                instructions=system,
                input=user,
                text={"format": {"type": "json_schema", "name": "out", "schema": schema, "strict": True}},
            )
            return json.loads(resp.output_text)
        except Exception as e:  # network, auth, rate limit, bad JSON
            raise LLMError(str(e)) from e


class NullLLM:
    """Used when no API key/model is configured: every call falls back."""

    def json(self, system: str, user: str, schema: dict) -> dict:
        raise LLMError("No OpenAI key or model configured")


class FakeLLM:
    def __init__(self, responses: list[dict]):
        self._responses = list(responses)

    def json(self, system: str, user: str, schema: dict) -> dict:
        if not self._responses:
            raise LLMError("FakeLLM exhausted")
        return self._responses.pop(0)


def make_llm() -> LLM:
    s = get_settings()
    if s.openai_api_key and s.openai_model:
        return OpenAILLM(s.openai_api_key, s.openai_model)
    return NullLLM()
