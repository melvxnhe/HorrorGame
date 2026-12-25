"""marks.py - wall marks: worn painted signs, repairs, rust and soot runs, ivy (decals) and the few pipes and meters on blank side walls.
Contracts: Design/AssetQuality/buildings/MODULES.md."""
import random

import wlib
import backdrop_kit

from .core import CTX, M, T, dot, fbox, frect, rect_facades, rect_uv, seed_of, sub, tube
from .walls import holes_on, wall_mat_of
from .fittings import drain_pipe, elec_meter, vent_hood

M("IW_Bldg_WallMarks", (1, 1, 1), T("WallMarks"), None, 0.08, transparent=1.0, extra={"shader": "Iwatsuki/WallMark"},
  note="ST-13: worn painted signs, repairs, rust and soot runs, ivy on blank side walls (decals 10 mm off the wall); own shader so that they lie in the shade (FR-755)")

MARKS = {}
# ST-13: blank side walls that the walk routes, the scooter ports and the crossings look at (found by free sight, scratch list in V5_result.md):
# building -> (side: 1 right, 2 back, 3 left; large mark, small parts)
WALL_MARKS = {
    "b_origin_white_office": (3, "sign_parking", ("downpipe", "vents", "cable")),
    "b_r122s_14": (1, "sign_daily", ("downpipe", "meter")),
    "b_rrd_03": (1, "patch_long", ("downpipe", "vents", "crack")),
    "b_west_pharmacy3": (1, "sign_rent", ("downpipe", "vents", "cable", "joints")),
    "b_u2_c_034": (2, "patch_pale", ("vents", "cable", "streaks")),
    "b_mound_boxhouse": (1, None, ("downpipe", "vents", "cable", "streaks", "ivy_low")),      # 1.5 m beside the way up to the shrine: 8.5 m of plain ribbed steel (FR-712)
    "b_rrd_00": (3, "ivy", ("downpipe", "vents", "joints")),
    "b_p2nw_06": (3, "sign_miso", ("downpipe", "crack")),
    "b_rrd_02": (3, None, ("vents", "cable", "downpipe")),
    "b_p2nw_02": (2, None, ("cable", "rust", "vents")),
    "b_r122s_12": (3, "patch_grey", ("crack", "vents")),
    "b_mlse_00": (2, None, ("cable", "downpipe")),
    "b_origin_cream3": (1, "patch_long", ("downpipe", "vents", "joints", "crack")),
    "b_origin_garage": (3, None, ("downpipe", "cable")),
    "b_p2se2_00": (1, None, ("vents", "cable")),
}
MARK_SIZE = {"sign_parking": (3.0, 2.0), "sign_daily": (3.0, 2.0), "sign_rent": (3.0, 2.0), "sign_miso": (3.0, 2.0), "patch_grey": (2.0, 2.0), "patch_pale": (2.0, 2.0),
             "patch_long": (3.2, 1.05), "ivy": (4.2, 4.2), "crack": (1.0, 2.0), "rust_drip": (0.5, 1.25), "soot_drip": (0.42, 0.85), "lime_drip": (0.5, 1.0)}


def mark(F, name, a, z0, w, h, d=0.010, flip=False):
    u0, v0, u1, v1 = MARKS[name]
    if flip:
        u0, u1 = u1, u0
    frect(CTX.dec, F, a - w / 2, a + w / 2, z0, z0 + h, d, "IW_Bldg_WallMarks", rect_uv((u0, v0, u1, v1)))


def hung_on(F):
    """Boxes (a0, a1, z0, z1) of the small parts already fixed to facade F."""
    out = []
    m = CTX.det
    for f in (m.F if m else ()):
        q = [sub(m.V[i], F.o) for i in f]
        d = [dot(p, F.n) for p in q]
        if min(d) > -0.02 and max(d) < 0.7:
            a = [dot(p, F.r) for p in q]; z = [p[2] for p in q]
            if max(a) > 0 and min(a) < F.L:
                out.append((min(a), max(a), min(z), max(z)))
    return out


