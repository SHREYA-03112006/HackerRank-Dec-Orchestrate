"""Offline tests for Gemini adapters; no test here sends network requests."""

import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

CODE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE_DIR))

from providers.gemini import (  # noqa: E402
    GeminiConfigurationError,
    GeminiProvider,
    GeminiProviderError,
    ProviderQuotaExhausted,
    get_gemini_provider,
)


class _Types:
    class GenerateContentConfig:
        def __init__(self, **kwargs):
            self.kwargs = kwargs

    class Part:
        @staticmethod
        def from_bytes(data, mime_type):
            return {"bytes": data, "mime_type": mime_type}


class _Models:
    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error
        self.calls = 0
        self.last = None

    def generate_content(self, **kwargs):
        self.calls += 1
        self.last = kwargs
        if self.error:
            raise self.error
        return self.response


class _FakeClient:
    def __init__(self, model_api):
        self.models = model_api


_DEFAULT_USAGE = object()


def _response(payload, usage=_DEFAULT_USAGE):
    if usage is _DEFAULT_USAGE:
        usage = SimpleNamespace(prompt_token_count=17, candidates_token_count=9)
    return SimpleNamespace(
        text=json.dumps(payload),
        usage_metadata=usage,
    )


def test_gemini_text_adapter_returns_json_and_usage(monkeypatch):
    monkeypatch.setitem(sys.modules, "google.genai", SimpleNamespace(types=_Types))
    api = _Models(response=_response({"allocations": [], "rationale": "mock"}))
    provider = GeminiProvider(_FakeClient(api), "gemini-3.5-flash-lite", "mocked_model")
    result = provider.generate_text('{"test":true}')
    assert result["rationale"] == "mock"
    assert result["_usage"] == {"calls": 1, "input_tokens": 17, "output_tokens": 9}
    assert result["_provider"] == "gemini"
    assert api.calls == 1
    assert api.last["config"].kwargs["response_mime_type"] == "application/json"


def test_gemini_image_adapter_passes_each_image_and_reference(monkeypatch):
    monkeypatch.setitem(sys.modules, "google.genai", SimpleNamespace(types=_Types))
    api = _Models(response=_response({"visual_summary": "mocked", "image_analyses": []}))
    provider = GeminiProvider(_FakeClient(api), "gemini-3.5-flash-lite", "mocked_model")
    result = provider.generate_creative("Analyze", [{"reference": "a.jpg", "data": b"image"}])
    assert result["visual_summary"] == "mocked"
    assert api.calls == 1
    assert api.last["contents"][1] == "Image reference: a.jpg"
    assert api.last["contents"][2] == {"bytes": b"image", "mime_type": "image/jpeg"}


@pytest.mark.parametrize("operation", ["text", "creative"])
def test_missing_usage_metadata_stays_unavailable(monkeypatch, operation):
    monkeypatch.setitem(sys.modules, "google.genai", SimpleNamespace(types=_Types))
    api = _Models(response=_response({"ok": True}, usage=None))
    provider = GeminiProvider(_FakeClient(api), "gemini-3.5-flash-lite")
    if operation == "text":
        result = provider.generate_text("ignored test prompt")
    else:
        result = provider.generate_creative("ignored test prompt", [])
    assert result["_usage"] == {"calls": 1, "input_tokens": None, "output_tokens": None}


@pytest.mark.parametrize("operation", ["text", "creative"])
def test_explicit_zero_usage_metadata_remains_zero(monkeypatch, operation):
    monkeypatch.setitem(sys.modules, "google.genai", SimpleNamespace(types=_Types))
    api = _Models(response=_response(
        {"ok": True}, usage=SimpleNamespace(prompt_token_count=0, candidates_token_count=0)
    ))
    provider = GeminiProvider(_FakeClient(api), "gemini-3.5-flash-lite")
    if operation == "text":
        result = provider.generate_text("ignored test prompt")
    else:
        result = provider.generate_creative("ignored test prompt", [])
    assert result["_usage"] == {"calls": 1, "input_tokens": 0, "output_tokens": 0}


