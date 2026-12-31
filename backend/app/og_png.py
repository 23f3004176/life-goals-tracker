"""Pure-stdlib raster PNG social card generator (1200x630) with crisp bitmap text.

Zero Pillow/Cairo dependency: renders Sankalp's peacock-teal heritage gradient,
gold frame, pillar badge, REAL title & subtitle text using an embedded 5x7 ASCII
bitmap font, and optional progress bar so WhatsApp, X, LinkedIn, Telegram, and
Discord crawlers receive rich branded preview images.
"""
import struct
import zlib

# Compact 5x7 uppercase + digit + punctuation bitmap glyphs (each row = 5 bits)
_FONT_5X7: dict[str, tuple[int, ...]] = {
    "A": (0x0E, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11),
    "B": (0x1E, 0x11, 0x11, 0x1E, 0x11, 0x11, 0x1E),
    "C": (0x0E, 0x11, 0x10, 0x10, 0x10, 0x11, 0x0E),
    "D": (0x1C, 0x12, 0x11, 0x11, 0x11, 0x12, 0x1C),
    "E": (0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x1F),
    "F": (0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x10),
    "G": (0x0E, 0x11, 0x10, 0x17, 0x11, 0x11, 0x0F),
    "H": (0x11, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11),
    "I": (0x0E, 0x04, 0x04, 0x04, 0x04, 0x04, 0x0E),
    "J": (0x07, 0x02, 0x02, 0x02, 0x12, 0x12, 0x0C),
    "K": (0x11, 0x12, 0x14, 0x18, 0x14, 0x12, 0x11),
    "L": (0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x1F),
    "M": (0x11, 0x1B, 0x15, 0x15, 0x11, 0x11, 0x11),
    "N": (0x11, 0x19, 0x15, 0x13, 0x11, 0x11, 0x11),
    "O": (0x0E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E),
    "P": (0x1E, 0x11, 0x11, 0x1E, 0x10, 0x10, 0x10),
    "Q": (0x0E, 0x11, 0x11, 0x11, 0x15, 0x12, 0x0D),
    "R": (0x1E, 0x11, 0x11, 0x1E, 0x14, 0x12, 0x11),
    "S": (0x0F, 0x10, 0x10, 0x0E, 0x01, 0x01, 0x1E),
    "T": (0x1F, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04),
    "U": (0x11, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E),
    "V": (0x11, 0x11, 0x11, 0x11, 0x11, 0x0A, 0x04),
    "W": (0x11, 0x11, 0x11, 0x15, 0x15, 0x1B, 0x11),
    "X": (0x11, 0x11, 0x0A, 0x04, 0x0A, 0x11, 0x11),
    "Y": (0x11, 0x11, 0x0A, 0x04, 0x04, 0x04, 0x04),
    "Z": (0x1F, 0x01, 0x02, 0x04, 0x08, 0x10, 0x1F),
    "0": (0x0E, 0x11, 0x13, 0x15, 0x19, 0x11, 0x0E),
    "1": (0x04, 0x0C, 0x04, 0x04, 0x04, 0x04, 0x0E),
    "2": (0x0E, 0x11, 0x01, 0x02, 0x04, 0x08, 0x1F),
    "3": (0x1E, 0x01, 0x01, 0x0E, 0x01, 0x01, 0x1E),
    "4": (0x02, 0x06, 0x0A, 0x12, 0x1F, 0x02, 0x02),
    "5": (0x1F, 0x10, 0x1E, 0x01, 0x01, 0x11, 0x0E),
    "6": (0x06, 0x08, 0x10, 0x1E, 0x11, 0x11, 0x0E),
    "7": (0x1F, 0x01, 0x02, 0x04, 0x08, 0x08, 0x08),
    "8": (0x0E, 0x11, 0x11, 0x0E, 0x11, 0x11, 0x0E),
    "9": (0x0E, 0x11, 0x11, 0x0F, 0x01, 0x02, 0x0C),
    "-": (0x00, 0x00, 0x00, 0x1F, 0x00, 0x00, 0x00),
    ".": (0x00, 0x00, 0x00, 0x00, 0x00, 0x0C, 0x0C),
    ":": (0x00, 0x0C, 0x0C, 0x00, 0x0C, 0x0C, 0x00),
    "/": (0x01, 0x01, 0x02, 0x04, 0x08, 0x10, 0x10),
    "%": (0x19, 0x19, 0x02, 0x04, 0x08, 0x13, 0x13),
    "!": (0x04, 0x04, 0x04, 0x04, 0x04, 0x00, 0x04),
    "+": (0x00, 0x04, 0x04, 0x1F, 0x04, 0x04, 0x00),
    " ": (0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00),
}


