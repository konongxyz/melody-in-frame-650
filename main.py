#!/usr/bin/env python3
"""Melody No 650 -- Your Melody, framed.

Renders the eight SYMPHONY Prelude notes (A4 D5 E4 A4 D5 D4 D5 G4)
as a framed certificate PNG at /output/entry.png.
Pure Python standard library only. Deterministic.
Rendered at 2x supersampling, box-downscaled to 1024x1024.
"""
import math
import os
import struct
import zlib

SS = 2                      # supersampling factor
W = 1024                    # final width / height
SW = W * SS                 # supersampled size

IVORY = (246, 239, 221)
INK = (35, 32, 26)
GOLD = (176, 138, 46)
GOLD_DARK = (138, 104, 28)
GOLD_LIGHT = (203, 168, 92)
CARD = (255, 253, 244)
MUTED = (96, 88, 70)

# ---------------------------------------------------------------- canvas
buf = bytearray(SW * SW * 3)


def _set(x, y, col):
    if 0 <= x < SW and 0 <= y < SW:
        i = (y * SW + x) * 3
        buf[i] = col[0]
        buf[i + 1] = col[1]
        buf[i + 2] = col[2]


def fill_all(col):
    row = bytes(col) * SW
    for y in range(SW):
        buf[y * SW * 3:(y + 1) * SW * 3] = row


def circle(cx, cy, r, col):
    """Filled circle; coordinates are in final (1024) space."""
    cx *= SS
    cy *= SS
    r *= SS
    x0 = int(cx - r - 1)
    x1 = int(cx + r + 1)
    y0 = int(cy - r - 1)
    y1 = int(cy + r + 1)
    r2 = r * r
    for y in range(y0, y1 + 1):
        dy = y - cy
        for x in range(x0, x1 + 1):
            dx = x - cx
            if dx * dx + dy * dy <= r2:
                _set(x, y, col)


def rect(x, y, w, h, col):
    x0 = int(round(x * SS))
    y0 = int(round(y * SS))
    x1 = int(round((x + w) * SS))
    y1 = int(round((y + h) * SS))
    for yy in range(y0, y1):
        for xx in range(x0, x1):
            _set(xx, yy, col)


def rect_outline(x, y, w, h, t, col):
    rect(x, y, w, t, col)
    rect(x, y + h - t, w, t, col)
    rect(x, y, t, h, col)
    rect(x + w - t, y, t, h, col)


def line(x1, y1, x2, y2, t, col):
    """Thick line drawn by stamping circles along the segment."""
    dist = math.hypot(x2 - x1, y2 - y1)
    steps = max(2, int(dist / max(1.0, t * 0.35)))
    for i in range(steps + 1):
        f = i / steps
        circle(x1 + (x2 - x1) * f, y1 + (y2 - y1) * f, t / 2.0, col)


def polyline(points, t, col, close=False):
    pts = list(points)
    if close and len(pts) > 2:
        pts.append(pts[0])
    for a, b in zip(pts, pts[1:]):
        line(a[0], a[1], b[0], b[1], t, col)


def ellipse(cx, cy, rx, ry, angle_deg, col):
    """Filled ellipse rotated by angle_deg."""
    a = math.radians(angle_deg)
    ca, sa = math.cos(a), math.sin(a)
    ext = max(rx, ry) + 2
    x0 = int((cx - ext) * SS)
    x1 = int((cx + ext) * SS)
    y0 = int((cy - ext) * SS)
    y1 = int((cy + ext) * SS)
    for yy in range(y0, y1 + 1):
        for xx in range(x0, x1 + 1):
            dx = (xx / SS) - cx
            dy = (yy / SS) - cy
            u = dx * ca + dy * sa
            v = -dx * sa + dy * ca
            if (u / rx) ** 2 + (v / ry) ** 2 <= 1.0:
                _set(xx, yy, col)


def diamond(cx, cy, r, col):
    poly = [(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)]
    # fill by horizontal scan of the diamond
    for dy in range(-int(r * SS) - 1, int(r * SS) + 2):
        yy = cy + dy / SS
        half = r - abs(dy / SS)
        if half < 0:
            continue
        rect(cx - half, yy, half * 2, 1.0 / SS + 0.6, col)
    polyline(poly, 1.2, col, close=True)


