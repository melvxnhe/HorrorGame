#!/usr/bin/env python3
"""share_signs.py - the printed faces of the のりば rental service: one port sign per port (lettermark の, のりば, port letter) and the
number plate of every scooter (finding 04-4, DECISIONS FR-35; look: DECISIONS SC-10 / SC-13, signs in the world stay Japanese).

    python3 Tools/world/share/share_signs.py [--font <BIZUDPGothic-Bold.ttf>] [--preview out.png]      (needs Pillow; under a second)

Reads  Assets/Game/Content/share.json (ports, fleet, operator name, accent colour): run it again after changing one of these.
Writes Assets/Game/Art/Share/Signs/share_signs.png    1024 x 1024 atlas, sRGB, no alpha
       Assets/Game/Art/Share/Signs/share_signs.json   {"signs": {port id: [u, v, w, h]}, "plates": {scooter id: [u, v, w, h]}, sizes in m},
                                                      v from the bottom (Unity). GameAssembler.Share puts them on quads with a Standard
                                                      material, so they are lit and hidden by walls like everything else.
Font: BIZ UDPGothic Bold (SIL OFL 1.1, already in CREDITS.md). Own layout, no real operator (answer 3 of BUILD_PROMPT section 2).
The font in a fresh worktree can be a Git LFS pointer: pass --font with a real copy.
"""
import argparse
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(REPO, "Assets", "Game", "Art", "Share", "Signs")
SIZE, PAD, SS = 1024, 8, 3                      # atlas, gap between the pieces (bleeds the piece's own edge colour), supersampling
SIGN_PX, SIGN_M = (324, 432), (0.45, 0.60)      # 3 : 4
PLATE_PX, PLATE_M = 240, 0.10
WHITE, DARK, PLATE = (226, 226, 222), (28, 27, 32), (222, 222, 216)


def centred(d, xy, text, font, fill):
    """Text with its ink centred on xy (the font's own side bearings and line gap left out)."""
    x0, y0, x1, y1 = d.textbbox((0, 0), text, font=font)
    d.text((xy[0] - (x0 + x1) / 2, xy[1] - (y0 + y1) / 2), text, font=font, fill=fill)


def sign(letter, name, violet, font):
    """Violet plate: white disc with the lettermark, the name under it, the port letter in a white field at the bottom."""
    w, h = SIGN_PX[0] * SS, SIGN_PX[1] * SS
    im = Image.new("RGB", (w, h), violet); d = ImageDraw.Draw(im)
    m = 0.028 * w
    d.rounded_rectangle((m, m, w - m, h - m), radius=0.05 * w, outline=WHITE, width=int(0.012 * w))
    r = 0.285 * w; cy = 0.292 * h
    d.ellipse((w / 2 - r, cy - r, w / 2 + r, cy + r), fill=WHITE)
    centred(d, (w / 2, cy), name[0], font(0.40 * w), violet)
    centred(d, (w / 2, 0.608 * h), name, font(0.225 * w), WHITE)
    d.rounded_rectangle((0.30 * w, 0.715 * h, 0.70 * w, 0.925 * h), radius=0.035 * w, fill=WHITE)
    centred(d, (w / 2, 0.82 * h), letter, font(0.27 * w), DARK)
    return im.resize(SIGN_PX, Image.LANCZOS)


def plate(number, name, violet, font):
    """White 10 x 10 cm plate: the operator's name small, the number large, two screw heads."""
    s = PLATE_PX * SS
    im = Image.new("RGB", (s, s), PLATE); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0.03 * s, 0.03 * s, 0.97 * s, 0.97 * s), radius=0.05 * s, outline=violet, width=int(0.018 * s))
    for x in (0.16, 0.84):
        d.ellipse(((x - 0.028) * s, 0.112 * s, (x + 0.028) * s, 0.168 * s), fill=(120, 121, 124))
    centred(d, (s / 2, 0.24 * s), name, font(0.17 * s), violet)
    centred(d, (s / 2, 0.62 * s), number, font(0.27 * s), DARK)
    return im.resize((PLATE_PX, PLATE_PX), Image.LANCZOS)


def paste(atlas, im, x, y):
    """The piece at (x, y) with its edge pixels repeated into the gap, so mip levels do not mix in the neighbours."""
    w, h = im.size
    atlas.paste(im.crop((0, 0, 1, h)).resize((PAD, h)), (x - PAD, y)); atlas.paste(im.crop((w - 1, 0, w, h)).resize((PAD, h)), (x + w, y))
    atlas.paste(im.crop((0, 0, w, 1)).resize((w, PAD)), (x, y - PAD)); atlas.paste(im.crop((0, h - 1, w, h)).resize((w, PAD)), (x, y + h))
    atlas.paste(im, (x, y))
    return [round(x / SIZE, 6), round(1 - (y + h) / SIZE, 6), round(w / SIZE, 6), round(h / SIZE, 6)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--font", default=os.path.join(REPO, "Assets", "Game", "Fonts", "BIZUDPGothic-Bold.ttf"))
    ap.add_argument("--preview", default="")
    a = ap.parse_args()
    if os.path.getsize(a.font) < 10000:
        sys.exit("the font is a Git LFS pointer: pass --font <real BIZUDPGothic-Bold.ttf>")
    c = json.load(open(os.path.join(REPO, "Assets", "Game", "Content", "share.json"), encoding="utf-8"))
    violet = tuple(int(round(255 * k)) for k in c["accent"])
    cache = {}

    def font(px):
        px = int(round(px))
        if px not in cache:
            cache[px] = ImageFont.truetype(a.font, px)
        return cache[px]

    ports = [p for p in c["ports"] if not p.get("listOnly")]
    if len(ports) > 3 or len(c["fleet"]) > 8:
        sys.exit("the atlas holds 3 ports and 8 scooters: enlarge it")
    atlas = Image.new("RGB", (SIZE, SIZE), PLATE)
    info = {"note": "Tools/world/share/share_signs.py. Generated: do not edit.", "signSize": list(SIGN_M), "plateSize": [PLATE_M, PLATE_M], "signs": {}, "plates": {}}
    for i, p in enumerate(ports):
        info["signs"][p["id"]] = paste(atlas, sign(p["short"], c["operatorName"], violet, font), PAD + i * (SIGN_PX[0] + 2 * PAD), PAD)
    y0 = PAD + SIGN_PX[1] + 2 * PAD
    for i, f in enumerate(c["fleet"]):
        info["plates"][f["id"]] = paste(atlas, plate(f["id"], c["operatorName"], violet, font), PAD + (i % 4) * (PLATE_PX + 2 * PAD), y0 + (i // 4) * (PLATE_PX + 2 * PAD))
    os.makedirs(OUT, exist_ok=True)
    atlas.save(os.path.join(OUT, "share_signs.png"), optimize=True)
    with open(os.path.join(OUT, "share_signs.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(info, fh, ensure_ascii=False, indent=1); fh.write("\n")
    if a.preview:
        atlas.save(a.preview)
    print("share_signs: %d signs, %d plates, %d kB" % (len(info["signs"]), len(info["plates"]), os.path.getsize(os.path.join(OUT, "share_signs.png")) // 1024))


if __name__ == "__main__":
    main()
