"""item_paper.py - what makes the papers of cafe_items.py look like paper (DECISIONS FR-378): the atlas is drawn at twice its layout size, and
the printed cells get a surface of their own: fibres, creases and crumples as light and shade, print worn off along the folds, thermal print in
rows of dots that fade in bands. Only numpy and PIL; called by cafe_items.atlas()."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

K = 2                       # pixels per layout unit


class Draw:
    """ImageDraw that takes layout units (cafe_items draws in a 1024 square) and draws K times as large."""

    def __init__(self, im):
        self.d = ImageDraw.Draw(im)

    @staticmethod
    def _p(xy):
        if len(xy) and isinstance(xy[0], (tuple, list)):
            return [(a * K, b * K) for a, b in xy]
        return [a * K for a in xy]

    def line(self, xy, fill=None, width=1, joint=None):
        self.d.line(self._p(xy), fill=fill, width=max(1, int(round(width * K))), joint=joint)

    def rectangle(self, xy, fill=None, outline=None, width=1):
        self.d.rectangle(self._p(xy), fill=fill, outline=outline, width=max(1, int(round(width * K))))

    def ellipse(self, xy, fill=None, outline=None, width=1):
        self.d.ellipse(self._p(xy), fill=fill, outline=outline, width=max(1, int(round(width * K))))

    def arc(self, xy, a, b, fill=None, width=1):
        self.d.arc(self._p(xy), a, b, fill=fill, width=max(1, int(round(width * K))))

    def polygon(self, xy, fill=None, outline=None):
        self.d.polygon(self._p(xy), fill=fill, outline=outline)

    def text(self, xy, s, font=None, fill=None, anchor=None):
        self.d.text((xy[0] * K, xy[1] * K), s, font=font.font_variant(size=int(round(font.size * K))), fill=fill, anchor=anchor)

    def textbbox(self, xy, s, font=None, anchor=None):
        return self.d.textbbox(xy, s, font=font, anchor=anchor)

    def textlength(self, s, font=None):
        return self.d.textlength(s, font=font)


def noise(h, w, cell, rng, octaves=1):
    """Smooth noise in -1..1 with cells of `cell` pixels."""
    out = np.zeros((h, w), np.float32); amp, tot = 1.0, 0.0
    for o in range(octaves):
        c = max(2.0, cell / 2 ** o)
        g = rng.random((int(h / c) + 3, int(w / c) + 3)).astype(np.float32) * 2 - 1
        out += amp * np.asarray(Image.fromarray(g, "F").resize((w, h), Image.BICUBIC)); tot += amp; amp *= 0.5
    return out / tot


def fibres(h, w, rng):
    """Fine grain of a sheet: short hairs lying mostly along the paper."""
    a = rng.normal(size=(h, w)).astype(np.float32)
    long_ = soft(a, 1.0) * 1.6
    streak = (np.roll(a, 1, 1) + a + np.roll(a, -1, 1) + np.roll(a, 2, 1) + np.roll(a, -2, 1)) / 2.3
    return 0.55 * streak + 0.9 * long_


def crumple(h, w, rng, folds):
    """Height of a sheet that was crushed and smoothed again: folds run across it, each only part of the way, and leave flat pieces between."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); z = np.zeros((h, w), np.float32)
    for _ in range(folds):
        a = rng.random() * np.pi; nx, ny = np.cos(a), np.sin(a); px, py = rng.random() * w, rng.random() * h
        d = (xx - px) * nx + (yy - py) * ny + noise(h, w, 120, rng) * 5; along = -(xx - px) * ny + (yy - py) * nx
        reach = 60 + rng.random() * 260
        z += np.abs(d) * np.exp(-np.abs(d) / 110.0) * np.clip(1.4 - np.abs(along) / reach, 0, 1) * rng.choice((-1, 1)) * (0.10 + 0.22 * rng.random())
    return z


def light(z, strength):
    """Shade of a height field lit from the upper left, 1 = flat."""
    gy, gx = np.gradient(z.astype(np.float32))
    s = -(gx * 0.62 + gy * 0.78) * strength
    return 1.0 + np.tanh(s) * 0.24


def soft(a, r):
    """Gaussian blur of a field, edges repeated."""
    n = int(3 * r) + 1; k = np.exp(-0.5 * (np.arange(-n, n + 1) / r) ** 2); k = (k / k.sum()).astype(np.float32)
    for axis in (0, 1):
        q = np.pad(a, [(n, n) if i == axis else (0, 0) for i in (0, 1)], "edge"); out = 0.0
        for i, v in enumerate(k):
            out = out + v * (q[i:i + a.shape[0]] if axis == 0 else q[:, i:i + a.shape[1]])
        a = out
    return a.astype(np.float32)


