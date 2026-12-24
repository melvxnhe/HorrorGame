#!/usr/bin/env python3
"""train_spill.py - the light a standing train throws through its windows and doors onto the platform (FR-692), and that of its lamps on the track (FR-696).

    /home/user/bpyvenv/bin/python Tools/world/station/train_spill.py          # writes CarSpill.png and CarBeam.png in Assets/Iwatsuki/Station/Art (numpy, scipy, Pillow; half a minute)

Calculated, not drawn: for every point of the floor beside the car the light of the two LED strips of the ceiling (each piece of a strip that the point sees through an
opening) and of the bright room behind (walls, ceiling). In the way: the body, the luggage racks, the panels beside the doors. The numbers are those of the car:
RailLayout.cs, CarriageBuilder.cs ("detail sizes"), CarriageBuilder.Mesh.cs; change them there and here.
Picture 512 x 256, linear, read by Assets/Iwatsuki/Shaders/IwTrainSpill.shader; u = along the car (20 m), v = away from it: the middle line is the car's side in both
halves (bright beside bright, so the small versions of the picture do not mix light into dark), the upper and the lower edge are DEPTH metres away.
    upper half: a car between two others; lower half: a car with a cab at its +x end (turned round for the other end)
    R = windows and the panes of closed doors, G = what open doors add; square roots of the light, 1 = PEAK times the light on the car's own floor."""
import os
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "..", "..", "Assets", "Iwatsuki", "Station", "Art", "CarSpill.png")
BEAM = os.path.join(os.path.dirname(OUT), "CarBeam.png")
W, H, DEPTH, LENGTH = 512, 128, 4.5, 20.0            # CarriageBuilder.SpillDepth
PEAK = 0.5
STEP = 0.05                                          # car floor over the platform (y = 0 here)
DOORS, DOOR_HW, DOOR_H = (-7.23, -2.41, 2.41, 7.23), 0.65, 1.85
IN_W, OUT_W, CEIL = 1.30, 1.40, 2.30
SILL, TOP = 0.88, 1.80                               # side windows over the car floor
LEAF = (0.98, 1.72, 0.22, 0.34)                      # pane of a door leaf: low, high, half width, its middle from the door's middle
RACK_Y, RACK_Z = 1.75, (0.96, 1.29)
PANEL_H, PANEL_Z = 1.76, 0.74                        # panels beside the doors: from the wall to z 0.74
STRIP_Z, STRIP_HW = 0.62, 0.055
GLASS = 0.8                                          # what a pane lets through
CAB_X = 9.75 - 1.20


def openings(cab):
    """(x0, x1, y0, y1, pane) of one side: windows and door panes, open doors; for a car and halves of its neighbours."""
    win, leaf, door = [], [], []
    for c, cabs in ((-20.0, False), (0.0, cab), (20.0, None if cab else False)):
        if cabs is None: continue
        for a, b in ((-7.23, -2.41), (-2.41, 2.41), (2.41, 7.23)):
            m, h = (a + b) / 2, (b - a - 1.3) / 2 - 0.22
            win += [(c + m - h, c + m - 0.05), (c + m + 0.05, c + m + h)]
        win.append((c - 9.60 + 0.25, c - 7.88 - 0.27))
        if not cabs: win.append((c + 7.88 + 0.27, c + 9.60 - 0.25))
        for d in DOORS:
            door.append((c + d - DOOR_HW, c + d + DOOR_HW)); leaf += [(c + d + s * LEAF[3] - LEAF[2], c + d + s * LEAF[3] + LEAF[2]) for s in (-1, 1)]
    return win, leaf, door


def inside(x, spans):
    e = np.sort(np.array(spans).ravel()); return np.searchsorted(e, x) % 2 == 1


def panels(cab):
    x = []
    for c in ((-20.0, 0.0) if cab else (-20.0, 0.0, 20.0)):
        for d in DOORS:
            x += [c + d - 0.69] + ([] if cab and c == 0 and d == DOORS[3] else [c + d + 0.69])
    return np.array(x)


