#!/usr/bin/env python3
"""make_skies.py  -  the town's own skies: dusk (mid-August, 18:40, ten minutes after sunset), night and day (a photograph, turned to the sun of the day
scene), each with the edge of the town along the horizon, plus the small cubes that glass and car paint mirror. Deterministic: same input, same bytes.
Needs numpy and Pillow.

  python3 Tools/world/sky/make_skies.py                       writes Assets/Iwatsuki/Art/Skies/iw_{dusk,night,day}_{sky,refl}.exr
  python3 Tools/world/sky/make_skies.py --preview <dir>       also PNGs as the player sees them (game camera, gain, 16:9, no grain and smear)
  python3 Tools/world/sky/make_skies.py --check               the painted bearings against IwWorldConfig (exit 1 when they differ)
  python3 -I Tools/world/sky/make_skies.py --extract <hdr>    makes src/clouds.png again from the 4K photograph (only when the source changes)

Why own skies: the Look Lab's two photographs, seen outdoors, showed a glasshouse (azimuth 0-56) and forested hills over a town that lies on a flat
plain, and their light came from another side than the sun (graphics loop round 1: LI-1, LI-2, ST-1, GR-2). The colours here are painted (ramps
below, in 8-bit values of the finished picture), the shapes of the clouds are real: src/clouds.png holds the opacity (R) and the relief (G) of the
clouds in Poly Haven "Evening Road 01 (Pure Sky)", CC0 (CREDITS.md). Its sun stood where ours went down, so the lit edges lie on the right side.
The night has clouds of its own since round 3 (cloud_deck, FR-441): no photograph in it.

Layout of every picture: equirectangular, north (+Z) in the centre, azimuth grows to the right: a bearing in the picture is the bearing in the town. Gamma project: the arrays here hold what the camera sees before the look's gain (x1.3 dusk, x2.0 night). Unity's importer puts the sRGB curve on
every HDR picture of a Gamma project, so write_exr() stores the linear value and the painted number comes out again (measured, r1)."""
import argparse
import os
import struct
import sys
import zlib

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(ROOT, "Assets", "Iwatsuki", "Art", "Skies")
CLOUDS = os.path.join(HERE, "src", "clouds.png")
W, H = 4096, 2048
GLOW_AZ = 287.0            # mid-August sunset at 35.95 N (IwWorldConfig.Evening.sunAzimuth)
LIFT = 0.9                 # below 1 raises the painted dusk as a whole; the roofs need to stand 6 levels or more below the sky behind them
PHOTO_SUN_AZ = 36.9        # azimuth of the sun in the photograph, same layout
GAIN = {"dusk": 1.3, "night": 2.0, "day": 1.3}


# ------------------------------------------------------------------------------------------------ files
def read_hdr(path):
    b = open(path, "rb").read()
    i = b.index(b"\n\n") + 2
    j = b.index(b"\n", i)
    d = b[i:j].split()
    h, w = int(d[1]), int(d[3])
    pos, out = j + 1, np.zeros((h, 4, w), np.uint8)
    for y in range(h):
        assert b[pos] == 2 and b[pos + 1] == 2, "only new RLE scanlines"
        pos += 4
        for c in range(4):
            row = bytearray()
            while len(row) < w:
                n = b[pos]
                if n > 128:
                    row += bytes([b[pos + 1]]) * (n - 128); pos += 2
                else:
                    row += b[pos + 1:pos + 1 + n]; pos += n + 1
            out[y, c] = np.frombuffer(bytes(row), np.uint8)
    out = out.transpose(0, 2, 1)
    return out[..., :3] * np.exp2(out[..., 3:].astype(np.float32) - 136)


def write_exr(path, a, bits=7):
    """OpenEXR, half float, ZIP blocks. Mantissas are rounded to `bits` (steps under 1 %, far below the film grain), so the file stays small."""
    a = np.maximum(a.astype(np.float32), 0)
    a = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)       # see "Gamma project" above
    m, e = np.frexp(a)
    a = np.ldexp(np.round(m * (1 << (bits + 1))) / (1 << (bits + 1)), e).astype("<f2")
    h, w = a.shape[:2]
    att = lambda n, t, v: n + b"\0" + t + b"\0" + struct.pack("<i", len(v)) + v
    ch = b"".join(c + b"\0" + struct.pack("<iiii", 1, 0, 1, 1) for c in (b"B", b"G", b"R")) + b"\0"
    box = struct.pack("<iiii", 0, 0, w - 1, h - 1)
    head = struct.pack("<ii", 20000630, 2) + att(b"channels", b"chlist", ch) + att(b"compression", b"compression", b"\x03") + \
        att(b"dataWindow", b"box2i", box) + att(b"displayWindow", b"box2i", box) + att(b"lineOrder", b"lineOrder", b"\0") + \
        att(b"pixelAspectRatio", b"float", struct.pack("<f", 1)) + att(b"screenWindowCenter", b"v2f", struct.pack("<ff", 0, 0)) + \
        att(b"screenWindowWidth", b"float", struct.pack("<f", 1)) + b"\0"
    blocks = []
    for y in range(0, h, 16):
        raw = a[y:y + 16, :, ::-1].transpose(0, 2, 1).tobytes()              # per scanline: all B, all G, all R
        b = np.frombuffer(raw, np.uint8)
        b = np.concatenate([b[0::2], b[1::2]]).astype(np.int32)              # EXR's byte interleave and predictor
        d = b.copy(); d[1:] = (b[1:] - b[:-1] + 384) & 255
        z = zlib.compress(d.astype(np.uint8).tobytes(), 9)
        blocks.append((y, z if len(z) < len(raw) else raw))
    pos, table = len(head) + 8 * len(blocks), []
    for y, z in blocks:
        table.append(pos); pos += 8 + len(z)
    with open(path, "wb") as f:
        f.write(head + struct.pack("<%dQ" % len(table), *table))
        for y, z in blocks:
            f.write(struct.pack("<ii", y, len(z)) + z)


