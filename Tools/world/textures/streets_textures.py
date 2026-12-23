"""streets_textures.py - procedural textures of the streets owner (WORLD.md "Materials"; brief W§3, W§5, W§5a).

Writes Assets/Iwatsuki/Art/Textures/Streets_<Name>/Streets_<Name>_Color.png (+ _Normal, _Emission) at 1024 x 1024.
Everything is own work: numpy noise + Pillow drawing, fixed seeds, deterministic. Japanese text uses Noto Sans CJK JP
(SIL OFL 1.1, /usr/share/fonts/opentype/noto/). Text follows W§5a: real public names only (岩槻駅, 国道122号, 県道2号, 本町,
さいたま市岩槻区本町 + chōme, 愛宕神社, 時の鐘, 岩槻人形博物館), generic regulatory text, invented shop names from
Tools/world/layout/NAMES.md (ともしびマート, ひばり駐車場). No logos, no house numbers.

Run:  /home/user/bpyvenv/bin/python Tools/world/textures/streets_textures.py   (about 30 s)
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
OUT = os.path.join(REPO, "Assets", "Iwatsuki", "Art", "Textures")
LAYOUT = os.path.join(REPO, "Assets", "Iwatsuki", "Layout", "iwatsuki_layout.json")
FONT_DIR = "/usr/share/fonts/opentype/noto/"
N = 1024
WRITTEN = []


# ---------------------------------------------------------------- helpers
def font(size, bold=True, serif=False):
    fn = ("NotoSerifCJK-" if serif else "NotoSansCJK-") + ("Bold" if bold else "Regular") + ".ttc"
    return ImageFont.truetype(os.path.join(FONT_DIR, fn), size, index=0)  # index 0 = JP


def save(name, img, kind="Color"):
    d = os.path.join(OUT, "Streets_" + name)
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, "Streets_%s_%s.png" % (name, kind))
    if img.size != (N, N):
        img = img.resize((N, N), Image.LANCZOS)
    img.save(p, optimize=True)
    WRITTEN.append(os.path.relpath(p, REPO))
    return p


def rng(tag):
    return np.random.default_rng(abs(hash_str(tag)) % (2 ** 32))


def hash_str(s):
    h = 2166136261
    for ch in s.encode("utf-8"):
        h = ((h ^ ch) * 16777619) & 0xFFFFFFFF
    return h


def pnoise(seed, scale, n=N):
    """Periodic (tileable) smooth noise, zero mean, unit std; `scale` = feature size in px."""
    r = rng("noise:%s" % seed)
    w = r.standard_normal((n, n))
    f = np.fft.fftfreq(n)
    fx, fy = np.meshgrid(f, f)
    g = np.exp(-(fx ** 2 + fy ** 2) * (scale ** 2) * 2.0)
    out = np.real(np.fft.ifft2(np.fft.fft2(w) * g))
    return (out - out.mean()) / (out.std() + 1e-9)


def fbm(seed, scales=(64, 24, 8, 3), weights=(1.0, 0.6, 0.35, 0.25), n=N):
    acc = np.zeros((n, n))
    for i, (s, w) in enumerate(zip(scales, weights)):
        acc += w * pnoise("%s:%d" % (seed, i), s, n)
    return acc / sum(weights)


def to_img(rgb):
    return Image.fromarray(np.clip(rgb * 255.0 + 0.5, 0, 255).astype(np.uint8), "RGB")


def colourise(base, var, *fields):
    """base rgb (0-1) + sum of (field * amount) applied to all channels."""
    out = np.ones((N, N, 3)) * np.array(base)
    for f, amt in zip(var[0::2], var[1::2]):
        out += (f * amt)[..., None]
    return out


def normal_from_height(h, strength=2.0):
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * strength
    gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * strength
    nz = np.ones_like(h)
    l = np.sqrt(gx ** 2 + gy ** 2 + nz ** 2)
    # OpenGL convention (Unity): green = +V. Image rows go down, so flip gy.
    n = np.stack([-gx / l, gy / l, nz / l], -1)
    return to_img(n * 0.5 + 0.5)


def rgba(rgb_arr, alpha):
    a = np.clip(alpha * 255 + 0.5, 0, 255).astype(np.uint8)
    c = np.clip(rgb_arr * 255 + 0.5, 0, 255).astype(np.uint8)
    return Image.fromarray(np.dstack([c, a]), "RGBA")


def text_fit(draw, box, text, colour, fnt_size, bold=True, vertical=False, stretch=None, serif=False, anchor="mm"):
    """Draw text centred in box (x0, y0, x1, y1), shrinking the font until it fits."""
    x0, y0, x1, y1 = box
    size = fnt_size
    while size > 6:
        f = font(size, bold, serif)
        if vertical:
            hs = [f.getbbox(ch) for ch in text]
            tw = max(b[2] - b[0] for b in hs)
            th = size * 1.05 * len(text)
        else:
            b = draw.textbbox((0, 0), text, font=f)
            tw, th = b[2] - b[0], b[3] - b[1]
        if tw <= (x1 - x0) and th <= (y1 - y0):
            break
        size -= 2
    f = font(size, bold, serif)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    if vertical:
        y = cy - size * 1.05 * len(text) / 2 + size * 0.5
        for ch in text:
            if ch in VERT_ROTATE:      # long vowel / dashes stand vertical in tategaki (review 2026-12-09)
                t = Image.new("RGBA", (int(size * 1.3), int(size * 1.3)), (0, 0, 0, 0))
                ImageDraw.Draw(t).text((t.width / 2, t.height / 2), ch, fill=colour, font=f, anchor="mm")
                t = t.rotate(-90, resample=Image.BICUBIC)
                draw._image.paste(t, (int(cx - t.width / 2), int(y - t.height / 2)), t)
            else:
                draw.text((cx, y), ch, fill=colour, font=f, anchor="mm")
            y += size * 1.05
    else:
        draw.text((cx, cy), text, fill=colour, font=f, anchor=anchor)
    return size


VERT_ROTATE = set("ー－-—―〜～…‥")   # characters turned 90 deg in vertical writing


def canvas(w, h, colour):
    return Image.new("RGB", (w, h), colour)


# ---------------------------------------------------------------- ground surfaces
def asphalt(name, seed, base, patches, cracks, metres):
    """Asphalt with patched rectangles and crack-seal lines (W§5 'Road markings ... patched rectangles and crack-seal lines')."""
    r = rng(seed)
    big = fbm(seed + "b", (200, 50, 12), (1, 0.5, 0.4))
    fine = pnoise(seed + "f", 1.2)
    speck = (r.random((N, N)) > 0.985).astype(float) - (r.random((N, N)) > 0.99).astype(float)
    lum = base + 0.012 * big + 0.03 * fine + 0.05 * speck
    rgb = np.stack([lum * 0.99, lum, lum * 1.02], -1)
    img = to_img(rgb)
    d = ImageDraw.Draw(img)
    px = N / metres
    height = np.zeros((N, N))
    for i in range(patches):
        w = int(r.uniform(0.6, 2.0) * px)
        h = int(r.uniform(0.4, 1.4) * px)
        gx, gy = i % 3, (i // 3) % 3     # spread over a jittered 3 x 3 grid
        x = int((gx + r.uniform(0.15, 0.85)) * N / 3 - w / 2)
        y = int((gy + r.uniform(0.15, 0.85)) * N / 3 - h / 2)
        x, y = max(4, min(N - w - 4, x)), max(4, min(N - h - 4, y))
        tone = r.choice([-0.07, -0.05, 0.04, 0.06])
        sub = np.asarray(img.crop((x, y, x + w, y + h))).astype(float) / 255
        sub = np.clip(sub * (1 + tone * 3) + tone * 0.3, 0, 1)
        img.paste(to_img(sub), (x, y))
        d.rectangle((x, y, x + w, y + h), outline=(30, 30, 31), width=3)
    for i in range(cracks):
        x, y = r.uniform(0.1, 0.9) * N, r.uniform(0.1, 0.9) * N
        ang = r.uniform(0, math.pi)
        pts = [(x, y)]
        for k in range(int(r.uniform(8, 22))):
            ang += r.normal(0, 0.35)
            x = min(N - 6, max(6, x + math.cos(ang) * 18))
            y = min(N - 6, max(6, y + math.sin(ang) * 18))
            pts.append((x, y))
        d.line(pts, fill=(28, 28, 29), width=int(r.uniform(3, 6)), joint="curve")
    img = img.filter(ImageFilter.GaussianBlur(0.6))
    save(name, img)
    height = 0.5 * fine + 0.8 * speck
    save(name, normal_from_height(height, 0.9), "Normal")


def block_pattern(name, seed, palette_fn, bw, bh, metres, joint=0.008, base_joint=(0.33, 0.32, 0.30), offset_rows=True):
    """Concrete block paving, bw x bh metre blocks in running bond, coloured by palette_fn(col, row, rng) -> rgb."""
    r = rng(seed)
    px = N / metres
    nx, ny = int(round(metres / bw)), int(round(metres / bh))
    noise = fbm(seed + "n", (40, 10, 2), (0.5, 0.4, 0.6))
    img = np.ones((N, N, 3)) * np.array(base_joint)
    height = np.zeros((N, N))
    jp = max(2, int(joint * px))
    for j in range(ny):
        y0 = int(j * N / ny)
        y1 = int((j + 1) * N / ny)
        off = (0.5 if (offset_rows and j % 2) else 0.0)
        for i in range(nx + 1):
            x0 = int((i - off) * N / nx)
            x1 = int((i + 1 - off) * N / nx)
            col = np.array(palette_fn(i % nx, j, r)) * (1 + r.normal(0, 0.04))
            xs = slice(max(0, x0 + jp), min(N, x1 - jp))
            ys = slice(y0 + jp, y1 - jp)
            if xs.start >= xs.stop:
                continue
            img[ys, xs] = col
            height[ys, xs] = 1.0
            # wrap the half block at the left edge
            if x0 < 0:
                img[ys, N + x0 + jp:N] = col
                height[ys, N + x0 + jp:N] = 1.0
    img *= (1 + 0.06 * noise)[..., None]
    rgb = np.clip(img, 0, 1)
    save(name, to_img(rgb))
    save(name, normal_from_height(height * 0.6 + 0.08 * noise, 1.5), "Normal")


def tex_ground():
    asphalt("Asphalt", "asph1", 0.30, patches=0, cracks=0, metres=8.0)   # patches / crack seal: decals
    asphalt("AsphaltPatch", "asph3", 0.235, patches=0, cracks=0, metres=8.0)  # newer, darker patch asphalt (decals)
    asphalt("AsphaltLane", "asph2", 0.33, patches=0, cracks=0, metres=8.0)  # cracks: IW/Town (one crack in an 8 m tile repeats down the lane)

    def redgrey(i, j, r):
        # Pref Rd 2 (W§2.2, W§3.6): terracotta-red and grey-beige blocks; satellite shows a pink dotted pattern
        if (i % 4 == 1 and j % 4 in (1, 2)) or (i % 4 == 3 and j % 4 in (3, 0)):
            return (0.56, 0.30, 0.25)
        return (0.62, 0.59, 0.54)
    block_pattern("PaveRedGrey", "prg", redgrey, 0.2, 0.1, 2.0)

    def redbrown(i, j, r):
        # W§2.2: red-brown paving blocks in front of the brick building on Route 122
        return (0.42, 0.24, 0.19) if r.random() > 0.2 else (0.36, 0.21, 0.17)
    block_pattern("PaveRedBrown", "prb", redbrown, 0.2, 0.1, 2.0)

    def grey(i, j, r):
        v = 0.55 + r.normal(0, 0.02)
        return (v, v * 0.99, v * 0.96)
    block_pattern("PaveConcrete", "pcon", grey, 0.3, 0.3, 2.4, offset_rows=False)

    def stone(i, j, r):
        v = 0.50 + r.normal(0, 0.035)
        return (v, v, v * 1.01)
    block_pattern("PlazaStone", "pst", stone, 0.6, 0.3, 3.6, joint=0.006)

    # generic cast concrete (kerbs, gutters, poles, posts)
    n1 = fbm("conc", (90, 30, 6, 1.5), (1, 0.6, 0.4, 0.4))
    streak = pnoise("concs", 30)
    streak = np.repeat(streak.mean(0, keepdims=True), N, 0) * 0.5 + streak * 0.2  # vertical streaks
    lum = 0.60 + 0.035 * n1 - 0.03 * np.clip(streak, 0, None)
    save("Concrete", to_img(np.stack([lum, lum * 0.995, lum * 0.97], -1)))
    save("Concrete", normal_from_height(n1 * 0.3, 1.0), "Normal")

    # ballast (railway): grey-brown angular stones
    r = rng("ballast")
    img = np.zeros((N, N, 3))
    vor = np.full((N, N), 9e9)
    idx = np.zeros((N, N), int)
    pts = r.random((900, 2)) * N
    yy, xx = np.mgrid[0:N, 0:N]
    cols = []
    for k, (px_, py_) in enumerate(pts):
        x0, x1 = int(px_ - 40), int(px_ + 40)
        y0, y1 = int(py_ - 40), int(py_ + 40)
        for ox in (-N, 0, N):
            for oy in (-N, 0, N):
                xa, xb = max(0, x0 + ox), min(N, x1 + ox)
                ya, yb = max(0, y0 + oy), min(N, y1 + oy)
                if xa >= xb or ya >= yb:
                    continue
                dd = (xx[ya:yb, xa:xb] - (px_ + ox)) ** 2 + (yy[ya:yb, xa:xb] - (py_ + oy)) ** 2
                m = dd < vor[ya:yb, xa:xb]
                vor[ya:yb, xa:xb][m] = dd[m]
                idx[ya:yb, xa:xb][m] = k
        v = r.uniform(0.32, 0.52)
        cols.append((v * 1.04, v, v * 0.93))
    cols = np.array(cols)
    img = cols[idx]
    # edge darkening between stones
    edge = (idx != np.roll(idx, 1, 0)) | (idx != np.roll(idx, 1, 1))
    img[edge] *= 0.35
    h = np.sqrt(np.clip(1600 - vor, 0, None)) / 40.0
    img *= (0.75 + 0.35 * h)[..., None]
    save("Ballast", to_img(np.clip(img, 0, 1)))
    save("Ballast", normal_from_height(h * 3.0, 1.0), "Normal")

    # dirt + gravel for empty lots
    n2 = fbm("dirt", (120, 40, 10, 2), (1, 0.7, 0.5, 0.6))
    gr = (rng("dirtg").random((N, N)) > 0.93).astype(float)
    gr = np.asarray(Image.fromarray((gr * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3))).astype(float) / 255
    base = np.stack([0.40 + 0.05 * n2, 0.35 + 0.045 * n2, 0.28 + 0.04 * n2], -1)
    base = base * (1 - gr[..., None] * 0.3) + gr[..., None] * np.array([0.55, 0.53, 0.50]) * 0.3
    save("Dirt", to_img(np.clip(base, 0, 1)))
    save("Dirt", normal_from_height(n2 * 0.4 + gr * 0.6, 1.0), "Normal")

    # tilled soil for vegetable plots: furrows every 0.6 m (tile 3 m -> 5 furrows)
    yy = np.mgrid[0:N, 0:N][0]
    furrow = np.sin(yy / N * 2 * math.pi * 5) * 0.5 + 0.5
    n3 = fbm("soil", (60, 12, 2), (1, 0.6, 0.6))
    lum = 0.20 + 0.06 * furrow + 0.03 * n3
    save("Soil", to_img(np.stack([lum * 1.25, lum * 1.0, lum * 0.78], -1)))
    save("Soil", normal_from_height(furrow * 2.0 + n3 * 0.3, 1.0), "Normal")

    # rust (rails, old steel)
    n4 = fbm("rust", (50, 12, 3), (1, 0.6, 0.5))
    rgb = np.stack([0.38 + 0.07 * n4, 0.22 + 0.04 * n4, 0.15 + 0.03 * n4], -1)
    save("Rust", to_img(np.clip(rgb, 0, 1)))


def tex_u1():
    """U1 (asset upgrade, Tools/world/upgrade/streets_U1.md): second main-road asphalt, U-gutter lid, contact-shadow decal."""
    # Asphalt2: worn main-road asphalt with exposed aggregate (lighter stones in a darker binder), mean held at Asphalt x 1.03
    r = rng("asph4")
    big = fbm("asph4b", (260, 70, 16), (1, 0.6, 0.4))
    fine = pnoise("asph4f", 1.0)
    lum = 0.29 + 0.016 * big + 0.028 * fine
    stones = np.zeros((N, N))
    for k in range(9000):
        x, y = r.integers(0, N, 2)
        rad = r.uniform(1.0, 3.2)
        v = r.uniform(0.06, 0.16) * (1 if r.random() < 0.75 else -0.6)
        x0, x1, y0, y1 = max(0, x - 4), min(N, x + 5), max(0, y - 4), min(N, y + 5)
        yy, xx = np.mgrid[y0:y1, x0:x1]
        msk = (xx - x) ** 2 + (yy - y) ** 2 <= rad * rad
        stones[y0:y1, x0:x1][msk] = v
    wear = np.clip(fbm("asph4w", (180, 40), (1, 0.5)), -1, 1)
    lum = lum + stones * (0.6 + 0.4 * np.clip(wear, 0, 1))
    lum *= (0.3013 * 1.03) / lum.mean()
    rgb = np.stack([lum * 0.99, lum, lum * 1.015], -1)
    save("Asphalt2", to_img(np.clip(rgb, 0, 1)).filter(ImageFilter.GaussianBlur(0.5)))
    save("Asphalt2", normal_from_height(0.4 * fine + 6.0 * np.abs(stones), 0.8), "Normal")

    # U-gutter lid 0.6 x 0.3 m (UV 0-1 per lid, u along): cast concrete, two lifting slots, worn darker edges
    W_, H_ = 1200, 600
    n1 = fbm("lid", (60, 20, 4, 1.2), (1, 0.6, 0.4, 0.4), n=N)
    n1 = np.asarray(Image.fromarray(((n1 * 0.15 + 0.5) * 255).clip(0, 255).astype(np.uint8)).resize((W_, H_))).astype(float) / 255 - 0.5
    lum = 0.58 + 0.08 * n1
    height = np.ones((H_, W_))
    yy, xx = np.mgrid[0:H_, 0:W_]
    edge = np.minimum(np.minimum(xx, W_ - 1 - xx), np.minimum(yy, H_ - 1 - yy))
    lum *= 1 - 0.22 * np.clip(1 - edge / 40.0, 0, 1)
    for cx in (110, W_ - 110):
        m_ = (np.abs(xx - cx) < 30) & (np.abs(yy - H_ / 2) < 75)
        lum[m_] = 0.07
        height[m_] = 0.0
        ring = (np.abs(xx - cx) < 40) & (np.abs(yy - H_ / 2) < 85) & ~m_
        lum[ring] *= 0.8
    img = Image.fromarray((np.clip(np.stack([lum, lum * 0.995, lum * 0.97], -1), 0, 1) * 255 + 0.5).astype(np.uint8), "RGB")
    save("GutterLid", img)
    hmap = np.asarray(Image.fromarray((height * 255).astype(np.uint8)).resize((N, N))).astype(float) / 255
    save("GutterLid", normal_from_height(hmap * 2.0 + 0.2 * pnoise("lidn", 3), 1.2), "Normal")

    # contact shadow decal: black, alpha 0.62 at v = 0 (the object's foot) fading to 0 at v = 1, slight noise along u
    v = np.linspace(1, 0, N)[:, None] * np.ones((1, N))     # image row 0 = v 1
    a = 0.62 * (1 - v) ** 1.7 * (0.85 + 0.15 * pnoise("cs", 30))
    save("ContactShadow", rgba(np.zeros((N, N, 3)), np.clip(a, 0, 1)))


def tex_walls():
    # concrete block wall: 390 x 190 mm blocks on 400 x 200 mm modules (W§5); tile 1.6 m x 1.6 m
    for name, seed, rust in (("BlockWall", "bw", 0.0), ("BlockWallRusty", "bwr", 1.0)):
        r = rng(seed)
        img = np.ones((N, N, 3)) * np.array([0.46, 0.46, 0.44])
        height = np.zeros((N, N))
        px = N / 1.6
        jp = int(0.006 * px)
        for j in range(8):
            y0, y1 = int(j * 0.2 * px), int((j + 1) * 0.2 * px)
            off = 0.2 * px if j % 2 else 0
            for i in range(5):
                x0, x1 = int(i * 0.4 * px - off), int((i + 1) * 0.4 * px - off)
                v = 0.60 + r.normal(0, 0.025)
                for a, b in ((x0, x1), (x0 + N, x1 + N)):
                    a2, b2 = max(0, a + jp), min(N, b - jp)
                    if a2 < b2:
                        img[y0 + jp:y1 - jp, a2:b2] = (v, v * 0.99, v * 0.95)
                        height[y0 + jp:y1 - jp, a2:b2] = 1
        n = fbm(seed + "n", (100, 25, 4, 1.2), (1, 0.6, 0.4, 0.5))
        img *= (1 + 0.07 * n)[..., None]
        # dark rain streaks from the top + green-black algae at the foot
        st = pnoise(seed + "s", 12)
        st = np.repeat(st[:1], N, 0)
        yy = np.mgrid[0:N, 0:N][0] / N
        img *= (1 - 0.12 * np.clip(st, 0, None) * (1 - yy) ** 0.5)[..., None]
        img *= (1 - 0.18 * np.clip((yy - 0.8) / 0.2, 0, 1) * (0.6 + 0.4 * n))[..., None]
        if rust:
            rs = np.clip(pnoise(seed + "r", 40) * 0.8 + 0.2 * st, 0, None) * (0.4 + 0.6 * (1 - yy))
            tint = np.array([0.50, 0.30, 0.18])
            a = np.clip(rs * 0.55, 0, 0.7)[..., None]
            img = img * (1 - a) + tint * a * 1.0
        save(name, to_img(np.clip(img, 0, 1)))
        save(name, normal_from_height(height * 0.5 + 0.1 * n, 1.5), "Normal")

    # decorative pierced block row (cutout): 4 blocks across, drawn 4:1 and stretched to square
    W, H = 1024, 256
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for i in range(4):
        x0 = i * 256
        d.rectangle((x0 + 2, 2, x0 + 253, 253), fill=(150, 149, 143, 255))
        # cross-and-circle pierced pattern
        d.ellipse((x0 + 38, 38, x0 + 218, 218), fill=(0, 0, 0, 0))
        d.rectangle((x0 + 118, 30, x0 + 138, 226), fill=(150, 149, 143, 255))
        d.rectangle((x0 + 30, 118, x0 + 226, 138), fill=(150, 149, 143, 255))
    save("BlockPierced", img.resize((N, N), Image.NEAREST))

    # weathered board fence: vertical boards 0.15 m with gaps, tile 1.2 m wide (stretched to height 1.2 m)
    r = rng("board")
    img = np.zeros((N, N, 3))
    px = N / 1.2
    gr = fbm("boardg", (300, 6, 1.5), (0.2, 1.0, 0.3))
    # wood grain: stretch noise vertically
    grain = np.asarray(Image.fromarray(((pnoise("bgr", 2) * 0.2 + 0.5) * 255).clip(0, 255).astype(np.uint8)).resize((N, N // 16)).resize((N, N))).astype(float) / 255 - 0.5
    height = np.zeros((N, N))
    for i in range(8):
        x0, x1 = int(i * 0.15 * px), int((i + 1) * 0.15 * px)
        v = r.uniform(0.33, 0.43)
        img[:, x0 + 6:x1 - 6] = (v, v * 0.92, v * 0.82)
        height[:, x0 + 6:x1 - 6] = 1
    img *= (1 + 0.25 * grain + 0.05 * gr)[..., None]
    yy = np.mgrid[0:N, 0:N][0] / N
    img *= (1 - 0.25 * np.clip((yy - 0.75) / 0.25, 0, 1))[..., None]
    # two horizontal rails behind the gaps (dark)
    save("BoardFence", to_img(np.clip(img, 0, 1)))
    save("BoardFence", normal_from_height(height * 0.6 + grain * 0.4, 1.5), "Normal")

    # chain-link (cutout), 50 mm diamonds, tile 0.5 m
    sc = 4
    big = Image.new("RGBA", (N * sc // 2, N * sc // 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    M = big.size[0]
    step = M / 10
    for k in range(-12, 13):
        d.line([(k * step, 0), (k * step + M, M)], fill=(160, 162, 160, 255), width=int(sc * 2.2))
        d.line([(k * step + M, 0), (k * step, M)], fill=(160, 162, 160, 255), width=int(sc * 2.2))
    save("ChainLink", big.resize((N, N), Image.LANCZOS))

    # steel bar fence (cutout): black vertical bars every 0.12 m, tile 1.2 m wide, stretched to the fence height
    img = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for i in range(10):
        x = (i + 0.5) * N / 10
        d.rectangle((x - 9, 0, x + 9, N), fill=(24, 24, 25, 255))
    save("SteelBars", img)

    # yellow-black diagonal stripes (guard sleeves, barriers, lock plates), tile 0.5 m
    img = Image.new("RGB", (N, N), (20, 20, 20))
    d = ImageDraw.Draw(img)
    for k in range(-4, 6):
        x = k * N / 4
        d.polygon([(x, 0), (x + N / 8, 0), (x + N / 8 + N, N), (x + N, N)], fill=(222, 178, 32))
    save("StripeYB", img)
    # red-white stripes (road-closed barriers, hoarding feet)
    img = Image.new("RGB", (N, N), (236, 236, 232))
    d = ImageDraw.Draw(img)
    for k in range(-4, 6):
        x = k * N / 4
        d.polygon([(x, 0), (x + N / 8, 0), (x + N / 8 + N, N), (x + N, N)], fill=(190, 30, 30))
    save("StripeRW", img)


def tex_drains():
    # gutter cover slabs: 0.5 m long concrete slabs with two lifting notches; every 4th is a steel grate. Tile 2 m x 0.4 m.
    W, H = 2000, 400
    img = Image.new("RGB", (W, H), (70, 70, 68))
    d = ImageDraw.Draw(img)
    r = rng("gutter")
    for i in range(4):
        x0 = i * 500
        if i == 3:
            d.rectangle((x0 + 6, 6, x0 + 494, 394), fill=(52, 50, 48))
            for k in range(22):
                xx = x0 + 22 + k * 21
                d.rectangle((xx, 20, xx + 9, 380), fill=(12, 12, 12))
        else:
            v = int(r.uniform(140, 160))
            d.rectangle((x0 + 6, 6, x0 + 494, 394), fill=(v, v, v - 4))
            d.rectangle((x0 + 6, 160, x0 + 30, 240), fill=(30, 30, 30))
            d.rectangle((x0 + 470, 160, x0 + 494, 240), fill=(30, 30, 30))
    arr = np.asarray(img).astype(float) / 255
    n = pnoise("gutn", 6)[:H, :W] if False else None
    save("GutterCover", img)

    # manhole: own pattern (concentric ring + hexagon lattice), not a real city emblem
    img = Image.new("RGB", (N, N), (40, 40, 40))
    d = ImageDraw.Draw(img)
    c = N / 2
    d.ellipse((8, 8, N - 8, N - 8), fill=(62, 60, 58))
    d.ellipse((60, 60, N - 60, N - 60), fill=(50, 49, 47))
    for ring in (380, 250):
        d.ellipse((c - ring, c - ring, c + ring, c + ring), outline=(78, 76, 72), width=14)
    for a in range(0, 360, 15):
        x, y = c + math.cos(math.radians(a)) * 440, c + math.sin(math.radians(a)) * 440
        d.ellipse((x - 10, y - 10, x + 10, y + 10), fill=(80, 78, 74))
    for gx in range(-6, 7):
        for gy in range(-6, 7):
            x = c + gx * 52 + (gy % 2) * 26
            y = c + gy * 45
            if (x - c) ** 2 + (y - c) ** 2 < 220 ** 2:
                d.regular_polygon((x, y, 18), 6, fill=(74, 72, 68))
    save("Manhole", img)


# ---------------------------------------------------------------- road markings (cutout, paint on transparent)
def wear_glyphs(img, seed, size):
    """Worn road text. Graphics round 2 (P2): the cut-out edge is the stencil's edge, only a little frayed; what the wheels take is decided by
    IW/Town, grain by grain. Alpha therefore holds two things: under 0.5 = no paint, 0.5 to 1 = how long the paint sticks at this point (the
    same order as on the lines, TownRoad_Paint_Color.png of town_road.py, 2 m tile). size = (width, length) of the quad in metres."""
    a = np.asarray(img).astype(np.float64) / 255.0
    al = a[..., 3]
    bl = np.asarray(Image.fromarray((al * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.0))).astype(np.float64) / 255.0
    keep = bl > 0.5 + 0.14 * pnoise(seed + ":e", 5.0) + 0.10 * pnoise(seed + ":e2", 14.0)
    coat = np.asarray(Image.open(os.path.join(OUT, "TownRoad", "TownRoad_Paint_Color.png")), np.float64) / 255.0
    n = coat.shape[0]
    k = 3                                                         # samples per texel and direction
    y, x = (np.mgrid[0:N * k, 0:N * k] + 0.5) / (N * k)
    c = coat[(y * size[1] / 2.0 * n).astype(int) % n, (x * size[0] / 2.0 * n).astype(int) % n].reshape(N, k, N, k, 4).mean((1, 3))
    al2 = np.where(keep, 0.53 + 0.47 * c[..., 3], np.minimum(bl, 0.35))
    rgb = np.where(al[..., None] > 0.02, a[..., :3], a[al > 0.5][:, :3].mean(0)) * (c[..., :3] / 0.95)
    return rgba(rgb, al2)


def tex_paint_wear():
    """U1 round 2: greyscale wear for the paint lines (IW_Mark_White / Orange / Green / Ochre tint it), 2 m tile, u across, v along:
    asphalt grains showing through in worn zones, tyre-abrasion streaks along the line, slight dirt. Mean about 0.90."""
    wear = np.clip(0.5 + 0.5 * pnoise("pw:wear", 110.0), 0, 1)
    streak = np.repeat(pnoise("pw:streak", 18.0)[:1, :], N, 0) * 0.5 + np.repeat(pnoise("pw:streak2", 4.0)[:1, :], N, 0) * 0.25
    grains = pnoise("pw:grain", 1.4)
    dots = (grains > 2.1 - 1.2 * wear).astype(np.float64)
    dots = np.asarray(Image.fromarray((dots * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7))).astype(np.float64) / 255.0
    v = 0.965 + 0.025 * fbm("pw:fbm", (40, 12, 4), (1.0, 0.5, 0.3)) - 0.04 * wear * np.clip(streak, 0, 2) - 0.03 * wear
    v = v * (1 - dots) + 0.36 * dots
    v = np.clip(v, 0, 1)
    save("PaintWear", to_img(np.dstack([v, v, v])))
    print("[streets] PaintWear mean %.4f" % v.mean())


def tex_markings():
    white = (235, 235, 228, 255)
    # Road text (W§5): read like vertical writing from the driver's seat: the first character is the farthest (image top =
    # v 1 = the marking's `facing` end), every character stands upright towards v = 1. Each glyph is ELONGATED along the lane
    # (review 2026-12-09: before, the glyphs came out square on the road): drawn square, then stretched to GLYPH_W x cell
    # length in metres on a canvas with the quad's true aspect (200 px per m both ways) before the square 1024 resize, which
    # the quad's UVs undo. 止まれ quad 1.5 x 5.0 m (3 cells of 1.67 m, glyph 1.0 m wide: 1.6x elongated), 県道2号 1.5 x 6 m.
    PXM, GLYPH_W = 200, 1.0
    for name, text, qw, ql in (("Mark_Tomare", "止まれ", 1.5, 5.0), ("Mark_Pref2", "県道2号", 1.5, 6.0)):
        n = len(text)
        img = Image.new("RGBA", (int(qw * PXM), int(ql * PXM)), (0, 0, 0, 0))
        cell = ql / n
        f = font(540)
        for k, ch in enumerate(text):
            tile = Image.new("RGBA", (600, 600), (0, 0, 0, 0))
            ImageDraw.Draw(tile).text((300, 300), ch, fill=white, font=f, anchor="mm")
            bb = tile.getbbox() or (0, 0, 600, 600)
            g = tile.crop(bb).resize((int(GLYPH_W * PXM), int((cell - 0.12) * PXM)), Image.LANCZOS)
            img.alpha_composite(g, (int((qw - GLYPH_W) / 2 * PXM), int((k * cell + 0.06) * PXM)))
        save(name, wear_glyphs(img.resize((N, N), Image.LANCZOS), name, (qw, ql)))
    # 122 route number: digits side by side across the lane, stretched along the driving direction; quad 1.8 x 3.6 m
    img = Image.new("RGBA", (900, 600), (0, 0, 0, 0))
    ImageDraw.Draw(img).text((450, 300), "122", fill=white, font=font(520), anchor="mm")
    save("Mark_122", wear_glyphs(img.resize((N, N), Image.LANCZOS), "Mark_122", (1.8, 3.6)))
    # blue bicycle arrow (Pref Rd 2, W§2.2): arrow + bicycle pictogram, quad 0.9 m wide x 2.4 m long, arrow points to v = 1
    img = Image.new("RGBA", (400, 1066), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    blue = (40, 95, 190, 255)
    d.polygon([(200, 20), (380, 260), (280, 260), (280, 560), (120, 560), (120, 260), (20, 260)], fill=blue)
    # bicycle pictogram, side view, below the arrow (image top = v 1 = the far end; nothing is flipped)
    for cx in (110, 290):
        d.ellipse((cx - 80, 700, cx + 80, 860), outline=blue, width=22)
    d.line([(110, 780), (180, 680), (290, 780)], fill=blue, width=20)
    d.line([(180, 680), (260, 680), (290, 780)], fill=blue, width=20)
    d.line([(180, 680), (165, 640)], fill=blue, width=20)
    d.line([(260, 680), (270, 630)], fill=blue, width=20)
    save("Mark_BikeArrow", wear_glyphs(img.resize((N, N), Image.LANCZOS), "Mark_BikeArrow", (0.9, 2.4)))
    tex_paint_wear()


# ---------------------------------------------------------------- signs and props
def tex_signs(layout):
    # blue-white P sign (W§3.1), operator name invented (NAMES.md: ひばり駐車場; renamed 2026-12-09, no パーク)
    img = canvas(600, 760, (245, 245, 245))
    d = ImageDraw.Draw(img)
    d.rectangle((24, 24, 576, 576), fill=(30, 80, 170))
    d.text((300, 300), "P", fill=(250, 250, 250), font=font(520), anchor="mm")
    text_fit(d, (30, 600, 570, 740), "ひばり駐車場", (30, 80, 170), 110)
    save("Sign_P", img)
    # white lockable parking sign (W§3.1)
    img = canvas(600, 800, (240, 240, 236))
    d = ImageDraw.Draw(img)
    d.rectangle((10, 10, 590, 790), outline=(30, 80, 170), width=14)
    text_fit(d, (40, 40, 560, 220), "月極・時間貸", (30, 60, 140), 110)
    text_fit(d, (40, 220, 560, 420), "駐車場", (200, 30, 30), 170)
    d.rectangle((40, 440, 560, 610), fill=(30, 80, 170))
    text_fit(d, (60, 450, 540, 600), "ひばり駐車場", (255, 255, 255), 100)
    text_fit(d, (40, 630, 560, 770), "24時間 営業", (40, 40, 40), 80)
    save("Sign_ParkingWhite", img)
    # coin-park pay machine front: yellow-black sign band + LCD + slots (W§4 I)
    img = canvas(500, 1000, (200, 200, 196))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 500, 170), fill=(230, 190, 30))
    text_fit(d, (20, 10, 480, 160), "精算機", (20, 20, 20), 120)
    d.rectangle((60, 220, 440, 380), fill=(40, 70, 60))
    text_fit(d, (80, 240, 420, 360), "0000", (150, 230, 170), 110)
    for k in range(10):
        x, y = 90 + (k % 5) * 70, 430 + (k // 5) * 80
        d.rectangle((x, y, x + 50, y + 55), fill=(70, 70, 70))
    d.rectangle((120, 640, 380, 660), fill=(20, 20, 20))
    d.rectangle((120, 720, 380, 740), fill=(20, 20, 20))
    d.rectangle((150, 820, 350, 920), fill=(50, 50, 50))
    save("Sign_PayMachine", img)

    # store pole sign (W§3.3), invented chain ともしびマート (NAMES.md). Box face 2.4 x 2.0 m, lit. Colours purple + yellow on
    # white (review 2026-12-09: the earlier teal / orange stripes read as a real chain); no stripes, a lamp-flame mark.
    PUR, YEL = (92, 40, 130), (246, 200, 40)
    img = canvas(1200, 1000, (250, 250, 245))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 1200, 340), fill=PUR)
    d.ellipse((480, 40, 720, 300), fill=YEL)
    d.polygon([(600, 70), (660, 170), (600, 270), (540, 170)], fill=(255, 250, 225))
    text_fit(d, (40, 400, 1160, 760), "ともしびマート", PUR, 220)
    text_fit(d, (40, 780, 1160, 960), "OPEN 24", (60, 60, 60), 160)
    save("Sign_Store", img)
    save("Sign_Store", img, "Emission")

    # round regulatory signs
    def round_sign(name, draw_fn, bg=(30, 80, 170), ring=None):
        img = Image.new("RGB", (N, N), (150, 150, 150))
        d = ImageDraw.Draw(img)
        if ring:
            d.ellipse((8, 8, N - 8, N - 8), fill=ring)
            d.ellipse((100, 100, N - 100, N - 100), fill=bg)
        else:
            d.ellipse((8, 8, N - 8, N - 8), fill=(245, 245, 245))
            d.ellipse((30, 30, N - 30, N - 30), fill=bg)
        draw_fn(d)
        save(name, img)

    def pedbike(d):
        w = (245, 245, 245)
        # adult + child figure (left), bicycle (right): simplified own pictogram
        d.ellipse((250, 260, 330, 340), fill=w)
        d.polygon([(250, 360), (330, 360), (340, 560), (240, 560)], fill=w)
        d.rectangle((250, 560, 275, 730), fill=w)
        d.rectangle((305, 560, 330, 730), fill=w)
        d.ellipse((350, 420, 400, 470), fill=w)
        d.polygon([(350, 480), (400, 480), (405, 600), (345, 600)], fill=w)
        d.rectangle((352, 600, 370, 700), fill=w)
        d.rectangle((380, 600, 398, 700), fill=w)
        for cx in (560, 790):
            d.ellipse((cx - 95, 560, cx + 95, 750), outline=w, width=22)
        d.line([(560, 655), (650, 520), (790, 655)], fill=w, width=22)
        d.line([(650, 520), (740, 520), (790, 655)], fill=w, width=22)
        d.line([(650, 520), (630, 470)], fill=w, width=22)
        d.line([(740, 520), (760, 470)], fill=w, width=22)
    round_sign("Sign_RoundPedBike", pedbike)
    for v in ("40", "30"):
        round_sign("Sign_Round" + v, lambda d, v=v: d.text((N / 2, N / 2 + 10), v, fill=(30, 60, 160), font=font(520), anchor="mm"),
                   bg=(245, 245, 245), ring=(200, 30, 30))

    # blue direction signs (W§5, W§5a), real public names, kanji + romaji
    def direction(name, rows):
        img = canvas(1600, 1000, (30, 80, 170))
        d = ImageDraw.Draw(img)
        d.rectangle((14, 14, 1586, 986), outline=(245, 245, 245), width=10)
        h = 900 / len(rows)
        for k, (jp, en, arrow) in enumerate(rows):
            y0 = 50 + k * h
            text_fit(d, (60, y0, 1200, y0 + h * 0.62), jp, (250, 250, 250), 260)
            text_fit(d, (60, y0 + h * 0.62, 1200, y0 + h * 0.95), en, (250, 250, 250), 120, bold=False)
            cx, cy = 1400, y0 + h * 0.48
            if arrow == "L":
                d.polygon([(cx - 140, cy), (cx - 20, cy - 110), (cx - 20, cy - 40), (cx + 140, cy - 40), (cx + 140, cy + 40),
                           (cx - 20, cy + 40), (cx - 20, cy + 110)], fill=(250, 250, 250))
            elif arrow == "R":
                d.polygon([(cx + 140, cy), (cx + 20, cy - 110), (cx + 20, cy - 40), (cx - 140, cy - 40), (cx - 140, cy + 40),
                           (cx + 20, cy + 40), (cx + 20, cy + 110)], fill=(250, 250, 250))
            elif arrow == "U":
                d.polygon([(cx, cy - 150), (cx - 110, cy - 30), (cx - 40, cy - 30), (cx - 40, cy + 150), (cx + 40, cy + 150),
                           (cx + 40, cy - 30), (cx + 110, cy - 30)], fill=(250, 250, 250))
        save(name, img)
    direction("Sign_Dir0", [("岩槻駅", "Iwatsuki Sta.", "L"), ("岩槻人形博物館", "Iwatsuki Ningyo Museum", "R")])
    direction("Sign_Dir1", [("時の鐘", "Toki no Kane", "R"), ("本町", "Honcho", "U")])
    direction("Sign_Dir2", [("岩槻駅", "Iwatsuki Sta.", "L"), ("国道122号", "Route 122", "U")])

    # vertical blue sign at the mound (W§3.5): 愛宕神社 + arrow
    img = canvas(300, 1200, (30, 80, 170))
    d = ImageDraw.Draw(img)
    d.rectangle((10, 10, 290, 1190), outline=(245, 245, 245), width=8)
    text_fit(d, (30, 40, 270, 950), "愛宕神社", (250, 250, 250), 230, vertical=True)
    d.polygon([(150, 1160), (60, 1040), (120, 1040), (120, 980), (180, 980), (180, 1040), (240, 1040)], fill=(250, 250, 250))
    save("Sign_Vertical", img)

    # address plates (W§5a): district + chōme only, no house numbers. Blue, white text; horizontal wall type.
    for ch in ("2", "3", "6"):
        img = canvas(1200, 300, (30, 70, 160))
        d = ImageDraw.Draw(img)
        d.rectangle((6, 6, 1194, 294), outline=(240, 240, 240), width=6)
        text_fit(d, (30, 30, 1170, 200), "さいたま市岩槻区本町%s丁目" % ch, (250, 250, 250), 120)
        text_fit(d, (30, 200, 1170, 285), "Honcho %s-chome, Iwatsuki-ku" % ch, (250, 250, 250), 60, bold=False)
        save("Sign_Address%s" % ch, img)

    # museum name plate on the low stone walls (W§3.6): 岩槻人形博物館 (public name)
    img = canvas(1600, 300, (150, 146, 136))
    d = ImageDraw.Draw(img)
    text_fit(d, (40, 20, 1560, 280), "岩槻人形博物館", (25, 25, 25), 220, serif=True)
    save("Sign_MuseumPlate", img)

    # information boards (W§3.6, W§3.7): title + an abstract own map
    def info(name, title, seed):
        r = rng(seed)
        img = canvas(1400, 1000, (232, 228, 214))
        d = ImageDraw.Draw(img)
        d.rectangle((0, 0, 1400, 150), fill=(60, 50, 40))
        text_fit(d, (30, 15, 1370, 135), title, (240, 235, 220), 110, serif=True)
        d.rectangle((40, 190, 900, 960), fill=(214, 220, 200))
        for k in range(14):
            x0, y0 = r.uniform(60, 820), r.uniform(210, 900)
            d.rectangle((x0, y0, x0 + r.uniform(40, 120), y0 + r.uniform(30, 90)), fill=(190, 186, 170))
        for k in range(5):
            d.line([(40, r.uniform(200, 950)), (900, r.uniform(200, 950))], fill=(250, 250, 245), width=16)
        d.ellipse((440, 560, 480, 600), fill=(200, 30, 30))
        text_fit(d, (360, 600, 560, 660), "現在地", (200, 30, 30), 48)
        for k in range(12):
            d.rectangle((940, 200 + k * 62, 940 + r.uniform(200, 410), 230 + k * 62), fill=(120, 116, 106))
        save(name, img)
    info("Sign_Info0", "岩槻人形博物館 案内", "inf0")
    info("Sign_Info1", "岩槻城下町 案内図", "inf1")
    info("Sign_Info2", "時の鐘", "inf2")

    # notice board with pinned sheets (generic, story-neutral)
    r = rng("notice")
    img = canvas(1200, 800, (120, 110, 90))
    d = ImageDraw.Draw(img)
    d.rectangle((30, 30, 1170, 770), fill=(170, 150, 110))
    heads = ["交通安全", "お知らせ", "夏祭り", "防災訓練", "ごみの出し方", "町内会"]
    for k in range(6):
        x0, y0 = 60 + (k % 3) * 370, 60 + (k // 3) * 360
        d.rectangle((x0, y0, x0 + 330, y0 + 320), fill=(240, 238, 230))
        text_fit(d, (x0 + 10, y0 + 10, x0 + 320, y0 + 80), heads[k], (40, 40, 40), 56)
        for li in range(7):
            d.rectangle((x0 + 20, y0 + 100 + li * 30, x0 + 20 + r.uniform(150, 290), y0 + 112 + li * 30), fill=(130, 130, 130))
    save("Sign_Notice", img)

    # garbage point schedule board (W§5 'printed schedule board'), generic text in Saitama City's own words (FR 14-7: ごみ収集所, もえるごみ,
    # 資源物1類 = bottles, cans, plastic; 資源物2類 = paper, cloth)
    img = canvas(800, 600, (240, 240, 235))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 800, 130), fill=(30, 120, 60))
    text_fit(d, (20, 10, 780, 120), "ごみ収集所", (255, 255, 255), 100)
    rows = [("もえるごみ", "月・木"), ("資源物1類", "水"), ("資源物2類", "金")]
    for k, (a, b) in enumerate(rows):
        y = 160 + k * 140
        text_fit(d, (30, y, 500, y + 110), a, (30, 30, 30), 80)
        text_fit(d, (520, y, 780, y + 110), b, (200, 30, 30), 80)
    save("Sign_Garbage", img)

    # 止まれ regulatory sign (W§5, review 2026-12-09): red inverted equilateral triangle, white border, white 止まれ. The
    # triangle (side 0.8 m) is cut out of a square panel by alpha (cutout material); the canvas is square.
    img = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    h = N * math.sqrt(3) / 2
    y0 = (N - h) / 2
    tri = [(0, y0), (N, y0), (N / 2, y0 + h)]
    d.polygon(tri, fill=(245, 245, 245, 255))
    inset = 46
    d.polygon([(inset * 1.73, y0 + inset), (N - inset * 1.73, y0 + inset), (N / 2, y0 + h - inset * 2)], fill=(196, 28, 32, 255))
    text_fit(d, (190, y0 + 110, N - 190, y0 + 330), "止まれ", (250, 250, 250), 200)
    save("Sign_Stop", img)
    # roadworks barrier lamp lens (amber flasher; static emissive, a script may blink it)
    img = Image.new("RGB", (N, N), (250, 170, 40))
    d = ImageDraw.Draw(img)
    for k in range(8):
        d.ellipse((N / 2 - 60 * k, N / 2 - 60 * k, N / 2 + 60 * k, N / 2 + 60 * k), outline=(255, 200, 90), width=10)
    save("Roadworks_Lamp", img)
    save("Roadworks_Lamp", img, "Emission")

    # hoarding panel (generic construction text) and road-closed sign
    img = canvas(1000, 1000, (236, 238, 236))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 1000, 40), fill=(30, 90, 170))
    text_fit(d, (100, 330, 900, 560), "工事中", (30, 60, 140), 220)
    text_fit(d, (60, 580, 940, 700), "ご迷惑をおかけします", (40, 40, 40), 80)
    save("Sign_Hoarding", img)
    img = canvas(1000, 500, (245, 245, 245))
    d = ImageDraw.Draw(img)
    d.rectangle((10, 10, 990, 490), outline=(200, 30, 30), width=30)
    text_fit(d, (60, 60, 940, 440), "通行止め", (200, 30, 30), 300)
    save("Sign_RoadClosed", img)

    # detour board on the hoarding of the south leg of P1 (FR 13-5): the road is closed for cars, the way round it to the station is open. The
    # arrow points to the reader's right: the board faces north, the gap is at its west end (layout prop pr_detourboard_001)
    img = canvas(1600, 960, (244, 246, 243))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 1600, 250), fill=(20, 116, 66))
    text_fit(d, (50, 20, 1550, 232), "歩行者通路", (250, 250, 250), 210)
    text_fit(d, (50, 290, 900, 560), "岩槻駅", (24, 28, 34), 260)
    text_fit(d, (50, 580, 900, 700), "Iwatsuki Sta.", (24, 28, 34), 110, bold=False)
    d.polygon([(960, 430), (1280, 430), (1280, 300), (1550, 505), (1280, 710), (1280, 580), (960, 580)], fill=(20, 116, 66))
    d.rectangle((0, 770, 1600, 960), fill=(236, 190, 30))
    text_fit(d, (50, 785, 1550, 945), "歩行者は通れます　車両通行止め", (20, 20, 20), 100)
    d.rectangle((0, 0, 1599, 959), outline=(120, 124, 122), width=8)
    save("Sign_Detour", img)

    # crossing warning plate: 踏切注意 (generic) - black/yellow
    img = canvas(1000, 500, (230, 190, 30))
    d = ImageDraw.Draw(img)
    text_fit(d, (40, 40, 960, 460), "踏切注意", (20, 20, 20), 300)
    save("Sign_CrossingWarn", img)

    # post box front (W§3.6): 〒 + POST (generic postal mark, no operator logo), collection time plate
    img = canvas(600, 1000, (200, 30, 30))
    d = ImageDraw.Draw(img)
    d.rectangle((90, 120, 510, 200), fill=(30, 30, 30))  # letter slot
    text_fit(d, (90, 260, 510, 520), "〒", (250, 250, 250), 260)
    text_fit(d, (90, 520, 510, 640), "POST", (250, 250, 250), 110)
    d.rectangle((150, 700, 450, 900), fill=(240, 240, 235))
    text_fit(d, (160, 710, 440, 780), "取集時刻", (30, 30, 30), 50)
    for k in range(3):
        d.rectangle((180, 800 + k * 30, 420, 812 + k * 30), fill=(90, 90, 90))
    save("Sign_PostBox", img)


def tex_vending():
    """Vending machine fronts (W§5: lit inside), three colourways; emission on the display and the button row."""
    for name, body, seed in (("Vend_Red", (190, 30, 35), "vr"), ("Vend_BlueWhite", (40, 90, 180), "vb"), ("Vend_White", (225, 225, 220), "vw")):
        r = rng(seed)
        W, H = 1000, 1830  # 1.0 x 1.83 m face
        img = canvas(W, H, body)
        em = canvas(W, H, (0, 0, 0))
        d, de = ImageDraw.Draw(img), ImageDraw.Draw(em)
        # display window with three shelves of dummies
        d.rectangle((60, 90, 940, 1000), fill=(235, 240, 245))
        de.rectangle((60, 90, 940, 1000), fill=(200, 205, 210))
        for row in range(3):
            y0 = 120 + row * 295
            for k in range(8):
                x0 = 80 + k * 107
                c = tuple(int(v) for v in r.integers(40, 240, 3))
                shape = r.random()
                if shape < 0.5:   # can
                    d.rectangle((x0 + 15, y0 + 70, x0 + 85, y0 + 200), fill=c)
                    d.rectangle((x0 + 15, y0 + 110, x0 + 85, y0 + 140), fill=(250, 250, 250))
                else:             # PET bottle
                    d.rectangle((x0 + 20, y0 + 40, x0 + 80, y0 + 200), fill=c)
                    d.rectangle((x0 + 38, y0 + 10, x0 + 62, y0 + 40), fill=(240, 240, 240))
                de.rectangle((x0 + 15, y0 + 30, x0 + 85, y0 + 200), fill=(170, 170, 170))
                # price tag + button (generic: つめた～い = cold)
                d.rectangle((x0 + 10, y0 + 215, x0 + 90, y0 + 245), fill=(30, 90, 200))
                d.rectangle((x0 + 25, y0 + 250, x0 + 75, y0 + 272), fill=(250, 250, 250))
                de.rectangle((x0 + 10, y0 + 215, x0 + 90, y0 + 272), fill=(230, 230, 230))
        text_fit(d, (60, 20, 940, 85), "つめた～い", (250, 250, 250) if name != "Vend_White" else (30, 90, 200), 60)
        # coin / note panel and take-out slot
        d.rectangle((640, 1060, 940, 1380), fill=(60, 60, 64))
        d.rectangle((680, 1100, 900, 1170), fill=(20, 40, 30))
        de.rectangle((680, 1100, 900, 1170), fill=(60, 140, 90))
        d.rectangle((60, 1060, 600, 1380), fill=tuple(int(v * 0.85) for v in body))
        d.rectangle((120, 1520, 880, 1760), fill=(25, 25, 25))
        save(name, img)
        save(name, em, "Emission")


def tex_signals():
    # pedestrian signal faces (W§5): red standing figure, green walking figure. Off = same texture without emission.
    for name, col, walk in (("PedSig_Red", (230, 40, 30), False), ("PedSig_Green", (40, 200, 170), True)):
        img = canvas(N, N, (18, 18, 18))
        d = ImageDraw.Draw(img)
        d.ellipse((462, 160, 562, 260), fill=col)
        if walk:
            d.polygon([(470, 280), (560, 280), (600, 560), (520, 560)], fill=col)
            d.line([(540, 540), (420, 820)], fill=col, width=60)
            d.line([(560, 540), (660, 820)], fill=col, width=60)
            d.line([(500, 330), (400, 500)], fill=col, width=44)
            d.line([(560, 330), (650, 480)], fill=col, width=44)
        else:
            d.polygon([(440, 280), (580, 280), (580, 600), (440, 600)], fill=col)
            d.rectangle((450, 600, 500, 860), fill=col)
            d.rectangle((520, 600, 570, 860), fill=col)
            d.rectangle((400, 290, 440, 560), fill=col)
            d.rectangle((580, 290, 620, 560), fill=col)
        save(name, img)
        save(name, img, "Emission")


def tex_pole_plates(layout):
    """Atlas of the plates on utility poles (W§5: number plates + blue address plates). 16 x 4 cells of 64 x 256 px.
    Cells 0..k-1: number plates in pole order; then one address plate per chōme. The atlas map is written next to it."""
    poles = layout["poles"]
    img = canvas(N, N, (128, 128, 128))
    d = ImageDraw.Draw(img)
    cells = {}
    k = 0
    for p in poles:
        num = [t for t in p.get("plates", []) if "丁目" not in t]
        if not num:
            continue
        cx, cy = (k % 16) * 64, (k // 16) * 256
        d.rectangle((cx + 2, cy + 2, cx + 61, cy + 253), fill=(240, 240, 236))
        d.rectangle((cx + 2, cy + 2, cx + 61, cy + 253), outline=(40, 40, 40), width=2)
        text_fit(d, (cx + 6, cy + 8, cx + 58, cy + 248), num[0], (20, 20, 20), 40, vertical=True)
        cells[p["id"]] = k
        k += 1
    chome = sorted({t for p in poles for t in p.get("plates", []) if "丁目" in t})
    for t in chome:
        cx, cy = (k % 16) * 64, (k // 16) * 256
        d.rectangle((cx + 2, cy + 2, cx + 61, cy + 253), fill=(30, 70, 160))
        short = t.replace("さいたま市岩槻区", "")  # 本町2丁目 vertical; the full name sits on the kit address plates
        text_fit(d, (cx + 6, cy + 8, cx + 58, cy + 248), short, (250, 250, 250), 40, vertical=True)
        cells[t] = k
        k += 1
    assert k <= 64, "pole plate atlas full"
    save("PolePlates", img)
    with open(os.path.join(OUT, "Streets_PolePlates", "Streets_PolePlates_cells.json"), "w", encoding="utf-8") as f:
        json.dump({"grid": [16, 4], "cells": cells}, f, ensure_ascii=False, indent=1, sort_keys=True)


def tex_misc():
    # car details: front/rear light + plate atlas (no text on plates: no badges, no numbers)
    img = canvas(N, N, (30, 30, 32))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 511, 511), fill=(235, 235, 225))      # headlight
    d.rectangle((512, 0, 1023, 511), fill=(170, 20, 20))      # tail light
    d.rectangle((0, 512, 511, 1023), fill=(235, 205, 40))     # kei plate (yellow), blank
    d.rectangle((512, 512, 1023, 1023), fill=(235, 235, 230))  # white plate, blank
    for x0, y0 in ((0, 512), (512, 512)):
        d.rectangle((x0 + 10, y0 + 10, x0 + 501, y0 + 501), outline=(60, 90, 60), width=14)
    save("CarParts", img)


def main():
    with open(LAYOUT, encoding="utf-8") as f:
        layout = json.load(f)
    tex_ground()
    tex_u1()
    tex_walls()
    tex_drains()
    tex_markings()
    tex_signs(layout)
    tex_vending()
    tex_signals()
    tex_pole_plates(layout)
    tex_misc()
    print("[streets] textures written:", len(WRITTEN))


if __name__ == "__main__":
    main()
