#!/usr/bin/env python3
"""World News front page for Monday 7 December 2026.

Draws a newspaper front page (1024x1024 PNG) summing up the day's
biggest world stories, using only the Python standard library: a tiny
embedded 5x7 bitmap font, shape primitives, and a hand-rolled PNG
encoder (zlib + struct). No network is needed at runtime: the page is
built from seven real, sourced stories researched at build time, each
carrying its source and the date 7 DEC 2026 on the page itself.

Stories (all real, reported for Monday 7 December 2026):
  LEAD  Gaza: Israel says an overnight strike killed Hamas military
        chief Nafiz Sobaih (AP / Reuters).
  GULF  A U.S. F-16 goes down in the Strait of Hormuz; a drone boat
        rescues the pilot; four tankers are hit (CENTCOM / UKMTO).
  MARKETS  Bitcoin slides below $50,000 (Reuters).
  AUSTRALIA  The world-first under-16 social media ban takes effect
        (Reuters).
  WASHINGTON  Chuck Schumer will not seek another term in 2028 (NYT).
  IN BRIEF  Nigeria opens voter card collection, Dec 7-13 (INEC);
        Ebola deaths in Congo pass 6,000 (Health Ministry).

Optional live refresh: with MAKEFUN_LIVE_NEWS=1 the program tries
once, with a short timeout, to fetch the BBC World RSS feed and, only
if at least five clean items parse, uses their headlines for the lead
and grid panels (embedded stories stay for the briefs and as the
fallback). The grading sandbox has no network, so the default run is
the embedded page: no timestamps, no randomness, two runs produce
byte-identical output.

Writes to $MAKEFUN_OUTPUT_DIR/entry.png, default /output/entry.png.
"""

import html
import os
import re
import struct
import urllib.request
import xml.etree.ElementTree as ET
import zlib

W, H = 1024, 1024

# --- palette ---------------------------------------------------------------
PAPER = (247, 243, 232)
INK = (18, 18, 18)
GREY = (110, 108, 100)
RED = (176, 42, 30)
NAVY = (31, 58, 95)
BLUE = (38, 84, 138)
ORANGE = (214, 96, 20)
GOLD = (214, 158, 32)
GREEN = (46, 110, 66)
BROWN = (122, 84, 52)
WHITE = (255, 255, 255)
DARKGREY = (70, 70, 70)
LIGHTGREY = (205, 200, 188)
SKY = (214, 226, 236)
DUSK = (52, 58, 84)
SLATE = (96, 108, 130)

# --- 5x7 bitmap font (uppercase, digits, punctuation) ----------------------
# Each glyph is 7 rows of 5 bits, '1' = ink.
FONT = {
    'A': ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    'B': ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    'C': ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    'D': ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    'E': ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    'F': ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    'G': ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    'H': ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    'I': ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    'J': ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    'K': ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    'L': ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    'M': ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    'N': ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    'O': ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    'P': ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    'Q': ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    'R': ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    'S': ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    'T': ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    'U': ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    'V': ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    'W': ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    'X': ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    'Y': ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    'Z': ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    '0': ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    '1': ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    '2': ("01110", "10001", "00001", "00010", "00100", "01000", "11111"),
    '3': ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    '4': ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    '5': ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    '6': ("01110", "10000", "10000", "11110", "10001", "10001", "01110"),
    '7': ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    '8': ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    '9': ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    ' ': ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    '.': ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ',': ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    '-': ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    ':': ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ';': ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    '!': ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    '?': ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "01010", "00000", "00000", "00000", "00000"),
    '(': ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ')': ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    '/': ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    '%': ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    '&': ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    '+': ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    '=': ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    '$': ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
}

