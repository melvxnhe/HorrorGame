#!/usr/bin/env python3
"""signs.py - station sign textures for the train ride (Design/Train/CONTRACT.md, "Helper 3").

    python3 -I Tools/world/station/signs.py [--out Assets/Iwatsuki/Station/Signs]

Writes <id>.png for every sign and signs.json (array of {id, file, widthM, heightM, emissive, note?}).
Deterministic: fixed seeds, no timestamps; same Pillow + FreeType -> same bytes.

Look: generic Kanto commuter-line station signage (white or dark navy panels, yellow for exits and fare adjustment,
clean gothic type, smaller English subtitles). Station number badge = plain rounded square "TD / 06".
No railway logo, no company name, no ads, no business names (W§5a). Every text is real station wording; nothing
about people or events (game-design rule in Design/Train/TEAM.md).

Station names, numbers and km come from Assets/Game/Runtime/Rail/RailNames.cs (parsed, so the fare chart follows it);
the fare bands are RailNames.IcFare / TicketFare (DECISIONS R-3).

Font: BIZ UDPGothic Regular / Bold (Assets/Game/Fonts, SIL OFL 1.1, CREDITS.md).
Pixel density: 400 px per metre for most signs (320-430 for the small ones, 244 and 320 for the names over the entrances); sizes are multiples of 32 px.
Drawn at 4x and reduced with a Lanczos filter, so shapes have smooth edges.
"""
import argparse
import json
import math
import os
import re

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
FONT_DIR = os.path.join(ROOT, "Assets", "Game", "Fonts")
FONT_REG = os.path.join(FONT_DIR, "BIZUDPGothic-Regular.ttf")
FONT_BOLD = os.path.join(FONT_DIR, "BIZUDPGothic-Bold.ttf")
RAILNAMES = os.path.join(ROOT, "Assets", "Game", "Runtime", "Rail", "RailNames.cs")
DEFAULT_OUT = os.path.join(ROOT, "Assets", "Iwatsuki", "Station", "Signs")

SS = 4  # supersampling factor

# Palette (generic, not a company colour scheme)
WHITE = (250, 250, 248)
NAVY = (22, 38, 74)
NAVY_DARK = (14, 24, 48)
INK = (24, 24, 28)
GREY = (120, 124, 130)
LIGHT_GREY = (214, 218, 222)
YELLOW = (250, 204, 20)
LINE_BLUE = (0, 140, 205)      # station-number badge border (a plain blue, no logo)
TACTILE_YELLOW = (236, 190, 24)
RED = (200, 30, 30)
GREEN = (0, 128, 90)


# ---------------------------------------------------------------------------------------------- data
def load_line():
    """Stations of RailNames.Line, in line order (Omiya first)."""
    src = open(RAILNAMES, encoding="utf-8").read()
    consts = dict(re.findall(r'(\w+)\s*=\s*"([^"]+)"', src.split("public struct Station")[0]))
    pat = re.compile(r'new Station\(\s*("?[\w]+"?)\s*,\s*"([^"]+)"\s*,\s*"([^"]+)"\s*,\s*"([^"]+)"\s*,\s*"([^"]+)"\s*,'
                     r'\s*([\d.]+)f\s*,\s*(true|false)\s*\)')
    line = []
    for m in pat.finditer(src):
        sid = m.group(1)
        sid = sid.strip('"') if sid.startswith('"') else consts[sid]
        line.append(dict(id=sid, ja=m.group(2), kana=m.group(3), en=m.group(4), number=m.group(5),
                         km=float(m.group(6)), built=m.group(7) == "true"))
    assert len(line) >= 10, "could not parse RailNames.Line"
    return line


def ic_fare(km):  # RailNames.IcFare (R-3)
    if km <= 4.0:
        return 157
    if km <= 7.0:
        return 178
    if km <= 10.0:
        return 209
    return 241


def ticket_fare(ic):  # RailNames.TicketFare
    return {157: 160, 178: 180, 209: 210}.get(ic, 250)


