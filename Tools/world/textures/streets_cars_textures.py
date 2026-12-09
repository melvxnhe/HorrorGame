"""streets_cars_textures.py - procedural car textures of the vehicles owner (asset upgrade U1, 2026-12-09).

Writes (own work: numpy + Pillow, fixed seeds, deterministic):
  Assets/Iwatsuki/Art/Textures/Streets_CarDetail/Streets_CarDetail_Color.png + _Normal.png   1024 x 1024 atlas:
      wheel faces (hubcap, black / silver steel wheel), tyre sidewall and tread, plates, grilles, small lenses, chrome
  Assets/Iwatsuki/Art/Textures/Streets_CarLamps/Streets_CarLamps_Color.png + _Normal.png     512 x 512 atlas:
      headlamp units (tall-wagon projector lamp, round lamp in a square bezel), tail lamps (vertical, horizontal, truck)
  Assets/Iwatsuki/Art/Textures/Streets_CarGrime/Streets_CarGrime_Color.png   256 x 256 (round 3): body dust film, albedo of every
      IW_Car_Body* paint material (multiplied by the paint colour; white above the sills)
Rects below are UV rects (u0, v0, u1, v1), v up, read by Tools/world/blender/streets_cars.py (keep this file import-light:
Pillow and numpy are imported inside the functions).

Number plates follow RESEARCH.md 1.5: 330 x 165 mm, kei = yellow plate with black text, others = white plate with green
text; top line blank (no real office name), bottom line the never-issued kana お + centred dots and one digit ("お ・・・7"),
so no plate can match a real registration. Text: Noto Sans CJK JP (SIL OFL 1.1, /usr/share/fonts/opentype/noto/).

Run:  /home/user/bpyvenv/bin/python Tools/world/textures/streets_cars_textures.py   (a few seconds)
"""
import os

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
OUT = os.path.join(REPO, "Assets", "Iwatsuki", "Art", "Textures")
FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"

# ------------------------------------------------------------------ atlas rects (UV, v up)
DETAIL = {
    "hubcap": (0.0, 0.75, 0.25, 1.0),
    "steel_black": (0.25, 0.75, 0.5, 1.0),
    "steel_silver": (0.5, 0.75, 0.75, 1.0),
    "alloy": (0.75, 0.75, 1.0, 1.0),
    "tyre_side": (0.0, 0.6875, 0.5, 0.75),
    "tyre_tread": (0.5, 0.6875, 1.0, 0.75),
    "plate_kei": (0.0, 0.5, 0.25, 0.625),
    "plate_white": (0.25, 0.5, 0.5, 0.625),
    "grille_honey": (0.5, 0.5, 0.75, 0.625),
    "grille_slat": (0.75, 0.5, 1.0, 0.625),
    "chrome": (0.0, 0.4375, 0.125, 0.5),
    "black": (0.125, 0.4375, 0.25, 0.5),
    "amber": (0.25, 0.4375, 0.375, 0.5),
    "clear": (0.375, 0.4375, 0.5, 0.5),
    "reflector": (0.5, 0.4375, 0.625, 0.5),
    "brake_disc": (0.625, 0.4375, 0.75, 0.5),
    "metal_dark": (0.75, 0.4375, 0.875, 0.5),
    "vent": (0.875, 0.4375, 1.0, 0.5),
    # round 2: flat swatches for the merged IW_Car_Interior (seats, dash) faces; IW_Car_Trim faces use "black"
    "interior": (0.0, 0.375, 0.125, 0.4375),
    # round 3: unpainted textured bumper plastic (valances under the split bumpers)
    "plastic": (0.125, 0.375, 0.25, 0.4375),
}
LAMPS = {
    "head_tall": (0.0, 0.75, 0.5, 1.0),       # round 3: 256 x 128 (minivan, kei van)
    "head_swept": (0.0, 0.5, 0.5, 0.75),      # round 3: tall wagon, tapered lamp that wraps the corner (review U1_2 NIT V-N1)
    "head_round": (0.5, 0.75, 0.75, 1.0),     # round 2: 128 px is enough for the truck's round lamp
    "proj": (0.75, 0.75, 1.0, 1.0),           # round 2: projector lens disc (modelled projector units)
    "head_wide": (0.5, 0.5, 1.0, 0.75),       # round 2: horizontal wrapping lamp (height wagon, hatch), ~0.12 m tall
    "tail_vert": (0.0, 0.0, 0.25, 0.5),
    "tail_horiz": (0.25, 0.25, 0.75, 0.5),
    "tail_truck": (0.25, 0.0, 0.75, 0.25),
    "brake3": (0.75, 0.375, 1.0, 0.5),
    "tail_red": (0.75, 0.25, 1.0, 0.375),
    "head_clear": (0.75, 0.0, 1.0, 0.25),
}


