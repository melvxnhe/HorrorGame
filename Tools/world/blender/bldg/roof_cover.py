"""roof_cover.py - what lies on a roof plane: materials of the roofs, pantiles as real waves, flat tiles, slates, metal sheets with their seams, and the parts along
the lines of a roof (ridge, hip, valley, verge, flashing). Used by roofs.py, which knows the shapes. Contracts: Design/AssetQuality/buildings/MODULES.md.

Numbers with [n.m] are sections of Design/AssetQuality/buildings/research/F2_F3_walls_roofs.md.

Why it is built this way [1], [5]: a walker sees an upper roof at so flat an angle that a course (235 mm) is 1 to 3 px high: steps there only flicker. The rolls (265 mm
across) stay 8 px wide at 30 m. So the rolls are geometry over the whole slope, the courses of upper roofs are only in the picture, where the mips fade them, and steps as
geometry exist on roofs whose edge hangs low beside a way. Neighbouring columns take their picture from random columns and rows of the atlas: nothing repeats.
"""
import math

from .core import M, T, Z, add, cross, dot, mul, norm, sub

# ------------------------------------------------------------------------------------------------ materials
# The names without a letter behind IW_Roof_ are for flat planes (far houses, scenery along the railway); a near roof gets its own twin (NEAR).
M("IW_Roof_TileGrey", (0.66, 0.67, 0.68), T("RoofTile"), T("RoofTile", "Normal"), 0.25, tiling=(1 / 2.12, 1 / 2.115))
M("IW_Roof_TileDark", (0.40, 0.41, 0.43), T("RoofTile"), T("RoofTile", "Normal"), 0.25, tiling=(1 / 2.12, 1 / 2.115))
M("IW_Roof_TileBlue", (0.32, 0.44, 0.66), T("RoofTile"), T("RoofTile", "Normal"), 0.6, tiling=(1 / 2.12, 1 / 2.115), note="blue glazed tile (W§3.5)")
M("IW_Roof_TileBrown", (0.50, 0.36, 0.28), T("RoofTile"), T("RoofTile", "Normal"), 0.35, tiling=(1 / 2.12, 1 / 2.115), note="brown glazed tile, plain surface: porch roofs")
M("IW_Roof_TileGreen", (0.33, 0.42, 0.36), T("RoofTile"), T("RoofTile", "Normal"), 0.35, tiling=(1 / 2.12, 1 / 2.115), note="green glazed tile, plain surface")
M("IW_Roof_STileOrange", (0.70, 0.43, 0.30), T("RoofTile"), T("RoofTile", "Normal"), 0.3, tiling=(1 / 2.12, 1 / 2.115), note="orange tile, plain surface")
M("IW_Roof_STileBrown", (0.55, 0.37, 0.29), T("RoofTile"), T("RoofTile", "Normal"), 0.3, tiling=(1 / 2.12, 1 / 2.115), note="red-brown tile, plain surface")
M("IW_Roof_MetalDark", (0.26, 0.27, 0.28), T("RoofSeam"), T("RoofSeam", "Normal"), 0.45, 0.5, tiling=(1 / 2.09, 1 / 2.09))
M("IW_Roof_Galvalume", (0.40, 0.41, 0.43), T("RoofSeam"), T("RoofSeam", "Normal"), 0.45, 0.5, tiling=(1 / 2.09, 1 / 2.09))
M("IW_Roof_MetalRed", (0.52, 0.30, 0.24), T("RoofSeam"), T("RoofSeam", "Normal"), 0.4, 0.35, tiling=(1 / 2.09, 1 / 2.09))   # U2 r2: J roofs
M("IW_Roof_MetalBlue", (0.34, 0.44, 0.54), T("RoofSeam"), T("RoofSeam", "Normal"), 0.4, 0.35, tiling=(1 / 2.09, 1 / 2.09))
_J = dict(albedo=T("RoofJ"), normal=T("RoofJ", "Normal"))
M("IW_Roof_JGrey", (0.70, 0.71, 0.72), smooth=0.38, note="near pantiles, smoked silver (ibushi)", **_J)
M("IW_Roof_JDark", (0.43, 0.44, 0.46), smooth=0.45, note="near pantiles, dark grey and black glaze", **_J)
M("IW_Roof_JBlue", (0.30, 0.42, 0.64), smooth=0.62, note="near pantiles, blue glaze", **_J)
M("IW_Roof_JBrown", (0.50, 0.36, 0.28), smooth=0.55, note="near pantiles, brown glaze", **_J)
M("IW_Roof_JGreen", (0.33, 0.42, 0.36), smooth=0.58, note="near pantiles, dark green glaze", **_J)
M("IW_Roof_JOrange", (0.70, 0.43, 0.30), smooth=0.3, note="S-shaped tiles, orange", **_J)
M("IW_Roof_JTerra", (0.55, 0.37, 0.29), smooth=0.3, note="S-shaped tiles, red-brown", **_J)
_F = dict(albedo=T("RoofFTile"), normal=T("RoofFTile", "Normal"), tiling=(1 / 3.06, 1 / 2.80))
M("IW_Roof_FTileDark", (0.40, 0.41, 0.43), smooth=0.3, note="flat interlocking tiles (平板瓦), charcoal", **_F)
M("IW_Roof_FTileBrown", (0.44, 0.33, 0.275), smooth=0.3, note="flat interlocking tiles, brown", **_F)
_S = dict(albedo=T("Slate"), normal=T("Slate", "Normal"), tiling=(1 / 3.64, 1 / 3.64))
M("IW_Roof_SlateGrey", (0.66, 0.67, 0.68), smooth=0.22, note="slate (コロニアル), 182 mm courses", **_S)
M("IW_Roof_SlateDark", (0.42, 0.43, 0.45), smooth=0.25, **_S)
M("IW_Roof_SlateBrown", (0.60, 0.54, 0.47), smooth=0.18, note="slate, faded brown", **_S)
M("IW_Roof_SlateGreen", (0.56, 0.60, 0.54), smooth=0.18, note="slate, faded green", **_S)
_P = dict(albedo=T("RoofSheet"), normal=T("RoofSheet", "Normal"))
M("IW_Roof_PDark", (0.30, 0.31, 0.33), smooth=0.45, metal=0.35, note="near sheet metal, dark brown-grey", **_P)
M("IW_Roof_PGalvalume", (0.62, 0.64, 0.65), smooth=0.5, metal=0.55, note="near sheet metal, bare galvalume", **_P)
M("IW_Roof_PRed", (0.55, 0.30, 0.23), smooth=0.35, metal=0.2, note="near sheet metal, painted rust red", **_P)
M("IW_Roof_PBlue", (0.36, 0.47, 0.58), smooth=0.35, metal=0.2, note="near sheet metal, painted blue", **_P)
M("IW_Roof_PGreen", (0.36, 0.46, 0.40), smooth=0.35, metal=0.2, note="near sheet metal, painted green", **_P)
M("IW_Bldg_RoofPlaster", (0.74, 0.73, 0.69), None, None, 0.06, finish="render", note="white lime under the ridge of tile roofs (面戸漆喰)")
M("IW_Bldg_RoofCapSteel", (0.30, 0.29, 0.28), None, None, 0.35, 0.2, finish="steel_paint", note="folded ridge caps, drip edges and verge trims")
M("IW_Bldg_RoofCapBrown", (0.38, 0.30, 0.25), None, None, 0.35, 0.2, finish="steel_paint")

