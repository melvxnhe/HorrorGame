"""shell_kit.py - the toolbox of the two station shells (shell_iwatsuki.py, shell_higashi.py): a mesh batch in station coordinates, walls with openings, windows, roofs,
panels on slopes, the table of materials, the FBX export, and the checks.

CONTRACT (what the C# side of Assets/Game/Editor/Rail counts on)
    axes        station space of RailLayout.cs: metres, x east along the line, y up, z north, origin on the rail top in the middle of the platforms. The batch works in these
                axes; the FBX is written as Blender (x, z, y), so that the town's wrapper (IwWorldConfig.AxisWrapperEuler) brings it back
    objects     one object per mesh batch of StationBuilder.*.cs, with the batch's name ("DeckShell", "Canopy_P1" ...). StationBuilder.Shell.cs reads the triangles into that
                batch and throws away the walls that the C# code would have built (Cfg.BlenderShell = false brings those back)
    materials   the names are the keys of the station's material table. New ones start with "Shell" and stand in shell_materials.json, written from MATS below and read by both
    not here    colliders, steps, ramps, handrails, gates, machines, furniture, boards, signs, tubes, lamps, spawns, triggers, probes: the C# code keeps them where they are
    heights     rail 0 | plaza 0 | ground -0.20 | platform 1.10 | canopy underside 4.60 | slab 6.60 | upper floor 7.50 | ceiling 10.70 | eaves 11.30
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
ART = "Assets/Iwatsuki/Station/Art"
FBX_DIR = "Assets/Iwatsuki/Station/Shell"
PLAZA, GROUND, PTOP, CANOPY, SLAB, DECK, CEIL, TOP = 0.0, -0.20, 1.10, 4.60, 6.60, 7.50, 10.70, 11.30        # RailLayout.cs, StationBuilder.Cfg
WALL_T = 0.25
UP = np.array([0.0, 1.0, 0.0])

# ------------------------------------------------------------------------------------------------ plain paints: rows of one picture (T_ShellTrim), one material for all of them
# name: (sRGB, roughness of the look: streak strength, rust 0..1). The picture is 4 m long and repeats along the part; across a part the row runs from its lower / left edge to the other.
TRIMS = {
    "white": ((0xdc, 0xdc, 0xdc), 0.5, 0.0), "soffit": ((0xd6, 0xd6, 0xd2), 0.3, 0.0), "cream": ((0xd9, 0xd3, 0xc4), 0.6, 0.05), "creamrust": ((0xd2, 0xca, 0xb8), 1.0, 0.75),
    "black": ((0x20, 0x21, 0x21), 0.2, 0.0), "gutter": ((0x34, 0x34, 0x31), 0.5, 0.0), "roofdark": ((0x3a, 0x39, 0x38), 0.5, 0.0), "steel": ((0x9b, 0x9d, 0x9f), 0.5, 0.0),
    "blue": ((0x1c, 0x37, 0x6e), 0.9, 0.0), "green": ((0x5d, 0x7e, 0x24), 0.6, 0.0), "lightblue": ((0x66, 0x99, 0xa5), 0.6, 0.1), "footblue": ((0x5c, 0x87, 0xb0), 1.2, 0.2),
    "gold": ((0xbc, 0x95, 0x42), 0.5, 0.0), "cap": ((0x9a, 0x9c, 0x9b), 0.5, 0.0), "dado": ((0x5d, 0x5f, 0x63), 0.4, 0.0), "concrete": ((0x9a, 0x98, 0x92), 1.0, 0.0),
    "zinc": ((0x8b, 0x8f, 0x90), 0.9, 0.25), "joint": ((0x2c, 0x2d, 0x2f), 0.1, 0.0), "red": ((0x9e, 0x24, 0x20), 0.3, 0.0), "letterblue": ((0x1f, 0x4f, 0x92), 0.3, 0.0),
    "pipe": ((0xd2, 0xd2, 0xce), 0.9, 0.0), "wood": ((0x77, 0x5a, 0x3c), 0.8, 0.0), "rubber": ((0x17, 0x17, 0x18), 0.2, 0.0), "ivory": ((0xe6, 0xe2, 0xd6), 0.4, 0.0),
}
ROWS = list(TRIMS)
TRIM_LEN = 4.0


def art(name):
    return ART + "/" + name + ".png"


# the shell's materials: `tile` = metres per repeat of the picture (UVs of the mesh are metres), `floor` = height at which v is 0 (already in the UVs)
MATS = {
    "ShellTrim": dict(tex="T_ShellTrim_Color", smooth=0.36, metal=0.0, tile=1.0, note="upper half: all plain paints; lower half: painted steel of the platform roofs, clean and rusty (mat \"ShellDeck\"); UVs of its own"),
    "ShellUp": dict(tex="T_ShellUp_Color", normal="T_ShellUp_Normal", bump=0.6, smooth=0.42, tile=3.6, color=(0.97, 0.97, 0.97), note="Iwatsuki outside: upright white metal panels"),
    "ShellLevel": dict(tex="T_ShellLevel_Color", normal="T_ShellLevel_Normal", bump=0.6, smooth=0.36, tile=3.6, color=(1.0, 0.99, 0.95), note="Higashi outside and hall: level panels 1.8 x 0.6"),
    "ShellBase": dict(tex="T_HallFloor_Color", normal="T_HallFloor_Normal", bump=0.5, smooth=0.28, tile=2.4, color=(0.36, 0.345, 0.325), note="dark tile base, 0.3 x 0.6"),
    "ShellBaseBlack": dict(tex="T_HallFloor_Color", normal="T_HallFloor_Normal", bump=0.5, smooth=0.32, tile=2.4, color=(0.155, 0.165, 0.16), note="Higashi: black tile base"),
    "ShellRoof": dict(tex="T_ShellRoof_Color", normal="T_ShellRoof_Normal", bump=1.0, smooth=0.33, metal=0.1, tile=2.0, note="metal roof in tile form"),
    "ShellHall": dict(tex="T_ShellHall_Color", normal="T_ShellHall_Normal", bump=0.7, smooth=0.75, alpha_smooth=True, tile=3.6, floor=DECK, note="Iwatsuki hall: cream panels over a dark dado"),
    "ShellStrip": dict(tex="T_ShellStrip_Color", normal="T_ShellStrip_Normal", bump=0.8, smooth=0.35, metal=0.15, tile=1.2, note="Iwatsuki hall: dark aluminium strip ceiling"),
    "ShellBlock": dict(tex="T_ShellBlock_Color", normal="T_ShellBlock_Normal", bump=1.0, smooth=0.86, tile=1.0, note="glass blocks 0.2 m"),
    "ShellFloorA": dict(tex="T_HallFloor_Color", normal="T_HallFloor_Normal", gloss="T_HallFloor_Gloss", bump=0.6, smooth=1.0, tile=2.4, color=(0.72, 0.72, 0.725), note="light grey hall floor"),
    "ShellFloorB": dict(tex="T_HallFloor_Color", normal="T_HallFloor_Normal", gloss="T_HallFloor_Gloss", bump=0.6, smooth=1.0, tile=2.4, color=(0.47, 0.485, 0.53), note="charcoal strip of the hall floor"),
    "ShellFloorC": dict(tex="T_HallFloor_Color", normal="T_HallFloor_Normal", gloss="T_HallFloor_Gloss", bump=0.6, smooth=1.0, tile=2.4, color=(0.72, 0.635, 0.555), note="Higashi: beige-brown floor"),
    "ShellLit": dict(tex="T_ShellLit_Color", glow="T_ShellLit_Emission", smooth=0.5, tile=1.0, emission=(1.0, 1.0, 1.0), note="downlights, rooms behind windows, lit letters; UVs of its own"),
}
LIT = {"down": (0, 0, 128, 128), "downoff": (128, 0, 128, 128), "letters": (256, 0, 64, 64), "lettersblue": (320, 0, 64, 64), "leaf": (384, 0, 320, 100), "leafin": (704, 0, 320, 100),
       "hall": (0, 128, 1024, 256), "office": (0, 384, 512, 256), "stairroom": (512, 384, 512, 256), "shopA": (0, 640, 512, 256), "shopB": (512, 640, 512, 256),
       "glass": (36, 908, 54, 96), "slide": (0, 896, 192, 128), "slidelit": (192, 896, 192, 128), "tall": (384, 896, 256, 128), "talllit": (640, 896, 256, 128)}        # px in T_ShellLit, from the top; leaves and tall windows lie on their side
LIT_SIZE = 1024


def lit_uv(key, pad=1.5):
    x, y, w, h = LIT[key]; s = LIT_SIZE; return (x + pad) / s, 1 - (y + h - pad) / s, (x + w - pad) / s, 1 - (y + pad) / s


def write_materials():
    p = os.path.join(REPO, FBX_DIR, "shell_materials.json"); out = {}      # read by StationBuilder.Shell.cs, like art.json
    os.makedirs(os.path.dirname(p), exist_ok=True)
    for k, m in MATS.items():
        out[k] = dict(m); out[k]["color"] = list(m.get("color", (1.0, 1.0, 1.0)))
        if "emission" in m:
            out[k]["emission"] = list(m["emission"])
    with open(p, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1); f.write("\n")
    return p


# ------------------------------------------------------------------------------------------------ the batch
def V(*a):
    return np.array(a, np.float64)


def unit(a):
    a = np.asarray(a, np.float64); return a / max(np.linalg.norm(a), 1e-12)


class Batch:
    """Triangles of one renderer. A material "t.white" is a row of T_ShellTrim, everything else a key of the material table with UVs in metres."""

    def __init__(self, name):
        self.name = name; self.p, self.n, self.t, self.m = [], [], [], []

    def __len__(self):
        return len(self.m)

    def face(self, P, want, mat, uv=None, smooth=None):
        """Convex polygon (3 or 4 corners, more as a fan) that looks towards `want`. smooth: a normal per corner."""
        P = [np.asarray(q, np.float64) for q in P]; c = np.zeros(3)
        for i in range(1, len(P) - 1):
            c += np.cross(P[i] - P[0], P[i + 1] - P[0])
        l = np.linalg.norm(c)
        if l < 1e-7:
            return
        if c @ np.asarray(want, np.float64) < 0:
            P = P[::-1]; uv = uv[::-1] if uv is not None else None; smooth = smooth[::-1] if smooth is not None else None; c = -c
        n = c / l; uv = self.project(P, n, mat) if uv is None else uv; own = mat.startswith("t.") or mat == "ShellDeck"; name = "ShellTrim" if own else mat
        if own:                                                      # one picture, one draw call: paints above, painted steel below
            uv = [(q[0], q[1] * 0.5 + (0.0 if mat == "ShellDeck" else 0.5)) for q in uv]
        for i in range(1, len(P) - 1):
            a, b = P[i] - P[0], P[i + 1] - P[0]
            if np.linalg.norm(np.cross(a, b)) < 1e-9:
                continue
            for k in (0, i, i + 1):
                self.p.append(P[k]); self.n.append(n if smooth is None else smooth[k]); self.t.append(uv[k])
            self.m.append(name)

    def give(self, to, mat):
        """Hands the triangles of one material to another batch that has the material anyway: one draw call less."""
        m = np.array(self.m, dtype=object) == mat; c = np.repeat(m, 3)
        for a, b in ((self.p, to.p), (self.n, to.n), (self.t, to.t)):
            b.extend(q for q, k in zip(a, c) if k); a[:] = [q for q, k in zip(a, c) if not k]
        to.m.extend(q for q, k in zip(self.m, m) if k); self.m[:] = [q for q, k in zip(self.m, m) if not k]

    def project(self, P, n, mat):
        """UVs in metres: u to the right of whoever stands before the face, v up; on level faces x and z. Trims: along the longest side, across the row."""
        A = np.array(P)
        if mat.startswith("t."):
            e = [A[(i + 1) % len(A)] - A[i] for i in range(len(A))]; k = int(np.argmax([np.linalg.norm(q) for q in e])); d = unit(e[k]); x = np.cross(n, d); x = -x if x[1] < -1e-6 or (abs(x[1]) <= 1e-6 and x[0] + 0.7 * x[2] < 0) else x
            s, w = A @ d, A @ x; r = ROWS.index(mat[2:]); q = (w - w.min()) / max(w.max() - w.min(), 1e-9); v = 1 - (r + 1 - 0.14 - q * 0.72) / len(ROWS); return [(a / TRIM_LEN, b) for a, b in zip(s, v)]
        if abs(n[1]) > 0.7:
            return [(q[0], q[2]) for q in A]
        u = unit(np.cross(n, UP)); f = MATS.get(mat, {}).get("floor", 0.0); return [(q @ u, q[1] - f) for q in A]

    def quad(self, a, b, c, d, want, mat, uv=None, smooth=None):
        self.face([a, b, c, d], want, mat, uv, smooth)

    def box(self, lo, hi, mat, faces="xXyYzZ"):
        """Box from corner to corner; faces: lower case = towards the smaller side."""
        lo, hi = np.minimum(lo, hi), np.maximum(lo, hi)
        if (hi - lo).min() < 1e-5:
            return
        for ch in faces:
            a = "xyz".index(ch.lower()); s = hi[a] if ch.isupper() else lo[a]; b, c = [i for i in range(3) if i != a]; q = []
            for u, w in ((lo[b], lo[c]), (lo[b], hi[c]), (hi[b], hi[c]), (hi[b], lo[c])):
                r = np.zeros(3); r[a], r[b], r[c] = s, u, w; q.append(r)
            n = np.zeros(3); n[a] = 1 if ch.isupper() else -1; self.quad(*q, n, mat)

    def beam(self, a, b, w, h, mat, up=UP, faces="lrtb", ends=""):
        """Box from a to b with a cross-section w wide and h high, a and b in the middle of it. faces: left right top bottom; ends: a b."""
        a, b = np.asarray(a, float), np.asarray(b, float); d = unit(b - a); s = unit(np.cross(d, up)); u = np.cross(s, d); S, U = s * w / 2, u * h / 2
        for f in faces:
            m, o = {"l": (-S, U), "r": (S, U), "t": (U, S), "b": (-U, S)}[f]; self.quad(a + m - o, a + m + o, b + m + o, b + m - o, m, mat)
        for e in ends:
            q, n = (a, -d) if e == "a" else (b, d); self.quad(q - S - U, q - S + U, q + S + U, q + S - U, n, mat)

    def tube(self, pts, r, mat, sides=6, smooth=True, caps=False):
        """Round pipe along a polyline."""
        pts = [np.asarray(q, float) for q in pts]; rings = []
        for i, q in enumerate(pts):
            d = unit((unit(pts[i] - pts[i - 1]) if i else 0) + (unit(pts[i + 1] - pts[i]) if i + 1 < len(pts) else 0)); ref = UP if abs(d[1]) < 0.9 else V(0, 0, 1); s = unit(np.cross(d, ref)); u = np.cross(s, d)
            k = 1.0 if i in (0, len(pts) - 1) else 1 / max(0.5, abs(d @ unit(pts[i] - pts[i - 1]))); rings.append([(q + (s * math.cos(a) + u * math.sin(a)) * r * k, s * math.cos(a) + u * math.sin(a)) for a in np.arange(sides) * 2 * math.pi / sides])
        for A, B in zip(rings, rings[1:]):
            for i in range(sides):
                j = (i + 1) % sides; q = [A[i], A[j], B[j], B[i]]; self.quad(*[x[0] for x in q], q[0][1] + q[1][1], mat, smooth=[x[1] for x in q] if smooth else None)
        if caps:
            self.face([x[0] for x in rings[0]], pts[0] - pts[1], mat); self.face([x[0] for x in rings[-1]], pts[-1] - pts[-2], mat)

    def disc(self, c, r, n, uvrect, mat="ShellLit", sides=4):
        """Round lamp drawn on a square plate whose corners have the colour of the ceiling (sides=4), or a real polygon."""
        n = unit(n); s = unit(np.cross(n, V(0.0, 0.0, 1.0))); u = np.cross(s, n); a = (np.arange(sides) + 0.5) * 2 * math.pi / sides; k = 1 / math.cos(math.pi / sides); u0, v0, u1, v1 = uvrect
        self.face([np.asarray(c) + (s * math.cos(q) + u * math.sin(q)) * r * k for q in a], n, mat, uv=[((u0 + u1) / 2 + math.cos(q) * k * (u1 - u0) / 2, (v0 + v1) / 2 + math.sin(q) * k * (v1 - v0) / 2) for q in a])

    def add(self, other):
        self.p += other.p; self.n += other.n; self.t += other.t; self.m += other.m

    # -------- out
    def arrays(self):
        return np.array(self.p, np.float32).reshape(-1, 3), np.array(self.n, np.float32).reshape(-1, 3), np.array(self.t, np.float32).reshape(-1, 2), self.m


# ------------------------------------------------------------------------------------------------ a wall and what sits in it
class Face:
    """Plane of a wall: origin O (u = 0, v = 0, the wall's surface), outward normal N; u runs to the right of whoever looks at it, v up, d outwards."""

    def __init__(self, O, N):
        self.O = np.asarray(O, float); self.N = unit(N); self.U = np.cross(self.N, UP)

    def at(self, u, v, d=0.0):
        return self.O + self.U * u + UP * v + self.N * d


def wall(b, F, u0, u1, v0, top, holes, mat, d=0.0):
    """Wall from v0 up to `top` (number, or [(u, v), ...] a line of straight pieces) with rectangular holes [(u0, u1, v0, v1)]. As few faces as columns of holes need."""
    line = [(u0, top), (u1, top)] if np.isscalar(top) else sorted(top); ts = lambda u: float(np.interp(u, [q[0] for q in line], [q[1] for q in line]))
    cuts = sorted({u0, u1} | {round(q[0], 5) for q in line if u0 < q[0] < u1} | {round(min(max(h[i], u0), u1), 5) for h in holes for i in (0, 1)}); lo = []
    spans = []
    for a, c in zip(cuts, cuts[1:]):
        if c - a < 1e-5:
            continue
        m = (a + c) / 2; col = sorted((max(h[2], v0), h[3]) for h in holes if h[0] < m < h[1]); y = v0; s = []
        for p, q in col:
            if p > y + 1e-5:
                s.append((y, p))
            y = max(y, q)
        s.append((y, None)); spans.append([a, c, s])
    merged = []                                                      # neighbouring columns with the same pieces become one (only under a level top)
    flat = np.isscalar(top)
    for a, c, s in spans:
        if merged and flat and merged[-1][2] == s and abs(merged[-1][1] - a) < 1e-6:
            merged[-1][1] = c
        else:
            merged.append([a, c, s])
    for a, c, s in merged:
        for y0, y1 in s:
            ya, yc = (ts(a), ts(c)) if y1 is None else (y1, y1)
            if max(ya, yc) > y0 + 1e-5:
                P = [F.at(a, y0, d), F.at(a, max(ya, y0), d), F.at(c, max(yc, y0), d), F.at(c, y0, d)]
                if ya <= y0 + 1e-6:
                    P = [P[0], P[2], P[3]]
                elif yc <= y0 + 1e-6:
                    P = P[:3]
                b.face(P, F.N, mat)


def reveal(b, F, h, d0, d1, mat, sides="lrtb"):
    """The four faces inside a hole, from depth d0 to d1."""
    u0, u1, v0, v1 = h
    for s in sides:
        a, c, n = {"l": ((u0, v0), (u0, v1), F.U), "r": ((u1, v0), (u1, v1), -F.U), "t": ((u0, v1), (u1, v1), -UP), "b": ((u0, v0), (u1, v0), UP)}[s]
        b.quad(F.at(*a, d0), F.at(*c, d0), F.at(*c, d1), F.at(*a, d1), n, mat)


def sash(b, F, h, d, nx, ny, w=0.05, mat="t.black", deep=0.0, bars=None):
    """Frame and glazing bars at depth d: outer frame, nx x ny panes. deep: how far the bars stand out of the glass (their sides are drawn then)."""
    u0, u1, v0, v1 = h; q = lambda a, c, e, f: b.quad(F.at(a, e, d), F.at(a, f, d), F.at(c, f, d), F.at(c, e, d), F.N, mat); q(u0, u0 + w, v0, v1); q(u1 - w, u1, v0, v1); q(u0 + w, u1 - w, v0, v0 + w); q(u0 + w, u1 - w, v1 - w, v1); g = bars or w
    xs = [u0 + (u1 - u0) * i / nx for i in range(1, nx)]; ys = [v0 + (v1 - v0) * i / ny for i in range(1, ny)]
    for x in xs:
        q(x - g / 2, x + g / 2, v0 + w, v1 - w)
        if deep:
            for s in (-1, 1):
                b.quad(F.at(x + s * g / 2, v0 + w, d), F.at(x + s * g / 2, v1 - w, d), F.at(x + s * g / 2, v1 - w, d - deep), F.at(x + s * g / 2, v0 + w, d - deep), F.U * s, mat)
    for y in ys:
        for a, c in zip([u0 + w] + [x + g / 2 for x in xs], [x - g / 2 for x in xs] + [u1 - w]):
            q(a, c, y - g / 2, y + g / 2)
            if deep:
                b.quad(F.at(a, y + g / 2, d), F.at(c, y + g / 2, d), F.at(c, y + g / 2, d - deep), F.at(a, y + g / 2, d - deep), UP, mat)


def pane(b, F, h, d, mat, rect=None, both=False):
    u0, u1, v0, v1 = h; P = [F.at(u0, v0, d), F.at(u0, v1, d), F.at(u1, v1, d), F.at(u1, v0, d)]; uv = None
    if rect:
        a, c, e, f = rect; uv = [(a, c), (a, f), (e, f), (e, c)]
    b.quad(*P, F.N, mat, uv=uv)
    if both:
        b.quad(*P, -F.N, mat)


def picture(b, F, h, d, key):
    """A whole window as one picture of T_ShellLit: frame, bars and glass. The tall ones lie on their side in the atlas."""
    u0, u1, v0, v1 = h; a, c, e, f = lit_uv(key); P = [F.at(u0, v0, d), F.at(u0, v1, d), F.at(u1, v1, d), F.at(u1, v0, d)]; b.quad(*P, F.N, "ShellLit", uv=[(a, c), (e, c), (e, f), (a, f)] if key.startswith(("tall", "leaf")) else [(a, c), (a, f), (e, f), (e, c)])


def sill(b, F, h, out=0.05, mat="t.gutter", drop=0.035, wide=0.04):
    """Metal drip under a window."""
    u0, u1, v0, _ = h; u0 -= wide; u1 += wide; b.quad(F.at(u0, v0 + 0.012, 0), F.at(u1, v0 + 0.012, 0), F.at(u1, v0, out), F.at(u0, v0, out), UP + F.N * 0.3, mat); b.quad(F.at(u0, v0, out), F.at(u1, v0, out), F.at(u1, v0 - drop, out), F.at(u0, v0 - drop, out), F.N, mat)


def window(b, glass, F, h, depth=0.12, nx=2, ny=1, lit=None, frame=0.05, rmat="t.black", glassmat="GlassDark", deep=0.0, bars=None, drip=True, room=None, pic=False):
    """A window in a hole of a wall: reveal, frame, bars, pane, drip. lit: key of LIT behind it. room: metres behind the glass at which the lit picture hangs (then the pane is clear).
    pic: frame and glass are one picture (small and far windows), lit then only says whether it burns."""
    if pic:
        reveal(b, F, h, 0, -depth, rmat); picture(b, F, h, -depth, ("tall" if (h[3] - h[2]) > 1.25 * (h[1] - h[0]) else "slide") + ("lit" if lit else "")); sill(b, F, h); return
    reveal(b, F, h, 0, -depth, rmat); sash(b, F, h, -depth + (0.03 if not deep else deep), nx, ny, frame, "t.black", deep, bars)
    if room and lit:
        g = 0.25; x = (h[0] - room * g, h[1] + room * g, h[2] - 0.1, h[3] + room * 0.1); pane(b, F, x, -depth - room, "ShellLit", lit_uv(lit))
        if glass is not None:
            pane(glass, F, h, -depth, "Glass")
    elif lit:
        pane(b, F, h, -depth, "ShellLit", lit_uv(lit))
    else:
        pane(b, F, h, -depth, glassmat)
    if drip:
        sill(b, F, h)


# ------------------------------------------------------------------------------------------------ roofs
def gable_roof(b, axis, c, half, l0, l1, eave, pitch, over=0.5, ends=(0.6, 0.6), fascia=0.16, gutter=True, soffit=True, mat="ShellRoof", barge=0.24, guards=0, guard_sides=(-1, 1), under=None, eaves=(1, 1), ridge=True):
    """Gable roof whose ridge runs along `axis` ("x" or "z") from l0 to l1 (the walls), over the middle line c with walls at c +- half. eave = height where the slope meets the
    wall; the slope goes on `over` past the wall, `ends` past the gables. Layers: skin, fascia with gutter, white soffit, dark barge boards, ridge cap. under: material of the inside
    of a visible gable overhang. guards: snow guards per metre row near the eaves (0 = none)."""
    A = V(1, 0, 0) if axis == "x" else V(0, 0, 1); C = V(0, 0, 1) if axis == "x" else V(1, 0, 0); tan = math.tan(math.radians(pitch)); a0, a1 = l0 - ends[0], l1 + ends[1]; h = eave + half * tan; P = lambda s, w, y: A * s + C * (c + w) + UP * y; t = 0.10
    for s, on in zip((-1, 1), eaves):
        w = half + (over if on else 0.0); yl = h - w * tan; n = UP + C * s * tan; sl = math.hypot(w, w * tan); q = [P(a0, 0, h + t), P(a1, 0, h + t), P(a1, s * w, yl + t), P(a0, s * w, yl + t)]
        k = s if axis == "x" else -s
        b.quad(*q, n, mat, uv=[(k * a0, sl), (k * a1, sl), (k * a1, 0), (k * a0, 0)])
        if on:
            b.quad(P(a0, s * w, yl + t), P(a1, s * w, yl + t), P(a1, s * w, yl - fascia + t), P(a0, s * w, yl - fascia + t), C * s, "t.roofdark")
            if gutter:                                               # box gutter 0.13 x 0.12 on brackets, its upper edge just under the skin
                g0, g1, y0, y1 = w + 0.002, w + 0.13, yl - 0.07, yl + 0.05
                b.quad(P(a0, s * g1, y0), P(a1, s * g1, y0), P(a1, s * g1, y1), P(a0, s * g1, y1), C * s, "t.gutter"); b.quad(P(a0, s * g0, y0), P(a1, s * g0, y0), P(a1, s * g1, y0), P(a0, s * g1, y0), -UP, "t.gutter"); b.quad(P(a0, s * g0, y1 - 0.03), P(a1, s * g0, y1 - 0.03), P(a1, s * g1, y1 - 0.03), P(a0, s * g1, y1 - 0.03), UP, "t.rubber")
                for e, z in ((a0, -A), (a1, A)):
                    b.quad(P(e, s * g0, y0), P(e, s * g1, y0), P(e, s * g1, y1), P(e, s * g0, y1), z, "t.gutter")
            if soffit:
                b.quad(P(a0, s * w, yl - fascia + t), P(a1, s * w, yl - fascia + t), P(a1, s * half, yl - fascia + t), P(a0, s * half, yl - fascia + t), -UP, "t.soffit")
        for e, z, o in ((a0, -A, ends[0]), (a1, A, ends[1])):        # barge board: follows the slope, its lower edge hides the underside
            if o < 0:
                continue
            b.quad(P(e, 0, h + t), P(e, s * w, yl + t), P(e, s * w, yl + t - barge), P(e, 0, h + t - barge), z, "t.roofdark")
            if o > 0.05:
                i = e - z @ A * o; b.quad(P(e, 0, h + t - barge), P(e, s * w, yl + t - barge), P(i, s * w, yl + t - barge), P(i, 0, h + t - barge), -UP - C * s * tan, under or "t.soffit")
                b.quad(P(e, 0, h + t - barge), P(e, s * w, yl + t - barge), P(e - (z @ A) * 0.05, s * w, yl + t - barge), P(e - (z @ A) * 0.05, 0, h + t - barge), -UP, "t.roofdark")
        if guards and s in guard_sides and on:
            for r in (0.55,):
                for x in np.arange(a0 + 0.45, a1 - 0.2, 1.2):
                    y = h - (w - r) * tan + t; b.quad(P(x - 0.06, s * (w - r), y), P(x + 0.06, s * (w - r), y), P(x + 0.06, s * (w - r), y + 0.09), P(x - 0.06, s * (w - r), y + 0.09), C * s, "t.roofdark")
    if ridge:
        for s in (-1, 1):
            b.quad(P(a0, 0, h + t + 0.09), P(a1, 0, h + t + 0.09), P(a1, s * 0.16, h + t - 0.16 * tan + 0.02), P(a0, s * 0.16, h + t - 0.16 * tan + 0.02), UP + C * s, "t.roofdark")
        for e, z in ((a0, -A), (a1, A)):
            b.face([P(e, 0, h + t + 0.09), P(e, 0.16, h + t - 0.16 * tan + 0.02), P(e, -0.16, h + t - 0.16 * tan + 0.02)], z, "t.roofdark")
    return h


def lean_roof(b, F, u0, u1, v_wall, v_eave, out, thick=0.14, gutter=True, soffit=None, ends="lr", mat="ShellRoof", flash=True):
    """Pent roof on a wall: from v_wall at the wall down to v_eave at `out` before it."""
    n = UP * out + F.N * (v_wall - v_eave); sl = math.hypot(out, v_wall - v_eave); b.quad(F.at(u0, v_wall, 0), F.at(u1, v_wall, 0), F.at(u1, v_eave, out), F.at(u0, v_eave, out), n, mat, uv=[(u0, sl), (u1, sl), (u1, 0), (u0, 0)])
    b.quad(F.at(u0, v_eave, out), F.at(u1, v_eave, out), F.at(u1, v_eave - thick, out), F.at(u0, v_eave - thick, out), F.N, "t.roofdark"); s = v_eave - thick if soffit is None else soffit
    b.quad(F.at(u0, s, out), F.at(u1, s, out), F.at(u1, s, 0), F.at(u0, s, 0), -UP, "t.soffit")
    if gutter:
        a, c, y0, y1 = out + 0.002, out + 0.14, v_eave - 0.13, v_eave + 0.0
        b.quad(F.at(u0, y0, c), F.at(u1, y0, c), F.at(u1, y1, c), F.at(u0, y1, c), F.N, "t.gutter"); b.quad(F.at(u0, y0, a), F.at(u1, y0, a), F.at(u1, y0, c), F.at(u0, y0, c), -UP, "t.gutter"); b.quad(F.at(u0, y1 - 0.03, a), F.at(u1, y1 - 0.03, a), F.at(u1, y1 - 0.03, c), F.at(u0, y1 - 0.03, c), UP, "t.rubber")
    for e, u, z in (("l", u0, -F.U), ("r", u1, F.U)):
        if e in ends:
            b.face([F.at(u, v_wall, 0), F.at(u, v_eave, out), F.at(u, s, out), F.at(u, s, 0)], z, "t.roofdark")
            if gutter:
                b.quad(F.at(u, v_eave - 0.13, out), F.at(u, v_eave, out), F.at(u, v_eave, out + 0.14), F.at(u, v_eave - 0.13, out + 0.14), z, "t.gutter")
    if flash:                                                        # upstand where the roof meets the wall
        b.quad(F.at(u0, v_wall + 0.10, 0.012), F.at(u1, v_wall + 0.10, 0.012), F.at(u1, v_wall - 0.01, 0.022), F.at(u0, v_wall - 0.01, 0.022), F.N, "t.roofdark")


# ------------------------------------------------------------------------------------------------ letters
def letters(b, text, F, u, v, size, deep, face, side, font="/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", spacing=1.12, tol=0.018, gap=0.05, uv=None):
    """Cut letters standing `gap` off the wall: outlines of a free font (SIL Open Font Licence), few corners, front and sides. u = middle, v = lower edge; returns the width."""
    import bpy  # noqa: F401  (brings mathutils)
    from mathutils.geometry import tessellate_polygon
    k = size; total = size * spacing * (len(text) - 1) + size; x0 = u - total / 2
    for i, ch in enumerate(text):
        ref = np.concatenate(_outline("東", font)); lo = ref.min(0); fit = 0.92 / (ref[:, 1].max() - lo[1]); loops = [_thin((q * fit + (0.04 - lo[0] * fit, 0.02 - lo[1] * fit)) * k, tol * size) for q in _outline(ch, font)]
        loops = [q for q in loops if len(q) > 2]; area = [0.5 * np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]) for q in loops]; sgn = np.sign(area[int(np.argmax(np.abs(area)))]); outer = [j for j, a in enumerate(area) if a * sgn > 0]
        for j in outer:
            holes = [q for q, a in zip(loops, area) if a * sgn < 0 and _inside(q[0], loops[j])]; pts = np.concatenate([loops[j]] + holes); tri = tessellate_polygon([[(p[0], p[1], 0.0) for p in q] for q in [loops[j]] + holes])
            at = lambda q, d: F.at(x0 + i * size * spacing + q[0], v + q[1], d)
            for t in tri:
                b.face([at(pts[z], gap + deep) for z in t], F.N, face, uv=[uv] * 3 if uv else None)
            for q in ([loops[j]] + holes) if side else ():
                a = 0.5 * np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]); own = 1 if any(q is h for h in holes) else -1
                for z in range(len(q)):
                    p, r = q[z], q[(z + 1) % len(q)]; e = r - p; n = np.array([e[1], -e[0]]) * np.sign(a) * -own; b.quad(at(p, gap), at(r, gap), at(r, gap + deep), at(p, gap + deep), F.U * n[0] + UP * n[1], side)
    return total