def gauss(a, sy, sx):
    """Gaussian blur of a lat-long strip: wraps in azimuth, holds the edge value in elevation."""
    def k(s):
        r = int(3 * s + 1); x = np.arange(-r, r + 1); g = np.exp(-x * x / (2 * s * s)); return g / g.sum(), r
    g, r = k(sx)
    f = np.zeros(a.shape[1]); f[:r + 1] = g[r:]; f[-r:] = g[:r]
    a = np.fft.irfft(np.fft.rfft(a, axis=1) * np.fft.rfft(f)[None], a.shape[1], axis=1)
    g, r = k(sy)
    p = np.pad(a, ((r, r), (0, 0)), mode="edge")
    n = p.shape[0]; f = np.zeros(n); f[:r + 1] = g[r:]; f[-r:] = g[:r]
    return np.fft.irfft(np.fft.rfft(p, axis=0) * np.fft.rfft(f)[:, None], n, axis=0)[r:-r]


def extract(hdr):
    """Opacity from colour (clear air is blue: log(blue / red) about 1.45, cloud about 0), relief from luminance against its surroundings."""
    from PIL import Image
    a = read_hdr(hdr); a = a[:a.shape[0] // 2]
    lum = np.log(a @ np.float32([.3, .59, .11]) + 1e-6)
    q = np.log((a[..., 2] + 1e-6) / (a[..., 0] + 1e-6))
    alpha = np.clip((1.36 - q) / 0.95, 0, 1)
    relief = lum - gauss(lum, 55, 80)
    os.makedirs(os.path.dirname(CLOUDS), exist_ok=True)
    out = np.stack([alpha, np.clip(relief / 2.4 + .5, 0, 1), np.zeros_like(alpha)], -1)
    Image.fromarray((out * 255 + .5).astype(np.uint8)).save(CLOUDS, optimize=True)
    print("wrote", CLOUDS, out.shape)


# ------------------------------------------------------------------------------------------------ painting
def ramp(el, rows):
    e = [r[0] for r in rows]
    return np.stack([np.interp(el, e, [r[1][c] for r in rows]) for c in range(3)], -1)


def smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def grid(w=W, h=H):
    az = (np.arange(w) + .5) / w * 360 - 180
    el = 90 - (np.arange(h) + .5) / h * 180
    return az, el


def daz(az, a0):
    return (az - a0 + 180) % 360 - 180


def clouds(turn):
    """(opacity, relief) of the upper half, the photograph turned by `turn` degrees."""
    from PIL import Image
    im = np.asarray(Image.open(CLOUDS).convert("RGB")).astype(np.float32) / 255
    n = int(round(turn / 360 * im.shape[1]))
    im = np.roll(im, n, axis=1)
    return im[..., 0], (im[..., 1] - .5) * 2.4


# finished picture, 8 bit: elevation -> colour. The far side is blue-grey with a breath of rose (FR-233): with red = blue it was purple over half of the town
CLEAR_GLOW = [(0, (178, 88, 36)), (1.5, (172, 84, 36)), (4, (138, 64, 36)), (8, (98, 48, 39)), (13, (70, 39, 41)), (20, (48, 31, 40)), (32, (32, 25, 37)), (50, (22, 20, 31)), (90, (15, 16, 26))]
CLEAR_FAR = [(0, (27, 27, 33)), (3, (32, 30, 36)), (7, (41, 35, 42)), (12, (38, 34, 42)), (20, (27, 28, 36)), (32, (21, 23, 32)), (50, (17, 19, 28)), (90, (15, 16, 26))]
LIT_GLOW = [(0, (214, 104, 40)), (4, (208, 92, 40)), (9, (184, 74, 42)), (16, (148, 58, 45)), (26, (104, 45, 47)), (40, (70, 37, 45)), (60, (44, 29, 40)), (90, (30, 25, 36))]
LIT_FAR = [(0, (38, 33, 38)), (5, (53, 41, 45)), (12, (62, 45, 50)), (22, (55, 42, 49)), (36, (44, 35, 44)), (60, (34, 28, 39)), (90, (30, 25, 36))]
DARK_GLOW = [(0, (92, 42, 30)), (4, (66, 32, 30)), (9, (50, 26, 31)), (16, (40, 24, 32)), (26, (31, 21, 31)), (40, (24, 19, 29)), (60, (18, 16, 26)), (90, (15, 15, 24))]
DARK_FAR = [(0, (22, 22, 28)), (6, (23, 22, 29)), (14, (24, 22, 30)), (26, (20, 20, 29)), (45, (17, 18, 26)), (90, (14, 14, 23))]


def dusk():
    az, el = grid()
    up = el > 0
    A, E = np.meshgrid(np.radians(daz(az, GLOW_AZ)), el[up])
    d = np.degrees(np.abs(A))
    g = np.exp(-(d / 52) ** 2 / 2)[..., None]                     # width of the glow
    gc = np.exp(-(d / 62) ** 2 / 2)[..., None]                    # clouds catch the light further round
    sky = ramp(E, CLEAR_FAR) * (1 - g) + ramp(E, CLEAR_GLOW) * g
    a, r = clouds(GLOW_AZ - PHOTO_SUN_AZ)
    thin = a * (1 - a) * 4
    lit = np.clip(smooth(r, -.55, .75) + .25 * thin, 0, 1)[..., None]
    lo = ramp(E, DARK_FAR) * (1 - gc) + ramp(E, DARK_GLOW) * gc
    hi = ramp(E, LIT_FAR) * (1 - gc) + ramp(E, LIT_GLOW) * gc
    c = lo + (hi - lo) * lit
    a = (smooth(a, .02, .95) * .92 * smooth(E, .6, 5))[..., None]    # the lowest degrees belong to the haze, not to the photograph's mended horizon
    img = np.zeros((H, W, 3))
    img[up] = sky * (1 - a) + c * a
    below(img, up, el, .45)
    return (img / 255 / GAIN["dusk"]) ** LIFT


def below(img, up, el, k):
    """Under the horizon: the horizon colour, darker with depth. Seen only through gaps in the ground's far edge."""
    n = int(up.sum()); h = img[n - 1]
    for i in range(n, img.shape[0]):
        img[i] = h * max(k, 1 - (1 - k) * min(1, -el[i] / 6))


# Night: the big city's light stands low in the south (Tokyo, bearing 172), a smaller one in the west-south-west (Omiya, 245). Low broken cloud (FR-441) is
# lit from below by the towns, dirty orange-grey over the city, dull grey in the north; between the clouds the air is nearly black. The lowest degrees are haze:
# always lighter than a roof, so roofs, poles and wires keep an outline.
HAZE_CITY = [(0, (72, 55, 40)), (2.5, (63, 49, 38)), (6, (44, 36, 30)), (12, (22, 19, 18)), (20, (8, 8, 10)), (40, (3, 4, 7)), (90, (2, 3, 6))]
HAZE_RURAL = [(0, (28, 28, 30)), (3, (25, 25, 28)), (7, (16, 17, 21)), (13, (7, 8, 12)), (22, (3, 4, 7)), (90, (2, 3, 6))]
UNDER_CITY, UNDER_RURAL = np.array([62., 48., 37.]), np.array([29., 28., 29.])            # undersides of thick cloud, 10 degrees up
MOON_AZ, MOON_EL = 120.0, 25.0     # IwWorldConfig.Night.sunAzimuth / sunElevation
# What the sky gives must not move with its pattern: finished mean of 0-32 degrees (what a walking player sees) for eight bearings from north over east, and of
# 32-90 degrees; 8 bit, as painted in round 1. night() scales itself to them, so the walk mean and what glass mirrors stay.
NIGHT_LOW = [(17.50, 19.31, 24.65), (17.87, 19.48, 24.55), (20.87, 21.92, 26.39), (24.36, 24.25, 27.48), (24.63, 23.60, 25.72), (24.01, 23.06, 25.24), (21.09, 21.32, 24.81), (18.10, 19.62, 24.60)]
NIGHT_HIGH = (9.27, 10.40, 15.08)


def perlin(x, y, seed):
    """Gradient noise, about -0.7 to 0.7, period 256 cells."""
    g = np.random.default_rng(seed).uniform(0, 2 * np.pi, (256, 256)).astype(np.float32)
    gx, gy = np.cos(g), np.sin(g)
    xi, yi = np.floor(x), np.floor(y)
    fx, fy = (x - xi).astype(np.float32), (y - yi).astype(np.float32)
    i, j = xi.astype(np.int64) & 255, yi.astype(np.int64) & 255
    u, v = fx * fx * fx * (fx * (fx * 6 - 15) + 10), fy * fy * fy * (fy * (fy * 6 - 15) + 10)
    at = lambda di, dj: gx[(j + dj) & 255, (i + di) & 255] * (fx - di) + gy[(j + dj) & 255, (i + di) & 255] * (fy - dj)  # noqa: E731
    return (at(0, 0) * (1 - u) + at(1, 0) * u) * (1 - v) + (at(0, 1) * (1 - u) + at(1, 1) * u) * v


def cloud_deck(Az, E, height=1.1, seed=442):
    """A layer of broken cloud `height` km above a round earth, seen from below: (thickness 0-1, mottling of the underside -1..1). It lies in the plane, so the
    clouds grow flat and close towards the horizon as real ones do. Octaves finer than a pixel is deep fade out."""
    e, er = np.radians(np.maximum(E, .15)), 6371.0
    s = np.sqrt((er * np.sin(e)) ** 2 + 2 * er * height + height ** 2) - er * np.sin(e)              # km to the layer
    g = s * np.cos(e)
    deep = np.maximum(s / np.maximum(np.sin(e), .02), s) * np.radians(180 / H)                         # km one pixel covers along the view
    a = np.radians(Az - 28)                                                                             # the wind: rolls lie along 28 degrees
    x, y = g * np.sin(a) + 40.3, (g * np.cos(a)) * .62 + 17.9
    wx, wy = perlin(x / 2.6, y / 2.6, seed + 1), perlin(x / 2.6 + 9, y / 2.6 + 4, seed + 2)
    x, y = x + 1.0 * wx, y + 1.0 * wy
    f = np.zeros_like(x); m = np.zeros_like(x)
    for i, (lam, amp) in enumerate(((3.4, .80), (1.7, .64), (.9, .40), (.42, .25), (.2, .15), (.095, .09))):
        n = perlin(x / lam + 31 * i, y / lam + 17 * i, seed + 10 + i) * amp * (1 - smooth(deep / lam, .22, .7))
        f += n
        if i >= 2:
            m += n
    return smooth(f, -.27, .22), np.clip(m * 2.6, -1, 1)


def night():
    az, el = grid()
    up = el > 0
    Az, E = np.meshgrid(az, el[up])
    g = np.clip(np.exp(-(daz(Az, 172) / 50) ** 2 / 2) + .6 * np.exp(-(daz(Az, 245) / 26) ** 2 / 2), 0, 1)[..., None]
    air = ramp(E, HAZE_RURAL) * (1 - g) + ramp(E, HAZE_CITY) * g
    a, r = cloud_deck(Az, E)
    a, r = a[..., None], r[..., None]
    # undersides: brightest where the cloud is thick and the towns are near; far cloud sinks into the haze
    under = (UNDER_RURAL * (1 - g) + UNDER_CITY * g) * (.30 + .70 * np.exp(-np.maximum(E - 8, 0) / 30))[..., None]
    c = under * (.55 + .45 * a) * (1 + .34 * r)
    k = a * (.92 * smooth(E, 1.5, 9))[..., None]
    # the moon: a disc behind the edge of a cloud, its light in the thin parts round it
    d = np.degrees(np.arccos(np.clip(np.sin(np.radians(E)) * np.sin(np.radians(MOON_EL)) + np.cos(np.radians(E)) * np.cos(np.radians(MOON_EL)) * np.cos(np.radians(daz(Az, MOON_AZ))), -1, 1)))[..., None]
    halo = np.array([15., 17., 20.]) * np.exp(-(d / 9)) + np.array([26., 29., 33.]) * np.exp(-(d / 2.8) ** 1.3)
    thin = 4 * a * (1 - a)
    halo = halo * (.55 + .9 * thin) * (1 - .55 * smooth(a, .55, 1)) + np.array([30., 33., 36.]) * thin * np.exp(-(d / 7))
    img = np.zeros((H, W, 3))
    img[up] = air * (1 - k) + c * k + halo + np.array([150., 154., 148.]) * smooth(-d, -.52, -.26) * (1 - .75 * k)
    # a few stars in the holes, none in the haze
    rng = np.random.default_rng(1840)
    n = 0
    while n < 46:
        x, y = int(rng.integers(0, W)), int((90 - np.degrees(np.arcsin(rng.uniform(np.sin(np.radians(25)), .98)))) / 180 * H)
        b = 14 + 34 * rng.random() ** 2.2
        if a[y, x, 0] > .12 or d[y, x, 0] < 14:
            continue
        t = np.array([1, .97, .9]) if rng.random() < .3 else np.array([.88, .94, 1])
        wx = max(1, int(round(1 / np.cos(np.radians(el[y])))))                 # round on the dome, not in the picture
        for dy in (0, 1):
            for dx in range(wx + 1):
                img[y + dy, (x + dx) % W] += b * t * (.7 if dy or dx else 1)
        n += 1
    img[up] = hold_mean(img[up], az, el[up])
    below(img, up, el, .4)
    return img / 255 / GAIN["night"]


def sky_means(a, az, el):
    """(eight bearings, low), (high): solid-angle means of 0-32 and 32-90 degrees; a bearing takes +-60 degrees round it, faded out."""
    w = np.cos(np.radians(el)); lo = el < 32
    low = (a[lo] * w[lo][:, None, None]).sum(0) / w[lo].sum()
    k = np.stack([np.clip(np.cos(np.radians(np.clip(daz(az, 45 * i) * 1.5, -90, 90))), 0, 1) for i in range(8)])
    return k @ low / k.sum(1, keepdims=True), (a[~lo] * w[~lo][:, None, None]).sum((0, 1)) / w[~lo].sum() / len(az)


def hold_mean(a, az, el):
    """Scales the picture slowly over the bearings until its brightness has the means NIGHT_LOW and NIGHT_HIGH; the colour goes half of the way, so that the
    clouds over the city may be warmer than round 1's."""
    luma = np.array([.299, .587, .114])

    def towards(want, has):
        l = (want @ luma) / (has @ luma)
        q = np.sqrt(want / has * l[..., None])
        return q * ((want @ luma) / ((has * q) @ luma))[..., None]
    low0, high0 = sky_means(a, az, el)
    low1, high1 = low0 * towards(np.array(NIGHT_LOW), low0), high0 * towards(np.array(NIGHT_HIGH), high0)
    t = smooth(el, 22, 42)[:, None, None]
    for _ in range(6):
        low, high = sky_means(a, az, el)
        q = low1 / low
        f = np.stack([np.interp((az % 360) / 45, np.arange(9), np.append(q[:, c], q[0, c])) for c in range(3)], -1)[None]
        a = a * (f * (1 - t) + high1 / high * t)
    return a


# ------------------------------------------------------------------------------------------------ the edge of the town
# Where no house of the town stands in the way (south-east of the station plaza the ground plate ends 230 m out behind one parked car) the sky came down to
# a bare line: the world ended there (C4B-2). So every sky carries what stands round a town on the plain: a row of low roofs and trees 1 to 2.6 degrees
# high, and behind it, paler, a few blocks of flats and groves. It is painted last: nothing above 3.6 degrees moves, and what glass mirrors is made from
# the sky without it. finished 8-bit colour = base + k * the sky just above the horizon at this bearing: dark against the glow, grey in the haze elsewhere.
# time: (base, k of the far row, k of the near row, lit windows, brightness of a window). By day base is None: things have their colour, k is the share of haze.
SKYLINE = {"dusk": ((9, 8, 11), .46, .20, 26, .42), "night": ((5, 5, 6), .42, .17, 13, .30), "day": (None, .66, .34, 0, 0)}
SKYLINE_SEED = 591
ROOFS, WALLS = [(74, 77, 84), (62, 66, 74), (96, 82, 72), (84, 88, 92)], [(150, 144, 132), (166, 162, 154), (132, 124, 112), (120, 122, 122)]        # by day, sun from the side
LEAF, FLATS, FIELD = (52, 62, 38), (158, 152, 146), (104, 98, 82)


def skyline(w=W, seed=SKYLINE_SEED):
    """(far, near), each (height, height of the eaves, colour above them, colour below) over the bearing, degrees and finished 8-bit by day. The near row has
    no hole. Houses and crowns are as wide as they are from 150 to 400 m."""
    rng = np.random.default_rng(seed); pick = np.random.default_rng(seed + 9)
    az = (np.arange(w) + .5) / w * 360

    def new(h, c):
        return [np.full(w, h), np.zeros(w), np.tile(np.float64(c), (w, 1)), np.tile(np.float64(c), (w, 1))]

    def lay(row, h, eave, top, low):
        m = h > row[0]
        row[0][m] = h[m]; row[1][m] = eave; row[2][m] = top; row[3][m] = low

    def put(row, a, width, h, shape, eave=0., top=LEAF, low=LEAF):
        t = ((az - a + 180) % 360 - 180) / (width / 2); m = np.abs(t) < 1; q = np.zeros(w)
        q[m] = (h * shape(t))[m]
        lay(row, q, eave, top, low)
    flat = lambda t: np.ones_like(t)                                                                    # noqa: E731
    far, near = new(.55, LEAF), new(.5, LEAF)
    a = 0.
    while a < 360:                                                                                      # houses: a flat roof, a ridge or a hip
        wd = rng.uniform(1.1, 2.7); h = rng.uniform(1.0, 1.75) * (1.2 if rng.random() < .18 else 1); hip = rng.uniform(.0, .45)
        roof, wall = ROOFS[pick.integers(4)], WALLS[pick.integers(4)]
        if rng.random() < .3:
            put(near, a + wd / 2, wd, h * .92, flat, h * .86, roof, wall)
        else:
            put(near, a + wd / 2, wd, h, lambda t: .66 + .34 * np.clip((1 - np.abs(t)) / (1 - hip), 0, 1), h * .62, roof, wall)
        a += wd * rng.uniform(.8, 1.05) + (rng.uniform(.4, 2.2) if rng.random() < .3 else 0)
    fuzz = sum(perlin(az * f + 7 * i, az * 0 + 3.3 * i, seed + 3 + i) * q for i, (f, q) in enumerate(((2.4, .22), (6, .16), (13, .10))))      # leaves
    for row, n, lo, hi in ((near, 30, .9, 2.2), (far, 26, 1.3, 2.8)):                                   # clumps of trees: a few flat round heads side by side
        for _ in range(n):
            c, wd, h = rng.uniform(0, 360), rng.uniform(1.4, 5.0), rng.uniform(lo, hi); one = new(0., LEAF)
            for k in range(2 + int(wd * 1.4)):
                q = rng.uniform(-.5, .5); put(one, c + q * wd, rng.uniform(1.0, 2.0), h * rng.uniform(.72, 1) * (1 - q * q), lambda t: .62 + .38 * np.sqrt(np.clip(1 - t * t, 0, 1)))
            lay(row, one[0] * (1 + fuzz * .45), 0., np.array(LEAF) * pick.uniform(.8, 1.25), LEAF)
    for _ in range(26):                                                                                 # poles of the streets out there
        put(near, rng.uniform(0, 360), .1, rng.uniform(1.7, 2.25), flat, 0., (110, 108, 104))
    for _ in range(15):                                                                                 # blocks of flats far out, with the lift hut
        c, wd, h = rng.uniform(0, 360), rng.uniform(1.2, 3.4), rng.uniform(2.0, 3.2)
        put(far, c, wd, h, flat, 0., FLATS); put(far, c + rng.uniform(-.3, .3) * wd, .45, h + .28, flat, 0., FLATS)
    return far, near


def with_skyline(img, name):
    """The sky with the town's edge in front of it; `img` with north in the centre, as dusk(), night() and day() return it."""
    base, kf, kn, lit, glow = SKYLINE[name]; gain = GAIN[name] * (DAY_EXPOSURE if name == "day" else 1)
    out = img.copy(); h, w = img.shape[:2]; az, el = grid(w, h); px = 180 / h; k = 1 / 255 / gain
    air = np.minimum(img[(el > 3.6) & (el < 6)], 1).mean(0)                                              # the haze behind the roofs, per bearing
    air = np.stack([gauss(air[None, :, c], .4, 25 / 360 * w)[0] for c in range(3)], -1)
    rows = [([np.roll(v, w // 2, 0) for v in r], q) for r, q in zip(skyline(w), (kf, kn))]
    tone = lambda c, q: (np.array(c) * k * (1 - q) if base is None else np.array(base) * k) + q * air   # noqa: E731
    near = rows[1][0][0]
    for i in np.where(el < 4)[0]:
        for (top, eave, above, under), q in rows:
            cov = np.clip((top - el[i]) / px + .5, 0, 1)[:, None]
            out[i] = out[i] * (1 - cov) + tone(np.where((el[i] > eave)[:, None], above, under), q) * cov
        if el[i] < 0:                                                                                   # under the horizon the same dark, deeper with depth
            out[i] = tone(FIELD, kn) * max(.45, 1 + .55 * el[i] / 6)
    rng = np.random.default_rng(SKYLINE_SEED + 2); n = 0
    while n < lit:
        x = int(rng.integers(0, w)); e = rng.uniform(.25, 1.1)
        if near[x] < e + .3 or near[(x + 3) % w] < e + .3:
            continue
        c = np.array([(255, 190, 116), (255, 206, 150), (214, 228, 236)][int(rng.choice(3, p=[.5, .3, .2]))]) * glow * rng.uniform(.5, 1) * k
        y = int((90 - e) / 180 * h)
        for dx in range(int(rng.integers(2, 4))):
            out[y:y + 2, (x + dx) % w] = c
        n += 1
    return out




# ------------------------------------------------------------------------------------------------ what glass and paint mirror
RW, RH = 512, 256
DAY_EXPOSURE = 0.8                            # IwWorldConfig.SkyDayExposure (FR-592)
DAY_SUN_AZ = 245.0                            # IwWorldConfig.Day.sunAzimuth
DAY_PHOTO = os.path.join(HERE, "src", "kloofendal_48d_partly_cloudy_puresky_2k.hdr")


def shrink(a):
    h, w = a.shape[:2]
    return a.reshape(RH, h // RH, RW, w // RW, 3).mean((1, 3))


def mirror(sky, name):
    """The sky over a dark row of houses with a few lit windows and street lamps; the road below. One picture for the whole town: what counts is that
    a pane or a car body reflects something dark up to a roof line and the sky above it, and a few warm points that move when the player walks."""
    gain = {"dusk": 1.3, "night": 2.0, "day": 1.3}[name]
    house, ground, nadir, lit, lamps = {"dusk": ((15, 12, 14), (24, 20, 22), (13, 12, 13), 26, 4), "night": ((6, 6, 7), (11, 11, 12), (6, 6, 7), 11, 5),
                                        "day": ((120, 116, 108), (112, 110, 104), (70, 69, 66), 0, 0)}[name]
    img = sky.copy()
    az, el = grid(RW, RH)
    rng = np.random.default_rng(1220)
    k = 1 / 255 / gain
    f = np.clip(-el / 40, 0, 1)[:, None]
    low = (np.array(ground) * (1 - f) + np.array(nadir) * f) * k
    img[el <= 0] = low[el <= 0][:, None, :]
    x, boxes = 0, []
    while x < RW - 4:                                                         # houses, 5 to 13 degrees wide, roofs flat or pitched
        w = int(rng.integers(8, 19)); h = rng.uniform(5.5, 15.5); pitched = rng.random() < .55; tone = rng.uniform(.6, 1.35)
        w = min(w, RW - x)
        for i in range(w):
            top = h + (3.2 * (1 - abs(2 * (i + .5) / w - 1)) if pitched else 0)
            img[(el > 0) & (el <= top), x + i] = np.array(house) * tone * k
        boxes.append((x, w, h))
        x += w + (int(rng.integers(2, 7)) if rng.random() < .4 else 0)          # a gap now and then
    order = rng.permutation(len(boxes))
    for b in order[:lit]:
        x, w, h = boxes[b]
        x0 = x + int(rng.integers(1, max(2, w - 4))); e = rng.choice([1.6, min(h - 2.2, 6.5)]); c = np.array([(255, 196, 120), (235, 170, 96), (225, 232, 240)][int(rng.choice(3, p=[.55, .3, .15]))])
        img[(el > e) & (el < e + 2.2), x0:x0 + int(rng.integers(2, 4))] = c * rng.uniform(.45, .85) * k
    for _ in range(lamps):
        x = int(rng.integers(0, RW - 1)); e = rng.uniform(13, 21)
        img[(el > e) & (el < e + 1.5), x:x + 2] = np.array((235, 245, 255)) * 1.15 * k
    return img


def sun_bearing(a):
    """Bearing and height of the brightest spot of a lat-long picture (north in the centre)."""
    az, el = grid(a.shape[1], a.shape[0]); l = a.sum(-1); y, x = np.where(l > .5 * l.max())
    v = np.radians(az[x]); return float(np.degrees(np.arctan2(np.sin(v).mean(), np.cos(v).mean())) % 360), float(el[y].mean())


DAY_WHITE = 12.0            # brightest value of the day picture. The bare sun disc (6e4) went into the reflection probes and gave half their light: wide glare on the ground, also in the shade (C6C-1, FR-657)


DAY_KNEE, DAY_TOP = 0.50, 0.76       # what the camera gets (exposure in it): from the knee on the clouds are held back, large ones end below the top (x 1.3 = 0.99, just under white)
DAY_GLARE = (5.0, 16.0)              # degrees from the sun: the photograph as it is up to the first, held back from the second on


def hold_clouds(a):
    """FR-733: half of the sky towards the sun was brighter than white (0.77 before the gain) and fed the bloom: every roof and pole before a cloud had a white rim,
    and the cloud itself was a hole in the picture. The large shapes are pressed under white, the relief inside a cloud keeps its full strength, the sun its glare."""
    v = np.maximum(a.max(-1), 1e-4) * DAY_EXPOSURE
    base = np.exp(gauss(np.log(np.minimum(v, 4.0)), 10, 14))
    press = lambda x, k, t: np.where(x > k, k + (t - k) * (1 - np.exp(-(np.maximum(x, k) - k) / (t - k))), x)
    new = press(base, DAY_KNEE, DAY_TOP) * v / base
    new = press(new, DAY_TOP - 0.06, DAY_TOP + 0.05)                     # single bright rims may touch white
    az, el = grid(a.shape[1], a.shape[0]); b = sun_bearing(a)
    e, q = np.radians(el)[:, None], np.radians(az - b[0])[None]
    off = np.degrees(np.arccos(np.clip(np.sin(e) * np.sin(np.radians(b[1])) + np.cos(e) * np.cos(np.radians(b[1])) * np.cos(q), -1, 1)))
    w = smooth(off, *DAY_GLARE)
    return a * (1 - w + w * new / v)[..., None]


def day():
    """The photograph (Poly Haven "Kloofendal 48d Partly Cloudy (Pure Sky)", CC0) turned until its sun stands where the sun light of the scene comes from:
    like the painted skies, a bearing in the picture is the bearing in the town (C4G-1: a turn in the sky material had stood 62 degrees off)."""
    a = np.minimum(read_hdr(DAY_PHOTO), 6e4)
    a = np.where(a <= 0.0031308, a * 12.92, 1.055 * np.maximum(a, 1e-9) ** (1 / 2.4) - 0.055)       # the importer's curve
    a = np.roll(a, round((DAY_SUN_AZ - sun_bearing(a)[0]) / 360 * a.shape[1]), 1)
    a = hold_clouds(np.minimum(a, DAY_WHITE))
    for ax in (0, 1):                                                                                     # twice the size, so that the roofs in front of it are as sharp as at dusk
        b = (a + np.roll(a, -1, ax)) / 2
        if ax == 0:
            b[-1] = a[-1]
        a = np.stack([a, b], ax + 1).reshape([n * (2 if i == ax else 1) for i, n in enumerate(a.shape)])
    return a


# ------------------------------------------------------------------------------------------------ preview
def view(img, yaw, pitch, w=960, h=540, fov=60):
    p, y = np.radians([pitch, yaw])
    F = np.array([np.sin(y) * np.cos(p), -np.sin(p), np.cos(y) * np.cos(p)]); R = np.array([np.cos(y), 0, -np.sin(y)]); U = np.cross(F, R)
    t = np.tan(np.radians(fov / 2))
    d = F + (((np.arange(w) + .5) / w * 2 - 1) * t * w / h)[None, :, None] * R + ((1 - (np.arange(h) + .5) / h * 2) * t)[:, None, None] * U
    d /= np.linalg.norm(d, axis=2, keepdims=True)
    u = np.arctan2(d[..., 0], d[..., 2]) / (2 * np.pi) + .5; v = .5 - np.arcsin(d[..., 1]) / np.pi
    return img[np.clip((v * img.shape[0]).astype(int), 0, img.shape[0] - 1), (u * img.shape[1]).astype(int) % img.shape[1]]


def check():
    """The bearings painted here against the light the game uses (IwWorldConfig.cs), and the day values copied from there."""
    import re
    c = open(os.path.join(ROOT, "Assets", "Iwatsuki", "Editor", "IwWorldConfig.cs"), encoding="utf-8").read()
    sets = {n: tuple(float(re.search(k + r" = ([\d.]+)f", c[c.index("IwTimeSet " + n):]).group(1)) for k in ("sunAzimuth", "sunElevation")) for n in ("Evening", "Night")}
    val = lambda n: float(re.search(n + r" = ([\d.]+)f", c).group(1))
    rows = [("dusk glow", GLOW_AZ, sets["Evening"][0]), ("moon azimuth", MOON_AZ, sets["Night"][0]), ("moon elevation", MOON_EL, sets["Night"][1]),
            ("day exposure", DAY_EXPOSURE, val("SkyDayExposure")), ("day sun", DAY_SUN_AZ, float(re.search(r"sunAzimuth = ([\d.]+)f", c[c.index("IwTimeSet Day"):]).group(1)))]
    if os.path.getsize(DAY_PHOTO) > 1000:                                                                  # not a Git LFS pointer
        rows.append(("sun in the day picture (within half a degree)", round(sun_bearing(day())[0] * 2) / 2, DAY_SUN_AZ))
    for n, a, b in rows:
        print("%s %s: painted %g, game %g" % ("PASS" if a == b else "FAIL", n, a, b))
    return 0 if all(a == b for _, a, b in rows) else 1


OUTPUTS = {"dusk": dusk, "night": night, "day": day}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--extract"); ap.add_argument("--preview"); ap.add_argument("--only"); ap.add_argument("--check", action="store_true"); ap.add_argument("--out", default=OUT)
    o = ap.parse_args()
    if o.check:
        return check()
    if o.extract:
        extract(o.extract); return
    from PIL import Image
    os.makedirs(o.out, exist_ok=True)
    for name in ("dusk", "night", "day"):
        if o.only and name not in o.only.split(","):
            continue
        img = OUTPUTS[name](); expo = DAY_EXPOSURE if name == "day" else 1; gain = GAIN[name] * expo
        whole = with_skyline(img, name)
        path = os.path.join(o.out, "iw_%s_sky.exr" % name)
        write_exr(path, whole)
        print("wrote", path, "mean of the upper half, finished picture: %s" % np.round(np.minimum(whole[:len(whole) // 2] * 255 * gain, 255).mean((0, 1)), 1))
        m = mirror(shrink(np.minimum(img * expo, 1.6)), name) if name == "day" else mirror(shrink(img), name)
        write_exr(os.path.join(o.out, "iw_%s_refl.exr" % name), m)
        if o.preview:
            os.makedirs(o.preview, exist_ok=True)
            Image.fromarray(np.clip(np.hstack([view(whole, y, -12) for y in (17, 107, 197, 287)]) * 255 * gain, 0, 255).astype(np.uint8)).save(os.path.join(o.preview, name + ".png"))
            Image.fromarray(np.clip(np.repeat(np.repeat(m, 3, 0), 3, 1) * 255 * GAIN[name], 0, 255).astype(np.uint8)).save(os.path.join(o.preview, name + "_refl.png"))


if __name__ == "__main__":
    sys.exit(main())