def inset_rect(r, f=0.01):
    """UV rect shrunk by f on every side (keeps bilinear sampling inside the cell)."""
    u0, v0, u1, v1 = r
    du, dv = (u1 - u0) * f, (v1 - v0) * f
    return (u0 + du, v0 + dv, u1 - du, v1 - dv)


# ------------------------------------------------------------------ drawing
def _px(rect, n):
    u0, v0, u1, v1 = rect
    return int(round(u0 * n)), int(round((1 - v1) * n)), int(round(u1 * n)), int(round((1 - v0) * n))


def _normal_from_height(h, strength):
    import numpy as np
    gy, gx = np.gradient(h)
    nx, ny, nz = -gx * strength, gy * strength, np.ones_like(h)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    return np.stack([nx / ln, ny / ln, nz / ln], -1) * 0.5 + 0.5


def _save(name, kind, arr_or_img, n):
    import numpy as np
    from PIL import Image
    d = os.path.join(OUT, "Streets_" + name)
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, "Streets_%s_%s.png" % (name, kind))
    img = arr_or_img if isinstance(arr_or_img, Image.Image) else \
        Image.fromarray(np.clip(arr_or_img * 255 + 0.5, 0, 255).astype(np.uint8), "RGB")
    img.save(p, optimize=True)
    return os.path.relpath(p, REPO)


