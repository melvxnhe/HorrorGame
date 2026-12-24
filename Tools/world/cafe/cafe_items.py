"""cafe_items.py - the seven pocket items as small models for the inspect view (graphics loop r1, IN-15; DECISIONS FR-214). Until now a plain box
stood in for each. Run with the bpy venv from the repository root, then Game.EditorTools.ItemModelBuilder.BuildBatch in Unity:

    /home/user/bpyvenv/bin/python Tools/world/cafe/cafe_items.py [--preview out.png]

Writes  Assets/Game/Art/Items/Items.fbx              one object per item, named by its id in Assets/Game/Content/items.json
        Assets/Game/Art/Items/Items_Color.png        one 2048 atlas, laid out in a 1024 square; the words on it are the ones of items.json
        Assets/Game/Art/Items/Items_Gloss.png        1024, metallic (red) and smoothness (alpha)
--atlas draws only the two pictures (the models stay as they are; the papers' surface is item_paper.py, FR-378).
Own drawing and own wording throughout; fonts Noto CJK and Klee One (SIL OFL, CREDITS.md). The IC card is an invented one, no real card's name,
colours or animal. Things are drawn lying flat, printed side up, top edge towards +Y; main() turns them so that InspectView shows them upright."""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
for d in (HERE, os.path.join(HERE, "..", "blender"), os.path.join(HERE, "..", "textures"), os.path.join(HERE, "..", "transit")):
    sys.path.insert(0, d)
from PIL import Image, ImageDraw, ImageFilter  # noqa: E402

import cafe as T  # noqa: E402  (Tools/world/textures/cafe.py: fonts, noise, the nightjar)
import cafe_lib as L  # noqa: E402
import item_paper as P  # noqa: E402
import wlib  # noqa: E402
from cafe_lib import MB, add, mul, norm, sub  # noqa: E402
from cafe_shapes import lathe, tube  # noqa: E402

OUT = os.path.join(T.REPO, "Assets", "Game", "Art", "Items")
N = 1024
MAT = "IW_Cafe_Item"
# atlas cells in pixels: x0, y0, x1, y1 from the top left
R = {"notice": (0, 0, 362, 512), "slip": (362, 0, 590, 512), "receipt": (590, 0, 788, 512), "taxi": (788, 0, 1024, 488), "paper": (0, 516, 296, 720),
     "card": (300, 516, 630, 724), "card_back": (772, 728, 1020, 884), "apron": (0, 728, 512, 1024), "cloth": (516, 728, 768, 1024),
     "tag": (640, 516, 896, 640), "plastic": (640, 648, 760, 716), "steel": (772, 648, 1020, 716), "slip_back": (904, 492, 1020, 640), "thermal_back": (772, 892, 1020, 1020)}
INK, PEN, BLUE = (44, 42, 40), (34, 40, 74), (40, 60, 120)


