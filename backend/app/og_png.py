"""Pure-stdlib raster PNG social card generator (1200x630) — zero Pillow/Cairo dependency.

Renders Sankalp's peacock-teal-to-gold heritage gradient banner with a crisp gold
border frame and optional progress bar so WhatsApp, X, LinkedIn, Telegram, and
Discord crawlers always receive a real PNG og:image.
"""
import struct
import zlib


def _chunk(chunk_type: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(chunk_type + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + chunk_type + data + struct.pack(">I", crc)


def render_heritage_png(progress: int | None = None, pillar: str = "dharma") -> bytes:
    width, height = 1200, 630
    accent_map = {
        "dharma": (155, 44, 44),   # sindoor
        "artha": (182, 138, 45),   # gold
        "kama": (200, 109, 31),    # saffron
        "moksha": (23, 78, 82),    # peacock
    }
    acc_r, acc_g, acc_b = accent_map.get((pillar or "").lower(), (217, 170, 78))
    gold = (217, 170, 78)

    pct = None if progress is None else max(0, min(100, int(progress)))
    bar_left, bar_right, bar_top, bar_bottom = 140, 1060, 446, 474
    bar_fill_x = bar_left + int((bar_right - bar_left) * (pct or 0) / 100) if pct is not None else bar_left

    # Build one scanline byte buffer efficiently using row templates
    raw_rows = bytearray()
    for y in range(height):
        t_y = y / (height - 1)
        # Base peacock-teal deep gradient (#143b40 -> #0b2226)
        base_r = int(20 * (1 - t_y) + 11 * t_y)
        base_g = int(59 * (1 - t_y) + 34 * t_y)
        base_b = int(64 * (1 - t_y) + 38 * t_y)

        # Horizontal gold frame bars at top/bottom
        is_border_y = (38 <= y <= 41) or (588 <= y <= 591)
        in_accent_band = 138 <= y <= 148
        in_title_stripe = 230 <= y <= 238
        in_sub_stripe = 266 <= y <= 272
        in_bar = pct is not None and bar_top <= y <= bar_bottom

        raw_rows.append(0)  # PNG filter type 0 (None)
        if is_border_y:
            row = bytearray((base_r, base_g, base_b) * width)
            for x in range(38, 1162):
                i = x * 3
                row[i], row[i + 1], row[i + 2] = gold
            raw_rows.extend(row)
        else:
            row = bytearray((base_r, base_g, base_b) * width)
            if 42 <= y <= 587:
                for bx in range(38, 42):
                    i = bx * 3
                    row[i], row[i + 1], row[i + 2] = gold
                for bx in range(1158, 1162):
                    i = bx * 3
                    row[i], row[i + 1], row[i + 2] = gold
            if in_accent_band:
                for x in range(140, 320):
                    i = x * 3
                    row[i], row[i + 1], row[i + 2] = acc_r, acc_g, acc_b
            if in_title_stripe:
                for x in range(140, 620):
                    i = x * 3
                    row[i], row[i + 1], row[i + 2] = (245, 236, 214)
            if in_sub_stripe:
                for x in range(140, 480):
                    i = x * 3
                    row[i], row[i + 1], row[i + 2] = (182, 174, 155)
            if in_bar:
                for x in range(bar_left, bar_right):
                    i = x * 3
                    if x < bar_fill_x:
                        row[i], row[i + 1], row[i + 2] = gold
                    else:
                        row[i], row[i + 1], row[i + 2] = (46, 76, 80)
            raw_rows.extend(row)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    compressed = zlib.compress(bytes(raw_rows), level=6)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", ihdr)
        + _chunk(b"IDAT", compressed)
        + _chunk(b"IEND", b"")
    )
