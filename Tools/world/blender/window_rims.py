"""window_rims.py - the light of a lit window on the wall round it (graphics loop r3, Q1; DECISIONS FR-436, FR-562). Used by bldg/windows.py, bldg/walls.py and buildings.py.

A copy of the wall round every lit window and lit door that somebody on the two walk routes can see from 25 m: the wall's own rectangles (without its other
openings), cut to a frame round the opening, 5 mm in front. One rule for all of them (FR-562): LIGHT ADDS. The shader Iwatsuki/Window Rim lays
    the wall's own picture and colour  x  light of the room  x  size of the opening  x  fall-off
on top of what the wall has. So it is the same amount on a black wall and under a porch lamp, two windows side by side give the sum of two lights and not the
product, evening and night need no strengths of their own, and the wall stays under half of the window. (Round 3 multiplied what was there: a wall with light
of its own burnt out, one without got nothing.)
  uv 1    0 at the opening's frame, 1 where the light ends (corners: both), so 8 to 16 triangles are enough for a round fall-off
  uv 2    the wall's own uv (metres)
  colour  rgb = mean light of the opening (its cell in the emission atlas; none where a blind hangs before it) x the wall's colour, alpha = when it burns:
          1 evening, 0.5 evening and night, 0 night
  shape   (C5E-4, FR-619: with one strength all round every window looked like a picture with LED strips behind it.) The wall lies in the plane of the window: hardly any light
          reaches it from the side, some falls out over the sill and comes back from it. So the light hangs UNDER the window (LIGHT: full at the lower edge, a third at the
          upper one, the two sides unlike each other: the lamp does not stand in the middle of the room) and is half of what it was. What a window does light is its own
          frame: reveal() lays the light on the inner faces of the frame, 45 mm deep, and on the sill.
  size    reach and strength x k = min(1, sqrt(lit area / 1.6 m2)): a bathroom window or the pane of a house door lights a hand's breadth of wall, a living room window a metre
One material per wall picture (IW_Window_LitRim_<picture>), one object per chunk, "<chunk>_glow_decal": no collider, no shadow, no lightmap.
"""
import math
import os
import random

from bldg.core import M, MATERIALS

REACH = {"up": 0.25, "side": 0.42, "down": 0.90}
LIGHT = {"up": 0.34, "down": 1.0, "one": 0.62, "other": 1.12}      # share of RIM above and below the opening; x this on the darker and on the brighter side
REVEAL = {"sill": 1.5, "jamb": 0.95, "head": 0.55, "ledge": 1.1}      # the same on the frame's own faces, which look at the room (x RIM: 0.48 of the light of the window on the sill)
OFF = 0.005
SEEN = 25.0
FULL = 1.6           # m2: a window of this size or more lights the wall to the full reach
# material of the opening -> (when it burns, share of its light): 1 evening, 0.5 both, 0 night. A hall that stays lit burns at half strength at night, like its own material.
WHEN = {"IW_Window_LitWarm": ((0.5, 1.0),), "IW_Window_LitCool": ((0.5, 1.0),), "IW_Window_LitWarmEve": ((1.0, 1.0),), "IW_Window_LitCoolEve": ((1.0, 1.0),),
        "IW_Window_LitNight": ((0.0, 1.0),), "IW_Window_LitDoor": ((1.0, 1.0),), "IW_Window_LitDoorAll": ((1.0, 1.0), (0.0, 0.52))}
MATERIAL = "IW_Window_LitRim_"
RIM = 0.32      # light of a full-size window on the wall under its frame, as a share of the window's own (FR-562; 0.55 all round until C5E-4, FR-619)
STATS = {"openings": 0, "seen": 0, "cut_away": 0}
ROUTES = []          # points of both walk routes, 1 m apart
_CELLS = {}


def set_routes(*routes):
    for r in routes:
        for (ax, ay), (bx, by) in zip([p[:2] for p in r[:-1]], [p[:2] for p in r[1:]]):
            n = max(1, int(math.hypot(bx - ax, by - ay)))
            ROUTES.extend((ax + (bx - ax) * k / n, ay + (by - ay) * k / n) for k in range(n + 1))


