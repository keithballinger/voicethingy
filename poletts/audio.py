from __future__ import annotations

import json
import os
import shutil
import subprocess

from poletts.types import PCMAudio


class AudioError(RuntimeError):
    """Raised when ffmpeg is missing or normalization fails."""


def _ensure_ffmpeg() -> None:
    if shutil.which("ffmpeg") is None:
        raise AudioError(
            "ffmpeg not found on PATH. Install it (e.g. `brew install ffmpeg`)."
        )


def _input_args(pcm: PCMAudio) -> list[str]:
    return [
        "-f", "s16le",
        "-ar", str(pcm.sample_rate),
        "-ac", str(pcm.channels),
        "-i", "pipe:0",
    ]


def _run(cmd: list[str], pcm: PCMAudio, what: str) -> str:
    proc = subprocess.run(
        cmd, input=pcm.data, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE
    )
    stderr = proc.stderr.decode(errors="replace")
    if proc.returncode != 0:
        raise AudioError(f"ffmpeg {what} failed:\n{stderr}")
    return stderr


def _measure(pcm: PCMAudio, lufs: float, true_peak: float, lra: float) -> dict:
    filt = f"loudnorm=I={lufs}:TP={true_peak}:LRA={lra}:print_format=json"
    cmd = ["ffmpeg", "-hide_banner", "-nostats", *_input_args(pcm),
           "-af", filt, "-f", "null", "-"]
    stderr = _run(cmd, pcm, "loudness measurement")
    start, end = stderr.rfind("{"), stderr.rfind("}")
    if start == -1 or end == -1:
        raise AudioError("Could not parse loudnorm measurement output.")
    return json.loads(stderr[start : end + 1])


def to_wav(
    pcm: PCMAudio,
    out_path: str | os.PathLike[str],
    sample_rate: int = 44100,
    lufs: float = -16.0,
    true_peak: float = -1.5,
    lra: float = 11.0,
) -> None:
    """Normalize raw PCM to a mono WAV at `sample_rate` and target `lufs`,
    using two-pass ffmpeg loudnorm (measure, then correct).

    With extreme-level input, ffmpeg's loudnorm may fall back from linear to
    dynamic mode; for normal speech this does not occur."""
    _ensure_ffmpeg()
    m = _measure(pcm, lufs, true_peak, lra)
    if str(m.get("input_i")).lower() in ("-inf", "inf", "nan"):
        raise AudioError(
            "Input audio is silent or too quiet to normalize."
        )
    filt = (
        f"loudnorm=I={lufs}:TP={true_peak}:LRA={lra}"
        f":measured_I={m['input_i']}:measured_TP={m['input_tp']}"
        f":measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}"
        f":offset={m['target_offset']}:linear=true:print_format=summary"
    )
    cmd = ["ffmpeg", "-hide_banner", "-nostats", "-y", *_input_args(pcm),
           "-af", filt, "-ar", str(sample_rate), "-ac", "1",
           "-c:a", "pcm_s16le", str(out_path)]
    _run(cmd, pcm, "loudness normalization")