def detail_atlas():
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    N = 1024
    col = Image.new("RGB", (N, N), (20, 20, 22))
    hgt = Image.new("L", (N, N), 128)
    dc, dh = ImageDraw.Draw(col), ImageDraw.Draw(hgt)
    rg = np.random.default_rng(1207)

    def cell(name):
        return _px(DETAIL[name], N)

    # --- hubcap: silver dome with 8 dark slots and a centre boss
    x0, y0, x1, y1 = cell("hubcap")
    cx, cy, R = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2
    dc.rectangle((x0, y0, x1 - 1, y1 - 1), fill=(150, 152, 155))
    for k in range(40, 0, -1):     # radial shading of the dome
        r = R * k / 40
        g = int(120 + 75 * (1 - abs(k / 40 - 0.55)))
        dc.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(g, g, g + 3))
        dh.ellipse((cx - r, cy - r, cx + r, cy + r), fill=int(110 + 60 * (1 - k / 40)))
    import math
    for i in range(8):
        a = i * math.pi / 4 + 0.2
        pts = []
        for t in range(9):
            aa = a + (t / 8 - 0.5) * 0.42
            pts.append((cx + math.cos(aa) * R * 0.86, cy + math.sin(aa) * R * 0.86))
        for t in range(9):
            aa = a + (0.5 - t / 8) * 0.30
            pts.append((cx + math.cos(aa) * R * 0.55, cy + math.sin(aa) * R * 0.55))
        dc.polygon(pts, fill=(18, 18, 20))
        dh.polygon(pts, fill=40)
    dc.ellipse((cx - R * 0.2, cy - R * 0.2, cx + R * 0.2, cy + R * 0.2), fill=(205, 207, 210), outline=(90, 90, 95), width=3)
    dh.ellipse((cx - R * 0.2, cy - R * 0.2, cx + R * 0.2, cy + R * 0.2), fill=200)
    dc.ellipse((cx - R * 0.98, cy - R * 0.98, cx + R * 0.98, cy + R * 0.98), outline=(95, 96, 100), width=5)

    # --- steel wheels: disc with 4 oval holes, 4 lug nuts, small centre cap (black / silver)
    for name, base, dark in (("steel_black", (34, 34, 36), (6, 6, 7)), ("steel_silver", (160, 162, 165), (14, 14, 15))):
        x0, y0, x1, y1 = cell(name)
        cx, cy, R = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2
        dc.rectangle((x0, y0, x1 - 1, y1 - 1), fill=base)
        lighter = tuple(min(255, c + 28) for c in base)
        dc.ellipse((cx - R * 0.62, cy - R * 0.62, cx + R * 0.62, cy + R * 0.62), fill=lighter)
        dh.ellipse((cx - R * 0.62, cy - R * 0.62, cx + R * 0.62, cy + R * 0.62), fill=165)
        dc.ellipse((cx - R * 0.5, cy - R * 0.5, cx + R * 0.5, cy + R * 0.5), fill=base)
        for i in range(6):
            a = i * math.pi / 3 + math.pi / 6
            hx, hy = cx + math.cos(a) * R * 0.74, cy + math.sin(a) * R * 0.74
            dc.ellipse((hx - R * 0.11, hy - R * 0.08, hx + R * 0.11, hy + R * 0.08), fill=dark)
            dh.ellipse((hx - R * 0.11, hy - R * 0.08, hx + R * 0.11, hy + R * 0.08), fill=30)
        for i in range(4):
            a = i * math.pi / 2 + math.pi / 4
            hx, hy = cx + math.cos(a) * R * 0.3, cy + math.sin(a) * R * 0.3
            dc.ellipse((hx - R * 0.06, hy - R * 0.06, hx + R * 0.06, hy + R * 0.06), fill=(185, 185, 188), outline=dark, width=2)
            dh.ellipse((hx - R * 0.06, hy - R * 0.06, hx + R * 0.06, hy + R * 0.06), fill=210)
        dc.ellipse((cx - R * 0.17, cy - R * 0.17, cx + R * 0.17, cy + R * 0.17), fill=(120, 122, 126), outline=dark, width=3)
        dh.ellipse((cx - R * 0.17, cy - R * 0.17, cx + R * 0.17, cy + R * 0.17), fill=190)
        dc.ellipse((cx - R * 0.98, cy - R * 0.98, cx + R * 0.98, cy + R * 0.98), outline=tuple(max(0, c - 18) for c in base), width=6)

    # --- alloy face colour (the spokes are geometry): machined silver with a darker ring
    x0, y0, x1, y1 = cell("alloy")
    dc.rectangle((x0, y0, x1 - 1, y1 - 1), fill=(172, 174, 178))
    cx, cy, R = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2
    dc.ellipse((cx - R * 0.3, cy - R * 0.3, cx + R * 0.3, cy + R * 0.3), fill=(150, 152, 156))
    dc.ellipse((cx - R * 0.12, cy - R * 0.12, cx + R * 0.12, cy + R * 0.12), fill=(60, 60, 64))

    # --- tyre sidewall: dark rubber, faint rim line and a raised band (no lettering, no brand)
    x0, y0, x1, y1 = cell("tyre_side")
    for y in range(y0, y1):
        t = (y - y0) / max(1, (y1 - y0 - 1))
        g = int(22 + 8 * math.sin(t * math.pi))
        dc.line((x0, y, x1 - 1, y), fill=(g, g, g + 1))
        dh.line((x0, y, x1 - 1, y), fill=int(128 + 40 * math.sin(t * math.pi)))
    dc.line((x0, y0 + 6, x1 - 1, y0 + 6), fill=(36, 36, 37), width=2)
    # --- tyre tread: 3 circumferential grooves + lateral sipes (v across the tread)
    x0, y0, x1, y1 = cell("tyre_tread")
    dc.rectangle((x0, y0, x1 - 1, y1 - 1), fill=(26, 26, 27))
    dh.rectangle((x0, y0, x1 - 1, y1 - 1), fill=170)
    hgt_px = y1 - y0
    for fr in (0.28, 0.5, 0.72):
        yy = y0 + int(fr * hgt_px)
        dc.rectangle((x0, yy - 3, x1 - 1, yy + 3), fill=(8, 8, 8))
        dh.rectangle((x0, yy - 3, x1 - 1, yy + 3), fill=40)
    for xx in range(x0, x1, 10):
        dc.line((xx, y0, xx + 4, y0 + int(0.25 * hgt_px)), fill=(12, 12, 12), width=2)
        dc.line((xx + 5, y1 - int(0.25 * hgt_px), xx + 9, y1 - 1), fill=(12, 12, 12), width=2)
        dh.line((xx, y0, xx + 4, y0 + int(0.25 * hgt_px)), fill=60, width=2)
        dh.line((xx + 5, y1 - int(0.25 * hgt_px), xx + 9, y1 - 1), fill=60, width=2)

    # --- plates (330 x 165 mm -> 256 x 128 px): blank top line, "お ・・・7" bottom line
    fk = ImageFont.truetype(FONT, 46, index=0)
    fd = ImageFont.truetype(FONT, 58, index=0)
    for name, bg, ink in (("plate_kei", (232, 196, 38), (20, 20, 18)), ("plate_white", (236, 236, 230), (24, 84, 52))):
        x0, y0, x1, y1 = cell(name)
        dc.rectangle((x0, y0, x1 - 1, y1 - 1), fill=bg)
        dh.rectangle((x0, y0, x1 - 1, y1 - 1), fill=140)
        dc.rectangle((x0 + 3, y0 + 3, x1 - 4, y1 - 4), outline=tuple(max(0, c - 40) for c in bg), width=3)
        dh.rectangle((x0 + 3, y0 + 3, x1 - 4, y1 - 4), outline=200, width=3)
        for bx in (x0 + 62, x1 - 62):      # bolt heads 210 mm apart
            dc.ellipse((bx - 6, y0 + 10, bx + 6, y0 + 22), fill=(150, 150, 150), outline=(60, 60, 60))
            dh.ellipse((bx - 6, y0 + 10, bx + 6, y0 + 22), fill=220)
        dc.text((x0 + 12, y0 + 52), "お", font=fk, fill=ink)
        dh.text((x0 + 12, y0 + 52), "お", font=fk, fill=200)
        tx = x0 + 62
        for ch in ("・", "・", "・", "7"):      # serial: centred dots + one digit, spaced to the plate width
            dc.text((tx, y0 + 40), ch, font=fd, fill=ink)
            dh.text((tx, y0 + 40), ch, font=fd, fill=200)
            tx += 44
        # faint low-contrast strokes for the top line (no office name, no class number)
        dc.rectangle((x0 + 70, y0 + 24, x0 + 150, y0 + 30), fill=tuple(int(c * 0.82 + i * 0.18) for c, i in zip(bg, ink)))

    # --- grilles
    x0, y0, x1, y1 = cell("grille_honey")
    dc.rectangle((x0, y0, x1 - 1, y1 - 1), fill=(30, 30, 32))
    dh.rectangle((x0, y0, x1 - 1, y1 - 1), fill=180)
    for j, yy in enumerate(range(y0 + 4, y1, 14)):
        for xx in range(x0 + (j % 2) * 9, x1, 18):
            dc.polygon([(xx, yy), (xx + 7, yy - 4), (xx + 14, yy), (xx + 14, yy + 7), (xx + 7, yy + 11), (xx, yy + 7)], fill=(5, 5, 6))
            dh.polygon([(xx, yy), (xx + 7, yy - 4), (xx + 14, yy), (xx + 14, yy + 7), (xx + 7, yy + 11), (xx, yy + 7)], fill=20)
    x0, y0, x1, y1 = cell("grille_slat")
    dc.rectangle((x0, y0, x1 - 1, y1 - 1), fill=(8, 8, 9))
    dh.rectangle((x0, y0, x1 - 1, y1 - 1), fill=30)
    for yy in range(y0 + 6, y1 - 6, 22):
        for k in range(12):
            g = int(60 + 120 * (1 - abs(k - 4) / 8))
            dc.line((x0 + 4, yy + k, x1 - 5, yy + k), fill=(g, g, g + 4))
            dh.line((x0 + 4, yy + k, x1 - 5, yy + k), fill=int(140 + 80 * (1 - abs(k - 5) / 7)))

    # --- small flat swatches
    for name, c in (("chrome", (190, 192, 196)), ("black", (14, 14, 15)), ("amber", (230, 120, 20)), ("clear", (210, 214, 216)),
                    ("reflector", (150, 14, 14)), ("brake_disc", (70, 68, 66)), ("metal_dark", (52, 53, 55)),
                    ("interior", (31, 31, 32)), ("plastic", (30, 30, 32))):
        x0, y0, x1, y1 = cell(name)
        dc.rectangle((x0, y0, x1 - 1, y1 - 1), fill=c)
    x0, y0, x1, y1 = cell("chrome")
    for y in range(y0, y1):
        t = (y - y0) / (y1 - y0)
        g = int(120 + 120 * abs(math.sin(t * 3.0)))
        dc.line((x0, y, x1 - 1, y), fill=(g, g, g + 4))
    x0, y0, x1, y1 = cell("reflector")
    for yy in range(y0 + 2, y1, 8):
        for xx in range(x0 + 2, x1, 8):
            dc.rectangle((xx, yy, xx + 4, yy + 4), fill=(190, 30, 25))
            dh.rectangle((xx, yy, xx + 4, yy + 4), fill=170)
    x0, y0, x1, y1 = cell("plastic")                 # fine stipple of textured PP plastic (normal map only, colour stays dark)
    for k in range(900):
        xx, yy = x0 + int(rg.integers(0, x1 - x0)), y0 + int(rg.integers(0, y1 - y0))
        dh.ellipse((xx - 1, yy - 1, xx + 1, yy + 1), fill=int(rg.integers(90, 170)))
    x0, y0, x1, y1 = cell("vent")
    dc.rectangle((x0, y0, x1 - 1, y1 - 1), fill=(40, 40, 42))
    for yy in range(y0 + 6, y1 - 4, 10):
        dc.rectangle((x0 + 8, yy, x1 - 9, yy + 4), fill=(6, 6, 6))
        dh.rectangle((x0 + 8, yy, x1 - 9, yy + 4), fill=30)

    # light grain so flat paint-less areas are not dead flat
    arr = np.asarray(col).astype(np.float64) / 255.0
    arr *= (1.0 + rg.standard_normal((N, N, 1)) * 0.015)
    h = np.asarray(hgt.filter(ImageFilter.GaussianBlur(1.2))).astype(np.float64) / 255.0
    nrm = _normal_from_height(h, 6.0)
    return [_save("CarDetail", "Color", np.clip(arr, 0, 1), N), _save("CarDetail", "Normal", nrm, N)]