NEAR = {"IW_Roof_TileGrey": "IW_Roof_JGrey", "IW_Roof_TileDark": "IW_Roof_JDark", "IW_Roof_TileBlue": "IW_Roof_JBlue", "IW_Roof_MetalDark": "IW_Roof_PDark",
        "IW_Roof_Galvalume": "IW_Roof_PGalvalume", "IW_Roof_MetalRed": "IW_Roof_PRed", "IW_Roof_MetalBlue": "IW_Roof_PBlue", "IW_Roof_TileBrown": "IW_Roof_JBrown", "IW_Roof_TileGreen": "IW_Roof_JGreen", "IW_Roof_STileOrange": "IW_Roof_JOrange",
        "IW_Roof_STileBrown": "IW_Roof_JTerra"}
ROOF_STYLE = {"IW_Roof_TileGrey": "jtile", "IW_Roof_TileDark": "jtile", "IW_Roof_TileBlue": "jtile", "IW_Roof_JGrey": "jtile", "IW_Roof_JDark": "jtile",
              "IW_Roof_JBlue": "jtile", "IW_Roof_JBrown": "jtile", "IW_Roof_JGreen": "jtile", "IW_Roof_JOrange": "jtile", "IW_Roof_JTerra": "jtile",
              "IW_Roof_TileBrown": "jtile", "IW_Roof_TileGreen": "jtile", "IW_Roof_STileOrange": "jtile", "IW_Roof_STileBrown": "jtile",
              "IW_Roof_FTileDark": "ftile", "IW_Roof_FTileBrown": "ftile",
              "IW_Roof_SlateGrey": "slate", "IW_Roof_SlateDark": "slate", "IW_Roof_SlateBrown": "slate", "IW_Roof_SlateGreen": "slate"}      # all others: metal

GLAZED = ("IW_Roof_JBlue", "IW_Roof_JBrown", "IW_Roof_JGreen")

# ------------------------------------------------------------------------------------------------ the pantile [3.1]
JP, JC = 0.265, 0.235                   # working width, working length
# height of the tile's face over its trough, across the tile: six flats of the maker's section (narrow crest, wide trough; no neighbours differ by over 35 degrees,
# so that IwLightmapUv keeps a slope in one chart). The picture bldg_tex/roofs.py holds the difference to the true curve in its normals: keep both alike.
JX = (0.0, 0.035, 0.057, 0.100, 0.150, 0.205, 0.265)
JH = (0.027, 0.0395, 0.037, 0.010, 0.0, 0.006, 0.027)
SX = JX                                 # S-shaped tiles (スペイン瓦, 1980 to 2000): one broad round roll and a flat pan, the same columns
SH = (0.004, 0.041, 0.053, 0.054, 0.024, 0.0, 0.004)
WAVES = {"J": (JX, JH), "S": (SX, SH)}
JB, JT = 0.015, 0.014                   # trough over the boarding; thickness of a tile = step of a course
SLOTS, ROWS = 16, 8                     # the atlas: columns of tiles side by side, courses above each other (repeats upwards only)
CLEAN, WORN, MOSS, FACE, NOSHI, CAP, DARK = (0, 1, 2, 3), (4, 5, 6, 7, 8), (9, 10, 11), 12, 13, 14, 15


def _wave(H, x):
    """Height of the profile H at x metres across a tile of the nominal width."""
    for i in range(6):
        if x <= H[0][i + 1] or i == 5:
            return H[1][i] + (H[1][i + 1] - H[1][i]) * (x - H[0][i]) / (H[0][i + 1] - H[0][i])