def light(cab, xs, zs):
    """(closed, open) light on the floor at xs, zs (distance from the car's side), in units of the light on the car's floor."""
    win, leaf, door = openings(cab); pan = panels(cab); end = CAB_X if cab else 30.0
    X, Z = np.meshgrid(xs, zs + OUT_W); X, Z = X.ravel().astype("f4"), Z.ravel().astype("f4")
    closed, opened = np.zeros(X.size, "f4"), np.zeros(X.size, "f4")

    def passes(sx, sy, sz):
        """Which lines from the floor points to a point of the room (sy over the car floor) get through: (window, open door)."""
        def at(z): t = (Z - z) / (Z - sz); return X + (sx - X) * t, (sy + STEP) * t - STEP       # x, height over the car floor
        w = np.ones(X.size, bool); d = w.copy(); p = w.copy()
        for z in (OUT_W - 0.02, IN_W + 0.01):
            x, y = at(z); w &= inside(x, win) & (y > SILL) & (y < TOP); p &= inside(x, leaf) & (y > LEAF[0]) & (y < LEAF[1]); d &= inside(x, door) & (y > 0) & (y < DOOR_H)
        t = (RACK_Y + STEP) / (sy + STEP); z = Z + (sz - Z) * t; x = X + (sx - X) * t              # racks hang over the seats, not in the doorways
        w &= ~((z > RACK_Z[0]) & (z < RACK_Z[1])); d &= ~((z > RACK_Z[0]) & (z < RACK_Z[1]) & ~inside(x, door)); p &= ~((z > RACK_Z[0]) & (z < RACK_Z[1]) & ~inside(x, door))
        ok = np.ones(X.size, bool)
        for q in pan:
            if abs(q - sx) > 14: continue
            dx = sx - X; t = np.where(np.abs(dx) > 1e-4, (q - X) / np.where(np.abs(dx) > 1e-4, dx, 1), -1); hit = (t > 0) & (t < 1); z = Z + (sz - Z) * t; y = (sy + STEP) * t - STEP
            ok &= ~(hit & (z > PANEL_Z) & (z < IN_W) & (y < PANEL_H) & (y > 0))
        return w & ok, d & ok, p & ok

    def add(sx, sy, sz, power, nx, ny, nz):
        """A small piece of surface (power = radiance x area) with normal n."""
        dx, dy, dz = sx - X, sy + STEP, sz - Z; r2 = dx * dx + dy * dy + dz * dz; cs = -(nx * dx + ny * dy + nz * dz)
        f = power * np.maximum(cs, 0) * dy / (r2 * r2); w, d, p = passes(sx, sy, sz)
        g = f * (np.where(w | p, GLASS, 0)); closed[:] += g; opened[:] += np.where(d, f, 0) - f * np.where(p, GLASS, 0)

    # light on the car's own floor under the strips (the unit), with the same thrown-back share of the room
    dx = 0.1; sxs = np.arange(-17.95 if not cab else -17.95, min(end, 18.0), dx)
    unit = sum(1.0 * dx * 2 * STRIP_HW * CEIL * CEIL / (x * x + CEIL * CEIL + STRIP_Z ** 2) ** 2 for x in np.arange(-10, 10, dx)) * 2
    wall = 0.55 * unit / np.pi * 1.1                                                             # radiance of walls and ceiling: they get about as much as the floor, white
    unit *= 1.45
    for x in sxs:
        for s in (-1, 1):
            for o in (-0.75, -0.25, 0.25, 0.75): add(float(x + 0.05), CEIL - 0.03, s * STRIP_Z + o * STRIP_HW, dx * STRIP_HW * 0.5, 0, -1, 0)
    d2 = 0.4
    for x in np.arange(-15.8, min(end, 16.0), d2):
        for z in (-1.1, -0.75, -0.3, 0.1, 0.5): add(float(x), CEIL, z, wall * d2 * 0.42, 0, -1, 0)
        for y in (0.6, 1.0, 1.4, 1.8, 2.15): add(float(x), y, -IN_W, wall * (0.45 if y < 1.9 and y > 0.85 else 0.8) * d2 * 0.4, 0, 0, 1)      # the far side: half of it is windows
    return closed.reshape(len(zs), len(xs)) / unit, np.maximum(opened, 0).reshape(len(zs), len(xs)) / unit


