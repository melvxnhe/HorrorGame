"""pots_things.py - pots, boxes and what stands about: vessels of the wear atlas in true sizes (go = 3 cm of diameter), stakes, cans, hose, dry leaves; and Group, which puts plants into them.
Sizes and habits: research/flowers_pots_crops.md chapters 5 and 8 (plastic 6-10 go, box planters 65 x 23 cm, fish boxes of polystyrene with holes, hollow blocks 39 x 19 x 12 cm)."""
import math

import numpy as np

import pl_common as PC
from pots_mesh import LEAF, MATT, SHINE, Frame, Plant, box, cells, circle, curve, lerp, loft, part, pole, polar, ring, rng_of, rounded, soil_box, soil_round, unit

UP = np.array([0, 0, 1.0])
# kind: (foot / rim radius, height / rim diameter, rim band height share, band width, wall thickness, wall cell, inner cell, material, share of the picture's v where the band starts)
POTS = {
    "clay": (0.66, 0.90, 0.20, 0.0045, 0.0085, "clay_lime", "inner_clay", "matt", 0.80), "clay_new": (0.66, 0.92, 0.20, 0.0045, 0.0085, "clay_new", "inner_clay", "matt", 0.80),
    "clay_moss": (0.68, 0.88, 0.20, 0.0045, 0.0090, "clay_moss", "inner_clay", "matt", 0.80), "glazed": (0.70, 0.86, 0.14, 0.0060, 0.0100, "clay_glazed", "inner_clay", "shine", 0.80),
    "brown": (0.72, 0.88, 0.16, 0.0040, 0.0030, "pl_brown", "inner_plastic", "shine", 0.84), "white": (0.72, 0.90, 0.16, 0.0040, 0.0030, "pl_white", "inner_plastic", "shine", 0.84),
    "grey": (0.74, 0.90, 0.16, 0.0040, 0.0030, "pl_grey", "inner_plastic", "shine", 0.84), "black": (0.74, 0.92, 0.10, 0.0025, 0.0015, "pl_black", "inner_plastic", "matt", 0.84),
    "green": (0.70, 0.82, 0.16, 0.0040, 0.0030, "pl_green", "inner_plastic", "shine", 0.84), "blue": (0.72, 0.88, 0.16, 0.0040, 0.0030, "pl_blue", "inner_plastic", "shine", 0.84),
    "blueglaze": (0.62, 0.98, 0.14, 0.0070, 0.0130, "gl_blue", "inner_clay", "shine", 0.86), "browngl": (0.74, 0.72, 0.14, 0.0070, 0.0110, "gl_brown", "inner_clay", "shine", 0.86),
}
SIDES = (20, 10, 6)


