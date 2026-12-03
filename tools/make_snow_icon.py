#!/usr/bin/env python3
"""Generuje domyslna ikone alertu sniegowego (data/icon50/snieg.bmp).

16-bit BMP RGB565 BI_BITFIELDS 480x320 - ten sam format co burza.bmp/wiatr.bmp
(po konwersji bmp24to16). Czysty Python bez zaleznosci (rysowanie piksel po
pikselu). Grafika wypelnia CALY ekran alertu (firmware skaluje fit=cover).

    python3 tools/make_snow_icon.py
"""
import math
import os
import struct

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "icon50", "snieg.bmp")
W, H = 480, 320


def make_image():
    # Pionowy gradient nieba (chłodny granat - pasuje do akcentu #4cc9f0).
    top = (16, 34, 72)
    bottom = (52, 112, 172)
    px = [[tuple(int(top[c] + (bottom[c] - top[c]) * y / (H - 1)) for c in range(3))
           for _ in range(W)] for y in range(H)]

    SNOW_WHITE = (237, 244, 255)

    def blend(x, y, alpha, thick):
        for dy in range(-thick // 2, thick // 2 + 1):
            for dx in range(-thick // 2, thick // 2 + 1):
                xx, yy = x + dx, y + dy
                if 0 <= xx < W and 0 <= yy < H:
                    r, g, b = px[yy][xx]
                    w = 1.0 - alpha
                    px[yy][xx] = (
                        int(r * w + SNOW_WHITE[0] * alpha),
                        int(g * w + SNOW_WHITE[1] * alpha),
                        int(b * w + SNOW_WHITE[2] * alpha),
                    )

    def line(x0, y0, x1, y1, thick=2, alpha=0.9):
        x0, y0, x1, y1 = int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        while True:
            blend(x0, y0, alpha, thick)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def disc(cx, cy, r, alpha=0.95):
        cx, cy, r = int(round(cx)), int(round(cy)), int(round(r))
        for yy in range(max(0, cy - r), min(H, cy + r + 1)):
            dy = yy - cy
            half = int((r * r - dy * dy) ** 0.5)
            for xx in range(max(0, cx - half), min(W, cx + half + 1)):
                r0, g0, b0 = px[yy][xx]
                px[yy][xx] = (
                    int(r0 * (1 - alpha) + SNOW_WHITE[0] * alpha),
                    int(g0 * (1 - alpha) + SNOW_WHITE[1] * alpha),
                    int(b0 * (1 - alpha) + SNOW_WHITE[2] * alpha),
                )

    def snowflake(cx, cy, radius, thick=3, alpha=0.9):
        disc(cx, cy, max(3, radius // 8), alpha)
        for i in range(6):
            a = i * math.pi / 3.0
            c, s = math.cos(a), math.sin(a)
            # punkt konca ramienia
            x2, y2 = cx + radius * c, cy + radius * s
            line(cx, cy, x2, y2, thick, alpha)
            # rozgalezienia na 55% i 80% dlugosci
            for t in (0.55, 0.8):
                bx, by = cx + (radius * t) * c, cy + (radius * t) * s
                for sgn in (-1, 1):
                    ang = a + sgn * 0.5
                    e2x, e2y = math.cos(ang), math.sin(ang)
                    ex, ey = bx + radius * 0.22 * e2x, by + radius * 0.22 * e2y
                    line(bx, by, ex, ey, max(2, thick - 1), alpha)

    # Duzy pletek w centrum
    snowflake(240, 138, 96, 4)
    # Sredni po lewej u dolu
    snowflake(104, 248, 46, 3)
    # Sredni po prawej u gory
    snowflake(396, 86, 40, 3)
    # Maly prawy dol
    snowflake(330, 268, 26, 2)
    # Maly lewy gora
    snowflake(150, 58, 22, 2)
    return px


def save_bmp16(px, path):
    off = 66
    row_out = ((16 * W + 31) // 32) * 4
    size = off + row_out * H
    out = bytearray(size)
    out[0:2] = b'BM'
    struct.pack_into('<I', out, 2, size)
    struct.pack_into('<I', out, 10, off)
    struct.pack_into('<I', out, 14, 40)
    struct.pack_into('<i', out, 18, W)
    struct.pack_into('<i', out, 22, H)
    struct.pack_into('<H', out, 26, 1)
    struct.pack_into('<H', out, 28, 16)
    struct.pack_into('<I', out, 30, 3)          # BI_BITFIELDS
    struct.pack_into('<I', out, 34, row_out * H)
    struct.pack_into('<i', out, 38, 2835)
    struct.pack_into('<i', out, 42, 2835)
    struct.pack_into('<I', out, 54, 0xF800)
    struct.pack_into('<I', out, 58, 0x07E0)
    struct.pack_into('<I', out, 62, 0x001F)
    for y in range(H):
        # bottom-up: wiersz pliku y = wiersz obrazu (H-1-y)
        src = px[H - 1 - y]
        o = off + y * row_out
        for x in range(W):
            r, g, b = src[x]
            v = ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)
            out[o + x * 2] = v & 0xFF
            out[o + x * 2 + 1] = (v >> 8) & 0xFF
    with open(path, 'wb') as f:
        f.write(out)
    return len(out)


def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    px = make_image()
    n = save_bmp16(px, OUT)
    print("zapisano", OUT, n, "B")


if __name__ == "__main__":
    main()