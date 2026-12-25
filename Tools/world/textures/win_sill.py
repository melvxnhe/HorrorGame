"""win_sill.py - what stands on the window sills of the town: Bldg_WinThings_Color.png, 4 x 4 pictures of 0.8 x 0.5 m with colour and outline (alpha), rendered with Blender's Cycles from simple solids.

    /home/user/bpyvenv/bin/python Tools/world/textures/win_sill.py [--draft] [--out=<folder>]            (needs the python that has bpy, about a minute)

One row (from the top) per kind of room: living and tatami rooms | kitchen and bath | bedrooms, children, study | offices and stores. IwWindowRooms.cginc puts one or two of them 7 cm behind the glass.
Everyday things without writing or brands, nothing that tells a story. All own work."""
import math
import os
import sys

import numpy as np

from win_rooms import Stage

W, H, PX = 0.8, 0.5, 256


def row(s, x, z, n, lo=0.13, hi=0.21, lean=True):
    """Books side by side, the last one leaning."""
    r = s.rng
    for i in range(n):
        w, h = r.uniform(0.012, 0.034), r.uniform(lo, hi); c = [(0.82, 0.80, 0.72), (0.52, 0.22, 0.18), (0.24, 0.33, 0.46), (0.32, 0.44, 0.33), (0.74, 0.62, 0.38), (0.88, 0.87, 0.84), (0.62, 0.68, 0.74)][r.integers(7)]; o = s.box(x, x + w - 0.001, 0, h, z - 0.07, z + 0.05, s.mat(c, 0.6), 0.002); x += w
    if lean:
        o = s.box(x, x + 0.022, 0, hi * 0.92, z - 0.07, z + 0.05, s.mat((0.70, 0.45, 0.34), 0.6), 0.002); o.rotation_euler = (0, -0.24, 0); o.location[0] += 0.028
    return x


def pet(s, x, z, r, h, c, cap, pump=False, fill=None):
    s.cyl(x, 0, h, z, r, s.mat(c, 0.25)); s.cyl(x, h, h + 0.018, z, r * 0.95, s.mat(c, 0.25), r * 0.45); s.cyl(x, h + 0.018, h + 0.045, z, r * 0.45, s.mat(cap, 0.4))
    if fill:
        s.cyl(x, h * 0.25, h * 0.75, z, r * 1.01, s.mat(fill, 0.5))
    if pump:
        s.cyl(x, h + 0.045, h + 0.075, z, 0.004, s.mat(cap, 0.4)); s.box(x - 0.035, x + 0.010, h + 0.072, h + 0.084, z - 0.008, z + 0.008, s.mat(cap, 0.4), 0.003)


def frame(s, x, z, w, h, c, inner):
    a = s.box(x, x + w, 0, h, z, z + 0.012, s.mat(c, 0.4), 0.003); b = s.box(x + 0.012, x + w - 0.012, 0.012, h - 0.012, z + 0.012, z + 0.015, s.mat(inner, 0.7), 0.001); [setattr(o, "rotation_euler", (0.16, 0, 0)) for o in (a, b)]


def mug(s, x, z, c, r=0.040, h=0.088):
    s.cyl(x, 0, h, z, r * 0.92, s.mat(c, 0.3), r); s.cyl(x + r + 0.012, z - 0.004, z + 0.004, h * 0.5, 0.022, s.mat(c, 0.3), axis="z")


def bear(s, x, z, k, c, ear=0.0):
    m = s.mat(c, 0.95, "cloth", 0.15); d = s.mat((0.08, 0.06, 0.05), 0.3); s.ball(x, 0.085 * k, z, 0.070 * k, m, 0.085 * k); s.ball(x, 0.205 * k, z, 0.062 * k, m); n = s.mat([min(1, q * 1.25) for q in c], 0.95); s.ball(x, 0.192 * k, z - 0.052 * k, 0.026 * k, n)
    for a in (-1, 1):
        s.ball(x + a * 0.046 * k, (0.262 + ear) * k, z, 0.023 * k, m, (0.023 + ear) * k); s.ball(x + a * 0.060 * k, 0.030 * k, z - 0.055 * k, 0.034 * k, m); s.ball(x + a * 0.072 * k, 0.115 * k, z - 0.02 * k, 0.026 * k, m, 0.045 * k); s.ball(x + a * 0.022 * k, 0.218 * k, z - 0.058 * k, 0.007 * k, d)


