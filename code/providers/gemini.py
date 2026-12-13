"""Gemini adapter. No retries, grounding, provider switching, or model switching."""

import json
import os
from dataclasses import dataclass, field
from typing import Any, Dict, Optional

from dotenv import load_dotenv


def _reported_token_count(usage: Any, attribute: str) -> Optional[int]:
    """Return a token count only when the SDK actually supplied a valid value."""
    if usage is None:
        return None
    value = getattr(usage, attribute, None)
    if value is None or isinstance(value, bool):
        return None
    try:
        return int(value)
    except (TypeError, ValueError, OverflowError):
        return None


class GeminiConfigurationError(RuntimeError):
    """Gemini is not configured for the explicit zero-cost mode."""


GOOGLE_STATUS_CATEGORIES = {
    "PERMISSION_DENIED",
    "INVALID_ARGUMENT",
    "NOT_FOUND",
    "RESOURCE_EXHAUSTED",
    "UNAVAILABLE",
    "UNKNOWN",
    "NETWORK_ERROR",
}


class GeminiProviderError(RuntimeError):
    """Sanitized provider failure metadata; contains no response/body text."""

    def __init__(self, exception_class: str, http_status_code: Optional[int], google_status_category: str):
        if google_status_category not in GOOGLE_STATUS_CATEGORIES:
            google_status_category = "UNKNOWN"
        self.exception_class = exception_class
        self.http_status_code = http_status_code
        self.google_status_category = google_status_category
        super().__init__(
            f"Gemini request failed: exception_class={exception_class}; "
            f"http_status_code={http_status_code if http_status_code is not None else 'unavailable'}; "
            f"google_status_category={google_status_category}"
        )


class ProviderQuotaExhausted(GeminiProviderError):
    """The configured Gemini quota is unavailable or exhausted."""


@dataclass
class GeminiProvider:
    client: Any
    model: str
    source: str = "real_model"
    request_attempts: int = field(default=0, init=False)

    def generate_text(self, prompt: str) -> Dict[str, Any]:
        from google.genai import types
        try:
            self.request_attempts += 1
            response = self.client.models.generate_content(
                model=self.model,
                contents=prompt,
                config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0.2),
            )
        except Exception as exc:
            _raise_sanitized_provider_error(exc)
        text = getattr(response, "text", None)
        if not text:
            raise RuntimeError("Gemini returned an empty response")
        try:
            result = json.loads(text)
        except (TypeError, json.JSONDecodeError) as exc:
            raise RuntimeError("Gemini returned invalid JSON") from exc
        usage = getattr(response, "usage_metadata", None)
        result["_usage"] = {
            "calls": 1,
            "input_tokens": _reported_token_count(usage, "prompt_token_count"),
            "output_tokens": _reported_token_count(usage, "candidates_token_count"),
        }
        result["_provider"] = "gemini"
        result["_model"] = self.model
        result["_analysis_source"] = self.source
        return result

    def generate_creative(self, prompt: str, images: list[dict[str, Any]]) -> Dict[str, Any]:
        from google.genai import types

        contents: list[Any] = [prompt]
        for image in images:
            contents.extend([
                f"Image reference: {image['reference']}",
                types.Part.from_bytes(data=image["data"], mime_type="image/jpeg"),
            ])
        try:
            self.request_attempts += 1
            response = self.client.models.generate_content(
                model=self.model,
                contents=contents,
                config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0.2),
            )
        except Exception as exc:
            _raise_sanitized_provider_error(exc)
        text = getattr(response, "text", None)
        if not text:
            raise RuntimeError("Gemini returned an empty creative analysis")
        try:
            result = json.loads(text)
        except (TypeError, json.JSONDecodeError) as exc:
            raise RuntimeError("Gemini returned invalid creative JSON") from exc
        usage = getattr(response, "usage_metadata", None)
        result["_usage"] = {
            "calls": 1,
            "input_tokens": _reported_token_count(usage, "prompt_token_count"),
            "output_tokens": _reported_token_count(usage, "candidates_token_count"),
        }
        result["_provider"] = "gemini"
        result["_model"] = self.model
        result["_analysis_source"] = self.source
        return result