def finish(im, cell, kind, rng):
    """Turns the flat print in one atlas cell into a worn sheet. kind: notice (folded in four), slip (pad paper), receipt (crushed thermal
    paper), taxi (fresh thermal paper), plain."""
    x0, y0, x1, y1 = (v * K for v in cell); w, h = x1 - x0, y1 - y0
    a = np.asarray(im.crop((x0, y0, x1, y1))).astype(np.float32); paper = np.median(a.reshape(-1, 3), axis=0)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    ink = np.clip((paper.mean() - a.mean(2)) / 120.0, 0, 1)
    shade = 1.0 + fibres(h, w, rng) * (0.006 if kind in ("receipt", "taxi") else 0.012) + noise(h, w, 180, rng, 3) * 0.02
    worn = np.zeros((h, w), np.float32)
    if kind in ("receipt", "taxi"):                                         # thermal print: rows of dots, darker and lighter bands, a weak column
        rows = 0.10 * ((yy.astype(int) % 3) == 0) + 0.10 * np.clip(noise(h, 1, 34, rng, 2), 0, 1) + 0.26 * np.clip(noise(h, 1, 240, rng), 0, 1)
        col = 0.35 * np.exp(-((xx - w * 0.31) / 3.0) ** 2) + 0.18 * np.clip(noise(1, w, 90, rng), 0, 1)
        worn += rows + col + 0.10 * np.clip(noise(h, w, 5, rng), 0, 1)
    if kind == "notice":                                                    # folded twice: each quarter leans its own way, the print cracked along the folds
        mx, my = w * 0.5, h * 0.5
        for d, n, other in ((np.abs(xx - mx - noise(h, 1, 60, rng) * 1.2), h, yy), (np.abs(yy - my - noise(1, w, 60, rng) * 1.2), w, xx)):
            rough = 0.55 + 0.45 * noise(h, w, 9, rng, 2)
            worn += np.clip(1.25 - d / (3.2 * rough + 1.6), 0, 1) * 0.9
            shade += np.exp(-(d / 3.0) ** 2) * 0.05 - np.exp(-((d - 7) / 6.0) ** 2) * 0.05
        lean = np.where(xx < mx, -1, 1) * 0.020 * np.clip(1 - np.abs(xx - mx) / (w * 0.42), 0, 1) + np.where(yy < my, -1, 1) * 0.022 * np.clip(1 - np.abs(yy - my) / (h * 0.36), 0, 1)
        shade += lean; shade *= light(soft(noise(h, w, 210, rng, 2) * 16, 6), 0.7)
    if kind == "slip":
        shade *= light(soft(noise(h, w, 260, rng, 2) * 16, 8), 0.7)
        c = (w - xx) + (h - yy)                                             # a corner that was bent over once
        shade += np.exp(-((c - 86) / 3.0) ** 2) * 0.07 - np.exp(-((c - 96) / 7.0) ** 2) * 0.07 - 0.025 * (c < 86)
        worn += np.clip(1 - np.abs(c - 86) / 5.0, 0, 1) * 0.6
    if kind == "receipt":                                                   # "a crumpled receipt"
        z = soft(crumple(h, w, rng, 34), 1.2); shade *= light(z, 0.9)
        gy, gx = np.gradient(z); ridge = soft(np.hypot(*np.gradient(np.hypot(gx, gy))), 1.0)
        worn += np.clip(ridge * 9.0 - 0.3, 0, 0.8)
    if kind == "taxi":
        shade *= light(soft(noise(h, w, 320, rng) * 20, 10), 0.6)
    if kind == "plain":
        shade *= light(soft(noise(h, w, 200, rng, 2) * 14, 6), 0.7)
    edge = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy))
    tint = np.exp(-edge / 22.0)[..., None] * np.array((0.035, 0.055, 0.11), np.float32) * (0.35 if kind in ("receipt", "taxi") else 1.0)
    k = np.clip(worn, 0, 0.92)[..., None] * ink[..., None]                  # worn print shows the paper again
    out = (a * (1 - k) + (paper * 1.01)[None, None, :] * k) * shade[..., None] * (1 - tint)
    im.paste(Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)), (x0, y0))


def rubbed(im, box, text, font, col, rng):
    """Thermal print that a thumb has gone over: one sees that figures stood there, not which."""
    x0, y0, x1, y1 = (int(v * K) for v in box); w, h = x1 - x0, y1 - y0
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).text((w - 2, h / 2), text, font=font.font_variant(size=int(font.size * K)), fill=255, anchor="rm")
    b = np.asarray(m.filter(ImageFilter.GaussianBlur(3.4))).astype(np.float32) / 255.0
    q = np.pad(b, ((0, 0), (16, 16))); sm = sum(q[:, 16 + s:16 + s + w] for s in range(-15, 16, 3)) / 11.0       # drawn sideways
    keep = 0.72 + 0.4 * noise(h, w, 26, rng, 2)
    al = np.clip((0.18 * b + 1.15 * sm) * keep, 0, 0.6)[..., None]
    base = np.asarray(im.crop((x0, y0, x1, y1))).astype(np.float32)
    im.paste(Image.fromarray(np.clip(base * (1 - al) + np.array(col, np.float32) * al, 0, 255).astype(np.uint8)), (x0, y0))