def juv(slot, x, v):
    """uv in the atlas of the pantiles: x = 0..1 across the column, v in courses."""
    return ((slot + 0.012 + 0.976 * min(1.0, max(0.0, x))) / SLOTS, v / ROWS)


# ------------------------------------------------------------------------------------------------ planes
class Slope:
    """A roof plane: the eave line runs through o (3D) along the unit vector e (2D), the plane rises to the left of it with `tan`. Its own coordinates: u along the
    eave, w up the slope measured in the plan, h off the plane. h = 0 is the top of the boarding."""

    def __init__(self, o, e, tan):
        self.o, self.e, self.g, self.tan = o, e, (-e[1], e[0]), tan
        self.k = math.sqrt(1 + tan * tan)                                       # metres along the slope per metre in the plan
        self.n = (-self.g[0] * tan / self.k, -self.g[1] * tan / self.k, 1 / self.k)
        self.s = (self.g[0] / self.k, self.g[1] / self.k, tan / self.k)
        self.e3 = (e[0], e[1], 0.0)
        self.dip = None                                                         # old roofs: how much lower the plane has settled at (x, y, w)

    def P(self, u, w, h=0.0):
        o, e, g, n = self.o, self.e, self.g, self.n
        x, y = o[0] + e[0] * u + g[0] * w, o[1] + e[1] * u + g[1] * w
        return (x + n[0] * h, y + n[1] * h, o[2] + self.tan * w + n[2] * h - (self.dip(x, y, w) if self.dip else 0.0))

    def uw(self, x, y):
        dx, dy = x - self.o[0], y - self.o[1]
        return dx * self.e[0] + dy * self.e[1], dx * self.g[0] + dy * self.g[1]

    def z(self, x, y):
        return self.o[2] + self.tan * self.uw(x, y)[1]


def clip2(poly, a, b, c):
    """The part of a convex 2D polygon where a x + b y + c >= 0."""
    out, n = [], len(poly)
    for i in range(n):
        p, q = poly[i], poly[(i + 1) % n]
        fp, fq = a * p[0] + b * p[1] + c, a * q[0] + b * q[1] + c
        if fp >= -1e-9:
            out.append(p)
        if (fp > 1e-9 and fq < -1e-9) or (fp < -1e-9 and fq > 1e-9):
            t = fp / (fp - fq)
            out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    return out if area2(out) > 1e-7 else []


def area2(p):
    return 0.5 * sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p))) if len(p) > 2 else 0.0


def cross_u(poly, w):
    """[u0, u1] where the line w = const crosses a convex polygon, or None."""
    us, n = [], len(poly)
    for i in range(n):
        (u0, w0), (u1, w1) = poly[i], poly[(i + 1) % n]
        if abs(w0 - w) < 1e-7:
            us.append(u0)
        if (w0 - w) * (w1 - w) < 0:
            us.append(u0 + (u1 - u0) * (w - w0) / (w1 - w0))
    return (min(us), max(us)) if len(us) > 1 and max(us) - min(us) > 1e-4 else None


# ------------------------------------------------------------------------------------------------ covers
def column_slots(age, north):
    """The columns of the atlas a slope may use: new roofs clean ones, old ones worn, north slopes of old ones with moss."""
    if age < 0.25:
        return CLEAN
    if age < 0.6:
        return CLEAN + WORN[:3] if not north else WORN
    return WORN if not north else WORN[2:] + MOSS


def pantiles(mb, S, polys, mat, r, age=0.5, north=False, phase=0.0, pitch=JP, steps=0, lift=0.0, outs=None, H=(JX, JH)):
    """Pantiles over the convex polygons `polys` (u, w) of slope S. steps = courses from the eave on that are single stepped tiles, the rest runs up as rolls.
    outs = how far the eave tile of each column stands out (the same dict goes to eave_tiles, so that no slit opens between top and front). Returns the place in the picture
    of every column."""
    f = pitch / JP
    slots = column_slots(age, north)
    u0 = min(p[0] for q in polys for p in q); u1 = max(p[0] for q in polys for p in q)
    slip = 0.0 if age < 0.3 else 0.005 * age
    pick = {}
    for k in range(int(math.floor((u0 - phase) / pitch + 1e-6)), int(math.ceil((u1 - phase) / pitch - 1e-6))):
        x0 = phase + k * pitch
        pick[k] = (r.choice(slots), r.randrange(ROWS))
        one = [(r.choice(slots), r.randrange(ROWS), r.uniform(-slip, slip), r.uniform(-0.3, 1.0) * slip * 0.5) for _ in range(steps)]
        ws = steps * JC / S.k
        for q in polys:
            col = clip2(clip2(q, 1, 0, -x0), -1, 0, x0 + pitch)
            if col and outs is not None:
                col = clip2(col, 0, 1, outs.get(k, 0.0) / S.k)
            if not col:
                continue
            top = clip2(col, 0, 1, -ws) if steps else col
            for i in range(6):
                a, b = x0 + H[0][i] * f, x0 + H[0][i + 1] * f

                def lay(piece, h0, slot, row, wj=0.0, tilt=0.0):
                    pts, uv = [], []
                    for u, w in piece:
                        t = (u - a) / (b - a)
                        v = w * S.k
                        pts.append(S.P(u, w, JB + h0 + H[1][i] + (H[1][i + 1] - H[1][i]) * t - tilt * (v - wj)))
                        uv.append(juv(slot, (H[0][i] + (H[0][i + 1] - H[0][i]) * t) / JP, v / JC + row))
                    mb.poly(pts, mat, uv)
                if top:
                    s_ = clip2(clip2(top, 1, 0, -a), -1, 0, b)
                    if s_:
                        lay(s_, lift if not steps else JT * 0.9, *pick[k])
                for j, (slot, row, dv, dh) in enumerate(one):
                    v0, v1 = j * JC + (dv if j else 0.0), (j + 1) * JC + 0.012
                    s_ = clip2(clip2(clip2(clip2(col, 1, 0, -a), -1, 0, b), 0, 1, -v0 / S.k if j else 1.0), 0, -1, v1 / S.k)
                    if not s_:
                        continue
                    lay(s_, JT + dh, slot, row - j, v0, JT / JC)
                    if j:                                                       # the front edge of the tile: the dark line of the course
                        riser(mb, S, col, a, b, v0 / S.k, JB + H[1][i], JB + H[1][i + 1], JT + dh + 0.001, mat, slot, H[0][i] / JP, H[0][i + 1] / JP)
            if steps and top:                                                   # end of the steps: the rolls begin a tile's thickness higher
                for i in range(6):
                    riser(mb, S, col, x0 + H[0][i] * f, x0 + H[0][i + 1] * f, ws, JB + H[1][i], JB + H[1][i + 1], JT * 0.9, mat, pick[k][0], H[0][i] / JP, H[0][i + 1] / JP)
    return pick


