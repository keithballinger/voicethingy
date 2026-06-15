from __future__ import annotations

import abc

from poletts.types import PCMAudio, VoiceConfig


class TTSProvider(abc.ABC):
    """Engine-agnostic text-to-speech interface. Concrete providers implement
    `synthesize`; prompt assembly is shared here so every engine builds the
    delivery instruction the same way."""

    @abc.abstractmethod
    def synthesize(
        self, text: str, voice: VoiceConfig, line_style: str | None = None
    ) -> PCMAudio:
        """Return raw PCM audio for `text` spoken as `voice`."""

    @staticmethod
    def effective_style(voice: VoiceConfig, line_style: str | None) -> str | None:
        parts = [p for p in (voice.style, line_style) if p]
        return ", ".join(parts) if parts else None

    @classmethod
    def build_prompt(
        cls, text: str, voice: VoiceConfig, line_style: str | None
    ) -> str:
        style = cls.effective_style(voice, line_style)
        return f"{style}: {text}" if style else text
