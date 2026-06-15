from __future__ import annotations

import re
from pathlib import Path

from poletts.types import Line, VoiceConfig


class ScriptError(Exception):
    """Raised for malformed script files. Message includes the line number."""


_VOICE_RE = re.compile(r"^\[voice:\s*(.+?)\s*\]$")
_LINE_RE = re.compile(r"^\[line\]$")
_KV_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$")


def _strip_comment(s: str) -> str:
    """Drop a comment beginning at '#' that is at line start or preceded by
    whitespace. A '#' touching a non-space char (rare in dialogue) is kept."""
    out = []
    for i, ch in enumerate(s):
        if ch == "#" and (i == 0 or s[i - 1].isspace()):
            break
        out.append(ch)
    return "".join(out)


def parse_script(path) -> tuple[dict[str, VoiceConfig], list[Line]]:
    text = Path(path).read_text(encoding="utf-8")
    voices: dict[str, VoiceConfig] = {}
    lines: list[Line] = []
    cur: tuple[str, dict] | None = None  # ("voice"|"line", accumulator)

    def flush() -> None:
        nonlocal cur
        if cur is None:
            return
        kind, meta = cur
        lineno = meta["__line__"]
        if kind == "voice":
            name = meta["__name__"]
            params = {
                k: v for k, v in meta.items()
                if k not in ("style", "__name__", "__line__")
            }
            voices[name] = VoiceConfig(
                name=name, style=meta.get("style"), params=params
            )
        else:
            voice = meta.get("voice")
            body = meta.get("text")
            if not voice:
                raise ScriptError(f"line {lineno}: [line] block missing required key 'voice'")
            if not body:
                raise ScriptError(f"line {lineno}: [line] block missing non-empty 'text'")
            lines.append(
                Line(
                    index=len(lines) + 1,
                    voice=voice,
                    text=body,
                    style=meta.get("style"),
                    source_line=lineno,
                )
            )
        cur = None

    for lineno, raw in enumerate(text.splitlines(), 1):
        s = _strip_comment(raw).strip()
        if not s:
            continue
        mv = _VOICE_RE.match(s)
        if mv:
            flush()
            cur = ("voice", {"__name__": mv.group(1).strip(), "__line__": lineno})
            continue
        if _LINE_RE.match(s):
            flush()
            cur = ("line", {"__line__": lineno})
            continue
        mkv = _KV_RE.match(s)
        if mkv:
            if cur is None:
                raise ScriptError(
                    f"line {lineno}: key '{mkv.group(1)}' is outside any [voice:] or [line] block"
                )
            cur[1][mkv.group(1).lower()] = mkv.group(2).strip()
            continue
        raise ScriptError(f"line {lineno}: cannot parse: {s!r}")

    flush()

    for ln in lines:
        if ln.voice not in voices:
            raise ScriptError(
                f"line {ln.source_line}: [line] references undefined voice '{ln.voice}'"
            )
    return voices, lines