def lamp_atlas():
    import math
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter
    N = 512
    col = Image.new("RGB", (N, N), (12, 12, 13))
    hgt = Image.new("L", (N, N), 128)
    dc, dh = ImageDraw.Draw(col), ImageDraw.Draw(hgt)

    def cup(cx, cy, r, base=(222, 226, 232), dark=(120, 124, 132)):
        """Reflector cup: concentric rings bright at the rim, dark at the bulb hole; height = concave bowl."""
        for k in range(24, 0, -1):
            rr = r * k / 24
            t = k / 24
            g = tuple(int(d + (b - d) * (0.35 + 0.65 * t)) for b, d in zip(base, dark))
            dc.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=g)
            dh.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=int(60 + 130 * t))

    def head(rect, vlo, vhi, proj_u, amber=True):
        """Round 3 (review U1_2 NIT V-N1): headlamp seen through a CLEAR lens: chrome / grey reflector over the whole unit (no dark
        disc), a chrome projector bowl (the modelled projector sits in it), a fluted horizontal reflector, LED line along the
        bottom edge, amber at the outer end. vlo(u) / vhi(u) = the lens outline in the cell (the shape is mapped u along the outline,
        v over the shape height), so the features follow a tapered lamp."""
        x0, y0, x1, y1 = _px(rect, N)
        w, h = x1 - x0, y1 - y0
        X = lambda u: x0 + u * w            # noqa: E731
        Y = lambda v: y1 - v * h            # noqa: E731
        dc.rectangle((x0, y0, x1 - 1, y1 - 1), fill=(26, 26, 28))
        n = 24
        outline = [(X(i / n), Y(vhi(i / n))) for i in range(n + 1)] + [(X(1 - i / n), Y(vlo(1 - i / n))) for i in range(n + 1)]
        dc.polygon(outline, fill=(104, 108, 114))
        dh.polygon(outline, fill=120)
        m = 0.06

        def band(u, a, b):                  # v at fraction a..b of the lens height at u, inside the bezel
            lo, hi = vlo(u), vhi(u)
            lo, hi = lo + (hi - lo) * m, hi - (hi - lo) * m
            return lo + (hi - lo) * a, lo + (hi - lo) * b
        # chrome reflector body: vertical gradient, light flutes
        for i in range(w):
            u = (i + 0.5) / w
            lo, hi = band(u, 0.0, 1.0)
            for j in range(int(Y(hi)), int(Y(lo)) + 1):
                t = (Y(lo) - j) / max(1.0, Y(lo) - Y(hi))
                g = int(150 + 60 * (1 - abs(t - 0.62) * 1.6))
                if (j // 5) % 2 == 0:
                    g -= 10
                dc.point((x0 + i, j), fill=(g - 4, g, g + 6))
        # fluted horizontal reflector (outer half)
        for i in range(int(w * 0.47), int(w * 0.80)):
            u = (i + 0.5) / w
            lo, hi = band(u, 0.28, 0.78)
            g = 222 if (i // 6) % 2 == 0 else 188
            dc.line((x0 + i, Y(hi), x0 + i, Y(lo)), fill=(g - 4, g, g + 6))
            dh.line((x0 + i, Y(hi), x0 + i, Y(lo)), fill=150 if (i // 6) % 2 == 0 else 110)
        # projector bowl: bright chrome rings, centre left for the modelled projector lens
        pu = proj_u
        lo, hi = band(pu, 0.0, 1.0)
        cx, cy = X(pu), Y((lo + hi) / 2)
        R = min((Y(lo) - Y(hi)) * 0.46, w * 0.11)
        for k in range(16, 0, -1):
            rr = R * k / 16
            g = int(238 - 70 * abs(k / 16 - 0.7))
            dc.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=(g - 4, g, g + 6))
            dh.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=int(90 + 100 * k / 16))
        dc.ellipse((cx - R, cy - R, cx + R, cy + R), outline=(150, 154, 160), width=2)
        # LED line along the bottom edge
        pts = []
        for i in range(0, int(w * 0.80)):
            u = (i + 0.5) / w
            lo, hi = band(u, 0.10, 0.16)
            pts.append((x0 + i, Y(lo), Y(hi)))
        for xx, ya, yb in pts:
            dc.line((xx, yb, xx, ya), fill=(236, 240, 246))
        if amber:
            for i in range(int(w * 0.84), int(w * 0.95)):
                u = (i + 0.5) / w
                lo, hi = band(u, 0.12, 0.55)
                dc.line((x0 + i, Y(hi), x0 + i, Y(lo)), fill=(215, 120, 25))

    # --- minivan / kei van headlamp (rectangular shape: the lens fills the cell)
    head(LAMPS["head_tall"], lambda u: 0.0, lambda u: 1.0, 0.36)
    # --- tall wagon (round 3): tapered lamp, zt (0.985 inner, 0.955 outer), heights 0.13 inner / 0.20 outer -> lens outline in v
    zlo, zhi = 0.955 - 0.20, 0.985
    head(LAMPS["head_swept"], lambda u: (0.985 - 0.13 + (0.13 - 0.20 - 0.03) * u - zlo) / (zhi - zlo) + 0.0,
         lambda u: (0.985 - 0.03 * u - zlo) / (zhi - zlo), 0.30)

    # --- round lamp in a square bezel (kei truck / van)
    x0, y0, x1, y1 = _px(LAMPS["head_round"], N)
    w, h = x1 - x0, y1 - y0
    dc.rectangle((x0, y0, x1 - 1, y1 - 1), fill=(150, 152, 156))
    dc.rectangle((x0 + 10, y0 + 10, x1 - 11, y1 - 11), fill=(70, 72, 76))
    dh.rectangle((x0 + 10, y0 + 10, x1 - 11, y1 - 11), fill=90)
    cup(x0 + w * 0.5, y0 + h * 0.5, h * 0.40)
    for k in range(-3, 4):                                    # fluted lens lines
        xx = x0 + w * 0.5 + k * h * 0.1
        dc.line((xx, y0 + h * 0.18, xx, y1 - h * 0.18), fill=(205, 210, 215), width=2)

    # --- round 2: horizontal wrapping headlamp (u = inner -> outer): dark housing, chrome inner bezel, projector cup at the inner
    # third, reflector cup, LED line along the bottom, amber at the outer end
    x0, y0, x1, y1 = _px(LAMPS["head_wide"], N)
    w, h = x1 - x0, y1 - y0
    dc.rectangle((x0, y0, x1 - 1, y1 - 1), fill=(14, 14, 16))
    dc.rounded_rectangle((x0 + 4, y0 + 6, x1 - 5, y1 - 7), radius=26, fill=(120, 124, 130), outline=(52, 54, 58), width=4)
    dh.rounded_rectangle((x0 + 4, y0 + 6, x1 - 5, y1 - 7), radius=26, fill=110)
    cup(x0 + w * 0.30, y0 + h * 0.5, h * 0.30)
    # long horizontal reflector with flutes (not a second round cup: that read as goggles)
    dc.rounded_rectangle((x0 + w * 0.44, y0 + h * 0.30, x0 + w * 0.77, y0 + h * 0.68), radius=14, fill=(196, 200, 208),
                         outline=(90, 92, 98), width=3)
    dh.rounded_rectangle((x0 + w * 0.44, y0 + h * 0.30, x0 + w * 0.77, y0 + h * 0.68), radius=14, fill=80)
    for k in range(8):
        xx = x0 + w * (0.47 + 0.037 * k)
        dc.line((xx, y0 + h * 0.34, xx, y0 + h * 0.64), fill=(160, 164, 172), width=2)
    dc.rounded_rectangle((x0 + w * 0.80, y0 + h * 0.30, x0 + w * 0.95, y0 + h * 0.64), radius=8, fill=(215, 120, 25))
    dc.line((x0 + 18, y0 + h * 0.82, x0 + w * 0.78, y0 + h * 0.82), fill=(200, 205, 212), width=4)    # LED line
    # --- round 2: projector lens disc (bright centre, dark ring)
    x0, y0, x1, y1 = _px(LAMPS["proj"], N)
    cx, cy, R = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2
    dc.rectangle((x0, y0, x1 - 1, y1 - 1), fill=(160, 164, 170))
    for k in range(20, 0, -1):          # round 3: clear lens with a light chrome rim, no dark ring (review U1_2 NIT V-N1)
        rr = R * 0.95 * k / 20
        g = int(250 - 60 * (k / 20) ** 2)
        dc.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=(g - 8, g - 4, g))
    dc.ellipse((cx - R * 0.95, cy - R * 0.95, cx + R * 0.95, cy + R * 0.95), outline=(128, 132, 140), width=3)
    dh.ellipse((cx - R * 0.9, cy - R * 0.9, cx + R * 0.9, cy + R * 0.9), fill=200)

    # --- vertical tail lamp (tall wagon D-pillar): red top, clear reverse, amber indicator, red bottom
    x0, y0, x1, y1 = _px(LAMPS["tail_vert"], N)
    w, h = x1 - x0, y1 - y0
    dc.rectangle((x0, y0, x1 - 1, y1 - 1), fill=(70, 6, 6))
    segs = ((0.0, 0.42, (175, 20, 18)), (0.42, 0.58, (200, 200, 195)), (0.58, 0.74, (210, 110, 20)), (0.74, 1.0, (160, 18, 16)))
    for a, b, c in segs:
        dc.rectangle((x0 + 6, y0 + a * h + 3, x1 - 7, y0 + b * h - 3), fill=c)
        dh.rectangle((x0 + 6, y0 + a * h + 3, x1 - 7, y0 + b * h - 3), fill=170)
    for yy in range(y0 + 10, int(y0 + 0.42 * h), 14):              # LED rings
        dc.ellipse((x0 + w * 0.5 - 18, yy, x0 + w * 0.5 + 18, yy + 10), outline=(240, 60, 50), width=2)
    # --- horizontal tail lamp (minivan / hatch, wraps the corner)
    x0, y0, x1, y1 = _px(LAMPS["tail_horiz"], N)
    w, h = x1 - x0, y1 - y0
    dc.rectangle((x0, y0, x1 - 1, y1 - 1), fill=(60, 6, 6))
    for a, b, c in ((0.0, 0.55, (170, 20, 18)), (0.55, 0.75, (205, 205, 200)), (0.75, 1.0, (210, 110, 22))):
        dc.rectangle((x0 + a * w + 4, y0 + 8, x0 + b * w - 4, y1 - 9), fill=c)
        dh.rectangle((x0 + a * w + 4, y0 + 8, x0 + b * w - 4, y1 - 9), fill=170)
    for xx in range(x0 + 12, int(x0 + 0.55 * w), 16):
        dc.line((xx, y0 + 14, xx, y1 - 15), fill=(215, 40, 35), width=3)
    # --- truck combination lamp: red | amber | clear in a grey frame
    x0, y0, x1, y1 = _px(LAMPS["tail_truck"], N)
    w, h = x1 - x0, y1 - y0
    dc.rectangle((x0, y0, x1 - 1, y1 - 1), fill=(120, 122, 125))
    for a, b, c in ((0.03, 0.40, (165, 18, 16)), (0.42, 0.70, (205, 105, 20)), (0.72, 0.97, (200, 200, 196))):
        dc.rectangle((x0 + a * w, y0 + 10, x0 + b * w, y1 - 11), fill=c)
        dh.rectangle((x0 + a * w, y0 + 10, x0 + b * w, y1 - 11), fill=175)
    # --- third brake lamp, plain red, clear lens
    for name, c in (("brake3", (150, 14, 12)), ("tail_red", (165, 18, 16)), ("head_clear", (190, 196, 204))):
        x0, y0, x1, y1 = _px(LAMPS[name], N)
        dc.rectangle((x0, y0, x1 - 1, y1 - 1), fill=c)
    x0, y0, x1, y1 = _px(LAMPS["brake3"], N)
    for xx in range(x0 + 6, x1, 12):
        dc.rectangle((xx, y0 + 20, xx + 6, y1 - 20), fill=(210, 40, 35))
    h = np.asarray(hgt.filter(ImageFilter.GaussianBlur(1.0))).astype(np.float64) / 255.0
    return [_save("CarLamps", "Color", col, N), _save("CarLamps", "Normal", _normal_from_height(h, 4.0), N)]


GRIME_H, GRIME_U = 2.0, 4.0     # metres per texture height / width (streets_cars.GRIME_H / GRIME_U: body UV v = z / 2, u = (y + |x|) / 4)


def grime():
    """Round 3 (review U1_2 NIT V-N2, R1.4 dirt): body albedo shared by every IW_Car_Body* paint material (Standard: albedo x
    colour, so the colour swap stays one slot). White (x1.0) above ~0.45 m; below, a warm road-dust film down to x0.78 at the
    sills, uneven along the car, with a few faint spray streaks rising behind the wheels' height. 256 x 256, v up = height."""
    import numpy as np
    N = 256
    rg = np.random.default_rng(3107)
    z = (np.arange(N)[::-1] + 0.5) / N * GRIME_H                      # row 0 = top of the image = z 2 m
    u = (np.arange(N) + 0.5) / N
    # top of the film varies slowly along the car (0.36-0.46 m), streaks reach a little higher
    wav = 0.41 + 0.035 * np.sin(2 * np.pi * (u * 3 + 0.2)) + 0.015 * np.sin(2 * np.pi * (u * 7 + 0.6))
    streak = np.zeros(N)
    for k in range(14):
        c, wd, a = rg.uniform(0, 1), rg.uniform(0.008, 0.03), rg.uniform(0.01, 0.05)
        dd = np.minimum(np.abs(u - c), 1 - np.abs(u - c))
        streak += a * np.exp(-(dd / wd) ** 2)
    top = wav[None, :] + streak[None, :]
    t = np.clip((top - z[:, None]) / 0.30, 0.0, 1.0)                  # 0 above the film, 1 at 0.30 m below its top
    t = t * t * (3 - 2 * t)
    amt = 0.22 * t * (1.0 + rg.normal(0, 0.06, (N, N)))               # x0.78 at full film, mottled
    dirt = np.array([0.80, 0.76, 0.70])                                # warm grey-brown multiplier at full strength
    k = np.clip(amt / 0.22, 0, 1.2)[..., None]
    mul = 1.0 - k * (1.0 - dirt[None, None, :]) * (0.22 / 0.24)
    mul = np.clip(mul, 0.70, 1.0)
    return [_save("CarGrime", "Color", mul, N)], float(mul.mean()), float(mul[z < 0.5].mean())


def main():
    g, mean_all, mean_low = grime()
    print("[cars] grime multiplier mean %.3f (whole 0-2 m), %.3f below 0.5 m" % (mean_all, mean_low))
    out = detail_atlas() + lamp_atlas() + g
    print("[cars] textures written:", len(out))
    for p in out:
        print("  ", p)


if __name__ == "__main__":
    main()
