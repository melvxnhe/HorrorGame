#!/usr/bin/env python3
"""station_surfaces.py - the large surfaces of the two stations (graphics round 2, P8), called by station_art.py; alone:

    /home/user/h3venv/bin/python -I Tools/world/station/station_surfaces.py [--sheet /tmp/sheet.jpg]

Writes to Assets/Iwatsuki/Station/Art (StationBuilder.Kit.cs maps them in metres):
    T_Track     3.6 m along the rails x 4.0 m across: stones, six sleepers with their fastenings, rust under the rails, oil between them.
                The sleeper boxes near the platforms take their tops from the same picture; beyond them the picture alone is the track.
    T_Edge      1.2 m along x 1.2 m from the edge inwards: coping stones, white line, anti-slip studs | yellow blocks with 25 dots and the inner bar
    T_PlatFace  2.5 m x 1.5 m: what the opposite platform shows: coping, dark hollow under the slab between two piers, cables, foot
    T_Canopy    2.4 m x 2.4 m: folded roof sheet from below, one rib every 0.2 m
    T_HallCeil  1.2 m: four mineral-wool boards in a T-bar grid
    T_HallWall  3.2 m x 3.2 m: tiled dado (tiles of 0.1 x 0.2 m, a blue row on top), enamelled panels above
Own drawing, fixed seeds, no photo.
"""
import argparse
import math
import os
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from station_art import OUT, grey, noise, normal_map, rng, spots  # noqa: E402


def save(name, img):
    img.save(os.path.join(OUT, name + ".png"))


def blur(a, s):
    return gaussian_filter(a, s, mode="wrap")


def stones(n, wm, hm, size, seed, tilt=0.5):
    """Heap of broken stones, tiling: height (0..1) and one random number per stone. n: px; wm, hm: metres; size: mean stone (m)."""
    r = rng(seed); nx, ny = max(3, round(wm / size)), max(3, round(hm / size))
    gx, gy = np.meshgrid(np.arange(nx), np.arange(ny)); p = np.stack([(gx + r.uniform(0.02, 0.98, gx.shape)) * wm / nx, (gy + r.uniform(0.02, 0.98, gx.shape)) * hm / ny], -1).reshape(-1, 2)
    k = len(p); big = r.uniform(0, 0.45, k) * size; q = np.concatenate([p + (ox * wm, oy * hm) for ox in (-1, 0, 1) for oy in (-1, 0, 1)]); idx = np.tile(np.arange(k), 9)
    ys, xs = np.mgrid[0:n, 0:n]; at = np.stack([(xs + 0.5) / n * wm, (ys + 0.5) / n * hm], -1).reshape(-1, 2)
    w = noise(n, 60, seed + 1, 2).ravel()[:, None] * size * 0.10; d, i = cKDTree(q).query(at + np.hstack([w, -w]), k=4); c = idx[i]
    e = d - big[c] * 0.55; o = np.argsort(e, axis=1)[:, :2]; f1 = np.take_along_axis(e, o[:, :1], 1)[:, 0]; f2 = np.take_along_axis(e, o[:, 1:2], 1)[:, 0]
    first = np.take_along_axis(i, o[:, :1], 1)[:, 0]; own = idx[first]; rel = at - q[first]
    a = r.uniform(0, 2 * math.pi, k)[own]; s = r.uniform(0.2, 1.0, k)[own] * tilt; slope = (rel[:, 0] * np.cos(a) + rel[:, 1] * np.sin(a)) / size * s
    rim = np.clip((f2 - f1) / (size * 0.34), 0, 1) ** 0.6; base = r.uniform(0.25, 1.0, k)[own]
    h = np.clip(rim * (0.35 + 0.65 * base) + slope * rim, 0, 1.4) / 1.4
    return h.reshape(n, n), r.uniform(-1, 1, k)[own].reshape(n, n), r.uniform(-1, 1, k)[own].reshape(n, n)