class Group:
    """One piece at one level: puts vessels and plants into mb."""

    def __init__(self, mb, lod, seed):
        self.mb, self.lod, self.seed, self.n = mb, lod, seed, 0
        self.lim = None

    def rng(self, tag=""):
        self.n += 1
        return rng_of("group", self.seed, self.n, tag)

    # -------------------------------------------- plants

    def plant(self, name, F, k=1.0, thin=0.42, turn=None, far=True):
        from pots_plants import plant
        P = plant(name)
        f = F.then(Frame((0, 0, 0), s=k))
        if self.lod < 2:
            P.write(self.mb, f, self.lod, thin)
        elif far:
            P.far(self.mb, f, "far_" + name, turn=0.4 if turn is None else turn)
        return P

    # -------------------------------------------- round pots

    def pot(self, kind, x, y, d, z=0.0, soil="soil_a", plant=None, k=1.0, yaw=None, fill=0.82, tilt=None, saucer=None, mound=0.018, stems=((0, 0),), thin=0.42, lean=0.0, h=None, lift=0.0, sides=None):
        """Pot with the outer rim diameter d (metres) at x, y; returns the frame of its soil. plant = name in pots_plants.ARCH, k its size."""
        r = self.rng(kind)
        foot, hh, band, bw, wall, cell, inner, mat, vb = POTS[kind]
        R, H = d / 2, (h or d * hh)
        m = MATT if mat == "matt" else SHINE
        yaw = r.uniform(0, 6.283) if yaw is None else yaw
        tilt = abs(r.normal(0, 0.016)) if tilt is None else tilt
        F = Frame((x, y, z + lift), yaw=yaw, lean=tilt, lean_to=r.uniform(0, 6.28))
        s = (sides or (20 if d > 0.21 else 18 if d > 0.14 else 16)) if self.lod == 0 else (10 if d > 0.21 else 8) if self.lod == 1 else 6 if d > 0.2 else 5 if d > 0.14 else 4
        o = circle(s, 2, u0=r.uniform(0, 2))
        rb = R - bw
        zb = H * (1 - band)
        rf = R * foot
        if saucer:
            z1 = self.saucer(x, y, R * foot + 0.028, z, saucer)
            F = Frame((x, y, z1), yaw=yaw, lean=tilt, lean_to=0.3)
        fz = H * fill if self.lod < 2 else H * 0.90
        if self.lod == 0:
            loft(self.mb, F, o, [(rf - 0.001, -0.004, 0.0), (rb, zb, vb)], cell, m)
            loft(self.mb, F, o, [(R, zb, vb), (R + 0.001, H - 0.002, 0.985)], cell, m)
            loft(self.mb, F, o, [(rb, zb, vb), (R, zb, vb + 0.01)], cell, m, flat=True)
            loft(self.mb, F, o, [(R + 0.001, H - 0.002, 0.985), (R - wall - 0.001, H - 0.002, 0.995)], cell, m, flat=True)
            ri = lerp(rf, rb, fz / zb) - wall if fz < zb else rb - wall
            loft(self.mb, F, o, [(R - wall - 0.001, H - 0.002, 0.95), (ri, fz - 0.006, 0.1)], inner, MATT)
            soil_round(self.mb, F, ri + 0.001, fz, soil, s // 2, r, mound, stems)
        elif self.lod == 1:
            loft(self.mb, F, o, [(rf, -0.004, 0.0), (rb, zb, vb)], cell, m)
            loft(self.mb, F, o, [(R, zb, vb), (R, H, 0.99)], cell, m)
            loft(self.mb, F, o, [(R, H, 0.985), (R - wall, H, 0.95)], cell, m, flat=True)
            loft(self.mb, F, o, [(R - wall, H, 0.95), (rb - wall, fz - 0.004, 0.1)], inner, MATT)
            soil_round(self.mb, F, rb - wall, fz, soil, 6, r, mound, stems, rings=0)
        else:
            loft(self.mb, F, o, [(rf, -0.004, 0.0), (R, H, 0.99)], cell, m)
            soil_round(self.mb, F, R, fz + 0.02, soil, s, r, 0.0, stems, rings=0)
        S = F.then(Frame((0, 0, fz + mound * 0.8)))
        if plant:
            self.plant(plant, S.then(Frame(yaw=r.uniform(0, 6.283) if yaw is None else 0.0, lean=lean, lean_to=r.uniform(0, 6.28))), k, thin)
        return S

    def saucer(self, x, y, R, z, kind="brown"):
        cell, m = ("pl_" + kind, SHINE) if kind in ("brown", "green", "white") else ("clay_lime", MATT)
        if self.lod == 2:
            return z + 0.009
        F = Frame((x, y, z))
        o = circle((18, 10)[self.lod])
        if self.lod < 2:
            loft(self.mb, F, o, [(R * 0.86, -0.003, 0.80), (R, 0.024, 0.97)], cell, m)
            loft(self.mb, F, o, [(R, 0.024, 0.97), (R - 0.003, 0.0245, 0.985), (R * 0.86, 0.008, 0.85)], cell, m)
        else:
            loft(self.mb, F, o, [(R * 0.86, -0.003, 0.80), (R, 0.024, 0.97)], cell, m)
        r = self.rng("saucer")
        soil_round(self.mb, F, R * 0.93, 0.010, "soil_c", (9, 6, 6)[self.lod], r, 0.0, rings=0, rough=0.001)
        return z + 0.009

    def empty(self, kind, x, y, d, z=0.0, n=3, yaw=0.0, lying=False, upside=False):
        """Empty pots inside each other; lying = the stack has fallen over; upside = turned over to dry."""
        r = self.rng("empty")
        foot, hh, band, bw, wall, cell, inner, mat, vb = POTS[kind]
        R, H = d / 2, d * hh
        m = MATT if mat == "matt" else SHINE
        base = Frame((x, y, z), yaw=yaw)
        if lying:
            tl = math.pi / 2 - math.atan2(R * (1 - foot), H)
            base = Frame((x, y, z + R * 0.999), yaw=yaw).then(Frame(R=_rx(tl)))
        elif upside:
            base = Frame((x, y, z + H), yaw=yaw).then(Frame(R=_rx(math.pi)))
        s = (18, 8, 5)[self.lod] if d > 0.15 else (16, 7, 4)[self.lod]
        if self.lod == 2:
            hh = H * (1 + (n - 1) * (band + 0.045))
            o = circle(s, 2)
            loft(self.mb, base, o, [(R * foot, 0, 0.0), (R, hh, 0.985)], cell, m)
            soil_round(self.mb, base.then(Frame((0, 0, 0), R=_rx(math.pi))) if upside else base, R * foot if upside else R, 0.0 if upside else hh, "inner_plastic", s, r, 0.0, rings=0, rough=0.0)
            return
        for i in range(n):
            dz = i * H * (band + 0.045)
            F = base.then(Frame((r.normal(0, 0.0015), r.normal(0, 0.0015), dz), yaw=r.uniform(0, 6.28), lean=r.normal(0, 0.012)))
            o = circle(s, 2, u0=r.uniform(0, 2))
            rb, zb = R - bw, H * (1 - band)
            if i == 0:
                loft(self.mb, F, o, [(R * foot, 0, 0.0), (rb, zb, vb)], cell, m)
                if lying or upside:
                    soil_round(self.mb, F.then(Frame(R=_rx(math.pi))), R * foot, 0.0, "inner_plastic", s, r, 0.0, rings=0, rough=0.0)
            loft(self.mb, F, o, [(R, zb, vb), (R, H, 0.985)], cell, m)
            if self.lod == 0:
                loft(self.mb, F, o, [(rb, zb, vb), (R, zb, vb + 0.01)], cell, m, flat=True)
            if self.lod == 0 or i == n - 1:
                loft(self.mb, F, o, [(R, H, 0.985), (R - wall, H, 0.95)], cell, m, flat=True)
            if i == n - 1:
                loft(self.mb, F, o, [(R - wall, H, 0.95), (R * foot, H * 0.12, 0.05)], inner, MATT)
                soil_round(self.mb, F, R * foot, H * 0.12, "inner_plastic", s, r, 0.0, rings=0, rough=0.0)

    # -------------------------------------------- boxes

    def planter(self, x, y, yaw=0.0, size=(0.65, 0.23, 0.185), kind="box_brown", soil="soil_c", z=0.0, plants=(), fill=0.84, mat=None, thin=0.42):
        """Long box with a rim. plants = [(name, x in the box, y, k, yaw), ...]"""
        r = self.rng("planter")
        a, b, H = size[0] / 2, size[1] / 2, size[2]
        F = Frame((x, y, z), yaw=yaw + r.normal(0, 0.012), lean=r.normal(0, 0.006))
        m = mat or SHINE
        t = 0.0035
        fz = H * fill
        if self.lod < 2:
            o = rounded(a - 0.012, b - 0.012, 0.018, 2)
            lo = 0.022
            loft(self.mb, F, o, [(-lo, -0.003, 0.0), (0, H * 0.86, 0.86)], kind, m)
            loft(self.mb, F, o, [(0.0095, H * 0.86, 0.86), (0.011, H, 0.985)], kind, m)
            if self.lod < 2:
                loft(self.mb, F, o, [(0.0, H * 0.86, 0.86), (0.0095, H * 0.86, 0.87)], kind, m, flat=True)
                loft(self.mb, F, o, [(0.011, H, 0.985), (0.011 - t - 0.004, H, 0.99)], kind, m, flat=True)
            loft(self.mb, F, o, [(0.011 - t - 0.004, H, 0.95), (-t - 0.001, fz - 0.008, 0.1)], "inner_plastic", MATT)
            soil_box(self.mb, F, a - 0.012 - t, b - 0.012 - t, fz, soil, *((9, 4) if self.lod == 0 else (3, 1)), r, mound=0.014)
        else:
            box(self.mb, F, (2 * a, 2 * b, H), {"front": kind, "side": part(kind, 0, b / a), "back": kind, "top": soil}, m)
        for name, px, py, k, yw in plants:
            self.plant(name, F.then(Frame((px, py, fz + 0.008), yaw=yw)), k, thin)
        return F.then(Frame((0, 0, fz)))

    def styro(self, x, y, yaw=0.0, size=(0.55, 0.36, 0.20), z=0.0, soil="soil_box", plants=(), fill=0.80, tilt=0.0, thin=0.42, holes=True):
        """Fish box: thick walls, gnawed rim, holes near the foot, algae low down."""
        r = self.rng("styro")
        a, b, H = size[0] / 2, size[1] / 2, size[2]
        w = 0.022
        F = Frame((x, y, z), yaw=yaw, lean=tilt + r.normal(0, 0.008), lean_to=yaw)
        fz = H * fill
        if self.lod < 2:
            o = rounded(a, b, 0.016, 2)
            self._boxes = getattr(self, "_boxes", 0) + 1
            o = _label(o, (self._boxes + sum(map(ord, str(self.seed)))) % 4)
            n = len(o(0)[0])
            if self.lod == 0:                                                           # more corners along the walls, so the rim can be broken
                o = _finer(o, 0.09)
                n = len(o(0)[0])
            j = r.uniform(-0.004, 0.001, n) - 0.016 * (r.random(n) < 0.10)
            j[-1] = j[0]
            top = H + (j if self.lod == 0 else 0)
            loft(self.mb, F, o, [(-0.010, -0.003, 0.0), (0, 0.55 * H, 0.55), (0, top, 0.99)], "styro", MATT)
            loft(self.mb, F, o, [(0, top, 0.9), (-w, top, 0.1)], "styro_edge", MATT, flat=True)
            loft(self.mb, F, o, [(-w, top, 0.99), (-w - 0.004, fz - 0.010, 0.80)], "styro", MATT)
            soil_box(self.mb, F, a - w, b - w, fz, soil, *((8, 5) if self.lod == 0 else (3, 2)), r, mound=0.020, rough=0.008)
            if self.lod == 0 and holes:
                for i in range(3):
                    hx = lerp(-0.6, 0.6, i / 2) * a + r.normal(0, 0.01)
                    _disc(self.mb, F, (hx, -b + 0.0095 - 0.009 * 0.028 / (0.55 * H) - 0.0012, 0.028), 0.0075, "dark")
        else:
            box(self.mb, F, (2 * a, 2 * b, H), {"front": "styro", "side": part("styro", 0, b / a), "back": "styro", "top": soil}, MATT)
        for name, px, py, k, yw in plants:
            self.plant(name, F.then(Frame((px, py, fz + 0.012), yaw=yw)), k, thin)
        return F.then(Frame((0, 0, fz)))

    def block(self, x, y, z=0.0, yaw=0.0, flat=True):
        """Hollow concrete block, lying on its long face: its three holes look to the front."""
        F = Frame((x, y, z), yaw=yaw)
        W, D, H = 0.39, 0.19, 0.12
        if self.lod == 0:
            r0 = part("block", 0, 1)
            a, b = W / 2, D / 2
            xs = [-a, -a + 0.034, -a + 0.124, -0.045, 0.045, a - 0.124, a - 0.034, a]
            z0, z1 = 0.030, H - 0.030
            box(self.mb, F, (W, D, H), {"side": part("block_side", 0, 0.5), "back": "block", "top": "block_side"}, MATT)

            def q(x0, x1, za, zb, y=-b, cell=None):
                P = [(x0, y, za), (x1, y, za), (x1, y, zb), (x0, y, zb)]
                rc = PCw("block") if cell is None else cell
                uv = [(lerp(rc[0], rc[2], (p[0] + a) / W), lerp(rc[1], rc[3], p[2] / H)) for p in P]
                self.mb.face([self.mb.v(F.p(p)) for p in P], uv, MATT, [tuple(F.d((0, -1, 0)))] * 4)
            q(-a, a, 0, z0); q(-a, a, z1, H)
            for i in (0, 2, 4, 6):
                q(xs[i], xs[i + 1], z0, z1)
            for i in (1, 3, 5):
                x0, x1 = xs[i], xs[i + 1]
                y1 = -b + 0.10
                for P in ([(x0, -b, z0), (x1, -b, z0), (x1, y1, z0), (x0, y1, z0)], [(x0, y1, z1), (x1, y1, z1), (x1, -b, z1), (x0, -b, z1)], [(x0, y1, z0), (x0, y1, z1), (x0, -b, z1), (x0, -b, z0)],
                          [(x1, -b, z0), (x1, -b, z1), (x1, y1, z1), (x1, y1, z0)]):
                    nn = unit(np.cross(np.subtract(P[1], P[0]), np.subtract(P[2], P[1])))
                    rc = part("block_side", 0.1, 0.9, 0.0, 0.35)
                    self.mb.face([self.mb.v(F.p(p)) for p in P], [(rc[0], rc[1]), (rc[2], rc[1]), (rc[2], rc[3]), (rc[0], rc[3])], MATT, [tuple(F.d(nn))] * 4)
                P = [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)]
                rc = PCw("dark")
                self.mb.face([self.mb.v(F.p(p)) for p in P], [(rc[0], rc[1]), (rc[2], rc[1]), (rc[2], rc[3]), (rc[0], rc[3])], MATT, [tuple(F.d((0, -1, 0)))] * 4)
        else:
            box(self.mb, F, (W, D, H), {"front": "block", "side": part("block_side", 0, 0.5), "back": "block", "top": "block_side"}, MATT)
        return z + H

    def plank(self, x, y, z, length=1.15, width=0.19, th=0.022, yaw=0.0, sag=0.004, tilt=0.0):
        F = Frame((x, y, z), yaw=yaw, lean=tilt, lean_to=yaw)
        n = 3 if self.lod == 0 else 1
        for i in range(n):
            x0, x1 = (lerp(-length / 2, length / 2, q / n) for q in (i, i + 1))
            f = Frame(((x0 + x1) / 2, 0, -sag * (1 - (2 * (i + 0.5) / n - 1) ** 2)))
            c = part("plank", i / n, (i + 1) / n)
            faces = {"front": part("plank", i / n, (i + 1) / n, 0.0, 0.14), "back": part("plank", i / n, (i + 1) / n, 0.86, 1.0), "top": c}
            if self.lod == 0:
                faces["bottom"] = c
            if i == 0:
                faces["left"] = "plank_end"
            if i == n - 1:
                faces["right"] = "plank_end"
            box(self.mb, F.then(f), (x1 - x0, width, th), faces, MATT)
        return z + th - sag

    def crate(self, x, y, z=0.0, yaw=0.0, size=(0.44, 0.36, 0.30), upside=True):
        F = Frame((x, y, z), yaw=yaw)
        a, b, H = size[0] / 2, size[1] / 2, size[2]
        if self.lod < 2:
            o = rounded(a, b, 0.022, 2)
            loft(self.mb, F, o, [(0, -0.003, 0.01), (-0.004, H - 0.012, 0.97)], "crate", SHINE)
            loft(self.mb, F, o, [(-0.004, H - 0.012, 0.97), (-0.018, H, 1.0)], "crate", SHINE)
            if self.lod == 0:                                                         # the rim of the open side stands out at the ground, a band round the middle
                for z0, z1, q in ((0.0, 0.016, 0.0055), (0.128, 0.140, 0.0045)):
                    loft(self.mb, F, o, [(q, z0 - 0.002, 0.90), (q, z1, 0.94)], "crate", SHINE, flat=True)
                    loft(self.mb, F, o, [(q, z1, 0.94), (-0.004, z1 + 0.004, 0.97)], "crate", SHINE, flat=True)
            i = o(-0.018)
            r = PCw("crate")
            pts = i[0][:-1]
            keep = [k for k in range(len(pts)) if np.linalg.norm(pts[k] - pts[k - 1]) > 1e-6]
            self.mb.face([self.mb.v(F.p((*pts[k], H))) for k in keep], [(lerp(r[0], r[2], 0.1 + 0.8 * (pts[k][0] + a) / (2 * a)), lerp(r[1], r[3], 0.86 + 0.1 * (pts[k][1] + b) / (2 * b))) for k in keep], SHINE, [tuple(F.d((0, 0, 1)))] * len(keep))
        else:
            box(self.mb, F, size, {"front": "crate", "side": "crate", "back": "crate", "top": part("crate", 0.1, 0.9, 0.86, 0.96)}, SHINE)
        return z + H

    def bucket(self, x, y, z=0.0, soil="soil_c", plant=None, k=1.0, fill=0.80, d=0.29, h=0.27, handle=True, cell="bucket", thin=0.42):
        r = self.rng("bucket")
        F = Frame((x, y, z), yaw=r.uniform(-0.5, 0.5), lean=r.normal(0, 0.012))
        R = d / 2
        s = (20, 10, 6)[self.lod]
        o = circle(s, 2, u0=0.3)
        loft(self.mb, F, o, [(R * 0.82, -0.003, 0.0), (R - 0.004, h - 0.012, 0.95)], cell, SHINE)
        if self.lod < 2:
            loft(self.mb, F, o, [(R - 0.004, h - 0.012, 0.95), (R + 0.002, h - 0.006, 0.965), (R - 0.001, h, 0.985), (R - 0.006, h - 0.006, 0.965)][:: 1 if self.lod == 0 else 3], cell, SHINE)
            loft(self.mb, F, o, [(R - 0.006, h - 0.006, 0.95), (R * 0.95 - 0.008, h * fill - 0.006, 0.2)], "inner_plastic", MATT)
        S = F.then(Frame((0, 0, h * fill)))
        if soil:
            soil_round(self.mb, F, R * 0.95 - 0.007 if self.lod < 2 else R - 0.004, h * (fill if self.lod < 2 else 0.95), soil, (11, 6, 6)[self.lod], r, 0.012 if soil != "water" else 0.0, rings=2 if self.lod == 0 and soil != "water" else 0, rough=0.005 if soil != "water" else 0.0,
                       mat=SHINE if soil == "water" else None)
        if handle and self.lod == 0:                                                       # the wire handle has fallen to one side
            t = np.linspace(0, math.pi, 9)
            pts = np.stack([(R + 0.004) * np.cos(t), -(R + 0.014) * np.sin(t) * 0.98 - 0.004, h - 0.022 - 0.020 * np.sin(t)], 1)
            pole(self.mb, F, pts, 0.0021, "wire", MATT, 3, cap=False)
        if plant:
            self.plant(plant, S.then(Frame((0, 0, 0.008))), k, thin)
        return S

    def tin(self, x, y, z=0.0, yaw=0.0, soil="soil_c", plant=None, k=1.0, thin=0.42, h=0.30):
        """18-litre tin with the lid cut out."""
        r = self.rng("tin")
        F = Frame((x, y, z), yaw=yaw, lean=r.normal(0, 0.01))
        a = 0.119
        if self.lod < 2:
            o = rounded(a, a, 0.012, 2)
            loft(self.mb, F, o, [(0, -0.003, 0.0), (0.0015, h * 0.5, 0.5), (0, h, 0.99)], "tin", SHINE)
            loft(self.mb, F, o, [(0, h, 0.97), (-0.003, h, 0.95), (-0.004, h * 0.84, 0.7)], "tin", MATT)
            soil_box(self.mb, F, a - 0.003, a - 0.003, h * 0.86, soil, *((5, 5) if self.lod == 0 else (2, 2)), r, mound=0.012)
        else:
            box(self.mb, F, (2 * a, 2 * a, h), {"front": "tin", "side": "tin", "back": "tin", "top": soil}, SHINE)
        S = F.then(Frame((0, 0, h * 0.86 + 0.012)))
        if plant:
            self.plant(plant, S, k, thin)
        return S

    # -------------------------------------------- small things

    def stake(self, F, x, y, z0, z1, r=0.0045, cell="pole_green", lean=0.0, to=0.0, sides=5, mat=None):
        if self.lod == 2 and r < 0.007:
            return None
        p0 = np.array([x, y, z0])
        p1 = p0 + np.array([math.cos(to) * math.sin(lean), math.sin(to) * math.sin(lean), math.cos(lean)]) * (z1 - z0)
        pole(self.mb, F, [p0, (p0 + p1) / 2 + np.array([0.0015, 0.001, 0]), p1] if self.lod == 0 else [p0, p1], r, cell, mat or (SHINE if cell == "pole_green" else MATT), sides if self.lod == 0 else 3, v=(0.0, min(1.0, (z1 - z0) / 1.2)))
        return p1

    def tie(self, F, p, r=0.010, cell="jute", ends=True):
        """A turn of string round stem and stake, two loose ends."""
        if self.lod:
            return
        ring(self.mb, F.then(Frame(p, lean=0.25)), r, 0, 0.0016, cell, MATT, 6, 3)
        if ends:
            pole(self.mb, F, [np.asarray(p) + [r, 0, 0], np.asarray(p) + [r + 0.012, -0.006, -0.012], np.asarray(p) + [r + 0.016, -0.010, -0.034]], 0.0013, cell, MATT, 3, cap=False)

    def bow(self, F, p, r=0.03, turn=0.0, cell="tape_blue"):
        """Blue plastic ribbon tied round vine and stake, two loops and two frayed ends: the knot of every vegetable garden."""
        if self.lod:
            return
        f = F.then(Frame(p, yaw=turn))
        rc = PCw(cell)
        ring(self.mb, f, 0.013, 0, 0.0026, cell, MATT, 6, 3)
        for s, q in ((1, [(0.0, 0.006), (0.55, 0.016), (1.05, 0.004), (0.9, -0.012)]), (-1, [(0.0, 0.006), (0.60, 0.010), (1.0, -0.008), (0.8, -0.022)]), (1, [(0.0, 0.0), (0.45, -0.030), (0.62, -0.075)]), (-1, [(0.0, 0.0), (0.30, -0.036), (0.72, -0.066)])):
            L = [np.array([s * x * r, -0.013 - 0.006 * i, z]) for i, (x, z) in enumerate(q)]
            for i in range(len(L) - 1):
                w = np.array([0.0, 0.0075, 0.0075]) * (0.45 if i == 0 else 1.0)
                w1 = np.array([0.0, 0.0085, 0.0065])
                P = [L[i] - w, L[i + 1] - w1, L[i + 1] + w1, L[i] + w]
                nn = unit(np.cross(P[1] - P[0], P[2] - P[0]))
                uv = [(rc[0], lerp(rc[1], rc[3], i / 3)), (rc[0], lerp(rc[1], rc[3], (i + 1) / 3)), (rc[2], lerp(rc[1], rc[3], (i + 1) / 3)), (rc[2], lerp(rc[1], rc[3], i / 3))]
                self.mb.face([self.mb.v(f.p(v)) for v in P], uv, MATT, [tuple(f.d(nn))] * 4)
                self.mb.face([self.mb.v(f.p(v)) for v in P[::-1]], uv[::-1], MATT, [tuple(f.d(-nn))] * 4)

    def andon(self, S, R=0.135, h=0.80, rings=(0.28, 0.52, 0.76), poles=4):
        """Support for a morning glory: green poles, three rings."""
        for i in range(poles):
            a = 0.5 + i * 6.283 / poles
            self.stake(S, R * 0.93 * math.cos(a), R * 0.93 * math.sin(a), -0.10, h, 0.0042, lean=0.012, to=a)
        if self.lod < 2:
            for z in rings:
                ring(self.mb, S, R + 0.004, z, 0.0021, "pole_green", SHINE, 16 if self.lod == 0 else 8, 3)

    def label(self, F, x, y, yaw=0.0, h=0.07):
        """Plant label: white, faded, one brown scrawl nobody can read."""
        if self.lod:
            return
        f = F.then(Frame((x, y, -0.02), yaw=yaw, lean=0.12, lean_to=yaw))
        r = PCw("label")
        for s in (1, -1):
            P = [(-0.010 * s, 0, 0), (0.010 * s, 0, 0), (0.010 * s, 0, h), (-0.010 * s, 0, h)]
            P = [(p[0], -0.0006 * s, p[2]) for p in P]
            self.mb.face([self.mb.v(f.p(p)) for p in P], [(r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])], MATT, [tuple(f.d((0, -s, 0)))] * 4)

    def can(self, x, y, z=0.0, yaw=0.0, cell="can_green"):
        """Watering can, 8 litres, the plastic one every house has: oval body, long spout with a rose, two handles."""
        r = self.rng("can")
        F = Frame((x, y, z), yaw=yaw, s=0.92)
        s = (18, 9, 6)[self.lod]
        a = 2 * math.pi * np.arange(s + 1) / s
        d = np.stack([np.cos(a), np.sin(a)], 1)
        u = np.abs((np.arange(s + 1) / s * 2 + 0.2) % 2 - 1)

        def o(off):
            return d * [off * 1.18, off * 0.82], d, u
        H = 0.225
        loft(self.mb, F, o, [(0.105, -0.002, 0.0), (0.112, 0.03, 0.12), (0.110, H - 0.05, 0.72), (0.098, H - 0.012, 0.9)], cell, SHINE)
        n = (0, 0, 1)
        if self.lod < 2:
            loft(self.mb, F, o, [(0.098, H - 0.012, 0.9), (0.082, H, 0.95), (0.070, H - 0.004, 0.97), (0.066, H - 0.05, 0.7)], cell, SHINE)
            soil_round(self.mb, F.then(Frame((0, 0, 0))), 0.068, H - 0.05, "water", s, r, 0.0, rings=0, rough=0.0, mat=SHINE)
            sp = np.array([(0.110, 0, 0.055), (0.165, 0, 0.115), (0.235, 0, 0.205), (0.300, 0, 0.262)])
            pole(self.mb, F, sp, 0.021, cell, SHINE, 8 if self.lod == 0 else 5, r1=0.0125, v=(0, 0.9))
            k = unit(sp[-1] - sp[-2] + [0.01, 0, 0.03])
            c = sp[-1]
            f = F.then(Frame(c, R=_to(k)))
            rs = (12, 6)[self.lod]
            loft(self.mb, f, circle(rs, 2), [(0.0125, -0.004, 0.2), (0.034, 0.030, 0.9)], cell, SHINE)
            soil_round(self.mb, f, 0.034, 0.030, "inner_plastic", rs, r, 0.004, rings=0, rough=0.0, mat=SHINE)
            if self.lod == 0:
                t = np.linspace(0, 1, 8)
                pole(self.mb, F, np.stack([-0.118 - 0.060 * np.sin(t * math.pi) ** 0.8, 0 * t, lerp(0.050, 0.200, t)], 1), 0.0085, cell, SHINE, 5, cap=False)
                pole(self.mb, F, np.stack([lerp(-0.088, 0.088, t), 0 * t, 0.205 + 0.062 * np.sin(t * math.pi) ** 0.6], 1), 0.0085, cell, SHINE, 5, cap=False)
        return F

    def hose(self, x, y, z=0.0, R=0.17, turns=2.6, end=None):
        """A few turns of hose thrown down."""
        r = self.rng("hose")
        n = {0: int(turns * 14), 1: int(turns * 8), 2: 8}[self.lod]
        t = np.linspace(0, 1, n + 1)
        a = t * 6.283 * (turns if self.lod < 2 else 1) + r.uniform(0, 6)
        rad = R * (1 + 0.10 * np.sin(a * 1.31 + 1) + 0.06 * np.sin(a * 0.37)) - 0.030 * t
        zz = 0.009 + 0.019 * np.clip(t * turns - 0.9, 0, 1.4) + 0.004 * np.sin(a * 2.3)
        pts = np.stack([rad * np.cos(a) + 0.020 * np.sin(a * 0.6), rad * np.sin(a) * 0.92, zz], 1)
        if self.lod < 2:
            d = unit(pts[0] - pts[1])
            tail = curve(pts[0], d, 0.42 if end is None else end, 5, to=polar(r.uniform(2.8, 3.6)), pull=0.8)[::-1]
            tail[:, 2] = 0.009
            pts = np.concatenate([tail[:-1], pts])
        pole(self.mb, Frame((x, y, z)), pts, 0.0092, "hose", SHINE, (5, 4, 3)[self.lod], v=(0, 1))

    def trowel(self, x, y, z, yaw=0.0, S=None):
        if self.lod:
            return
        F = Frame((x, y, z), yaw=yaw)
        F = S.then(F) if S else F
        pole(self.mb, F, [(0, 0, 0), (0.055, 0, 0.004), (0.105, 0, 0.002)], 0.0115, "trowel_red", SHINE, 6, r1=0.0095)
        pole(self.mb, F, [(0.105, 0, 0.002), (0.145, 0, 0.010)], 0.0045, "steel", SHINE, 4)
        rect = PCw("steel")
        P = [[(0.145, -0.018, 0.010), (0.145, 0, 0.004), (0.145, 0.018, 0.010)], [(0.215, -0.030, 0.012), (0.215, 0, 0.004), (0.215, 0.030, 0.012)], [(0.262, -0.014, 0.006), (0.262, 0, 0.002), (0.262, 0.014, 0.006)]]
        for i in range(2):
            for j in range(2):
                q = [P[i][j], P[i + 1][j], P[i + 1][j + 1], P[i][j + 1]]
                nn = unit(np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0])))
                self.mb.face([self.mb.v(F.p(p)) for p in q], [(lerp(rect[0], rect[2], 0.1 + 0.4 * (b + (1 if k in (2, 3) else 0))), lerp(rect[1], rect[3], 0.1 + 0.4 * (a + (1 if k in (1, 2) else 0)))) for k, (a, b) in enumerate([(i, j)] * 4)], SHINE, [tuple(F.d(nn))] * 4)

    def litter(self, box_, n, z=0.0, seed=0):
        """Dry leaves that lie behind and between: box_ = (x0, y0, x1, y1)."""
        if self.lod:
            return
        r = rng_of("litter", self.seed, seed)
        P = Plant(("litter", self.seed, seed), 0.0)
        for i in range(n):
            x, y = r.uniform(box_[0], box_[2]), r.uniform(box_[1], box_[3])
            a = r.uniform(0, 6.283)
            c = ["litter0", "litter1", "litter1", "mameY", "pelaY"][int(r.integers(5))]
            nn = unit(UP + r.normal(0, 0.28, 3))
            P.leaf(c, (x, y, z + 0.006 + 0.004 * r.random()), polar(a, r.normal(0, 0.10)), nn, r.uniform(0.7, 1.1), fold=r.uniform(0.2, 0.7), droop=r.uniform(-0.6, 0.6), curl=r.uniform(-0.6, 0.9), nv=2, dry=0.3, sway=0.0)
        P.write(self.mb, Frame(), 0)

    def moss_foot(self, x, y, R, z=0.0, n=3, a0=-1.6, spread=1.4, k=1.0):
        """Sorrel and grass that grow at the foot of a pot that has not been moved for years."""
        if self.lod:
            return
        r = self.rng("foot")
        P = Plant(("foot", self.seed, self.n), 0.4)
        for i in range(n):
            a = a0 + r.normal(0, spread)
            c = np.array([x + math.cos(a) * (R + 0.012), y + math.sin(a) * (R + 0.012), z])
            if r.random() < 0.6:
                P.leaf("sorrel", c + UP * 0.010, polar(r.uniform(0, 6.28)), unit(UP + polar(a) * 0.15), r.uniform(0.45, 0.8) * k, 0, 0, dome=0.010, nv=2, sway=0.0)
            for j in range(4):
                b = r.uniform(0, 6.28)
                pts = curve(c + polar(b) * 0.012, polar(b, r.uniform(0.7, 1.4)), r.uniform(0.05, 0.12) * k, 3, to=(0, 0, -1), pull=r.uniform(0.6, 1.4))
                P.ribbon("blade", pts, 0.0060, taper=(0.8, 1.0, 0.7, 0.0), box=str(r.integers(4)), sway=0.5)
        P.write(self.mb, Frame(), 0)