def rim_look(wall):
    """Wall material -> (name of its picture, colour) for the light of the windows on it; makes the rim's material. Walls with the same picture share one: the
    wall's colour goes into the vertex colours. The name begins like the lit windows, so the day scene puts it out."""
    m = MATERIALS[wall]; picture = os.path.basename(m["albedo"]).replace("Bldg_", "").replace("_Color.png", "") if m["albedo"] else "Plain"
    for night in (0.0, 1.0):
        n = MATERIAL + picture + ("_Night" if night else "")
        if n not in MATERIALS:
            M(n, (1, 1, 1), m["albedo"], tiling=m["tiling"], emission=(1, 1, 1), extra={"shader": "Iwatsuki/Window Rim", "props": {"_Strength": RIM, "_Night": night}})
        assert MATERIALS[n]["tiling"] == m["tiling"], (wall, "one rim material per picture and tiling")
    return picture, m["color"]


def cell_light(path, q, tint):
    """(light, share): mean light of the lit part of one cell of the emission atlas x the material's emission, 0..1 (the brightest cells come out at about 1), and
    how much of the cell is lit: all of a window, only the pane of a door."""
    from PIL import Image
    if path not in _CELLS:
        im = Image.open(path).convert("RGB").resize((256, 256))
        _CELLS[path] = im.load()
    px = _CELLS[path]
    x0, x1, y0, y1 = int(q[0] * 256) + 6, int(q[2] * 256) - 6, int((1 - q[3]) * 256) + 6, int((1 - q[1]) * 256) - 6
    seen = [px[x, y] for y in range(y0, y1, 3) for x in range(x0, x1, 3)]
    lit = [p for p in seen if max(p) > 13] or [(0, 0, 0)]
    c = [sum(p[k] for p in lit) / len(lit) / 255.0 * tint[k] for k in range(3)]
    y = 0.3 * c[0] + 0.55 * c[1] + 0.15 * c[2]
    return [min(1.0, y + 0.65 * (v - y)) for v in c], len(lit) / len(seen)          # a wall mixes the light of lamp, cloth and room: less colour than the curtain itself


