"""backdrop.py - the ring of cheap houses round the walkable town: boxes with roof shapes and a window atlas; outline parts from backdrop_kit.py.
Contracts: Design/AssetQuality/buildings/MODULES.md."""
import math
import random

import backdrop_kit

from .core import CTX, M, T, Fa, rect, seed_of
from .walls import WALL_MAT
from .roofs import roof_mat_of, slope_basis
from .signs import SIGNS, sign_quad, text_board

# backdrop facades (ST-10: window atlas of 8 x 4 bays of 4.0 x 2.9 m, 7 of 32 bays lit in the evening, 3 at night, all different)
FACADE_TINTS = {"Beige": (0.92, 0.84, 0.70), "Grey": (0.76, 0.76, 0.74), "White": (0.96, 0.96, 0.94), "Brick": (0.64, 0.44, 0.35),
                "Siding": (0.80, 0.81, 0.82), "Dark": (0.36, 0.37, 0.39), "Timber": (0.40, 0.31, 0.24)}
for _t, _c in FACADE_TINTS.items():
    M(f"IW_Bldg_Facade{_t}", _c, T("Facade"), None, 0.15, emission=(0.90, 0.86, 0.78), emissionTex=T("Facade", "Emission"),
      tiling=(1 / 32, 1 / 11.6), note="backdrop facade with baked windows, lit ones in emission (evening: 7 of 32 bays, most of them dim)")
    M(f"IW_Bldg_Facade{_t}_Night", _c, T("Facade"), None, 0.15, emission=(0.90, 0.86, 0.78), emissionTex=T("Facade", "EmissionNight"),
      tiling=(1 / 32, 1 / 11.6), note="night state (IwNightEmissives): 3 of 32 bays lit, W§8 'a few lit windows'")

WALL_FACADE = {"mortar_beige": "Beige", "mortar_grey": "Grey", "siding_metal": "Siding", "galvalume_dark": "Dark",
               "white_panel": "White", "brick_tile": "Brick", "mosaic_white": "White", "timber_dark": "Timber",
               "concrete_white": "White", "plaster_white": "White", "none": "Grey"}
PLAN = {}       # ST-10: backdrop_kit.plan(): distances, viewed side and storeys per backdrop building
BAY, STOREY = 4.0, 2.9      # one cell of the facade atlas