# ------------------------------------------------------------------------------------------------ the atlas
def atlas():
    rng = np.random.default_rng(2508)
    K = P.K; im = Image.new("RGB", (N * K, N * K), (120, 118, 112)); d = P.Draw(im)                             # drawn in units of the 1024 layout
    met, smo = np.zeros((N, N), np.float32), np.full((N, N), 0.15, np.float32)

    def region(k):
        x0, y0, x1, y1 = R[k]
        return slice(y0, y1), slice(x0, x1)

    def fill(k, col, m=0.0, s=0.15, noise=0.05, base=6):
        x0, y0, x1, y1 = R[k]
        n = T.fbm(256, base, rng, 4)
        a = np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize(((x1 - x0) * K, (y1 - y0) * K), Image.BICUBIC)).astype(np.float32) / 255.0
        q = np.array(col, np.float32)[None, None, :] * (1.0 + (a - 0.5)[..., None] * 2 * noise)
        im.paste(Image.fromarray(np.clip(q, 0, 255).astype(np.uint8)), (x0 * K, y0 * K))
        ys, xs = region(k); met[ys, xs] = m; smo[ys, xs] = s

    f = T.font
    # ---- staff notice, A5, printed, creased in four; words of items.json in Japanese
    fill("notice", (233, 229, 218)); x0, y0, x1, y1 = R["notice"]
    T.text_center(d, (x0 + 24, y0 + 30, x1 - 24, y0 + 74), "スタッフ各位", T.SANS_B, INK)
    T.text_center(d, (x0 + 24, y0 + 84, x1 - 24, y0 + 112), "お盆期間の閉店について", T.SANS_B, INK)
    y = y0 + 138
    for ln in ("お盆の週（8月13日〜16日）は", "19時に閉店します。", "", "閉店担当の方は、すべての照明を", "確認し、裏口は必ず自分で施錠", "してください。", "",
               "閉店後は、だれが来ても、", "どんな名を名乗っても、", "店内に入れないでください。"):
        d.text((x0 + 30, y), ln, font=f(T.SANS_R, 20), fill=INK); y += 29 if ln else 12
    d.line((x0 + 30, y0 + 412, x0 + 262, y0 + 414), fill=(170, 60, 48), width=3)
    d.text((x1 - 30, y1 - 58), "店長", font=f(T.HAND, 30), fill=PEN, anchor="ra")
    d.ellipse((x0 + 176, y0 + 12, x0 + 185, y0 + 21), fill=(96, 92, 84))                                 # the hole of the pin
    P.finish(im, R["notice"], "notice", rng)
    # ---- order slip, pad paper with green rules, handwriting, a coffee ring
    fill("slip", (232, 230, 216)); x0, y0, x1, y1 = R["slip"]; G = (92, 138, 112)
    for k in range(9):                                                                                    # torn along the pad's perforation
        d.polygon([(x0 + k * 27, y0), (x0 + k * 27 + 13, y0 + 5), (x0 + k * 27 + 27, y0)], fill=(196, 194, 182))
    T.text_center(d, (x0 + 60, y0 + 14, x1 - 60, y0 + 48), "伝　票", T.SANS_B, G)
    d.rectangle((x0 + 12, y0 + 56, x1 - 12, y1 - 56), outline=G, width=2)
    d.line((x0 + 12, y0 + 98, x1 - 12, y0 + 98), fill=G, width=2); d.line((x0 + 114, y0 + 56, x0 + 114, y0 + 98), fill=G, width=1); d.line((x1 - 56, y0 + 98, x1 - 56, y1 - 56), fill=G, width=1)
    for k in range(1, 9):
        d.line((x0 + 12, y0 + 98 + k * 40, x1 - 12, y0 + 98 + k * 40), fill=(150, 184, 164), width=1)
    d.text((x0 + 18, y0 + 60), "卓", font=f(T.SANS_R, 14), fill=G); d.text((x0 + 120, y0 + 60), "名様", font=f(T.SANS_R, 14), fill=G)
    d.text((x0 + 58, y0 + 60), "5", font=f(T.HAND, 34), fill=PEN); d.text((x0 + 166, y0 + 60), "2", font=f(T.HAND, 34), fill=PEN)
    for k, (a, b) in enumerate((("ブレンド (H)", "1"), ("アイスラテ", "1"), ("チーズトースト", "1"))):
        d.text((x0 + 20 + k * 2, y0 + 100 + k * 40), a, font=f(T.HAND, 23), fill=PEN); d.text((x1 - 42, y0 + 98 + k * 40), b, font=f(T.HAND, 26), fill=PEN)
    d.text((x1 - 18, y1 - 48), "20:12", font=f(T.HAND, 28), fill=PEN, anchor="ra"); d.text((x0 + 14, y1 - 44), "よたか珈琲店", font=f(T.SANS_R, 15), fill=G)
    ov = Image.new("L", im.size, 0); o = P.Draw(ov); cx, cy = x0 + 84, y0 + 372
    o.ellipse((cx - 62, cy - 62, cx + 62, cy + 62), outline=120, width=7); o.arc((cx - 59, cy - 65, cx + 65, cy + 59), 20, 230, fill=190, width=5); o.ellipse((cx + 74, cy + 50, cx + 84, cy + 60), fill=130)
    ov = ov.filter(ImageFilter.GaussianBlur(1.2 * K)); grain = np.clip(0.75 + 0.45 * P.noise(*ov.size, 26, rng, 3), 0, 1.1)            # the ring dried unevenly
    ov = Image.fromarray(np.clip(np.asarray(ov) * 0.62 * grain, 0, 255).astype(np.uint8)); im.paste(Image.new("RGB", im.size, (124, 78, 40)), (0, 0), ov)
    P.finish(im, R["slip"], "slip", rng)
    fill("slip_back", (226, 224, 210)); P.finish(im, R["slip_back"], "plain", rng)
    # ---- the café's receipt: thermal print, thirteen coffees
    fill("receipt", (236, 234, 230), s=0.35, noise=0.025); x0, y0, x1, y1 = R["receipt"]; g = (62, 62, 68)
    T.nightjar(d, (x0 + x1) / 2, y0 + 40, 24, g, (236, 234, 230))
    T.text_center(d, (x0 + 24, y0 + 70, x1 - 24, y0 + 98), "よたか珈琲店", T.SANS_B, g); T.text_center(d, (x0 + 54, y0 + 102, x1 - 54, y0 + 122), "領 収 書", T.SANS_R, g)
    def row(y, a, b, size=16, font_=None):
        d.text((x0_ + 12, y), a, font=f(font_ or T.SANS_R, size), fill=g); d.text((x1_ - 12, y), b, font=f(font_ or T.SANS_R, size), fill=g, anchor="ra")
    x0_, x1_ = x0, x1
    row(y0 + 134, "2025年8月15日", "20:47", 15); d.line((x0 + 10, y0 + 160, x1 - 10, y0 + 160), fill=g, width=1)
    row(y0 + 170, "ブレンド", ""); row(y0 + 192, "  480 x 13", "6,240"); d.line((x0 + 10, y0 + 222, x1 - 10, y0 + 222), fill=g, width=1)
    row(y0 + 232, "合計", "¥6,240", 22, T.SANS_B); row(y0 + 268, "お預り 現金", "6,240", 15); row(y0 + 290, "お釣り", "0", 15); d.line((x0 + 10, y0 + 318, x1 - 10, y0 + 318), fill=g, width=1)
    row(y0 + 328, "点数", "13点", 15); T.text_center(d, (x0 + 14, y0 + 372, x1 - 14, y0 + 392), "またのお越しを", T.SANS_R, g)
    T.text_center(d, (x0 + 14, y0 + 394, x1 - 14, y0 + 414), "お待ちしております", T.SANS_R, g)
    P.finish(im, R["receipt"], "receipt", rng)
    fill("thermal_back", (228, 226, 220), s=0.2, noise=0.02)
    # ---- the taxi's receipt: labels printed; what stands behind them is the ride's (transcript), here worn thermal print
    fill("taxi", (238, 236, 230), s=0.35, noise=0.025); x0, y0, x1, y1 = R["taxi"]; x0_, x1_ = x0, x1
    import taxi_textures as TX
    T.text_center(d, (x0 + 40, y0 + 22, x1 - 40, y0 + 64), "領 収 書", T.SANS_B, g); T.text_center(d, (x0 + 40, y0 + 70, x1 - 40, y0 + 92), "TAXI RECEIPT", T.SANS_R, g)
    d.line((x0 + 10, y0 + 104, x1 - 10, y0 + 104), fill=g, width=2)
    for k, (a, w) in enumerate((("日付", 92), ("時刻", 48), ("乗車", 112), ("降車", 100), ("運賃", 64))):
        y = y0 + 122 + k * 40
        d.text((x0 + 14, y), a, font=f(T.SANS_R, 19), fill=g)
        P.rubbed(im, (x1 - 14 - w, y, x1 - 12, y + 26), "".join(str(c) for c in rng.integers(0, 10, max(2, w // 11))), f(T.SANS_R, 18), (92, 92, 98), rng)      # no letters: they are the ride's
    d.line((x0 + 10, y0 + 326, x1 - 10, y0 + 326), fill=g, width=1)
    T.text_center(d, (x0 + 30, y0 + 338, x1 - 30, y0 + 362), "カードでお支払い済み", T.SANS_R, g); T.text_center(d, (x0 + 30, y0 + 384, x1 - 30, y0 + 414), TX.COMPANY, T.SANS_B, g)
    T.text_center(d, (x0 + 20, y0 + 424, x1 - 20, y0 + 444), "ご乗車ありがとうございました", T.SANS_R, g)
    P.finish(im, R["taxi"], "taxi", rng)
    fill("paper", (229, 225, 213)); P.finish(im, R["paper"], "plain", rng)
    # ---- IC card, invented: dusk over a field with one line of rails
    x0, y0, x1, y1 = R["card"]; H = (y1 - y0) * K; W = (x1 - x0) * K
    t = np.linspace(0, 1, H)[:, None, None]; sky = np.array((38, 58, 86.0)) * (1 - t) + np.array((206, 128, 84.0)) * t
    im.paste(Image.fromarray(np.broadcast_to(sky, (H, W, 3)).astype(np.uint8)), (x0 * K, y0 * K))
    d.polygon([(x0, y1 - 62), (x0 + 90, y1 - 84), (x0 + 190, y1 - 70), (x1, y1 - 92), (x1, y1), (x0, y1)], fill=(32, 44, 48))
    for k in range(3):
        d.line((x0, y1 - 18 - k * 9, x1, y1 - 40 - k * 13), fill=(196, 178, 140) if k != 1 else (90, 92, 88), width=3)
    for k in range(14):
        d.line((x0 + 12 + k * 25, y1 - 12 - k * 2, x0 + 20 + k * 25, y1 - 48 - k * 2.6), fill=(110, 104, 92), width=3)
    d.ellipse((x1 - 92, y0 + 74, x1 - 44, y0 + 122), fill=(238, 186, 122))
    d.text((x0 + 22, y0 + 16), "ICカード", font=f(T.SANS_B, 34), fill=(240, 236, 226)); d.text((x0 + 24, y0 + 60), "のりもの・おかいもの", font=f(T.SANS_R, 16), fill=(214, 214, 212))
    ys, xs = region("card"); smo[ys, xs] = 0.72
    fill("card_back", (222, 224, 224), s=0.7, noise=0.01); x0, y0, x1, y1 = R["card_back"]
    d.text((x0 + 14, y0 + 12), "ご利用上の注意", font=f(T.SANS_B, 13), fill=(70, 74, 80))
    for k in range(7):
        d.line((x0 + 14, y0 + 40 + k * 12, x1 - 20 - (k * 37) % 70, y0 + 40 + k * 12), fill=(150, 154, 160), width=3)
    d.text((x1 - 14, y1 - 24), "IC 0815 4471 2093", font=f(T.SANS_R, 12), fill=(90, 94, 100), anchor="ra")
    # ---- apron: brown twill with the stitched name
    def twill(k, stitched):
        x0, y0, x1, y1 = R[k]; h, w = (y1 - y0) * K, (x1 - x0) * K
        yy, xx = np.mgrid[0:h, 0:w]
        tw = 0.92 + 0.10 * (((xx + yy) % (6 * K)) < 3 * K) - 0.05 * ((xx % (3 * K)) < K)
        big = np.asarray(Image.fromarray((T.fbm(256, 4, rng, 4) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)).astype(np.float32) / 255.0
        a = np.array((92, 62, 42.0))[None, None, :] * (tw * (0.86 + 0.28 * big))[..., None]
        im.paste(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), (x0 * K, y0 * K)); ys, xs = region(k); smo[ys, xs] = 0.04
        if not stitched:
            return
        th = Image.new("L", (w, h), 0); q = ImageDraw.Draw(th)
        T.text_center(q, (w * 0.20, h * 0.40, w * 0.80, h * 0.62), "よたか珈琲店", T.SERIF_B, 255); T.nightjar(q, w * 0.5, h * 0.24, 30 * K, 255, 0)
        m = np.asarray(th).astype(np.float32) / 255.0
        st = 0.72 + 0.28 * (((xx * 0.8 + yy * 0.35) % (5 * K)) < 3.2 * K)                                            # single stitches
        sh = np.asarray(th.filter(ImageFilter.GaussianBlur(1.5 * K)).transform(th.size, Image.AFFINE, (1, 0, -1.5 * K, 0, 1, -2 * K))).astype(np.float32) / 255.0
        base = np.asarray(im.crop(tuple(v * K for v in R[k]))).astype(np.float32) * (1 - 0.45 * sh[..., None])
        im.paste(Image.fromarray(np.clip(base * (1 - m[..., None]) + np.array((214, 188, 138.0)) * (st * m)[..., None], 0, 255).astype(np.uint8)), (x0 * K, y0 * K))
        for yh in (10, y1 - y0 - 12):                                                                     # hem seams
            for xs_ in range(0, x1 - x0, 9):
                d.line((x0 + xs_, y0 + yh, x0 + xs_ + 5, y0 + yh), fill=(140, 102, 70), width=2)
    twill("apron", True); twill("cloth", False)
    # ---- key tag: paper label under scratched plastic; metal; plastic
    fill("tag", (228, 222, 202), s=0.55); x0, y0, x1, y1 = R["tag"]
    d.text((x0 + 14, y0 + 4), "裏口", font=f(T.HAND, 44), fill=PEN); d.text((x0 + 110, y0 + 14), "BACK DOOR", font=f(T.HAND, 22), fill=PEN)
    d.text((x0 + 14, y0 + 62), "閉店後はロッカー3へ", font=f(T.HAND, 24), fill=PEN); d.line((x0 + 14, y0 + 94, x1 - 24, y0 + 96), fill=(170, 60, 48), width=2)
    for _ in range(26):
        a, b = rng.integers(x0, x1 - 30), rng.integers(y0, y1); d.line((a, b, a + int(rng.integers(8, 30)), b + int(rng.integers(-5, 6))), fill=(238, 234, 220), width=1)
    fill("plastic", (104, 34, 30), s=0.55, noise=0.12)
    fill("steel", (176, 178, 182), m=0.35, s=0.72, noise=0.07, base=10); x0, y0, x1, y1 = R["steel"]
    for _ in range(90):
        a, b = rng.integers(x0, x1 - 24), rng.integers(y0, y1); c = int(rng.integers(140, 215)); d.line((a, b, a + int(rng.integers(6, 24)), b + int(rng.integers(-2, 3))), fill=(c, c, c + 3), width=1)
    os.makedirs(OUT, exist_ok=True)
    im.save(os.path.join(OUT, "Items_Color.png"))
    z = np.zeros((N, N), np.float32)
    Image.fromarray((np.dstack([met, z, z, smo]) * 255 + 0.5).astype(np.uint8), "RGBA").save(os.path.join(OUT, "Items_Gloss.png"))


def uvr(k, s, t):
    """Atlas position of (s, t) in a cell: s to the right, t up, 0..1; two pixels inside the edge."""
    x0, y0, x1, y1 = R[k]
    return ((x0 + 2 + (x1 - x0 - 4) * s) / N, 1 - (y1 - 2 - (y1 - y0 - 4) * t) / N)


# ------------------------------------------------------------------------------------------------ the models (metres, lying on z = 0)
def sheet(mb, w, h, front, back, fn, nx, ny, thick=0.0003):
    """A sheet of paper: fn(s, t) -> (x, y, z) for s, t in 0..1; both sides, smooth."""
    P = [[fn(i / nx, k / ny) for i in range(nx + 1)] for k in range(ny + 1)]
    def nrm(i, k):
        a, b = P[k][max(0, i - 1)], P[k][min(nx, i + 1)]; c, e = P[max(0, k - 1)][i], P[min(ny, k + 1)][i]
        return norm(L.cross(sub(b, a), sub(e, c)))
    M = [[nrm(i, k) for i in range(nx + 1)] for k in range(ny + 1)]
    for k in range(ny):
        for i in range(nx):
            for c in ([(i, k), (i + 1, k), (i + 1, k + 1)], [(i, k), (i + 1, k + 1), (i, k + 1)]):          # triangles: both sides must break along the same diagonal
                ns = [M[b][a] for a, b in c]; q = [P[b][a] for a, b in c]; fn_ = L.cross(sub(q[1], q[0]), sub(q[2], q[0]))
                mb.poly_n(q, fn_, MAT, uv=[uvr(front, a / nx, b / ny) for a, b in c], nrm=ns)
                mb.poly_n([sub(P[b][a], mul(M[b][a], thick)) for a, b in c], mul(fn_, -1), MAT, uv=[uvr(back, 1 - a / nx, b / ny) for a, b in c], nrm=[mul(n, -1) for n in ns])


def remap(mb, src, cell, w, h):
    """Adds a shape made with cafe_shapes to mb, its metric UVs laid into an atlas cell."""
    q = MB(); q.extend(src)
    q.UV = [[uvr(cell, (u / w) % 1.0 if not 0 <= u / w <= 1 else u / w, (v / h) % 1.0 if not 0 <= v / h <= 1 else v / h) for u, v in f] for f in q.UV]
    # faces that wrap over the cell edge would smear: keep their corners on one side
    for f in q.UV:
        us = [p[0] for p in f]; vs = [p[1] for p in f]
        x0, _ = uvr(cell, 0, 0); x1, _ = uvr(cell, 1, 0); _, y0 = uvr(cell, 0, 0); _, y1 = uvr(cell, 0, 1)
        if max(us) - min(us) > 0.5 * (x1 - x0) or max(vs) - min(vs) > 0.5 * abs(y1 - y0):
            for i in range(len(f)):
                f[i] = uvr(cell, 0.3 + 0.1 * (i in (1, 2)), 0.3 + 0.1 * (i in (2, 3)))
    mb.extend(q)


def rounded(w, h, r, n=5):
    pts = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        pts += [(cx + r * math.cos(math.radians(a0 + 90 * i / n)), cy + r * math.sin(math.radians(a0 + 90 * i / n))) for i in range(n + 1)]
    return pts


def plate(mb, pts, z0, z1, top, bottom, side, w, h, cx=0.0, cy=0.0, b=0.0):
    """Flat piece over a convex outline, edge broken by b."""
    n = len(pts); g = lambda p, k: (cx + p[0] * k[0], cy + p[1] * k[1]); s0 = ((w - 2 * b) / w, (h - 2 * b) / h)
    mb.poly_n([(*g(p, s0), z1) for p in pts], (0, 0, 1), MAT, uv=[uvr(top, 0.5 + p[0] / w, 0.5 + p[1] / h) for p in pts])
    mb.poly_n([(*g(p, s0), z0) for p in pts], (0, 0, -1), MAT, uv=[uvr(bottom, 0.5 - p[0] / w, 0.5 + p[1] / h) for p in pts])
    one = (1.0, 1.0)
    for i in range(n):
        p, q = pts[i], pts[(i + 1) % n]; o = norm((p[0] + q[0], p[1] + q[1], 0)); e = norm((q[1] - p[1], p[0] - q[0], 0)); e = e if L.dot(e, o) > 0 else mul(e, -1)
        uv = [uvr(side, 0.2, 0.2), uvr(side, 0.3, 0.2), uvr(side, 0.3, 0.3), uvr(side, 0.2, 0.3)]
        mb.poly_n([(*g(p, one), z0 + b), (*g(q, one), z0 + b), (*g(q, one), z1 - b), (*g(p, one), z1 - b)], e, MAT, uv=uv)
        if b:
            mb.poly_n([(*g(p, one), z1 - b), (*g(q, one), z1 - b), (*g(q, s0), z1), (*g(p, s0), z1)], add(e, (0, 0, 1)), MAT, uv=uv)
            mb.poly_n([(*g(p, one), z0 + b), (*g(q, one), z0 + b), (*g(q, s0), z0), (*g(p, s0), z0)], add(e, (0, 0, -1)), MAT, uv=uv)


def back_door_key():
    m = MB()
    # key: oval bow with a hole, shoulder, blade with cuts and a groove
    cx, cy, zt, n = 0.030, 0.0, 0.0024, 18
    O = [(cx + 0.0125 * math.cos(2 * math.pi * i / n), cy + 0.0115 * math.sin(2 * math.pi * i / n)) for i in range(n)]
    I = [(cx - 0.0045 + 0.0035 * math.cos(2 * math.pi * i / n), cy + 0.0035 * math.sin(2 * math.pi * i / n)) for i in range(n)]
    U = lambda p: uvr("steel", (p[0] - 0.015) / 0.06, 0.5 + p[1] / 0.03)
    for i in range(n):
        j = (i + 1) % n
        for z, s in ((zt, 1), (0.0, -1)):
            m.poly_n([(*O[i], z), (*O[j], z), (*I[j], z), (*I[i], z)], (0, 0, s), MAT, uv=[U(O[i]), U(O[j]), U(I[j]), U(I[i])])
        a = 2 * math.pi * (i + 0.5) / n; e0, e1 = [(math.cos(2 * math.pi * k / n), math.sin(2 * math.pi * k / n), 0) for k in (i, i + 1)]
        m.poly_n([(*O[i], 0), (*O[j], 0), (*O[j], zt), (*O[i], zt)], (math.cos(a), math.sin(a), 0), MAT, uv=[U(O[i]), U(O[j])] * 2, nrm=[e0, e1, e1, e0])
        m.poly_n([(*I[i], 0), (*I[j], 0), (*I[j], zt), (*I[i], zt)], (-math.cos(a), -math.sin(a), 0), MAT, uv=[U(I[i]), U(I[j])] * 2, nrm=[mul(e0, -1), mul(e1, -1), mul(e1, -1), mul(e0, -1)])
    xs = [0.0405, 0.0445, 0.047, 0.049, 0.0515, 0.0535, 0.056, 0.058, 0.0605, 0.0625, 0.065, 0.0665, 0.069]
    lo = [-0.0062, -0.0044, -0.0044, -0.0022, -0.0044, -0.0030, -0.0030, -0.0046, -0.0016, -0.0016, -0.0042, -0.0024, 0.0006]
    hi = [0.0062, 0.0044, 0.0044, 0.0044, 0.0044, 0.0044, 0.0044, 0.0044, 0.0044, 0.0044, 0.0044, 0.0040, 0.0018]
    for i in range(len(xs) - 1):
        a, b = (xs[i], lo[i]), (xs[i + 1], lo[i + 1]); c, e = (xs[i + 1], hi[i + 1]), (xs[i], hi[i])
        for z, s in ((zt * 0.92, 1), (zt * 0.08, -1)):
            g0, g1 = 0.0008, 0.0022                                                                       # milled groove
            m.poly_n([(*a, z), (*b, z), (b[0], g0, z), (a[0], g0, z)], (0, 0, s), MAT, uv=[U(a), U(b), U((b[0], g0)), U((a[0], g0))])
            m.poly_n([(a[0], g1, z), (b[0], g1, z), (*c, z), (*e, z)], (0, 0, s), MAT, uv=[U((a[0], g1)), U((b[0], g1)), U(c), U(e)])
            zz = z - s * 0.0006
            m.poly_n([(a[0], g0, z), (b[0], g0, z), (b[0], (g0 + g1) / 2, zz), (a[0], (g0 + g1) / 2, zz)], (0, s, 1.0 * s), MAT, uv=[uvr("steel", 0.02, 0.02)] * 4)
            m.poly_n([(a[0], (g0 + g1) / 2, zz), (b[0], (g0 + g1) / 2, zz), (b[0], g1, z), (a[0], g1, z)], (0, -s, 1.0 * s), MAT, uv=[uvr("steel", 0.9, 0.9)] * 4)
        for p, q, n_ in ((a, b, -1), (c, e, 1)):
            m.poly_n([(*p, zt * 0.08), (*q, zt * 0.08), (*q, zt * 0.92), (*p, zt * 0.92)], (0, n_, 0.0) if abs(q[1] - p[1]) < 1e-5 else mul((q[1] - p[1], p[0] - q[0], 0), n_ * -1 if (p[0] - q[0]) * n_ > 0 else n_), MAT, uv=[U(p), U(q), U(q), U(p)])
    # split ring through bow and tag
    t = MB(); r = 0.0125
    tube(t, [(0.0135 + r * math.cos(2 * math.pi * i / 16), r * math.sin(2 * math.pi * i / 16), 0.0014 + 0.0016 * math.cos(2 * math.pi * i / 16)) for i in range(16)], 0.0009, "IW_Cafe_X", n=5, closed=True)
    remap(m, t, "steel", 0.08, 0.02)
    # tag: red plastic, worn white label behind clear plastic
    pts = rounded(0.058, 0.028, 0.005, 4)
    plate(m, pts, 0.0, 0.0038, "plastic", "plastic", "plastic", 0.058, 0.028, cx=-0.0285, b=0.0006)
    q = [(-0.0535, -0.0105), (-0.0085, -0.0105), (-0.0085, 0.0105), (-0.0535, 0.0105)]
    m.poly_n([(*p, 0.00388) for p in q], (0, 0, 1), MAT, uv=[uvr("tag", *st) for st in ((0, 0), (1, 0), (1, 1), (0, 1))])
    o = [(-0.0043 + 0.0022 * math.cos(2 * math.pi * i / 10), 0.0022 * math.sin(2 * math.pi * i / 10), 0.0039) for i in range(10)]
    m.poly_n(o, (0, 0, 1), MAT, uv=[uvr("steel", 0.01, 0.01)] * 10)
    return m


def apron():
    """The apron folded to a packet: three soft layers with round folds, the name on top, the strings tied round it."""
    m = MB(); w, h = 0.25, 0.19
    rng = np.random.default_rng(5)
    for k in range(3):
        z0, z1 = k * 0.012, (k + 1) * 0.012; r = 0.006; dx, dy = 0.004 * (1 - k), 0.003 * (k % 2)
        n = 6                                                                                             # fold: half round on the -y edge
        prof = [(h / 2 + dy - 0.002 * k, z0 + 0.001)] + [(-h / 2 + dy + r - r * math.sin(math.pi * i / n) - 0.001, z0 + r - r * math.cos(math.pi * i / n)) for i in range(n + 1)] + [(h / 2 + dy - 0.002 * k, z1 - 0.001)]
        x0, x1 = -w / 2 + dx + 0.002 * k, w / 2 - dx - 0.001 * k
        if k < 2:
            for i in range(len(prof) - 1):
                a, b = prof[i], prof[i + 1]; nn = (0, -(b[1] - a[1]), (b[0] - a[0])) if False else (0, (a[0] + b[0]) / 2 * 0 - (1 if 0 < i < len(prof) - 2 else 0), 1 if i == len(prof) - 2 else -1 if i == 0 else 0)
                m.poly_n([(x0, *a), (x1, *a), (x1, *b), (x0, *b)], nn, MAT, uv=[uvr("cloth", 0.05, i / 9), uvr("cloth", 0.95, i / 9), uvr("cloth", 0.95, (i + 1) / 9), uvr("cloth", 0.05, (i + 1) / 9)])
        for x, s in ((x0, -1), (x1, 1)):                                                                  # open ends
            m.poly_n([(x, *p) for p in prof], (s, 0, 0), MAT, uv=[uvr("cloth", 0.5 + p[0] / h * 0.9, 0.1 + p[1] * 4) for p in prof])
        m.poly_n([(x0, h / 2 + dy - 0.002 * k, z0 + 0.001), (x1, h / 2 + dy - 0.002 * k, z0 + 0.001), (x1, h / 2 + dy - 0.002 * k, z1 - 0.001), (x0, h / 2 + dy - 0.002 * k, z1 - 0.001)], (0, 1, 0), MAT, uv=[uvr("cloth", a, b) for a, b in ((0, 0.4), (1, 0.4), (1, 0.45), (0, 0.45))])
    nx, ny = 12, 10; bump = rng.random((ny + 1, nx + 1))
    for _ in range(2):
        bump = (bump + np.roll(bump, 1, 0) + np.roll(bump, -1, 0) + np.roll(bump, 1, 1) + np.roll(bump, -1, 1)) / 5
    def top(s, t):
        i, k = int(round(s * nx)), int(round(t * ny))
        e = min(s, 1 - s, t * 0.8, 1 - t); d = min(1.0, e * 9)
        z = 0.024 + 0.0125 * math.sqrt(max(0.0, 1 - (1 - d) ** 2)) + 0.012 * (bump[k, i] - 0.5) * d - 0.003 * math.exp(-((s - 0.5) / 0.05) ** 2)
        return ((s - 0.5) * (w - 0.004), (t - 0.5) * (h - 0.002) - 0.001, z)
    sheet(m, w, h, "apron", "cloth", top, nx, ny, thick=0.001)
    t = MB()                                                                                              # strings: round the packet and a loose bow
    zz = lambda s: top(s, 0.2)[2] + 0.0014
    tube(t, [(-w / 2 - 0.003, -0.055, 0.004), (-w / 2 - 0.003, -0.055, 0.028)] + [((s - 0.5) * w, -0.055 - 0.002 * math.sin(s * 9), zz(s)) for s in (0.05, 0.2, 0.35, 0.5, 0.65, 0.8, 0.95)] + [(w / 2 + 0.003, -0.055, 0.028), (w / 2 + 0.003, -0.055, 0.004)], 0.0022, "IW_Cafe_X", n=5)
    for s in (-1, 1):
        tube(t, [(0.0, -0.056, zz(0.5) + 0.003), (s * 0.018, -0.044, zz(0.5) + 0.007), (s * 0.034, -0.048, zz(0.6) + 0.005), (s * 0.03, -0.060, zz(0.6) + 0.003), (0.0, -0.057, zz(0.5) + 0.004)], 0.002, "IW_Cafe_X", n=5, caps=False)
        tube(t, [(0.0, -0.056, zz(0.5) + 0.003), (s * 0.016, -0.069, zz(0.5) + 0.003), (s * 0.03, -0.083, zz(0.6) + 0.001)], 0.002, "IW_Cafe_X", n=5)
    remap(m, t, "cloth", 0.4, 0.4)
    return m


def order_slip():
    m = MB(); w, h = 0.08, 0.18
    def f(s, t):
        z = 0.006 * (2 * t - 1) ** 2 + 0.010 * max(0.0, 0.18 - t) / 0.18 * (1 - s) + 0.004 * max(0.0, s - 0.7) / 0.3 * t
        return ((s - 0.5) * w, (t - 0.5) * h, z)
    sheet(m, w, h, "slip", "slip_back", f, 8, 14)
    return m


def staff_notice():
    m = MB(); w, h = 0.148, 0.21
    def f(s, t):
        z = 0.016 * abs(s - 0.5) * 2 * (0.75 + 0.25 * t) + 0.012 * abs(t - 0.5) * 2 + 0.002 * math.sin(s * 9 + t * 4)
        return ((s - 0.5) * w * 0.985, (t - 0.5) * h * 0.99, z)
    sheet(m, w, h, "notice", "paper", f, 10, 14)
    return m


def curled(name, back, w, h, crumple, seed, ny=22, nx=8):
    """A thermal receipt: rolled in at both ends; crumple adds the creases of a pocket."""
    m = MB(); rng = np.random.default_rng(seed); c = rng.random((ny + 1, nx + 1)) - 0.5
    def f(s, t):
        a = (t - 0.5) * 2; roll = max(0.0, abs(a) - 0.72) / 0.28
        y = a * h / 2 * (1 - 0.10 * roll ** 2); z = 0.0025 + 0.013 * roll ** 1.8 + 0.003 * a * a
        k = c[int(round(t * ny)), int(round(s * nx))] * crumple
        fold = crumple * 0.9 * abs(((s * 1.3 + t * 2.1 + 0.2) % 1.0) - 0.5)
        return ((s - 0.5) * w + k * 0.2, y, z + k + fold)
    sheet(m, w, h, name, back, f, nx, ny)
    return m


def pasmo():
    m = MB()
    plate(m, rounded(0.0856, 0.054, 0.0032, 6), 0.0, 0.0008, "card", "card_back", "card_back", 0.0856, 0.054, b=0.0001)
    return m


ITEMS = {"apron": apron, "back_door_key": back_door_key, "order_slip": order_slip, "staff_notice": staff_notice,
         "receipt": lambda: curled("receipt", "thermal_back", 0.058, 0.15, 0.0045, 13), "pasmo": pasmo,
         "taxi_receipt": lambda: curled("taxi", "thermal_back", 0.058, 0.12, 0.0008, 7, ny=20, nx=6)}


def main():
    atlas()
    if "--atlas" in sys.argv:
        return
    with open(os.path.join(T.REPO, "Assets", "Game", "Content", "items.json"), encoding="utf-8") as f:
        ids = [d["id"] for d in json.load(f)["items"]]
    if sorted(ids) != sorted(ITEMS):
        raise SystemExit("items.json has %s, cafe_items.py models %s" % (sorted(ids), sorted(ITEMS)))
    wlib.reset_scene()
    L.MAT_COLORS[MAT] = ((1, 1, 1), None); L.MAT_COLORS["IW_Cafe_X"] = ((1, 1, 1), None)
    obs = []
    for k in ids:
        mb = ITEMS[k]()
        mb.MI = [0] * len(mb.F); mb.mats = [MAT]                                                          # one material, one atlas
        lo = min(v[2] for v in mb.V); mb.V = [(-x, -y, z - lo) for x, y, z in mb.V]                       # half a turn: the FBX axes make Blender's -Y Unity's +Z,
        mb.N = [None if n is None else [(-a, -b, c) for a, b, c in n] for n in mb.N]                      # and the top edge has to point to +Z there
        obs.append(mb.to_object(k)); t = mb.tris(); print("[items] %-14s %4d tris" % (k, t))
        if not 60 <= t <= 1100:
            raise SystemExit("%s: %d triangles" % (k, t))
    wlib.export_fbx(os.path.join(OUT, "Items.fbx"), obs)
    if "--preview" in sys.argv:
        preview(obs, sys.argv[sys.argv.index("--preview") + 1])


def preview(obs, out):
    import bpy
    from mathutils import Vector
    m = L.get_mat(MAT); nt = m.node_tree; b = nt.nodes["Principled BSDF"]; t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(OUT, "Items_Color.png")); nt.links.new(t.outputs["Color"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.5
    s = bpy.context.scene; cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); s.collection.objects.link(cam); s.camera = cam; cam.data.clip_start = 0.01
    la = bpy.data.objects.new("l", bpy.data.lights.new("l", "AREA"));  la.data.size = 0.3; s.collection.objects.link(la)
    w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.2, 0.2, 0.22, 1)
    s.render.engine = "CYCLES"; s.cycles.samples = 12; s.cycles.use_denoising = True; s.render.resolution_x = s.render.resolution_y = 420; s.view_settings.view_transform = "Standard"; s.render.threads_mode = "FIXED"; s.render.threads = 2
    ims = []
    for o in obs:
        for q in obs:
            q.hide_render = q is not o
        c = sum((Vector(v.co) for v in o.data.vertices), Vector()) / len(o.data.vertices); r = max((Vector(v.co) - c).length for v in o.data.vertices)
        cam.location = c + Vector((-0.25, 1.3, 2.2)).normalized() * r * 2.9; cam.rotation_euler = (c - cam.location).to_track_quat("-Z", "Y").to_euler(); la.location = c + Vector((-0.5, 0.4, 0.6)) * r * 4; la.data.energy = 5 * r * r * 16; la.data.size = r; la.rotation_euler = (c - la.location).to_track_quat("-Z", "Y").to_euler()
        s.render.filepath = "/tmp/item.png"; bpy.ops.render.render(write_still=True); ims.append(Image.open("/tmp/item.png").convert("RGB").copy())
    S = Image.new("RGB", (420 * 4, 840))
    for i, a in enumerate(ims):
        S.paste(a, (i % 4 * 420, i // 4 * 420))
    S.save(out)


if __name__ == "__main__":
    main()
