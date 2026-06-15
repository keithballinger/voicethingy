import json
import math
import struct
import subprocess
import wave

import pytest

from poletts import audio
from poletts.types import PCMAudio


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
    silent = PCMAudio(data=b"\x00\x00" * 24000, sample_rate=24000, channels=1, sample_width=2)
    with pytest.raises(audio.AudioError, match="silent or too quiet"):
        audio.to_wav(silent, tmp_path / "x.wav")


def test_use_linear_when_headroom_allows():
    # Already near target with peaks well below the ceiling -> linear is fine.
    assert audio._use_linear(input_i=-16.0, input_tp=-10.0, lufs=-16.0, true_peak=-1.5) is True


def test_use_dynamic_when_quiet_and_peaky():
    # Quiet (low loudness) but peaks near 0 dBFS: the gain needed to reach the
    # target would blow past the true-peak ceiling, so linear must be rejected.
    assert audio._use_linear(input_i=-34.0, input_tp=-0.5, lufs=-16.0, true_peak=-1.5) is False


def _quiet_with_spikes_pcm(sr=24000, seconds=2.0):
    """A very quiet tone with occasional full-scale impulses: low integrated
    loudness but a near-0 dBFS true peak. Linear normalization can't raise this
    to target without clipping; only the dynamic fallback can."""
    n = int(sr * seconds)
    buf = bytearray()
    for i in range(n):
        v = int(0.02 * 32767 * math.sin(2 * math.pi * 180 * i / sr))
        if i % (sr // 2) == 0:  # a full-scale spike every half second
            v = 32767 if (i // (sr // 2)) % 2 == 0 else -32768
        buf += struct.pack("<h", max(-32768, min(32767, v)))
    return PCMAudio(bytes(buf), sr, 1, 2)


def test_quiet_peaky_clip_selects_dynamic_and_produces_valid_wav(tmp_path):
    # A quiet, peaky clip must (a) be routed to the dynamic fallback and
    # (b) still produce a valid mono WAV through that path.
    pcm = _quiet_with_spikes_pcm()
    m = audio._measure(pcm, -16.0, -1.5, 11.0)
    assert audio._use_linear(float(m["input_i"]), float(m["input_tp"]), -16.0, -1.5) is False
    out = tmp_path / "whisper.wav"
    audio.to_wav(pcm, out, sample_rate=44100, lufs=-16.0)
    with wave.open(str(out)) as w:
        assert w.getnchannels() == 1
        assert w.getframerate() == 44100