def side_wall_marks(mb, b):
    """ST-13 (graphics loop r1): one large thing and some small ones on a blank side wall. Decals lie 10 mm off the wall, solid parts stand
    out 0.15 m at most below 2.2 m (check_clearance) and carry no collider."""
    if b["id"] not in WALL_MARKS or CTX.dec is None or CTX.det is None:
        return
    side, large, small = WALL_MARKS[b["id"]]
    W, D = b["size"]
    F = rect_facades(-W / 2, W / 2, -D / 2, D / 2)[side]
    r = random.Random(seed_of(b["id"], b["variant"], "v5 wall"))
    dm = CTX.det
    fl_top = float(b["height"]) - (0.7 if b["roof"] in ("flat", "shed") else 2.4)
    hs = holes_on(mb, F)
    occ = hung_on(F)

    def clear(a0, a1, z0, z1, solid):
        lst = hs + (occ if solid else [])
        return a0 > 0.12 and a1 < F.L - 0.12 and not any(h[0] < a1 + 0.05 and h[1] > a0 - 0.05 and h[2] < z1 + 0.03 and h[3] > z0 - 0.03 for h in lst)

    def place(w, h, zs, solid=False, near=None):
        """Free place nearest to `near` (share of the wall length), else None."""
        cand = sorted((abs(F.L * (i + 0.5) / 40 - F.L * (0.5 if near is None else near)), F.L * (i + 0.5) / 40) for i in range(40))
        for z in zs:
            for _, a in cand:
                if clear(a - w / 2, a + w / 2, z, z + h, solid):
                    return a, z
        return None
    done = []
    if large:
        w, h = MARK_SIZE[large]
        for f in (1.0, 0.85, 0.7, 0.55, 0.45):
            zs = [0.0] if large == "ivy" else [z for z in (1.6, 1.9, 2.2, 1.3, 2.6, 3.0, 3.6, 4.2, 5.0, 6.0) if z + h * f < fl_top]
            hit = place(w * f, h * f, zs, near=r.uniform(0.35, 0.6))
            if hit is None and large == "ivy":
                hit = (F.L * 0.72, 0.0)                # ivy may grow over an opening's edge only beside it: take the back third
            if hit:
                mark(F, large, hit[0], hit[1], w * f, h * f, flip=(large in ("ivy", "patch_long") and r.random() < 0.5))
                done.append(f"{large} x{f}")
                if large.startswith("sign"):
                    occ.append((hit[0] - w * f / 2, hit[0] + w * f / 2, hit[1], hit[1] + h * f))      # no pipe or cable across the lettering
                backdrop_kit.count("wall marks")
                break
    for part in small:
        if part == "downpipe":
            for a in ((0.2, F.L - 0.2) if r.random() < 0.5 else (F.L - 0.2, 0.2)):
                if clear(a - 0.06, a + 0.06, 0.1, fl_top - 0.2, True):
                    drain_pipe(dm, F, a, fl_top)
                    for zz in (1.7, 3.0, 4.3, 5.6, 6.9):
                        if zz < fl_top - 0.5:
                            fbox(dm, F, a - 0.035, a + 0.035, zz, zz + 0.03, 0.0, 0.10, "IW_Bldg_PipeGrey")
                    mark(F, "rust_drip", a, 0.05, 0.5, 1.2, d=0.017)
                    done.append(part)
                    break
        elif part == "vents":
            n = 0
            for t, z in ((0.22, 2.35), (0.30, 2.35), (0.8, 5.05)):
                z = min(z, fl_top - 0.5)
                hit = place(0.3, 0.3, [z, z + 0.3, z - 0.15], solid=True, near=t)
                if hit and n < 3:
                    vent_hood(mb, F, hit[0], hit[1])
                    mark(F, "soot_drip", hit[0] + 0.01, hit[1] - 0.80, 0.36, 0.82, d=0.019 + 0.002 * n)
                    occ.append((hit[0] - 0.2, hit[0] + 0.2, hit[1] - 0.1, hit[1] + 0.3)); n += 1
            done.append(f"vents {n}")
        elif part == "meter":
            hit = place(0.35, 1.2, [1.5], solid=True, near=0.12)
            if hit:
                elec_meter(mb, F, hit[0], 1.55); occ.append((hit[0] - 0.2, hit[0] + 0.2, 1.5, 2.7)); done.append(part)
        elif part == "cable":
            z = min(2.75, fl_top - 0.6)
            for zz in (z, z + 0.18, z + 0.4, z + 0.8, z + 1.2, z + 1.6, z + 2.0, z + 2.4, z + 2.8, z + 3.4):
                a0, a1 = 0.35, F.L - 0.35
                if zz < fl_top - 0.2 and clear(a0, a1, zz - 0.03, zz + 0.03, True):
                    tube(dm, [F.P(a0, fl_top - 0.1, 0.03), F.P(a0, zz, 0.03), F.P(a1, zz, 0.03)], 0.014, "IW_Bldg_PipeGrey", sides=5)
                    tube(dm, [F.P(a0, zz - 0.05, 0.03), F.P(a1 - 0.6, zz - 0.05, 0.03), F.P(a1 - 0.6, max(zz - 1.1, 0.9), 0.03)], 0.010, "IW_Bldg_SteelDark", sides=4)
                    q = 0.8
                    while q < a1:
                        fbox(dm, F, q - 0.012, q + 0.012, zz - 0.075, zz + 0.03, 0.0, 0.05, "IW_Bldg_SteelGrey"); q += 1.0
                    fbox(dm, F, a1 - 0.7, a1 - 0.5, max(zz - 1.4, 0.6), max(zz - 1.1, 0.9), 0.0, 0.09, "IW_Bldg_SteelGrey")
                    occ.append((a0, a1, zz - 0.1, zz + 0.05)); done.append(part)
                    break
        elif part == "joints":
            n = max(1, int(F.L // 3.0))
            for i in range(1, n + 1):
                a = F.L * i / (n + 1)
                zs = sorted([(h[2], h[3]) for h in hs if h[0] < a + 0.03 and h[1] > a - 0.03])
                z = 0.12
                for h0, h1 in zs + [(fl_top + 0.1, 0)]:
                    if h0 - z > 0.3:
                        frect(dm, F, a - 0.006, a + 0.006, z, h0 - 0.02, 0.004, "IW_Bldg_BlockMortar")
                    z = max(z, h1 + 0.02)
            done.append(part)
        elif part == "crack":
            hit = place(0.8, 1.6, [2.4, 3.2, 1.0, 0.4], near=r.choice((0.15, 0.85)))
            if hit:
                mark(F, "crack", hit[0], hit[1], 0.8, 1.6, d=0.0145, flip=r.random() < 0.5); done.append(part)
        elif part == "streaks":                                   # what rain washes off the edge of a flat roof, and rust under the window sills
            n = int(F.L / 1.1)
            dark = wall_mat_of(b) == "IW_Bldg_Galvalume"               # lime shows on dark steel, soot on a pale wall
            for i in range(n):
                w, h = r.uniform(0.35, 0.9), r.uniform(0.9, 2.6) * (1.6 if dark else 1.0)
                a = F.L * (i + r.uniform(0.2, 0.8)) / n
                z = fl_top + 0.65 - h                                 # up to the lip of the coping
                if clear(a - w / 2, a + w / 2, z, z + h, False):
                    mark(F, r.choice(("lime_drip", "lime_drip", "soot_drip") if dark else ("soot_drip", "soot_drip", "lime_drip")), a, z, w, h, d=0.027 + 0.001 * (i % 2), flip=r.random() < 0.5)
            for h in hs[:4]:
                if h[2] > 1.2:
                    mark(F, "rust_drip", h[r.randrange(2)] + 0.02, h[2] - 0.92, 0.3, 0.9, d=0.0295)
            done.append(part)
        elif part == "ivy_low":                                   # young ivy at the foot of the wall, as high as the window sills
            for t in (0.12, 0.42, 0.58, 0.88):
                f = r.uniform(0.27, 0.36)
                hit = place(4.2 * f, 4.2 * f, [-0.04], near=t)
                if hit and abs(hit[0] - F.L * t) < 0.8:
                    mark(F, "ivy", hit[0], hit[1], 4.2 * f, 4.2 * f, d=0.010 + 0.003 * (t in (0.42, 0.88)), flip=r.random() < 0.5)
            done.append(part)
        elif part == "rust":
            for h in hs[:3]:
                if h[2] > 1.4:
                    mark(F, "rust_drip", h[0] + 0.15, h[2] - 1.0, 0.4, 0.98, d=0.026)
            done.append(part)
    backdrop_kit.count("side walls")
    wlib.log("side wall", b["id"], ", ".join(done))
