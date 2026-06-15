import math
import struct

import pytest

from poletts.providers.base import TTSProvider
from poletts.types import PCMAudio


def make_sine_pcm(seconds=1.0, freq=220.0, sr=24000, amp=0.3) -> PCMAudio:
    n = int(seconds * sr)
    buf = bytearray()
    for i in range(n):
        sample = int(amp * 32767 * math.sin(2 * math.pi * freq * i / sr))
        buf += struct.pack("<h", sample)
    return PCMAudio(bytes(buf), sr, 1, 2)


class FakeProvider(TTSProvider):
    """Returns a sine tone regardless of input; records calls."""

    def __init__(self):
        self.calls = []

    def synthesize(self, text, voice, line_style=None):
        self.calls.append((text, voice.name, line_style))
        return make_sine_pcm()


@pytest.fixture
def sine_pcm():
    return make_sine_pcm()


@pytest.fixture
def fake_provider():
    return FakeProvider()
