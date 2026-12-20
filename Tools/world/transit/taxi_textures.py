"""taxi_textures.py - livery and cabin textures of the Iwatsuki taxi (transit owner; Design/Transit/BUILD_PROMPT.md X1; DECISIONS TX-5).

Writes Assets/Iwatsuki/Art/Textures/Transit_Taxi<Name>/Transit_Taxi<Name>_Color.png (+ _Emission where lit), 1024 x 1024:
  TaxiRoof       roof sign (行灯) faces: タクシー over the invented company name, lit at dusk and night (emission)
  TaxiDecal      door decal (alpha cut-out): company name ゆうづつ交通, 岩槻区, the evening-star mark (own drawing)
  TaxiSticker    rear-left window sticker: 初乗 500円 (red), 1.027km (cut-out)
  TaxiDashSign   dashboard sign atlas, 4 rows top to bottom: 空車 red, 賃走 green, 割増 green, 迎車 blue (emission = the same)
  TaxiDigits     meter digit atlas: 0-9, comma, yen, blank in one row of 13 cells, green-white LCD digits on black (emission)
  TaxiCabinCard  seat-back card: fare chart (the Saitama 2026 tariff), the driver ID frame (placeholder, no name), payment marks
  TaxiLace       white lace seat cover (cut-out lace edge)
Own work: Pillow drawing with Noto Sans CJK JP (SIL OFL 1.1, in CREDITS.md). The company name and its mark are invented (WORLD.md:
no real business names or logos); payment marks are generic words (IC, QR, CARD), no brand.

Run:  /home/user/bpyvenv/bin/python Tools/world/transit/taxi_textures.py     (taxi_build.py runs it first)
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
import transit_common as C  # noqa: E402
from streets_textures import N, font, text_fit  # noqa: E402

COMPANY = "ゆうづつ交通"
COMPANY_KANA = "YUZUTSU KOTSU"
INDIGO = (24, 34, 72)
CREAM = (236, 228, 205)
GOLD = (214, 170, 72)
WRITTEN = []
CELLS = {}


def save(name, img, kind="Color"):
    d = os.path.join(C.TEX_DIR, "Transit_" + name)
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, "Transit_%s_%s.png" % (name, kind))
    if img.size != (N, N):
        img = img.resize((N, N), Image.LANCZOS)
    img.save(p)
    WRITTEN.append(os.path.relpath(p, C.REPO))


def star(d, cx, cy, r, fill):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.42
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=fill)


def mark(d, cx, cy, r, ring, fill):
    """The evening-star mark: a crescent horizon arc under a five-point star (own drawing)."""
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=ring, width=max(2, r // 9))
    star(d, cx, cy - r * 0.12, r * 0.5, fill)
    d.arc((cx - r * 0.8, cy + r * 0.1, cx + r * 0.8, cy + r * 1.3), 200, 340, fill=ring, width=max(2, r // 10))


ROOF_FACE_V = (0.28, 0.985)     # v range of one sign face (the band below v 0.258 is the dark base)
ROOF_ASPECT = 0.42 / 0.145      # width / height of the lit face on the model (taxi_build.py roof sign)


def roof():
    """Two faces side by side (u 0-0.5 front, 0.5-1 back), the band at the bottom (v 0-0.25) is the dark base.
    Fix (taxi artist, 2026-12-20): each face is drawn at the sign's real aspect (about 2.9 : 1, wide and low) and then squeezed
    into its 512 x 730 px half, so the text reads unstretched on the model (it was drawn portrait and came out 3.5x too wide)."""
    img = Image.new("RGB", (N, N), (250, 246, 232))
    d = ImageDraw.Draw(img)
    fh = int(round((1.0 - ROOF_FACE_V[0]) * N)) - int(round((1.0 - ROOF_FACE_V[1]) * N))
    y_top = int(round((1.0 - ROOF_FACE_V[1]) * N))
    H = 400
    W = int(H * ROOF_ASPECT)
    face = Image.new("RGB", (W, H), (250, 246, 232))
    fd = ImageDraw.Draw(face)
    fd.rounded_rectangle((8, 8, W - 8, H - 8), radius=70, fill=(252, 249, 238), outline=INDIGO, width=12)
    text_fit(fd, (60, 26, W - 60, 262), "タクシー", INDIGO, 230)
    mark(fd, W // 2 - 250, 318, 44, GOLD, GOLD)
    text_fit(fd, (W // 2 - 190, 276, W // 2 + 300, 372), COMPANY, INDIGO, 80)
    face = face.resize((N // 2, fh), Image.LANCZOS)
    for k in range(2):
        img.paste(face, (k * N // 2, y_top))
    d.rectangle((0, 760, N, N), fill=(30, 30, 34))
    save("TaxiRoof", img)
    em = img.point(lambda v: int(v * 0.85))
    ImageDraw.Draw(em).rectangle((0, 740, N, N), fill=(0, 0, 0))
    save("TaxiRoof", em, "Emission")


def decal():
    """Door decal, alpha cut-out: mark, company name, 岩槻区 and the romaji under it, white with a gold mark."""
    img = Image.new("RGBA", (N, N // 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    mark(d, 120, 230, 92, GOLD + (255,), GOLD + (255,))
    text_fit(d, (240, 70, N - 30, 300), COMPANY, (250, 250, 246, 255), 170)
    text_fit(d, (240, 310, 600, 420), "岩槻区", (250, 250, 246, 255), 90)
    text_fit(d, (610, 320, N - 30, 410), COMPANY_KANA, (230, 226, 210, 255), 50, bold=False)
    full = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    full.paste(img, (0, N // 4))
    save("TaxiDecal", full)


def sticker():
    img = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((60, 260, N - 60, 760), radius=40, fill=(252, 252, 250, 235))
    text_fit(d, (100, 290, N - 100, 470), "初乗運賃", (190, 26, 26, 255), 130)
    text_fit(d, (100, 470, N - 100, 650), "500円", (200, 22, 22, 255), 190)
    text_fit(d, (100, 650, N - 100, 740), "1.027kmまで", (60, 60, 60, 255), 70, bold=False)
    save("TaxiSticker", img)


def dash_sign():
    """4 rows of N/4 px; each row = one state, black LED panel with the characters lit. Row 0 is the TOP of the image (v 0.75-1)."""
    rows = [("空車", (255, 40, 30)), ("賃走", (60, 230, 90)), ("割増", (60, 230, 90)), ("迎車", (70, 130, 255))]
    img = Image.new("RGB", (N, N), (8, 8, 10))
    d = ImageDraw.Draw(img)
    h = N // 4
    for i, (t, c) in enumerate(rows):
        y0 = i * h
        d.rectangle((10, y0 + 10, N - 10, y0 + h - 10), fill=(14, 12, 12), outline=(40, 40, 40), width=4)
        text_fit(d, (60, y0 + 24, N - 60, y0 + h - 24), t, c, 200)
        CELLS["dash_" + t] = [0.0, round(1.0 - (i + 1) / 4.0, 4), 1.0, round(1.0 - i / 4.0, 4)]
    save("TaxiDashSign", img)
    save("TaxiDashSign", img.filter(ImageFilter.GaussianBlur(1.5)), "Emission")


def digits():
    """13 cells in one row (0-9, ',', '¥', blank), each N/13 wide; the row sits in the middle third (v 1/3 - 2/3)."""
    chars = "0123456789,¥ "
    img = Image.new("RGB", (N, N), (4, 6, 5))
    d = ImageDraw.Draw(img)
    cw = N / len(chars)
    y0, y1 = N // 3, 2 * N // 3
    f = font(int(cw * 1.5), bold=True)
    for i, ch in enumerate(chars):
        if ch == " ":
            continue
        cx = (i + 0.5) * cw
        d.text((cx, (y0 + y1) / 2), ch, fill=(150, 255, 190), font=f, anchor="mm")
    save("TaxiDigits", img)
    save("TaxiDigits", img.filter(ImageFilter.GaussianBlur(1.0)), "Emission")
    CELLS["digits"] = {"count": len(chars), "chars": chars, "v0": round(1 / 3, 4), "v1": round(2 / 3, 4)}


def cabin_card():
    """Seat-back card, portrait: fare chart top, ID frame (placeholder silhouette, no name), payment words bottom."""
    img = Image.new("RGB", (640, 1000), (246, 244, 236))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 640, 110), fill=INDIGO)
    text_fit(d, (20, 10, 620, 100), "運賃のご案内", (255, 255, 255), 64)
    t = C.load_timetable()  # noqa: F841  (kept: the bus fare table lives next to it)
    lines = [("初乗運賃", "1.027kmまで 500円"), ("加算運賃", "213mごと 100円"), ("時間距離併用", "80秒ごと 100円"), ("深夜早朝割増", "22時-5時 2割増"),
             ("迎車料金", "500円")]
    y = 140
    for a, b in lines:
        d.line((30, y - 8, 610, y - 8), fill=(200, 198, 190), width=2)
        d.text((40, y + 28), a, fill=INDIGO, font=font(34), anchor="lm")
        d.text((600, y + 28), b, fill=(30, 30, 30), font=font(32, bold=False), anchor="rm")
        y += 68
    d.rectangle((40, 520, 300, 860), outline=INDIGO, width=6)
    d.ellipse((120, 560, 220, 660), fill=(170, 170, 176))
    d.rounded_rectangle((90, 670, 250, 830), radius=40, fill=(170, 170, 176))
    text_fit(d, (320, 520, 620, 600), "乗務員証", INDIGO, 52)
    for k in range(4):
        d.rectangle((330, 630 + k * 50, 600, 650 + k * 50), fill=(205, 203, 196))
    d.rectangle((0, 890, 640, 1000), fill=(225, 222, 212))
    text_fit(d, (20, 900, 620, 990), "IC ・ QR ・ CARD", INDIGO, 50)
    save("TaxiCabinCard", img)


def lace():
    img = Image.new("RGBA", (N, N), (248, 248, 244, 255))
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(7)
    for y in range(40, N, 64):
        for x in range(40, N, 64):
            d.ellipse((x - 14, y - 14, x + 14, y + 14), outline=(220, 220, 214, 255), width=4)
    # scalloped bottom edge: transparent half-discs
    for x in range(0, N + 64, 64):
        d.ellipse((x - 32, N - 40, x + 32, N + 24), fill=(0, 0, 0, 0))
    a = np.asarray(img).copy()
    a[..., :3] = np.clip(a[..., :3].astype(int) - rng.integers(0, 6, a[..., :3].shape), 0, 255).astype(np.uint8)
    save("TaxiLace", Image.fromarray(a, "RGBA"))


def main():
    roof(); decal(); sticker(); dash_sign(); digits(); cabin_card(); lace()
    with open(os.path.join(C.TEX_DIR, "Transit_TaxiDashSign", "taxi_atlas.json"), "w", encoding="utf-8") as f:
        json.dump({"note": "Tools/world/transit/taxi_textures.py: UV cells (u0, v0, u1, v1; v up) of the dashboard sign rows and the meter "
                           "digits atlas", "cells": CELLS}, f, indent=1, ensure_ascii=False)
        f.write("\n")
    for p in WRITTEN:
        print("[taxi-tex]", p)


if __name__ == "__main__":
    main()
