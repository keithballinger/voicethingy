from __future__ import annotations

from poletts.providers.base import TTSProvider


def get_provider(name: str, model: str | None = None) -> TTSProvider:
    """Return a TTSProvider for `name`. Engine modules are imported lazily so a
    missing engine SDK never breaks unrelated code paths."""
    key = name.lower()
    if key == "gemini":
        from poletts.providers.gemini import GeminiProvider

        return GeminiProvider(model=model) if model else GeminiProvider()
    raise ValueError(f"Unknown provider '{name}'. Available: gemini")
