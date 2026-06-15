from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class VoiceConfig:
    """A named voice. `style` is the base delivery direction; `params` holds
    engine-specific keys (e.g. {"gemini_voice": "Kore"})."""

    name: str
    style: str | None = None
    params: dict[str, str] = field(default_factory=dict)


@dataclass
class Line:
    """One spoken line -> one output file. `style` is an optional per-line
    delivery direction layered onto the voice's base style."""

    index: int
    voice: str
    text: str
    style: str | None = None
    source_line: int = 0


@dataclass
class PCMAudio:
    """Raw little-endian signed PCM samples plus their format."""

    data: bytes
    sample_rate: int
    channels: int = 1
    sample_width: int = 2  # bytes per sample (16-bit)
