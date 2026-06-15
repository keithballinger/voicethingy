import wave

from poletts.cli import main


def _write_script(tmp_path):
    script = tmp_path / "script.txt"
    script.write_text(
        """
[voice: NARRATOR]
gemini_voice = Charon
style = a deep narrator

[voice: SIREN]
gemini_voice = Kore

[line]
voice = NARRATOR
text = First line.

[line]
voice = SIREN
style = whispered
text = Second line.
""",
        encoding="utf-8",
    )
    return script


def test_cli_generates_one_wav_per_line(tmp_path, fake_provider):
    script = _write_script(tmp_path)
    outdir = tmp_path / "out"
    rc = main(
        [str(script), "--outdir", str(outdir)], provider=fake_provider
    )
    assert rc == 0
    files = sorted(p.name for p in outdir.glob("*.wav"))
    assert files == ["01_narrator.wav", "02_siren.wav"]
    with wave.open(str(outdir / "01_narrator.wav")) as w:
        assert w.getnchannels() == 1
    # provider received the per-line style override for the second line
    assert fake_provider.calls[1][2] == "whispered"


def test_cli_parse_error_returns_2(tmp_path, fake_provider):
    bad = tmp_path / "bad.txt"
    bad.write_text("voice = NARRATOR\n", encoding="utf-8")
    rc = main([str(bad), "--outdir", str(tmp_path / "o")], provider=fake_provider)
    assert rc == 2


def test_cli_warns_when_not_seven_lines(tmp_path, fake_provider, capsys):
    script = _write_script(tmp_path)  # has 2 lines, not 7
    rc = main([str(script), "--outdir", str(tmp_path / "out")], provider=fake_provider)
    assert rc == 0
    assert "expected 7 lines, found 2" in capsys.readouterr().err


def test_cli_partial_failure_returns_1_and_continues(tmp_path, fake_provider):
    script = _write_script(tmp_path)  # 2 lines: NARRATOR then SIREN
    outdir = tmp_path / "out"

    real_synth = fake_provider.synthesize
    calls = {"n": 0}

    def flaky(text, voice, line_style=None):
        calls["n"] += 1
        if calls["n"] == 1:
            raise RuntimeError("boom on first line")
        return real_synth(text, voice, line_style)

    fake_provider.synthesize = flaky

    rc = main([str(script), "--outdir", str(outdir)], provider=fake_provider)
    assert rc == 1  # one failure -> exit 1
    # first line failed (no file), second line still processed (file written)
    files = sorted(p.name for p in outdir.glob("*.wav"))
    assert files == ["02_siren.wav"]
    assert calls["n"] == 2  # both lines were attempted
