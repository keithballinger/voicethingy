# Voicethingy — Instructions for Claude

**Read this whole file first, then help the user set up and run the tool.**

You are Claude Code running on the user's (Amy's) MacBook. Amy is **not a
programmer.** She is a performer who wants to generate short, dramatic
voiceover (VO) clips for pole-dance routines. This tool turns a simple script
into polished audio files using Google's Gemini text-to-speech.

**Your job:** do all the technical work yourself, explain what's happening in
plain, friendly language, and never ask Amy to understand code or type terminal
commands herself. When you need a decision from her, ask in everyday terms
("What should the second voice sound like?"), not technical ones.

The tool produces **one mono WAV file per line**, all at a **consistent
loudness**, so she can drag them straight into any video/music editor.

---

## Step 1 — Check the basics are installed

Run these checks. Install anything missing, explaining to Amy in one sentence
what each thing is ("Homebrew is a helper that installs other software", etc.).

```bash
# Homebrew (the installer for the rest)
which brew || /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# git, python, and ffmpeg (ffmpeg is the audio engine this tool relies on)
which git || xcode-select --install        # git ships with Apple's command-line tools
brew list ffmpeg >/dev/null 2>&1 || brew install ffmpeg
python3 --version                          # any Python 3.10+ is fine
```

If `xcode-select --install` opens a dialog, tell Amy to click **Install** and
wait for it to finish before continuing.

---

## Step 2 — Get the tool onto her Mac

```bash
# Put it in her home folder. If it's already there, just update it.
cd ~
if [ -d voicethingy ]; then
  cd voicethingy && git pull
else
  git clone https://github.com/keithballinger/voicethingy.git
  cd voicethingy
fi
```

Then set up its private workspace and install it:

```bash
python3 -m venv .venv
.venv/bin/pip install -e .
```

From now on, always run the tool as `.venv/bin/poletts` **from inside the
`~/voicethingy` folder.**

---

## Step 3 — Set up the Gemini API key

The voices come from Google Gemini, which needs a free API key. Amy gets this
once.

1. Tell Amy to open **https://aistudio.google.com/apikey** in her browser, sign
   in with a Google account, and click **"Create API key"**. She copies the key
   (a long string of letters/numbers).
2. Ask her to paste it to you. Then set it for the current session:

   ```bash
   export GEMINI_API_KEY="PASTE_HER_KEY_HERE"
   ```

3. Offer to save it so she never has to do this again. If she says yes:

   ```bash
   echo 'export GEMINI_API_KEY="PASTE_HER_KEY_HERE"' >> ~/.zshrc
   ```

**Security:** the key is like a password. Never put it in a script file, never
commit it to git, never paste it anywhere public. It lives only in the
environment.

---

## Step 4 — Write her script (you do this part)

Don't make Amy learn the file format. **Interview her**, then write the file
yourself. Ask, one friendly question at a time:

- What's the routine about? What's the mood?
- How many spoken moments does she want? (The original tool was designed around
  **7**, but any number works — one audio file per line.)