def track():
    n = 1024; W, H = 3.6, 4.0; r = rng(201); yy, xx = np.mgrid[0:n, 0:n]; x = (xx + 0.5) / n * W; z = H / 2 - (yy + 0.5) / n * H; az = np.abs(z)
    h1, t1, c1 = stones(n, W, H, 0.058, 202); h2, t2, c2 = stones(n, W, H, 0.040, 205); top = h1 > 0.42
    h = np.where(top, 0.35 + 0.65 * h1, 0.55 * h2); t = np.where(top, t1, t2); c = np.where(top, c1, c2)
    ao = np.clip(0.55 + 1.5 * (h - blur(h, 7)), 0.10, 1.25)
    a = (0.50 + 0.10 * t) * ao; rgb = np.dstack([a * (1.0 + 0.07 * c), a * 0.975, a * (0.92 - 0.05 * c)])
    # iron dust: a brown band along both rails, thinner everywhere; oil and wet dirt in the middle
    big = noise(n, 6, 207); rust = np.exp(-((az - 0.565) / 0.20) ** 2) * (0.75 + 0.35 * big) + 0.20; rust = np.clip(rust, 0, 1)[:, :, None]
    g = rgb.mean(2, keepdims=True); rgb = rgb * (1 - rust) + g * np.array([1.02, 0.68, 0.46]) * rust
    oil = np.clip(np.exp(-(az / 0.23) ** 2) * (0.55 + 0.7 * noise(n, 5, 208)), 0, 1)[:, :, None]; rgb *= 1 - 0.62 * oil
    # sleepers: 0.24 x 2.0 m every 0.6 m, first centre at 0.3 m (StationBuilder.Track.cs)
    u = (x % 0.6) - 0.3; au = np.abs(u); fine = noise(n, 128, 209, 2); st = r.uniform(-1, 1, 6)[(x / 0.6).astype(int)]
    edge = 0.008 * noise(n, 48, 210, 3); slab = (au < 0.120 + edge * 0.4) & (az < 1.0)
    buried = slab & (h1 > 0.80) & (np.maximum(au / 0.12, (az - 0.35) / 0.65) > 0.86) & (az > 0.35)       # stones that lie on the ends
    slab &= ~buried; k = 0.47 + 0.045 * st + 0.05 * big + 0.035 * fine; k = k - 0.10 * np.clip((au - 0.095) / 0.025, 0, 1); k -= 0.10 * np.exp(-((az - 0.53) / 0.16) ** 2)
    k = np.where(np.abs(az - 0.30) + au < 0.018, 0.10, k)                                                                # lifting holes
    con = np.dstack([k * 1.02, k * 0.985, k * 0.92]); q = np.exp(-((az - 0.53) / 0.20) ** 2)[:, :, None] * 0.55; con = con * (1 - q) + con * np.array([1.0, 0.72, 0.50]) * q; con *= 1 - 0.35 * oil
    rgb = np.where(slab[:, :, None], con, rgb); h = np.where(slab, 0.86 - 0.10 * np.clip((au - 0.10) / 0.02, 0, 1), h * 0.8)
    # fastenings: base plate, two spring clips, bolts
    s = az - 0.565; plate = (np.abs(s) < 0.155) & (au < 0.075); clip = plate & (np.abs(np.abs(s) - 0.105) < 0.030) & (au < 0.045); hole = np.hypot(np.abs(s) - 0.105, u) < 0.017
    rgb = np.where(plate[:, :, None], np.array([0.20, 0.135, 0.095]) * (1 + 0.25 * fine[:, :, None]), rgb); rgb = np.where(clip[:, :, None], np.array([0.33, 0.215, 0.145]), rgb); rgb = np.where(hole[:, :, None], 0.05, rgb)
    h = np.where(plate, 0.95, h); h = np.where(clip, 1.12, h); lip = slab & (np.abs(au - 0.119) < 0.012); rgb *= np.where(lip, 0.75, 1.0)[:, :, None]
    sh = np.clip(blur(slab.astype(float), 6) - 0.05, 0, 1) * ~slab; rgb *= (1 - 0.65 * sh)[:, :, None]                              # the sleeper shades the stones beside it
    save("T_Track_Color", grey(np.clip(rgb, 0.012, 1))); save("T_Track_Normal", normal_map(blur(h, 0.7), 5.5))


