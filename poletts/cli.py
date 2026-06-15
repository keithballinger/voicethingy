from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from poletts import audio
from poletts.parser import ScriptError, parse_script
from poletts.providers import get_provider


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_") or "voice"


def main(argv=None, provider=None) -> int:
    parser = argparse.ArgumentParser(
        prog="poletts",
        description="Generate dry, loudness-normalized dramatic VO clips from a script.",
    )
    parser.add_argument("script", help="path to the script .txt file")
    parser.add_argument("--outdir", default="out", help="output directory (default: out)")
    parser.add_argument("--provider", default="gemini", help="TTS provider (default: gemini)")
    parser.add_argument("--model", default=None, help="provider model override")
    parser.add_argument("--sample-rate", type=int, default=44100, help="output WAV sample rate")
    parser.add_argument("--lufs", type=float, default=-16.0, help="target integrated loudness")
    parser.add_argument("--true-peak", type=float, default=-1.5, help="true-peak ceiling (dBTP)")
    args = parser.parse_args(argv)

    try:
        voices, lines = parse_script(args.script)
    except FileNotFoundError:
        print(f"error: script not found: {args.script}", file=sys.stderr)
        return 2
    except ScriptError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if not lines:
        print("error: script has no [line] blocks.", file=sys.stderr)
        return 2
    if len(lines) != 7:
        print(f"warning: expected 7 lines, found {len(lines)}.", file=sys.stderr)

    if provider is None:
        try:
            provider = get_provider(args.provider, args.model)
        except (ValueError, RuntimeError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    pad = max(2, len(str(len(lines))))

    failures = 0
    for i, line in enumerate(lines, 1):
        voice = voices[line.voice]
        out_path = outdir / f"{str(i).zfill(pad)}_{_slug(voice.name)}.wav"
        try:
            pcm = provider.synthesize(line.text, voice, line.style)
            audio.to_wav(
                pcm,
                out_path,
                sample_rate=args.sample_rate,
                lufs=args.lufs,
                true_peak=args.true_peak,
            )
            print(f"[{i}/{len(lines)}] wrote {out_path}")
        except Exception as exc:  # noqa: BLE001 - report and continue
            failures += 1
            print(f"[{i}/{len(lines)}] FAILED ({line.voice}): {exc}", file=sys.stderr)

    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