def riser(mb, S, poly, a, b, w, ha, hb, t, mat, slot, xa, xb):
    """Front edge of a tile between a and b at w: t high on the heights ha, hb."""
    c = cross_u(poly, w)
    if not c:
        return
    p, q = max(a, c[0]), min(b, c[1])
    if q - p < 1e-4:
        return
    hp, hq = ha + (hb - ha) * (p - a) / (b - a), ha + (hb - ha) * (q - a) / (b - a)
    x = [xa + (xb - xa) * (z - a) / (b - a) for z in (p, q)]
    mb.poly_n([S.P(p, w, hp - 0.004), S.P(q, w, hq - 0.004), S.P(q, w, hq + t), S.P(p, w, hp + t)], mul(S.s, -1), mat,
              [juv(slot, x[0], 0.985), juv(slot, x[1], 0.985), juv(slot, x[1], 1.10), juv(slot, x[0], 1.10)])       # the dark line of the lap below, tile above


def eave_outs(r, age):
    """How far each eave tile stands out of the line, 4 to 14 mm: a dict that draws when it is asked."""
    class Outs(dict):
        def get(self, k, d=None):
            if k not in self:
                self[k] = 0.004 + r.random() * (0.002 + 0.006 * age)
            return self[k]
    return Outs()


def eave_tiles(mb, S, ua, ub, mat, r, age, phase, pitch, lift, outs, drop=0.024, H=(JX, JH)):
    """The front faces of the eave row (万十軒瓦) from ua to ub: the wave above, a straight lower edge `drop` under the boarding, a hairline between tiles, each a
    little out of line on old roofs."""
    f = pitch / JP
    for k in range(int(math.floor((ua - phase) / pitch + 1e-6)), int(math.ceil((ub - phase) / pitch - 1e-6))):
        x0 = phase + k * pitch
        out = outs.get(k); low = drop + r.uniform(0, 0.003) * (age > 0.4)
        row, w = r.randrange(ROWS), -out / S.k
        lo, hi = max(ua, x0 + 0.0012), min(ub, x0 + pitch - 0.0012)
        if hi - lo < 0.01:
            continue
        xs = [lo] + [x0 + x * f for x in H[0][1:-1] if lo + 1e-4 < x0 + x * f < hi - 1e-4] + [hi]
        hs = [JB + lift + _wave(H, (z - x0) / f) for z in xs]
        top = [(S.P(z, w, h), juv(FACE, (z - x0) / pitch, row + 0.02 + (h + low) * 8)) for z, h in zip(xs, hs)]
        bl, br = [(S.P(z, w, -low), juv(FACE, (z - x0) / pitch, row + 0.02)) for z in (lo, hi)]
        m = hs.index(min(hs))                                                   # one face in triangles round its lowest point: 7 instead of 12
        for t in [(bl, top[i], top[i + 1]) for i in range(m)] + [(br, top[i], top[i + 1]) for i in range(m, len(top) - 1)] + [(bl, br, top[m])]:
            mb.poly_n([q[0] for q in t], mul(S.s, -1), mat, [q[1] for q in t])
        if hi - x0 > pitch - 0.01 and hi < ub - 0.01:                           # behind the hairline to the next tile: dark, not the daylight under the roof
            mb.poly_n([S.P(hi - 0.006, 0.0, -low), S.P(hi + 0.008, 0.0, -low), S.P(hi + 0.008, 0.0, JB + lift + 0.026), S.P(hi - 0.006, 0.0, JB + lift + 0.024)], mul(S.s, -1), mat,
                      [juv(DARK, 0.1, 0.1), juv(DARK, 0.2, 0.1), juv(DARK, 0.2, 0.4), juv(DARK, 0.1, 0.4)])
        mb.poly_n([S.P(lo, w, -low), S.P(hi, w, -low), S.P(hi, w + 0.022, -low), S.P(lo, w + 0.022, -low)], mul(S.n, -1), mat,
                  [juv(DARK, 0.1, 0.1), juv(DARK, 0.9, 0.1), juv(DARK, 0.9, 0.2), juv(DARK, 0.1, 0.2)])