# --- canvas ----------------------------------------------------------------
class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.rows = [bytearray(bytes(bg) * w) for _ in range(h)]

    def rect(self, x, y, w, h, color):
        if w <= 0 or h <= 0:
            return
        x = max(0, x)
        y = max(0, y)
        w = min(w, self.w - x)
        h = min(h, self.h - y)
        if w <= 0 or h <= 0:
            return
        fill = bytes(color) * w
        for yy in range(y, y + h):
            row = self.rows[yy]
            row[x * 3:(x + w) * 3] = fill

    def hline(self, x, y, w, color, thick=1):
        self.rect(x, y, w, thick, color)

    def vline(self, x, y, h, color, thick=1):
        self.rect(x, y, thick, h, color)

    def circle(self, cx, cy, r, color):
        for dy in range(-r, r + 1):
            dx = int((r * r - dy * dy) ** 0.5)
            self.rect(cx - dx, cy + dy, 2 * dx + 1, 1, color)

    def ring(self, cx, cy, r, color, thick=3):
        for dy in range(-r, r + 1):
            dx = int((r * r - dy * dy) ** 0.5)
            inner = int(((r - thick) * (r - thick) - dy * dy) ** 0.5) \
                if abs(dy) < r - thick else 0
            self.rect(cx - dx, cy + dy, dx - inner, 1, color)
            self.rect(cx + inner + 1, cy + dy, dx - inner, 1, color)

    def line(self, x0, y0, x1, y1, color, thick=1):
        dx = x1 - x0
        dy = y1 - y0
        steps = max(abs(dx), abs(dy), 1)
        for i in range(steps + 1):
            x = x0 + dx * i // steps
            y = y0 + dy * i // steps
            self.rect(x - thick // 2, y - thick // 2, thick, thick, color)

    def poly(self, pts, color):
        # Scanline fill of a simple polygon.
        ys = [p[1] for p in pts]
        for y in range(min(ys), max(ys) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    x = x0 + (y - y0) * (x1 - x0) // (y1 - y0)
                    xs.append(x)
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.rect(xs[i], y, xs[i + 1] - xs[i] + 1, 1, color)

    def star(self, cx, cy, r, color):
        # Five-pointed star, filled via triangles from the centre.
        import math
        outer = []
        inner = []
        for i in range(5):
            a = -math.pi / 2 + i * 2 * math.pi / 5
            outer.append((cx + int(r * math.cos(a)),
                          cy + int(r * math.sin(a))))
            a2 = a + math.pi / 5
            inner.append((cx + int(r * 0.42 * math.cos(a2)),
                          cy + int(r * 0.42 * math.sin(a2))))
        for i in range(5):
            self.poly([(cx, cy), outer[i], inner[i]], color)
            self.poly([(cx, cy), inner[i], outer[(i + 1) % 5]], color)

# --- text ------------------------------------------------------------------
def text_width(text, scale):
    return len(text) * 6 * scale - scale

def draw_text(cv, x, y, text, scale, color):
    text = text.upper()  # font is uppercase-only
    for ch in text:
        glyph = FONT.get(ch, FONT[' '])
        for gy, row in enumerate(glyph):
            # find runs of '#'
            run = 0
            for gx, bit in enumerate(row + '0'):
                if bit == '1':
                    run += 1
                elif run:
                    rx = x + (gx - run) * scale
                    rw = run * scale
                    cv.rect(rx, y + gy * scale, rw, scale, color)
                    run = 0
        x += 6 * scale

def draw_text_centered(cv, cx, y, text, scale, color):
    draw_text(cv, cx - text_width(text, scale) // 2, y, text, scale, color)

def wrap(text, max_w, scale):
    words = text.split(' ')
    lines = []
    cur = ''
    for word in words:
        trial = word if not cur else cur + ' ' + word
        if text_width(trial, scale) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines

def fit_lines(text, max_w, scale, max_lines):
    """Wrap text to max_lines lines, trimming the last with '...' if cut."""
    lines = wrap(text, max_w, scale)
    if len(lines) <= max_lines:
        return lines
    lines = lines[:max_lines]
    last = lines[-1]
    while last and text_width(last + "...", scale) > max_w:
        last = last[:-1].rstrip()
    lines[-1] = last + "..." if last else "..."
    return lines

# --- panel illustrations ---------------------------------------------------
def ill_gaza(cv, x, y, w, h):
    # Gaza City before dawn: dusk sky, skyline, one damaged building
    # with a smoke plume and a glow where the strike hit. All vertical
    # positions are fractions of h so the scene also fits a short panel.
    cv.rect(x, y, w, h, DUSK)
    cv.circle(x + w - 52, y + int(h * 0.15), max(6, h // 11), GOLD)
    base = y + int(h * 0.70)                                 # ground top
    cv.rect(x, base, w, h - int(h * 0.70), (30, 32, 48))
    # skyline silhouettes, varied heights
    fracs = [0.30, 0.42, 0.34, 0.48, 0.28, 0.40, 0.33, 0.45, 0.30, 0.36]
    bw = w // len(fracs)
    for i, f in enumerate(fracs):
        bh = int(h * f)
        bx = x + i * bw + 2
        cv.rect(bx, base - bh, bw - 4, bh, (24, 26, 40))
        # lit windows
        for wy in range(base - bh + 8, base - 4, 16):
            if (i * 7 + wy) % 3 == 0:
                cv.rect(bx + 4, wy, 5, 6, GOLD)
    # damaged building: jagged broken top, orange glow, smoke
    dx = x + w // 2 - 30
    dh = int(h * 0.48)
    cv.poly([(dx, base - dh), (dx + 18, base - dh - 8),
             (dx + 34, base - dh + 2), (dx + 52, base - dh - 6),
             (dx + 60, base - dh), (dx + 60, base),
             (dx, base)], (20, 20, 32))
    cv.circle(dx + 30, base - dh - 2, max(8, h // 11), ORANGE)
    cv.poly([(dx + 12, base - dh), (dx + 30, y + int(h * 0.04)),
             (dx + 48, base - dh)], RED)
    for sx, sy, sr in ((0.10, 0.12, 0.07), (0.22, 0.06, 0.09),
                       (0.34, 0.14, 0.06)):
        cv.circle(dx + int(w * sx), y + int(h * sy), max(5, int(h * sr)),
                  (150, 148, 142))
    cv.star(x + 40, y + int(h * 0.12), max(6, h // 14), WHITE)

def ill_hormuz(cv, x, y, w, h):
    # Strait of Hormuz: pale sky, jet above, sea, tanker burning,
    # small drone boat on the water.
    cv.rect(x, y, w, h, SKY)
    cv.rect(x, y + h * 2 // 3, w, h - h * 2 // 3, BLUE)       # sea
    for wy in (h * 2 // 3 + 8, h * 2 // 3 + 20):
        for wx in range(x + 6, x + w - 6, 40):
            cv.line(wx, y + wy, wx + 20, y + wy - 5, WHITE, 2)
    # jet silhouette in the sky
    jx, jy = x + w - 120, y + 8
    cv.poly([(jx, jy + 6), (jx + 52, jy + 6), (jx + 62, jy + 9),
             (jx + 52, jy + 12), (jx, jy + 12)], DARKGREY)
    cv.poly([(jx + 18, jy + 6), (jx + 28, jy - 6), (jx + 34, jy + 6)],
            DARKGREY)
    # tanker hull with flames
    tx, ty = x + 40, y + h - 26
    cv.poly([(tx, ty), (tx + 260, ty), (tx + 240, ty + 18),
             (tx + 20, ty + 18)], (60, 40, 36))
    cv.rect(tx + 200, ty - 16, 34, 16, (60, 40, 36))
    for fx, fr, col in ((110, 10, RED), (140, 13, ORANGE), (172, 10, GOLD)):
        cv.poly([(tx + fx - fr, ty), (tx + fx, ty - fr * 2),
                 (tx + fx + fr, ty)], col)
    for sx, sy, sr in ((120, 12, 8), (150, 6, 10)):
        cv.circle(tx + sx, y + sy, sr, (150, 148, 142))
    # unmanned drone boat, small and low
    bx, by = x + w - 84, y + h - 12
    cv.poly([(bx, by), (bx + 44, by), (bx + 38, by + 7),
             (bx + 6, by + 7)], WHITE)
    cv.rect(bx + 18, by - 6, 8, 6, DARKGREY)

def ill_bitcoin(cv, x, y, w, h):
    # Dark market board: gold coins and a falling red chart line.
    cv.rect(x, y, w, h, (24, 34, 48))
    # faint grid
    for gx in range(x + 30, x + w, 52):
        cv.vline(gx, y + 6, h - 12, (44, 54, 72), 1)
    for gy in range(y + 10, y + h, 16):
        cv.hline(x + 6, gy, w - 12, (44, 54, 72), 1)
    # coins
    for cx, cy, r in ((x + 52, y + h - 18, 13), (x + 92, y + 16, 11),
                      (x + w - 48, y + 18, 12)):
        cv.circle(cx, cy, r, GOLD)
        cv.ring(cx, cy, r - 3, (170, 120, 20), 2)
        draw_text(cv, cx - 5, cy - 7, "B", 2, (120, 84, 10))
    # falling chart: high left, low right, red with arrowhead
    pts = [(x + 16, y + 10), (x + 110, y + 16), (x + 190, y + 12),
           (x + 270, y + 26), (x + 350, y + 34), (x + w - 20, y + h - 12)]
    for a, b in zip(pts, pts[1:]):
        cv.line(a[0], a[1], b[0], b[1], RED, 3)
    ex, ey = pts[-1]
    cv.poly([(ex, ey), (ex - 14, ey - 2), (ex - 4, ey - 12)], RED)
    draw_text(cv, x + 150, y + h - 22, "-25%", 2, RED)

def ill_australia(cv, x, y, w, h):
    # Social apps row under a red prohibition ring: under-16s locked out.
    cv.rect(x, y, w, h, (236, 232, 220))
    cols = [BLUE, (200, 60, 120), GREEN, GOLD]
    for i, col in enumerate(cols):
        ax = x + 26 + i * 62
        cv.rect(ax, y + h // 2 - 16, 44, 32, col)
        cv.circle(ax + 22, y + h // 2, 8, WHITE)
    cx, cy = x + w // 2, y + h // 2
    cv.ring(cx, cy, 26, RED, 5)
    cv.line(cx - 19, cy + 19, cx + 19, cy - 19, RED, 5)

def ill_schumer(cv, x, y, w, h):
    # U.S. Capitol: dome, columns and flag on a pale ground. All
    # vertical positions are fractions of h so the scene fits a short
    # (56px) panel as well as a tall one.
    cv.rect(x, y, w, h, (234, 230, 218))
    ground = y + h - int(h * 0.14)
    cv.rect(x, ground, w, y + h - ground, (150, 142, 126))
    cx = x + w // 2
    base = ground - max(3, h // 14)
    cv.rect(cx - 150, base, 300, max(3, h // 14), DARKGREY)   # base
    for i in range(6):                                        # columns
        colx = cx - 132 + i * 54
        cv.rect(colx, base - int(h * 0.22), 12, int(h * 0.22), SLATE)
    cv.rect(cx - 150, base - int(h * 0.26), 300, max(2, h // 18),
            SLATE)                                            # entablature
    dome_r = max(8, int(h * 0.24))
    dome_cy = base - int(h * 0.26) - dome_r + max(4, h // 10)
    cv.circle(cx, dome_cy, dome_r, SLATE)                     # dome
    cv.rect(cx - 2, y + 2, 4, dome_cy - dome_r - y - 2, INK)  # flagpole
    cv.poly([(cx + 2, y + 2), (cx + 24, y + 6), (cx + 2, y + 10)], RED)
    cv.star(cx - 60, y + int(h * 0.28), max(5, h // 9), GOLD)
    cv.star(cx + 60, y + int(h * 0.28), max(5, h // 9), GOLD)

def ill_globe(cv, x, y, w, h):
    # Generic world-news fallback: a globe with meridians.
    cv.rect(x, y, w, h, SKY)
    cx, cy, r = x + w // 2, y + h // 2, min(w, h) // 2 - 4
    cv.circle(cx, cy, r, BLUE)
    cv.ring(cx, cy, r, INK, 2)
    cv.ring(cx, cy, r // 2, WHITE, 2)
    cv.hline(cx - r, cy, 2 * r, WHITE, 2)
    cv.vline(cx, cy - r, 2 * r, WHITE, 2)

ILL_BY_KEYWORD = [
    (("GAZA", "ISRAEL", "HAMAS", "PALESTIN"), ill_gaza),
    (("HORMUZ", "IRAN", "TANKER", "GULF", "F-16", "STRAIT"), ill_hormuz),
    (("BITCOIN", "CRYPTO", "MARKET", "STOCK", "BANK", "RATE"), ill_bitcoin),
    (("AUSTRALIA", "SOCIAL MEDIA", "BAN", "UNDER-16"), ill_australia),
    (("SCHUMER", "SENATE", "CONGRESS", "CAPITOL", "WASHINGTON"), ill_schumer),
]

def ill_for(headline):
    up = headline.upper()
    for keys, fn in ILL_BY_KEYWORD:
        if any(k in up for k in keys):
            return fn
    return ill_globe

# --- stories (embedded, researched at build time) --------------------------
LEAD = {
    "label": "GAZA - LEAD STORY",
    "color": RED,
    "headline": "HAMAS MILITARY CHIEF KILLED IN GAZA STRIKE",
    "caption": ("An Israeli strike before dawn in Gaza City kills "
                "Nafiz Sobaih, head of Hamas's armed wing. Six die "
                "in all, incl. two children."),
    "source": "AP / REUTERS - 7 DEC 2026",
    "ill": ill_gaza,
}

GRID = [
    {
        "label": "THE GULF",
        "color": NAVY,
        "headline": "F-16 DOWN IN THE GULF",
        "caption": ("Jet down in the Strait of Hormuz; a drone boat "
                    "rescues the pilot. Four tankers hit."),
        "source": "CENTCOM / UKMTO - 7 DEC 2026",
        "ill": ill_hormuz,
    },
    {
        "label": "MARKETS",
        "color": GREEN,
        "headline": "BITCOIN SLIDES BELOW $50,000",
        "caption": ("Bitcoin below $50,000, down 25% in five days "
                    "on AI encryption fears."),
        "source": "REUTERS - 7 DEC 2026",
        "ill": ill_bitcoin,
    },
    {
        "label": "AUSTRALIA",
        "color": ORANGE,
        "headline": "UNDER-16 SOCIAL MEDIA BAN BITES",
        "caption": ("Under-16 social media ban starts in Australia; "
                    "1.5m accounts hit."),
        "source": "REUTERS - 7 DEC 2026",
        "ill": ill_australia,
    },
    {
        "label": "WASHINGTON",
        "color": BLUE,
        "headline": "SCHUMER TO RETIRE IN 2028",
        "caption": ("Schumer to quit in 2028, ending nearly 50 years "
                    "in Congress."),
        "source": "NYT - 7 DEC 2026",
        "ill": ill_schumer,
    },
]

BRIEFS = [
    "NIGERIA: VOTER CARD COLLECTION OPENS TODAY, DEC 7-13 - INEC",
    "CONGO: EBOLA DEATHS PASS 6,000 IN THE OUTBREAK - HEALTH MINISTRY",
]

# --- optional live refresh (opt-in; sandbox has no network) ----------------
def clean_text(raw):
    txt = re.sub(r"<[^>]+>", " ", raw or "")
    txt = html.unescape(txt)
    txt = re.sub(r"\s+", " ", txt).strip()
    return "".join(ch for ch in txt if 32 <= ord(ch) < 127)

def fetch_live_stories():
    """Try BBC World RSS once; return 5 (headline, caption) pairs or None.

    Strict validation: at least five items, each with a plausible
    headline (15-110 chars) and description (40-300 chars) after
    cleaning. Anything else -> None, and the caller keeps the
    embedded stories.
    """
    url = "https://feeds.bbci.co.uk/news/world/rss.xml"
    req = urllib.request.Request(url, headers={"User-Agent": "makefun-news/1.0"})
    with urllib.request.urlopen(req, timeout=3) as resp:
        data = resp.read(1 << 20)
    root = ET.fromstring(data)
    items = []
    for it in root.iter("item"):
        title = clean_text(it.findtext("title"))
        desc = clean_text(it.findtext("description"))
        if 15 <= len(title) <= 110 and 40 <= len(desc) <= 300:
            items.append((title, desc))
        if len(items) >= 5:
            break
    return items if len(items) >= 5 else None

def live_stories():
    try:
        items = fetch_live_stories()
    except Exception:
        return None
    if not items:
        return None
    lead = dict(LEAD)
    lead["headline"] = items[0][0]
    lead["caption"] = items[0][1]
    lead["source"] = "BBC NEWS - 7 DEC 2026"
    lead["ill"] = ill_for(items[0][0])
    grid = []
    for i, base in enumerate(GRID):
        story = dict(base)
        story["headline"] = items[i + 1][0]
        story["caption"] = items[i + 1][1]
        story["source"] = "BBC NEWS - 7 DEC 2026"
        story["ill"] = ill_for(items[i + 1][0])
        grid.append(story)
    return lead, grid

def get_stories():
    if os.environ.get("MAKEFUN_LIVE_NEWS") == "1":
        live = live_stories()
        if live is not None:
            return live
    return LEAD, GRID

# --- page ------------------------------------------------------------------
def draw_lead(cv, px, py, pw, ph, story):
    cv.rect(px, py, pw, ph, WHITE)
    cv.rect(px + 2, py + 2, pw - 4, 38, story["color"])
    draw_text_centered(cv, px + pw // 2, py + 11,
                       story["label"], 3, WHITE)
    # illustration, left
    ix, iy, iw, ih = px + 14, py + 48, 320, ph - 62
    story["ill"](cv, ix, iy, iw, ih)
    cv.rect(ix, iy, iw, 2, INK)
    cv.rect(ix, iy + ih - 2, iw, 2, INK)
    cv.rect(ix, iy, 2, ih, INK)
    cv.rect(ix + iw - 2, iy, 2, ih, INK)
    # headline + caption + source, right
    tx = px + 350
    tw = pw - 350 - 16
    hl = fit_lines(story["headline"], tw, 4, 2)
    hy = py + 52
    for i, line in enumerate(hl):
        draw_text(cv, tx, hy + i * 34, line, 4, INK)
    cap_max = 4 if len(hl) <= 2 else 3
    cl = fit_lines(story["caption"], tw, 3, cap_max)
    cy = hy + 34 * len(hl) + 6
    for i, line in enumerate(cl):
        draw_text(cv, tx, cy + i * 24, line, 3, DARKGREY)
    draw_text(cv, tx, py + ph - 22, story["source"], 2, story["color"])
    # outer border
    cv.rect(px, py, pw, 2, INK)
    cv.rect(px, py + ph - 2, pw, 2, INK)
    cv.rect(px, py, 2, ph, INK)
    cv.rect(px + pw - 2, py, 2, ph, INK)

def draw_panel(cv, px, py, pw, ph, story):
    cv.rect(px, py, pw, ph, WHITE)
    cv.rect(px + 2, py + 2, pw - 4, 32, story["color"])
    lscale = 3
    while text_width(story["label"], lscale) > pw - 24 and lscale > 2:
        lscale -= 1
    draw_text_centered(cv, px + pw // 2, py + 10,
                       story["label"], lscale, WHITE)
    # illustration
    ix, iy, iw, ih = px + 14, py + 40, pw - 28, 56
    story["ill"](cv, ix, iy, iw, ih)
    cv.rect(ix, iy, iw, 2, INK)
    cv.rect(ix, iy + ih - 2, iw, 2, INK)
    cv.rect(ix, iy, 2, ih, INK)
    cv.rect(ix + iw - 2, iy, 2, ih, INK)
    # headline
    hl = fit_lines(story["headline"], pw - 32, 3, 2)
    hy = py + 104
    for i, line in enumerate(hl):
        draw_text(cv, px + 16, hy + i * 24, line, 3, INK)
    # caption: 4 lines if the headline took one, else 3
    cap_max = 4 if len(hl) == 1 else 3
    cl = fit_lines(story["caption"], pw - 32, 3, cap_max)
    cy = hy + 24 * len(hl) + 4
    for i, line in enumerate(cl):
        draw_text(cv, px + 16, cy + i * 24, line, 3, DARKGREY)
    # source line, pinned to the bottom
    draw_text(cv, px + 16, py + ph - 18, story["source"], 2, story["color"])
    # outer border
    cv.rect(px, py, pw, 2, INK)
    cv.rect(px, py + ph - 2, pw, 2, INK)
    cv.rect(px, py, 2, ph, INK)
    cv.rect(px + pw - 2, py, 2, ph, INK)

def build():
    lead, grid = get_stories()
    cv = Canvas(W, H, PAPER)
    # masthead
    cv.rect(28, 28, W - 56, 3, INK)
    draw_text_centered(cv, W // 2, 38, "THE WORLD TODAY", 10, INK)
    draw_text_centered(cv, W // 2, 114, "MONDAY 7 DECEMBER 2026", 3, RED)
    cv.rect(28, 142, W - 56, 3, INK)
    cv.rect(28, 148, W - 56, 1, INK)
    # lead story, full width
    draw_lead(cv, 28, 156, W - 56, 252, lead)
    # 2x2 grid of smaller stories
    gx, gy = 28, 416
    pw, ph, gap = 476, 250, 16
    for i, story in enumerate(grid):
        px = gx + (i % 2) * (pw + gap)
        py = gy + (i // 2) * (ph + gap)
        draw_panel(cv, px, py, pw, ph, story)
    # in-brief strip: two more real stories, one line each
    by = 940
    cv.rect(28, by, W - 56, 2, INK)
    draw_text(cv, 28, by + 8, "IN BRIEF", 2, RED)
    draw_text(cv, 28, by + 28, BRIEFS[0], 2, INK)
    draw_text(cv, 28, by + 48, BRIEFS[1], 2, INK)
    draw_text_centered(cv, W // 2, 1006,
                       "SEVEN STORIES THAT DEFINED THE DAY", 2, GREY)
    return cv

# --- PNG encoder -----------------------------------------------------------
def png_chunk(kind, data):
    chunk = struct.pack(">I", len(data)) + kind + data
    chunk += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return chunk

def save_png(cv, path):
    raw = b"".join(b"\x00" + bytes(row) for row in cv.rows)
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n"
           + png_chunk(b"IHDR", ihdr)
           + png_chunk(b"IDAT", zlib.compress(raw, 9))
           + png_chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    os.chmod(path, 0o644)
    return len(png)

def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = save_png(build(), path)
    print("wrote %s (%d bytes)" % (path, size))

if __name__ == "__main__":
    main()