# --- the lamps at the ends (CarriageBuilder.Front.cs: HeadS, LampY; TailS0..S1); picture 256 x 256, u = across the track (BEAM_W metres, 0.5 = its middle), the
# middle line = the front of the train as above; upper half: head lamps, BEAM_L[0] metres ahead; lower half: tail lamps, BEAM_L[1] metres
BEAM_W, BEAM_L, LAMP_H = 7.0, (60.0, 6.0), 1.62 + 0.18          # lamps over the ballast
HEAD_Z, TAIL_Z = (0.83, 1.005), (0.56, 0.64)


def beam():
    x = (np.arange(256) + 0.5) / 256 * BEAM_W - BEAM_W / 2; out = np.zeros((256, 256, 3), "f4")
    for half, lamps in enumerate((HEAD_Z, TAIL_Z)):
        d = (np.arange(128) + 0.5) / 128 * BEAM_L[half]; X, D = np.meshgrid(x, d); e = np.zeros_like(X)
        for z in lamps:
            for s in (-1, 1):
                r2 = (X - s * z) ** 2 + D ** 2 + LAMP_H ** 2; a = np.degrees(np.arctan2(X - s * z, D)); v = np.degrees(np.arctan2(LAMP_H, D))      # angle to the side, angle down
                if half == 0: i = np.exp(-(a / 7) ** 2 - (np.maximum(v - 1, 0) / 4) ** 2) + 0.008 * np.exp(-(a / 32) ** 2 - (v / 28) ** 2)       # the beam and the stray light of its glass
                else: i = np.cos(np.radians(np.minimum(np.hypot(a, v), 90)))
                e += i * LAMP_H / r2 ** 1.5
        e /= e.max(); side = np.clip((BEAM_W / 2 - np.abs(X)) / 0.9, 0, 1); far = np.clip((BEAM_L[half] - D) / (BEAM_L[half] * 0.4), 0, 1)
        e *= side * side * (3 - 2 * side) * far * far * (3 - 2 * far) * np.clip(D / 0.4, 0, 1)
        print("head" if half == 0 else "tail", "brightest %.1f m ahead; half of it from %.1f to %.1f m" % ((d[e.max(1).argmax()],) + tuple(d[np.nonzero(e.max(1) > 0.5)[0][[0, -1]]])))
        q = np.sqrt(e); out[(slice(127, None, -1) if half == 0 else slice(128, 256))] = q[..., None]
    out[0] = out[-1] = 0; out[:, 0] = out[:, -1] = 0
    Image.fromarray((out * 255 + 0.5).astype(np.uint8), "RGB").save(BEAM, optimize=True); print("wrote", os.path.normpath(BEAM), os.path.getsize(BEAM) // 1024, "KB")


def main():
    if "--beam" in sys.argv: return beam()
    xs = (np.arange(W // 2) + 0.5) / (W // 2) * LENGTH - LENGTH / 2; zs = (np.arange(H // 2) + 0.5) / (H // 2) * DEPTH; rows = []
    for cab in (False, True):
        c, o = light(cab, xs, zs)
        end = np.clip((LENGTH / 2 - xs) / 0.6, 0, 1) if cab else 1.0                              # nothing beside the front of the train
        far = np.clip((DEPTH - zs) / 1.0, 0, 1)[:, None]; far = far * far * (3 - 2 * far)          # the picture ends in the dark
        soft = lambda q: gaussian_filter(q, (1.3, 0.8), mode="nearest")                           # 9 cm: the pieces the strips are cut into do not show
        rows.append([np.sqrt(np.clip(soft(q) * end * far / PEAK, 0, 1)) for q in (c, o)])
        print("cab" if cab else "mid", "closed: highest %.3f, mean %.3f; doors add: highest %.3f" % (c.max(), c.mean(), o.max()))
    px = np.zeros((2 * H, W, 3), "f4")
    for r, pair in enumerate(rows):
        for ch, q in enumerate(pair):
            im = Image.fromarray((q[::-1] if r == 0 else q).astype("f4") * 255).resize((W, H), Image.BICUBIC); px[r * H:(r + 1) * H, :, ch] = np.asarray(im)
    px[0] = px[-1] = 0
    out = sys.argv[1] if len(sys.argv) > 1 else OUT
    Image.fromarray(np.clip(px + 0.5, 0, 255).astype(np.uint8), "RGB").save(out, optimize=True); print("wrote", os.path.normpath(out), os.path.getsize(out) // 1024, "KB")
    if out == OUT: beam()


if __name__ == "__main__":
    main()