def verge_tiles(mb, S, u, side, w0, w1, mat, r, age, north=False, lift=0.0):
    """The verge as a stair of single tiles (袖瓦): one flap per course, hanging 105 mm over the barge board, its lower end standing out a little more than the upper end
    of the next. side = +1: the verge is at the right end of the eave (u grows outwards)."""
    slots = column_slots(age, north)
    j, L = 0, (w1 - w0) * S.k
    n = max(1, int(math.ceil(L / JC - 0.25)))
    out = mul(S.e3, side)
    while j < n:
        v0, v1 = j * JC, min(L, (j + 1) * JC + 0.016)
        a, b = w0 + v0 / S.k, w0 + v1 / S.k
        d0, d1 = 0.022 + r.random() * 0.005 * age, 0.010                        # how far the flap stands out at its lower and upper end
        t0, t1, dn = JB + lift + 0.052, JB + lift + 0.036, -0.105 - r.random() * 0.005 * age
        db = dn + 0.005                                                         # the lower end of a flap hangs deeper than the upper end of the next: no two in one plane
        slot, row = r.choice(slots), r.randrange(ROWS)

        def uv(p, q):
            return juv(slot, p, row + q)
        A = [S.P(u + side * d0, a, dn), S.P(u + side * d1, b, db), S.P(u + side * d1, b, t1), S.P(u + side * d0, a, t0)]
        mb.poly_n(A, out, mat, [uv(0.45, 0.1), uv(0.45, 0.9), uv(0.95, 0.9), uv(0.95, 0.1)])
        wl = 0.062                                                              # the raised lip on the top
        mb.poly_n([A[3], A[2], S.P(u - side * wl, b, t1 - 0.012), S.P(u - side * wl, a, t0 - 0.012)], S.n, mat, [uv(0.2, 0.1), uv(0.2, 0.9), uv(0.45, 0.9), uv(0.45, 0.1)])
        mb.poly_n([S.P(u - side * wl, a, t0 - 0.045), S.P(u - side * wl, a, t0 - 0.012), S.P(u, a, t0 - 0.002), S.P(u, a, t0 - 0.045)], mul(S.s, -1), mat,
                  [juv(FACE, 0.2, row + 0.1), juv(FACE, 0.2, row + 0.5), juv(FACE, 0.5, row + 0.5), juv(FACE, 0.5, row + 0.1)])          # front of the lip
        mb.poly_n([A[0], A[3], S.P(u, a, t0), S.P(u, a, dn)], mul(S.s, -1), mat, [juv(FACE, 0.9, row), juv(FACE, 0.9, row + 0.6), juv(FACE, 0.98, row + 0.6), juv(FACE, 0.98, row)])
        mb.poly_n([A[0], A[1], S.P(u - side * 0.004, b, db), S.P(u - side * 0.004, a, dn)], mul(S.n, -1), mat, [juv(DARK, 0.1, 0.1), juv(DARK, 0.1, 0.9), juv(DARK, 0.3, 0.9), juv(DARK, 0.3, 0.1)])
        mb.poly_n([S.P(u - side * wl, a, t0 - 0.012), S.P(u - side * wl, b, t1 - 0.012), S.P(u - side * wl, b, JB), S.P(u - side * wl, a, JB)], mul(out, -1), mat,
                  [uv(0.1, 0.1), uv(0.1, 0.9), uv(0.2, 0.9), uv(0.2, 0.1)])
        j += 1


def flat_courses(mb, S, polys, mat, r, course, rows, width, across, step=0.0, h0=0.012, own_rows=None):
    """Flat covers in courses (slates, flat tiles): one strip per course that takes a random row of the picture, so that nothing repeats up the slope. The picture holds
    `rows` courses and `across` metres of pieces `width` wide; its uv are metres (the tiling of the material scales them). step: each course stands proud by so much.
    own_rows(j) = the rows course j may take."""
    lo = min(p[1] for q in polys for p in q) * S.k; hi = max(p[1] for q in polys for p in q) * S.k
    for j in range(int(math.floor(lo / course + 1e-6)), int(math.ceil(hi / course - 1e-6))):
        v0, v1 = j * course, (j + 1) * course
        row = r.choice(own_rows(j)) if own_rows else r.randrange(rows)
        row -= (row - j) % 2                                                    # odd courses keep their half shift: the picture staggers row by row
        row %= rows
        du = r.randrange(int(round(across / width))) * width
        for q in polys:
            s_ = clip2(clip2(q, 0, 1, -v0 / S.k), 0, -1, v1 / S.k)
            if not s_:
                continue
            uv = [(u + du, (row - j) * course + w * S.k) for u, w in s_]
            mb.poly([S.P(u, w, h0 + step * (1 - (w * S.k - v0) / course)) for u, w in s_], mat, uv)
            if step:
                c = cross_u(q, v0 / S.k)
                if c and v0 > 0.01:                                             # (the eave has its own front face)
                    mb.poly_n([S.P(c[0], v0 / S.k, h0), S.P(c[1], v0 / S.k, h0), S.P(c[1], v0 / S.k, h0 + step), S.P(c[0], v0 / S.k, h0 + step)], mul(S.s, -1), mat,
                              [(c[0] + du, row * course), (c[1] + du, row * course), (c[1] + du, row * course + 0.012), (c[0] + du, row * course + 0.012)])


PANS, PAN_ROW = 6, 4.0                   # the picture of the sheets: six pans side by side, 4 m of slope