def plants(s): s.plant(0.20, 0, 0.1, 0.27, n=26); s.plant(0.45, 0, 0.12, 0.17, n=16, long_=True); s.cyl(0.66, 0, 0.07, 0.1, 0.045, s.mat((0.86, 0.84, 0.78)), 0.055); [s.leaf(0.66 + 0.012 * math.cos(i), 0.06, 0.1 + 0.012 * math.sin(i), 0.10, 0.030, 1.2, i * 1.1, s.mat((0.42, 0.56, 0.40), 0.5), 0.2) for i in range(9)]
def frames(s): frame(s, 0.05, 0.12, 0.15, 0.20, (0.46, 0.32, 0.20), (0.72, 0.74, 0.68)); frame(s, 0.24, 0.10, 0.20, 0.15, (0.80, 0.78, 0.72), (0.58, 0.68, 0.72)); s.cyl(0.58, 0.075, 0.10, 0.085, 0.075, s.mat((0.56, 0.40, 0.26), 0.4), axis="z"); s.cyl(0.58, 0.069, 0.076, 0.085, 0.063, s.mat((0.93, 0.92, 0.88)), axis="z"); s.box(0.578, 0.582, 0.085, 0.13, 0.064, 0.068, s.mat((0.1, 0.1, 0.1)), 0); s.box(0.58, 0.615, 0.083, 0.087, 0.064, 0.068, s.mat((0.1, 0.1, 0.1)), 0); s.ball(0.73, 0.03, 0.12, 0.035, s.mat((0.62, 0.40, 0.30), 0.4), 0.03)
def vase(s):
    s.cyl(0.55, 0, 0.13, 0.1, 0.045, s.mat((0.34, 0.44, 0.52), 0.25), 0.060); s.cyl(0.55, 0.13, 0.19, 0.1, 0.060, s.mat((0.34, 0.44, 0.52), 0.25), 0.028)
    for i in range(8):
        a = i * 0.9; s.leaf(0.55, 0.19, 0.1, 0.24, 0.008, 1.15 + 0.05 * (i % 4), a, s.mat((0.36, 0.44, 0.24), 0.6), 0.10); q = 0.24 * math.cos(1.1 + 0.05 * (i % 4)); s.ball(0.55 + q * math.cos(a) * 0.95, 0.19 + 0.205, 0.1 + q * math.sin(a) * 0.95, 0.020, s.mat((0.86, 0.80, 0.62) if i % 3 else (0.80, 0.52, 0.50), 0.8), 0.028)
    s.box(0.10, 0.34, 0, 0.022, 0.02, 0.18, s.mat((0.50, 0.24, 0.20)), 0.002); s.box(0.12, 0.33, 0.022, 0.050, 0.03, 0.18, s.mat((0.85, 0.83, 0.76)), 0.002); s.box(0.11, 0.31, 0.050, 0.068, 0.02, 0.17, s.mat((0.28, 0.38, 0.50)), 0.002); s.cyl(0.21, 0.068, 0.115, 0.1, 0.04, s.mat((0.62, 0.55, 0.42), 0.5), 0.055)
def orchid(s):
    s.cyl(0.30, 0, 0.12, 0.1, 0.055, s.mat((0.90, 0.89, 0.86), 0.25), 0.065); [s.leaf(0.30, 0.12, 0.1, 0.20, 0.055, 0.6, i * 1.3 + 0.3, s.mat((0.18, 0.38, 0.16), 0.35), 0.9) for i in range(5)]; s.cyl(0.31, 0.12, 0.36, 0.1, 0.004, s.mat((0.40, 0.46, 0.26)))
    for i in range(6):
        x, y = 0.33 + 0.036 * i, 0.375 + 0.045 * math.sin(i * 0.55) - 0.004 * i * i; m = s.mat((0.93, 0.88, 0.90), 0.6); s.ball(x, y, 0.09, 0.024, m, 0.020, 0.006); s.ball(x, y, 0.083, 0.007, s.mat((0.74, 0.36, 0.50), 0.5))
    s.ball(0.64, 0.045, 0.12, 0.055, s.mat((0.72, 0.62, 0.46), 0.7), 0.045); s.cyl(0.64, 0.08, 0.10, 0.12, 0.02, s.mat((0.72, 0.62, 0.46), 0.7))


