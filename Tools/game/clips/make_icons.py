"""make_icons.py - the phone's UI sprites (owner: phone, PLAN C3). Our own simple shapes, drawn here; no icon font, no
brand marks (rule 5, RP R2-R4).

    /home/user/bpyvenv/bin/python Tools/game/clips/make_icons.py

Writes white-on-transparent PNGs to Assets/Game/Art/Phone/Icons/ (tinted at run time by the uGUI Image colour). Drawn at
4x and reduced with a box filter, so edges are smooth; deterministic. Sprite import settings (9-slice borders of the
rounded panels) are set by Game.EditorTools.PhoneImportRules (Assets/Game/Editor/PhoneImportRules.cs).
"""
import math
import os

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(REPO, "Assets", "Game", "Art", "Phone", "Icons")
K = 4
W = (255, 255, 255, 255)


def canvas(n):
    return Image.new("RGBA", (n * K, n * K), (0, 0, 0, 0))


def save(img, name, n):
    img = img.resize((n, n), Image.BOX)
    img.save(os.path.join(OUT, name + ".png"))


def rounded(n, r, name):
    im = canvas(n)
    ImageDraw.Draw(im).rounded_rectangle([0, 0, n * K - 1, n * K - 1], radius=r * K, fill=W)
    save(im, name, n)


def circle(n, name, ring=0):
    im = canvas(n)
    d = ImageDraw.Draw(im)
    d.ellipse([0, 0, n * K - 1, n * K - 1], fill=W)
    if ring:
        d.ellipse([ring * K, ring * K, (n - ring) * K - 1, (n - ring) * K - 1], fill=(0, 0, 0, 0))
    save(im, name, n)


def heart(n, name, outline=False):
    im = canvas(n)
    d = ImageDraw.Draw(im)
    s = n * K
    pts = []
    for i in range(361):
        t = math.radians(i)
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((s / 2 + x * s / 36, s / 2 - y * s / 36 - s * 0.03))
    d.polygon(pts, fill=W)
    if outline:
        inner = [(s / 2 + (p[0] - s / 2) * 0.78, s / 2 + (p[1] - s / 2) * 0.78 + s * 0.01) for p in pts]
        d.polygon(inner, fill=(0, 0, 0, 0))
    save(im, name, n)


def bubble(n, name):
    im = canvas(n)
    d = ImageDraw.Draw(im)
    s = n * K
    d.ellipse([s * 0.08, s * 0.12, s * 0.92, s * 0.78], fill=W)
    d.polygon([(s * 0.28, s * 0.66), (s * 0.22, s * 0.92), (s * 0.48, s * 0.74)], fill=W)
    save(im, name, n)


def share(n, name):
    im = canvas(n)
    d = ImageDraw.Draw(im)
    s = n * K
    d.polygon([(s * 0.58, s * 0.12), (s * 0.94, s * 0.46), (s * 0.58, s * 0.80), (s * 0.58, s * 0.60),
               (s * 0.30, s * 0.62), (s * 0.08, s * 0.86), (s * 0.12, s * 0.54), (s * 0.30, s * 0.36), (s * 0.58, s * 0.32)], fill=W)
    save(im, name, n)


def pin(n, name):
    im = canvas(n)
    d = ImageDraw.Draw(im)
    s = n * K
    d.ellipse([s * 0.2, s * 0.06, s * 0.8, s * 0.66], fill=W)
    d.polygon([(s * 0.24, s * 0.46), (s * 0.76, s * 0.46), (s * 0.5, s * 0.96)], fill=W)
    d.ellipse([s * 0.38, s * 0.24, s * 0.62, s * 0.48], fill=(0, 0, 0, 0))
    save(im, name, n)


def chevron(n, name):
    im = canvas(n)
    d = ImageDraw.Draw(im)
    s = n * K
    d.line([(s * 0.66, s * 0.14), (s * 0.30, s * 0.5), (s * 0.66, s * 0.86)], fill=W, width=int(s * 0.14), joint="curve")
    save(im, name, n)


def play(n, name):
    im = canvas(n)
    d = ImageDraw.Draw(im)
    s = n * K
    d.polygon([(s * 0.26, s * 0.14), (s * 0.86, s * 0.5), (s * 0.26, s * 0.86)], fill=W)
    save(im, name, n)


def cone(n, name, deg=60):
    """Heading cone: a 60-degree wedge pointing up from the centre, fading out with distance."""
    s = n * K
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    px = im.load()
    c = s / 2
    for y in range(s):
        for x in range(s):
            dx, dy = x + 0.5 - c, c - (y + 0.5)
            r = math.hypot(dx, dy)
            if r > c or r < 1:
                continue
            a = abs(math.degrees(math.atan2(dx, dy)))
            if a <= deg / 2:
                alpha = min(1.0, 1.25 * (1 - r / c) ** 0.6)
                px[x, y] = (255, 255, 255, int(255 * alpha))
    save(im, name, n)


def north(n, name):
    im = canvas(n)
    d = ImageDraw.Draw(im)
    s = n * K
    d.polygon([(s * 0.5, s * 0.06), (s * 0.78, s * 0.86), (s * 0.5, s * 0.68), (s * 0.22, s * 0.86)], fill=W)
    save(im, name, n)


def search(n, name):
    im = canvas(n)
    d = ImageDraw.Draw(im)
    s = n * K
    d.ellipse([s * 0.1, s * 0.1, s * 0.66, s * 0.66], outline=W, width=int(s * 0.1))
    d.line([(s * 0.58, s * 0.58), (s * 0.9, s * 0.9)], fill=W, width=int(s * 0.12))
    save(im, name, n)


def main():
    os.makedirs(OUT, exist_ok=True)
    rounded(64, 22, "ph_round22")        # bubbles, cards (9-slice border 24)
    rounded(64, 12, "ph_round12")        # buttons, app icons (border 14)
    rounded(128, 56, "ph_body")          # phone body (border 60)
    rounded(128, 44, "ph_screen")        # phone screen: body radius less the 12-unit bezel (border 48)
    circle(64, "ph_circle")
    circle(64, "ph_ring", ring=8)
    heart(64, "ph_heart")
    heart(64, "ph_heart_outline", outline=True)
    bubble(64, "ph_comment")
    share(64, "ph_share")
    pin(64, "ph_pin")
    chevron(64, "ph_back")
    play(64, "ph_play")
    cone(128, "ph_cone")
    north(64, "ph_north")
    search(64, "ph_search")
    print("icons written to", os.path.relpath(OUT, REPO))


if __name__ == "__main__":
    main()