def _chunk(chunk_type: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(chunk_type + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + chunk_type + data + struct.pack(">I", crc)


def _draw_text(
    canvas: list[bytearray],
    width: int,
    height: int,
    text: str,
    start_x: int,
    start_y: int,
    scale: int,
    color: tuple[int, int, int],
):
    r, g, b = color
    cursor_x = start_x
    for ch in (text or "").upper():
        glyph = _FONT_5X7.get(ch)
        if glyph is None:
            glyph = _FONT_5X7[" "]
        if cursor_x + 6 * scale >= width - 48:
            break
        for gy, row_bits in enumerate(glyph):
            for gx in range(5):
                if row_bits & (1 << (4 - gx)):
                    py0 = start_y + gy * scale
                    px0 = cursor_x + gx * scale
                    for py in range(py0, min(height, py0 + scale)):
                        row = canvas[py]
                        for px in range(px0, min(width, px0 + scale)):
                            idx = px * 3
                            row[idx] = r
                            row[idx + 1] = g
                            row[idx + 2] = b
        cursor_x += 6 * scale


def _wrap_lines(text: str, max_chars: int = 24, max_lines: int = 2) -> list[str]:
    clean = " ".join((text or "").split())
    if not clean:
        return []
    words = clean.split(" ")
    lines: list[str] = []
    cur = ""
    for w in words:
        cand = f"{cur} {w}".strip()
        if len(cand) <= max_chars:
            cur = cand
        else:
            if cur:
                lines.append(cur)
            cur = w[:max_chars]
            if len(lines) == max_lines:
                break
    if cur and len(lines) < max_lines:
        lines.append(cur)
    return lines


def render_heritage_png(
    progress: int | None = None,
    pillar: str = "dharma",
    title: str | None = None,
    subtitle: str | None = None,
) -> bytes:
    width, height = 1200, 630
    accent_map = {
        "dharma": (182, 72, 58),
        "artha": (204, 158, 56),
        "kama": (214, 122, 42),
        "moksha": (52, 138, 132),
    }
    p_name = (pillar or "dharma").strip().lower()
    accent = accent_map.get(p_name, (217, 170, 78))
    gold = (217, 170, 78)
    cream = (247, 239, 220)
    muted = (196, 187, 168)

    pct = None if progress is None else max(0, min(100, int(progress)))
    bar_left, bar_right, bar_top, bar_bottom = 110, 1090, 480, 506
    bar_fill_x = bar_left + int((bar_right - bar_left) * (pct or 0) / 100) if pct is not None else bar_left

    canvas: list[bytearray] = []
    for y in range(height):
        t_y = y / (height - 1)
        base_r = int(20 * (1 - t_y) + 10 * t_y)
        base_g = int(59 * (1 - t_y) + 31 * t_y)
        base_b = int(64 * (1 - t_y) + 35 * t_y)
        row = bytearray((base_r, base_g, base_b) * width)
        if (34 <= y <= 37) or (592 <= y <= 595):
            for x in range(34, 1166):
                i = x * 3
                row[i], row[i + 1], row[i + 2] = gold
        elif 38 <= y <= 591:
            for bx in (34, 35, 36, 37, 1162, 1163, 1164, 1165):
                i = bx * 3
                row[i], row[i + 1], row[i + 2] = gold
        if 118 <= y <= 162:
            for x in range(110, 340):
                i = x * 3
                row[i], row[i + 1], row[i + 2] = accent
        if pct is not None and bar_top <= y <= bar_bottom:
            for x in range(bar_left, bar_right):
                i = x * 3
                if x < bar_fill_x:
                    row[i], row[i + 1], row[i + 2] = gold
                else:
                    row[i], row[i + 1], row[i + 2] = (46, 76, 80)
        canvas.append(row)

    # Render crisp real text onto the heritage card
    _draw_text(canvas, width, height, p_name, 132, 129, 3, (255, 248, 232))
    _draw_text(canvas, width, height, "SANKALP CALM LIFE OS", 700, 130, 3, gold)

    headline = (title or "SANKALP LIFE GOALS").strip()
    ascii_headline = "".join(ch if ch.upper() in _FONT_5X7 else " " for ch in headline)
    if not ascii_headline.strip():
        ascii_headline = f"{p_name.upper()} SANKALP"
    lines = _wrap_lines(ascii_headline, max_chars=22, max_lines=2)
    y_cursor = 216
    for line in lines:
        _draw_text(canvas, width, height, line, 110, y_cursor, 6, cream)
        y_cursor += 62

    sub_text = subtitle or (f"PROGRESS {pct}% COMPLETE" if pct is not None else "DHARMA - ARTHA - KAMA - MOKSHA")
    _draw_text(canvas, width, height, sub_text[:36], 110, 392, 4, muted)

    if pct is not None:
        _draw_text(canvas, width, height, f"{pct}%", 110, 524, 3, gold)
    _draw_text(canvas, width, height, "SANKALP.LIFE", 880, 524, 3, muted)

    raw_rows = bytearray()
    for row in canvas:
        raw_rows.append(0)
        raw_rows.extend(row)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    compressed = zlib.compress(bytes(raw_rows), level=6)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", ihdr)
        + _chunk(b"IDAT", compressed)
        + _chunk(b"IEND", b"")
    )