def sheets(mb, S, polys, mat, r, kind="seam", phase=0.0, age=0.3, pitch=None, over=0.3):
    """Sheet metal: "seam" = standing seams (立平, 355 mm), "bar" = battens (瓦棒, 418 mm), "fold" = folded plate (折板, 200 mm, 88 deep), "wave" = corrugated (大波, 76 mm).
    Each pan takes a pan of the picture of its own. [3.4]"""
    pitch = pitch or {"seam": 0.355, "bar": 0.418, "fold": 0.200, "wave": 0.0762}[kind]
    prof = {"fold": ((0.0, 0.0), (0.045, 0.0), (0.090, 0.088), (0.155, 0.088), (0.200, 0.0)),
            "wave": ((0.0, 0.0), (0.019, 0.009), (0.038, 0.018), (0.057, 0.009), (0.0762, 0.0))}.get(kind)
    u0 = min(p[0] for q in polys for p in q); u1 = max(p[0] for q in polys for p in q)
    lo = min(p[1] for q in polys for p in q)
    broad = {"fold": 3, "wave": 10}.get(kind, 1)                                # how many folds one sheet has
    pan, dv = 0, 0.0
    pans = (0, 1, 2) if age < 0.35 else (0, 1, 2, 3, 4, 3) if age < 0.65 else (1, 3, 4, 3, 4, 5)       # clean, streaked, rusty
    for k in range(int(math.floor((u0 - phase) / pitch + 1e-6)), int(math.ceil((u1 - phase) / pitch - 1e-6))):
        x0 = phase + k * pitch
        if k % broad == 0 or k == int(math.floor((u0 - phase) / pitch + 1e-6)):
            pan, dv = r.choice(pans), r.random() * 0.5
        for q in polys:
            col = clip2(clip2(q, 1, 0, -x0), -1, 0, x0 + pitch)
            if not col:
                continue

            def uv(u, w):
                t = ((u - x0) / pitch + k % broad) / broad
                return ((pan + 0.01 + 0.98 * t) / PANS, (w * S.k) / PAN_ROW + dv)
            if prof:
                for (xa, ha), (xb, hb) in zip(prof[:-1], prof[1:]):
                    s_ = clip2(clip2(col, 1, 0, -(x0 + xa)), -1, 0, x0 + xb)
                    if s_:
                        top = [S.P(u, w, 0.01 + ha + (hb - ha) * (u - x0 - xa) / (xb - xa)) for u, w in s_]
                        mb.poly(top, mat, [uv(u, w) for u, w in s_])
                        un = clip2(s_, 0, -1, lo + over)                        # seen from below as far as the eave stands out
                        if un:
                            mb.poly([S.P(u, w, 0.007 + ha + (hb - ha) * (u - x0 - xa) / (xb - xa)) for u, w in un][::-1], mat, [uv(u, w) for u, w in un][::-1])
                continue
            mb.poly([S.P(u, w, 0.01) for u, w in col], mat, [uv(u, w) for u, w in col])
            # the seam or batten on the left border of the pan
            w_, h_ = (0.047, 0.040) if kind == "bar" else (0.014, 0.026)
            a, b = x0 - w_ / 2, x0 + w_ / 2
            if a < u0 + 0.02 or b > u1 - 0.02:
                continue
            lin = clip2(clip2(q, 1, 0, -a), -1, 0, b)
            if not lin:
                continue
            wa, wb = [min(p[1] for p in lin), max(p[1] for p in lin)], None
            ends = []
            for uu in (a, b):
                ws = [p[1] for p in lin if abs(p[0] - uu) < 1e-6]
                ends.append((min(ws), max(ws)) if ws else (wa[0], wa[1]))
            (a0, a1), (b0, b1) = ends
            t = 0.01
            A0, A1, B0, B1 = (a, a0), (a, a1), (b, b0), (b, b1)

            def UV(x, w):
                return ((pan + x) / PANS, w * S.k / PAN_ROW + dv)
            hi = [S.P(*A0, t + h_), S.P(*B0, t + h_), S.P(*B1, t + h_), S.P(*A1, t + h_)]
            mb.poly_n(hi, S.n, mat, [UV(0.3, a0), UV(0.42, b0), UV(0.42, b1), UV(0.3, a1)])
            mb.poly_n([S.P(*A0, t), S.P(*A1, t), S.P(*A1, t + h_), S.P(*A0, t + h_)], mul(S.e3, -1), mat, [UV(0.2, a0), UV(0.2, a1), UV(0.3, a1), UV(0.3, a0)])
            mb.poly_n([S.P(*B0, t), S.P(*B1, t), S.P(*B1, t + h_), S.P(*B0, t + h_)], S.e3, mat, [UV(0.5, b0), UV(0.5, b1), UV(0.6, b1), UV(0.6, b0)])
            mb.poly_n([S.P(*A0, t - 0.02), S.P(*B0, t - 0.02), S.P(*B0, t + h_), S.P(*A0, t + h_)], mul(S.s, -1), mat, [UV(0.3, a0), UV(0.42, a0), UV(0.42, a0 + 0.04), UV(0.3, a0 + 0.04)])


# ------------------------------------------------------------------------------------------------ lines
def upward(dn):
    """Unit vector square to the direction dn in its upright plane, pointing up."""
    up = norm(cross(cross(dn, Z), dn))
    return up if up[2] > 0 else mul(up, -1)


