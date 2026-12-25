"""windows.py - pictures of windows, rain shutters, grilles and blinds (owner: buildings; materials in blender/bldg/windows.py)."""
import hashlib
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from .common import TEX, _sash_frame, fbm, grey3, normal_from_height, save, tnoise, to_img


def tex_amado():
    """Rain shutters, 512 x 1024 px; v = 1 m a repeat, u by kind (bldg/windows.py): 0-0.5 roller curtain (slats of 52.6 mm, arched, with their joint), 0.5-0.75 one sliding panel of 0.8 m
    (40 ribs a metre in a frame), 0.75-1 the front of its pocket (broad ribs of 100 mm in a frame). Sheet that has hung in the rain for years: chalk, runs of dirt under the joints."""
    rng = np.random.default_rng(114); W, H = 512, 1024; y = (np.arange(H) + 0.5)[::-1, None] / H; x = (np.arange(W) + 0.5)[None, :] / W                   # y up, in metres
    h = np.zeros((H, W)); v = np.full((H, W), 0.80); cloud = np.asarray(Image.fromarray(fbm(1024, 4, rng, 4).astype(np.float32)).resize((W, H), Image.BOX))
    streak = np.repeat(np.asarray(Image.fromarray(rng.random((1, W)).astype(np.float32)).filter(ImageFilter.GaussianBlur(0)))[:, :], H, 0); streak = (streak + np.roll(streak, 1, 1) + np.roll(streak, 2, 1)) / 3
    f = (y * 19) % 1.0; arch = np.clip(np.sin(np.clip((f - 0.10) / 0.90, 0, 1) * math.pi), 0, 1) ** 0.55; joint = np.exp(-((f - 0.05) / 0.035) ** 2); r = x < 0.5
    h = np.where(r, arch, h); v = np.where(r, 0.80 + 0.07 * (f - 0.5) - 0.42 * joint - 0.05 * np.exp(-((f - 0.97) / 0.05) ** 2), v)                       # a slat is lighter where it looks up
    for u0, n, sharp, dark in ((0.5, 40, 1.0, 0.10), (0.75, 10, 0.35, 0.16)):
        u = (x - u0) * 4; on = (u >= 0) & (u < 1); g = (y * n) % 1.0; rib = np.clip(np.sin(g * math.pi), 0, 1) ** sharp; edge = np.minimum(u, 1 - u) * 0.8; frame = edge < 0.032; gap = np.exp(-((edge - 0.036) / 0.004) ** 2)
        h = np.where(on, np.where(frame, 1.25, rib * (0.5 if n > 20 else 1.0)), h); v = np.where(on, np.where(frame, 0.84, 0.78 + 0.05 * (g - 0.5) - dark * (1 - rib) ** 2) - 0.30 * gap, v)
    v = v + 0.09 * (cloud - 0.5) - 0.05 * np.clip(streak - 0.55, 0, 1) * 2 + 0.012 * (rng.random((H, W)) - 0.5); warm = np.clip((streak - 0.6) * 2.2, 0, 0.35)[..., None] * np.array([0.02, -0.03, -0.09])
    nm = normal_from_height(h, 1.0); lean = np.stack([np.zeros((H, W)), (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 2.4], -1); n3 = np.stack([-(np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.8, lean[..., 1], np.ones((H, W))], -1)
    nm = n3 / np.sqrt((n3 ** 2).sum(-1, keepdims=True)) * 0.5 + 0.5; save("Amado", np.clip(grey3(v) + warm, 0, 1), nm)


_THINGS = {}


def _things(i, h, blur=0.0):
    """Silhouette i of win_things.py (0..1, 1 = something stands there) at cell size h."""
    import win_things
    if h not in _THINGS:
        _THINGS[h] = 1.0 - win_things.things(h * 4)
    o = _THINGS[h][(i // 4) * h:(i // 4 + 1) * h, (i % 4) * h:(i % 4 + 1) * h]
    if blur:
        o = np.asarray(Image.fromarray((o * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(blur)), float) / 255
    return o[..., None]


def _win_cell(kind, k, h, rng):
    """One window cell (h x h, RGB 0..1). kind "dark" (unlit glass) or "lit" (lit room). U2 fill: 16 cells per atlas, rows
    0: plain glass / room, 1: lace and curtains, 2: blinds, screens, shoji, 3: small frosted (bath, toilet, stair)."""
    yy, xx = np.mgrid[0:h, 0:h] / h
    g = yy
    def cur(col, folds=9, amp=0.22):
        f = 1 - amp + amp * np.sin(xx * 2 * math.pi * folds + 0.4 * np.sin(yy * 7)) ** 2
        return np.stack([f * col[0], f * col[1], f * col[2]], -1)
    if kind == "dark":
        room = np.stack([0.10 + 0.10 * (1 - g), 0.11 + 0.10 * (1 - g), 0.13 + 0.12 * (1 - g)], -1)
        # P3 (graphics loop r2): things on the sill catch the last light of the street against the dark room (win_things.py)
        onsill = lambda a, i, c=(0.30, 0.29, 0.27): a * (1 - 0.8 * _things(i, h)) + np.array(c) * 0.8 * _things(i, h) * (1.15 - 0.5 * yy)[..., None]
        if k == 0:
            a = onsill(room, 4, (0.24, 0.30, 0.22))
        elif k == 1:     # room with a cupboard, books and a beckoning cat on the sill
            a = room.copy()
            a[(yy > 0.40) & (xx > 0.55) & (xx < 0.92)] *= 0.6
            a = onsill(a, 3, (0.36, 0.33, 0.28))
        elif k == 2:     # brighter sky reflection, diagonal sheen
            sheen = 0.10 * np.clip(1 - np.abs((xx + yy) - 0.9) * 4, 0, 1)
            a = room + (0.10 * (1 - g) + sheen)[..., None]
        elif k == 3:     # beige curtains half drawn, dark gap
            a = room.copy(); m = (xx < 0.35) | (xx > 0.75)
            a = onsill(a, 1, (0.24, 0.31, 0.22)); a[m] = cur((0.62, 0.55, 0.44))[m]
        elif k == 4:     # lace
            lace = 0.30 + 0.06 * np.sin(xx * 60 * math.pi)
            a = np.stack([lace, lace * 0.98, lace * 0.95], -1)
        elif k == 5:     # lace with side drapes
            lace = 0.32 + 0.05 * np.sin(xx * 60 * math.pi)
            a = np.stack([lace, lace * 0.98, lace * 0.95], -1); m = (xx < 0.16) | (xx > 0.84)
            a[m] = cur((0.55, 0.42, 0.32), 14)[m]
        elif k == 6:     # drawn curtain, pale green
            a = cur((0.42, 0.50, 0.40))
        elif k == 7:     # drawn curtain, pale blue with a band pattern
            a = cur((0.40, 0.46, 0.56)); a[((yy * 10) % 1) < 0.12] *= 1.25
        elif k == 8:     # venetian blinds
            bl = 0.25 + 0.08 * ((np.arange(h) // max(2, h // 56)) % 2)[:, None] * np.ones((1, h))
            a = np.stack([bl, bl, bl * 1.02], -1)
        elif k == 9:     # roll screen half down
            a = onsill(room, 2, (0.32, 0.30, 0.26)); m = yy < 0.55
            a[m] = [0.46, 0.45, 0.42]; a[(yy > 0.54) & (yy < 0.57)] = [0.3, 0.3, 0.3]
        elif k == 10:    # shoji paper behind the glass (unlit)
            a = np.stack([0.50 + 0 * xx, 0.48 + 0 * xx, 0.42 + 0 * xx], -1)
            a[((xx * 6) % 1 < 0.04) | ((yy * 8) % 1 < 0.03)] = [0.24, 0.20, 0.16]
        elif k == 11:    # vertical blinds
            vb = 0.34 + 0.06 * (((xx * 14) % 1) < 0.5)
            a = np.stack([vb, vb * 0.99, vb * 0.96], -1)
        else:            # small: frosted variants
            fr = 0.42 + 0.05 * tnoise(h, 32, 32, rng)
            a = np.stack([fr, fr * 1.01, fr * 1.03], -1)
            if k == 13:  # bottles on the bath sill
                a = a * (1 - 0.34 * _things(2, h, 6.0))
            elif k == 14:  # wired glass
                a[((xx * 16) % 1 < 0.05) | ((yy * 16) % 1 < 0.05)] *= 0.75
            elif k == 15:  # patterned glass, darker
                a = a * (0.82 + 0.1 * np.sin(xx * 90)[..., None] * np.sin(yy * 90)[..., None])
    else:
        # LI-13 (graphics loop r1): sixteen different rooms, columns from dim to bright. Colours as seen (the material colour is a warm
        # white); shader Iwatsuki/Window draws rows 0 and 1 as real rooms in the mean colour and brightness of the cell. No figures.
        def spot(cx, cy, r, q=2.0):
            return 1 / (1 + (((xx - cx) ** 2 + (yy - cy) ** 2) / r ** 2)) ** q
        def rgb(v, c):
            return np.stack([v * c[0], v * c[1], v * c[2]], -1)
        AMB, WRM, NEU, COO, TVB = (1.0, 0.66, 0.34), (1.0, 0.77, 0.50), (1.0, 0.88, 0.70), (0.82, 0.97, 1.0), (0.42, 0.66, 1.0)
        folds = 0.80 + 0.20 * np.sin(xx * 2 * math.pi * 9 + 0.5 * np.sin(yy * 7)) ** 2
        if k == 0:       # drawn curtains, a floor lamp somewhere behind them
            a = rgb(folds * (0.30 + 0.75 * spot(0.72, 0.55, 0.42)), AMB)
        elif k == 1:     # corner lamp, dark cupboard, a picture on the wall
            v = 0.16 + 0.95 * spot(0.80, 0.48, 0.24, 1.2)
            v = np.where((xx < 0.34) & (yy > 0.30), v * 0.35, v); v = np.where((np.abs(xx - 0.52) < 0.07) & (np.abs(yy - 0.28) < 0.09), v * 0.5, v)
            a = rgb(v, WRM); a[(np.abs(xx - 0.80) < 0.07) & (np.abs(yy - 0.50) < 0.08)] = (1.0, 0.84, 0.60)
        elif k == 2:     # ceiling lamp, half drawn curtain at the left
            v = 0.34 + 0.55 * spot(0.60, 0.02, 0.42, 1.0) - 0.16 * yy
            v = np.where((xx > 0.62) & (yy > 0.52), v * 0.5, v)
            a = rgb(v, NEU); m = xx < 0.34; a[m] = rgb(folds * (0.30 + 0.25 * xx / 0.34), WRM)[m]
        elif k == 3:     # television in a dark room
            v = 0.10 + 0.62 * spot(0.30, 0.66, 0.30, 1.1)
            a = rgb(v, TVB); a[(np.abs(xx - 0.30) < 0.10) & (np.abs(yy - 0.68) < 0.075)] = (0.62, 0.86, 1.0)
            m = xx > 0.80; a[m] = rgb(folds * 0.16, (0.7, 0.75, 1.0))[m]
        elif k == 4:     # lace, one lamp low behind it
            a = rgb((0.22 + 0.70 * spot(0.28, 0.72, 0.26, 1.3)) * (0.88 + 0.12 * np.sin(xx * 90)), AMB)
        elif k == 5:     # lamp behind a thin curtain
            a = rgb((0.30 + 0.75 * spot(0.66, 0.40, 0.30, 1.2)) * folds, WRM)
        elif k == 6:     # lace and ceiling light
            a = rgb((0.62 - 0.26 * yy) * (0.90 + 0.10 * np.sin(xx * 90)), NEU); m = (xx < 0.15) | (xx > 0.87); a[m] = rgb(folds * 0.42, (0.80, 0.90, 0.62))[m]
        elif k == 7:     # curtain half drawn, bright room beside it
            v = 0.42 + 0.60 * spot(0.35, 0.05, 0.45, 1.0) - 0.18 * yy
            a = rgb(v, WRM); m = xx > 0.52; a[m] = rgb(folds * 0.52, (1.0, 0.62, 0.42))[m]
        elif k == 8:     # paper screen (shoji)
            a = rgb(0.40 + 0.50 * spot(0.55, 0.45, 0.5, 1.0), (1.0, 0.80, 0.54))
            a[((xx * 6) % 1 < 0.05) | ((yy * 8) % 1 < 0.035)] *= 0.32
        elif k == 9:     # slats, light between them
            sl = 0.30 + 0.55 * ((np.arange(h) // max(2, h // 44)) % 2)[:, None] * np.ones((1, h))
            a = rgb(sl * (0.75 + 0.35 * spot(0.35, 0.35, 0.4, 1.0)), NEU)
        elif k == 10:    # roller blind two thirds down, lamp above, dim room under it
            a = rgb(0.52 + 0.45 * spot(0.5, 0.08, 0.6, 1.0), (1.0, 0.86, 0.66)); m = yy > 0.66; a[m] = rgb(0.26 + 0 * xx, WRM)[m]; a[(yy > 0.65) & (yy < 0.675)] *= 0.3
        elif k == 11:    # kitchen: cold tube, bottles and a pan on the sill
            v = 0.80 - 0.34 * yy + 0.4 * (yy < 0.07)
            a = rgb(v, COO)
            a = a * (1 - 0.80 * _things(9, h, 1.5))
        else:            # small frosted panes: bath, bottles on the sill, cold stair, patterned
            fr = 0.86 + 0.10 * tnoise(h, 32, 32, rng)
            a = rgb(fr * (0.40 + 0.75 * spot(0.5, 0.05, 0.7, 1.0)), (AMB, WRM, COO, NEU)[k - 12])
            if k == 13:
                a = a * (1 - 0.52 * _things(2, h, 6.0))
            elif k == 14:
                a[((xx * 16) % 1 < 0.05) | ((yy * 16) % 1 < 0.05)] *= 0.7
            elif k == 15:
                a = a * (0.85 + 0.12 * np.sin(xx * 90)[..., None] * np.sin(yy * 90)[..., None])
    return np.clip(a + 0.02 * (tnoise(h, 8, 8, rng)[..., None] - 0.5), 0, 1)


# mean of each row family = mean of the U1 2 x 2 cell it replaces (dark 0.252 / 0.359 / 0.356 / 0.489; lit colour 0.616 / 0.381 /
# 0.385 / 0.710, emission 0.479 / 0.256 / 0.260 / 0.569), so the walk means do not move
WIN_ROW_MEANS = {"dark": (0.252, 0.359, 0.356, 0.489), "lit": (0.616, 0.381, 0.385, 0.710), "em": (0.392, 0.270, 0.270, 0.410)}
# LI-13: brightness of the sixteen lit cells inside their row (columns: dim, curtained ... bright), times the row's mean above
WIN_LIT_CELL = ((0.65, 0.90, 1.30, 0.80), (0.60, 0.90, 1.20, 1.30), (0.70, 0.95, 1.25, 1.10), (0.75, 1.00, 0.85, 1.30))
WIN_LIT_TINT = (0.95, 0.90, 0.80)       # emission colour of the warm window materials (buildings.py); it was (0.95, 0.74, 0.48)


def tex_windows():
    """Window atlases, U2 fill: 4 x 4 variants per texture, 2048 px (512 px cells as before). Rows: 0 plain glass / room seen
    through, 1 lace and curtains, 2 blinds / roll screen / shoji / vertical blinds, 3 small frosted (bath, toilet, wired, patterned).
    WinLit (+ Emission). Each row, sash frames included, has the mean
    of the U1 cell it replaces (WIN_ROW_MEANS)."""
    rng = np.random.default_rng(115); n = 2048; h = n // 4
    fr_im = Image.new("RGB", (n, n)); fe_im = Image.new("RGB", (n, n))
    for dd, col in ((ImageDraw.Draw(fr_im), (176, 178, 176)), (ImageDraw.Draw(fe_im), (0, 0, 0))):
        for row in range(4):
            for c in range(4):
                _sash_frame(dd, n // 2, c * h + 4, row * h + 4, c * h + h - 5, row * h + h - 5, col=col)
    fr_rgb = np.asarray(fr_im) / 255.0
    frame = fr_rgb.max(-1) > 0
    fe_rgb = np.asarray(fe_im) / 255.0

    def fit(img, fr_src, tgt_key):
        for row in range(4):
            blk = img[row * h:(row + 1) * h]
            fm = frame[row * h:(row + 1) * h]
            blk[fm] = fr_src[row * h:(row + 1) * h][fm]
            tgt = WIN_ROW_MEANS[tgt_key][row] * blk.size
            free = ~fm
            for _ in range(4):                    # clipping takes a little off: repeat
                s_ = (tgt - blk[fm].sum()) / max(1e-6, blk[free].sum())
                blk[free] = np.clip(blk[free] * s_, 0, 1 if tgt_key != "em" else 4)
        return img
    outs = {}   # "em" row means: 0.479 / 0.256 / 0.260 / 0.569 of U1 x 0.82 (LI-13: the colour moved from the material into the cells),
    #             curtained rows a little brighter, small frosted windows a little darker
    for kind in ("dark", "lit"):
        img = np.zeros((n, n, 3))
        for row in range(4):
            for c in range(4):
                cell = _win_cell(kind, row * 4 + c if row < 3 else 12 + c, h, rng)
                if kind == "lit":
                    cell = cell / cell.mean() * WIN_LIT_CELL[row][c] * WIN_ROW_MEANS["em"][row]
                img[row * h:(row + 1) * h, c * h:(c + 1) * h] = cell
        em = img.copy() if kind == "lit" else None
        img = fit(img, fr_rgb, kind)
        if em is not None:
            # same light as before through the whiter material colour: (0.95 + 0.74 + 0.48) / (0.95 + 0.90 + 0.80) of the old row means
            em = fit(em * 0.82, fe_rgb, "em")
            top = em.max(-1, keepdims=True)       # lamps roll off below white and keep their hue
            em = em * np.where(top > 0.62, (0.62 + 0.30 * (1 - np.exp(-(top - 0.62) / 0.30))) / np.maximum(top, 1e-6), 1.0)
        outs[kind] = (img, em)
    # houses do not use it any more (their windows are recipes: win_rooms, win_cloth, win_sill); the windows over the shops at Higashi station do (StationBuilder.Higashi.cs, Hi_WinWarm / Hi_WinCool), from 15 m and more
    save("WinLit", to_img(outs["lit"][0]).resize((n // 2, n // 2), Image.LANCZOS), emission=to_img(outs["lit"][1]).resize((n // 2, n // 2), Image.LANCZOS))


def tex_grille():
    """Window grille (men-goshi, cut-out): vertical alu bars, frame."""
    n = 512
    a = np.zeros((n, n)); rgb = np.ones((n, n, 3)) * 0.70
    for x in range(0, n, 46):
        a[:, x:x + 8] = 1
    a[:12, :] = 1; a[-12:, :] = 1; a[:, :12] = 1; a[:, -12:] = 1
    save("Grille", rgb, alpha=a)


def _kept(name, module, draw):
    """Pictures rendered with Cycles take minutes: drawn only when their script is another than the one they were made with (textures/<module>.made: its sum and the picture's)."""
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); src, note = (os.path.join(here, module + e) for e in (".py", ".made")); pic = os.path.join(TEX, "Bldg_" + name, "Bldg_%s_Color.png" % name)

    def sums():
        return " ".join(hashlib.sha1(open(f, "rb").read()).hexdigest() for f in (src, pic) if os.path.exists(f))
    if os.path.exists(note) and open(note).read().strip() == sums():
        return
    draw()
    with open(note, "w") as f:
        f.write(sums() + "\n")


def tex_win_rooms():
    """Bldg_WinRooms: sixteen rooms behind the windows, rendered with Cycles (win_rooms.py; ten minutes on four cores)."""
    def draw():
        import win_rooms
        save("WinRooms", win_rooms.rooms(log=lambda *a: None))
    _kept("WinRooms", "win_rooms", draw)


def tex_win_cloth():
    """Bldg_WinCloth: curtains, frosted glass, bamboo blind as four measures (win_cloth.py)."""
    import win_cloth
    a = win_cloth.cloth(); save("WinCloth", a[..., :3], alpha=a[..., 3])


def tex_win_sill():
    """Bldg_WinThings: what stands on the sills, rendered with Cycles (win_sill.py; about a minute)."""
    def draw():
        import win_sill
        a = win_sill.sill(); save("WinThings", a[..., :3], alpha=a[..., 3])
    _kept("WinThings", "win_sill", draw)


def tex_win_street():
    """Bldg_WinStreet: the other side of the street, mirrored in the panes; day above, its lights below (win_street.py, Cycles; three to nine minutes)."""
    def draw():
        import win_street
        a = win_street.strip(); save("WinStreet", a[..., :3], alpha=a[..., 3])
    _kept("WinStreet", "win_street", draw)


ALL = [tex_amado, tex_windows, tex_grille, tex_win_cloth, tex_win_rooms, tex_win_sill, tex_win_street]