def _outline(ch, font):
    """Closed lines of a character, in units of its size (Blender reads the font file; curves in two steps)."""
    import bpy
    f = next((q for q in bpy.data.fonts if q.filepath == font), None) or bpy.data.fonts.load(font); c = bpy.data.curves.new("_ch", "FONT"); c.body = ch; c.font = f; o = bpy.data.objects.new("_ch", c); bpy.context.scene.collection.objects.link(o)
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.convert(target="CURVE"); o = bpy.context.view_layer.objects.active; out = []
    for s in o.data.splines:
        P = s.bezier_points; n = len(P); q = []
        for j in range(n):
            a, b = P[j], P[(j + 1) % n]; p = [np.array(z[:2]) for z in (a.co, a.handle_right, b.handle_left, b.co)]; q.append(p[0]); e = p[3] - p[0]; l = max(np.linalg.norm(e), 1e-9)
            if max(abs(e[0] * (z - p[0])[1] - e[1] * (z - p[0])[0]) / l for z in p[1:3]) > 0.01:
                q.append((p[0] + 3 * p[1] + 3 * p[2] + p[3]) / 8)
        out.append(np.array(q))
    d = o.data; bpy.data.objects.remove(o, do_unlink=True); bpy.data.curves.remove(d); return out


def _thin(q, tol):
    """Drops corners that lie within tol of the line through their neighbours."""
    q = q if np.linalg.norm(q[0] - q[-1]) > 1e-6 else q[:-1]; go = True
    while go and len(q) > 4:
        a, c = np.roll(q, 1, 0), np.roll(q, -1, 0); e = c - a; d = np.abs(e[:, 0] * (q[:, 1] - a[:, 1]) - e[:, 1] * (q[:, 0] - a[:, 0])) / np.maximum(np.linalg.norm(e, axis=1), 1e-9); i = int(np.argmin(d)); go = d[i] < tol
        if go:
            q = np.delete(q, i, 0)
    return q