def bar_along(mb, a, b, side, up, x0, x1, y0, y1, mat, uv=None, skip="", ends=""):
    """Prism from a to b with the section [x0, x1] x [y0, y1] in (side, up). uv(t, k) = coordinates at t metres along, k = 0..1 across a face; faces to leave out in
    skip: t(op) b(ottom) l(eft) r(ight); faces at the ends: a, b in ends."""
    dn = norm(sub(b, a)); L = math.sqrt(dot(sub(b, a), sub(b, a)))

    def P(q, x, y):
        return add(add(q, mul(side, x)), mul(up, y))
    faces = {"t": ((x0, y1), (x1, y1), up), "b": ((x0, y0), (x1, y0), mul(up, -1)), "l": ((x0, y0), (x0, y1), mul(side, -1)), "r": ((x1, y0), (x1, y1), side)}
    for k, (p, q, n) in faces.items():
        if k not in skip:
            mb.poly_n([P(a, *p), P(b, *p), P(b, *q), P(a, *q)], n, mat, [uv(0, 0), uv(L, 0), uv(L, 1), uv(0, 1)] if uv else None)
    for k, q, n in (("a", a, mul(dn, -1)), ("b", b, dn)):
        if k in ends:
            mb.poly_n([P(q, x0, y0), P(q, x1, y0), P(q, x1, y1), P(q, x0, y1)], n, mat, [uv(0, 0), uv(0.05, 0), uv(0.05, 1), uv(0, 1)] if uv else None)


def tile_ridge(mb, a, b, mat, r, age, layers=3, w0=0.225, cap=0.082, tan=0.4, ends="ab", rise=0.0):
    """Ridge or hip of a tile roof from a to b (points of the plane): white lime in the hollows of the tiles, `layers` of flat のし tiles whose mortar stands back 28 mm, so that
    each has a black line under it, and round caps with a collar at every joint (the collars are in the picture). `rise` = how much higher than the plane's line it sits."""
    dn = norm(sub(b, a)); up = upward(dn); side = norm(cross(dn, up)); L = math.sqrt(dot(sub(b, a), sub(b, a)))
    if L < 0.05:
        return 0.0
    row = r.randrange(ROWS)

    def uv(slot, x0, x1, off=0.0):
        return lambda t, k: juv(slot, x0 + (x1 - x0) * k, (t + off) / 0.265 + row)
    z = JB + 0.030 + rise
    hb = w0 / 2
    bar_along(mb, a, b, side, up, -hb + 0.030, hb - 0.030, z - 0.05 - hb * tan, z, "IW_Bldg_RoofPlaster", skip="tb", ends=ends)
    for j in range(layers):
        hw = hb - 0.007 * j
        bar_along(mb, a, b, side, up, -hw, hw, z, z + 0.018, mat, uv(NOSHI, 0.04 + 0.30 * (j % 3), 0.30 + 0.30 * (j % 3), 0.13 * (j % 2)), skip="t" if j == 0 and layers > 1 else "", ends=ends)
        z += 0.018
        if j < layers - 1 or cap:
            bar_along(mb, a, b, side, up, -hw + 0.028, hw - 0.028, z, z + 0.012, mat, uv(DARK, 0.1, 0.4), skip="tb", ends=ends)
            z += 0.012
    n = 6                                                                       # the round cap
    ring = [(-math.cos(math.pi * i / n) * cap, math.sin(math.pi * i / n) * cap * 0.92) for i in range(n + 1)]
    for i in range(n):
        (x0, y0), (x1, y1) = ring[i], ring[i + 1]
        p = [add(add(q, mul(side, x)), mul(up, z + y)) for q, x, y in ((a, x0, y0), (b, x0, y0), (b, x1, y1), (a, x1, y1))]
        f = uv(CAP, 0.0, 1.0)
        mb.poly_n(p, norm(add(mul(side, (x0 + x1) / 2), mul(up, (y0 + y1) / 2))), mat, [f(0, i / n), f(L, i / n), f(L, (i + 1) / n), f(0, (i + 1) / n)])
    for k, q, nn in (("a", a, mul(dn, -1)), ("b", b, dn)):
        if k in ends:
            mb.poly_n([add(add(q, mul(side, x)), mul(up, z + y)) for x, y in ring], nn, mat, [juv(FACE, 0.5 + x * 3, row + 0.1 + y * 3) for x, y in ring])
    return z + cap * 0.92


def metal_ridge(mb, a, b, mat, tan, det=None, w=0.105, box=0.032, ends="ab", lift=0.012):
    """Ridge or hip cap of slate and metal roofs: folded sheet, a flap on each slope and a flat box over the batten, laps every 1.8 m. [3.3]"""
    dn = norm(sub(b, a)); up = upward(dn); side = norm(cross(dn, up)); L = math.sqrt(dot(sub(b, a), sub(b, a)))
    if L < 0.05:
        return
    sec = [(-w, lift - w * tan), (-0.052, lift - 0.052 * tan + 0.004), (-0.046, lift + box), (0.046, lift + box), (0.052, lift - 0.052 * tan + 0.004), (w, lift - w * tan)]

    def P(q, p, d=0.0):
        return add(add(q, mul(side, p[0] * (1 + d))), mul(up, p[1] + d * 0.05))
    for i in range(5):
        p, q = sec[i], sec[i + 1]
        nn = norm(add(mul(side, -(q[1] - p[1])), mul(up, q[0] - p[0])))
        mb.poly_n([P(a, p), P(b, p), P(b, q), P(a, q)], nn, mat)
    for s_, i in ((-1, 0), (1, 5)):                                             # the turned-down edge of the flaps
        p = sec[i]; q = (p[0], p[1] - max(0.018, lift + 0.004))
        mb.poly_n([P(a, q), P(b, q), P(b, p), P(a, p)], mul(side, s_), mat)
    for k, q, nn in (("a", a, mul(dn, -1)), ("b", b, dn)):
        if k in ends:
            mb.poly_n([P(q, p) for p in sec], nn, mat)
    if det is not None:                                                         # laps: a second sheet over the first, 60 mm wide
        for j in range(1, int(L / 1.82) + 1):
            c = add(a, mul(dn, j * 1.82)); c2 = add(c, mul(dn, 0.05))
            if j * 1.82 > L - 0.2:
                break
            for i in range(5):
                p, q = sec[i], sec[i + 1]
                nn = norm(add(mul(side, -(q[1] - p[1])), mul(up, q[0] - p[0])))
                o = mul(nn, 0.0035)
                det.poly_n([add(P(c, p), o), add(P(c2, p), o), add(P(c2, q), o), add(P(c, q), o)], nn, mat)