class Rims:
    """The rims of one building, in its own frame."""

    def __init__(self):
        self.later = []                                        # parts that may only be built when every opening of the building is known (shutter pockets: windows.py)
        self.want, self.V, self.F, self.UV, self.W, self.C, self.N, self.M, self.mat = [], [], [], [], [], [], [], [], []      # W = the wall's own uv, M = middle of the opening

    def note(self, mb, F, rect, mat, light, lit=1.0, frame=None):
        """rect = the part of the opening that is not behind a blind, light and lit = cell_light() of what is in it, frame = (inner a0, a1, z0, z1, depth of the pane,
        depth of the frame's face, colour) of a window whose reveal takes light."""
        for when, share in WHEN.get(mat, ()):
            self.want.append((mb, F, rect, when, [share * v for v in light], lit, frame))

    def flush(self, walls, wall_look):
        """Called when the walls of `walls` are written: they know their openings now. wall_look(material) -> (name of its picture, colour)."""
        for build in self.later:
            build()
        self.later = []
        for mb, F, (a0, a1, z0, z1), when, light, lit, frame in self.want:
            n0 = len(self.F); k = min(1.0, math.sqrt((a1 - a0) * (z1 - z0) * lit / FULL)); line = []
            for w in walls:
                if w.mb is not mb or w.d[0] * F.r[0] + w.d[1] * F.r[1] < 0.999:
                    continue
                ox, oy = F.o[0] - w.a[0], F.o[1] - w.a[1]
                if abs(ox * w.d[1] - oy * w.d[0]) > 1e-3:
                    continue
                s = ox * w.d[0] + oy * w.d[1]; picture, colour = wall_look(w.mat)
                bright = random.Random(repr([round(v, 2) for v in (*F.o[:2], a0, z0)])).random() < 0.5      # the side on which more light falls out
                self._ring(w, F.n, a0 + s, a1 + s, z0, z1, when, [k * v * c for v, c in zip(light, colour)], k, picture, bright); line.append((w, s, picture))
            if frame and line:                                   # one frame, one light (FR-654): from the wall that holds the window, not once more from the wall under or over it
                u, z = (a0 + a1) / 2, (z0 + z1) / 2
                w, s, picture = next((q for q in line if 0 <= u + q[1] <= q[0].L and q[0].z0 <= z <= q[0].z1), line[0])
                self._reveal(w, F.n, s, a0, a1, z0, z1, frame, when, light, picture)
            STATS["openings"] += 1
            STATS["cut_away"] += len(self.F) == n0
        self.want = []

    def _reveal(self, w, n, s, a0, a1, z0, z1, frame, when, light, picture):
        """The faces of the frame between pane and street (sill, jambs, head) and the ledge under them, 2 mm in front; brightest at the pane."""
        i0, i1, j0, j1, d0, d1, colour = frame; e = 0.002; mid = (a0 + s + a1 + s) / 2
        t0 = w.a[0] * w.d[0] + w.a[1] * w.d[1]; m = tuple(round(v, 3) for v in (w.a[0] + w.d[0] * mid, w.a[1] + w.d[1] * mid, (z0 + z1) / 2))      # as in _ring(): one opening, seen or not

        def quad(P, share, look):                                # P: (along the wall, height, depth, 0 at the pane ... 1 = no light); look = where the face looks
            q = [(w.a[0] + w.d[0] * (u + s) + n[0] * d, w.a[1] + w.d[1] * (u + s) + n[1] * d, z) for u, z, d, _ in P]
            x, y = [q[1][i] - q[0][i] for i in range(3)], [q[2][i] - q[1][i] for i in range(3)]
            if sum((x[(i + 1) % 3] * y[(i + 2) % 3] - x[(i + 2) % 3] * y[(i + 1) % 3]) * look[i] for i in range(3)) < 0:
                P, q = P[::-1], q[::-1]
            b = len(self.V); self.V += q; self.F.append((b, b + 1, b + 2, b + 3)); self.UV += [(r, 0.0) for *_, r in P]; self.W += [(t0 + u + s + d, z) for u, z, d, _ in P]
            self.C += [tuple(min(1.0, share * v * c) for v, c in zip(light, colour)) + (when,)] * 4; self.N.append((n[0], n[1])); self.M.append(m); self.mat.append(picture)
        along = (w.d[0], w.d[1], 0.0); back = (-w.d[0], -w.d[1], 0.0); z = z0 + 0.004 + e
        quad([(i0, j0 + e, d1, 0.45), (i1, j0 + e, d1, 0.45), (i1, j0 + e, d0, 0.05), (i0, j0 + e, d0, 0.05)], REVEAL["sill"], (0, 0, 1))
        quad([(i0, j1 - e, d0, 0.05), (i1, j1 - e, d0, 0.05), (i1, j1 - e, d1, 0.55), (i0, j1 - e, d1, 0.55)], REVEAL["head"], (0, 0, -1))
        quad([(i0 + e, j0, d1, 0.45), (i0 + e, j0, d0, 0.05), (i0 + e, j1, d0, 0.25), (i0 + e, j1, d1, 0.60)], REVEAL["jamb"], along)
        quad([(i1 - e, j0, d0, 0.05), (i1 - e, j0, d1, 0.45), (i1 - e, j1, d1, 0.60), (i1 - e, j1, d0, 0.25)], REVEAL["jamb"], back)
        quad([(a0 - 0.02, z, d1 + 0.022, 0.55), (a1 + 0.02, z, d1 + 0.022, 0.55), (a1 + 0.02, z, d1, 0.3), (a0 - 0.02, z, d1, 0.3)], REVEAL["ledge"], (0, 0, 1))

    def _ring(self, w, n, u0, u1, z0, z1, when, light, k, picture, bright):
        up = k * REACH["up"] if not w.z0 < z1 < w.z1 else min(k * REACH["up"], max(0.2, w.z1 - z1))      # the light runs out at the top of the wall, not at a line across a gable
        sd, dn = k * REACH["side"], k * REACH["down"]
        us, zs = (u0 - sd, u0, u1, u1 + sd), (z0 - dn, z0, z1, z1 + up)
        t0 = w.a[0] * w.d[0] + w.a[1] * w.d[1]                 # the wall's uv: metres along it in the building's frame (core.MB.poly), metres up
        for i in range(3):
            for j in range(3):
                if i == 1 and j == 1:
                    continue
                r = (max(us[i], 0.0), min(us[i + 1], w.L), max(zs[j], w.z0), min(zs[j + 1], w.z1))
                if r[1] - r[0] < 0.02 or r[3] - r[2] < 0.02:
                    continue
                for p in without(r, w.holes):
                    corners = ((p[0], p[2]), (p[1], p[2]), (p[1], p[3]), (p[0], p[3]))
                    q = [(max(0.0, (u0 - u) / sd, (u - u1) / sd), max(0.0, (z0 - z) / dn, (z - z1) / up)) for u, z in corners]
                    if min(math.hypot(*c) for c in q) > 0.97:
                        continue
                    b = len(self.V)
                    self.V += [(w.a[0] + w.d[0] * u + n[0] * OFF, w.a[1] + w.d[1] * u + n[1] * OFF, z) for u, z in corners]
                    self.F.append((b, b + 1, b + 2, b + 3)); self.UV += q; self.W += [(t0 + u, z) for u, z in corners]
                    for u, z in corners:                             # how much light at this corner: less and less upwards, unlike to the left and to the right
                        up_ = min(1.0, max(0.0, (z - z0) / (z1 - z0))); x = min(1.0, max(0.0, (u - u0) / (u1 - u0))); x = x if bright else 1 - x
                        f = (LIGHT["down"] + (LIGHT["up"] - LIGHT["down"]) * up_) * (LIGHT["one"] + (LIGHT["other"] - LIGHT["one"]) * x)
                        self.C.append(tuple(f * v for v in light) + (when,))
                    self.N.append((n[0], n[1])); self.mat.append(picture)
                    m = (u0 + u1) / 2; self.M.append(tuple(round(v, 3) for v in (w.a[0] + w.d[0] * m, w.a[1] + w.d[1] * m, (z0 + z1) / 2)))

    def take(self, other, rot):
        """The rims of a body that is built turned (flats with the corridor behind)."""
        c, s = math.cos(rot), math.sin(rot); b = len(self.V)
        self.V += [(x * c - y * s, x * s + y * c, z) for x, y, z in other.V]
        self.F += [tuple(i + b for i in f) for f in other.F]; self.UV += other.UV; self.W += other.W; self.C += other.C; self.mat += other.mat
        self.N += [(x * c - y * s, x * s + y * c) for x, y in other.N]; self.M += [(x * c - y * s, x * s + y * c, z) for x, y, z in other.M]

    def seen(self, rot, x0, y0):
        """World-space pieces near the routes: [(corners, uvs, wall uvs, colours, picture)]."""
        c, s = math.cos(rot), math.sin(rot); out, done = [], {}
        for f, (nx, ny), m, picture in zip(self.F, self.N, self.M, self.mat):
            if m not in done:
                x, y = m[0] * c - m[1] * s + x0, m[0] * s + m[1] * c + y0; n = (nx * c - ny * s, nx * s + ny * c)
                done[m] = any((p[0] - x) ** 2 + (p[1] - y) ** 2 < SEEN ** 2 and (p[0] - x) * n[0] + (p[1] - y) * n[1] > 0.3 for p in ROUTES)
                STATS["seen"] += done[m]
            if done[m]:
                out.append(([(self.V[i][0] * c - self.V[i][1] * s + x0, self.V[i][0] * s + self.V[i][1] * c + y0, self.V[i][2]) for i in f],
                            [self.UV[i] for i in f], [self.W[i] for i in f], [self.C[i] for i in f], picture))
        return out


