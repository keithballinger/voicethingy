from poletts.types import VoiceConfig, Line, PCMAudio


def test_voiceconfig_defaults():
    v = VoiceConfig(name="NARRATOR")
    assert v.name == "NARRATOR"
    assert v.style is None
    assert v.params == {}


def test_voiceconfig_with_params():
    v = VoiceConfig(name="SIREN", style="breathy", params={"gemini_voice": "Kore"})
    assert v.params["gemini_voice"] == "Kore"


def test_line_fields():
    ln = Line(index=1, voice="NARRATOR", text="Hello", style="whispered", source_line=12)
    assert (ln.index, ln.voice, ln.text, ln.style, ln.source_line) == (
        1, "NARRATOR", "Hello", "whispered", 12,
    )


def test_pcmaudio_defaults():
    a = PCMAudio(data=b"\x00\x01", sample_rate=24000)
    assert a.channels == 1
    assert a.sample_width == 2
