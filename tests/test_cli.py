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
