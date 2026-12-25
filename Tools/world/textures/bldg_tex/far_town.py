"""far_town.py - the one picture of the far town (owner: buildings; material in blender/bldg/backdrop.py, places in blender/backdrop_cells.py): windows with what hangs behind
them, doors, shop fronts, balcony fronts, walls and roofs, all drawn here from sizes measured on photographs (research/F6_F9_F11_blocks_stations_far.md).

Colour, alpha: 1 = takes the paint of the house (vertex colour), about 0.5 = has its own colour, 0 = glass. Emission: the same openings with the lamp on behind them, of a neutral
white: the hue and the strength of every single window come from the vertex colour (Shaders/IwFarTown.shader)."""
import os
import sys

import numpy as np
from PIL import Image

from .common import REPO, TEX, log

sys.path.insert(0, os.path.join(REPO, "Tools", "world", "blender"))
import backdrop_cells as bc  # noqa: E402

SS = 4                      # samples per pixel and direction
TINT, OWN, GLASS = 1.0, 0.5, 0.0


# ------------------------------------------------------------------------------------------------ small tools
def _ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def _noise(shape, cy, cx, rng):
    """Value noise 0..1 on any rectangle, cy x cx cells, smooth."""
    cy, cx = max(1, int(round(cy))), max(1, int(round(cx))); g = rng.random((cy + 1, cx + 1))
    y = np.linspace(0, cy, shape[0], endpoint=False); x = np.linspace(0, cx, shape[1], endpoint=False); i, j = y.astype(int), x.astype(int)
    fy = (y - i)[:, None]; fx = (x - j)[None]; fy = fy * fy * (3 - 2 * fy); fx = fx * fx * (3 - 2 * fx)
    return (g[i][:, j] * (1 - fx) + g[i][:, j + 1] * fx) * (1 - fy) + (g[i + 1][:, j] * (1 - fx) + g[i + 1][:, j + 1] * fx) * fy


def _cloud(shape, cell, rng, n=4, px=bc.WPX):
    """Several octaves; cell = size of the largest blots in metres (height, width)."""
    out = 0; amp = 1.0; tot = 0
    for k in range(n):
        out = out + amp * _noise(shape, shape[0] / px / cell[0] * 2 ** k, shape[1] / px / cell[1] * 2 ** k, rng); tot += amp; amp *= 0.55
    return out / tot


