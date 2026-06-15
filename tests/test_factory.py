import pytest

from poletts.providers import get_provider
from poletts.providers.gemini import GeminiProvider


def test_get_gemini_provider(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "dummy-key")
    provider = get_provider("gemini")
    assert isinstance(provider, GeminiProvider)


def test_get_gemini_provider_with_model(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "dummy-key")
    provider = get_provider("gemini", model="gemini-2.5-pro-preview-tts")
    assert provider.model == "gemini-2.5-pro-preview-tts"


def test_unknown_provider_raises():
    with pytest.raises(ValueError, match="Unknown provider"):
        get_provider("acme")
