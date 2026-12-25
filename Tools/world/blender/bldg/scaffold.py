"""scaffold.py - scaffolding with its net round a building. Contracts: Design/AssetQuality/buildings/MODULES.md."""
from .core import M, T, obox, pipe4

M("IW_Bldg_ScaffoldNet", (1, 1, 1), T("ScaffoldNet"), None, 0.05, cutout=True, tiling=(0.5, 0.5))


def scaffolding(mb, W, D, H, rng):
    """Steel tube scaffolding around the front and both sides (W§3.5), plank decks per lift, mesh sheets on top lifts."""
    lift = 1.85
    nl = int(H // lift) + 1
    rows = (0.3, 1.0)
    runs = []   # (start xy, direction, length, outward normal)
    runs.append(((-W / 2 - 1.0, -D / 2), (1, 0), W + 2.0, (0, -1)))
    runs.append(((W / 2, -D / 2 + 1.0), (0, 1), D - 1.0, (1, 0)))
    runs.append(((-W / 2, D / 2), (0, -1), D - 1.0, (-1, 0)))
    for (sx, sy), (dx, dy), L, (nx, ny) in runs:
        npost = int(L // 1.8) + 1
        for ri, rd in enumerate(rows):
            ox, oy = sx + nx * rd, sy + ny * rd
            for i in range(npost + 1):
                t = min(L, i * 1.8)
                p = (ox + dx * t, oy + dy * t)
                pipe4(mb, (p[0], p[1], 0.0), (p[0], p[1], H + 1.2), 0.05, "IW_Bldg_SteelGrey")
            for j in range(1, nl + 1):
                z = j * lift
                pipe4(mb, (ox, oy, z), (ox + dx * L, oy + dy * L, z), 0.046, "IW_Bldg_SteelGrey")   # r3: ledgers 4 mm thinner
                                                                                                      # than the standards
                if ri == 1:
                    pipe4(mb, (ox, oy, z + 0.9), (ox + dx * L, oy + dy * L, z + 0.9), 0.04, "IW_Bldg_SteelGrey")
        # plank decks
        for j in range(1, nl + 1):
            z = j * lift
            o = (sx + nx * rows[0], sy + ny * rows[0], z)
            obox(mb, o, (dx * L, dy * L, 0), (nx * (rows[1] - rows[0]), ny * (rows[1] - rows[0]), 0), (0, 0, 0.05),
                 "IW_Bldg_SteelGrey")
        # mesh sheets on some bays of the outer face (upper lifts), both sides so they read from the street and the house
        ox, oy = sx + nx * (rows[1] + 0.06), sy + ny * (rows[1] + 0.06)
        nb = int(L // 1.8) + 1
        for j in range(2, nl):
            for i in range(nb):
                if rng.random() > 0.45:
                    continue
                t0, t1 = i * 1.8, min(L, (i + 1) * 1.8)
                z0, z1 = j * lift, min(H + 1.2, (j + 1) * lift)
                pts = [(ox + dx * t0, oy + dy * t0, z0), (ox + dx * t1, oy + dy * t1, z0), (ox + dx * t1, oy + dy * t1, z1),
                       (ox + dx * t0, oy + dy * t0, z1)]
                uv = [(t0, z0), (t1, z0), (t1, z1), (t0, z1)]
                mb.poly_n(pts, (nx, ny, 0), "IW_Bldg_ScaffoldNet", uv)
                mb.poly_n([(p[0] - nx * 0.01, p[1] - ny * 0.01, p[2]) for p in pts], (-nx, -ny, 0), "IW_Bldg_ScaffoldNet", uv)
