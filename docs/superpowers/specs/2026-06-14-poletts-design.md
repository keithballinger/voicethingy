# poletts — dramatic voiceover generator

**Date:** 2026-06-14
**Status:** Approved design

## Purpose

Generate short, dramatic voiceover audio clips for a pole dance routine from a
single human-editable script file. The script defines two (or more) distinct
voices and a sequence of lines. The tool produces one audio file per line:
**mono WAV, dry, with consistent loudness** so the clips can be dropped into a
routine without riding faders.

Default target: 7 lines / 7 files, two distinct voices. The tool is not
hard-limited to 7 — it generates one file per `[line]` — but warns if the count
is not 7.

## Engine & key decisions

- **TTS engine:** Google Gemini TTS (`gemini-2.5-flash-preview-tts` default,
  `gemini-2.5-pro-preview-tts` selectable via `--model`). Chosen for realistic,
  steerable delivery. Delivery/emotion is controlled by prepending a
  natural-language style instruction to the line text.
- **Provider abstraction:** the model is isolated behind a `TTSProvider`
  interface so another engine (ElevenLabs, OpenAI) can be added later without
  touching parsing, normalization, or the CLI. Selected via `--provider`
  (default `gemini`).
- **Levels:** two-pass `ffmpeg` `loudnorm` to **-16 LUFS, -1.5 dBTP**. Every
  clip ends at the same perceived loudness.
- **Output:** mono WAV, **44.1 kHz** default (pairs with typical music tracks),
  overridable via `--sample-rate`.
- **Auth:** `GEMINI_API_KEY` read from the environment.
- **Dependencies:** `google-genai` (pip), `ffmpeg` (already installed on system).

## Script text format

Plain text, UTF-8. Comments start with `#`. Two kinds of blocks:

- `[voice: NAME]` — defines a voice. Keys:
  - `gemini_voice` (required for the gemini provider): a Gemini prebuilt voice
    name (e.g. `Charon`, `Kore`, `Puck`, `Fenrir`, `Enceladus`).
  - `style` (optional): base delivery description applied to every line spoken
    by this voice.
- `[line]` — one output file, in document order. Keys:
  - `voice` (required): must match a defined `[voice: NAME]`.
  - `text` (required): the words to speak.
  - `style` (optional): per-line delivery direction, layered onto the voice's
    base `style` for this line only.

`key = value` pairs; whitespace around `=` ignored. A block ends at the next
block header or EOF. `text` is single-line.

### Example

```
# Voice definitions
[voice: NARRATOR]
gemini_voice = Charon
style = a deep, ominous male narrator, slow and deliberate

[voice: SIREN]
gemini_voice = Kore
style = a sultry, commanding woman, breathy and dangerous

# Lines — each becomes one numbered .wav, in order
[line]
voice = NARRATOR
text = She swore she would never dance again.

[line]
voice = SIREN
style = whispered, almost inaudible
text = Watch me.
```

### Prompt assembly

For each line, the provider builds the spoken prompt as:

```
{effective_style}: {text}
```

where `effective_style` = voice base `style` + per-line `style` (per-line
appended; if neither present, the raw text is sent with no instruction prefix).

### Output naming

`NN_<voicename>.wav`, zero-padded index in document order, voice name
lowercased and slugified. Example: `01_narrator.wav`, `02_siren.wav`.

## Architecture

Small Python package, one responsibility per module:

- `providers/base.py` — `TTSProvider` protocol with
  `synthesize(text: str, voice: VoiceConfig) -> PCMAudio`, plus the shared
  value types `VoiceConfig` and `PCMAudio` (raw PCM bytes + sample rate +
  channels).
- `providers/gemini.py` — `GeminiProvider`. Reads `GEMINI_API_KEY`, calls the
  Gemini TTS model, returns `PCMAudio` (24 kHz, 16-bit, mono). The only module
  that imports `google-genai`.
- `providers/__init__.py` — `get_provider(name, model) -> TTSProvider` factory.
- `parser.py` — `parse_script(path) -> (voices: dict[str, VoiceConfig], lines: list[Line])`.
  Validates each line references a defined voice and has non-empty text; raises
  `ScriptError` with line numbers on problems.
- `audio.py` — `to_wav(pcm: PCMAudio, out_path, sample_rate, lufs, tp)`: pipes
  PCM through `ffmpeg` (force mono, two-pass `loudnorm`, resample, write WAV).
- `cli.py` — argument parsing and orchestration; entry point.

## Data flow

```
script.txt
   │ parse_script
   ▼
(voices, lines)
   │ for each line (independent):
   │   provider.synthesize(text, voice)  ── PCMAudio
   │   audio.to_wav(...)                 ── NN_voice.wav
   ▼
out/  (7 mono WAVs at -16 LUFS)
```

Each line is processed independently: a failure on one line is reported but does
not discard files already written for earlier lines.

## CLI

```
poletts SCRIPT [--outdir out] [--provider gemini] [--model gemini-2.5-flash-preview-tts]
               [--sample-rate 44100] [--lufs -16] [--true-peak -1.5]
```

## Error handling

Fail fast with a readable, actionable message (no stack trace for expected
errors) for:

- Missing `GEMINI_API_KEY`.
- `ffmpeg` not found on PATH.
- Script parse errors: undefined voice reference, missing required key, empty
  text — each names the offending line number.
- Per-line API/synthesis error: report which line index/voice failed and
  continue to the next line; exit non-zero if any line failed.
- Warn (do not fail) if the line count is not 7.

## Testing

- `parser.py`: unit tests for valid scripts, comments, optional/missing keys,
  undefined voice reference, empty text, blank-line handling.
- `providers`: a `FakeProvider` returning a generated sine-wave `PCMAudio`
  lets us test the full pipeline (parse → synthesize → normalize → write)
  with no network/API cost; assert output files exist, are mono, correct
  sample rate, and near the target loudness.
- `audio.py`: given known PCM, assert the WAV is mono at the requested sample
  rate and within tolerance of the LUFS target (re-measure with ffmpeg).
- `cli.py`: smoke test using `FakeProvider` end-to-end on the example script.

## Out of scope (YAGNI)

- Reverb/effects/mixing (output is intentionally dry).
- Multi-speaker single-file synthesis (each line is its own file).
- Concatenating clips into a single routine track.
- GUI.