def _inside(p, q):
    x, y = p; c = False
    for i in range(len(q)):
        a, b = q[i], q[i - 1]
        if (a[1] > y) != (b[1] > y) and x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0]:
            c = not c
    return c


# ------------------------------------------------------------------------------------------------ out
def settle(batches, step=0.003, tol=0.001, least=1e-4, rounds=3):
    """No two faces in one plane (they would flicker): of two that lie on each other and look the same way the smaller one comes `step` forward. -> number of faces moved."""
    from collections import defaultdict
    def cut(P, Q):                                                   # convex polygons in the plane, both counterclockwise
        for a, b in zip(Q, Q[1:] + Q[:1]):
            out = []; f = lambda p: (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
            for p, q in zip(P, P[1:] + P[:1]):
                u, v = f(p), f(q)
                if u >= 0:
                    out.append(p)
                if (u >= 0) != (v >= 0):
                    out.append((p[0] + (q[0] - p[0]) * u / (u - v), p[1] + (q[1] - p[1]) * u / (u - v)))
            P = out
            if len(P) < 3:
                return []
        return P
    area = lambda P: sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(P, P[1:] + P[:1])) / 2; moved = 0
    for _ in range(rounds):
        T = np.concatenate([np.array(b.p, float).reshape(-1, 3, 3) for b in batches if len(b)]); at = [(b, i) for b in batches for i in range(len(b))]; c = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); A = np.linalg.norm(c, axis=1); N = c / np.maximum(A, 1e-12)[:, None]; D = (N * T[:, 0]).sum(1)
        face = np.arange(len(T))                                     # neighbours in the list that share two corners in one plane belong to one face
        for i in range(1, len(T)):
            if at[i][0] is at[i - 1][0] and N[i] @ N[i - 1] > 0.99999 and abs(D[i] - D[i - 1]) < 1e-5 and sum(np.abs(T[i][:, None] - T[i - 1][None]).max(2).min(1) < 1e-6) >= 2:
                face[i] = face[i - 1]
        size = np.bincount(face, A, len(T)); K = np.round(N * 60).astype(int); Q = np.floor(D / tol).astype(int); cells = defaultdict(list); over = defaultdict(set)
        for i in np.nonzero(A > 2e-6)[0]:
            cells[(*K[i], Q[i])].append(i)
        for k, own in cells.items():
            more = cells.get(k[:3] + (k[3] + 1,), [])
            if len(own) + len(more) < 2:
                continue
            n = N[own[0]]; a = np.array([1.0, 0, 0]) if abs(n[0]) < 0.9 else np.array([0, 1.0, 0]); u = np.cross(n, a); u /= np.linalg.norm(u); v = np.cross(n, u); al = own + more; F = {i: [(float(p @ u), float(p @ v)) for p in T[i]] for i in al}; F = {i: f if area(f) > 0 else f[::-1] for i, f in F.items()}; lo = {i: np.min(f, 0) for i, f in F.items()}; hi = {i: np.max(f, 0) for i, f in F.items()}; first = set(own); live = []
            for i in sorted(al, key=lambda i: lo[i][0]):
                live = [j for j in live if hi[j][0] > lo[i][0]]
                for j in live:
                    if face[i] != face[j] and (i in first or j in first) and hi[j][1] > lo[i][1] and hi[i][1] > lo[j][1] and N[i] @ N[j] > 0.9999 and abs(D[i] - D[j]) < tol:
                        r = cut(F[i], F[j])
                        if r and area(r) > least / 2:
                            over[face[i]].add(face[j]); over[face[j]].add(face[i])
                live.append(i)
        if not over:
            break
        rank = {}
        for g in sorted(over, key=lambda g: (-size[g], g)):          # the largest stays, each smaller one before all it lies on
            rank[g] = 1 + max([rank[h] for h in over[g] if h in rank], default=-1)
        for i in np.nonzero(np.isin(face, [g for g, r in rank.items() if r]))[0]:
            b, k = at[i]; d = N[i] * step * rank[face[i]]
            for q in range(3 * k, 3 * k + 3):
                b.p[q] = np.asarray(b.p[q], float) + d
            moved += 1
    return moved