def without(r, holes):
    """Rectangle (u0, u1, z0, z1) minus the openings, as rectangles."""
    parts = [r]
    for h in holes:
        nxt = []
        for p in parts:
            a, b, c, d = max(p[0], h[0]), min(p[1], h[1]), max(p[2], h[2]), min(p[3], h[3])
            if b - a < 1e-4 or d - c < 1e-4:
                nxt.append(p); continue
            for q in ((p[0], p[1], p[2], c), (p[0], p[1], d, p[3]), (p[0], a, c, d), (b, p[1], c, d)):
                if q[1] - q[0] > 1e-3 and q[3] - q[2] > 1e-3:
                    nxt.append(q)
        parts = nxt
    return parts


def to_object(bpy, name, pieces, get_mat, collection):
    me = bpy.data.meshes.new(name); pictures = sorted({p[4] for p in pieces})
    V = [p for v, *_ in pieces for p in v]
    me.from_pydata(V, [], [tuple(range(k, k + 4)) for k in range(0, len(V), 4)])
    for layer, i in (("UVMap", 1), ("Wall", 2)):
        me.uv_layers.new(name=layer).data.foreach_set("uv", [q for p in pieces for c in p[i] for q in c])
    col = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER"); col.data.foreach_set("color_srgb", [q for p in pieces for k in p[3] for q in k])
    for p in pictures:
        me.materials.append(get_mat(MATERIAL + p))
    me.polygons.foreach_set("material_index", [pictures.index(p[4]) for p in pieces]); me.update()
    ob = bpy.data.objects.new(name, me); collection.objects.link(ob)
    return ob
