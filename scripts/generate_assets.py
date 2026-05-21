"""Generate placeholder WAV sounds and application icon."""

from __future__ import annotations

import math
import struct
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOUNDS = ROOT / "app" / "assets" / "sounds"
ICON = ROOT / "app" / "assets" / "icon.ico"

CATEGORIES = {
    "funny": [(440, 0.15), (660, 0.1)],
    "anime": [(880, 0.12), (1320, 0.08)],
    "robot": [(200, 0.2), (400, 0.15)],
    "dramatic": [(110, 0.25), (220, 0.2)],
    "sarcastic": [(330, 0.18), (495, 0.12)],
}


def write_tone_wav(path: Path, freq: float, duration: float, sample_rate: int = 44100) -> None:
    n = int(sample_rate * duration)
    samples = []
    for i in range(n):
        t = i / sample_rate
        env = math.exp(-t * 8)
        v = int(16000 * env * math.sin(2 * math.pi * freq * t))
        samples.append(v)
    with wave.open(str(path), "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        frames = b"".join(struct.pack("<h", max(-32768, min(32767, s))) for s in samples)
        wf.writeframes(frames)


def write_icon() -> None:
    """Write 32x32 orange mascot-style ICO (pure Python, no Pillow)."""
    size = 32
    pixels: list[int] = []
    cx, cy, r = 16, 16, 14
    for y in range(size):
        for x in range(size):
            if (x - cx) ** 2 + (y - cy) ** 2 <= r * r:
                pixels.extend([100, 200, 255, 255])  # BGRA
            else:
                pixels.extend([0, 0, 0, 0])
    bmp_header = struct.pack("<IIIHHIIIIII", 40, size, size * 2, 1, 32, 0, 0, 0, 0, 0, 0)
    rows = b""
    for y in range(size - 1, -1, -1):
        for x in range(size):
            i = (y * size + x) * 4
            rows += bytes(pixels[i : i + 4])
    and_mask = b"\x00" * ((size + 31) // 32 * 4 * size)
    image_data = bmp_header + rows + and_mask
    offset = 6 + 16
    ico = struct.pack("<HHH", 0, 1, 1)
    ico += struct.pack("<BBBBHHII", size, size, 0, 0, 1, 32, len(image_data), offset)
    ico += image_data
    ICON.write_bytes(ico)


def main() -> None:
    for cat, tones in CATEGORIES.items():
        folder = SOUNDS / cat
        folder.mkdir(parents=True, exist_ok=True)
        for i, (freq, dur) in enumerate(tones, 1):
            write_tone_wav(folder / f"{cat}_{i}.wav", freq, dur)
        for i in range(3, 6):
            f = 300 + i * 80
            write_tone_wav(folder / f"{cat}_{i}.wav", f, 0.1 + i * 0.02)
    write_icon()
    print("Assets generated:", SOUNDS, ICON)


if __name__ == "__main__":
    main()