def edge():
    n = 512; m = 1.2; r = rng(221); yy, xx = np.mgrid[0:n, 0:n]; x = (xx + 0.5) / n * m; d = m - (yy + 0.5) / n * m          # d: metres from the platform edge, rows run from inside to the edge
    fine = noise(n, 128, 222, 2); big = noise(n, 5, 223); sp = r.rand(n, n); h = 0.10 * fine
    # coping stones 0.6 m long, 0.45 m deep, fine gravel showing, front edge worn round
    j = np.minimum(np.minimum(x % 0.6, 0.6 - x % 0.6), np.abs(d - 0.452)) < 0.0035; tone = r.uniform(-1, 1, 2)[(x / 0.6).astype(int)]
    a = 0.63 + 0.03 * tone + 0.07 * big + 0.05 * fine - 0.12 * (sp > 0.955) + 0.09 * (sp < 0.05); a -= 0.16 * np.clip(noise(n, 7, 224) - 0.15, 0, 1); a -= 0.12 * np.clip((d - 0.38) / 0.07, 0, 1) * np.clip(0.5 + noise(n, 9, 226), 0, 1)
    a += 0.10 * (d < 0.022); rgb = np.dstack([a, a * 0.985, a * 0.95])
    # white line, worn through where people step
    paint = (d > 0.055) & (d < 0.175); worn = np.clip(1.25 - 2.3 * np.clip(noise(n, 16, 225, 4) - 0.02, 0, 1) - 1.1 * (sp > 0.90), 0, 1) * paint; w = 0.93 + 0.03 * fine
    rgb = rgb * (1 - worn[:, :, None]) + np.dstack([w, w, w * 0.965]) * worn[:, :, None]
    # anti-slip studs 0.205 .. 0.395 m from the edge
    su, sv = ((x + (np.floor(d / 0.0245) % 2) * 0.0245) % 0.049) - 0.0245, (d % 0.0245) - 0.01225; band = (d > 0.206) & (d < 0.396) & (np.abs((x % 0.6) - 0.3) < 0.275); stud = band & (np.abs(su) / 0.019 + np.abs(sv) / 0.0085 < 1)
    rgb = np.where(stud[:, :, None], rgb * 1.17, np.where(band[:, :, None], rgb * 0.80, rgb)); h += 0.9 * stud
    rgb = np.where(j[:, :, None], rgb * 0.33, rgb); h = np.where(j, -1.0, h)
    # yellow blocks 0.3 m, 0.80 .. 1.10 m from the edge, dots 60 mm apart; the bar on the inner side says which side is safe
    yel = d > 0.80; tu, tv = x % 0.3, (d - 0.80) % 0.3; bar = d > 1.10
    ty = (x / 0.3).astype(int); tone = r.uniform(-1, 1, 4)[ty]; dd = np.hypot((tu % 0.06) - 0.03, (tv % 0.06) - 0.03); dot = (dd < 0.0125) & ~bar; ring = (dd < 0.0185) & ~dot & ~bar
    b2 = bar & (np.abs(d - 1.148) < 0.013) & (np.abs(tu - 0.15) < 0.134); tj = (np.minimum(tu, 0.3 - tu) < 0.003) | ((np.minimum(tv, 0.3 - tv) < 0.003) & (d < 1.103))
    y = 0.80 + 0.035 * tone + 0.06 * big + 0.03 * fine; dirt = np.clip(noise(n, 10, 227, 4) - 0.10, 0, 1); col = np.dstack([y * 1.03, y * 0.79, y * 0.13]); col *= (1 - 0.50 * dirt)[:, :, None]
    col = np.where(ring[:, :, None], col * 0.60, col); wear = np.clip(0.4 + 1.4 * noise(n, 14, 228), 0, 1)[:, :, None]; topc = col * 1.10 + np.array([0.10, 0.11, 0.16]) * wear * 0.6; col = np.where((dot | b2)[:, :, None], topc, col)
    col = np.where(tj[:, :, None], col * 0.38, col); rgb = np.where(yel[:, :, None], col, rgb)
    hy = 0.10 * fine + 1.6 * np.clip((0.0175 - dd) / 0.005, 0, 1) * ~bar + 1.6 * b2 - 1.0 * tj; h = np.where(yel, hy, h)
    save("T_Edge_Color", grey(np.clip(rgb, 0, 1))); save("T_Edge_Normal", normal_map(blur(h, 0.8), 0.95))


