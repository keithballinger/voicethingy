from poletts.providers.base import TTSProvider
from poletts.types import VoiceConfig


class _Dummy(TTSProvider):
    def synthesize(self, text, voice, line_style=None):
        return None


def test_build_prompt_with_voice_style():
    v = VoiceConfig(name="N", style="a deep narrator")
    assert _Dummy().build_prompt("Hello.", v, None) == "a deep narrator: Hello."


def test_build_prompt_combines_line_style():
    v = VoiceConfig(name="N", style="a deep narrator")
    assert _Dummy().build_prompt("Hello.", v, "whispered") == (
        "a deep narrator, whispered: Hello."
    )


def test_build_prompt_no_style_returns_text():
    v = VoiceConfig(name="N")
    assert _Dummy().build_prompt("Hello.", v, None) == "Hello."
