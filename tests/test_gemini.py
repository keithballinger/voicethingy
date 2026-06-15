import pytest

from poletts.providers.gemini import GeminiProvider
from poletts.types import VoiceConfig


def test_missing_api_key_raises(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="GEMINI_API_KEY"):
        GeminiProvider()


def test_synthesize_requires_gemini_voice(monkeypatch):
    # Key present so construction succeeds; the missing 'gemini_voice' must be
    # caught before any network call.
    provider = GeminiProvider(api_key="dummy-key")
    voice = VoiceConfig(name="NARRATOR", style="deep")  # no params
    with pytest.raises(RuntimeError, match="gemini_voice"):
        provider.synthesize("Hello.", voice)


def test_synthesize_raises_on_empty_response(monkeypatch):
    provider = GeminiProvider(api_key="dummy-key")
    voice = VoiceConfig(name="NARRATOR", params={"gemini_voice": "Charon"})

    class _EmptyResp:
        candidates = []

    class _FakeModels:
        def generate_content(self, **kwargs):
            return _EmptyResp()

    class _FakeClient:
        models = _FakeModels()

    # Bypass real SDK client creation.
    monkeypatch.setattr(provider, "_client_lazy", lambda: _FakeClient())
    with pytest.raises(RuntimeError, match="no audio"):
        provider.synthesize("Hello.", voice)
