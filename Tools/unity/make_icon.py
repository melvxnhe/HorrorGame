#!/usr/bin/env python3
"""Draws the game's icon Assets/Game/UI/AppIcon.png (256 x 256): the bell tower of Iwatsuki at dusk, one warm lamp. Own drawing, no source
picture (hard rules 4 and 5). Deterministic; run it again after a change here. GameBuild and ProjectSettings use the file.

  python3 Tools/unity/make_icon.py [output.png]
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SIZE, SS = 256, 4
N = SIZE * SS
DARK = (11, 12, 17)
LAMP = np.array([232, 140, 89], float)            # the look's lamp colour (0.91, 0.55, 0.35)


def p(*xy):
    """Points in 0..100 units (y down) -> supersampled pixels."""
    return [(x * N / 100.0, y * N / 100.0) for x, y in xy]


def sky():
    t = np.linspace(0, 1, N)[:, None]
    stops = [(0.0, (15, 20, 34)), (0.45, (44, 34, 52)), (0.72, (118, 52, 47)), (0.86, (176, 86, 52)), (1.0, (120, 58, 44))]
    pos = [s[0] for s in stops]
    rgb = np.concatenate([np.interp(t, pos, [s[1][c] for s in stops]) for c in range(3)], axis=1)
    return np.repeat(rgb[:, None, :], N, axis=1)


def tower(d):
    d.polygon(p((29, 100), (35, 78), (65, 78), (71, 100)), fill=DARK)                                 # stone base
    d.rectangle(p((37, 56), (63, 79)), fill=DARK)                                                       # wooden body
    d.rectangle(p((33, 53.5), (67, 57)), fill=DARK)                                                      # floor of the bell chamber
    for x in (37, 47.4, 59.6):                                                                            # posts
        d.rectangle(p((x, 36), (x + 3.4, 55)), fill=DARK)
    d.rectangle(p((35, 49), (65, 50.4)), fill=DARK)                                                      # railing
    d.polygon(p((41, 34), (59, 34), (57, 46), (43, 46)), fill=DARK)                                      # the bell between the posts
    d.polygon(p((22, 37.5), (31, 33.5), (43, 21), (57, 21), (69, 33.5), (78, 37.5), (76, 38.6), (24, 38.6)), fill=DARK)   # curved roof
    d.polygon(p((41, 22), (45, 15.5), (55, 15.5), (59, 22)), fill=DARK)                                   # ridge
    d.rectangle(p((48.7, 10.5), (51.3, 16)), fill=DARK)


def street(d):
    d.polygon(p((0, 100), (0, 82), (9, 82), (9, 76), (22, 76), (22, 88), (30, 88), (30, 100)), fill=DARK)          # roofs on the left
    d.polygon(p((72, 100), (72, 84), (80, 78), (100, 78), (100, 100)), fill=DARK)                                 # roof on the right
    d.rectangle(p((88, 24), (90, 100)), fill=DARK)                                                                 # power pole
    d.rectangle(p((81, 30), (97, 31.4)), fill=DARK)
    d.rectangle(p((83, 37), (95, 38.2)), fill=DARK)
    for y0, y1 in ((30, 23), (30.6, 26.5), (37.6, 34)):                                                            # wires, sagging to the left edge
        pts = [(x, y0 + (y1 - y0) * (88 - x) / 88.0 + 5.0 * 4 * (x / 88.0) * (1 - x / 88.0)) for x in range(0, 89, 2)]
        d.line(p(*pts), fill=DARK, width=int(0.5 * N / 100), joint="curve")


def glow(cx, cy, r, strength):
    y, x = np.mgrid[0:N, 0:N] * 100.0 / N
    d2 = ((x - cx) ** 2 + (y - cy) ** 2) / (r * r)
    return strength * np.exp(-d2)[:, :, None] * LAMP


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "..", "Assets", "Game", "UI", "AppIcon.png")
    img = Image.fromarray(np.clip(sky(), 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    street(d); tower(d)
    d.rectangle(p((46.5, 64), (53.5, 73)), fill=(250, 190, 128))                                                 # the lit window
    d.rectangle(p((49.7, 64), (50.3, 73)), fill=(70, 40, 30))
    d.rectangle(p((46.5, 68.2), (53.5, 68.8)), fill=(70, 40, 30))
    a = np.asarray(img, float) + glow(50, 68.5, 13, 0.55) + glow(50, 68.5, 4.5, 0.35)
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).resize((SIZE, SIZE), Image.LANCZOS)
    mask = Image.new("L", (N, N), 0)                                                                              # rounded corners
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, N - 1, N - 1), radius=int(0.13 * N), fill=255)
    img.putalpha(mask.resize((SIZE, SIZE), Image.LANCZOS))
    img.save(out)
    print("wrote", os.path.relpath(out), img.size)


if __name__ == "__main__":
    main()
