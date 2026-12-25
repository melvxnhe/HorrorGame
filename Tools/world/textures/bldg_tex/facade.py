"""facade.py - pictures of the far town and of big buildings: window atlas of the backdrop, curtain wall, station panel, solar panels, earth bank, clinic floor (owner:
buildings; materials in blender/bldg/backdrop.py, landmarks.py, blocks.py)."""
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .common import JP, SANS_B, TEX, fbm, grey3, half, normal_from_height, save, streaks, to_img
from .far_town import tex_far_town


def tex_curtainwall():
    """Glazed curtain wall (station passage, civic glass), mullions every 1.5 m, covers 3 x 3 m (tiling 1/3).
    Emission = lit interior (ceiling strips) for the station concourse and the hall café."""
    rng = np.random.default_rng(118); n = 1024
    g = np.linspace(0, 1, n)[:, None] * np.ones((1, n))
    v = 0.14 + 0.10 * (1 - g) + 0.03 * (fbm(n, 3, rng, 3) - 0.5)
    rgb = np.stack([v * 0.95, v * 1.0, v * 1.08], -1)
    px = np.arange(n)
    mull = ((px % (n // 2)) < 10)
    rgb[mull[None, :].repeat(n, 0)] = [0.32, 0.33, 0.34]
    rgb[mull[:, None].repeat(n, 1)] = [0.32, 0.33, 0.34]
    em = np.zeros_like(rgb)
    band = ((px % (n // 2)) > 40) & ((px % (n // 2)) < 70)
    em[band, :] = [0.95, 0.93, 0.85]
    lower = (px > n * 0.55)
    em[lower, :] = np.maximum(em[lower, :], [0.38, 0.34, 0.28])
    em[mull[None, :].repeat(n, 0)] = 0
    em[mull[:, None].repeat(n, 1)] = 0
    save("CurtainWall", rgb, emission=em)


def tex_solar():
    """Solar panel modules (museum roof), 1 x 1.65 m per UV unit (u 0..1, v 0..1 per module)."""
    n = 512
    img = Image.new("RGB", (n, n), (18, 24, 44)); d = ImageDraw.Draw(img)
    for i in range(1, 6):
        d.line([i * n / 6, 0, i * n / 6, n], fill=(70, 78, 95), width=2)
    for j in range(1, 10):
        d.line([0, j * n / 10, n, j * n / 10], fill=(70, 78, 95), width=2)
    d.rectangle([0, 0, n - 1, n - 1], outline=(170, 172, 175), width=8)
    save("Solar", img)


def tex_pilotis_floor():
    """Clinic pilotis car-park floor (W§3.3): red pavers, white bay lines, white arrow, painted bay numbers 25/26.
    Covers 5 x 5 m per UV unit (planar, set in buildings.py)."""
    rng = np.random.default_rng(119); n = 1024
    m = 5.0 / n
    ys = np.arange(n) * m; xs = np.arange(n) * m
    row = np.floor(ys / 0.1).astype(int)
    off = (row % 2) * 0.1
    X = (xs[None, :] + off[:, None])
    joint = ((X % 0.2) < 0.008) | ((ys % 0.1) < 0.008)[:, None]
    v = 0.9 + 0.1 * fbm(n, 12, rng, 3)
    rgb = np.stack([0.48 * v, 0.22 * v, 0.18 * v], -1)
    rgb[joint] *= 0.7
    img = to_img(rgb); d = ImageDraw.Draw(img)
    W = (235, 232, 222)
    d.rectangle([0, 0, 14, n], fill=W); d.rectangle([n // 2 - 7, 0, n // 2 + 7, n], fill=W)
    f = ImageFont.truetype(SANS_B, 150, index=JP)
    for k, txt in enumerate(["25", "26"]):
        d.text((k * n // 2 + n // 4, int(n * 0.83)), txt, font=f, fill=W, anchor="mm")
    for k in range(2):
        cx = k * n // 2 + n // 4
        d.polygon([(cx, 150), (cx - 70, 290), (cx - 25, 290), (cx - 25, 480), (cx + 25, 480), (cx + 25, 290), (cx + 70, 290)], fill=W)
    save("PilotisFloor", img)


def tex_earth():
    """Earth bank with sparse grass (bell tower platform, W§3.7); covers 4 x 4 m."""
    rng = np.random.default_rng(120); n = 1024
    v = fbm(n, 6, rng, 6)
    grass = np.clip((fbm(n, 5, rng, 5) - 0.45) * 3, 0, 1)
    rgb = np.stack([0.36 + 0.1 * v, 0.30 + 0.08 * v, 0.22 + 0.06 * v], -1)
    gcol = np.stack([0.22 + 0.08 * v, 0.30 + 0.1 * v, 0.14 + 0.04 * v], -1)
    rgb = rgb * (1 - grass[..., None]) + gcol * grass[..., None]
    save("Earth", half(rgb))


FACADE_BAYS = (              # rows from the ground up, eight bays of 4.0 m each; storey 2.9 m. Lit cells: FACADE_LIT
    "EWXSWGWK", "WBSWXBLW", "LWXKGXWW", "BWTWPXBW")
#   (row, bay): (kind, brightness, burns at night too)
FACADE_LIT = {(0, 4): ("curtain", 0.42, False), (1, 3): ("lamp", 0.80, True), (1, 5): ("bright", 1.0, False), (2, 3): ("kitchen", 0.55, False),
              (3, 1): ("blind", 0.62, False), (3, 2): ("stair", 0.36, True), (3, 7): ("tv", 0.50, True)}


def tex_backdrop_facade():
    """Backdrop facade atlas, ST-10 (graphics loop r1): 8 x 4 bays of 4.0 m x 2.9 m on 2048 x 1024 px, tiling [1/32, 1/11.6] on metric UVs.
    Near-white wall (tinted per material) with sash windows in several sizes, balcony doors behind a rail, a stair slit, small frosted
    windows, a garage shutter, air conditioners and pipes; 7 of 32 bays lit, every one different and few at full brightness (it was
    28 % of equal yellow panes). EmissionNight: three of them."""
    rng = np.random.default_rng(121)
    S = 2; W, H = 2048 * S, 1024 * S; cw, ch = W // 8, H // 4
    px, pz = cw / 4.0, ch / 2.9
    nz = np.asarray(Image.fromarray((fbm(1024, 8, rng, 5) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), float) / 255
    st = np.asarray(Image.fromarray((streaks(1024, rng, strength=0.7) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), float) / 255
    img = to_img(grey3((0.83 + 0.07 * (nz - 0.5)) * (1 - 0.10 * st))); d = ImageDraw.Draw(img)
    em = Image.new("RGB", (W, H)); en = Image.new("RGB", (W, H))
    yy = np.linspace(0, 1, 240)[:, None]; xx = np.linspace(0, 1, 240)[None, :]
    fo = 0.80 + 0.20 * np.sin(xx * 2 * math.pi * 8 + np.sin(yy * 6)) ** 2

    def pic(kind):
        def sp(cx, cy, r):
            return 1 / (1 + ((xx - cx) ** 2 + (yy - cy) ** 2) / r ** 2)
        if kind == "curtain":
            v, c = fo * (0.45 + 0.55 * sp(0.3, 0.6, 0.4)), (1.0, 0.68, 0.38)
        elif kind == "lamp":
            v, c = 0.16 + 0.95 * sp(0.78, 0.55, 0.22), (1.0, 0.76, 0.46)
        elif kind == "bright":
            v, c = np.where(xx < 0.30, fo * 0.42, 0.95 - 0.40 * yy), (1.0, 0.82, 0.56)
        elif kind == "kitchen":
            v, c = 0.95 - 0.35 * yy, (0.84, 0.96, 1.0)
        elif kind == "blind":
            v, c = 0.55 + 0.45 * ((yy * 15) % 1 < 0.55), (1.0, 0.86, 0.64)
        elif kind == "stair":
            v, c = 0.95 - 0.25 * yy, (0.90, 1.0, 0.94)
        else:
            v, c = 0.16 + 0.85 * sp(0.35, 0.7, 0.28), (0.44, 0.68, 1.0)
        v = v * np.ones((240, 240))
        return np.clip(np.stack([v * q for q in c], -1), 0, 1)

    def pane(j, i, x0, z0, w, h, frame=0.045, box_=False, split=2, glass=None):
        """Window in bay i of storey j: x0 from the bay's left edge, z0 over the floor (metres)."""
        X0, X1 = i * cw + x0 * px, i * cw + (x0 + w) * px
        Y1 = (4 - j) * ch - z0 * pz; Y0 = Y1 - h * pz
        r = lambda dr, e, f: dr.rectangle([X0 - e * px, Y0 - e * pz, X1 + e * px, Y1 + e * pz], fill=f)  # noqa: E731
        if z0 > 0.5:                                                             # rain dirt under the sill
            d.rectangle([X0 - 0.05 * px, Y1 + 0.03 * pz, X1 + 0.05 * px, Y1 + 0.13 * pz], fill=(190, 189, 184))
            for q in (0.0, 0.93):
                d.rectangle([X0 + (X1 - X0) * q, Y1 + 0.1 * pz, X0 + (X1 - X0) * (q + 0.07), Y1 + rng.uniform(0.3, 0.7) * pz], fill=(198, 197, 192))
        r(d, 0.10, (148, 147, 143)); r(d, 0.06, (182, 183, 181))
        lit = FACADE_LIT.get((j, i)) if glass is None else None
        k = rng.random()
        if lit:
            r(d, 0, (52, 48, 44))
            p = to_img(pic(lit[0]) * lit[1]).resize((max(1, int(X1 - X0)), max(1, int(Y1 - Y0))), Image.BILINEAR)
            em.paste(p, (int(X0), int(Y0)))
            if lit[2]:
                en.paste(p, (int(X0), int(Y0)))
        elif glass == "shut" or (glass is None and k < 0.22):                    # rain shutter closed
            r(d, 0, (164, 163, 158))
            for q in range(1, 12):
                yq = Y0 + (Y1 - Y0) * q / 12
                d.line([X0, yq, X1, yq], fill=(136, 135, 131), width=2)
        else:
            g = np.linspace(66, 32, 64)[:, None, None] * np.array([0.88, 0.96, 1.1])
            p = Image.fromarray(np.clip(np.broadcast_to(g, (64, 64, 3)), 0, 255).astype(np.uint8)).resize((max(1, int(X1 - X0)), max(1, int(Y1 - Y0))))
            img.paste(p, (int(X0), int(Y0)))
            if k > 0.55 and glass is None:                                       # pale curtains behind the glass
                cx0, cx1 = (X0, X0 + (X1 - X0) * 0.42) if k < 0.78 else (X0, X1)
                d.rectangle([cx0, Y0, cx1, Y1], fill=(112, 108, 100) if k < 0.9 else (96, 104, 98))
                for q in range(int((cx1 - cx0) / 9)):
                    d.line([cx0 + q * 9, Y0, cx0 + q * 9, Y1], fill=(92, 89, 83), width=2)
        for dr, c in ((d, (186, 187, 185)), (ImageDraw.Draw(em), (0, 0, 0)), (ImageDraw.Draw(en), (0, 0, 0))):
            for q in range(1, split):
                xq = X0 + (X1 - X0) * q / split
                dr.rectangle([xq - 0.03 * px, Y0, xq + 0.03 * px, Y1], fill=c)
            dr.rectangle([X0 - 0.05 * px, Y0 - 0.02 * pz, X1 + 0.05 * px, Y0 + 0.02 * pz], fill=c)
        if box_:
            d.rectangle([X0 - 0.10 * px, Y0 - 0.30 * pz, X1 + 0.10 * px, Y0 - 0.06 * pz], fill=(150, 148, 142))
            d.rectangle([X0 - 0.10 * px, Y0 - 0.09 * pz, X1 + 0.10 * px, Y0 - 0.05 * pz], fill=(92, 91, 88))

    def rect_(i, j, x0, x1, z0, z1, c, dark=True):
        q = [i * cw + x0 * px, (4 - j) * ch - z1 * pz, i * cw + x1 * px, (4 - j) * ch - z0 * pz]
        d.rectangle(q, fill=c)
        if dark:
            for e in (em, en):
                ImageDraw.Draw(e).rectangle(q, fill=(0, 0, 0))

    def ac(i, j, x, z):
        rect_(i, j, x, x + 0.80, z, z + 0.56, (206, 204, 196)); q = [i * cw + (x + 0.06) * px, (4 - j) * ch - (z + 0.52) * pz, i * cw + (x + 0.50) * px, (4 - j) * ch - (z + 0.04) * pz]
        d.ellipse(q, fill=(96, 97, 98)); rect_(i, j, x + 0.84, x + 0.90, z + 0.2, 2.9, (188, 184, 172), False)

    for j in range(4):
        for i in range(8):
            t = FACADE_BAYS[j][i]
            jx = (rng.random() - 0.5) * 0.7
            if t == "W":
                pane(j, i, 1.15 + jx, 0.92, 1.70, 1.08, box_=rng.random() < 0.6)
            elif t == "L":
                pane(j, i, 0.75, 0.80, 2.50, 1.30, split=3)
            elif t == "K":
                pane(j, i, 0.60 + jx * 0.4, 1.10, 1.15, 0.72); rect_(i, j, 2.3, 2.55, 1.9, 2.15, (158, 157, 152)); rect_(i, j, 2.36, 2.44, 0.0, 1.9, (178, 176, 168))
            elif t == "S":
                pane(j, i, 1.3, 1.35, 0.60, 0.60, split=1, glass="frost"); pane(j, i, 2.45, 1.50, 0.42, 0.45, split=1, glass="frost")
            elif t == "P":
                pane(j, i, 0.75, 0.95, 0.85, 1.05, split=1); pane(j, i, 2.35, 0.95, 0.85, 1.05, split=1)
            elif t == "T":
                pane(j, i, 1.75, 0.55, 0.50, 2.05, split=1); rect_(i, j, 1.75, 2.25, 1.55, 1.60, (150, 150, 148))
            elif t == "B":
                pane(j, i, 1.05, 0.15, 1.85, 1.90)
                rect_(i, j, 0.15, 3.85, -0.0, 0.16, (170, 169, 165))
                for q in range(34):                                             # rail with bars, the room shows between them
                    rect_(i, j, 0.17 + q * 0.108, 0.17 + q * 0.108 + 0.034, 0.16, 1.08, (176, 177, 175))
                rect_(i, j, 0.15, 3.85, 1.06, 1.13, (190, 191, 189))
                rect_(i, j, 0.35, 3.65, 1.66, 1.70, (150, 151, 150))            # laundry pole
                if rng.random() < 0.7:
                    cloth = [(206, 206, 202), (150, 166, 190), (212, 196, 176), (176, 120, 116), (120, 128, 120), (226, 214, 150)]
                    x = rng.uniform(0.45, 1.0)
                    while x < 3.2 and rng.random() < 0.85:
                        w = rng.uniform(0.28, 0.62); rect_(i, j, x, x + w, 1.64 - rng.uniform(0.35, 0.6), 1.64, cloth[int(rng.integers(len(cloth)))]); x += w + rng.uniform(0.05, 0.4)
            elif t == "G":
                rect_(i, j, 0.6, 3.4, 0.0, 2.25, (152, 153, 152))
                for q in range(26):
                    rect_(i, j, 0.6, 3.4, 0.06 + q * 0.085, 0.075 + q * 0.085, (128, 129, 128), False)
                rect_(i, j, 0.55, 3.45, 2.25, 2.55, (140, 140, 138))
            elif t == "E":
                rect_(i, j, 1.45, 2.40, 0.05, 2.10, (92, 72, 58)); rect_(i, j, 1.52, 1.72, 0.3, 1.9, (120, 118, 108)); rect_(i, j, 1.1, 2.75, 2.25, 2.36, (140, 138, 132))
                pane(j, i, 2.95, 1.2, 0.5, 0.7, split=1, glass="frost")
            if t in "XPKW" and rng.random() < 0.34:
                ac(i, j, 2.95, 0.12 if j == 0 else 0.25)
        y = (4 - j) * ch                                                         # joint between two storeys, drip line under it
        d.rectangle([0, y - 5, W, y - 1], fill=(150, 149, 145)); d.rectangle([0, y - ch, W, y - ch + 10], fill=(200, 199, 195))
    size = (W // S, H // S)
    save("Facade", img.resize(size, Image.LANCZOS), emission=em.resize(size, Image.LANCZOS))
    en.resize(size, Image.LANCZOS).save(os.path.join(TEX, "Bldg_Facade", "Bldg_Facade_EmissionNight.png"), optimize=True)


def tex_station_panel():
    """White metal facade panels of the station (W§5): 1.2 x 0.6 m panels with dark joints; covers 4 x 4 m."""
    rng = np.random.default_rng(122); n = 1024
    v = 0.90 + 0.03 * (fbm(n, 6, rng, 3) - 0.5)
    v *= 1 - 0.1 * streaks(n, rng, strength=0.6)
    xs = np.arange(n) / n * 4.0
    jx = (np.abs(((xs + 0.6) % 1.2) - 0.6) < 0.006)
    jy = (np.abs(((xs + 0.3) % 0.6) - 0.3) < 0.006)
    j = jx[None, :] | jy[:, None]
    v = np.where(j, 0.55, v)
    save("WhiteMetal", grey3(v), normal_from_height(np.where(j, 0.0, 1.0), 2.0))


ALL = [tex_curtainwall, tex_solar, tex_pilotis_floor, tex_earth, tex_backdrop_facade, tex_station_panel, tex_far_town]