def PCw(name):
    from pots_mesh import ware
    return ware(name)


def _rx(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def _to(d):
    """Rotation that turns z to d."""
    d = unit(d)
    x = unit(np.cross([0, 1, 0], d)) if abs(d[1]) < 0.95 else np.array([1.0, 0, 0])
    return np.stack([x, np.cross(d, x), d], 1)


def _label(o, w):
    """Every fish box shows another part of the picture: its label in the middle, mirrored, at the other end, or only the bare foam and the tape."""
    u0, u1 = ((0.0, 1.0), (0.36, 0.0), (0.62, 0.0), (1.0, 0.30))[w]

    def f(off):
        p, n, u = o(off)
        return p, n, u0 + (u1 - u0) * u
    return f


def _finer(o, step):
    """More points on the straight parts of an outline."""
    p, n, u = o(0)
    cut = []
    for i in range(len(p) - 1):
        m = max(1, int(round(np.linalg.norm(p[i + 1] - p[i]) / step)))
        cut += [(i, k / m) for k in range(m)]
    cut.append((len(p) - 2, 1.0))

    def f(off):
        P, N, U = o(off)
        g = lambda A2: np.array([A2[i] * (1 - t) + A2[i + 1] * t for i, t in cut])
        return g(P), g(N), g(U)
    return f


def _disc(mb, F, c, r, cell, sides=8):
    a = -2 * math.pi * np.arange(sides) / sides
    rc = PCw(cell)
    m = ((rc[0] + rc[2]) / 2, (rc[1] + rc[3]) / 2)
    P = [(c[0] + r * math.cos(-q), c[1], c[2] + r * math.sin(-q)) for q in a]
    mb.face([mb.v(F.p(p)) for p in P], [m] * sides, MATT, [tuple(F.d((0, -1, 0)))] * sides)