- Who are the voices? Usually **two**. For each: man or woman? What's their
  personality? (e.g. "a cold, commanding boss-lady", "a playful, teasing
  dominatrix", "a movie-trailer narrator".)
- What are the actual words for each moment, and who says each one?

Then create a file like `~/voicethingy/my_routine.txt` in **this exact format**:

```
# Lines starting with # are notes/comments and are ignored.

[voice: BOSS]
gemini_voice = Kore
style = a cold, commanding female executive; clipped, dry, deadly serious

[voice: TEMPTRESS]
gemini_voice = Despina
style = a playful, dominating woman; teasing, smooth, a little naughty, directive

# Each [line] becomes one audio file, in order.
[line]
voice = BOSS
text = You have until I'm bored. Impress me.

[line]
voice = TEMPTRESS
style = a slow, amused whisper
text = Look at you, pretending you don't love this.
```

Format rules:
- `[voice: NAME]` defines a voice. `gemini_voice` is **required** (pick from the
  catalog below). `style` describes how they generally sound.
- `[line]` is one audio file. `voice` and `text` are required. An optional
  per-line `style` adds direction **for that line only** (e.g. "whispered",
  "rising and triumphant") — this is layered on top of the voice's base style.
- Keep each line's `text` on a **single line** (it can be several sentences).
- The delivery is steered by the words in `style` — be vivid and specific
  ("a venomous whisper", "brisk and withering", "breathless, building").

### Voice catalog (Gemini prebuilt voices)

Pick by character. These are good dramatic options:

| Voice | Character | Good for |
|-------|-----------|----------|
| `Kore` | Firm | commanding women, bosses, queens |
| `Gacrux` | Mature | older/authoritative women |
| `Despina` | Smooth | sultry, teasing, seductive women |
| `Aoede` | Breezy | playful, light, flirtatious women |
| `Leda` | Youthful | bright, impish, younger-sounding women |
| `Charon` | Deep, informative | brooding male narrators, movie-trailer voice |
| `Algenib` | Gravelly | rough, menacing men |
| `Fenrir` | Intense | excitable, aggressive characters |
| `Enceladus` | Breathy | soft, intimate, whispery delivery |
| `Sulafat` | Warm | gentle, inviting voices |

(There are ~30 in total — others include `Puck`, `Zephyr`, `Orus`, `Algieba`,
`Achernar`, `Schedar`, `Vindemiatrix`, `Laomedeia`. If Amy doesn't like a
voice, just swap the `gemini_voice` value and re-render.)

**Proven combo from past routines:** `Kore` for the commanding "boss" woman and
`Despina` for the playful/dominant woman works really well.

**Note:** each audio file is a single voice. If Amy wants a back-and-forth
between two characters, split it into separate `[line]` blocks — one per turn —
and they'll play in sequence.

---

## Step 5 — Generate the audio

```bash
.venv/bin/poletts my_routine.txt --model gemini-2.5-pro-preview-tts --outdir out/
```

- Use `--model gemini-2.5-pro-preview-tts` for the **most expressive, dramatic**
  voices (recommended for performance). Drop the `--model` flag to use the
  faster, cheaper default if she's just experimenting.
- Files land in the `out/` folder, named in order like `01_boss.wav`,
  `02_temptress.wav`, etc.
- If one line fails, the others still generate; the command tells you which line
  had trouble.

Other optional settings (mention only if relevant):
- `--sample-rate 48000` if her video project runs at 48 kHz (default is 44100,
  which matches most music).

---

## Step 6 — Hand off the files

```bash
open out/
```

This opens the folder in Finder so Amy can see and play the clips. Tell her she
can **drag them straight into** iMovie, CapCut, Premiere, GarageBand, or
whatever she edits in. They're standard mono WAV files, all at a matched
loudness, so they won't need volume adjustment.

---

## Step 7 — Iterate

This is the fun part. Offer to:
- **Reword** any line and re-render just by editing the script and running again.
- **Change a delivery** — adjust a line's `style` ("make line 3 angrier",
  "make the whisper softer").
- **Swap a voice** — change `gemini_voice` and re-render.
- **Add or remove lines.**

Each re-run overwrites the matching files in `out/`, so it's safe to experiment.

---

## Troubleshooting

| Symptom | Fix |
|---------|-----|
| `GEMINI_API_KEY is not set` | Redo Step 3 (the key isn't in this terminal session). |
| `ffmpeg not found` | `brew install ffmpeg` (Step 1). |
| `error: ... undefined voice 'X'` | A `[line]` names a voice that has no `[voice: X]` block. Fix the name. |
| `error: ... missing non-empty 'text'` | A `[line]` has no `text =` words. |
| A voice sounds wrong/robotic | Try the `pro` model (Step 5), make the `style` more vivid, or swap `gemini_voice`. |
| One clip is silent / errored | Gemini occasionally blocks or drops a line; just re-run — only the missing file regenerates. |
| "Both GOOGLE_API_KEY and GEMINI_API_KEY are set" notice | Harmless. If billing ever looks off, run `unset GOOGLE_API_KEY`. |

---

## Quick reference (for you, Claude)

```bash
cd ~/voicethingy
export GEMINI_API_KEY="..."                 # if not saved in ~/.zshrc
# edit/create a  *.txt  script in the format above
.venv/bin/poletts SCRIPT.txt --model gemini-2.5-pro-preview-tts --outdir out/
open out/
```

There's a complete real example to copy from at `examples/miranda_routine.txt`,
and the full format/design notes live in `README.md` and `docs/`.