def plat_face():
    n = 512; W, H = 2.5, 1.5; r = rng(241); yy, xx = np.mgrid[0:n, 0:n]; x = (xx + 0.5) / n * W; y = H - (yy + 0.5) / n * H        # y = 1.5 at the top of the platform
    big = noise(n, 5, 242); fine = noise(n, 96, 243, 2); runs = np.repeat(noise(n, 60, 244, 3).mean(0, keepdims=True) * 3.2, n, 0); px = np.abs(x - W / 2); pier = px > W / 2 - 0.20
    con = 0.50 + 0.07 * big + 0.03 * fine - 0.13 * np.clip(runs, 0, 1) * np.clip((y - 0.1) / 1.2, 0.3, 1)
    top = y > 1.20; foot = y < 0.26; deep = ~top & ~foot & ~pier
    a = con * np.where(top, np.where(y > 1.22, 1.0, 0.5), 1.0) * np.where(pier & ~top, 0.86, 1.0) * np.where(foot, 0.70, 1.0)
    inner = 0.050 + 0.030 * np.clip((0.75 - y) / 0.5, 0, 1) + 0.014 * big; a = np.where(deep, inner, a)
    a = np.where(~top & (y > 1.10) & pier, a * 0.55, a); a = np.where((px > W / 2 - 0.215) & ~top & ~foot, a * 0.75, a); rgb = np.dstack([a, a * 0.975, a * 0.93])
    for yc, t, c in ((0.98, 0.013, 0.10), (0.93, 0.010, 0.075), (0.60, 0.018, 0.12)):                       # cables on hooks through the hollow
        sag = yc - 0.030 * (1 - (2 * (x / W) - 1) ** 2); m = (np.abs(y - sag) < t) & deep; rgb = np.where(m[:, :, None], np.array([c, c, c * 1.05]) * (1.3 - 0.8 * np.clip((sag - y) / t, 0, 1))[:, :, None], rgb)
    rust = np.clip(1 - y / 0.55, 0, 1)[:, :, None] * 0.75; rgb = rgb * (1 - rust) + rgb * np.array([0.98, 0.70, 0.50]) * rust; rgb *= (0.80 + 0.20 * np.clip(y / 0.4, 0, 1))[:, :, None]
    form = np.abs(np.abs(x - W / 2) - W / 2) < 0.004; rgb = np.where((form & (top | foot))[:, :, None], rgb * 0.45, rgb); save("T_PlatFace_Color", grey(np.clip(rgb, 0, 1)))


def canopy():
    n = 512; r = rng(261); yy, xx = np.mgrid[0:n, 0:n]; x = (xx + 0.5) / n * 2.4; z = (yy + 0.5) / n * 2.4; p = (x % 0.2) / 0.2; tri = np.abs(p - 0.5) * 2
    prof = np.clip((tri - 0.28) / 0.30, 0, 1); h = prof * 3.0; big = noise(n, 4, 262); fine = noise(n, 64, 263, 2); drip = np.repeat(noise(n, 72, 264, 3).mean(0, keepdims=True) * 3, n, 0)
    a = 0.80 + 0.04 * big + 0.015 * fine - 0.30 * (1 - prof) * 0.55 - 0.09 * np.clip(drip, 0, 1); seam = np.abs(z - 1.2) < 0.006; a = np.where(seam, a * 0.72, a)
    rgb = np.dstack([a, a * 0.995, a * 0.975]); bolt = (np.abs(z % 1.2 - 0.10) < 0.008) & (np.abs(p - 0.5) < 0.05); rs = np.clip(noise(n, 18, 265, 4) - 0.22, 0, 1) * 2.0 * np.exp(-np.abs(z % 1.2 - 0.12) / 0.16); rs = np.clip(rs, 0, 0.75)[:, :, None]
    rgb = rgb * (1 - rs) + np.array([0.42, 0.25, 0.14]) * rs; rgb = np.where(bolt[:, :, None], 0.25, rgb); save("T_Canopy_Color", grey(np.clip(rgb, 0, 1))); save("T_Canopy_Normal", normal_map(blur(h, 1.0), 0.42))