# ---------------------------------------------------------------- font
# Hand-authored vector stroke font. Each glyph is a list of strokes;
# each stroke is a list of (x, y) points in a unit box, y = 0 at top,
# y = 1 at the baseline / bottom of a capital.
def _arc(cx, cy, r, a0, a1, n=10, rx=None):
    rx = r if rx is None else rx
    pts = []
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        pts.append((cx + rx * math.cos(a), cy + r * math.sin(a)))
    return pts


GLYPHS = {
    'A': [[(0, 1), (0.5, 0), (1, 1)], [(0.24, 0.66), (0.76, 0.66)]],
    'B': [[(0.08, 0), (0.08, 1)],
          [(0.08, 0), (0.58, 0), (0.82, 0.13), (0.82, 0.32), (0.58, 0.47), (0.08, 0.47)],
          [(0.08, 0.47), (0.62, 0.47), (0.88, 0.62), (0.88, 0.84), (0.62, 1), (0.08, 1)]],
    'C': [_arc(0.52, 0.5, 0.5, 55, 305, 14, rx=0.46)],
    'D': [[(0.08, 0), (0.08, 1)],
          [(0.08, 0), (0.5, 0), (0.86, 0.22), (0.86, 0.78), (0.5, 1), (0.08, 1)]],
    'E': [[(0.88, 0), (0.08, 0), (0.08, 1), (0.88, 1)],
          [(0.08, 0.5), (0.72, 0.5)]],
    'F': [[(0.88, 0), (0.08, 0), (0.08, 1)], [(0.08, 0.5), (0.68, 0.5)]],
    'G': [_arc(0.52, 0.5, 0.5, 55, 330, 15, rx=0.46),
          [(0.55, 0.58), (0.92, 0.58), (0.92, 0.86)]],
    'H': [[(0.06, 0), (0.06, 1)], [(0.94, 0), (0.94, 1)],
          [(0.06, 0.5), (0.94, 0.5)]],
    'I': [[(0.5, 0), (0.5, 1)], [(0.22, 0), (0.78, 0)], [(0.22, 1), (0.78, 1)]],
    'L': [[(0.08, 0), (0.08, 1), (0.86, 1)]],
    'M': [[(0.04, 1), (0.04, 0), (0.5, 0.62), (0.96, 0), (0.96, 1)]],
    'N': [[(0.06, 1), (0.06, 0), (0.94, 1), (0.94, 0)]],
    'O': [_arc(0.5, 0.5, 0.5, 0, 360, 20, rx=0.44)],
    'P': [[(0.08, 0), (0.08, 1)],
          [(0.08, 0), (0.6, 0), (0.88, 0.16), (0.88, 0.36), (0.6, 0.54), (0.08, 0.54)]],
    'R': [[(0.08, 0), (0.08, 1)],
          [(0.08, 0), (0.6, 0), (0.88, 0.16), (0.88, 0.36), (0.6, 0.54), (0.08, 0.54)],
          [(0.52, 0.54), (0.92, 1)]],
    'S': [[(0.86, 0.16), (0.68, 0.02), (0.36, 0.0), (0.16, 0.14), (0.16, 0.32),
           (0.34, 0.46), (0.68, 0.56), (0.86, 0.68), (0.84, 0.86), (0.64, 1.0),
           (0.34, 1.0), (0.14, 0.86)]],
    'T': [[(0.04, 0), (0.96, 0)], [(0.5, 0), (0.5, 1)]],
    'U': [[(0.06, 0), (0.06, 0.72), (0.2, 0.94), (0.42, 1), (0.58, 1),
           (0.8, 0.94), (0.94, 0.72), (0.94, 0)]],
    'V': [[(0.02, 0), (0.5, 1), (0.98, 0)]],
    'Y': [[(0.02, 0), (0.5, 0.44), (0.98, 0)], [(0.5, 0.44), (0.5, 1)]],
    '0': [_arc(0.5, 0.5, 0.5, 0, 360, 20, rx=0.42)],
    '1': [[(0.3, 0.22), (0.56, 0), (0.56, 1)], [(0.3, 1), (0.82, 1)]],
    '2': [[(0.14, 0.3), (0.28, 0.06), (0.56, 0), (0.8, 0.1), (0.84, 0.3),
           (0.72, 0.5), (0.14, 0.98), (0.86, 0.98)]],
    '3': [[(0.16, 0.14), (0.44, 0.0), (0.72, 0.04), (0.84, 0.22), (0.7, 0.42),
           (0.44, 0.48)],
          [(0.44, 0.48), (0.72, 0.54), (0.86, 0.74), (0.74, 0.96), (0.44, 1.0),
           (0.16, 0.88)]],
    '4': [[(0.62, 1), (0.62, 0), (0.08, 0.68), (0.92, 0.68)]],
    '5': [[(0.84, 0.02), (0.2, 0.02), (0.16, 0.44), (0.5, 0.38), (0.78, 0.48),
           (0.86, 0.7), (0.72, 0.94), (0.42, 1.0), (0.16, 0.9)]],
    '6': [[(0.8, 0.14), (0.56, 0.02), (0.3, 0.12), (0.16, 0.42), (0.14, 0.72),
           (0.28, 0.94), (0.54, 1.0), (0.78, 0.9), (0.86, 0.68), (0.74, 0.5),
           (0.46, 0.44), (0.2, 0.56)]],
    '8': [_arc(0.5, 0.26, 0.26, 0, 360, 14, rx=0.3),
          _arc(0.5, 0.72, 0.28, 0, 360, 16, rx=0.36)],
    '.': [[(0.5, 0.94)]],
    '-': [[(0.14, 0.5), (0.86, 0.5)]],
    '\u00b7': [[(0.5, 0.5)]],
    ' ': [],
}


