import json
import subprocess
import wave

import pytest

from poletts import audio


def _measure_loudness(path):
    cmd = [
        "ffmpeg", "-hide_banner", "-nostats", "-i", str(path),
        "-af", "loudnorm=I=-16:TP=-1.5:print_format=json", "-f", "null", "-",
    ]
    proc = subprocess.run(cmd, stderr=subprocess.PIPE)
    text = proc.stderr.decode()
    start, end = text.rfind("{"), text.rfind("}")
    return json.loads(text[start : end + 1])


def test_to_wav_is_mono_and_resampled(tmp_path, sine_pcm):
    out = tmp_path / "clip.wav"
    audio.to_wav(sine_pcm, out, sample_rate=44100)
    assert out.exists()
    with wave.open(str(out)) as w:
        assert w.getnchannels() == 1
        assert w.getframerate() == 44100
        assert w.getsampwidth() == 2


def test_to_wav_hits_loudness_target(tmp_path, sine_pcm):
    out = tmp_path / "clip.wav"
    audio.to_wav(sine_pcm, out, sample_rate=44100, lufs=-16.0)
    measured = float(_measure_loudness(out)["input_i"])
    assert abs(measured - (-16.0)) < 0.5


def test_to_wav_raises_when_ffmpeg_missing(tmp_path, sine_pcm, monkeypatch):
    monkeypatch.setattr(audio.shutil, "which", lambda _name: None)
    with pytest.raises(audio.AudioError, match="ffmpeg not found"):
        audio.to_wav(sine_pcm, tmp_path / "x.wav")


def test_to_wav_raises_on_silent_input(tmp_path):
    from poletts.types import PCMAudio
    silent = PCMAudio(data=b"\x00\x00" * 24000, sample_rate=24000, channels=1, sample_width=2)
    with pytest.raises(audio.AudioError, match="silent or too quiet"):
        audio.to_wav(silent, tmp_path / "x.wav")
