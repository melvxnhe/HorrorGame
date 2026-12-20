"""bus_textures.py - textures of the Iwatsuki community bus (bus artist; Design/Transit/BUILD_PROMPT.md 11 B2, 12 B3).

Writes Assets/Iwatsuki/Art/Textures/Transit_Bus<Name>/Transit_Bus<Name>_Color.png, 1024 x 1024:
  BusDest      LED atlas, 8 rows of 1024 x 128 px (8:1, every sign quad is 8:1), amber dots on black; the same file is the emission
               texture. Rows 0-2 = destination signs (front / side / rear), rows 3-7 = the interior next-stop display:
                 0 府内一丁目 (dir 0)   1 慈恩寺観音 (dir 1)   2 回送 (out of service)      each with the small line 岩槻区コミュニティバス
                 3 つぎは 岩槻人形博物館   4 つぎは 本町三丁目   5 つぎは 岩槻区役所入口   6 つぎは 岩槻駅   7 とまります (red)
               Cells -> Assets/Iwatsuki/Art/Textures/Transit_BusDest/bus_atlas.json (UV rects, v up, row pitch 0.125).
  BusLivery    painted / stuck side lettering, RGBA cut-out: 岩槻区コミュニティバス, さいたま市, ノンステップバス with a wheelchair
               pictogram, 出口, 入口 (white door stickers)
  BusInterior  interior stickers and faces: IC reader face, fare-box front, 優先席 window sticker, つぎ とまります label
  BusMoquette  seat moquette (greyscale weave, tinted per material: standard and priority seats)
Own work: Pillow drawing + numpy, fixed seeds, deterministic. Font Noto Sans CJK JP (SIL OFL 1.1, already in CREDITS.md).
Public names only (stop names, 岩槻区, さいたま市); invented colours (teal and orange of transit_common.py); no operator name or logo.

Run:  /home/user/bpyvenv/bin/python Tools/world/transit/bus_textures.py      (bus_build.py runs it first)
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "textures"))
import transit_common as TC  # noqa: E402
from streets_textures import N, font, text_fit  # noqa: E402

TEAL = TC.COLOUR_RING
ORANGE = TC.COLOUR_ACCENT
WRITTEN = []
ROWS = 8
ROW_H = N // ROWS                       # 128 px
PITCH = 3                               # LED dot pitch in px: 341 x 42 dots per row
AMBER = (255, 158, 28)
RED = (255, 58, 30)

DEST_ROWS = [
    ("dest_0", "府内一丁目", "dest", AMBER),
    ("dest_1", "慈恩寺観音", "dest", AMBER),
    ("out_of_service", "回送", "dest", AMBER),
    ("next_museum", "岩槻人形博物館", "next", AMBER),
    ("next_honcho3", "本町三丁目", "next", AMBER),
    ("next_wards", "岩槻区役所入口", "next", AMBER),
    ("next_station", "岩槻駅", "next", AMBER),
    ("stopping", "とまります", "stop", RED),
]

# livery atlas cells (u0, v0, u1, v1), v up
LIVERY = {
    "side_main": (0.0, 0.875, 1.0, 1.0),        # 岩槻区コミュニティバス, 8:1
    "city": (0.0, 0.75, 0.5, 0.875),            # さいたま市, 4:1
    "nonstep": (0.5, 0.75, 1.0, 0.875),         # wheelchair pictogram + ノンステップバス, 4:1
    "exit": (0.0, 0.625, 0.25, 0.75),           # 出口, 2:1, white
    "entry": (0.25, 0.625, 0.5, 0.75),          # 入口, 2:1, white
}
INTERIOR = {
    "ic_face": (0.0, 0.75, 0.25, 1.0),
    "farebox_front": (0.25, 0.75, 0.5, 1.0),
    "priority": (0.5, 0.75, 0.75, 1.0),
    "button_label": (0.75, 0.75, 1.0, 1.0),
    "dash_panel": (0.0, 0.5, 0.5, 0.75),        # driver's instrument panel (dials, own drawing)
}


def tex_dir(name):
    d = os.path.join(TC.TEX_DIR, "Transit_" + name)
    os.makedirs(d, exist_ok=True)
    return d


def save(name, img, kind="Color"):
    p = os.path.join(tex_dir(name), "Transit_%s_%s.png" % (name, kind))
    img.save(p, optimize=True)
    WRITTEN.append(os.path.relpath(p, TC.REPO))
    return p


def px(cell):
    """UV cell (v up) -> pixel box (x0, y0, x1, y1) in a 1024 image (y down)."""
    u0, v0, u1, v1 = cell
    return int(u0 * N), int((1 - v1) * N), int(u1 * N), int((1 - v0) * N)


# ------------------------------------------------------------------------------------------------ LED destination atlas
def led_row(img, row, text, kind, colour):
    """One 1024 x 128 row: the text is drawn white on black at full resolution, box-averaged into the dot grid, thresholded, and every
    lit dot drawn as a round amber LED (unlit dots stay faintly visible, like a real matrix sign by day)."""
    y0 = row * ROW_H
    mask = Image.new("L", (N, ROW_H), 0)
    d = ImageDraw.Draw(mask)
    if kind == "dest":
        # small two-line block on the left (16 dots per line), destination big on the right (34 dots)
        text_fit(d, (12, 10, 300, 62), "岩槻区", 255, 46)
        text_fit(d, (12, 66, 300, 118), "コミュニティバス", 255, 46)
        if len(text) <= 2:
            text_fit(d, (330, 8, 1010, 120), "  ".join(text), 255, 104)
        else:
            text_fit(d, (320, 8, 900, 120), text, 255, 104)
            text_fit(d, (910, 50, 1010, 118), "行", 255, 60)
    elif kind == "next":
        text_fit(d, (10, 30, 230, 100), "つぎは", 255, 60)
        text_fit(d, (240, 8, 1014, 120), text, 255, 104)
    else:
        text_fit(d, (60, 8, 964, 120), text, 255, 108)
    a = np.asarray(mask).astype(np.float64) / 255.0
    nx, ny = N // PITCH, ROW_H // PITCH
    cov = a[:ny * PITCH, :nx * PITCH].reshape(ny, PITCH, nx, PITCH).mean(axis=(1, 3))
    dots = Image.new("RGB", (N, ROW_H), (6, 6, 7))
    dd = ImageDraw.Draw(dots)
    off = (ROW_H - ny * PITCH) / 2
    for j in range(ny):
        for i in range(nx):
            cx, cy = i * PITCH + PITCH / 2, off + j * PITCH + PITCH / 2
            if cov[j, i] > 0.36:
                dd.ellipse((cx - 1.25, cy - 1.25, cx + 1.25, cy + 1.25), fill=colour)
            else:
                dd.ellipse((cx - 1.0, cy - 1.0, cx + 1.0, cy + 1.0), fill=(22, 17, 12))
    glow = dots.filter(ImageFilter.GaussianBlur(1.6))
    out = Image.blend(dots, glow, 0.35)
    out = Image.eval(out, lambda v: min(255, int(v * 1.12)))
    img.paste(out, (0, y0))


def dest_atlas():
    img = Image.new("RGB", (N, N), (6, 6, 7))
    cells = {}
    for r, (key, text, kind, col) in enumerate(DEST_ROWS):
        led_row(img, r, text, kind, col)
        cells[key] = {"row": r, "text": ("つぎは " + text) if kind == "next" else text,
                      "uv": [0.0, round(1.0 - (r + 1) / ROWS, 6), 1.0, round(1.0 - r / ROWS, 6)]}
    # thin dark separators between rows so bilinear filtering never bleeds a neighbour row into a quad
    d = ImageDraw.Draw(img)
    for r in range(1, ROWS):
        d.line((0, r * ROW_H, N, r * ROW_H), fill=(6, 6, 7), width=2)
    save("BusDest", img)
    atlas = {
        "note": "Generated by Tools/world/transit/bus_textures.py. LED atlas of the community bus: 8 rows of 1024 x 128 px (8:1). UV rects "
                "[u0, v0, u1, v1] with v up. Sign quads are authored on one row (bus_build.py, Bus.json signs.objects[].authoredRow); to show "
                "row r set the renderer's _MainTex_ST offset to (0, (authoredRow - r) * rowPitchV). The same texture is the emission map.",
        "texture": "Assets/Iwatsuki/Art/Textures/Transit_BusDest/Transit_BusDest_Color.png",
        "size": [N, N], "rows": ROWS, "rowPitchV": 1.0 / ROWS, "aspect": 8.0,
        "destination": {"dir0": "dest_0", "dir1": "dest_1", "outOfService": "out_of_service"},
        "nextStop": {"museum": "next_museum", "honcho3": "next_honcho3", "wards": "next_wards", "station": "next_station",
                     "stopping": "stopping"},
        "cells": cells,
    }
    with open(os.path.join(tex_dir("BusDest"), "bus_atlas.json"), "w", encoding="utf-8") as f:
        json.dump(atlas, f, indent=1, ensure_ascii=False)
        f.write("\n")
    WRITTEN.append("Assets/Iwatsuki/Art/Textures/Transit_BusDest/bus_atlas.json")
    return atlas


# ------------------------------------------------------------------------------------------------ livery lettering (RGBA cut-out)
def wheelchair(d, cx, cy, s, col):
    """Simple own wheelchair pictogram: head, seated body, wheel ring (generic shape, drawn here)."""
    d.ellipse((cx - 0.10 * s, cy - 0.48 * s, cx + 0.06 * s, cy - 0.32 * s), fill=col)
    d.line((cx - 0.04 * s, cy - 0.28 * s, cx - 0.04 * s, cy + 0.02 * s), fill=col, width=int(0.09 * s))
    d.line((cx - 0.04 * s, cy + 0.02 * s, cx + 0.22 * s, cy + 0.02 * s), fill=col, width=int(0.08 * s))
    d.line((cx + 0.22 * s, cy + 0.02 * s, cx + 0.32 * s, cy + 0.30 * s), fill=col, width=int(0.08 * s))
    d.line((cx - 0.04 * s, cy - 0.16 * s, cx + 0.16 * s, cy - 0.16 * s), fill=col, width=int(0.07 * s))
    d.arc((cx - 0.34 * s, cy - 0.12 * s, cx + 0.18 * s, cy + 0.40 * s), 100, 420, fill=col, width=int(0.07 * s))


def livery():
    img = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = px(LIVERY["side_main"])
    text_fit(d, (x0 + 16, y0 + 10, x1 - 16, y1 - 10), "岩槻区コミュニティバス", TEAL + (255,), 104)
    x0, y0, x1, y1 = px(LIVERY["city"])
    text_fit(d, (x0 + 20, y0 + 14, x1 - 20, y1 - 14), "さいたま市", TEAL + (255,), 96)
    x0, y0, x1, y1 = px(LIVERY["nonstep"])
    d.rounded_rectangle((x0 + 8, y0 + 10, x0 + 116, y1 - 10), radius=10, fill=(24, 74, 150, 255))
    wheelchair(d, x0 + 62, y0 + 66, 96, (255, 255, 255, 255))
    d.rounded_rectangle((x0 + 124, y0 + 10, x1 - 8, y1 - 10), radius=10, fill=(255, 255, 255, 255))
    text_fit(d, (x0 + 134, y0 + 18, x1 - 18, y1 - 18), "ノンステップバス", (24, 74, 150, 255), 64)
    for key, word in (("exit", "出口"), ("entry", "入口")):
        x0, y0, x1, y1 = px(LIVERY[key])
        text_fit(d, (x0 + 10, y0 + 8, x1 - 10, y1 - 8), word, (250, 250, 248, 255), 100)
    # bleed the colour into the transparent texels so mip-mapped edges stay teal / white instead of fading to black
    rgb = img.convert("RGB")
    a = img.split()[3]
    grown = rgb.filter(ImageFilter.MaxFilter(5))
    base = Image.composite(rgb, grown, a.point(lambda v: 255 if v > 8 else 0))
    out = base.convert("RGBA")
    out.putalpha(a)
    save("BusLivery", out)


# ------------------------------------------------------------------------------------------------ interior stickers
def figure(d, cx, cy, s, col, kind):
    """Tiny own pictograms for the priority sticker: elderly with cane, pregnant, injured (crutch), parent with child."""
    d.ellipse((cx - 0.09 * s, cy - 0.50 * s, cx + 0.09 * s, cy - 0.32 * s), fill=col)
    w = int(0.10 * s)
    if kind == "elder":
        d.line((cx, cy - 0.30 * s, cx + 0.05 * s, cy + 0.05 * s), fill=col, width=w)
        d.line((cx + 0.05 * s, cy + 0.05 * s, cx - 0.06 * s, cy + 0.45 * s), fill=col, width=w)
        d.line((cx + 0.05 * s, cy + 0.05 * s, cx + 0.12 * s, cy + 0.45 * s), fill=col, width=w)
        d.line((cx + 0.04 * s, cy - 0.15 * s, cx + 0.22 * s, cy + 0.02 * s), fill=col, width=int(0.06 * s))
        d.line((cx + 0.22 * s, cy + 0.02 * s, cx + 0.24 * s, cy + 0.45 * s), fill=col, width=int(0.04 * s))
    elif kind == "pregnant":
        d.line((cx, cy - 0.30 * s, cx, cy + 0.10 * s), fill=col, width=w)
        d.ellipse((cx - 0.02 * s, cy - 0.16 * s, cx + 0.16 * s, cy + 0.08 * s), fill=col)
        d.line((cx, cy + 0.10 * s, cx - 0.06 * s, cy + 0.45 * s), fill=col, width=w)
        d.line((cx, cy + 0.10 * s, cx + 0.06 * s, cy + 0.45 * s), fill=col, width=w)
    elif kind == "injured":
        d.line((cx, cy - 0.30 * s, cx, cy + 0.08 * s), fill=col, width=w)
        d.line((cx, cy + 0.08 * s, cx - 0.04 * s, cy + 0.45 * s), fill=col, width=w)
        d.line((cx, cy + 0.08 * s, cx + 0.14 * s, cy + 0.26 * s), fill=col, width=w)
        d.line((cx - 0.16 * s, cy - 0.20 * s, cx - 0.18 * s, cy + 0.45 * s), fill=col, width=int(0.04 * s))
        d.line((cx - 0.18 * s, cy - 0.20 * s, cx - 0.05 * s, cy - 0.20 * s), fill=col, width=int(0.04 * s))
    else:
        d.line((cx, cy - 0.30 * s, cx, cy + 0.10 * s), fill=col, width=w)
        d.line((cx, cy + 0.10 * s, cx - 0.06 * s, cy + 0.45 * s), fill=col, width=w)
        d.line((cx, cy + 0.10 * s, cx + 0.06 * s, cy + 0.45 * s), fill=col, width=w)
        d.ellipse((cx + 0.14 * s, cy - 0.05 * s, cx + 0.26 * s, cy + 0.07 * s), fill=col)
        d.line((cx + 0.20 * s, cy + 0.07 * s, cx + 0.20 * s, cy + 0.38 * s), fill=col, width=int(0.07 * s))
        d.line((cx + 0.02 * s, cy - 0.12 * s, cx + 0.18 * s, cy + 0.10 * s), fill=col, width=int(0.05 * s))


def interior():
    img = Image.new("RGB", (N, N), (120, 122, 124))
    d = ImageDraw.Draw(img)
    # IC reader face: dark blue-grey, white wave arcs and "IC"
    x0, y0, x1, y1 = px(INTERIOR["ic_face"])
    d.rectangle((x0, y0, x1, y1), fill=(34, 40, 52))
    d.rounded_rectangle((x0 + 14, y0 + 14, x1 - 14, y1 - 14), radius=18, fill=(46, 92, 150))
    for k in range(3):
        r = 30 + k * 22
        d.arc((x0 + 150 - r, y0 + 96 - r, x0 + 150 + r, y0 + 96 + r), 300, 60, fill=(255, 255, 255), width=8)
    text_fit(d, (x0 + 24, y0 + 54, x0 + 132, y0 + 140), "IC", (255, 255, 255), 80)
    text_fit(d, (x0 + 24, y0 + 168, x1 - 24, y1 - 26), "タッチしてください", (255, 255, 255), 26, bold=False)
    # fare box front: grey steel, slot, small LCD with the fare, change button
    x0, y0, x1, y1 = px(INTERIOR["farebox_front"])
    d.rectangle((x0, y0, x1, y1), fill=(92, 98, 104))
    d.rectangle((x0 + 20, y0 + 18, x1 - 20, y0 + 86), fill=(14, 22, 18))
    text_fit(d, (x0 + 28, y0 + 22, x1 - 28, y0 + 82), "運賃 180円", (120, 230, 150), 44)
    d.rounded_rectangle((x0 + 30, y0 + 110, x1 - 30, y0 + 140), radius=8, fill=(20, 20, 22))
    text_fit(d, (x0 + 20, y0 + 146, x0 + 128, y0 + 186), "運賃", (240, 240, 236), 30)
    d.rounded_rectangle((x0 + 140, y0 + 150, x1 - 24, y0 + 236), radius=10, fill=(214, 120, 30))
    text_fit(d, (x0 + 146, y0 + 168, x1 - 30, y0 + 220), "両替", (255, 255, 255), 38)
    # priority sticker: orange band, 優先席, four pictograms
    x0, y0, x1, y1 = px(INTERIOR["priority"])
    d.rectangle((x0, y0, x1, y1), fill=(246, 244, 238))
    d.rectangle((x0, y0, x1, y0 + 82), fill=(226, 118, 30))
    text_fit(d, (x0 + 10, y0 + 6, x1 - 10, y0 + 78), "優先席", (255, 255, 255), 64)
    for i, k in enumerate(("elder", "pregnant", "injured", "child")):
        figure(d, x0 + 34 + i * 62, y0 + 168, 110, (60, 62, 66), k)
    # button label: "つぎ とまります" plate
    x0, y0, x1, y1 = px(INTERIOR["button_label"])
    d.rectangle((x0, y0, x1, y1), fill=(30, 30, 34))
    d.rounded_rectangle((x0 + 16, y0 + 40, x1 - 16, y1 - 40), radius=20, fill=(236, 190, 40))
    text_fit(d, (x0 + 26, y0 + 60, x1 - 26, y0 + 128), "つぎ", (40, 30, 20), 54)
    text_fit(d, (x0 + 26, y0 + 128, x1 - 26, y1 - 56), "とまります", (40, 30, 20), 46)
    # driver's instrument panel: two dials, a strip of tell-tales
    x0, y0, x1, y1 = px(INTERIOR["dash_panel"])
    d.rectangle((x0, y0, x1, y1), fill=(22, 23, 25))
    for cx in (x0 + 130, x0 + 382):
        d.ellipse((cx - 100, y0 + 28, cx + 100, y0 + 228), fill=(12, 12, 14), outline=(160, 162, 166), width=4)
        for k in range(9):
            a = math.radians(225 - k * 33.75)
            d.line((cx + 80 * math.cos(a), y0 + 128 - 80 * math.sin(a), cx + 94 * math.cos(a), y0 + 128 - 94 * math.sin(a)),
                   fill=(230, 230, 230), width=4)
        d.line((cx, y0 + 128, cx + 70 * math.cos(math.radians(200)), y0 + 128 - 70 * math.sin(math.radians(200))),
               fill=(240, 120, 40), width=5)
    for k in range(8):
        d.rounded_rectangle((x0 + 30 + k * 58, y0 + 236, x0 + 72 + k * 58, y0 + 252), radius=4,
                            fill=[(40, 120, 60), (150, 110, 30), (40, 40, 44)][k % 3])
    save("BusInterior", img)


def moquette():
    """Greyscale weave (tinted per material): small staggered blocks and a fine twill, 0.4 m tile (registry tiling 2.5)."""
    r = np.random.default_rng(20261220)
    y, x = np.mgrid[0:N, 0:N]
    twill = 0.5 + 0.5 * np.sin((x + y) * 2 * np.pi / 6.0)
    blocks = ((x // 64 + (y // 64) % 2 * 0.5).astype(int) % 2) * 0.5 + 0.5
    dots = (((x % 64) - 32) ** 2 + ((y % 64) - 32) ** 2 < 90).astype(float)
    noise = r.normal(0, 1, (N, N))
    lum = 0.62 + 0.07 * twill + 0.06 * (blocks - 0.75) + 0.16 * dots + 0.03 * noise
    img = Image.fromarray((np.clip(lum, 0, 1) * 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(0.6))
    save("BusMoquette", img.convert("RGB"))


def main():
    del WRITTEN[:]
    dest_atlas()
    livery()
    interior()
    moquette()
    for p in WRITTEN:
        print("[bus-tex]", p)
    return WRITTEN


if __name__ == "__main__":
    main()
