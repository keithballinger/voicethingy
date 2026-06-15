from __future__ import annotations

import os

from poletts.providers.base import TTSProvider
from poletts.types import PCMAudio, VoiceConfig

# Gemini TTS returns mono, 16-bit, 24 kHz signed little-endian PCM.
_OUTPUT_SAMPLE_RATE = 24000


class GeminiProvider(TTSProvider):
    def __init__(
        self,
        model: str = "gemini-2.5-flash-preview-tts",
        api_key: str | None = None,
    ):
        self.model = model
        self._api_key = api_key or os.environ.get("GEMINI_API_KEY")
        if not self._api_key:
            raise RuntimeError(
                "GEMINI_API_KEY is not set. Get a key at "
                "https://aistudio.google.com/apikey then `export GEMINI_API_KEY=...`"
            )
        self._client = None  # lazily created so tests/imports don't need the SDK

    def _client_lazy(self):
        if self._client is None:
            from google import genai

            self._client = genai.Client(api_key=self._api_key)
        return self._client

    def synthesize(
        self, text: str, voice: VoiceConfig, line_style: str | None = None
    ) -> PCMAudio:
        gemini_voice = voice.params.get("gemini_voice")
        if not gemini_voice:
            raise RuntimeError(
                f"Voice '{voice.name}' is missing required key 'gemini_voice' "
                "for the gemini provider."
            )
        prompt = self.build_prompt(text, voice, line_style)

        from google.genai import types

        client = self._client_lazy()
        response = client.models.generate_content(
            model=self.model,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_modalities=["AUDIO"],
                speech_config=types.SpeechConfig(
                    voice_config=types.VoiceConfig(
                        prebuilt_voice_config=types.PrebuiltVoiceConfig(
                            voice_name=gemini_voice
                        )
                    )
                ),
            ),
        )
        candidates = response.candidates or []
        parts = candidates[0].content.parts if candidates and candidates[0].content else []
        if not parts or parts[0].inline_data is None:
            raise RuntimeError(
                f"Gemini returned no audio for voice '{voice.name}'. "
                "The request may have been blocked or the model returned no audio part. "
                f"Response: {response!r}"
            )
        data = parts[0].inline_data.data
        return PCMAudio(
            data=data, sample_rate=_OUTPUT_SAMPLE_RATE, channels=1, sample_width=2
        )