def sink(s): pet(s, 0.12, 0.10, 0.034, 0.17, (0.42, 0.66, 0.42), (0.90, 0.90, 0.88), fill=(0.82, 0.86, 0.70)); pet(s, 0.22, 0.13, 0.030, 0.13, (0.90, 0.88, 0.70), (0.86, 0.50, 0.24)); s.box(0.30, 0.41, 0, 0.035, 0.05, 0.12, s.mat((0.86, 0.76, 0.32), 0.95, "cloth"), 0.008); s.cyl(0.52, 0, 0.12, 0.12, 0.05, s.mat((0.75, 0.76, 0.76), 0.2)); [s.box(0.49 + 0.018 * i, 0.497 + 0.018 * i, 0.08, 0.22 + 0.02 * (i % 3), 0.11, 0.13, s.mat(((0.62, 0.46, 0.30), (0.78, 0.78, 0.77), (0.30, 0.30, 0.31))[i % 3], 0.3), 0.002) for i in range(4)]; pet(s, 0.69, 0.10, 0.042, 0.20, (0.90, 0.91, 0.92), (0.30, 0.46, 0.66), fill=(0.50, 0.66, 0.80))
def jars(s):
    for i, (x, h, c) in enumerate(((0.10, 0.10, (0.56, 0.36, 0.20)), (0.205, 0.13, (0.84, 0.80, 0.66)), (0.315, 0.10, (0.66, 0.30, 0.22)))):
        s.cyl(x, 0, h, 0.1, 0.044, s.mat(c, 0.2)); s.cyl(x, h, h + 0.02, 0.1, 0.040, s.mat((0.75, 0.75, 0.74), 0.3))
    s.cyl(0.52, 0, 0.13, 0.12, 0.085, s.mat((0.76, 0.77, 0.77), 0.15), 0.070); s.ball(0.52, 0.13, 0.12, 0.070, s.mat((0.76, 0.77, 0.77), 0.15), 0.030); s.ball(0.52, 0.172, 0.12, 0.012, s.mat((0.12, 0.12, 0.12))); s.leaf(0.59, 0.05, 0.12, 0.10, 0.03, 0.9, 0.0, s.mat((0.74, 0.75, 0.75), 0.2), -0.1); s.box(0.44, 0.60, 0.215, 0.23, 0.11, 0.13, s.mat((0.12, 0.12, 0.12)), 0.006); [s.box(x, x + 0.008, 0.13, 0.22, 0.115, 0.125, s.mat((0.12, 0.12, 0.12)), 0.002) for x in (0.445, 0.587)]; pet(s, 0.71, 0.1, 0.036, 0.19, (0.36, 0.22, 0.14), (0.70, 0.20, 0.16))
def mugs(s): mug(s, 0.10, 0.10, (0.88, 0.86, 0.80)); mug(s, 0.24, 0.12, (0.36, 0.46, 0.58)); mug(s, 0.37, 0.09, (0.72, 0.42, 0.30)); s.plant(0.56, 0, 0.1, 0.19, n=34); s.cyl(0.72, 0, 0.15, 0.1, 0.035, s.mat((0.62, 0.74, 0.72), 0.1), 0.040)
def bath(s): pet(s, 0.12, 0.1, 0.040, 0.18, (0.90, 0.90, 0.91), (0.86, 0.86, 0.86), True); pet(s, 0.25, 0.1, 0.040, 0.18, (0.78, 0.60, 0.66), (0.92, 0.92, 0.92), True); pet(s, 0.38, 0.1, 0.036, 0.15, (0.46, 0.66, 0.72), (0.92, 0.92, 0.92), True); s.cyl(0.55, 0, 0.09, 0.1, 0.036, s.mat((0.90, 0.88, 0.60), 0.3), 0.042); [setattr(s.box(0.530 + 0.018 * i, 0.537 + 0.018 * i, 0.03, 0.19, 0.09, 0.10, s.mat(c, 0.4), 0.002), "rotation_euler", (0, 0.12 * (i - 1), 0)) for i, c in enumerate(((0.30, 0.56, 0.72), (0.84, 0.42, 0.44), (0.42, 0.66, 0.46)))]; s.ball(0.70, 0.035, 0.1, 0.05, s.mat((0.90, 0.72, 0.36), 0.95, "cloth", 0.2), 0.035)