def hall_ceiling():
    n = 512; r = rng(281); yy, xx = np.mgrid[0:n, 0:n]; x = (xx + 0.5) / n * 1.2; y = (yy + 0.5) / n * 1.2; u, v = x % 0.6, y % 0.6; b = np.minimum(np.minimum(u, 0.6 - u), np.minimum(v, 0.6 - v)); t = r.uniform(-1, 1, (2, 2))[(y / 0.6).astype(int), (x / 0.6).astype(int)]
    a = 0.86 + 0.022 * t + 0.02 * noise(n, 5, 282); sp = blur((r.rand(n, n) > 0.982).astype(float), 0.6); worm = np.clip(noise(n, 40, 283, 2) - 0.36, 0, 1) * 1.5; a -= 0.42 * np.clip(sp * 1.6, 0, 1) + 0.22 * worm
    rgb = np.dstack([a, a * 0.99, a * 0.965]); st = np.clip(noise(n, 4, 284, 4) - 0.36, 0, 1) * 2.6; ring = np.exp(-((st - 0.22) / 0.10) ** 2) * (st > 0) * (((x > 0.6) & (y > 0.6))); rgb *= (1 - 0.16 * ring[:, :, None] * np.array([0.5, 0.9, 1.5])) * (1 - 0.06 * ((st > 0.2) & (x > 0.6) & (y > 0.6)))[:, :, None]
    rgb = np.where((b < 0.013)[:, :, None], rgb * 0.60, rgb); bar = b < 0.0105; rgb = np.where(bar[:, :, None], 0.93, rgb); rgb = np.where((np.abs(b - 0.0105) < 0.0016)[:, :, None], 0.42, rgb); save("T_HallCeil_Color", grey(np.clip(rgb, 0, 1)))