def test_quota_error_is_sanitized_and_never_retried(monkeypatch):
    monkeypatch.setitem(sys.modules, "google.genai", SimpleNamespace(types=_Types))
    api = _Models(error=_FakeGoogleError(429, "RESOURCE_EXHAUSTED", "secret key and response body"))
    provider = GeminiProvider(_FakeClient(api), "gemini-3.5-flash-lite")
    with pytest.raises(ProviderQuotaExhausted, match="google_status_category=RESOURCE_EXHAUSTED") as exc:
        provider.generate_text("hello")
    assert "secret-value" not in str(exc.value)
    assert exc.value.exception_class == "_FakeGoogleError"
    assert exc.value.http_status_code == 429
    assert exc.value.google_status_category == "RESOURCE_EXHAUSTED"
    assert "response body" not in str(exc.value)
    assert api.calls == 1
    assert provider.request_attempts == 1


class _FakeGoogleError(Exception):
    def __init__(self, code, status, message):
        super().__init__(message)
        self.code = code
        self.status = status
        self.response = SimpleNamespace(status_code=code, headers={"Authorization": "secret-header"})


@pytest.mark.parametrize(
    "error,expected_code,expected_category",
    [
        (_FakeGoogleError(403, "PERMISSION_DENIED", "sensitive response"), 403, "PERMISSION_DENIED"),
        (_FakeGoogleError(400, "INVALID_ARGUMENT", "sensitive response"), 400, "INVALID_ARGUMENT"),
        (_FakeGoogleError(404, "NOT_FOUND", "sensitive response"), 404, "NOT_FOUND"),
        (_FakeGoogleError(429, "RESOURCE_EXHAUSTED", "sensitive response"), 429, "RESOURCE_EXHAUSTED"),
        (_FakeGoogleError(503, "UNAVAILABLE", "sensitive response"), 503, "UNAVAILABLE"),
        (_FakeGoogleError(418, "UNRECOGNIZED_STATUS", "sensitive response"), 418, "UNKNOWN"),
        (TimeoutError("request payload and secret"), None, "NETWORK_ERROR"),
    ],
)
def test_provider_errors_expose_only_safe_diagnostic_fields(monkeypatch, error, expected_code, expected_category):
    monkeypatch.setitem(sys.modules, "google.genai", SimpleNamespace(types=_Types))
    api = _Models(error=error)
    provider = GeminiProvider(_FakeClient(api), "gemini-3.5-flash-lite")
    with pytest.raises(GeminiProviderError) as caught:
        provider.generate_text("private prompt")
    diagnostic = caught.value
    assert diagnostic.exception_class == type(error).__name__
    assert diagnostic.http_status_code == expected_code
    assert diagnostic.google_status_category == expected_category
    assert "sensitive response" not in str(diagnostic)
    assert "secret" not in str(diagnostic)
    assert "private prompt" not in str(diagnostic)
    assert api.calls == 1
    assert provider.request_attempts == 1


def test_factory_requires_explicit_no_billing_confirmation(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.setenv("VISION_PROVIDER", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("GEMINI_ZERO_COST_CONFIRMED", "false")
    with pytest.raises(GeminiConfigurationError, match="no linked billing account"):
        get_gemini_provider(client=_FakeClient(_Models()))


def test_factory_rejects_non_allowlisted_paid_or_unknown_model(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.setenv("VISION_PROVIDER", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("GEMINI_ZERO_COST_CONFIRMED", "true")
    monkeypatch.setenv("LLM_MODEL", "some-paid-model")
    with pytest.raises(GeminiConfigurationError, match="zero-cost allowlist"):
        get_gemini_provider(client=_FakeClient(_Models()))


@pytest.mark.skipif(
    os.getenv("RUN_GEMINI_CONNECTIVITY") != "1" or os.getenv("GEMINI_CONNECTIVITY_APPROVED") != "YES",
    reason="Requires explicit user approval and a single real Gemini API call",
)
def test_optional_single_request_gemini_connectivity():
    provider = get_gemini_provider(model_env="LLM_MODEL")
    response = provider.generate_text('{"prompt":"Reply with JSON {\\"ok\\":true}."}')
    assert response.get("ok") is True
