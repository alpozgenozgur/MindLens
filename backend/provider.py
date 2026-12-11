import re
import threading
from typing import TypeVar
from urllib.parse import urlsplit

import httpx
from pydantic import BaseModel, ValidationError

from .config import Settings

Output = TypeVar("Output", bound=BaseModel)


class ProviderError(Exception):
    pass


class UnsupportedJSON(ProviderError):
    pass


def parse_json(text: str, schema: type[Output]) -> Output | None:
    fenced = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", text.strip(), re.S | re.I)
    try:
        return schema.model_validate_json(fenced[1] if fenced else text)
    except ValidationError:
        return None


class Provider:
    def __init__(self, settings: Settings, transport=None):
        self.settings = settings
        self.json_supported: bool | None = None
        self.transport = transport
        self.usage_lock = threading.Lock()
        self.usage = {"completed_calls": 0, "reported_usage_calls": 0, "input_tokens": 0, "output_tokens": 0}

    def complete(self, messages: list[dict[str, str]], *, json_mode: bool = False) -> str:
        parsed = urlsplit(self.settings.base_url)
        if (parsed.scheme not in {"https", "http"} or not parsed.hostname or parsed.username
                or parsed.password or parsed.query or parsed.fragment
                or (parsed.scheme == "http" and parsed.hostname not in {"127.0.0.1", "localhost", "::1"})):
            raise ProviderError("Configure a valid OPENAI_BASE_URL. Non-loopback providers require HTTPS.")
        if not self.settings.provider_configured:
            raise ProviderError("Set OPENAI_API_KEY and OPENAI_MODEL in the server .env file.")
        payload = {"model": self.settings.model, "messages": messages}
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        try:
            with httpx.Client(timeout=httpx.Timeout(45.0, connect=8.0), transport=self.transport,
                              follow_redirects=False) as client:
                response = client.post(self.settings.base_url.rstrip("/") + "/chat/completions",
                                       json=payload, headers={"Authorization": f"Bearer {self.settings.api_key}"})
        except httpx.RequestError:
            raise ProviderError("The configured model provider could not be reached. Try again.") from None
        if response.status_code in {400, 422} and json_mode:
            raise UnsupportedJSON("The provider declined the JSON request.")
        if response.status_code in {401, 403}:
            raise ProviderError("The provider rejected authentication. Check OPENAI_API_KEY and model access.")
        if response.status_code == 404:
            raise ProviderError("The provider could not find the endpoint or model. Check OPENAI_BASE_URL and OPENAI_MODEL.")
        if response.status_code == 429:
            raise ProviderError("The model provider is rate-limiting requests or has no quota. Try again later.")
        if not response.is_success:
            raise ProviderError(f"The model provider returned HTTP {response.status_code}.")
        try:
            data = response.json()
            choice = data["choices"][0]
            text = choice["message"]["content"]
        except (ValueError, TypeError, KeyError, IndexError):
            raise ProviderError("The provider did not return a compatible chat completion.") from None
        if not isinstance(text, str) or not text.strip() or choice.get("finish_reason") in {"length", "content_filter"}:
            raise ProviderError("The provider returned an empty or incomplete reply.")
        usage = data.get("usage")
        with self.usage_lock:
            self.usage["completed_calls"] += 1
            if isinstance(usage, dict) and all(isinstance(usage.get(key), int)
                                               for key in ("prompt_tokens", "completion_tokens")):
                self.usage["reported_usage_calls"] += 1
                self.usage["input_tokens"] += usage["prompt_tokens"]
                self.usage["output_tokens"] += usage["completion_tokens"]
        return text.strip()

    def formatted(self, messages: list[dict[str, str]], schema: type[Output], *,
                  plain_fallback: list[dict[str, str]] | None = None) -> Output | str | None:
        mode = self.settings.json_mode
        if mode not in {"auto", "json", "text"}:
            raise ProviderError("OPENAI_JSON_MODE must be auto, json or text.")
        if mode == "json" or (mode == "auto" and self.json_supported is not False):
            try:
                text = self.complete(messages, json_mode=True)
            except UnsupportedJSON:
                if mode == "json":
                    raise
                self.json_supported = False
            else:
                parsed = parse_json(text, schema)
                if parsed is not None:
                    self.json_supported = True
                    return parsed
                if mode == "json":
                    raise ProviderError("The provider returned JSON that did not match the response schema.")
        if plain_fallback is not None:
            return self.complete(plain_fallback)
        return parse_json(self.complete(messages), schema)