def _classify_provider_error(exc: Exception) -> tuple[Optional[int], str]:
    """Extract only status metadata; never inspect/return exception text or bodies."""
    raw_code = getattr(exc, "code", None)
    http_code = raw_code if isinstance(raw_code, int) and 100 <= raw_code <= 599 else None
    response = getattr(exc, "response", None)
    if http_code is None:
        response_code = getattr(response, "status_code", None)
        if isinstance(response_code, int) and 100 <= response_code <= 599:
            http_code = response_code

    raw_status = getattr(exc, "status", None)
    if not isinstance(raw_status, str):
        raw_status = raw_code if isinstance(raw_code, str) else ""
    status = raw_status.strip().upper()
    if status in GOOGLE_STATUS_CATEGORIES:
        return http_code, status

    class_names = {cls.__name__.lower() for cls in type(exc).__mro__}
    module_name = type(exc).__module__.lower()
    if (
        issubclass(type(exc), (TimeoutError, ConnectionError))
        or "timeout" in class_names
        or "connecterror" in class_names
        or "networkerror" in class_names
        or module_name.startswith(("httpx", "requests", "urllib3", "socket"))
    ):
        return http_code, "NETWORK_ERROR"

    if http_code in (401, 403):
        return http_code, "PERMISSION_DENIED"
    if http_code == 400:
        return http_code, "INVALID_ARGUMENT"
    if http_code == 404:
        return http_code, "NOT_FOUND"
    if http_code == 429:
        return http_code, "RESOURCE_EXHAUSTED"
    if http_code in (500, 502, 503, 504, 529):
        return http_code, "UNAVAILABLE"
    return http_code, "UNKNOWN"


def _raise_sanitized_provider_error(exc: Exception) -> None:
    """Raise a safe diagnostic and discard the raw exception from its chain."""
    http_code, category = _classify_provider_error(exc)
    diagnostic_type = ProviderQuotaExhausted if category == "RESOURCE_EXHAUSTED" else GeminiProviderError
    raise diagnostic_type(type(exc).__name__, http_code, category) from None


def get_gemini_provider(
    *,
    model_env: str = "LLM_MODEL",
    client: Optional[Any] = None,
    source: str = "real_model",
) -> GeminiProvider:
    """Construct a Gemini provider only after explicit no-billing confirmation."""
    load_dotenv()
    load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))
    if os.getenv("LLM_PROVIDER", "gemini").strip().lower() != "gemini":
        raise GeminiConfigurationError("LLM_PROVIDER must be gemini; provider switching is disabled.")
    if os.getenv("VISION_PROVIDER", "gemini").strip().lower() != "gemini":
        raise GeminiConfigurationError("VISION_PROVIDER must be gemini; provider switching is disabled.")
    if os.getenv("GEMINI_ZERO_COST_CONFIRMED", "").strip().lower() != "true":
        raise GeminiConfigurationError(
            "Set GEMINI_ZERO_COST_CONFIRMED=true only after confirming this project has no linked billing account and has Free Tier access."
        )
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        raise GeminiConfigurationError("GEMINI_API_KEY is not configured.")
    model = os.getenv(model_env, "gemini-3.5-flash-lite").strip()
    # Strict allowlist: no paid-only / unknown model can be selected through config.
    allowed_models = {"gemini-3.5-flash-lite", "gemini-3.1-flash-lite"}
    if model not in allowed_models:
        raise GeminiConfigurationError(f"Model {model!r} is not in the zero-cost allowlist.")
    if client is None:
        from google import genai
        from google.genai import types

        client = genai.Client(
            api_key=key,
            http_options=types.HttpOptions(
                retry_options=types.HttpRetryOptions(attempts=1),
            ),
        )
    return GeminiProvider(client=client, model=model, source=source)
