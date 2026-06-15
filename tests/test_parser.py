import pytest

from poletts.parser import parse_script, ScriptError


def _write(tmp_path, text):
    p = tmp_path / "script.txt"
    p.write_text(text, encoding="utf-8")
    return p


def test_parse_basic(tmp_path):
    script = """
# a comment line
[voice: NARRATOR]
gemini_voice = Charon          # inline comment is stripped
style = a deep, ominous male narrator

[voice: SIREN]
gemini_voice = Kore
style = a sultry woman

[line]
voice = NARRATOR
text = She swore she would never dance again.

[line]
voice = SIREN
style = whispered, almost inaudible
text = Watch me.
"""
    voices, lines = parse_script(_write(tmp_path, script))

    assert set(voices) == {"NARRATOR", "SIREN"}
    assert voices["NARRATOR"].params["gemini_voice"] == "Charon"
    assert voices["NARRATOR"].style == "a deep, ominous male narrator"

    assert len(lines) == 2
    assert lines[0].index == 1
    assert lines[0].voice == "NARRATOR"
    assert lines[0].text == "She swore she would never dance again."
    assert lines[0].style is None
    assert lines[1].style == "whispered, almost inaudible"


def test_missing_voice_for_line_is_error(tmp_path):
    script = """
[voice: NARRATOR]
gemini_voice = Charon

[line]
voice = GHOST
text = Boo.
"""
    with pytest.raises(ScriptError, match="undefined voice 'GHOST'"):
        parse_script(_write(tmp_path, script))


def test_line_missing_text_is_error(tmp_path):
    script = """
[voice: NARRATOR]
gemini_voice = Charon

[line]
voice = NARRATOR
"""
    with pytest.raises(ScriptError, match="missing non-empty 'text'"):
        parse_script(_write(tmp_path, script))


def test_key_outside_block_is_error(tmp_path):
    script = "voice = NARRATOR\n"
    with pytest.raises(ScriptError, match="outside any"):
        parse_script(_write(tmp_path, script))


def test_unparseable_line_is_error(tmp_path):
    script = """
[voice: NARRATOR]
gemini_voice = Charon
this is not a key value pair
"""
    with pytest.raises(ScriptError, match="cannot parse"):
        parse_script(_write(tmp_path, script))


def test_duplicate_voice_name_is_error(tmp_path):
    script = "[voice: NARRATOR]\ngemini_voice = Charon\n\n[voice: NARRATOR]\ngemini_voice = Kore\n"
    with pytest.raises(ScriptError, match="duplicate voice name 'NARRATOR'"):
        parse_script(_write(tmp_path, script))


def test_empty_voice_name_is_error(tmp_path):
    script = "[voice: ]\ngemini_voice = Charon\n"
    with pytest.raises(ScriptError, match="empty name"):
        parse_script(_write(tmp_path, script))


def test_user_key_named_like_sentinel_is_preserved(tmp_path):
    # A user key that looks like an old internal sentinel must be treated as a
    # normal param and must NOT corrupt the voice name or line numbers.
    script = "[voice: NARRATOR]\ngemini_voice = Charon\n__line__ = 999\n\n[line]\nvoice = NARRATOR\ntext = Hi.\n"
    voices, lines = parse_script(_write(tmp_path, script))
    assert voices["NARRATOR"].name == "NARRATOR"
    assert voices["NARRATOR"].params["__line__"] == "999"
    assert lines[0].voice == "NARRATOR"