def build_backdrop(mb, b, rng):
    """Backdrop building: box with roof shape and the facade atlas (8 x 4 bays), low poly. ST-10 / ST-11 (graphics loop r1): every side
    starts at its own bay, some houses of the second row are 4-6 storey blocks, balconies on the side that is looked at, roof parts."""
    W, D = b["size"]
    H = float(b["height"])
    roof = b["roof"]
    wall = b.get("wall", "mortar_grey")
    fm = "IW_Bldg_Facade" + WALL_FACADE.get(wall, "Grey")
    sm = WALL_MAT.get(wall, "IW_Bldg_MortarGrey")
    e = PLAN.get(b["id"], {"route": 999.0, "rail": 999.0, "side": 0, "storeys": int(b["storeys"]), "rot": 0.0, "tall": False, "mast": False})
    r5 = random.Random(seed_of(b["id"], b["variant"], "v5"))
    near = min(e["route"], e["rail"])
    st = e["storeys"]
    if e["tall"]:
        roof, H = "flat", st * STOREY + 0.55
        if fm in ("IW_Bldg_FacadeTimber", "IW_Bldg_FacadeDark"):
            fm, sm = r5.choice((("IW_Bldg_FacadeWhite", "IW_Bldg_ConcreteWhite"), ("IW_Bldg_FacadeBrick", "IW_Bldg_BrickTile"), ("IW_Bldg_FacadeBeige", "IW_Bldg_MortarBeige")))
        backdrop_kit.count("tall blocks")
    if roof in ("hip", "hip_tile", "gable"):
        rise = min(2.2, 0.32 * min(W, D))
        top = H - rise
    elif roof == "shed":
        top = H - 0.9
    else:
        top = H
    pts = rect(W, D)
    rng.randrange(4)                                 # the sequence of the old random offsets stays
    if b["storeys"] <= 2:
        rng.randrange(2)
    v_off = 2 * STOREY if st <= 2 and r5.random() < 0.5 else 0.0      # rows 0-1 or 2-3 of the atlas: both start with a ground floor
    offs = r5.sample(range(8), 4)
    for i in range(4):
        a, c = pts[i], pts[(i + 1) % 4]
        L = math.hypot(c[0] - a[0], c[1] - a[1])
        if not e["tall"]:
            uo = BAY * offs[i]
            mb.poly([(a[0], a[1], 0), (c[0], c[1], 0), (c[0], c[1], top), (a[0], a[1], top)], fm,
                    uv=[(uo, v_off), (uo + L, v_off), (uo + L, v_off + top), (uo, v_off + top)])
            continue
        for k in range(st):                          # blocks: storey by storey, upper rows 1 and 3, each with its own shift of bays
            z0, z1 = k * STOREY, (k + 1) * STOREY if k < st - 1 else top
            row = 0 if k == 0 else (1, 3)[(k + offs[0]) % 2]
            uo = BAY * ((offs[i] + 3 * k + (r5.randrange(8) if k else 0)) % 8)
            v0 = row * STOREY
            mb.poly([(a[0], a[1], z0), (c[0], c[1], z0), (c[0], c[1], z1), (a[0], a[1], z1)], fm,
                    uv=[(uo, v0), (uo + L, v0), (uo + L, v0 + min(z1 - z0, STOREY)), (uo, v0 + min(z1 - z0, STOREY))])
    rm = roof_mat_of(b)
    ridges = []
    if roof in ("hip", "hip_tile", "gable"):
        o = 0.60                                     # ST-10: it was 0.45
        swap = D > W
        Lx, Ly = (D / 2, W / 2) if swap else (W / 2, D / 2)

        def R(p):
            return (-p[1], p[0], p[2]) if swap else p
        s = rise / Ly
        ze = top - s * o
        if roof == "gable":
            R0, R1 = (-Lx - 0.3, 0, H), (Lx + 0.3, 0, H)
            polys = [[(-Lx - 0.3, -Ly - o, ze), (Lx + 0.3, -Ly - o, ze), R1, R0], [(Lx + 0.3, Ly + o, ze), (-Lx - 0.3, Ly + o, ze), R0, R1]]
            for sx in (-1, 1):
                mb.poly([R(p) for p in [(sx * Lx, -Ly * sx, top), (sx * Lx, Ly * sx, top), (sx * Lx, 0, H)]], sm)
        else:
            rl = max(0.0, Lx - Ly)
            R0, R1 = (-rl, 0, H), (rl, 0, H)
            x0, x1, y0, y1 = -Lx - o, Lx + o, -Ly - o, Ly + o
            polys = [[(x0, y0, ze), (x1, y0, ze), R1, R0], [(x1, y1, ze), (x0, y1, ze), R0, R1],
                     [(x1, y0, ze), (x1, y1, ze), R1], [(x0, y1, ze), (x0, y0, ze), R0]]
        ridges = [R(R0), R(R1)]
        for p in polys:
            if len(p) == 4 and abs(p[2][0] - p[3][0]) < 1e-3 and abs(p[2][1] - p[3][1]) < 1e-3:
                p = p[:3]
            pr = [R(q) for q in p]
            mb.poly(pr, rm, basis=slope_basis(pr))
        # soffit ring under the eaves (seen from the street)
        ex = Lx + (0.3 if roof == "gable" else o)
        outer = [R(q) for q in [(-ex, -Ly - o, ze), (ex, -Ly - o, ze), (ex, Ly + o, ze), (-ex, Ly + o, ze)]]
        inner = [R(q) for q in [(-Lx, -Ly, ze), (Lx, -Ly, ze), (Lx, Ly, ze), (-Lx, Ly, ze)]]
        fz = 0.18   # U1: fascia board under the eave edge, soffit at its foot (R§2.2)
        for i in range(4):
            o0, o1 = outer[i], outer[(i + 1) % 4]
            mb.poly([(o0[0], o0[1], o0[2] - fz), (o1[0], o1[1], o1[2] - fz), o1, o0], "IW_Bldg_SteelGrey")
            mb.poly([(o0[0], o0[1], o0[2] - fz), inner[i][:2] + (inner[i][2] - fz,), inner[(i + 1) % 4][:2] + (inner[(i + 1) % 4][2] - fz,),
                     (o1[0], o1[1], o1[2] - fz)], sm)
    elif roof == "shed":
        lo, hi = top, H
        for sx in (-1, 1):
            mb.poly_n([(sx * W / 2, -D / 2, lo), (sx * W / 2, D / 2, hi), (sx * W / 2, D / 2, lo)], (sx, 0, 0), sm)
        mb.poly([(W / 2, D / 2, lo), (-W / 2, D / 2, lo), (-W / 2, D / 2, hi), (W / 2, D / 2, hi)], sm)
        tp = [(-W / 2 - 0.2, -D / 2 - 0.3, lo - 0.03), (W / 2 + 0.2, -D / 2 - 0.3, lo - 0.03), (W / 2 + 0.2, D / 2 + 0.2, hi + 0.02),
              (-W / 2 - 0.2, D / 2 + 0.2, hi + 0.02)]
        mb.poly(tp, "IW_Roof_Galvalume", basis=slope_basis(tp))
        mb.poly(tp[::-1], sm)
    else:
        dz = 0.45 if near < 105.0 else 0.0
        mb.poly([(-W / 2, -D / 2, top - dz), (W / 2, -D / 2, top - dz), (W / 2, D / 2, top - dz), (-W / 2, D / 2, top - dz)], "IW_Roof_Flat")
        if dz:
            backdrop_kit.parapet(mb, W, D, top, dz, far=near > 40.0)
    backdrop_parts(mb, b, e, r5, roof, W, D, H, top, sm, rm, ridges, near, st)
    sb = SIGNS["by_building"].get(b["id"], {})
    key = sb.get("band") or sb.get("roof")
    if key:
        half = min(W * 0.85, 7.0) / 2
        text_board(mb, Fa((0, -D / 2, 0), (1, 0, 0), (0, -1, 0), W / 2), -half, half, 2.9, 3.5, 0.05, key, "IW_Bldg_SignBandLit" if rng.random() < 0.5 else "IW_Bldg_SignBand")
    if "vert" in sb:
        sign_quad(mb, (W / 2 - 0.6, -D / 2 - 0.05, 5.0), (0, -1, 0), 0.6, 2.4, "IW_Bldg_SignVertLit", SIGNS["vert"][sb["vert"]])