class _Pane:
    """One opening in the making: X to the right, Y up in metres; c = own colour or grey for the paint, a = alpha, e = light with the lamp on."""

    def __init__(self, w, h, rng):
        n, m = round(w * bc.PX) * SS, round(h * bc.PX) * SS; self.w, self.h, self.r = w, h, rng
        self.X = np.tile((np.arange(n) + 0.5) / (bc.PX * SS), (m, 1)); self.Y = np.tile((h - (np.arange(m) + 0.5) / (bc.PX * SS))[:, None], (1, n))
        self.c = np.zeros((m, n, 3)); self.a = np.full((m, n), OWN); self.e = np.zeros((m, n, 3))

    def box(self, x0, x1, y0, y1):
        return (self.X >= x0) & (self.X < x1) & (self.Y >= y0) & (self.Y < y1)

    def put(self, m, c=None, a=None, e=None):
        c = None if c is None else (np.asarray(c)[m] if np.ndim(c) == 3 else np.broadcast_to(np.atleast_1d(c)[..., :3] if np.ndim(c) else c, (3,)))
        if c is not None:
            self.c[m] = c
        if a is not None:
            self.a[m] = a
        if e is not None:
            self.e[m] = np.asarray(e)[m] if np.ndim(e) == 3 else e

    def shade(self, k):
        self.c *= k[..., None] if np.ndim(k) else k

    def done(self):
        q = lambda v: v.reshape(v.shape[0] // SS, SS, v.shape[1] // SS, SS, -1).mean((1, 3))
        return np.concatenate([q(self.c), q(self.a[..., None])], -1), q(self.e)


# ------------------------------------------------------------------------------------------------ what hangs and stands behind a pane
CLOTH = ((0.62, 0.55, 0.42), (0.70, 0.66, 0.56), (0.42, 0.40, 0.28), (0.50, 0.38, 0.31), (0.32, 0.38, 0.46), (0.60, 0.48, 0.34), (0.55, 0.52, 0.50), (0.38, 0.43, 0.35), (0.66, 0.50, 0.46), (0.46, 0.36, 0.26))


def _folds(p, pitch, depth, rng, wave=0.35):
    """Brightness of a hanging cloth: folds that swing a little and get deeper towards the hem."""
    x = p.X + 0.012 * np.sin(p.Y * 2.3 + rng.uniform(0, 6)); ph = rng.uniform(0, 6.28)
    f = np.sin(x * 6.2832 / pitch + ph + wave * np.sin(x * 6.2832 / (pitch * 3.7) + 1.3)) + 0.45 * np.sin(x * 6.2832 / (pitch * 0.53) + 2 * ph)
    return 1 - depth * (0.5 - 0.34 * f) * (0.75 + 0.35 * (1 - p.Y / p.h))


def _dark_room(p, rng, floor):
    """The unlit room: near-black, a paler ceiling, the end of a cupboard, the edge of a door that lets some light in."""
    v = 0.030 + 0.020 * _ss(0.6 * p.h, p.h, p.Y); c = np.stack([v * 1.0, v * 1.0, v * 1.04], -1)
    if rng.random() < 0.6:
        x = rng.uniform(0.1, 0.7) * p.w; c[p.box(x, x + rng.uniform(0.3, 0.6), 0, rng.uniform(0.35, 0.8) * p.h)] = np.array((0.062, 0.050, 0.040)) * rng.uniform(0.7, 1.3)
    if rng.random() < 0.35:
        x = rng.uniform(0.1, 0.85) * p.w; c[p.box(x, x + 0.10, 0.1 * p.h, 0.85 * p.h)] = (0.10, 0.10, 0.095)
    return c


def _lit_room(p, rng, floor):
    """The same room with its lamp on: wall and ceiling brightest near the round lamp, a cupboard, a picture, the top of a chair."""
    lx, ly = rng.uniform(0.3, 0.7) * p.w, p.h * (0.98 if floor else 1.05); d = np.hypot(p.X - lx, (p.Y - ly) * 1.15)
    v = 0.30 + 0.46 * np.exp(-d * 1.15); e = np.stack([v, v * 0.95, v * 0.86], -1)
    for _ in range(rng.integers(1, 4)):
        x, w = rng.uniform(-0.1, 0.85) * p.w, rng.uniform(0.25, 0.7); y0 = 0 if rng.random() < 0.65 else rng.uniform(0.45, 0.6) * p.h; m = p.box(x, x + w, y0, y0 + rng.uniform(0.2, 0.5) * p.h)
        e[m] *= np.array((1.0, 0.86, 0.68)) * rng.uniform(0.35, 0.75)
    m = np.hypot(p.X - lx, (p.Y - ly + 0.14) * 2.6) < 0.23; e[m] = (1.0, 0.97, 0.90)
    return e


def _behind(p, kind, rng, floor=False):
    """Fills the pane with what is seen through it, by day (c, a) and with the lamp on (e)."""
    X, Y, w, h = p.X, p.Y, p.w, p.h; c, e = _dark_room(p, rng, floor), _lit_room(p, rng, floor); a = np.full(X.shape, GLASS)
    cloth = np.array(CLOTH[rng.integers(len(CLOTH))]) * rng.uniform(0.85, 1.15); pale = np.array((0.93, 0.92, 0.88))

    def hang(m, col, f, thick, top=1.0):
        """Cloth over the mask m: thick = how little of the lamp comes through."""
        glow = np.exp(-np.hypot((X - 0.5 * w) / w * 1.1, (Y - 0.72 * h) / h) * 1.5); day = col * (f * (0.72 + 0.25 * Y / h) * top)[..., None]
        c[m] = day[m]; a[m] = 0.28; col2 = col / max(col.max(), 1e-3); lit = col2 ** 1.4 * ((0.30 + 0.75 * glow) * (1 - thick) * (0.45 + 0.55 * f ** 2))[..., None]; e[m] = lit[m]
    if kind in ("lace", "drape", "half"):                                     # lace over the whole window
        f = _folds(p, rng.uniform(0.05, 0.07), 0.34, rng); m = np.ones(X.shape, bool)
        if kind == "half" or rng.random() < 0.25:                             # one side is drawn back
            x = rng.uniform(0.35, 0.65) * w; m = X < x if rng.random() < 0.5 else X > x
        see = 0.30 * e
        day0 = 0.22 * c.copy(); hang(m, pale * 0.56, f, 0.18); c[m] += day0[m]; e[m] = 0.78 * e[m] + see[m]
    if kind in ("drape", "half", "open"):                                     # heavy curtains at the sides
        f = _folds(p, rng.uniform(0.09, 0.13), 0.62, rng); l, r = rng.uniform(0.10, 0.30) * w, rng.uniform(0.10, 0.30) * w
        if rng.random() < 0.4:
            l = rng.uniform(0.02, 0.05) * w if rng.random() < 0.5 else 0.48 * w
        sway = 0.03 * np.sin(Y * 2 + rng.uniform(0, 6)); hang((X < l + sway) | (X > w - r + sway), cloth, f, 0.45)
    if kind == "closed":
        f = _folds(p, rng.uniform(0.09, 0.14), 0.60, rng); mid = rng.uniform(0.40, 0.60) * w; gap = rng.choice([0.0, 0.0, 0.012, 0.03, 0.06])
        hang((np.abs(X - mid - 0.015 * np.sin(Y * 3)) >= gap) & (Y < h - 0.02), cloth, f, 0.40)
    if kind == "shoji":                                                       # paper screens: laths 0.24 x 0.30 m
        v = 0.66 * (0.80 + 0.2 * Y / h); lath = (np.abs((X / 0.225 + 0.5) % 1 - 0.5) < 0.045) | (np.abs((Y / 0.29 + 0.5) % 1 - 0.5) < 0.035) | (np.abs(X - w / 2) < 0.03); glow = np.exp(-np.hypot((X - 0.45 * w) / w, (Y - 0.7 * h) / h) * 1.3)
        c = np.stack([v, v * 0.97, v * 0.88], -1); c[lath] *= 0.72; a[:] = 0.28; e = np.stack([0.95 * glow, 0.84 * glow, 0.62 * glow], -1); e[lath] *= 0.45
        if rng.random() < 0.3:
            m = p.box(rng.uniform(0.1, 0.7) * w, w * 0.9, 0.29, 0.55); c[m] *= 0.93
    if kind in ("blind", "blindlow"):                                         # slats 25 mm, up to a height
        y0 = 0.0 if kind == "blind" else rng.uniform(0.25, 0.55) * h; m = Y > y0; s = (Y / 0.05) % 1; f = 0.62 + 0.38 * s; col = np.array(((0.74, 0.74, 0.71), (0.62, 0.56, 0.46), (0.45, 0.47, 0.50))[rng.integers(3)])
        c[m] = (col * (0.80 * f)[..., None])[m]; a[m] = 0.28; e[m] = (e * (0.30 + 0.35 * s)[..., None])[m]; c[np.abs(Y - y0) < 0.014] = col * 0.7
    if kind == "roller":
        y0 = rng.uniform(0.05, 0.6) * h; m = Y > y0; hang(m, np.array(((0.80, 0.76, 0.66), (0.66, 0.68, 0.64), (0.72, 0.62, 0.50))[rng.integers(3)]), np.full(X.shape, 0.92), 0.35); c[np.abs(Y - y0) < 0.012] = 0.3
    if kind == "frost":                                                       # clouded glass: bottles on the sill, a towel, nothing sharp
        n = _cloud(X.shape, (0.35, 0.35), rng, 3, bc.PX * SS); v = 0.30 + 0.12 * n + 0.05 * Y / h; g = 0.62 + 0.34 * np.exp(-np.hypot((X - rng.uniform(0.3, 0.7) * w) / w, (Y - 0.75 * h) / h) * 2.0) * (0.8 + 0.4 * n)
        for _ in range(rng.integers(1, 6)):
            x, q = rng.uniform(0.1, 0.9) * w, rng.uniform(0.10, 0.30); k = np.exp(-((X - x) / 0.035) ** 2) * (1 - _ss(q - 0.03, q + 0.05, Y)); t = np.array(((0.25, 0.42, 0.55), (0.65, 0.35, 0.30), (0.70, 0.66, 0.50), (0.35, 0.50, 0.35))[rng.integers(4)])
            v = v * (1 - 0.35 * k); g = g * (1 - 0.4 * k)
        c = np.stack([v * 0.95, v, v * 0.99], -1); e = np.stack([g, g * 0.97, g * 0.88], -1); a[:] = 0.22
    if floor or kind in ("lace", "half", "open", "frost"):                    # things before the curtain: a pot, a box, a row of plush, all low
        for _ in range(rng.integers(0, 3)):
            x, q, z = rng.uniform(0.06, 0.8) * w, rng.uniform(0.08, 0.26), rng.uniform(0.10, 0.34); m = p.box(x, x + q, 0, z); col = np.array(((0.20, 0.17, 0.14), (0.42, 0.36, 0.28), (0.14, 0.18, 0.12), (0.34, 0.34, 0.34))[rng.integers(4)]); c[m] = col * 0.7; a[m] = 0.25; e[m] = col * 0.30
    p.c, p.a, p.e = c, a, e


def _sashes(p, rng, xs, fr=0.045, st=0.036, screen=True, bars=None, rail=0.055):
    """Frame of the paint (vertex colour) and the sashes between the lines xs; every other one runs in the outer track."""
    X, Y, w, h = p.X, p.Y, p.w, p.h; e = np.minimum(np.minimum(X, w - X), np.minimum(Y, h - Y))
    if screen and rng.random() < 0.6 and len(xs) > 2:                        # insect screen before one sash
        k = rng.integers(len(xs) - 1); m = p.box(xs[k], xs[k + 1], 0, h); p.c[m] = p.c[m] * 0.66 + 0.045; p.a[m] = np.maximum(p.a[m], 0.33); p.e[m] *= 0.72
    sh = 1 - 0.50 * (1 - _ss(0.02, 0.17, h - Y)) - 0.18 * (1 - _ss(0.02, 0.10, X)); p.c *= sh[..., None]                                     # the shade of the reveal and of the frame on the pane
    f = np.zeros(X.shape, bool); v = np.full(X.shape, 0.86)
    for i, x in enumerate(xs[1:-1]):
        m = np.abs(X - x) < st; f |= m; v[m] = np.where((X[m] - x) < (0.012 if i % 2 == 0 else -0.012), 0.92, 0.60)
    for i in range(len(xs) - 1):
        y1 = rail + 0.012 * (i % 2); m = p.box(xs[i], xs[i + 1], 0, y1); f |= m; v[m] = 0.84 - 0.10 * (i % 2)
    if bars:
        for y in bars:
            m = np.abs(Y - y) < 0.02; f |= m; v[m] = 0.80
    m = e < fr; f |= m; v[m] = 0.92; m = (h - Y) < fr; v[m] = 0.62; m = (Y < fr); v[m] = 1.0; m = (Y < fr) & (Y > fr - 0.012); v[m] = 0.55
    p.c[f] = v[f][:, None]; p.a[f] = TINT; p.e[f] = 0; m = e < 0.010; p.c[m] = 0.30


def _grille(p, rng, kind):
    """Bars before a small window: upright, or a lattice."""
    X, Y = p.X, p.Y; q = 0.105; m = np.abs((X / q + 0.5) % 1 - 0.5) < 0.085
    if kind == "cross":
        m |= np.abs((Y / 0.16 + 0.5) % 1 - 0.5) < 0.05
    s = np.roll(m, SS * 2, 1); p.c[s] *= 0.6; p.c[m] = 0.80; p.a[m] = TINT; p.e[m] = 0.015


# ------------------------------------------------------------------------------------------------ the openings
def _window(kind, i, w, h, rng):
    p = _Pane(w, h, rng); floor = h > 1.9
    if kind == "sash":
        what = ("lace", "drape", "closed", "half", "frost", "shoji", "lace", "open", "closed", "blind", "drape", "lace", "roller", "closed", "half", "lace", "blindlow", "drape")[i]; _behind(p, what, rng); _sashes(p, rng, (0, w * 0.5, w))
        if i in (4, 10):
            _grille(p, rng, "bars")
    elif kind == "wide":
        _behind(p, ("lace", "drape", "closed", "blind", "half")[i], rng); _sashes(p, rng, (0, w * 0.25, w * 0.5, w * 0.75, w))
    elif kind == "floor":
        what = ("lace", "drape", "closed", "half", "lace", "drape", "shoji", "open", "closed", "lace", "blind", "drape", "half", "closed", "lace", "roller")[i]; _behind(p, what, rng, True); _sashes(p, rng, (0, w * 0.5, w), rail=0.10, bars=(0.75,) if i in (6, 11) else None)
    elif kind == "floor4":
        _behind(p, ("lace", "drape", "closed", "half", "drape", "lace")[i], rng, True); _sashes(p, rng, (0, w * 0.25, w * 0.5, w * 0.75, w), rail=0.10)
    elif kind == "case":
        _behind(p, ("lace", "closed", "roller", "frost", "drape", "open", "blind")[i], rng); _sashes(p, rng, (0, w), fr=0.055, screen=False, bars=(0.5 * h,) if i in (3, 5) else None)
    elif kind == "slit":
        _behind(p, ("frost", "lace", "frost", "roller", "open")[i], rng); _sashes(p, rng, (0, w), fr=0.042, screen=False)
    elif kind == "small":
        _behind(p, ("frost", "lace", "frost", "closed", "blindlow", "frost", "lace", "frost", "open")[i], rng); _sashes(p, rng, (0, w * 0.5, w) if i % 3 else (0, w), fr=0.040, st=0.028, screen=False)
        if i in (0, 3, 5):
            _grille(p, rng, "bars" if i else "cross")
    elif kind == "bath":
        _behind(p, "frost", rng)
        if i in (1, 4):                                                       # glass louvres
            s = (p.Y / 0.09) % 1; p.c *= (0.62 + 0.5 * s)[..., None]; p.e *= (0.75 + 0.25 * s)[..., None]; _sashes(p, rng, (0, w), fr=0.045, screen=False)
        else:
            _sashes(p, rng, (0, w * 0.5, w) if i % 2 else (0, w), fr=0.040, st=0.026, screen=False)
    elif kind == "office":
        _behind(p, ("blind", "blindlow", "open", "blind", "roller", "blindlow", "open")[i], rng); t = p.e.max(-1) > 0; tubes = (p.Y > h * 0.80) & (p.Y < h * 0.86) & (np.abs((p.X / 0.9) % 1 - 0.5) < 0.42)
        p.e[t] = p.e[t] * 0.9; p.e[tubes & (p.a == GLASS)] = 1.0; _sashes(p, rng, (0, w * 0.5, w), screen=False)
    return p


def _shut(p, rng, ribs=0.105):
    """Closed storm shutters: boards of ribbed sheet between two rails, the paint of the house."""
    X, Y, w, h = p.X, p.Y, p.w, p.h; s = (X / ribs) % 1; v = 0.80 + 0.12 * _ss(0.05, 0.25, s) - 0.16 * _ss(0.75, 0.95, s); v = v * (0.93 + 0.14 * _cloud(X.shape, (0.8, 0.5), rng, 3, bc.PX * SS))
    v[np.abs(X - w / 2) < 0.012] *= 0.55; v[(Y < 0.05) | (Y > h - 0.05)] *= 0.86; v[h - Y < 0.02] = 0.35; v[np.minimum(X, w - X) < 0.012] = 0.35; v *= 1 - 0.25 * (1 - _ss(0.02, 0.15, h - Y)); p.c[:] = v[..., None]; p.a[:] = TINT


def _door(kind, i, w, h, rng):
    p = _Pane(w, h, rng); X, Y = p.X, p.Y; p.c[:] = 0.90; p.a[:] = TINT; fr = 0.045
    if kind == "door":
        n = _cloud(X.shape, (0.9, 0.9), rng, 3, bc.PX * SS); p.c[:] = (0.80 + 0.12 * n)[..., None]
        if i in (1, 3):                                                       # panels
            for y0, y1 in ((0.25, 0.85), (1.0, 1.8)):
                b = p.box(0.17, w - 0.17, y0, y1) & ~p.box(0.19, w - 0.19, y0 + 0.02, y1 - 0.02); p.c[b] *= 0.62
        if i in (2, 4):
            m = p.box(0.14, 0.24, 0.7, 1.75); p.c[m] = 0.33; p.a[m] = 0.2; p.e[m] = 0.62
        m = p.box(0.28, w - 0.28, 0.92, 0.98); p.c[m] = (0.30, 0.30, 0.31); p.a[m] = OWN                                                     # letter slot
        m = p.box(w - 0.15, w - 0.09, 0.95, 1.12); p.c[m] = 0.62; p.a[m] = OWN; p.c[p.box(0, w, 0, 0.10)] *= 0.72
    elif kind == "entry":
        x1 = w - 0.42 if i % 2 else w - 0.36; n = _cloud(X.shape, (0.5, 0.25), rng, 3, bc.PX * SS); grain = 0.80 + 0.10 * np.sin(X * 95 + 3 * n) * n + 0.10 * n; p.c[:] = grain[..., None]
        side = p.box(x1 + 0.04, w - fr, 0.10, h - fr)                         # clouded side light
        p.c[side] = 0.36; p.a[side] = 0.2; g = (0.55 + 0.35 * _ss(0.8, 2.0, Y)); p.e[side] = np.stack([g, g * 0.95, g * 0.85], -1)[side]
        if i in (0, 3, 4):
            m = p.box(0.40, 0.52, 0.45, 1.95); p.c[m] = 0.32; p.a[m] = 0.2; p.e[m] = 0.60
        if i in (1, 5):
            for y in np.arange(0.4, 2.0, 0.3):
                m = np.abs(Y - y) < 0.008; p.c[m & (X < x1)] *= 0.6
        if i == 2:
            for k in range(3):
                m = p.box(0.30, 0.62, 0.55 + k * 0.5, 0.88 + k * 0.5); p.c[m] = 0.33; p.a[m] = 0.2; p.e[m] = 0.55
        m = p.box(x1 - 0.13, x1 - 0.08, 0.75, 1.35); p.c[m] = 0.55; p.a[m] = OWN; f = (np.minimum(X, w - X) < fr) | (Y > h - fr) | (np.abs(X - x1 - 0.01) < 0.03); p.c[f] = 0.70
        p.c[p.box(0, w, 0, 0.06)] = 0.45; p.c *= (1 - 0.45 * (1 - _ss(0.0, 0.30, h - Y)))[..., None]
    elif kind == "lattice":
        s = np.abs((X / 0.062 + 0.5) % 1 - 0.5) < (0.24 if i else 0.17); v = 0.30 * (0.8 + 0.2 * Y / h); p.c[:] = np.stack([v * 1.0, v * 1.0, v * 0.95], -1); p.a[:] = 0.3; g = 0.42 + 0.32 * _ss(0.6, 2.0, Y); p.e[:] = np.stack([g, g * 0.93, g * 0.80], -1)
        f = s | (np.minimum(X, w - X) < 0.05) | (Y > h - 0.05) | (np.abs(X - w / 2) < 0.045) | (Y < (0.42 if i != 1 else 0.12)) | (np.abs(Y - 1.55) < 0.02) | (np.abs(Y - 0.95) < 0.02 * (i > 0)); p.c[f] = 0.78; p.a[f] = TINT; p.e[f] = 0; p.c[np.abs(X - w / 2) < 0.006] = 0.3
        p.c *= (1 - 0.45 * (1 - _ss(0.0, 0.30, h - Y)))[..., None]
    elif kind == "garage":
        s = (Y / 0.075) % 1; v = 0.84 - 0.30 * _ss(0.72, 0.95, s) + 0.08 * _ss(0.0, 0.3, s); v = v * (0.90 + 0.18 * _cloud(X.shape, (0.7, 0.4), rng, 3, bc.PX * SS))
        for x, q, k in [(rng.uniform(0, w), rng.uniform(0.1, 0.5), rng.uniform(0.80, 0.95)) for _ in range(5)]:
            v[(np.abs(X - x) < q / 2) & (Y < rng.uniform(0.3, 1.2))] *= k
        v[Y < 0.09] *= 0.70; v[np.minimum(X, w - X) < 0.05] *= 0.72; v[h - Y < 0.03] *= 0.4; v *= 1 - 0.35 * (1 - _ss(0.0, 0.25, h - Y)); p.c[:] = v[..., None]; m = p.box(w / 2 - 0.1, w / 2 + 0.1, 0.05, 0.09); p.c[m] = 0.2
    return p


def _shop(i, w, h, rng):
    """Shop or office front between two posts: low sill, panes, a door; blank sheets on the glass, shelves or a blind behind it."""
    p = _Pane(w, h, rng); X, Y = p.X, p.Y; v = 0.045 + 0.03 * Y / h; p.c[:] = v[..., None]; p.a[:] = GLASS; g = 0.42 + 0.35 * _ss(1.2, h, Y); p.e[:] = np.stack([g, g * 0.97, g * 0.90], -1)
    if i in (0, 3, 5):                                                        # shelves with goods
        for y in np.arange(0.35, 1.7, 0.36):
            x = 0.1
            while x < w - 0.2:
                q = rng.uniform(0.05, 0.16); t = rng.uniform(0.12, 0.28); m = p.box(x, x + q, y, y + t); col = rng.uniform(0.25, 0.75) * (1 + 0.45 * (rng.random(3) - 0.5) * (rng.random() < 0.7)) * np.array((1.05, 1.0, 0.88)); p.c[m] = col * 0.20; p.e[m] = col * 0.62; x += q + 0.01
            m = np.abs(Y - y) < 0.015; p.e[m] = 0.6; p.c[m] = 0.12
    if i in (1, 4):                                                           # a blind before the office
        y0 = 0.8 if i == 1 else 0.0; m = Y > y0; s = (Y / 0.05) % 1; p.c[m] = (np.array((0.60, 0.60, 0.56)) * (0.62 + 0.38 * s)[..., None])[m]; p.a[m] = 0.28; p.e[m] *= (0.30 + 0.35 * s)[m][:, None]
    if i == 2:                                                                # closed curtain of a shop that is no shop any more
        f = _folds(p, 0.16, 0.6, rng); m = Y < 2.0; p.c[m] = (np.array((0.62, 0.58, 0.48)) * (0.8 * f)[..., None])[m]; p.a[m] = 0.28; p.e[m] = (np.array((0.85, 0.72, 0.50)) * (0.40 * f ** 2)[..., None])[m]
    for _ in range(rng.integers(0, 4)):                                       # blank sheets
        x, y = rng.uniform(0.1, w - 0.6), rng.uniform(0.7, 1.4); q = rng.uniform(0.2, 0.42); m = p.box(x, x + q, y, y + q * 1.4); col = np.array(((0.82, 0.80, 0.74), (0.75, 0.62, 0.40), (0.55, 0.66, 0.72))[rng.integers(3)]); p.c[m] = col * 0.8; p.a[m] = 0.3; p.e[m] = col * 0.25
    tubes = p.box(0.2, w - 0.2, h - 0.52, h - 0.46); p.e[tubes & (p.a == GLASS)] = 1.0; p.c *= (1 - 0.55 * (1 - _ss(0.0, 0.35, h - Y)))[..., None]
    f = (np.minimum(X, w - X) < 0.05) | (Y > h - 0.06) | (Y < 0.16) | (np.abs(Y - 2.02) < 0.028); door = 0.92 if i % 2 else 1.8
    for x in (door - 0.88, door, door + 0.88):
        if 0.1 < x < w - 0.1:
            f |= np.abs(X - x) < 0.034
    p.c[f] = 0.82; p.a[f] = TINT; p.e[f] = 0; m = p.box(door - 0.80, door - 0.76, 0.8, 1.3); p.c[m] = 0.6; p.a[m] = OWN
    return p


def _front(kind, i, w, h, rng):
    """Balcony fronts (they repeat along the balcony: left and right edge match)."""
    p = _Pane(w, h, rng); X, Y = p.X, p.Y; p.a[:] = TINT; cap = Y > h - 0.06
    if kind == "bars":                                                        # upright bars, between them the shade of the balcony
        q = 0.114 if i == 0 else 0.16; s = np.abs((X / q) % 1 - 0.5) < (0.16 if i == 0 else 0.13); p.c[:] = np.array((0.13, 0.13, 0.14)) * (0.7 + 0.8 * (Y / h))[..., None]; p.a[:] = OWN; m = s | (np.abs(Y - 0.10) < 0.025) | cap; p.c[m] = 0.86; p.a[m] = TINT
    elif i == 0:                                                              # aluminium boards, one gap between two
        s = (Y / 0.155) % 1; p.c[:] = (0.86 - 0.10 * s)[..., None]; m = s < 0.13; p.c[m] = 0.10; p.a[m] = OWN
    elif i == 1:                                                              # clouded panes in posts
        n = _cloud(X.shape, (0.6, 0.8), rng, 3, bc.PX * SS); v = 0.46 + 0.10 * n + 0.10 * Y / h; p.c[:] = np.stack([v * 0.95, v, v * 1.0], -1); p.a[:] = 0.3; m = (np.abs((X / 0.8 + 0.5) % 1 - 0.5) < 0.030) | (Y < 0.10); p.c[m] = 0.84; p.a[m] = TINT
    elif i == 2:                                                              # upright slats close together
        s = (X / 0.08) % 1; p.c[:] = (0.86 - 0.12 * s)[..., None]; m = s < 0.20; p.c[m] = 0.20
    else:                                                                     # pressed sheet with a waist rail
        n = _cloud(X.shape, (0.5, 0.5), rng, 3, bc.PX * SS); p.c[:] = (0.78 + 0.08 * n)[..., None]; s = np.abs((X / 0.4 + 0.5) % 1 - 0.5) < 0.012; p.c[s] = 0.45; p.c[np.abs(Y - 0.5) < 0.014] = 0.5
    p.c[cap] = 0.92; p.c[(Y > h - 0.075) & ~cap] = 0.42
    return p


def _small_thing(kind, i, w, h, rng):
    p = _Pane(w, h, rng); X, Y = p.X, p.Y; e = np.minimum(np.minimum(X, w - X), np.minimum(Y, h - Y))
    if kind == "ac":
        p.c[:] = np.array(((0.74, 0.73, 0.68), (0.66, 0.65, 0.60))[i]); d = np.hypot(X - 0.32, Y - h / 2); fan = d < 0.245; ring = (np.abs((d / 0.028) % 1 - 0.5) < 0.24); p.c[fan] = 0.085; p.c[fan & ring] = 0.30; p.c[d < 0.05] = 0.42; m = p.box(0.62, 0.77, 0.06, h - 0.06); p.c[m] *= 0.90; p.c[e < 0.014] *= 0.6; p.c[Y < 0.05] *= 0.5
    elif kind == "vent":
        p.c[:] = 0.62; s = (Y / 0.045) % 1; p.c *= (0.55 + 0.45 * s)[..., None]; p.c[e < 0.012] = 0.30
    else:                                                                     # meters in a grey box
        p.c[:] = np.array(((0.50, 0.50, 0.48), (0.62, 0.60, 0.54))[i]); m = np.hypot(X - w / 2, Y - h * 0.65) < 0.11; p.c[m] = 0.20; m = np.hypot(X - w / 2, Y - h * 0.65) < 0.085; p.c[m] = 0.72; p.c[p.box(w * 0.3, w * 0.7, 0.10, 0.22)] = 0.30; p.c[e < 0.012] *= 0.55
    return p


# ------------------------------------------------------------------------------------------------ walls and roofs (32 px per metre)
def _grid(w, h):
    k = 4; n, m = w * k, h * k; X = np.tile((np.arange(n) + 0.5) / (bc.WPX * k), (m, 1)); Y = np.tile((h / bc.WPX - (np.arange(m) + 0.5) / (bc.WPX * k))[:, None], (1, n)); return X, Y


def _down(v):
    return v.reshape(v.shape[0] // 4, 4, v.shape[1] // 4, 4, -1).mean((1, 3))


def _runs(X, Y, h, rng, n, strong):
    """Water marks: thin, start anywhere, fade downwards."""
    v = np.zeros(X.shape)
    for _ in range(n):
        x, y, l, q = rng.uniform(0, X.max()), rng.uniform(0.3, 1.0) * h, rng.uniform(0.5, 2.2), rng.uniform(0.015, 0.05); k = np.exp(-((X - x - 0.01 * np.sin(Y * 7 + x)) / q) ** 2) * _ss(y - l, y, Y) * (Y < y); v = np.maximum(v, k * rng.uniform(0.3, 1.0))
    return 1 - strong * v


def _wall(kind, ground, w, h, rng):
    """One storey of a wall as grey for the paint (mean about 0.86); the ground storey stands on a concrete foot with vents."""
    X, Y = _grid(w, h); n = _cloud(X.shape, (1.6, 2.2), rng, 5, bc.WPX * 4); fine = _noise(X.shape, X.shape[0] / 5, X.shape[1] / 5, rng); own = np.zeros(X.shape, bool); v = 0.84 + 0.08 * n + 0.05 * (fine - 0.5); run = 0.09
    if kind == "render":
        v = v + 0.05 * (_noise(X.shape, X.shape[0] / 3, X.shape[1] / 3, rng) - 0.5); run = 0.13
        for _ in range(5):                                                    # hair cracks
            x = rng.uniform(0, 15); d = np.abs(X - x - 0.10 * np.sin(Y * 3 + x) - 0.05 * np.sin(Y * 11 + 2 * x)); m = (d < 0.012) & (Y > rng.uniform(0, 2)); v[m] *= 0.80
    elif kind == "lap":
        q = (0.182, 0.182)[0]; s = (Y / q) % 1; v = v + 0.03 - 0.05 * s; v[s < 0.10] *= 0.70; v[s > 0.93] *= 1.05; r = np.floor(Y / q); j = np.abs((X / 3.03 + 0.37 * r) % 1 - 0.5) * 3.03 < 0.007; v[j] *= 0.72; v *= (0.97 + 0.06 * rng.random(64))[(r.astype(int) * 7 + np.floor(X / 3.03 + 0.37 * r).astype(int)) % 64]
    elif kind == "rib":
        s = (X / 0.115) % 1; v = v * np.where(s < 0.42, 1.05, np.where(s < 0.55, 0.72, np.where(s < 0.9, 0.93, 1.10))); v[np.abs((X / 0.92 + 0.5) % 1 - 0.5) * 0.92 < 0.006] *= 0.75
    elif kind == "block":                                                     # ceramic boards with a pattern of stones, 0.455 m high
        r = np.floor(Y / 0.1138).astype(int); k = np.floor(X / 0.36 + 0.5 * (r % 2)).astype(int); t = rng.random(997); v = v * (0.90 + 0.20 * t[(r * 131 + k * 17) % 997]); m = ((Y / 0.1138) % 1 < 0.13) | ((X / 0.36 + 0.5 * (r % 2)) % 1 < 0.045); v[m] *= 0.80; v[(Y / 0.455) % 1 < 0.035] *= 0.85
    elif kind == "tile":
        r = np.floor(Y / 0.0667).astype(int); k = np.floor(X / 0.235 + 0.5 * (r % 2)).astype(int); t = rng.random(997); v = v * (0.86 + 0.26 * t[(r * 131 + k * 17) % 997]); m = ((Y / 0.0667) % 1 < 0.14) | ((X / 0.235 + 0.5 * (r % 2)) % 1 < 0.04); v[m] *= 0.90; run = 0.10
    elif kind == "board":
        s = (Y / 0.20) % 1; r = np.floor(Y / 0.20).astype(int); g = _noise(X.shape, X.shape[0] / 3, X.shape[1] / 300, rng); v = 0.72 + 0.14 * n + 0.20 * (g - 0.5); v *= (0.95 + 0.10 * rng.random(64))[(r * 5 + np.floor(X / 1.82).astype(int) * 3) % 64]; v[s < 0.09] *= 0.68; m = np.abs((X / 0.455 + 0.5) % 1 - 0.5) * 0.455 < 0.018; v[m] *= 1.06; m2 = np.roll(m, 3, 1) & ~m; v[m2] *= 0.74
    elif kind == "panel":
        k = np.floor(X / 0.606).astype(int); v = v * (0.96 + 0.08 * rng.random(64))[k % 64]; v[(X / 0.606) % 1 < 0.030] *= 0.70; v[Y < 0.02] *= 0.72; run = 0.12
    elif kind == "concrete":
        v = 0.76 + 0.18 * n + 0.05 * (fine - 0.5); m = (np.abs((X / 1.82 + 0.5) % 1 - 0.5) * 1.82 < 0.010) | (np.abs((Y / 0.91 + 0.5) % 1 - 0.5) * 0.91 < 0.010); v[m] *= 0.80; d = np.hypot((X % 0.61) - 0.305, (Y % 0.455) - 0.2275); v[d < 0.020] *= 0.55; run = 0.20
    v = v * _runs(X, Y, h / bc.WPX, rng, 26, run) * (1 - 0.07 * _ss(2.5, 2.95, Y))
    a = np.full(X.shape, TINT); c = np.repeat(v[..., None], 3, -1)
    if ground:
        v2 = 1 - 0.20 * (1 - _ss(0.25, 0.95, Y + 0.25 * (n - 0.5))); c = c * v2[..., None] * (1 - 0.05 * (1 - _ss(0.3, 0.9, Y))[..., None] * np.array((0.0, 0.3, 1.0)))
        if kind not in ("tile", "concrete", "panel"):
            f = Y < 0.36; g = 0.46 + 0.12 * n + 0.04 * (fine - 0.5); g = g * (1 - 0.30 * (1 - _ss(0.0, 0.22, Y + 0.12 * (n - 0.5)))); c[f] = np.stack([g, g * 0.985, g * 0.94], -1)[f]; a[f] = OWN; c[(Y > 0.345) & (Y < 0.375)] *= 0.62
            m = f & (np.abs(Y - 0.17) < 0.07) & (np.abs(((X + 0.9) / 3.64) % 1 - 0.5) * 3.64 < 0.20); c[m] = 0.09
    q = _down(np.concatenate([c, a[..., None]], -1)); return q


def _roof(kind, w, h, rng):
    X, Y = _grid(w, h); n = _cloud(X.shape, (2.2, 2.2), rng, 5, bc.WPX * 4); fine = _noise(X.shape, X.shape[0] / 4, X.shape[1] / 4, rng); a = np.full(X.shape, TINT); t = rng.random(1999)
    if kind == "kawara":                                                      # pantiles 265 x 235 mm: a trough, a roll, the thick lower edge with its shade on the next row
        r = np.floor(Y / 0.235).astype(int); k = np.floor(X / 0.265).astype(int); x = (X / 0.265) % 1; y = (Y / 0.235) % 1; z = np.where(x < 0.68, -np.sin(np.pi * x / 0.68) * 0.5, np.sin(np.pi * (x - 0.68) / 0.32)); s = np.where(x < 0.68, 0.84 - 0.10 * np.cos(np.pi * x / 0.68), 0.95 + 0.10 * np.cos(np.pi * (x - 0.68) / 0.32))
        v = s * (0.90 + 0.18 * t[(r * 61 + k * 7) % 1999]) * (0.88 + 0.22 * n); v = v * np.where(y < 0.10, 0.62, np.where(y < 0.20, 1.10, 1.0)); v[(x > 0.62) & (x < 0.70)] *= 0.78
    elif kind == "slate":                                                     # flat shingles 910 x 414 mm, exposed 182 mm, cut into three widths
        r = np.floor(Y / 0.182).astype(int); q = X / 0.303 + 0.5 * (r % 2); k = np.floor(q).astype(int); y = (Y / 0.182) % 1; low = np.where(t[(r * 37 + k * 11) % 1999] > 0.5, 0.0, 0.16); v = (0.82 + 0.16 * t[(r * 61 + k * 7 + 5) % 1999]) * (0.80 + 0.32 * n); v[(y > low) & (y < low + 0.12)] *= 0.66; v[(q % 1) < 0.045] *= 0.82; v = v + 0.05 * (fine - 0.5)
        m = _ss(0.62, 0.80, _cloud(X.shape, (0.9, 1.6), rng, 4, bc.WPX * 4)); v = v * (1 + 0.10 * m)
    elif kind == "seam":                                                      # sheet with upright seams every 455 mm
        s = (X / 0.455) % 1; v = 0.86 * (0.90 + 0.16 * n); v[s < 0.045] = 1.0; v[(s >= 0.045) & (s < 0.11)] *= 0.62; k = np.floor(X / 0.455).astype(int); v *= (0.97 + 0.06 * t[k % 1999]); v = v * _runs(X, Y, 8, rng, 30, 0.10)
    else:                                                                     # coated flat roof: patches, puddle rings, seams of the sheets
        v = 0.74 + 0.30 * n; ring = np.abs(_cloud(X.shape, (1.8, 2.6), rng, 3, bc.WPX * 4) - 0.55); v = v * (1 - 0.12 * np.exp(-(ring / 0.012) ** 2)); v[np.abs((X / 1.02 + 0.5) % 1 - 0.5) * 1.02 < 0.012] *= 0.88
        for _ in range(5):
            x, y = rng.uniform(0, 14), rng.uniform(0, 7); m = (np.abs(X - x) < rng.uniform(0.4, 1.4)) & (np.abs(Y - y) < rng.uniform(0.3, 0.9)); v[m] *= rng.uniform(0.86, 1.10)
    c = np.repeat(v[..., None], 3, -1); return _down(np.concatenate([c, a[..., None]], -1))


# ------------------------------------------------------------------------------------------------ the picture
def tex_far_town():
    """Bldg_FacadeTown: Color 2048 x 2048 with alpha, Emission 1024 x 1024."""
    n = bc.SIZE; col = np.zeros((n, n, 4), np.float32); em = np.zeros((n, n, 3), np.float32); g = bc.GAP

    def put(name, c, e=None):
        x, y, w, h = bc.CELLS[name]; assert c.shape[:2] == (h, w), (name, c.shape, w, h)
        for T, v in ((col, c),) + (((em, e),) if e is not None else ()):
            T[y - g:y + h + g, x - g:x + w + g] = np.pad(v, ((g, g), (g, g), (0, 0)), "edge")
    for k, (w, h, m) in bc.OPENINGS.items():
        for i in range(m):
            rng = np.random.default_rng([hash_of(k), i])
            if k in ("shut", "shutf"):
                p = _Pane(w, h, rng); _shut(p, rng, (0.105, 0.075, 0.15)[i])
            elif k in ("door", "entry", "lattice", "garage"):
                p = _door(k, i, w, h, rng)
            elif k == "shop":
                p = _shop(i, w, h, rng)
            elif k in ("bars", "front"):
                p = _front(k, i, w, h, rng)
            elif k in ("ac", "vent", "meter"):
                p = _small_thing(k, i, w, h, rng)
            else:
                p = _window(k, i, w, h, rng)
            put(f"{k}{i}", *p.done())
    for k in bc.WALLS:
        for q in "gu":
            x, y, w, h = bc.CELLS[f"{k}_{q}"]; put(f"{k}_{q}", _wall(k, q == "g", w, h, np.random.default_rng([hash_of(k), 7 + (q == "g")])))
    for k in bc.ROOFS:
        x, y, w, h = bc.CELLS["roof_" + k]; put("roof_" + k, _roof(k, w, h, np.random.default_rng([hash_of(k), 3])))
    put(bc.PLAIN, np.ones((32, 32, 4)) * (0.92, 0.92, 0.92, TINT))
    d = os.path.join(TEX, "Bldg_FacadeTown"); os.makedirs(d, exist_ok=True); b = lambda v: np.clip(v * 255 + 0.5, 0, 255).astype(np.uint8)
    Image.fromarray(b(col), "RGBA").save(os.path.join(d, "Bldg_FacadeTown_Color.png"), optimize=True)
    e2 = em.reshape(n // 2, 2, n // 2, 2, 3).mean((1, 3)); Image.fromarray(b(e2)).save(os.path.join(d, "Bldg_FacadeTown_Emission.png"), optimize=True)
    log("far town: mean of the lit picture", e2.mean((0, 1)).round(3), "used", bc.CELLS["_used"][3], "of", n)


def hash_of(word):
    return sum(ord(c) * 31 ** i for i, c in enumerate(word)) % 2 ** 31
