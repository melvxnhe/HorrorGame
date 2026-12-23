"""window_rims.py - the light of a lit window on the wall round it (graphics loop r3, Q1; DECISIONS FR-436). Used by buildings.py.

A copy of the wall round every lit window that somebody on the two walk routes can see from 25 m: the wall's own rectangles (without its other openings), cut
to a frame of 0.5 m above, 0.75 m beside and 1.1 m below the window, 5 mm in front. The shader Iwatsuki/Window Rim multiplies what is there (the pattern of IwLightPool.shader), so
the plaster, the tiles and the dirt come out and black stays black. One object per chunk, "<chunk>_glow_decal": no collider, no shadow, no lightmap.
  uv      0 at the window's frame, 1 where the light ends (corners: both), so 8 to 16 triangles are enough for a round fall-off
  colour  rgb = colour and strength of the room (mean of its cell in the window atlas), alpha = when it burns: 1 evening, 0.5 evening and night, 0 night
"""
import math

REACH = {"up": 0.55, "side": 0.80, "down": 1.15}
OFF = 0.005
SEEN = 25.0
WHEN = {"IW_Window_LitWarm": 0.5, "IW_Window_LitCool": 0.5, "IW_Window_LitWarmEve": 1.0, "IW_Window_LitCoolEve": 1.0, "IW_Window_LitNight": 0.0}
MATERIAL = "IW_Window_LitRim"
STATS = {"windows": 0, "seen": 0, "cut_away": 0}
ROUTES = []          # points of both walk routes, 1 m apart
LAMPS = []           # street lamps (x, y, z, range)
GLOW = (math.sin(math.radians(300.0)), math.cos(math.radians(300.0)))      # where the evening sky is bright (IwWorldConfig glowAzimuth)
_CELLS = {}


def set_routes(*routes):
    for r in routes:
        for (ax, ay), (bx, by) in zip([p[:2] for p in r[:-1]], [p[:2] for p in r[1:]]):
            n = max(1, int(math.hypot(bx - ax, by - ay)))
            ROUTES.extend((ax + (bx - ax) * k / n, ay + (by - ay) * k / n) for k in range(n + 1))


def lit_already(p, n):
    """Rough light on a wall point from the street lamps and the bright side of the evening sky, 1 = a wall right under a lamp. The rim multiplies what is
    there: a wall that is lit already must get less of it, or the frame burns out."""
    e = 0.25 * max(0.0, n[0] * GLOW[0] + n[1] * GLOW[1])
    for x, y, z, r in LAMPS:
        dx, dy, dz = x - p[0], y - p[1], z - p[2]
        d = math.sqrt(dx * dx + dy * dy + dz * dz)
        if d < r and dx * n[0] + dy * n[1] > 0:
            e += (1 - d / r) ** 2 * (0.3 + 0.7 * (dx * n[0] + dy * n[1]) / max(d, 0.5)) * 2.2
    return e


def cell_light(path, q, tint):
    """Mean of one cell of the emission atlas x the material's emission, 0..1 (the brightest cells of the atlas come out at about 1)."""
    from PIL import Image
    if path not in _CELLS:
        im = Image.open(path).convert("RGB").resize((256, 256))
        _CELLS[path] = im.load()
    px = _CELLS[path]
    x0, x1, y0, y1 = int(q[0] * 256) + 6, int(q[2] * 256) - 6, int((1 - q[3]) * 256) + 6, int((1 - q[1]) * 256) - 6
    s = [0, 0, 0]
    for y in range(y0, y1, 3):
        for x in range(x0, x1, 3):
            for k in range(3):
                s[k] += px[x, y][k]
    n = len(range(y0, y1, 3)) * len(range(x0, x1, 3)) * 255.0
    c = [s[k] / n * tint[k] for k in range(3)]
    y = 0.3 * c[0] + 0.55 * c[1] + 0.15 * c[2]
    return [min(1.0, y + 0.65 * (v - y)) for v in c]          # a wall mixes the light of lamp, cloth and room: less colour than the curtain itself