def export(path, batches):
    """One FBX with one object per batch, the way the town's chunks are written (wlib.export_fbx)."""
    sys.path.insert(0, os.path.join(REPO, "Tools/world/blender")); import bpy, wlib
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for m in list(bpy.data.materials):
        bpy.data.materials.remove(m)
    objs = []
    for b in batches:
        if not len(b):
            continue
        p, n, t, m = b.arrays(); names = sorted(set(m)); me = bpy.data.meshes.new(b.name); q = p[:, [0, 2, 1]].reshape(-1, 3, 3)[:, ::-1].reshape(-1, 3); N = n[:, [0, 2, 1]].reshape(-1, 3, 3)[:, ::-1].reshape(-1, 3); T = t.reshape(-1, 3, 2)[:, ::-1].reshape(-1, 2)
        key = np.round(np.concatenate([q, N], 1), 4); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1)
        me.from_pydata(q[first].tolist(), [], inv.reshape(-1, 3).tolist()); uv = me.uv_layers.new(name="UVMap")
        if len(me.polygons) != len(m):
            raise SystemExit(b.name + ": faces lost")
        uv.data.foreach_set("uv", T.astype(np.float32).reshape(-1))
        for k in names:
            me.materials.append(bpy.data.materials.get(k) or bpy.data.materials.new(k))
        me.polygons.foreach_set("material_index", [names.index(k) for k in m]); me.normals_split_custom_set(N.tolist()); o = bpy.data.objects.new(b.name, me); bpy.context.scene.collection.objects.link(o); objs.append(o)
    os.makedirs(os.path.dirname(path), exist_ok=True); wlib.export_fbx(path, objs); return path


def soup(batches):
    """The batches for the lab's renderer (shell_lab.py)."""
    import scene as S
    out = []
    for b in batches:
        if len(b):
            p, n, t, m = b.arrays(); names = sorted(set(m)); v = np.zeros(len(p), S.VTX); v["p"] = p; v["n"][:, :3] = np.round(n * 127); v["t"] = t; v["c"] = 255; num = {k: i for i, k in enumerate(names)}; out.append(S.Soup(v, np.array([num[k] for k in m], np.uint16), np.zeros(len(m), np.int32), names, [b.name]))
    return S.Soup.join(out)


def report(batches):
    n = 0
    for b in batches:
        n += len(b); print("  %-26s %6d triangles, %d materials: %s" % (b.name, len(b), len(set(b.m)), " ".join(sorted(set(b.m)))))
    print("  together %d" % n); return n