def backdrop_parts(mb, b, e, r, roof, W, D, H, top, sm, rm, ridges, near, st):
    """Balconies, air conditioners, ridge, aerial, tank, lift hut, railing (backdrop_kit.py) of one backdrop building."""
    if near > 105.0:
        return
    k = backdrop_kit; kit = CTX.kit
    if kit is None:
        return
    thick = 0.025 if near < 40.0 else 0.04
    # the side that looks at the track or the route
    s = k.Side(e["side"], W, D)
    bays = int(s.L // BAY)
    if near < 65.0 and st >= 2 and s.L > 5.5 and (e["tall"] or r.random() < 0.5):
        wide = s.L - 0.8 if e["tall"] else min(s.L - 1.0, r.choice((3.6, 5.4, 7.0)))
        a0 = 0.4 if e["tall"] else (r.uniform(0.4, s.L - wide - 0.4) if s.L - wide > 0.9 else (s.L - wide) / 2)
        for q in range(1, st):
            if q * STOREY + 1.6 < top:
                k.balcony(mb, kit, s, a0, a0 + wide, q * STOREY + 0.02, r, sm, laundry=0.4 if not e["tall"] else 0.5, far=near > 40.0)
    if near < 70.0:
        for i in (e["side"], (e["side"] + 1) % 4):
            w = k.Side(i, W, D)
            if r.random() < 0.5 and w.L > 4.0:
                z = STOREY * r.randrange(1, st) + 0.35 if st > 1 else 0.3
                if z + 0.8 < top:
                    k.wall_ac(mb, kit, w, r.choice((0.75, w.L - 1.25)), z, pipe_to=min(top - 0.1, z + 1.5), far=near > 40.0)
    if ridges and rm.startswith("IW_Roof_Tile") and near < 80.0 and math.dist(*ridges) > 1.6:
        k.ridge(mb, ridges[0], ridges[1], rm)
    if roof in ("hip", "hip_tile", "gable"):
        if r.random() < 0.42:
            q = r.uniform(0.15, 0.85)
            x, y, z = [ridges[0][i] + (ridges[1][i] - ridges[0][i]) * q for i in range(3)]
            k.aerial(kit, x, y, z, e["rot"], r, thick, guys=near < 60.0)
        return
    if roof == "shed":
        if r.random() < 0.3:
            k.aerial(kit, W * 0.3, D / 2 - 0.4, H, e["rot"], r, thick, guys=False, tall=0.8)
        return
    zr = top - 0.45
    if st >= 4:
        hx = r.choice((-1, 1)) * (W / 2 - 1.9)
        k.lift_hut(mb, hx, D / 2 - 2.0, zr, sm, r)
        k.water_tank(mb, kit, -hx * 0.55, r.uniform(-0.1, 0.2) * D, zr, r, far=near > 40.0)
        k.aerial(kit, hx + 0.7, D / 2 - 1.0, zr + 2.7, e["rot"], r, thick, guys=near < 60.0)
    elif st == 3 and r.random() < 0.5:
        k.water_tank(mb, kit, r.uniform(-0.2, 0.2) * W, r.uniform(0.0, 0.2) * D, zr, r, far=near > 40.0)
    elif r.random() < 0.35:
        k.aerial(kit, r.uniform(-0.35, 0.35) * W, r.uniform(-0.2, 0.35) * D, zr, e["rot"], r, thick, guys=near < 40.0)
    if (st >= 3 and r.random() < 0.5) or r.random() < 0.10:
        k.railing(kit, W, D, top + 0.05, thick=thick * 1.3, pitch=2.2 if near < 40.0 else 4.6)
    if r.random() < 0.55:
        for q in range(r.choice((1, 2, 3))):
            k.ac_box(mb, -W * 0.3 + q * 1.1, -D / 2 + 0.75, zr + 0.35)
    if e["mast"]:
        k.phone_mast(kit, mb, -W * 0.22, -D * 0.2, zr)
