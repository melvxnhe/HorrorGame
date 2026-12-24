"""light_build.py - the fittings of the small lamps of graphics round 2 (package P1, DECISIONS FR-292), round 3 (on house walls, FR-438) and round 4 (FR-576 to FR-582).

    /home/user/bpyvenv/bin/python Tools/world/blender/light_build.py
reads the lamps `lamp_g2_*` of the layout (Tools/world/layout/lights_r2.py), writes Assets/Iwatsuki/Art/World/Light_Fittings.fbx, the registry
Tools/world/materials/light.json and the picture of the paper (Light_Paper). The chunk casts no shadow and is lit by probes (IwWorldBuilder): the light of a
lamp sits inside its own fitting. One object per place, so that a place out of sight costs nothing.
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import streets_lib as S  # noqa: E402
import wlib  # noqa: E402
from mathutils import Vector  # noqa: E402

TEX_DIR = os.path.join(wlib.REPO, "Assets", "Iwatsuki", "Art", "Textures", "Light_Paper")
TEX = "Assets/Iwatsuki/Art/Textures/Light_Paper/Light_Paper_%s.png"
FONT = os.path.join(wlib.REPO, "Tools", "world", "textures", "fonts", "KleeOne-Regular.ttf")
JP_FONT = os.path.join(wlib.REPO, "Assets", "Game", "Fonts", "BIZUDPGothic-Bold.ttf")
PAPER, WOOD, ROOF, STONE = "IW_Light_Paper", "IW_Light_Wood", "IW_Light_WoodDark", "IW_Nature_Stone"       # the last one: nature.json
SHADE, SHADE_IN, BULB, IRON = "IW_Light_Enamel", "IW_Light_EnamelIn", "IW_Light_Bulb", "IW_Light_Iron"
DISC, DISC_EVE, HEAD, CABINET, STEEL = "IW_Light_Disc", "IW_Light_DiscEve", "IW_Light_Head", "IW_Light_Cabinet", "IW_Light_Galva"


def entry(color, smooth=0.3, metal=0.0, emission=None, emission_tex=None, albedo=None, **more):
    d = {"color": [round(c, 4) for c in color], "albedo": albedo, "normal": None, "smoothness": smooth, "metallic": metal, "emission": emission,
         "emissionTex": emission_tex, "tiling": [1.0, 1.0], "cutout": False, "night_only_emission": False}
    d.update(more)
    return d


REG = {
    PAPER: entry((1, 1, 1), 0.1, emission=[1.0, 0.70, 0.40], emission_tex=TEX % "Emission", albedo=TEX % "Color", night_emission=0.62),
    SHADE: entry((0.13, 0.20, 0.17), 0.55),
    SHADE_IN: entry((0.86, 0.84, 0.78), 0.5, emission=[0.42, 0.29, 0.16], night_emission=0.55),
    BULB: entry((1.0, 0.92, 0.78), 0.6, emission=[1.0, 0.78, 0.48]),
    IRON: entry((0.09, 0.09, 0.09), 0.35, 0.3),
    DISC: entry((0.9, 0.93, 1.0), 0.6, emission=[0.92, 0.96, 1.0], night_emission=0.75),
    DISC_EVE: entry((0.8, 0.82, 0.86), 0.6, emission=[0.92, 0.96, 1.0], night_emission=0.0),
    HEAD: entry((0.12, 0.125, 0.13), 0.45, 0.4),
    CABINET: entry((0.55, 0.57, 0.53), 0.3, 0.1),
    STEEL: entry((0.44, 0.45, 0.45), 0.35, 0.5),
    WOOD: entry((0.3, 0.22, 0.16), 0.1, albedo="Assets/Iwatsuki/Art/Textures/Nature_Bark/Nature_Bark_Color.png"),
    ROOF: entry((0.06, 0.05, 0.04), 0.05),
}


def paper_picture():
    """Two panes side by side, 128 x 160 each: plain paper, and paper with 献灯 (a lantern given to a shrine). Brighter where the bulb is behind it."""
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    import numpy as np
    W, H, k = 128, 160, 4
    rng = np.random.default_rng(29)
    yy, xx = np.mgrid[0:H, 0:W]
    glow = np.exp(-(((xx - W / 2) / 46.0) ** 2 + ((yy - H * 0.56) / 62.0) ** 2))
    fibre = np.asarray(Image.fromarray((rng.random((H // 2, W // 2)) * 255).astype("uint8")).resize((W, H), Image.BILINEAR), dtype=float) / 255.0
    text = Image.new("L", (W * k, H * k), 0)
    d = ImageDraw.Draw(text)
    f = ImageFont.truetype(FONT, 58 * k)
    for i, ch in enumerate("献灯"):
        d.text((W * k / 2, (46 + 66 * i) * k), ch, font=f, fill=255, anchor="mm", stroke_width=2 * k, stroke_fill=255)
    ink = np.asarray(text.filter(ImageFilter.GaussianBlur(1.5)).resize((W, H), Image.LANCZOS), dtype=float) / 255.0
    em, col = [], []
    for with_text in (0.0, 1.0):
        light = (0.34 + 0.66 * glow) * (0.93 + 0.07 * fibre) * (1.0 - 0.86 * ink * with_text)
        stain = 1.0 - 0.18 * np.clip((yy - H * 0.8) / (H * 0.2), 0, 1) * (0.6 + 0.4 * fibre)
        em.append(np.stack([light * stain, light * stain * (0.82 + 0.18 * glow), light * stain * (0.70 + 0.30 * glow)], -1))
        base = np.stack([0.83 * stain, 0.79 * stain, 0.69 * stain], -1) * (0.95 + 0.05 * fibre[..., None])
        col.append(base * (1.0 - 0.85 * ink * with_text)[..., None])
    os.makedirs(TEX_DIR, exist_ok=True)
    for name, img in (("Emission", em), ("Color", col)):
        a = np.clip(np.concatenate(img, 1) * 255.0, 0, 255).astype("uint8")
        Image.fromarray(a).save(os.path.join(TEX_DIR, "Light_Paper_%s.png" % name), optimize=True)


class Local:
    """Axes of a fitting: x to the right of its front, y out of its front, z up."""
    def __init__(self, x, y, z, facing):
        f = S.heading_dir(facing)
        self.o, self.f, self.r, self.rz = Vector((x, y, z)), Vector((f.x, f.y, 0)), Vector((f.y, -f.x, 0)), math.atan2(f.y, f.x) - math.pi / 2

    def __call__(self, x, y, z):
        return self.o + self.r * x + self.f * y + Vector((0, 0, z))


def bx(m, L, c, size, mat, bottom=True):
    m.box(tuple(L(*c)), size, mat, rot_z=L.rz, bottom=bottom)


def face(m, pts, mat, want, uvs=None):
    a, b, c = (Vector(p) for p in pts[:3])
    if (b - a).cross(c - b).dot(want) < 0:
        pts, uvs = list(reversed(pts)), (list(reversed(uvs)) if uvs else None)
    m.face([tuple(p) for p in pts], mat, uvs)


def votive(m, lp):
    """Wooden lantern on a post in a small stone foot, 1.6 m: light box with paper behind a thin lattice, roof of two boards."""
    x, z, y = lp["pos"][0], lp["pos"][1], lp["pos"][2]
    base = lp["base"]
    L = Local(x, y, base, lp["facing"])
    zc = z - base                                               # middle of the box over the ground
    w, h = 0.29, 0.36
    z0, z1 = zc - h / 2, zc + h / 2
    if base < 1:                                                # the upper lantern has the squared stone of the bank under it (nature_shrine.py, lampbase): a second, probe-lit stone on that lightmapped one shone (FR-581)
        bx(m, L, (0, 0, 0.0), (0.26, 0.26, 0.24), STONE)
    low = 0.05 if base < 1 else -0.14                           # let into that stone, whose top lies 0.09 m under `base`
    bx(m, L, (0, 0, (z0 + 0.03 + low) / 2), (0.095, 0.095, z0 + 0.03 - low), WOOD)
    bx(m, L, (0, 0, z0 - 0.025), (w + 0.07, w + 0.07, 0.035), WOOD)
    for sx in (-1, 1):
        for sy in (-1, 1):
            bx(m, L, (sx * (w / 2 - 0.012), sy * (w / 2 - 0.012), zc), (0.03, 0.03, h), WOOD)
    q = w / 2 - 0.016
    for k in range(4):                                          # the panes; the front one carries the word
        a = k * math.pi / 2
        c, s = round(math.cos(a)), round(math.sin(a))

        def P(u, v):
            return L(u * c + q * s, q * c - u * s, v)
        u0 = 0.5 if k == 0 else 0.0
        e = q - 0.012
        face(m, [P(-e, z0), P(e, z0), P(e, z1), P(-e, z1)], PAPER, L.r * s + L.f * c, [(u0 + 0.5, 0), (u0, 0), (u0, 1), (u0 + 0.5, 1)])      # u runs to the left of the fitting: to the right of who reads it
        if k:
            for u in (-0.045, 0.045):
                p = P(u, zc)
                m.box((p.x, p.y, p.z), (0.008 if c else 0.012, 0.012 if c else 0.008, h), WOOD, rot_z=L.rz)
        for v in (z0 + 0.006, z1 - 0.006):
            p = P(0, v)
            m.box((p.x, p.y, p.z), (w if c else 0.022, 0.022 if c else w, 0.022), WOOD, rot_z=L.rz, bottom=True)
    # roof: two boards with an overhang, ridge from side to side
    e, d, zr, ze, t = 0.27, 0.27, z1 + 0.15, z1 + 0.01, 0.022
    for s in (-1, 1):
        a, b, c, g = L(-e, s * d, ze), L(e, s * d, ze), L(e, 0, zr), L(-e, 0, zr)
        up = Vector((0, 0, t))
        nrm = Vector((0, 0, 1)) + L.f * s * 0.4
        face(m, [a + up, b + up, c + up, g + up], ROOF, nrm)
        face(m, [a, b, c, g], WOOD, -nrm)
        face(m, [a, b, b + up, a + up], ROOF, L.f * s)
        for p0, p1, sd in ((a, g, -1), (b, c, 1)):
            face(m, [p0, p1, p1 + up, p0 + up], ROOF, L.r * sd)
    for sd in (-1, 1):
        face(m, [L(sd * w / 2, -d * 0.55, ze + 0.055), L(sd * w / 2, d * 0.55, ze + 0.055), L(sd * w / 2, 0, zr)], WOOD, L.r * sd)
    bx(m, L, (0, 0, zr + 0.026), (2 * e + 0.03, 0.05, 0.03), ROOF)


def eave_bulb(m, lp):
    """A bulb under an enamel shade on a short tube, as shops and halls have under the eave."""
    x, z, y = lp["pos"][0], lp["pos"][1], lp["pos"][2]
    h = lp["hang"]
    m.cyl((x, y, z + 0.10), (x, y, z + h), 0.011, 6, IRON, cap1=False)
    m.cyl((x, y, z + h - 0.025), (x, y, z + h + 0.03), 0.045, 8, IRON, cap0=True)
    shade(m, x, y, z)


def wall_arm(m, lp):
    """The same shade on a tube that comes out of the wall in a bow: over garage doors and shop shutters."""
    x, z, y = lp["pos"][0], lp["pos"][1], lp["pos"][2]
    L = Local(x, y, 0.0, lp["facing"])
    m.tube([tuple(L(0, q, z + h)) for q, h in ((-lp["arm"], 0.16), (-lp["arm"] * 0.6, 0.27), (-0.24, 0.31), (-0.10, 0.29), (-0.02, 0.21), (0.0, 0.11))], 0.012, 7, IRON)
    bx(m, L, (0, 0.01 - lp["arm"], z + 0.16), (0.09, 0.022, 0.12), IRON)
    shade(m, x, y, z)


def board_arm(m, lp):
    """The same shade on a tube that rises from the little roof of a notice board and bends over to its face."""
    x, z, y = lp["pos"][0], lp["pos"][1], lp["pos"][2]
    L, r, t = Local(x, y, 0.0, lp["facing"]), lp["arm"], lp["top"]
    m.tube([tuple(L(0, q, h)) for q, h in ((-r, t - 0.01), (-r, z + 0.02), (-r * 0.93, z + 0.17), (-r * 0.72, z + 0.28), (-r * 0.42, z + 0.325), (-0.10, z + 0.29), (-0.02, z + 0.21), (0.0, z + 0.11))], 0.012, 7, IRON)
    bx(m, L, (0, -r, t + 0.004), (0.12, 0.10, 0.012), IRON)
    shade(m, x, y, z)


def soffit_row(m, lp):
    """Flat lamps with an opal cover in a row under the canopy of a shop, 1.24 m each; pos = middle of the row, at the underside."""
    x, z, y = lp["pos"][0], lp["pos"][1], lp["pos"][2]
    L, n = Local(x, y, 0.0, lp["facing"]), lp["count"]
    step = lp["size"][0] / n
    for k in range(n):
        a = (k - (n - 1) / 2) * step
        bx(m, L, (a, 0, z - 0.012), (1.24, 0.17, 0.024), HEAD)
        w, d, h = 0.60, 0.065, 0.052                                                        # the cover: a shallow trough, seen from the car park from the side
        top, low = [(-w, -d), (w, -d), (w, d), (-w, d)], [(-w + 0.012, -d + 0.018), (w - 0.012, -d + 0.018), (w - 0.012, d - 0.018), (-w + 0.012, d - 0.018)]
        up, lo = [L(a + p, q, z - 0.024) for p, q in top], [L(a + p, q, z - 0.024 - h) for p, q in low]
        face(m, lo, DISC, Vector((0, 0, -1)))
        for i, v in enumerate((-L.f, L.r, L.f, -L.r)):
            j = (i + 1) % 4
            face(m, [up[i], up[j], lo[j], lo[i]], DISC, v)


def wall_box(m, lp):
    """Bulkhead lamp: a flat housing on the wall with an opal cover, beside a back door or under the corridor of flats."""
    x, z, y = lp["pos"][0], lp["pos"][1], lp["pos"][2]
    L = Local(x, y, 0.0, lp["facing"])
    lens = DISC if lp["color"] == "cool" else BULB
    bx(m, L, (0, -0.040, z), (0.15, 0.040, 0.23), HEAD)
    a, b = [(-0.055, 0.095), (0.055, 0.095), (0.055, -0.095), (-0.055, -0.095)], [(-0.040, 0.075), (0.040, 0.075), (0.040, -0.080), (-0.040, -0.080)]
    back, front = [L(q, -0.020, z + h) for q, h in a], [L(q, 0.030, z + h) for q, h in b]
    face(m, front, lens, L.f)
    for i, w in enumerate((Vector((0, 0, 1)), L.r, Vector((0, 0, -1)), -L.r)):
        j = (i + 1) % 4
        face(m, [back[i], back[j], front[j], front[i]], lens, w)
    bx(m, L, (0, 0.012, z + 0.112), (0.15, 0.085, 0.012), HEAD)                             # a small roof against the rain


def shade(m, x, y, z):
    out = [(0.150, 0.0), (0.146, 0.012), (0.085, 0.052), (0.040, 0.075), (0.034, 0.125), (0.0, 0.13)]
    m.lathe((x, y, z - 0.005), out, 14, SHADE, cap_top=False)
    ins = [(0.146, 0.0), (0.082, 0.045), (0.036, 0.068)]
    rings = [[(x + r * math.cos(2 * math.pi * i / 14), y + r * math.sin(2 * math.pi * i / 14), z - 0.005 + k) for i in range(14)] for r, k in ins]
    for a, b in zip(rings, rings[1:]):
        for i in range(14):
            j = (i + 1) % 14
            mid = (Vector(a[i]) + Vector(a[j])) / 2
            face(m, [a[i], a[j], b[j], b[i]], SHADE_IN, Vector((x - mid.x, y - mid.y, -0.05)))
    m.lathe((x, y, z - 0.035), [(0.0, 0.0), (0.020, 0.006), (0.031, 0.026), (0.030, 0.045), (0.016, 0.075), (0.015, 0.10)], 9, BULB, cap_top=False)


def canopy(m, lp):
    x, z, y = lp["pos"][0], lp["pos"][1], lp["pos"][2]
    m.lathe((x, y, z), [(0.095, 0.0), (0.095, 0.135)], 14, HEAD, cap_top=False, smooth=True)
    lens = DISC if lp["kind"] == "canopy" else DISC_EVE                                     # a shallow opal bowl: seen from the side too, from the far end of the roof
    m.lathe((x, y, z - 0.034), [(0.0, 0.0), (0.050, 0.008), (0.078, 0.024), (0.084, 0.034)], 14, lens, cap_top=False, smooth=True)
    m.lathe((x, y, z - 0.002), [(0.082, 0.006), (0.095, 0.0)], 14, HEAD, cap_top=False)


def park_post(m, lp):
    """Post of a modern square: 76 mm tube, 3.6 m, a flat round head over an opal drum."""
    x, z, y = lp["pos"][0], lp["pos"][1], lp["pos"][2]
    m.cyl((x, y, -0.06), (x, y, -0.035), 0.12, 12, HEAD)
    m.cyl((x, y, -0.05), (x, y, z + 0.05), 0.038, 10, HEAD)
    bx(m, Local(x, y, 0.0, lp["facing"]), (0, 0.033, 0.55), (0.055, 0.016, 0.30), IRON)      # the door of the terminals
    m.lathe((x, y, z), [(0.27, 0.0), (0.285, 0.014), (0.275, 0.034), (0.10, 0.075), (0.0, 0.085)], 18, HEAD, cap_top=False)
    m.disc((x, y, z + 0.001), (0, 0, -1), 0.27, 18, HEAD)
    m.lathe((x, y, z - 0.075), [(0.0, 0.0), (0.135, 0.0), (0.150, 0.012), (0.155, 0.076)], 16, DISC, cap_top=False, smooth=True)      # an opal drum, not a flat ring: one sees across the square that it burns
    m.disc((x, y, z - 0.079), (0, 0, -1), 0.05, 10, HEAD)


def ground_spot(m, lp):
    """Spot on a short spike in a bed (FR-456): a tin of 11 cm with a hood, tipped at the tree. pos of the lamp = 9 cm in front of its glass, clear of the tin; `aim` = degrees over the horizon."""
    x, z, y = lp["pos"]
    e = math.radians(lp.get("aim", 62.0))
    f = S.heading_dir(lp["facing"])
    ax = Vector((f.x * math.cos(e), f.y * math.cos(e), math.sin(e)))
    glass = Vector((x, y, z)) - ax * 0.09
    back = glass - ax * 0.15
    m.cyl((back.x, back.y, -0.12), tuple(back + ax * 0.05), 0.012, 6, IRON)
    m.cyl(tuple(back), tuple(back + ax * 0.03), 0.036, 12, IRON, r1=0.055, cap0=True, cap1=False)
    m.cyl(tuple(back + ax * 0.03), tuple(glass), 0.055, 12, IRON, cap1=False)
    m.cyl(tuple(glass), tuple(glass + ax * 0.045), 0.055, 12, IRON, r1=0.064, cap1=False)                     # the hood: outside, then inside
    m.cyl(tuple(glass + ax * 0.045), tuple(glass), 0.0635, 12, IRON, r1=0.0545, cap1=False)
    m.disc(tuple(glass - ax * 0.004), tuple(ax), 0.054, 12, BULB)
    side = Vector((-f.y, f.x, 0))
    m.tube([tuple(back), tuple(back - Vector((f.x, f.y, 0)) * 0.10 - Vector((0, 0, 0.06))), (back.x - f.x * 0.22 + side.x * 0.1, back.y - f.y * 0.22 + side.y * 0.1, -0.04)], 0.006, 5, IRON)


def relay_mast(m, lp):
    """Relay cabinet of the railway on its plinth, a steel tube beside it with a small lamp that shines over the fence."""
    px, py = lp["post_pos"]
    x, z, y = lp["pos"][0], lp["pos"][1], lp["pos"][2]
    L = Local(px, py, 0.0, lp["facing"])
    m.cyl((px, py, -0.1), (px, py, z + 0.12), 0.03, 8, STEEL)
    q = L(0, 0.10, z + 0.055)
    m.box((q.x, q.y, q.z), (0.04, 0.22, 0.035), STEEL, rot_z=L.rz, bottom=True)
    q = Vector((x, y, z + 0.03))
    m.box((q.x, q.y, q.z), (0.14, 0.30, 0.05), HEAD, rot_z=L.rz, bottom=True)
    c = Local(x, y, 0.0, lp["facing"])
    # an opal bowl under the head, not a flat pane: from the road, 60 m along it, the pane showed its edge and the lit weeds below seemed to glow (FR-706)
    for x0, x1, z0, z1 in ((0.036, 0.050, -0.075, -0.055), (0.050, 0.054, -0.055, 0.030)):
        lo, hi = [[c(sx * u, sy * (u + 0.066), z + h) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for u, h in ((x0, z0), (x1, z1))]
        for k in range(4):
            n = (hi[k] + hi[(k + 1) % 4]) * 0.5 - Vector((x, y, hi[k].z))
            face(m, [lo[k], lo[(k + 1) % 4], hi[(k + 1) % 4], hi[k]], DISC, n)
        if z0 < -0.06:
            face(m, lo, DISC, Vector((0, 0, -1)))
    bx(m, L, (0.62, 0, 0.09), (0.78, 0.46, 0.34), STONE)
    bx(m, L, (0.62, 0, 0.84), (0.66, 0.36, 1.16), CABINET)
    bx(m, L, (0.62, 0.02, 1.445), (0.74, 0.46, 0.05), CABINET)
    for s in (-1, 1):                                           # the side to the street: two doors, their handles, slits for the air
        bx(m, L, (0.62 + s * 0.162, 0.183, 0.84), (0.306, 0.012, 1.08), CABINET)
        bx(m, L, (0.62 + s * 0.035, 0.196, 0.86), (0.018, 0.02, 0.12), IRON)
        for k in range(4):
            bx(m, L, (0.62 + s * 0.162, 0.190, 1.18 + 0.035 * k), (0.18, 0.006, 0.010), IRON)
    m.tube([tuple(L(0.02, 0, 0.5)), tuple(L(0.12, 0, 0.45)), tuple(L(0.30, 0, 0.42))], 0.014, 6, IRON)


BUILD = {"votive": votive, "eave_bulb": eave_bulb, "canopy": canopy, "canopy_eve": canopy, "park_post": park_post, "relay_mast": relay_mast, "wall_arm": wall_arm, "wall_box": wall_box,
         "ground_spot": ground_spot, "board_arm": board_arm, "soffit_row": soffit_row}


def place(lp):
    """Canopy lamps go in threes, every other fitting is an object of its own."""
    n = lp["id"][len("lamp_g2_"):]
    return "Light_Fittings_Canopy%d" % (int(n[7:]) // 3) if n.startswith("canopy_") else "Light_Fittings_" + "".join(p.capitalize() for p in n.split("_"))


def main():
    paper_picture()
    with open(os.path.join(wlib.MAT_DIR, "light.json"), "w", encoding="utf-8") as f:
        json.dump(REG, f, indent=1, sort_keys=True, ensure_ascii=False)
        f.write("\n")
    wlib.reset_scene()
    for n, d in {**wlib.load_material_registry()}.items():
        S.REG.setdefault(n, {**d, "_pv": tuple(d.get("color") or (0.5, 0.5, 0.5))[:3]})
    groups = {}
    for lp in wlib.load_layout()["lamps"]:
        kind = lp.get("fitting", lp["kind"])                   # `fitting`: a tin of its own round the light of another kind
        if kind in BUILD and not lp.get("bare"):
            BUILD[kind](groups.setdefault(place(lp), S.MB()), lp)
    objs = [mb.to_object(n) for n, mb in sorted(groups.items())]
    out = os.path.join(wlib.WORLD_DIR, "Light_Fittings.fbx")
    wlib.log("Light_Fittings", len(objs), "objects", S.export(objs, out), "tris")


if __name__ == "__main__":
    main()