def end_tile(mb, p, out, size, mat, r, kind=None):
    """鬼瓦: the plaque that closes a ridge, `size` high, its foot at p, facing `out` (level). Three designs: scrolls on both sides, a plain arch, a stepped shoulder.
    Relief: a raised rim and a round boss, so that it reads as an ornament in side light and as a notched outline against the sky."""
    kind = kind or r.choice(("scroll", "scroll", "arch", "step"))
    o = norm((out[0], out[1], 0.0)); side = norm(cross(Z, o))
    half = {"scroll": [(0.0, 1.0), (0.13, 0.98), (0.24, 0.88), (0.30, 0.74), (0.31, 0.60), (0.40, 0.62), (0.50, 0.54), (0.55, 0.40), (0.50, 0.24), (0.58, 0.18), (0.62, 0.06), (0.56, -0.06)],
            "arch": [(0.0, 1.0), (0.16, 0.97), (0.30, 0.86), (0.38, 0.68), (0.42, 0.40), (0.46, -0.06)],
            "step": [(0.0, 1.0), (0.18, 0.98), (0.26, 0.90), (0.28, 0.66), (0.42, 0.60), (0.46, 0.34), (0.54, 0.28), (0.56, -0.06)]}[kind]
    line = [(x, y) for x, y in half] + [(-x, y) for x, y in half[::-1][:-1]]    # clockwise seen from the front
    th, row = 0.055, r.randrange(ROWS)

    def P(x, y, d):
        return add(add(p, mul(side, x * size)), add((0.0, 0.0, y * size), mul(o, d)))

    def uv(x, y):
        return juv(FACE, 0.5 + 0.45 * x, row + 0.45 + 0.4 * y)
    n = len(line)
    for i in range(n):
        a, b = line[i], line[(i + 1) % n]
        mb.poly_n([P(0, 0.4, 0.0), P(*a, 0.0), P(*b, 0.0)], o, mat, [uv(0, 0.4), uv(*a), uv(*b)])
        mb.poly_n([P(0, 0.4, -th), P(*a, -th), P(*b, -th)], mul(o, -1), mat, [uv(0, 0.4), uv(*a), uv(*b)])        # its back: seen over the roof from the other side
        nn = norm(add(mul(side, -(b[1] - a[1])), (0, 0, b[0] - a[0])))
        if dot(nn, add(mul(side, (a[0] + b[0]) / 2), (0, 0, (a[1] + b[1]) / 2 - 0.4))) < 0:
            nn = mul(nn, -1)
        mb.poly_n([P(*a, 0.0), P(*b, 0.0), P(*b, -th), P(*a, -th)], nn, mat, [uv(*a), uv(*b), uv(b[0] * 0.9, b[1]), uv(a[0] * 0.9, a[1])])
    # inner arch, raised, and the boss
    arch = [(-0.24, 0.10), (0.24, 0.10), (0.24, 0.52), (0.17, 0.74), (0.0, 0.84), (-0.17, 0.74), (-0.24, 0.52)]
    _raised(mb, P, arch, 0.016, o, side, mat, uv, 0.90)
    m = 8
    _raised(mb, P, [(0.13 * math.cos(2 * math.pi * i / m), 0.46 + 0.13 * math.sin(2 * math.pi * i / m)) for i in range(m)], 0.034, o, side, mat, uv, 0.55)
    if kind == "scroll":
        for sg in (-1, 1):
            _raised(mb, P, [(sg * 0.42 + 0.085 * math.cos(2 * math.pi * i / 6), 0.42 + 0.085 * math.sin(2 * math.pi * i / 6)) for i in range(6)], 0.026, o, side, mat, uv, 0.5)
            _raised(mb, P, [(sg * 0.47 + 0.07 * math.cos(2 * math.pi * i / 6), 0.10 + 0.07 * math.sin(2 * math.pi * i / 6)) for i in range(6)], 0.022, o, side, mat, uv, 0.5)


def _raised(mb, P, pts, h, o, side, mat, uv, inner):
    cx = sum(p[0] for p in pts) / len(pts); cy = sum(p[1] for p in pts) / len(pts)
    top = [(cx + (x - cx) * inner, cy + (y - cy) * inner) for x, y in pts]
    mb.poly_n([P(x, y, h) for x, y in top], o, mat, [uv(x, y) for x, y in top])
    for i in range(len(pts)):
        a, b, c, d = pts[i], pts[(i + 1) % len(pts)], top[(i + 1) % len(pts)], top[i]
        nn = norm(add(o, add(mul(side, (a[0] + b[0]) / 2 - cx), (0, 0, (a[1] + b[1]) / 2 - cy))))
        mb.poly_n([P(*a, 0.0), P(*b, 0.0), P(*c, h), P(*d, h)], nn, mat, [uv(*a), uv(*b), uv(*c), uv(*d)])
