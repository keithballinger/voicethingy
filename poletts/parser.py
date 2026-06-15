from __future__ import annotations

import re
from pathlib import Path

from poletts.types import Line, VoiceConfig


class ScriptError(Exception):
    """Raised for malformed script files. Message includes the line number."""


_VOICE_RE = re.compile(r"^\[voice:(.*)\]$")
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


def parse_script(path: str | Path) -> tuple[dict[str, VoiceConfig], list[Line]]:
    text = Path(path).read_text(encoding="utf-8")
    voices: dict[str, VoiceConfig] = {}
    lines: list[Line] = []
    # cur is (kind, name_or_none, start_lineno, fields_dict)
    # kind is "voice" or "line"; name_or_none is the voice name for "voice" blocks
    # fields_dict holds ONLY user key=value pairs
    cur: tuple[str, str | None, int, dict[str, str]] | None = None

    def flush() -> None:
        nonlocal cur
        if cur is None:
            return
        kind, name_or_none, lineno, fields = cur
        if kind == "voice":
            name = name_or_none  # always set for voice blocks
            assert name is not None
            if name in voices:
                raise ScriptError(
                    f"line {lineno}: duplicate voice name '{name}'"
                )
            params = {k: v for k, v in fields.items() if k != "style"}
            voices[name] = VoiceConfig(
                name=name, style=fields.get("style"), params=params
            )
        else:
            voice = fields.get("voice")
            body = fields.get("text")
            if not voice:
                raise ScriptError(f"line {lineno}: [line] block missing required key 'voice'")
            if not body:
                raise ScriptError(f"line {lineno}: [line] block missing non-empty 'text'")
            lines.append(
                Line(
                    index=len(lines) + 1,
                    voice=voice,
                    text=body,
                    style=fields.get("style"),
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
            name = mv.group(1).strip()
            if not name:
                raise ScriptError(
                    f"line {lineno}: [voice:] block has an empty name"
                )
            cur = ("voice", name, lineno, {})
            continue
        if _LINE_RE.match(s):
            flush()
            cur = ("line", None, lineno, {})
            continue
        mkv = _KV_RE.match(s)
        if mkv:
            if cur is None:
                raise ScriptError(
                    f"line {lineno}: key '{mkv.group(1)}' is outside any [voice:] or [line] block"
                )
            cur[3][mkv.group(1).lower()] = mkv.group(2).strip()
            continue
        raise ScriptError(f"line {lineno}: cannot parse: {s!r}")

    flush()

    for ln in lines:
        if ln.voice not in voices:
            raise ScriptError(
                f"line {ln.source_line}: [line] references undefined voice '{ln.voice}'"
            )
    return voices, lines
