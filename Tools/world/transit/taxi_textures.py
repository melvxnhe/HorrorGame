"""taxi_textures.py - livery and cabin textures of the Iwatsuki taxi (transit owner; Design/Transit/BUILD_PROMPT.md X1; DECISIONS TX-5).

Writes Assets/Iwatsuki/Art/Textures/Transit_Taxi<Name>/Transit_Taxi<Name>_Color.png (+ _Emission where lit), 1024 x 1024:
  TaxiRoof       roof sign (行灯) faces: タクシー over the invented company name, lit at dusk and night (emission)
  TaxiDecal      door decal (alpha cut-out): company name ゆうづつ交通, 岩槻区, the evening-star mark (own drawing)
  TaxiSticker    rear-left window sticker: 初乗 500円 (red), 1.027km (cut-out)
  TaxiDashSign   dashboard sign atlas, 4 rows top to bottom: 空車 red, 賃走 green, 割増 green, 迎車 blue (emission = the same)
  TaxiDigits     meter digit atlas: 0-9, comma, yen, blank in one row of 13 cells, green-white LCD digits on black (emission);
                 lower third: the picture of the rear pay screen (cell "pay"); upper third: the instruments of the ride car (cells "ride_*")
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
    pay_screen(img, d)
    ride_dash(img)
    save("TaxiDigits", img)
    save("TaxiDigits", img.filter(ImageFilter.GaussianBlur(1.0)), "Emission")
    CELLS["digits"] = {"count": len(chars), "chars": chars, "v0": round(1 / 3, 4), "v1": round(2 / 3, 4)}


PAY_PX = (4, 690, 564, 1022)          # the pay screen shares the digit atlas (its lower third was empty): no texture of its own


def pay_screen(img, d):
    """Rear pay terminal: what it asks for, three ways to pay (generic words, no brand), a line on the belt."""
    x0, y0, x1, y1 = PAY_PX
    d.rectangle((x0, y0, x1, y1), fill=(16, 30, 50))
    d.rectangle((x0, y0, x1, y0 + 62), fill=(30, 66, 104))
    text_fit(d, (x0 + 20, y0 + 6, x1 - 20, y0 + 56), "お支払い方法", (206, 222, 236), 42)
    w = (x1 - x0 - 80) // 3
    for i, (t, c) in enumerate((("IC", (52, 118, 92)), ("QR", (118, 92, 44)), ("カード", (62, 84, 134)))):
        xa = x0 + 20 + i * (w + 20)
        d.rounded_rectangle((xa, y0 + 84, xa + w, y0 + 224), radius=14, fill=c)
        text_fit(d, (xa + 14, y0 + 110, xa + w - 14, y0 + 198), t, (214, 220, 222), 58)
    text_fit(d, (x0 + 20, y0 + 246, x1 - 20, y0 + 312), "シートベルトをお締めください", (150, 170, 186), 36, bold=False)
    CELLS["pay"] = [round((x0 + 3) / N, 4), round(1 - (y1 - 3) / N, 4), round((x1 - 3) / N, 4), round(1 - (y0 + 3) / N, 4)]


DASH_PX = {"dial0": (2, 2, 330, 330), "dial1": (336, 2, 664, 330), "odo": (672, 4, 1020, 129), "radio": (672, 138, 1020, 233), "lamp": (680, 250, 720, 290)}


def ride_dash(img):
    """Instruments of the ride car (ride_body_build.py), white on black; the lit material gives them their amber. Upper third of the atlas.
    No needle and no value that could be wrong while the car stands or drives: the needles are part of the model."""
    s = 3
    t = Image.new("L", (N * s, N // 3 * s), 0)
    d = ImageDraw.Draw(t)
    for key, (n, sub, labels) in (("dial0", (15, 2, [str(20 * i) for i in range(8)])), ("dial1", (9, 2, list("02468")))):
        x0, y0, x1, y1 = (v * s for v in DASH_PX[key])
        cx, cy, r = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=26)
        d.ellipse((cx - r * 0.97, cy - r * 0.97, cx + r * 0.97, cy + r * 0.97), outline=120, width=3 * s)
        for i in range(n):
            a = math.radians(-220 + 260 * i / (n - 1))
            big = i % sub == 0
            ra, rb, w = r * (0.74 if big else 0.82), r * 0.91, (8 if big else 4) * s
            d.line((cx + ra * math.cos(a), cy + ra * math.sin(a), cx + rb * math.cos(a), cy + rb * math.sin(a)), fill=235 if big else 170, width=w)
            if big and i // sub < len(labels):
                d.text((cx + r * 0.57 * math.cos(a), cy + r * 0.57 * math.sin(a)), labels[i // sub], fill=235, font=font(int(r * 0.19)), anchor="mm")
        d.text((cx, cy + r * 0.45), "km/h" if key == "dial0" else "x1000", fill=150, font=font(int(r * 0.13), bold=False), anchor="mm")
    for key, txt, size, bg in (("odo", "048213", 62, 34), ("radio", "AUX", 62, 40)):
        x0, y0, x1, y1 = (v * s for v in DASH_PX[key])
        d.rectangle((x0, y0, x1, y1), fill=bg)
        d.text((x0 + 24 * s, (y0 + y1) / 2), txt, fill=225, font=font(size * s), anchor="lm")
        d.text((x1 - 20 * s, (y0 + y1) / 2 + 14 * s), "km" if key == "odo" else "VOL 6", fill=170, font=font(34 * s, bold=False), anchor="rm")
    x0, y0, x1, y1 = (v * s for v in DASH_PX["lamp"])
    d.rectangle((x0, y0, x1, y1), fill=235)
    img.paste(t.resize((N, N // 3), Image.LANCZOS).convert("RGB"), (0, 0))
    for k, (x0, y0, x1, y1) in DASH_PX.items():
        CELLS["ride_" + k] = [round(x0 / N, 4), round(1 - y1 / N, 4), round(x1 / N, 4), round(1 - y0 / N, 4)]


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
    """Cotton lace: a net ground with a rose motif in rows, a hem band and scallops at the bottom. Mid tones on purpose: threads, not paper."""
    s = 2
    n = N * s
    img = Image.new("L", (n, n), 150)                                             # the ground: net over the dark seat
    d = ImageDraw.Draw(img)
    step = 16 * s
    for k in range(-n, 2 * n, step):
        d.line((k, 0, k + n, n), fill=196, width=3 * s)
        d.line((k, n, k + n, 0), fill=196, width=3 * s)
    pitch = N // 8 * s
    for row, y in enumerate(range(pitch // 2, n - 90 * s, pitch)):
        for x in range(-(row % 2) * pitch // 2 + pitch // 2, n + pitch, pitch):
            for i in range(6):
                t = i * math.pi / 3
                cx, cy, r = x + math.cos(t) * 26 * s, y + math.sin(t) * 26 * s, 17 * s
                d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=226, outline=170, width=3 * s)
            d.ellipse((x - 13 * s, y - 13 * s, x + 13 * s, y + 13 * s), fill=244, outline=176, width=3 * s)
    d.rectangle((0, n - 92 * s, n, n - 40 * s), fill=222)
    for x in range(0, n, 32 * s):
        d.ellipse((x + 9 * s, n - 76 * s, x + 23 * s, n - 56 * s), fill=140)
    for y in (n - 92 * s, n - 42 * s):
        d.line((0, y, n, y), fill=246, width=5 * s)
    img = img.resize((N, N), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.8))
    v = np.asarray(img).astype(np.float32)
    x = np.linspace(0, 2 * math.pi, N, endpoint=False)[None, :]
    y = np.linspace(0, 1, N)[:, None]
    v = v * (0.95 + 0.05 * np.sin(3 * x + 2.2 * y) + 0.03 * np.sin(7 * x - 3.0 * y))   # soft folds of a cloth that hangs
    v += np.random.default_rng(7).normal(0, 2.0, v.shape)
    rgb = np.stack([v, v * 0.985, v * 0.945], -1)
    a = Image.new("L", (N, N), 255)
    da = ImageDraw.Draw(a)
    for cx in range(0, N + 64, 64):                                                    # scalloped bottom edge
        da.ellipse((cx - 32, N - 40, cx + 32, N + 24), fill=0)
    out = np.dstack([np.clip(rgb, 0, 255), np.asarray(a)]).astype(np.uint8)
    save("TaxiLace", Image.fromarray(out, "RGBA"))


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