def hall_wall():
    n = 1024; H = 3.2; r = rng(301); yy, xx = np.mgrid[0:n, 0:n]; x = (xx + 0.5) / n * H; v = H - (yy + 0.5) / n * H
    big = noise(n, 3, 72); fw = noise(n, 32, 73, 4); fine = noise(n, 160, 303, 2)
    # panels above the dado: 1.067 x 1.0 m
    dt = 1.20; pu = (x * 3 / H) % 1; pv = ((v - dt) / 1.0) % 1; j = ((np.minimum(pu, 1 - pu) * H / 3 < 0.0055) | (np.minimum(pv, 1 - pv) < 0.0055)) & (v > dt)
    pt = r.uniform(-1, 1, (3, 3))[((v - dt) / 1.0).astype(int).clip(0, 2), (x * 3 / H).astype(int).clip(0, 2)]; a = 0.915 + 0.022 * pt + 0.03 * big + 0.012 * fw
    col = np.repeat(noise(n, 48, 76, 3)[:1, :], n, 0); a -= 0.08 * np.clip(col - 0.05, 0, 1) * np.clip((v - 1.7) / 1.5, 0, 1); a -= 0.06 * np.clip(1 - np.abs(v - 1.42) / 0.16, 0, 1) * np.clip(noise(n, 14, 75) + 0.25, 0, 1)     # hands
    rgb = np.dstack([a, a * 0.99, a * 0.955]); h = np.where(j, -1.0, 0.03 * fw); rgb = np.where(j[:, :, None], rgb * 0.58, rgb); sm = 0.62 + 0.05 * pt - 0.10 * np.clip(fw, 0, 1)
    # dado: skirting 0.10, tiles 0.2 x 0.1 m in half bond, a dark blue row and a steel rail on top
    tw, th = 0.2, 0.1; row = np.floor((v - 0.10) / th).astype(int); tx = x + (row % 2) * tw / 2; cx = (tx / tw).astype(int) % 16; fu, fv = tx % tw, (v - 0.10) % th; tile = (v >= 0.10) & (v < 1.10); jt = tile & (np.minimum(np.minimum(fu, tw - fu), np.minimum(fv, th - fv)) < 0.0032)
    tn = r.uniform(-1, 1, (12, 16))[row.clip(0, 11), cx]; blue = tile & (row == 9); second = tile & (row == 7); ta = 0.70 + 0.05 * tn + 0.03 * big; tc = np.dstack([ta * 0.86, ta * 0.965, ta * 0.95])
    tc = np.where(blue[:, :, None], np.dstack([0.10 + 0.012 * tn, 0.22 + 0.02 * tn, 0.42 + 0.03 * tn]), tc); tc = np.where(second[:, :, None], np.dstack([0.33 + 0.02 * tn, 0.50 + 0.02 * tn, 0.56 + 0.02 * tn]), tc)
    rim = np.clip(1 - np.minimum(np.minimum(fu, tw - fu), np.minimum(fv, th - fv)) / 0.010, 0, 1); tc *= (1 - 0.10 * rim)[:, :, None]; shine = np.clip((fv - 0.070) / 0.02, 0, 1) * np.clip((0.092 - fv) / 0.006, 0, 1); tc += (0.045 * shine)[:, :, None]
    chip = tile & (r.rand(12, 16)[row.clip(0, 11), cx] > 0.985); tc = np.where(chip[:, :, None], tc * 0.80, tc); dirt = np.clip((0.62 - v) / 0.55, 0, 1) ** 1.6 * (0.7 + 0.7 * noise(n, 10, 74)); tc *= (1 - 0.34 * np.clip(dirt, 0, 1))[:, :, None]
    tc = np.where(jt[:, :, None], np.dstack([0.42 - 0.18 * np.clip(dirt, 0, 1)] * 3), tc); tilt = r.uniform(-1, 1, (2, 12, 16)); rgb = np.where(tile[:, :, None], tc, rgb); h = np.where(tile, np.where(jt, -1.2, -0.6 * rim ** 2), h); sm = np.where(tile, np.where(jt, 0.25, 0.92 + 0.03 * tn - 0.20 * np.clip(dirt, 0, 1) - 0.10 * np.clip(fine, 0, 1)), sm)
    sk = v < 0.10; s = 0.26 + 0.03 * big; rgb = np.where(sk[:, :, None], np.dstack([s, s, s * 1.04]) * (0.75 + 0.25 * np.clip(v / 0.05, 0, 1))[:, :, None], rgb); h = np.where(sk, 0.0, h); sm = np.where(sk, 0.40, sm)
    rail = (v >= 1.10) & (v < dt); q = (v - 1.10) / 0.10; ra = 0.60 + 0.30 * np.exp(-((q - 0.68) / 0.16) ** 2) - 0.30 * np.clip((0.30 - q) / 0.30, 0, 1); ra += 0.02 * fine; rgb = np.where(rail[:, :, None], np.dstack([ra, ra * 1.0, ra * 1.01]), rgb); h = np.where(rail, 0.0, h); sm = np.where(rail, 0.70, sm); rgb = np.where((np.abs(v - 1.10) < 0.004)[:, :, None], 0.12, rgb)
    sx = np.where(tile & ~jt, 0.018 * tilt[0][row.clip(0, 11), cx], 0); sy = np.where(tile & ~jt, 0.018 * tilt[1][row.clip(0, 11), cx], 0) + np.where(rail, (0.5 - q) * 0.9, 0)
    img = np.dstack([np.clip(rgb, 0, 1), np.clip(sm, 0, 1)]); save("T_HallWall_Color", Image.fromarray((img * 255).round().astype(np.uint8))); save("T_HallWall_Normal", normal_map(blur(h, 0.7), 0.7, sx, sy))


def main():
    track(); edge(); plat_face(); canopy(); hall_ceiling(); hall_wall(); import shell_surfaces; shell_surfaces.build()      # the pictures of the modelled shells


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--sheet"); ap.add_argument("--only", default=""); g = ap.parse_args()
    if g.only: [globals()[f]() for f in g.only.split(",")]
    else: main()
    if g.sheet:
        s = Image.new("RGB", (3072, 2048)); at = [("T_Track_Color", 1024, 0, 0), ("T_HallWall_Color", 1024, 1024, 0), ("T_Track_Normal", 1024, 2048, 0), ("T_Edge_Color", 1024, 0, 1024), ("T_PlatFace_Color", 512, 1024, 1024), ("T_Canopy_Color", 512, 1536, 1024), ("T_HallCeil_Color", 512, 1024, 1536), ("T_Edge_Normal", 512, 1536, 1536), ("T_HallWall_Normal", 1024, 2048, 1024)]
        for f, z, x, y in at: s.paste(Image.open(os.path.join(OUT, f + ".png")).convert("RGB").resize((z, z), Image.LANCZOS), (x, y))
        s.save(g.sheet, quality=88)
