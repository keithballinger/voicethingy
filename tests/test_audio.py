import json
import subprocess
import wave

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
    assert abs(measured - (-16.0)) < 2.0
