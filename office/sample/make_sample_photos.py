# -*- coding: utf-8 -*-
"""
توليد صور تجريبية صغيرة (PNG) لعرض آلية فرز الأرشيف — بدون أي مكتبة خارجية.
التشغيل:  python sample/make_sample_photos.py
"""
from __future__ import annotations

import struct
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent / "photos"

SAMPLES = [
    ("2026-11-27_خرسانة_مسلحة.png", (46, 92, 170)),
    ("2026-11-28_حفر_وادي.png", (140, 96, 40)),
    ("2026-11-28_حديد_تسليح.png", (120, 60, 70)),
    ("2026-11-29_دهانات_الدور_الثاني.png", (60, 140, 120)),
    ("2026-11-29_تقرير_الموقع.png", (180, 150, 60)),
]


def write_png(path: Path, w: int, h: int, rgb: tuple[int, int, int]) -> None:
    raw = bytearray()
    for y in range(h):
        raw.append(0)  # نوع المرشّح: None
        for x in range(w):
            r, g, b = rgb
            r = min(255, r + x * 2 % 60)
            g = min(255, g + y * 3 % 60)
            raw += bytes((r, g, b))

    def chunk(tag: bytes, data: bytes) -> bytes:
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))
    path.write_bytes(png)


def main() -> None:
    HERE.mkdir(parents=True, exist_ok=True)
    for name, rgb in SAMPLES:
        write_png(HERE / name, 160, 120, rgb)
    print(f"تم توليد {len(SAMPLES)} صورة تجريبية في {HERE}")


if __name__ == "__main__":
    main()