def text_width(s, size, spacing=0.0, wf=0.60):
    adv = size * wf + spacing
    total = 0.0
    for ch in s:
        if ch == ' ':
            total += size * 0.42 + spacing
        elif ch in '.\u00b7':
            total += size * 0.30 + spacing
        elif ch == '1':
            total += size * 0.52 + spacing
        else:
            total += adv
    return total - (spacing if s else 0.0)


def draw_text(s, cx, y_top, size, col, spacing=0.0, thick=None, wf=0.60):
    """Draw s centred at cx; y_top is the top of the cap height."""
    if thick is None:
        thick = max(2.2, size * 0.105)
    gw = size * wf            # glyph box width
    x = cx - text_width(s, size, spacing, wf) / 2.0
    for ch in s:
        if ch == ' ':
            x += size * 0.42 + spacing
            continue
        if ch in '.\u00b7':
            w = size * 0.30
        elif ch == '1':
            w = size * 0.52
        else:
            w = gw
        glyph = GLYPHS.get(ch)
        if glyph:
            for stroke in glyph:
                pts = [(x + px * w, y_top + py * size) for px, py in stroke]
                if len(pts) == 1:
                    circle(pts[0][0], pts[0][1], thick * 0.62, col)
                else:
                    polyline(pts, thick, col)
        x += w + spacing
    return x


# ---------------------------------------------------------------- scene
NOTES = [
    ("A4", 3, 1.0),   # name, diatonic step above E4 (bottom line), beats
    ("D5", 6, 1.0),
    ("E4", 0, 0.5),
    ("A4", 3, 0.5),
    ("D5", 6, 1.0),
    ("D4", -1, 0.5),
    ("D5", 6, 0.5),
    ("G4", 2, 1.0),
]


def corner_ornament(cx, cy, sx, sy):
    """Small tidy L-shaped corner ornament with a diamond."""
    line(cx, cy, cx + sx * 34, cy, 3, GOLD)
    line(cx, cy, cx, cy + sy * 34, 3, GOLD)
    diamond(cx + sx * 46, cy + sy * 46, 6, GOLD)
    circle(cx + sx * 34, cy, 3.4, GOLD)
    circle(cx, cy + sy * 34, 3.4, GOLD)


def flag(x, y_top, direction, col):
    """Single eighth-note flag. direction=+1 stem up (flag at top,
    curving right and down); direction=-1 stem down (flag at bottom)."""
    if direction > 0:
        pts = [(x, y_top), (x + 11, y_top + 7), (x + 16, y_top + 19),
               (x + 13, y_top + 33), (x + 4, y_top + 40)]
    else:
        pts = [(x, y_top), (x + 11, y_top - 7), (x + 16, y_top - 19),
               (x + 13, y_top - 33), (x + 4, y_top - 40)]
    polyline(pts, 5.0, col)