def child_ticket(adult):  # Tobu: half the adult 10-yen fare, rounded up to 10 yen (research notes, tickets §1)
    return ((adult // 2 + 9) // 10) * 10


def child_ic(ic):  # Tobu example: adult IC 209 -> child IC 104 (half, 1-yen units, rounded down)
    return ic // 2


# ---------------------------------------------------------------------------------------------- drawing helpers
_font_cache = {}


def font(size_px, bold=False):
    key = (int(size_px * SS), bold)
    if key not in _font_cache:
        _font_cache[key] = ImageFont.truetype(FONT_BOLD if bold else FONT_REG, key[0])
    return _font_cache[key]


class Canvas:
    """Draws in final-pixel coordinates on a SS-times larger image."""

    def __init__(self, w, h, bg, mode="RGB"):
        self.w, self.h = w, h
        self.img = Image.new(mode, (w * SS, h * SS), bg)
        self.d = ImageDraw.Draw(self.img)

    def s(self, v):
        return int(round(v * SS))

    def rect(self, x0, y0, x1, y1, fill, radius=0, outline=None, width=0):
        box = [self.s(x0), self.s(y0), self.s(x1) - 1, self.s(y1) - 1]
        if radius > 0:
            self.d.rounded_rectangle(box, radius=self.s(radius), fill=fill, outline=outline, width=self.s(width))
        else:
            self.d.rectangle(box, fill=fill, outline=outline, width=self.s(width))

    def ellipse(self, x0, y0, x1, y1, fill, outline=None, width=0):
        self.d.ellipse([self.s(x0), self.s(y0), self.s(x1) - 1, self.s(y1) - 1], fill=fill, outline=outline,
                       width=self.s(width))

    def poly(self, pts, fill):
        self.d.polygon([(self.s(x), self.s(y)) for x, y in pts], fill=fill)

    def line(self, pts, fill, width):
        self.d.line([(self.s(x), self.s(y)) for x, y in pts], fill=fill, width=self.s(width), joint="curve")

    def text_size(self, txt, size, bold=False):
        l, t, r, b = self.d.textbbox((0, 0), txt, font=font(size, bold))
        return (r - l) / SS, (b - t) / SS

    def text(self, x, y, txt, size, fill, bold=False, anchor="mm", max_w=None):
        """Text anchored at (x, y); shrinks to max_w if given."""
        if max_w is not None:
            w, _ = self.text_size(txt, size, bold)
            if w > max_w:
                size = size * max_w / w
        self.d.text((self.s(x), self.s(y)), txt, font=font(size, bold), fill=fill, anchor=anchor)
        return size

    def save(self, path):
        out = self.img.resize((self.w, self.h), Image.LANCZOS)
        out.save(path, optimize=False)


def arrow(c, cx, cy, size, direction, fill):
    """Block arrow centred at (cx, cy); direction: up, down, left, right."""
    s = size / 2.0
    shaft = size * 0.18
    head = size * 0.5
    # arrow pointing up in a unit box, then rotated
    pts = [(0, -s), (s, -s + head), (shaft, -s + head), (shaft, s), (-shaft, s), (-shaft, -s + head), (-s, -s + head)]
    rot = {"up": lambda x, y: (x, y), "down": lambda x, y: (-x, -y), "left": lambda x, y: (y, -x),
           "right": lambda x, y: (-y, x)}[direction]
    c.poly([(cx + rot(x, y)[0], cy + rot(x, y)[1]) for x, y in pts], fill)


def number_badge(c, x, y, size, number, dark_bg=False):
    """Station number: rounded square, 'TD' over '06' (no logo)."""
    line_code, num = number.split("-")
    c.rect(x, y, x + size, y + size, fill=WHITE, radius=size * 0.18, outline=LINE_BLUE, width=size * 0.09)
    c.text(x + size / 2, y + size * 0.32, line_code, size * 0.26, LINE_BLUE, bold=True)
    c.text(x + size / 2, y + size * 0.66, num, size * 0.42, INK, bold=True)


def circled_number(c, cx, cy, r, txt, bg, fg):
    c.ellipse(cx - r, cy - r, cx + r, cy + r, fill=bg)
    c.text(cx, cy + r * 0.04, txt, r * 1.35, fg, bold=True)


# ---------------------------------------------------------------------------------------------- signs
PX_PER_M = 400.0
SIGNS = []  # (id, widthM, heightM, emissive, note)


def register(sid, w_px, h_px, emissive, note=None, px_per_m=PX_PER_M):
    SIGNS.append(dict(id=sid, file=sid + ".png", widthM=round(w_px / px_per_m, 3), heightM=round(h_px / px_per_m, 3),
                      emissive=emissive, note=note))


def sign_name_board(out, sid, st, left, right, note):
    """駅名標: white panel, kanji large, kana and romaji below, navy band with the neighbours and arrows."""
    W, H = 768, 256
    c = Canvas(W, H, WHITE)
    c.rect(0, 0, W, 8, NAVY)                                     # thin top edge
    number_badge(c, 28, 34, 92, st["number"])
    c.text(W / 2, 80, st["ja"], 94, INK, bold=True, max_w=W - 300)
    c.text(W / 2, 151, st["kana"], 27, INK)
    c.text(W / 2, 182, st["en"], 24, GREY, max_w=W - 300)
    band_y = 206
    c.rect(0, band_y, W, H, NAVY)
    bh = H - band_y
    if left:
        arrow(c, 30, band_y + bh / 2, 30, "left", WHITE)
        c.text(56, band_y + bh * 0.40, left["ja"], 22, WHITE, bold=True, anchor="lm")
        lw, _ = c.text_size(left["ja"], 22, True)
        c.text(56 + lw + 10, band_y + bh * 0.44, left["en"], 15, LIGHT_GREY, anchor="lm")
        c.text(56, band_y + bh * 0.82, left["number"], 11, LIGHT_GREY, anchor="lm")
    if right:
        arrow(c, W - 30, band_y + bh / 2, 30, "right", WHITE)
        rw, _ = c.text_size(right["ja"], 22, True)
        c.text(W - 56, band_y + bh * 0.40, right["ja"], 22, WHITE, bold=True, anchor="rm")
        c.text(W - 56 - rw - 10, band_y + bh * 0.44, right["en"], 15, LIGHT_GREY, anchor="rm")
        c.text(W - 56, band_y + bh * 0.82, right["number"], 11, LIGHT_GREY, anchor="rm")
    c.save(os.path.join(out, sid + ".png"))
    register(sid, W, H, True, note)


def sign_front(out, sid, st, note, width_m, weak=2, seed=5):
    """Lit station name over the entrance (FR 06-13; smaller and used since graphics round 3, critic 13): a box with an acrylic front, 1024 px on width_m.
    The picture is also the board's light (emission): three pairs of tubes end to end, one pair 15 % weaker and yellower, the front never below 0.72 of white
    (graphics round 7, C7D-3: with 0.50 and a pair at 0.68 the name sank into the board after dark); dust from the upper edge, rain lines beside the name, dead insects on the bottom of the box, moths, droppings on the frame."""
    W, H = 1024, 320
    c = Canvas(W, H, WHITE); band_y = 236; name = st["ja"] + "駅"; size, gap, rain = (184, 84, 146) if len(name) < 4 else (180, 30, 190)      # with 40 the 2nd and 3rd letter ran together from across the plaza (FR-743)
    x = (W - len(name) * size - (len(name) - 1) * gap) / 2 + size / 2
    for ch in name:
        c.text(x, band_y / 2 + 4, ch, size, INK, bold=True); x += size + gap
    c.rect(0, band_y, W, H, NAVY); c.text(W / 2, band_y + (H - band_y) / 2, st["en"] + " Station", 58, WHITE, bold=True, max_w=W - 160)
    a = np.asarray(c.img.resize((W, H), Image.LANCZOS), dtype=np.float32) / 255; r = np.random.RandomState(seed); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    def soft(n, sx, sy): return gaussian_filter(r.rand(H, W), (sy, sx), mode="reflect") * n
    # the tubes: two rows, three to a row; bright along the tube, dim between and at the sockets
    third = W / 3.0; u = (xx % third) / third; k = (xx // third).astype(int).clip(0, 2); along = np.clip(np.minimum(u, 1 - u) / 0.13, 0, 1) ** 0.8
    rows = np.exp(-((yy - 84) / 46) ** 2) + np.exp(-((yy - 236) / 46) ** 2); lit = 0.72 + 0.18 * np.clip(rows, 0, 1) * (0.35 + 0.65 * along)
    share = np.where(k == weak, 0.85, 1.0); share = gaussian_filter(share.astype(np.float32), (0, 26), mode="nearest"); warm = np.clip((1 - share) / 0.15, 0, 1)[..., None]
    a = a * (lit * share)[..., None] * (np.array([0.97, 1.0, 1.0]) * (1 - warm) + np.array([1.04, 0.98, 0.84]) * warm)
    # dust under the upper edge and in the corners, rain lines that start there
    edge = np.exp(-yy / 9.0) * 0.45 + np.exp(-np.minimum(xx, W - 1 - xx) / 16.0) * 0.22; dirt = edge * (0.7 + 0.6 * (soft(1, 30, 3) - 0.5) * 12)
    for _ in range(46):
        x0 = r.uniform(0, W); L = r.uniform(30, 250) * (1.25 if min(abs(x0 - 120), abs(x0 - W + 120)) < 40 else 0.8); w = r.uniform(1.2, 5.0); g = r.uniform(0.10, 0.34)
        wob = 1.5 * np.sin(yy[:, :1] / r.uniform(25, 60) + r.uniform(0, 6)); dirt += g * (0.25 if rain < x0 < W - rain - 4 else 1.0) * np.exp(-((xx - x0 - wob) / w) ** 2) * np.clip(1 - yy / L, 0, 1) ** 0.7      # they run past the letters
    # what lies on the bottom of the box and shows through: dust and insects; a few moths on the front, near the light
    dirt += np.exp(-(H - 1 - yy) / 7.0) * 0.5
    a *= (1 - np.clip(dirt, 0, 0.85)[..., None] * np.array([0.72, 0.80, 0.92]))
    img = Image.fromarray((np.clip(a, 0, 1) * 255).round().astype(np.uint8)).resize((W * 2, H * 2), Image.BICUBIC); d = ImageDraw.Draw(img)
    for _ in range(34):
        x0, y0, q = r.uniform(20, W - 20) * 2, H * 2 - abs(r.normal(0, 7)) * 2 - 3, r.uniform(1.5, 4.5); d.ellipse([x0 - q * 1.6, y0 - q, x0 + q * 1.6, y0 + q], fill=(30, 26, 22))
    for x0, y0, q, t in ((250, 40, 7, 0.4), (430, 214, 5, 2.0), (566, 26, 6, 1.1), (300, 70, 4, 2.7), (912, 190, 6, 0.9)):                    # moths: two wings, a body
        x0, y0 = (x0 + 37 * seed) % (W - 40) * 2 + 40, y0 * 2; cs, sn = math.cos(t), math.sin(t)
        for sgn in (-1, 1): d.polygon([(x0, y0)] + [(x0 + (cs * u0 - sn * v0 * sgn) * q, y0 + (sn * u0 + cs * v0 * sgn) * q) for u0, v0 in ((1.2, 0.9), (0.2, 1.9), (-1.2, 1.1), (-0.9, 0.2))], fill=(92, 82, 68))
        d.line([(x0 - cs * q, y0 - sn * q), (x0 + cs * q, y0 + sn * q)], fill=(40, 34, 28), width=4)
    for x0, L, w in ((716, 54, 5), (724, 30, 4), (128, 40, 4), (742, 18, 3)):                                                             # droppings from the upper edge
        x0 = (x0 + 61 * seed) % W; d.polygon([(x0 * 2 - w, 0), (x0 * 2 + w, 0), (x0 * 2 + w * 0.5, L * 1.3), (x0 * 2 + 1, L * 2), (x0 * 2 - w * 0.6, L * 1.2)], fill=(142, 142, 132))
    img.resize((W, H), Image.LANCZOS).save(os.path.join(out, sid + ".png"), optimize=False)
    register(sid, W, H, True, note, px_per_m=W / width_m)


def sign_hanging(out, sid, ja, en, bg, fg, sub, arrow_dir=None, W=640, H=160, badge=None, note=None, emissive=True):
    """Hanging direction sign: optional arrow on the left, Japanese large, English below."""
    c = Canvas(W, H, bg)
    x = 28
    if arrow_dir:
        arrow(c, x + H * 0.32, H / 2, H * 0.62, arrow_dir, fg)
        x += H * 0.72
    if badge:
        circled_number(c, x + H * 0.30, H / 2, H * 0.28, badge, fg, bg)
        x += H * 0.70
    avail = W - x - 24
    c.text(x, H * 0.40, ja, H * 0.42, fg, bold=True, anchor="lm", max_w=avail)
    c.text(x + 2, H * 0.80, en, H * 0.17, sub, anchor="lm", max_w=avail)
    c.save(os.path.join(out, sid + ".png"))
    register(sid, W, H, emissive, note)


def sign_track(out, sid, num, dest_ja, dest_en, note=None):
    """のりば sign: navy panel, white number square, '番線', destinations, 'for ...'."""
    W, H = 512, 160
    c = Canvas(W, H, NAVY)
    c.rect(18, 18, 18 + 124, H - 18, fill=WHITE, radius=12)
    c.text(18 + 62, H * 0.44, str(num), 92, NAVY, bold=True)
    c.text(18 + 62, H - 34, "番線", 22, NAVY, bold=True)
    x = 168
    c.text(x, H * 0.40, dest_ja + " 方面", 46, WHITE, bold=True, anchor="lm", max_w=W - x - 20)
    c.text(x + 2, H * 0.76, "Track %d  for %s" % (num, dest_en), 21, LIGHT_GREY, anchor="lm", max_w=W - x - 20)
    c.save(os.path.join(out, sid + ".png"))
    register(sid, W, H, True, note)


def sign_stairs_to_tracks(out):
    """Concourse sign over the platform stairs: both platforms, arrows left and right."""
    W, H = 1024, 160
    c = Canvas(W, H, NAVY)
    c.rect(W / 2 - 1.5, 16, W / 2 + 1.5, H - 16, LIGHT_GREY)
    half = W / 2
    # left half: track 1
    arrow(c, 44, H / 2, 58, "left", WHITE)
    c.rect(86, 26, 86 + 70, 26 + 70, fill=WHITE, radius=8)
    c.text(121, 61, "1", 56, NAVY, bold=True)
    c.text(121, 122, "のりば", 18, LIGHT_GREY)
    c.text(178, 58, "大宮 方面", 40, WHITE, bold=True, anchor="lm", max_w=half - 200)
    c.text(180, 108, "for Omiya", 20, LIGHT_GREY, anchor="lm", max_w=half - 200)
    # right half: tracks 2 and 3
    x0 = half + 22
    for k, num in enumerate(("2", "3")):
        bx = x0 + k * 78
        c.rect(bx, 26, bx + 70, 26 + 70, fill=WHITE, radius=8)
        c.text(bx + 35, 61, num, 56, NAVY, bold=True)
    c.text(x0 + 74, 122, "のりば", 18, LIGHT_GREY)
    tx = x0 + 170
    avail = W - tx - 84
    c.text(tx, 58, "春日部・柏 方面", 40, WHITE, bold=True, anchor="lm", max_w=avail)
    c.text(tx + 2, 108, "for Kasukabe, Kashiwa", 20, LIGHT_GREY, anchor="lm", max_w=avail)
    arrow(c, W - 44, H / 2, 58, "right", WHITE)
    c.save(os.path.join(out, "stairs_to_tracks.png"))
    register("stairs_to_tracks", W, H, True,
             "track 1 (Omiya) on the left, tracks 2-3 on the right; mirror the quad (or use the per-stair signs) if the "
             "built layout has them the other way round")


def sign_fare_chart(out, line, sid="fare_chart", here_id="iwatsuki"):
    """運賃表 from `here_id` (Iwatsuki: fare_chart; Higashi-Iwatsuki: h_fare_chart): line diagram with every RailNames station,
    adult ticket / IC fares, child fares (same fare bands, RailNames.IcFare / TicketFare)."""
    W, H = 1024, 512
    c = Canvas(W, H, WHITE)
    here = next(s for s in line if s["id"] == here_id)
    c.rect(0, 0, W, 70, NAVY)
    c.text(28, 35, "運賃表", 38, WHITE, bold=True, anchor="lm")
    c.text(170, 30, "Fare Chart", 20, LIGHT_GREY, anchor="lm")
    c.text(170, 52, "from " + here["en"], 16, LIGHT_GREY, anchor="lm")
    c.text(W - 28, 26, here["ja"] + "から 大人 きっぷ運賃 (円)", 20, WHITE, bold=True, anchor="rm")
    c.text(W - 28, 52, "Adult ticket fares from this station (yen)", 14, LIGHT_GREY, anchor="rm")

    n = len(line)
    margin = 64
    step = (W - 2 * margin) / (n - 1)
    ly = 250
    c.rect(margin - 20, ly - 7, W - margin + 20, ly + 7, LINE_BLUE)
    for i, st in enumerate(line):
        x = margin + i * step
        is_here = st["id"] == here["id"]
        km = abs(st["km"] - here["km"])
        # station name, vertical-ish: kanji above the line, number badge small
        if is_here:
            c.rect(x - 40, 84, x + 40, 214, fill=(255, 236, 160), radius=10)
            c.text(x, 104, "現在地", 16, RED, bold=True)
        c.text(x, 140 if not is_here else 140, st["ja"], 26 if len(st["ja"]) <= 3 else 21, INK, bold=True, max_w=step - 6)
        c.text(x, 172, st["en"], 12, GREY, max_w=step - 4)
        c.text(x, 196, st["number"], 12, LINE_BLUE, bold=True)
        r = 13 if is_here else 10
        c.ellipse(x - r, ly - r, x + r, ly + r, fill=RED if is_here else WHITE, outline=NAVY, width=3)
        if is_here:
            continue
        ic = ic_fare(km)
        tk = ticket_fare(ic)
        c.rect(x - step / 2 + 6, 282, x + step / 2 - 6, 396, fill=(244, 246, 248), radius=8, outline=LIGHT_GREY,
               width=1.5)
        c.text(x, 316, str(tk), 34, INK, bold=True)
        c.text(x, 352, "IC %d" % ic, 15, NAVY)
        c.text(x, 376, "小 %d / IC %d" % (child_ticket(tk), child_ic(ic)), 11, GREY, max_w=step - 16)
    # direction captions under the line ends
    c.text(margin - 10, 420, "← 大宮方面  for Omiya", 16, NAVY, anchor="lm")
    c.text(W - margin + 10, 420, "春日部・柏方面  for Kasukabe, Kashiwa →", 16, NAVY, anchor="rm")
    c.rect(0, H - 64, W, H, (236, 238, 240))
    c.text(28, H - 44, "きっぷは10円単位、IC運賃は1円単位です。  小 = 小児 (child)", 15, INK, anchor="lm")
    c.text(28, H - 20, "Ticket fares in 10-yen units, IC card fares in 1-yen units.", 13, GREY, anchor="lm")
    c.save(os.path.join(out, sid + ".png"))
    register(sid, W, H, True, "fares from " + here["en"] + ", RailNames.IcFare / TicketFare (R-3); child = Tobu half-fare rule",
             px_per_m=427.0)


def sign_car_stop(out, n):
    """乗車位置 floor mark: car number on a green square, white border (tileable decal)."""
    W = H = 128
    c = Canvas(W, H, (0, 0, 0, 0), mode="RGBA")
    c.rect(4, 4, W - 4, H - 4, fill=WHITE + (255,), radius=10)
    c.rect(10, 10, W - 10, H - 10, fill=GREEN + (255,), radius=7)
    c.text(W / 2, 50, str(n), 60, WHITE, bold=True)
    c.text(W / 2, 89, "号車", 16, WHITE, bold=True)
    c.text(W / 2, 106, "Car %d" % n, 10, WHITE)
    sid = "car_stop_%d" % n
    c.save(os.path.join(out, sid + ".png"))
    register(sid, W, H, False, "floor decal (RGBA); 乗車位置 car number, car 1 at the Omiya end", px_per_m=320.0)


def sign_tactile(out, sid, kind):
    """Yellow tactile paving tile, 300 mm, tileable: 'dots' = warning block (platform edge), 'lines' = guiding block."""
    W = H = 128
    c = Canvas(W, H, TACTILE_YELLOW)
    hi = (252, 214, 70)
    sh = (186, 146, 12)
    if kind == "dots":
        k = 5
        pitch = W / k
        r = pitch * 0.30
        for i in range(k):
            for j in range(k):
                cx, cy = (i + 0.5) * pitch, (j + 0.5) * pitch
                c.ellipse(cx - r + 1.2, cy - r + 1.2, cx + r + 1.2, cy + r + 1.2, fill=sh)
                c.ellipse(cx - r, cy - r, cx + r, cy + r, fill=hi)
    else:
        k = 4
        pitch = W / k
        for i in range(k):
            cx = (i + 0.5) * pitch
            c.rect(cx - 6 + 1.2, 8 + 1.2, cx + 6 + 1.2, H - 8 + 1.2, fill=sh, radius=6)
            c.rect(cx - 6, 8, cx + 6, H - 8, fill=hi, radius=6)
    c.save(os.path.join(out, sid + ".png"))
    register(sid, W, H, False, "tileable 300 mm tile; " + ("warning dots (platform edge)" if kind == "dots"
                                                           else "guiding lines (walking direction along v)"),
             px_per_m=427.0)


def pictogram(c, cx, cy, h, kind, fill):
    """Very simple pictograms for the priority-seat sticker."""
    hr = h * 0.11
    c.ellipse(cx - hr, cy - h / 2, cx + hr, cy - h / 2 + 2 * hr, fill=fill)
    top = cy - h / 2 + 2 * hr + h * 0.03
    if kind == "elderly":      # bent body, cane
        c.poly([(cx - h * 0.10, top), (cx + h * 0.12, top + h * 0.04), (cx + h * 0.06, cy + h * 0.15),
                (cx - h * 0.12, cy + h * 0.15)], fill)
        c.rect(cx - h * 0.10, cy + h * 0.12, cx - h * 0.03, cy + h / 2, fill)
        c.rect(cx + h * 0.0, cy + h * 0.12, cx + h * 0.07, cy + h / 2, fill)
        c.line([(cx + h * 0.12, top + h * 0.12), (cx + h * 0.24, cy + h / 2)], fill, h * 0.04)
    elif kind == "pregnant":
        c.rect(cx - h * 0.10, top, cx + h * 0.08, cy + h * 0.15, fill, radius=h * 0.04)
        c.ellipse(cx - h * 0.02, top + h * 0.10, cx + h * 0.20, cy + h * 0.14, fill)
        c.rect(cx - h * 0.09, cy + h * 0.12, cx - h * 0.02, cy + h / 2, fill)
        c.rect(cx + h * 0.0, cy + h * 0.12, cx + h * 0.07, cy + h / 2, fill)
    elif kind == "injured":    # crutch
        c.rect(cx - h * 0.09, top, cx + h * 0.09, cy + h * 0.15, fill, radius=h * 0.04)
        c.rect(cx - h * 0.08, cy + h * 0.12, cx - h * 0.01, cy + h / 2, fill)
        c.line([(cx + h * 0.16, top + h * 0.04), (cx + h * 0.16, cy + h / 2)], fill, h * 0.05)
        c.rect(cx + h * 0.10, top + h * 0.02, cx + h * 0.22, top + h * 0.07, fill)
    else:                      # with a small child
        c.rect(cx - h * 0.14, top, cx + h * 0.04, cy + h * 0.15, fill, radius=h * 0.04)
        c.rect(cx - h * 0.13, cy + h * 0.12, cx - h * 0.06, cy + h / 2, fill)
        c.rect(cx - h * 0.04, cy + h * 0.12, cx + h * 0.03, cy + h / 2, fill)
        r2 = h * 0.07
        c.ellipse(cx + h * 0.10, cy - r2 * 0.5, cx + h * 0.10 + 2 * r2, cy + r2 * 1.5, fill)
        c.rect(cx + h * 0.10, cy + r2 * 1.6, cx + h * 0.10 + 2 * r2, cy + h / 2, fill, radius=h * 0.03)


def sign_priority_seat(out):
    W, H = 256, 128
    c = Canvas(W, H, WHITE)
    band = (214, 96, 24)
    c.rect(0, 0, W, 36, band)
    c.text(W / 2, 19, "優先席", 26, WHITE, bold=True)
    c.text(W / 2, 47, "Priority Seat", 13, INK)
    for i, kind in enumerate(["elderly", "injured", "pregnant", "child"]):
        pictogram(c, 36 + i * 62, 92, 58, kind, NAVY)
    c.save(os.path.join(out, "priority_seat.png"))
    register("priority_seat", W, H, False, "window / wall sticker by the priority seats", px_per_m=533.0)


def sign_no_rush(out):
    W, H = 512, 192
    c = Canvas(W, H, WHITE)
    c.rect(0, 0, W, H, WHITE, outline=RED, width=6)
    c.ellipse(22, 40, 22 + 112, 40 + 112, fill=WHITE, outline=RED, width=10)
    # running figure in the circle, struck through
    cx, cy = 78, 96
    c.ellipse(cx + 4, cy - 40, cx + 22, cy - 22, fill=INK)
    c.line([(cx + 10, cy - 18), (cx - 4, cy + 12)], INK, 9)
    c.line([(cx - 4, cy + 12), (cx + 16, cy + 26), (cx + 10, cy + 44)], INK, 8)
    c.line([(cx - 4, cy + 12), (cx - 20, cy + 30), (cx - 34, cy + 30)], INK, 8)
    c.line([(cx + 8, cy - 12), (cx + 28, cy - 2)], INK, 7)
    c.line([(cx + 6, cy - 12), (cx - 16, cy - 4)], INK, 7)
    c.line([(cx - 36, cy - 38), (cx + 36, cy + 38)], RED, 10)
    x = 156
    c.text(x, 64, "かけこみ乗車は", 34, INK, bold=True, anchor="lm", max_w=W - x - 18)
    c.text(x, 108, "おやめください", 34, RED, bold=True, anchor="lm", max_w=W - x - 18)
    c.text(x + 2, 152, "Please do not rush onto the train.", 16, GREY, anchor="lm", max_w=W - x - 18)
    c.save(os.path.join(out, "no_rush.png"))
    register("no_rush", W, H, False, "platform / door poster")


def sign_bus_stop(out, n):
    """Round bus-stop flag with only the stand number (no operator name)."""
    W = H = 192
    c = Canvas(W, H, (0, 0, 0, 0), mode="RGBA")
    c.ellipse(4, 4, W - 4, H - 4, fill=WHITE + (255,), outline=NAVY + (255,), width=8)
    c.text(W / 2, 76, str(n), 84, NAVY, bold=True)
    c.text(W / 2, 128, "のりば", 22, INK, bold=True)
    c.text(W / 2, 153, "Bus Stop %d" % n, 13, GREY)
    sid = "bus_stop_%d" % n
    c.save(os.path.join(out, sid + ".png"))
    register(sid, W, H, False, "round pole flag (RGBA, transparent corners); stand number only")


def sign_taxi(out):
    W, H = 384, 128
    c = Canvas(W, H, NAVY)
    c.rect(14, 14, 14 + 100, H - 14, fill=YELLOW, radius=10)
    # simple car pictogram
    c.rect(26, 58, 102, 86, INK, radius=6)
    c.poly([(40, 58), (50, 40), (80, 40), (90, 58)], INK)
    c.rect(56, 32, 74, 40, INK)
    c.ellipse(34, 78, 52, 96, fill=INK)
    c.ellipse(76, 78, 94, 96, fill=INK)
    c.text(132, 54, "タクシーのりば", 34, WHITE, bold=True, anchor="lm", max_w=W - 146)
    c.text(134, 94, "Taxi", 20, LIGHT_GREY, anchor="lm")
    c.save(os.path.join(out, "taxi.png"))
    register("taxi", W, H, False, "taxi rank sign on the shelter / pole")


def sign_koban_lamp(out):
    """The round red lamp over a police-box door; no text, no name."""
    W = H = 128
    c = Canvas(W, H, (0, 0, 0, 0), mode="RGBA")
    for i in range(14, 0, -1):     # soft glow towards the rim
        t = i / 14.0
        r = 8 + 52 * t
        col = (int(150 + 100 * (1 - t)), int(10 + 70 * (1 - t) ** 2), int(10 + 40 * (1 - t) ** 2), 255)
        c.ellipse(64 - r, 64 - r, 64 + r, 64 + r, fill=col)
    c.save(os.path.join(out, "koban_lamp.png"))
    register("koban_lamp", W, H, True, "emissive red lamp face (RGBA disc), no text", px_per_m=427.0)


def sign_intercom(out):
    W, H = 256, 96
    c = Canvas(W, H, NAVY)
    c.ellipse(14, 18, 74, 78, fill=YELLOW)
    c.ellipse(34, 38, 54, 58, fill=NAVY)
    c.text(88, 40, "インターホン", 26, WHITE, bold=True, anchor="lm", max_w=W - 98)
    c.text(90, 72, "Intercom", 14, LIGHT_GREY, anchor="lm")
    c.save(os.path.join(out, "intercom.png"))
    register("intercom", W, H, False, "small plate by the staff window bell button / machines")


def build(out):
    os.makedirs(out, exist_ok=True)
    line = load_line()
    by = {s["id"]: s for s in line}
    idx = {s["id"]: i for i, s in enumerate(line)}

    def nb(sid, d):
        return line[idx[sid] + d]

    iw, hg = by["iwatsuki"], by["higashi_iwatsuki"]
    note_lr = "Omiya-side neighbour on the %s; use the %s variant when the Omiya direction is to the viewer's %s"
    sign_name_board(out, "name_iwatsuki", iw, nb("iwatsuki", -1), nb("iwatsuki", +1),
                    note_lr % ("left", "_r", "right"))
    sign_name_board(out, "name_iwatsuki_r", iw, nb("iwatsuki", +1), nb("iwatsuki", -1),
                    note_lr % ("right", "plain", "left"))
    sign_name_board(out, "name_higashi", hg, nb("higashi_iwatsuki", -1), nb("higashi_iwatsuki", +1),
                    note_lr % ("left", "_r", "right"))
    sign_name_board(out, "name_higashi_r", hg, nb("higashi_iwatsuki", +1), nb("higashi_iwatsuki", -1),
                    note_lr % ("right", "plain", "left"))

    sign_front(out, "front_iwatsuki", iw, "lit name over the East entrance, towards the forecourt (4.2 m wide)", 4.2, weak=2, seed=5)
    sign_front(out, "front_higashi", hg, "lit name over the North and South entrances of Higashi-Iwatsuki (3.2 m wide)", 3.2, weak=0, seed=9)

    sign_hanging(out, "exit_east", "東口", "East Exit", YELLOW, INK, (70, 60, 20), arrow_dir="up")
    sign_hanging(out, "exit_west", "西口", "West Exit", YELLOW, INK, (70, 60, 20), arrow_dir="up")
    sign_hanging(out, "exit_north", "北口", "North Exit", YELLOW, INK, (70, 60, 20), arrow_dir="up",
                 note="Higashi-Iwatsuki North exit (research higashi_iwatsuki.md §2)")
    sign_hanging(out, "exit_south", "南口", "South Exit", YELLOW, INK, (70, 60, 20), arrow_dir="up",
                 note="Higashi-Iwatsuki South exit (research higashi_iwatsuki.md §2)")
    sign_hanging(out, "platform_exit", "出口・改札口", "Exit / Ticket Gates", YELLOW, INK, (70, 60, 20),
                 arrow_dir="up", note="platform hanging sign towards the stairs up to the concourse")
    sign_hanging(out, "gates", "改札口", "Ticket Gates", NAVY, WHITE, LIGHT_GREY, W=512, H=128)
    sign_hanging(out, "ticket_machine", "きっぷ・チャージ", "Tickets / IC Card Charge", NAVY, WHITE, LIGHT_GREY,
                 W=512, H=128, note="label above the ticket machines")
    sign_hanging(out, "fare_adjust", "のりこし精算機", "Fare Adjustment", YELLOW, INK, (70, 60, 20), W=512, H=128,
                 note="label above the fare adjustment machine")
    sign_hanging(out, "staff", "有人改札", "Staffed Gate", NAVY, WHITE, LIGHT_GREY, W=384, H=128,
                 note="over the staff window lane")

    sign_track(out, "track_1", 1, "大宮", "Omiya")
    sign_track(out, "track_2", 2, "春日部・柏", "Kasukabe, Kashiwa")
    sign_track(out, "track_3", 3, "春日部・柏", "Kasukabe, Kashiwa")
    # Higashi-Iwatsuki: track 1 = 上り to Omiya (south), track 2 = 下り to Kasukabe / Kashiwa (north); research
    # higashi_iwatsuki.md §1 (Wikipedia table, Tobu station map, OSM)
    hnote = "Higashi-Iwatsuki (research higashi_iwatsuki.md §1): track 1 = Omiya, track 2 = Kasukabe / Kashiwa"
    sign_track(out, "h_track_1", 1, "岩槻・大宮", "Iwatsuki, Omiya", note=hnote)
    sign_track(out, "h_track_2", 2, "春日部・柏", "Kasukabe, Kashiwa", note=hnote)

    sign_stairs_to_tracks(out)
    sign_hanging(out, "stairs_track_1", "1番線 大宮方面", "Track 1  for Omiya", NAVY, WHITE, LIGHT_GREY,
                 arrow_dir="down", note="over the stairs down to platform 1")
    sign_hanging(out, "stairs_track_23", "2・3番線 春日部・柏方面", "Tracks 2・3  for Kasukabe, Kashiwa", NAVY, WHITE,
                 LIGHT_GREY, arrow_dir="down", note="over the stairs down to the island platform")

    sign_fare_chart(out, line)
    sign_fare_chart(out, line, "h_fare_chart", "higashi_iwatsuki")
    for n in range(1, 7):
        sign_car_stop(out, n)
    sign_tactile(out, "tactile", "dots")
    sign_tactile(out, "tactile_line", "lines")
    sign_priority_seat(out)
    sign_no_rush(out)
    for n in range(1, 4):
        sign_bus_stop(out, n)
    sign_taxi(out)
    sign_koban_lamp(out)
    sign_intercom(out)

    entries = []
    for s in SIGNS:
        e = {k: s[k] for k in ("id", "file", "widthM", "heightM", "emissive")}
        if s.get("note"):
            e["note"] = s["note"]
        entries.append(e)
    with open(os.path.join(out, "signs.json"), "w", encoding="utf-8") as f:
        json.dump(entries, f, ensure_ascii=False, indent=1)
        f.write("\n")
    return entries


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default=DEFAULT_OUT)
    a = ap.parse_args()
    entries = build(a.out)
    for e in entries:
        print("%-18s %5.2f x %4.2f m  emissive=%s" % (e["id"], e["widthM"], e["heightM"], e["emissive"]))
    print("%d signs -> %s" % (len(entries), a.out))


if __name__ == "__main__":
    main()
