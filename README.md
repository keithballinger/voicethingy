# poletts

Generate short, dramatic voiceover clips for a pole routine from one editable
script file. Output is **mono WAV, dry, at a consistent loudness** (-16 LUFS) so
clips drop straight into a routine — one `.wav` per line.

Voices are synthesized with **Google Gemini TTS** behind a swappable provider
interface.

> **Not a programmer?** Open **[START_HERE.md](START_HERE.md)** and hand it to
> Claude on your Mac — it walks Claude through setting everything up and
> generating your clips for you.

## Setup

```bash
python3 -m venv .venv
.venv/bin/pip install -e .
export GEMINI_API_KEY=...   # get one at https://aistudio.google.com/apikey
```

Requires `ffmpeg` on your PATH (`brew install ffmpeg`).

## Usage

```bash
.venv/bin/poletts examples/routine.txt --outdir out/
```

Writes `out/01_narrator.wav` … `out/07_narrator.wav`.

Options: `--model gemini-2.5-pro-preview-tts`, `--sample-rate 48000`,
`--lufs -16`, `--true-peak -1.5`, `--provider gemini`.

## Script format

Plain text. Lines starting with `#` (or text after a space-then-`#`) are
comments. Two block types:

### `[voice: NAME]`
- `gemini_voice` (required) — a Gemini prebuilt voice (`Charon`, `Kore`,
  `Fenrir`, `Enceladus`, `Puck`, …).
- `style` (optional) — base delivery applied to every line for this voice.

### `[line]` — one per output file, in order
- `voice` (required) — must match a defined voice.
- `text` (required) — the words to speak.
- `style` (optional) — per-line delivery, layered onto the voice's base style.

Each line is sent to Gemini as `"{style}: {text}"`, which is how the dramatic
delivery is steered.

### Example

```
[voice: NARRATOR]
gemini_voice = Charon
style = a deep, ominous male narrator, slow and deliberate

[line]
voice = NARRATOR
style = whispered, almost inaudible
text = Watch me.
```

See `examples/routine.txt` for a complete 7-line, two-voice script.

## Trying another TTS engine

The model is isolated behind `poletts/providers/base.py` (`TTSProvider`). Add a
new file in `poletts/providers/`, implement `synthesize(...)`, register it in
`get_provider()`, and select it with `--provider`.

## License

Licensed under the Apache License, Version 2.0. See [LICENSE](LICENSE).