def draw():
    fill_all(IVORY)

    # ---- double-rule frame
    rect_outline(36, 36, W - 72, W - 72, 6, GOLD)
    rect_outline(52, 52, W - 104, W - 104, 2, INK)
    corner_ornament(66, 66, 1, 1)
    corner_ornament(W - 66, 66, -1, 1)
    corner_ornament(66, W - 66, 1, -1)
    corner_ornament(W - 66, W - 66, -1, -1)

    # ---- header
    draw_text("SYMPHONY", 512, 84, 54, INK, spacing=10)
    draw_text("PRELUDE", 512, 152, 23, GOLD_DARK, spacing=9)
    line(312, 196, 712, 196, 2.5, GOLD)
    diamond(512, 196, 5, GOLD)

    # ---- section title
    draw_text("YOUR MELODY", 512, 216, 64, INK, spacing=4)

    # ---- staff panel
    px, py, pw, ph = 88, 306, 848, 262
    rect(px, py, pw, ph, CARD)
    rect_outline(px, py, pw, ph, 2, INK)

    staff_left, staff_right = 138, 886
    spacing = 26.0
    bottom = 446.0                     # bottom line = E4
    for i in range(5):
        y = bottom - i * spacing
        line(staff_left, y, staff_right, y, 2.2, INK)

    # stylised treble clef: large thin gold "G" with a swirl tail
    draw_text("G", 178, bottom - 4 * spacing - 16, 118, GOLD, thick=3.4)

    note_xs = [268, 344, 420, 496, 588, 664, 740, 816]
    stem_len = 76.0
    for idx, ((name, step, beats), nx) in enumerate(zip(NOTES, note_xs)):
        ny = bottom - step * (spacing / 2.0)
        middle = bottom - 4 * (spacing / 2.0)   # B4, the middle line
        stem_up = ny > middle
        if stem_up:
            sx = nx + 13.5
            line(sx, ny - 2, sx, ny - stem_len, 3.2, INK)
            if beats == 0.5:
                flag(sx, ny - stem_len, +1, INK)
        else:
            sx = nx - 13.5
            line(sx, ny + 2, sx, ny + stem_len, 3.2, INK)
            if beats == 0.5:
                flag(sx, ny + stem_len, -1, INK)
        ellipse(nx, ny, 15.5, 11.0, -20, INK)
        # labels under the note, inside the panel
        draw_text(name, nx, 478, 30, INK)
        draw_text("1 BEAT" if beats == 1.0 else "HALF BEAT", nx, 520, 18,
                  GOLD_DARK, spacing=0.0, wf=0.41)

    # bar line between note 4 and note 5 (after 3 beats), final double bar
    line(542, bottom - 4 * spacing, 542, bottom, 2.6, INK)
    line(862, bottom - 4 * spacing, 862, bottom, 2.2, INK)
    rect(870, bottom - 4 * spacing, 7, 4 * spacing, INK)

    # ---- sequence line
    draw_text("THE EIGHT NOTES \u00b7 A4 \u00b7 D5 \u00b7 E4 \u00b7 A4 \u00b7 "
              "D5 \u00b7 D4 \u00b7 D5 \u00b7 G4", 512, 592, 25, INK, spacing=0.5)

    # ---- plaque
    qx, qy, qw, qh = 182, 646, 660, 158
    rect(qx, qy, qw, qh, CARD)
    rect_outline(qx, qy, qw, qh, 3.5, GOLD)
    rect_outline(qx + 9, qy + 9, qw - 18, qh - 18, 1.6, GOLD)
    draw_text("PRELUDE PASS", 512, qy + 22, 20, GOLD_DARK, spacing=8)
    draw_text("MELODY NO 650", 512, qy + 56, 72, INK, spacing=1)

    # ---- footer
    diamond(512, 838, 5, GOLD)
    draw_text("REGISTERED ON BNB CHAIN \u00b7 PRELUDE PASS NO 650",
              512, 856, 19, MUTED, spacing=1.5)
    draw_text("SYMPHONY-OPUS.PAGES.DEV", 512, 890, 19, GOLD_DARK, spacing=2.5)


# ---------------------------------------------------------------- png out
def downscale():
    out = bytearray(W * W * 3)
    for y in range(W):
        for x in range(W):
            r = g = b = 0
            for dy in range(SS):
                base = (((y * SS + dy) * SW) + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += buf[i]
                    g += buf[i + 1]
                    b += buf[i + 2]
            n = SS * SS
            o = (y * W + x) * 3
            out[o] = (r + n // 2) // n
            out[o + 1] = (g + n // 2) // n
            out[o + 2] = (b + n // 2) // n
    return bytes(out)


def write_png(path, pixels):
    raw = bytearray()
    stride = W * 3
    for y in range(W):
        raw.append(0)
        raw += pixels[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        c += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return c

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, W, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def main():
    draw()
    pixels = downscale()
    os.makedirs("/output", exist_ok=True)
    write_png("/output/entry.png", pixels)


if __name__ == "__main__":
    main()