def toys(s): bear(s, 0.20, 0.12, 1.0, (0.62, 0.42, 0.26)); bear(s, 0.42, 0.12, 0.78, (0.86, 0.82, 0.78), 0.07); [s.box(0.55 + 0.05 * (i % 3) + (0.02 if i > 2 else 0), 0.597 + 0.05 * (i % 3) + (0.02 if i > 2 else 0), 0.047 * (i // 3), 0.047 * (i // 3) + 0.046, 0.08, 0.126, s.mat(c, 0.5), 0.004) for i, c in enumerate(((0.80, 0.34, 0.26), (0.88, 0.72, 0.30), (0.34, 0.54, 0.68), (0.42, 0.62, 0.42), (0.86, 0.80, 0.66)))]
def globe(s): x = row(s, 0.04, 0.1, 9); s.cyl(0.58, 0, 0.02, 0.1, 0.065, s.mat((0.36, 0.24, 0.16), 0.4)); s.cyl(0.58, 0.02, 0.06, 0.1, 0.010, s.mat((0.70, 0.62, 0.40), 0.3)); s.ball(0.58, 0.155, 0.1, 0.095, s.mat((0.32, 0.52, 0.66), 0.35, "spots", 0.30, scale=1.6)); s.cyl(0.72, 0, 0.10, 0.1, 0.032, s.mat((0.30, 0.32, 0.36))); [s.box(0.705 + 0.012 * i, 0.712 + 0.012 * i, 0.06, 0.17 + 0.012 * (i % 2), 0.09, 0.097, s.mat(((0.86, 0.66, 0.26), (0.70, 0.28, 0.24), (0.30, 0.44, 0.62))[i % 3]), 0.001) for i in range(4)]
def bedside(s): s.box(0.06, 0.29, 0, 0.085, 0.05, 0.17, s.mat((0.70, 0.76, 0.80), 0.7), 0.004); s.leaf(0.17, 0.085, 0.11, 0.07, 0.09, 1.3, 0.2, s.mat((0.95, 0.95, 0.94), 0.9), 0.6); s.box(0.36, 0.47, 0.01, 0.10, 0.08, 0.13, s.mat((0.86, 0.85, 0.82), 0.35), 0.012); s.box(0.375, 0.455, 0.030, 0.082, 0.077, 0.081, s.mat((0.20, 0.25, 0.22), 0.15), 0.001); s.cyl(0.57, 0, 0.075, 0.1, 0.028, s.mat((0.82, 0.66, 0.62), 0.12)); s.cyl(0.57, 0.075, 0.10, 0.1, 0.012, s.mat((0.72, 0.64, 0.40), 0.2)); s.cyl(0.65, 0, 0.11, 0.12, 0.022, s.mat((0.66, 0.76, 0.76), 0.12)); s.cyl(0.65, 0.11, 0.135, 0.12, 0.014, s.mat((0.92, 0.92, 0.90), 0.2)); s.cyl(0.735, 0, 0.045, 0.09, 0.036, s.mat((0.90, 0.88, 0.85), 0.25))
def shelfful(s): x = row(s, 0.05, 0.1, 6, 0.16, 0.24, False); s.box(x + 0.01, x + 0.21, 0, 0.16, 0.04, 0.18, s.mat((0.72, 0.56, 0.38), 0.95, "cloth", 0.25), 0.012); s.box(x + 0.03, x + 0.19, 0.16, 0.19, 0.05, 0.17, s.mat((0.84, 0.82, 0.76), 0.95), 0.012); s.ball(0.62, 0.045, 0.1, 0.045, s.mat((0.90, 0.90, 0.88), 0.5)); s.cyl(0.725, 0, 0.012, 0.1, 0.04, s.mat((0.5, 0.36, 0.24))); s.cyl(0.725, 0.012, 0.07, 0.1, 0.008, s.mat((0.76, 0.66, 0.36), 0.2)); s.cyl(0.725, 0.07, 0.14, 0.1, 0.016, s.mat((0.80, 0.70, 0.38), 0.2), 0.042)


def files(s):
    x = 0.03
    for i in range(10):
        w = s.rng.uniform(0.045, 0.078); c = [(0.32, 0.44, 0.64), (0.84, 0.84, 0.82), (0.48, 0.57, 0.46), (0.36, 0.37, 0.40)][s.rng.integers(4)]
        if x + w > 0.77:
            break
        s.box(x, x + w - 0.002, 0, 0.315, 0.04, 0.22, s.mat(c, 0.5), 0.003); x += w
def cartons(s): s.box(0.05, 0.42, 0, 0.24, 0.03, 0.25, s.mat((0.72, 0.56, 0.38), 0.75, "spots", 0.05), 0.004); s.box(0.10, 0.38, 0.24, 0.40, 0.04, 0.23, s.mat((0.78, 0.62, 0.43), 0.75, "spots", 0.05), 0.004); s.box(0.46, 0.74, 0, 0.30, 0.03, 0.25, s.mat((0.68, 0.52, 0.35), 0.75, "spots", 0.05), 0.004); [s.box(a, a + 0.05, 0.0, h + 0.001, 0.028, 0.252, s.mat((0.82, 0.70, 0.50), 0.35), 0) for a, h in ((0.21, 0.24), (0.575, 0.30))]
def printer(s): s.box(0.06, 0.50, 0.01, 0.20, 0.03, 0.30, s.mat((0.80, 0.80, 0.78), 0.4), 0.015); s.box(0.10, 0.46, 0.06, 0.10, 0.026, 0.04, s.mat((0.22, 0.23, 0.24)), 0.003); o = s.box(0.14, 0.42, 0.19, 0.38, 0.24, 0.25, s.mat((0.93, 0.93, 0.91)), 0.002); o.rotation_euler = (-0.25, 0, 0); [s.box(0.55 + 0.003 * (i % 2), 0.76 + 0.004 * (i % 3), 0.022 * i, 0.022 * i + 0.021, 0.04, 0.26, s.mat(((0.90, 0.89, 0.85), (0.80, 0.78, 0.70), (0.62, 0.70, 0.78))[i % 3]), 0.002) for i in range(6)]
def officeplant(s): s.plant(0.24, 0, 0.12, 0.32, n=18, long_=True); s.box(0.48, 0.74, 0, 0.05, 0.05, 0.25, s.mat((0.28, 0.30, 0.33), 0.6), 0.004); s.box(0.49, 0.72, 0.055, 0.10, 0.05, 0.24, s.mat((0.88, 0.87, 0.83)), 0.003); s.cyl(0.60, 0.10, 0.19, 0.12, 0.036, s.mat((0.40, 0.42, 0.45), 0.4))


SETS = [plants, frames, vase, orchid, sink, jars, mugs, bath, toys, globe, bedside, shelfful, files, cartons, printer, officeplant]


def sill(draft=False, only=None):
    from PIL import Image
    out = np.zeros((4 * PX, 4 * PX, 4), np.float32)
    for i, f in enumerate(SETS):
        if only and i not in only:
            continue
        s = Stage(W, H, 0.4, 50 + i); f(s); s.box(-1, 2, -0.02, -0.0005, -0.02, 0.4, s.mat((0.70, 0.66, 0.60), 0.8), 0)

        def cam(c, o, r):
            c.type = "ORTHO"; c.sensor_fit = "HORIZONTAL"; c.ortho_scale = W; o.location = (W / 2, -3, H / 2 - 0.001); r.resolution_x, r.resolution_y = 2 * PX, round(2 * PX * H / W); w = s.bpy.data.worlds.new("w"); s.scene.world = w; b = w.node_tree.nodes.get("Background") or w.node_tree.nodes.new("ShaderNodeBackground"); b.inputs[0].default_value = (1, 1, 1, 1); b.inputs[1].default_value = 0.75
            L = s.bpy.data.lights.new("k", "AREA"); L.energy = 9.0; L.size = 1.2; k = s.bpy.data.objects.new("k", L); s.scene.collection.objects.link(k); k.location = (-0.3, -1.5, 1.6); k.rotation_euler = (math.radians(48), 0, math.radians(-22))
        a = s.shoot(samples=16 if draft else 64, cam=cam, alpha=True); al = a[..., 3:4].clip(0, 1); c = np.power(np.clip(a[..., :3] / np.maximum(al, 1e-4), 0, 1), 1 / 2.2) * 0.95
        # colour runs on under the edge, so no dark seam appears when the picture gets small
        near = c * al; w = al.copy()
        for k in range(24):
            near = sum(np.roll(near, d, x) for d in (-1, 1) for x in (0, 1)) / 4 + near; w = sum(np.roll(w, d, x) for d in (-1, 1) for x in (0, 1)) / 4 + w; m = np.maximum(w.max(), 1e-6); near /= m; w /= m
        c = np.where(al > 0.5, c, near / np.maximum(w, 1e-9)); q = np.concatenate([c, al], 2)
        out[(i // 4) * PX:(i // 4 + 1) * PX, (i % 4) * PX:(i % 4 + 1) * PX] = np.stack([np.asarray(Image.fromarray(q[..., k].astype(np.float32)).resize((PX, PX), Image.BOX)) for k in range(4)], -1).clip(0, 1)
    out[::PX] *= (1, 1, 1, 0); out[:, ::PX] *= (1, 1, 1, 0); out[:, PX - 1::PX] *= (1, 1, 1, 0); return out


if __name__ == "__main__":
    from PIL import Image
    arg = dict((q[2:].split("=", 1) + [""])[:2] for q in sys.argv[1:]); a = sill("draft" in arg, [int(q) for q in arg["only"].split(",")] if arg.get("only") else None); d = arg.get("out") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../Assets/Iwatsuki/Art/Textures/Bldg_WinThings"); os.makedirs(d, exist_ok=True); Image.fromarray((a * 255 + 0.5).astype(np.uint8), "RGBA").save(os.path.join(d, "Bldg_WinThings_Color.png"), optimize=True)