class Rims:
    """The rims of one building, in its own frame."""

    def __init__(self):
        self.want, self.V, self.F, self.UV, self.C, self.N, self.M = [], [], [], [], [], [], []      # M = middle of the window

    def note(self, mb, F, rect, mat, light):
        if mat in WHEN:
            self.want.append((mb, F, rect, WHEN[mat], light))

    def flush(self, walls):
        """Called when the walls of `walls` are written: they know their openings now."""
        for mb, F, (a0, a1, z0, z1), when, light in self.want:
            n0 = len(self.F)
            for w in walls:
                if w.mb is not mb or w.d[0] * F.r[0] + w.d[1] * F.r[1] < 0.999:
                    continue
                ox, oy = F.o[0] - w.a[0], F.o[1] - w.a[1]
                if abs(ox * w.d[1] - oy * w.d[0]) > 1e-3:
                    continue
                s = ox * w.d[0] + oy * w.d[1]
                self._ring(w, F.n, a0 + s, a1 + s, z0, z1, when, light)
            STATS["windows"] += 1
            STATS["cut_away"] += len(self.F) == n0
        self.want = []

    def _ring(self, w, n, u0, u1, z0, z1, when, light):
        up = REACH["up"] if not w.z0 < z1 < w.z1 else min(REACH["up"], max(0.2, w.z1 - z1))      # the light runs out at the top of the wall, not at a line across a gable
        sd, dn = REACH["side"], REACH["down"]
        us, zs = (u0 - sd, u0, u1, u1 + sd), (z0 - dn, z0, z1, z1 + up)
        for i in range(3):
            for j in range(3):
                if i == 1 and j == 1:
                    continue
                r = (max(us[i], 0.0), min(us[i + 1], w.L), max(zs[j], w.z0), min(zs[j + 1], w.z1))
                if r[1] - r[0] < 0.02 or r[3] - r[2] < 0.02:
                    continue
                for p in without(r, w.holes):
                    q = []
                    for u, z in ((p[0], p[2]), (p[1], p[2]), (p[1], p[3]), (p[0], p[3])):
                        q.append((max(0.0, (u0 - u) / sd, (u - u1) / sd), max(0.0, (z0 - z) / dn, (z - z1) / up)))
                    if min(math.hypot(*c) for c in q) > 0.97:
                        continue
                    b = len(self.V)
                    self.V += [(w.a[0] + w.d[0] * u + n[0] * OFF, w.a[1] + w.d[1] * u + n[1] * OFF, z) for u, z in ((p[0], p[2]), (p[1], p[2]), (p[1], p[3]), (p[0], p[3]))]
                    self.F.append((b, b + 1, b + 2, b + 3)); self.UV += q; self.C += [tuple(light) + (when,)] * 4; self.N.append((n[0], n[1]))
                    m = (u0 + u1) / 2; self.M.append((w.a[0] + w.d[0] * m, w.a[1] + w.d[1] * m, (z0 + z1) / 2))

    def take(self, other, rot):
        """The rims of a body that is built turned (flats with the corridor behind)."""
        c, s = math.cos(rot), math.sin(rot); b = len(self.V)
        self.V += [(x * c - y * s, x * s + y * c, z) for x, y, z in other.V]
        self.F += [tuple(i + b for i in f) for f in other.F]; self.UV += other.UV; self.C += other.C
        self.N += [(x * c - y * s, x * s + y * c) for x, y in other.N]; self.M += [(x * c - y * s, x * s + y * c, z) for x, y, z in other.M]

    def seen(self, rot, x0, y0):
        """World-space pieces near the routes: [(corners, uvs, colours)]."""
        c, s = math.cos(rot), math.sin(rot); out, done = [], {}
        for f, (nx, ny), m in zip(self.F, self.N, self.M):
            if m not in done:
                x, y = m[0] * c - m[1] * s + x0, m[0] * s + m[1] * c + y0; n = (nx * c - ny * s, nx * s + ny * c)
                near = any((p[0] - x) ** 2 + (p[1] - y) ** 2 < SEEN ** 2 and (p[0] - x) * n[0] + (p[1] - y) * n[1] > 0.3 for p in ROUTES)
                done[m] = 1 / (1 + 4 * lit_already((x, y, m[2]), n)) if near else 0.0
                STATS["seen"] += near
            if done[m]:
                out.append(([(self.V[i][0] * c - self.V[i][1] * s + x0, self.V[i][0] * s + self.V[i][1] * c + y0, self.V[i][2]) for i in f],
                            [self.UV[i] for i in f], [tuple(q * done[m] for q in self.C[i][:3]) + self.C[i][3:] for i in f]))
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


def to_object(bpy, name, pieces, mat, collection):
    me = bpy.data.meshes.new(name)
    V = [p for v, _, _ in pieces for p in v]
    me.from_pydata(V, [], [tuple(range(k, k + 4)) for k in range(0, len(V), 4)])
    uv = me.uv_layers.new(name="UVMap"); uv.data.foreach_set("uv", [q for _, u, _ in pieces for c in u for q in c])
    col = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER"); col.data.foreach_set("color_srgb", [q for _, _, c in pieces for k in c for q in k])
    me.materials.append(mat); me.update()
    ob = bpy.data.objects.new(name, me); collection.objects.link(ob)
    return ob
