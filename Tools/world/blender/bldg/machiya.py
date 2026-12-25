"""machiya.py - the four doll shops of the old highway (type D): merchant houses with the long side to the street. research/F5_F10_shops_cafe.md section 2: gable roof with its
ridge along the street, a low upper floor that stands back behind a tiled lean-to over the full width, posts and beams, boards with battens on the sides and plaster above them.
One function per house: a black town house, a storehouse shop in black plaster, a pale house with a row of wooden shutters, a workshop in grey boards.
The glass, its doors and the room behind it stand where they always stood (shops.shopfront); nothing stands out more than 1.35 m, as before.
Contracts: Design/AssetQuality/buildings/MODULES.md."""
import math

from .core import CTX, M, Z, add, bevel_slab, box, fbox, fprofile, frect, mul, obox, own_rng, pole_pieces, rect_facades, rect_uv, tube
from .walls import wallq
from .roofs import eave_room, gable_roof_on, pent_roof
from .fittings import acunit, elec_meter, gas_meter
from .house import back_fill
from .shopkit import Shop, board_of

WOOD, OLD, IRON, STONE = "IW_Bldg_MachiyaWood", "IW_Bldg_MachiyaGrey", "IW_Bldg_SteelDark", "IW_Bldg_Stone"
M(WOOD, (0.215, 0.175, 0.145), None, None, 0.12, finish="wood", note="posts, beams and lattices of the merchant houses: brown-black, no red (research 2.1)")
M(OLD, (0.40, 0.365, 0.33), None, None, 0.08, finish="wood_grey", note="shutters and boards that were never painted")
M("IW_Bldg_KuraBlack", (0.150, 0.146, 0.142), None, None, 0.38, finish="render", note="polished black plaster of the storehouse shop: window frames, doors, cornice")
M("IW_Bldg_KuraWhite", (0.84, 0.83, 0.80), None, None, 0.12, finish="render", note="lime joints of the tile walls, inner steps of the window frames")
M("IW_Bldg_KuraTile", (0.20, 0.205, 0.215), None, None, 0.45, finish="ceramic", note="square smoked tiles of the base (namako)")
M("IW_Bldg_NorenNavy", (0.13, 0.17, 0.29), None, None, 0.05, finish="cloth", note="long strip of cloth under the eave")
M("IW_Bldg_NorenRust", (0.47, 0.20, 0.15), None, None, 0.05, finish="cloth")
DOWN = (0, 0, -1)


class Machiya(Shop):
    """Shop() with the body of a merchant house. Upper facade: s.U (its own plane, sb behind the front)."""

    def body(s, low, up, side, wains, sb=0.95, z1=3.62, tan=0.40, pitch=0.50, z_w=2.46, roof="IW_Roof_TileDark", eave=0.85, out=1.15, layers=6, back=None, **look):
        """low / up: front below and above, side: upper side walls, wains: boards of the sides up to z_w. z1 = top of the ground-floor front; out = depth of the lower eave."""
        mb, W, D, H, x, y = s.mb, s.W, s.D, s.H, s.W / 2, s.D / 2; yb = -y + sb; s.sb, s.z1, s.tan, s.z_w, s.pitch = sb, z1, tan, z_w, pitch; s.kind = "gable"
        half = (y - yb) / 2; s.top = z_e = H - 0.26 - 0.055 * layers - half * pitch; s.zp = zp = z1 + sb * tan; s.yb = yb; back = back or side
        box(mb, -x, x, -y, y, 0, s.base, STONE); s.U = rect_facades(-x, x, yb, y)[0]
        wallq(mb, (-x, -y), (x, -y), s.base, z1, low); wallq(mb, (-x, yb), (x, yb), z1 + 0.05, z_e, up)
        for a, b_, d0, d1 in (((x, -y), (x, yb), -y, yb), ((-x, yb), (-x, -y), -y, yb)):             # the 0.95 m of the sides under the lean-to
            wallq(mb, a, b_, s.base, z_w, wains); wallq(mb, a, b_, z_w, z1, side)
        for a, b_, m in (((x, yb), (x, y), side), ((x, y), (-x, y), back), ((-x, y), (-x, yb), side)):
            wallq(mb, a, b_, s.base, z_w, wains); wallq(mb, a, b_, z_w, z_e, m)
        s.v = [max(0.10, min(0.55, eave_room(-x, x, yb, y, z_e, 0.55, q))) for q in ((-1, 0), (1, 0))]; words = dict(era="s40", eave_kind="open", bare=True, timber=WOOD, fascia=WOOD, barge=WOOD, pipe="IW_Bldg_PipeBrown", **look)
        gable_roof_on(mb, -x, x, yb, y, z_e, pitch, "x", roof, side, eave=(eave, 0.70), verge=tuple(s.v), layers=layers, cap="scroll", pipes=[(x - 0.12, yb, zp - 0.1), (-x + 0.12, y)], **words)
        pv = [max(0.05, min(0.24, eave_room(-x, x, -y, yb, z1, 0.24, q))) for q in ((-1, 0), (1, 0))]
        pent_roof(mb, s.U, 0.0, W, zp, sb + out, tan, roof, wall_d=sb, wall_mat=side, verge=min(pv), steps=1, pipes=[(W - 0.10, 0.0)], **words)
        fbox(mb, s.F, -0.02, W + 0.02, 0.0, 0.17, 0.0, 0.055, STONE, extra_skip=[DOWN])                 # granite under the sill
        return z_e

    # ----------------------------------------------------------------------------------------- timber
    def geta(s, z=None, d=0.52, n=None, stub=0.17):
        """Outer beam under the rafters on arms that come out of the wall (出桁)."""
        z = s.z1 - 0.21 - d * s.tan if z is None else z; F, mb, dm = s.F, s.mb, s.dm; n = n or int(s.W / 0.95)
        for b0, b1, dd in pole_pieces(F, 0.0, s.W, z, d + 0.12):
            if dd > d:
                fbox(mb, F, b0, b1, z - 0.15, z, d, d + 0.11, WOOD, skip_back=False)
        for i in range(n + 1):
            a = 0.09 + (s.W - 0.18) * i / n; fbox(dm, F, a - 0.05, a + 0.05, z - 0.29, z - 0.151, 0.0, d + stub, WOOD, extra_skip=[]); s.white(a, z - 0.22, d + stub)

    def white(s, a, z, d):
        """The painted end of an arm."""
        fbox(s.dm, s.F, a - 0.046, a + 0.046, z - 0.066, z + 0.066, d, d + 0.004, "IW_Bldg_KuraWhite")

    def rafters(s, step=0.455):
        """Rafter ends of the lean-to: what one sees above one's head in front of the glass."""
        return

    def frame(s, mb, F, bays, door_at, h, floor, frame, sill=None):
        """Timber front (research 2.1): posts of 120 mm, a beam at 2.0 m over the doors, glass bars above it, the head beam, a sill on granite."""
        dm = s.dm; a0, a1 = bays[0][0], bays[-1][1]; zt = floor + 1.95; g = 0.034
        for i in range(len(bays) + 1):
            x = bays[i][0] if i < len(bays) else a1; w = 0.10 if i in (0, len(bays)) else 0.055; fbox(mb, F, x - w, x + w, 0.17, h + 0.24, 0.0, 0.115, WOOD, extra_skip=[Z, DOWN])
        fbox(mb, F, a0 - 0.10, a1 + 0.10, h - 0.08, h + 0.24, 0.0, 0.135, WOOD)                                                          # 差鴨居
        for i, (p0, p1) in enumerate(bays):
            q0, q1 = p0 + 0.055, p1 - 0.055; fbox(dm, F, q0, q1, zt, zt + 0.12, g, 0.095, WOOD); n = max(2, int(round((q1 - q0) / 0.42)))
            for k in range(1, n):
                x = q0 + (q1 - q0) * k / n; fbox(dm, F, x - 0.011, x + 0.011, zt + 0.12, h - 0.08, g, g + 0.028, WOOD, extra_skip=[Z, DOWN])
            fbox(dm, F, q0, q1, zt + 0.12 + (h - 0.2 - zt) * 0.5 - 0.011, zt + 0.12 + (h - 0.2 - zt) * 0.5 + 0.011, g, g + 0.024, WOOD)
            if i == door_at:
                fbox(mb, F, p0, p1, 0.0, floor + 0.012, 0.0, 0.16, STONE, extra_skip=[DOWN]); fbox(dm, F, q0, q1, floor + 0.012, floor + 0.03, g, 0.10, WOOD); continue
            fbox(mb, F, q0, q1, 0.17, 0.25, 0.0, 0.10, WOOD); m = (q0 + q1) / 2                                                               # two sliding sashes that overlap by 40 mm, their foot a board
            for j, (r0, r1, d) in enumerate(((q0, m + 0.02, 0.052), (m - 0.02, q1, g))):
                fbox(dm, F, r0, r1, 0.25, 0.40, g, d + 0.022, WOOD, extra_skip=[DOWN])
                for x0, x1 in ((r0, r0 + 0.040), (r1 - 0.040, r1)):
                    fbox(dm, F, x0, x1, 0.40, zt, g, d + 0.022, WOOD, extra_skip=[Z, DOWN])

    def bars(s, F, a0, a1, z0, z1, d=0.02, bar=0.030, gap=0.034, deep=0.034, mat=WOOD, rails=(0.12, 0.88), thick=0):
        """Lattice of real bars with cross rails behind them (格子); thick: every so many bars a strong one."""
        dm = s.dm; n = max(2, int(round((a1 - a0 + gap) / (bar + gap)))); p = (a1 - a0 + gap) / n
        for f in rails:
            z = z0 + (z1 - z0) * f; fbox(dm, F, a0, a1, z - 0.02, z + 0.02, d, d + 0.018, mat)
        for i in range(n):
            x = a0 + p * i; fat = thick and i % thick == 0; fbox(dm, F, x, x + (0.046 if fat else bar), z0, z1, d + 0.018, d + 0.018 + (deep + 0.018 if fat else deep), mat, extra_skip=[Z, DOWN])

    def box_frame(s, F, a0, a1, z0, z1, w=0.09, d=0.075, mat=WOOD, sill=0.03):
        """Frame of a window or lattice: two sides, head and sill."""
        for x0, x1, y0, y1, dd in ((a0 - w, a0, z0 - w, z1 + w, d), (a1, a1 + w, z0 - w, z1 + w, d), (a0, a1, z1, z1 + w, d - 0.004), (a0 - 0.03, a1 + 0.03, z0 - w * 0.8, z0, d + sill)):
            fbox(s.dm, F, x0, x1, y0, y1, 0.0, dd, mat)

    def side_wall(s, F, front, mat=WOOD, batten=WOOD, step=0.455, posts=True, tile=False):
        """Side of the house: boards held by battens, a drip board on them, plaster with posts, beams and purlin ends above. front = where the street is: 0 = left end, 1 = right."""
        dm, L, zw, z_e = s.dm, F.L, s.z_w, s.top; n = int(L / step); half = (L - s.sb) / 2; mid = s.sb + half
        def at(q):
            return q if front == 0 else L - q                                                    # q = metres from the street
        holes = s.sideholes.get(F.n[0] > 0, [])
        fbox(dm, F, -0.012, L + 0.012, s.base, s.base + 0.13, 0.0, 0.030, batten, extra_skip=[DOWN])
        for i in range(n + 1):
            x = min(max(L * i / n, 0.02), L - 0.02); cuts = sorted((h[2] - 0.08, h[3] + 0.08) for h in holes if h[0] - 0.10 < x < h[1] + 0.10 and h[2] < zw); z = s.base + 0.13
            for c0, c1 in cuts + [(zw - 0.005, None)]:
                if c0 - z > 0.12:
                    fbox(dm, F, x - 0.018, x + 0.018, z, min(c0, zw - 0.005), 0.0, 0.022, batten, extra_skip=[Z, DOWN])
                z = c1 or z
        fprofile(s.mb, F, -0.03, L + 0.03, [(0.0, zw - 0.035), (0.085, zw - 0.045), (0.085, zw - 0.02), (0.0, zw + 0.035)], mat)           # 水切り板
        def top_at(q):
            return z_e + (half - abs(q - mid)) * s.pitch
        if posts:
            for q in (s.sb + 0.07, s.sb + half * 0.5, mid, s.sb + half * 1.5, L - 0.07):
                t = (top_at(q) if s.sb + 0.2 < q < L - 0.2 else z_e) - 0.10; a = at(q)
                if not any(h[0] - 0.12 < a < h[1] + 0.12 and h[3] > zw for h in holes):
                    fbox(dm, F, a - 0.06, a + 0.06, zw + 0.036, t, 0.0, 0.022, mat, extra_skip=[DOWN])
            for z, q0, q1 in ((z_e - 0.24, s.sb, L), (z_e + half * s.pitch * 0.46, s.sb + half * 0.50, L - half * 0.50)):
                a0, a1 = sorted((at(q0), at(q1))); fbox(dm, F, a0, a1, z, z + 0.17, 0.0, 0.030, mat)
        v = s.v[1 if F.n[0] > 0 else 0] - 0.06
        if v > 0.09:                                                                             # ends of the purlins under the verge
            for q in (s.sb + 0.0, s.sb + half * 0.5, mid, s.sb + half * 1.5, L):
                a = at(q); t = z_e + (half - abs(q - mid)) * s.pitch - 0.09 - (0.03 if q != mid else 0.06); fbox(dm, F, a - 0.065, a + 0.065, t - 0.17, t, 0.0, v, mat)

    def shutters_up(s, a0, a1, z0, z1, n=6, mat=OLD, boxed=True, ajar=None):
        """Row of sliding board shutters along the upper floor, with the box they slide into (雨戸, 戸袋)."""
        F, mb, dm = s.U, s.mb, s.dm; w = (a1 - a0) / n
        fbox(mb, F, a0 - 0.05, a1 + 0.05, z0 - 0.09, z0, 0.0, 0.15, WOOD); fbox(mb, F, a0 - 0.05, a1 + 0.05, z1, z1 + 0.09, 0.0, 0.15, WOOD)
        for i in range(n):
            x0, x1 = a0 + w * i, a0 + w * (i + 1); d = 0.045 + 0.03 * (i % 2)
            if ajar == i:
                frect(dm, F, x0, x1, z0, z1, 0.012, "IW_Bldg_ShopDim"); x0 += w * 0.55
            fbox(dm, F, x0 - 0.02, x1 + 0.02, z0, z1, 0.0, d, mat, extra_skip=[Z, DOWN])
            for z in (z0 + 0.05, (z0 + z1) / 2, z1 - 0.09):
                fbox(dm, F, x0 - 0.02, x1 + 0.02, z, z + 0.045, d, d + 0.016, mat)
            for x in (x0 - 0.02, (x0 + x1) / 2 - 0.018, x1 - 0.016):
                fbox(dm, F, x, x + 0.036, z0, z1, d, d + 0.012, mat, extra_skip=[Z, DOWN])
        if boxed:
            for x0, x1 in ((a0 - 0.88, a0 - 0.06),):
                bevel_slab(mb, F, x0, x1, z0 - 0.09, z1 + 0.09, 0.0, 0.22, mat, bev=0.01)
                for k in range(5):
                    x = x0 + 0.02 + (x1 - x0 - 0.06) * k / 4; fbox(dm, F, x, x + 0.03, z0 - 0.07, z1 + 0.07, 0.22, 0.235, WOOD)

    def kura_window(s, a, z, w=0.92, h=1.02, deep=0.20):
        """Storehouse window: stepped frame, iron bars, two thick plaster doors that stand open against the wall (観音開き)."""
        from .walls import cut
        F, mb, dm = s.U, s.mb, s.dm; K = "IW_Bldg_KuraBlack"; a0, a1, z1 = a - w / 2, a + w / 2, z + h; P = F.P
        if cut(mb, F, a0, a1, z, z1):
            for x, sg in ((a0, 1), (a1, -1)):
                mb.poly_n([P(x, z, 0), P(x, z, -deep), P(x, z1, -deep), P(x, z1, 0)], mul(F.r, sg), K)
            mb.poly_n([P(a0, z1, 0), P(a1, z1, 0), P(a1, z1, -deep), P(a0, z1, -deep)], DOWN, K); mb.poly_n([P(a0, z, 0), P(a1, z, 0), P(a1, z, -deep), P(a0, z, -deep)], Z, K)
            frect(mb, F, a0, a1, z, z1, -deep, "IW_Window_Dark", rect_uv((0.012, 0.762, 0.238, 0.988)))
            for k in range(6):
                x = a0 + w * (k + 0.5) / 6; tube(dm, [P(x, z, -0.10), P(x, z1, -0.10)], 0.012, IRON, sides=6)
        for k, (e, d) in enumerate(((0.17, 0.030), (0.115, 0.062), (0.06, 0.094))):                       # three steps
            for x0, x1, y0, y1 in ((a0 - e, a0 - e + 0.057, z - e, z1 + e), (a1 + e - 0.057, a1 + e, z - e, z1 + e), (a0 - e + 0.057, a1 + e - 0.057, z1 + e - 0.057, z1 + e), (a0 - e + 0.057, a1 + e - 0.057, z - e, z - e + 0.057)):
                fbox(dm, F, x0, x1, y0, y1, 0.0, d, K)
        lw = w / 2 + 0.10
        for sg in (-1, 1):
            x = a + sg * (w / 2 + 0.17); x0, x1 = sorted((x + sg * 0.02, x + sg * (0.02 + lw)))
            fbox(mb, F, x0, x1, z - 0.13, z1 + 0.13, 0.03, 0.15, K, skip_back=False)
            for k, (e, d) in enumerate(((0.055, 0.180), (0.105, 0.208))):
                fbox(dm, F, x0 + e, x1 - e, z - 0.13 + e, z1 + 0.13 - e, 0.15, d, K)
            frect(dm, F, x0 + 0.15, x1 - 0.15, z + 0.02, z1 - 0.02, 0.2105, "IW_Bldg_KuraWhite")
            for zz in (z + 0.08, z1 - 0.14):
                fbox(dm, F, min(x, x + sg * 0.16), max(x, x + sg * 0.16), zz, zz + 0.06, 0.150, 0.158, IRON)

    def namako(s, F, a0, a1, z0, z1, d=0.03, t=0.30):
        """Square tiles with round white joints (なまこ): the joints are real, 18 mm high."""
        mb, dm = s.mb, s.dm; W_ = "IW_Bldg_KuraWhite"; n, m = max(1, int(round((a1 - a0) / t))), max(1, int(round((z1 - z0) / t))); fbox(mb, F, a0, a1, z0, z1, 0.0, d, "IW_Bldg_KuraTile", extra_skip=[DOWN])
        for i in range(m + 1):
            z = z0 + (z1 - z0) * i / m; z = min(max(z, z0 + 0.02), z1 - 0.02); fprofile(dm, F, a0, a1, [(d, z - 0.022), (d + 0.017, z - 0.009), (d + 0.017, z + 0.009), (d, z + 0.022)], W_)
        for i in range(n + 1):
            x = min(max(a0 + (a1 - a0) * i / n, a0 + 0.02), a1 - 0.02); P = F.P
            for (x0, d0), (x1, d1) in (((-0.022, 0.0), (-0.009, 0.0165)), ((-0.009, 0.0165), (0.009, 0.0165)), ((0.009, 0.0165), (0.022, 0.0))):
                dm.poly_n([P(x + x0, z0, d + d0), P(x + x1, z0, d + d1), P(x + x1, z1, d + d1), P(x + x0, z1, d + d0)], add(F.n, mul(F.r, (x0 + x1) * 40)), W_)

    # ----------------------------------------------------------------------------------------- shop
    def glass(s, lit, door_at, h=2.72):
        from .shops import shopfront
        shopfront(s.mb, s.F, 0.25, s.W - 0.25, h, lit=lit, rng=s.rng, frame="IW_Bldg_TimberDark", door_at=door_at, floor=s.base, ceiling=3.17, make_frame=s.frame)

    def kanban(s, key, a, d=-0.30, lamps=True, lift=0.10, roofed=False):
        """Carved board that stands on the lower tiles, on two feet, held by rods from the wall; two small lamps look at it in the evening."""
        F, dm = s.F, s.dm; q = board_of(key); z = s.z1 - (d + 0.10) * s.tan + 0.10 + lift; s.board(key, a, z, depth=0.10, d0=d, rim=WOOD, spot=lamps, lip=0.045)
        x0, x1, z1 = a - q["w"] / 2, a + q["w"] / 2, z + q["h"]
        for x in (x0 + 0.35, a, x1 - 0.35):
            fbox(dm, F, x - 0.05, x + 0.05, z - 0.045 - lift - 0.08, z - 0.045, d + 0.01, d + 0.09, WOOD, skip_back=False); tube(dm, [F.P(x, z1 - 0.12, d), F.P(x, z1 + 0.02, -s.sb)], 0.012, IRON, sides=4)
        if roofed:                                                                               # its own little cover of sheet
            fprofile(s.mb, F, x0 - 0.14, x1 + 0.14, [(d - 0.06, z1 + 0.10), (d + 0.24, z1 + 0.055), (d + 0.24, z1 + 0.075), (d + 0.05, z1 + 0.17), (d - 0.06, z1 + 0.17)], "IW_Bldg_SteelDark")
        if lamps:
            for x in (a - q["w"] * 0.27, a + q["w"] * 0.27):
                tube(dm, [F.P(x, z1 + 0.045, d + 0.05), F.P(x, z1 + 0.20, d + 0.08), F.P(x, z1 + 0.25, d + 0.26), F.P(x, z1 + 0.20, d + 0.44)], 0.011, IRON, sides=5); fprofile(dm, F, x - 0.07, x + 0.07, [(d + 0.37, z1 + 0.10), (d + 0.52, z1 + 0.14), (d + 0.49, z1 + 0.21), (d + 0.40, z1 + 0.20)], IRON)

    def strip(s, a0, a1, z, h, mat, d=0.62, w=0.86):
        """Long noren under the eave (水引暖簾): widths of cloth on a bamboo pole, each hangs a little differently."""
        F, dm = s.F, s.dm; n = max(1, int(round((a1 - a0) / w))); r = own_rng("strip"); tube(dm, [F.P(a0 - 0.12, z + 0.015, d), F.P(a1 + 0.12, z + 0.015, d)], 0.016, "IW_Bldg_Pallet", sides=6)
        for i in range(n):
            x0, x1 = a0 + (a1 - a0) * i / n + 0.012, a0 + (a1 - a0) * (i + 1) / n - 0.012; k = 5; ph = r.uniform(0, 6.28); am = r.uniform(0.010, 0.022); lo = r.uniform(-0.012, 0.012)
            def pt(j, f):
                x = x0 + (x1 - x0) * j / k; return F.P(x, z - (h + lo) * f, d + am * f * math.sin(ph + j * 1.9) + 0.010 * f)
            for j in range(k):
                for f0, f1 in ((0.0, 0.5), (0.5, 1.0)):
                    P = [pt(j, f1), pt(j + 1, f1), pt(j + 1, f0), pt(j, f0)]; dm.poly_n(P, F.n, mat); dm.poly_n([add(p, mul(F.n, -0.005)) for p in P], mul(F.n, -1), mat)

    def sun_cloth(s, a, z_top, d_top, d_foot, key="sun_cloth", z_foot=0.62):
        """Slanted cloth from the eave to a pole near the ground (日除け暖簾)."""
        F, dm, q = s.F, s.dm, board_of(key); w = q["w"] / 2; n = 8
        def pt(i, x):
            f = i / n; return F.P(a + x, z_top + (z_foot - z_top) * f, d_top + (d_foot - d_top) * f + 0.05 * math.sin(math.pi * f))
        for i in range(n):
            v0, v1 = q["uv"][3] - (q["uv"][3] - q["uv"][1]) * i / n, q["uv"][3] - (q["uv"][3] - q["uv"][1]) * (i + 1) / n
            P = [pt(i + 1, -w), pt(i + 1, w), pt(i, w), pt(i, -w)]; U = [(q["uv"][0], v1), (q["uv"][2], v1), (q["uv"][2], v0), (q["uv"][0], v0)]; dm.poly_n(P, F.n, "IW_Bldg_ShopBoards", U); dm.poly_n([add(p, mul(F.n, -0.006)) for p in P], mul(F.n, -1), "IW_Bldg_ShopBoards", U)
        for z, d in ((z_top, d_top), (z_foot, d_foot)):
            tube(dm, [F.P(a - w - 0.10, z, d), F.P(a + w + 0.10, z, d)], 0.017, "IW_Bldg_Pallet", sides=6)
        for x in (a - w - 0.05, a + w + 0.05):
            tube(dm, [F.P(x, z_foot, d_foot), F.P(x, 0.02, d_foot + 0.02)], 0.005, IRON, sides=4); fbox(dm, F, x - 0.07, x + 0.07, 0.0, 0.13, d_foot - 0.05, d_foot + 0.09, STONE, skip_back=False, extra_skip=[DOWN])

    def sides(s, **kw):
        """Windows and services of the two sides and the back, then boards, battens and timber round them."""
        s.sideholes = {}; r = own_rng("sides")
        for F, right in ((s.R, True), (s.L, False)):
            def at(q):
                return q if right else F.L - q
            hs = s.sideholes[right] = []
            for q, z, w, h, k in ((3.3 + r.uniform(-0.4, 0.4), 4.0, 1.15, 0.85, {}), (F.L - 2.3, 4.0, 1.15, 0.85, {}), (F.L - 1.9 - r.random(), 1.35, 1.15, 0.80, dict(grille=True))):
                a = at(q); s.win(a, z, w, h, F=F, **k); hs.append((a - w / 2 - 0.06, a + w / 2 + 0.06, z, z + h))
        Fs = s.R if r.random() < 0.5 else s.L; right = Fs is s.R
        def at(q):
            return q if right else Fs.L - q
        gas_meter(s.mb, Fs, at(5.2)); elec_meter(s.mb, Fs, at(2.0), 1.75); acunit(s.mb, Fs, at(6.4), 0.12, bracket=False)
        s.sideholes[right] += [(at(5.2) - 0.3, at(5.2) + 0.3, 0.2, 1.6), (at(2.0) - 0.22, at(2.0) + 0.22, 1.5, 2.2), (at(6.4) - 0.45, at(6.4) + 0.45, 0.1, 0.95)]
        s.side_wall(s.R, 0, **kw); s.side_wall(s.L, 1, **kw)
        back_fill(s.mb, s.b, s.B, s.base, [s.base, 3.25], "machiya")


# =============================================================================================== the four houses
def _suika(s, lit, door_at):
    """人形の翠華: black timber house of the thirties, white plaster above, two latticed windows beside the board, a navy strip of cloth under the eave."""
    W = s.W
    s.body("IW_Bldg_WYakisugi_Black", "IW_Bldg_WPlaster_White", "IW_Bldg_WPlaster_White", "IW_Bldg_WYakisugi_Black", layers=6); s.glass(lit, door_at); s.geta()
    U = s.U; z0, z1 = s.zp + 0.17, s.top - 0.50
    for a in (0.06, 2.62, W - 2.62, W - 0.06):
        fbox(s.dm, U, a - 0.06, a + 0.06, s.zp, s.top - 0.22, 0.0, 0.026, WOOD, extra_skip=[Z, DOWN])
    fbox(s.dm, U, 0.0, W, s.top - 0.40, s.top - 0.24, 0.0, 0.034, WOOD)
    for a in (1.34, W - 1.34):
        s.win(a, z0, 1.85, z1 - z0, F=U, frame=WOOD); s.box_frame(U, a - 0.98, a + 0.98, z0 - 0.04, z1 + 0.04, w=0.07, d=0.13); s.bars(U, a - 0.98, a + 0.98, z0 - 0.04, z1 + 0.04, d=0.066, bar=0.028, gap=0.042, thick=7)
    s.kanban("suika", W / 2); s.sides(); return "NorenNavy"


def _kyujudo(s, lit, door_at):
    """雛人形 久寿堂: storehouse shop, black plaster to the eaves, three windows with thick doors, tiled feet of the piers, a high ridge."""
    W = s.W; K = "IW_Bldg_KuraBlack"
    s.body("IW_Bldg_WPlaster_Charcoal", "IW_Bldg_WPlaster_Charcoal", "IW_Bldg_WPlaster_White", "IW_Bldg_WPlaster_White", layers=9, pitch=0.52, z_w=1.42); s.glass(lit, door_at)
    F, U = s.F, s.U
    for d, z, t in ((0.10, 0.10, 0.12), (0.18, 0.22, 0.12), (0.26, 0.34, 0.12)):                             # stepped cornice under the rafters
        fbox(s.dm, U, 0.0, W, s.top - 0.62 + z, s.top - 0.62 + z + t, 0.0, d, K)
    fbox(s.mb, F, -0.02, W + 0.02, 3.0, 3.16, 0.0, 0.20, K); s.geta(d=0.50, n=12)
    for a0, a1 in ((-0.03, 0.15), (W - 0.15, W + 0.03)):
        bevel_slab(s.mb, F, a0, a1, 1.30, 3.0, 0.0, 0.20, K, bev=0.02); s.namako(F, a0, a1, 0.17, 1.30, d=0.215, t=0.28)
    for a in (1.55, W - 1.55):
        s.kura_window(a, s.zp + 0.30, 0.86, s.top - s.zp - 1.10)
    s.kanban("kyujudo", W / 2, roofed=True); s.sides_kura(); return None


def _hinatado(s, lit, door_at):
    """人形のひなた堂: sand-coloured plaster, the whole upper front closed with grey board shutters, one of them ajar; a brush-written board."""
    W = s.W
    s.body("IW_Bldg_WYakisugi_Stain", "IW_Bldg_WPlaster_Ochre", "IW_Bldg_WPlaster_Sand", "IW_Bldg_WYakisugi_Stain", layers=5, pitch=0.46, roof="IW_Roof_TileGrey"); s.glass(lit, door_at); s.geta(n=8)
    s.shutters_up(1.25, W - 0.35, s.zp + 0.14, s.top - 0.42, n=9, ajar=7); s.kanban("hinatado", W * 0.44); s.sides(batten=OLD); return "NorenRust"


def _chihagi(s, lit, door_at):
    """人形工房 千萩: workshop; boards above and below, one long lattice before the room where the dolls are dressed, a small board beside the door."""
    W = s.W
    s.body("IW_Bldg_WBoards_Dark", "IW_Bldg_WBoards_Weathered", "IW_Bldg_WPlaster_Cream", "IW_Bldg_WBoards_Dark", layers=4, pitch=0.48, z_w=2.60); s.glass(lit, door_at); s.geta(n=9); U = s.U; z0, z1 = s.zp + 0.20, s.top - 0.46
    for a in (0.06, 1.42, W - 1.42, W - 0.06):
        fbox(s.dm, U, a - 0.06, a + 0.06, s.zp, s.top - 0.22, 0.0, 0.026, WOOD, extra_skip=[Z, DOWN])
    m = (W - 2.84) / 3
    for i in range(3):
        a = 1.42 + m * (i + 0.5); s.win(a, z0, m - 0.22, z1 - z0, F=U, frame=WOOD)
    s.box_frame(U, 1.48, W - 1.48, z0 - 0.05, z1 + 0.05, w=0.08, d=0.14); s.bars(U, 1.48, W - 1.48, z0 - 0.05, z1 + 0.05, d=0.070, bar=0.034, gap=0.075, thick=5)
    s.kanban("chihagi", W * 0.70, d=0.05, lift=0.06); s.sides(mat=WOOD, batten=OLD); return None


_HOUSES = {"b_pref2_dollshop2": _suika, "b_p2se_08": _kyujudo, "b_pref2_dollshop3": _hinatado, "b_p2nw_11": _chihagi}


def _sides_kura(s):
    """Sides of the storehouse shop: tiles with white joints to 1.4 m, white plaster over them, one iron window high up, iron hooks in a row."""
    r = own_rng("sides"); s.sideholes = {}
    for F, right in ((s.R, True), (s.L, False)):
        def at(q):
            return q if right else F.L - q
        s.namako(F, 0.0, F.L, s.base, s.z_w, t=0.33); fprofile(s.mb, F, -0.03, F.L + 0.03, [(0.0, s.z_w), (0.07, s.z_w), (0.07, s.z_w + 0.03), (0.0, s.z_w + 0.09)], "IW_Bldg_KuraBlack")
        s.win(at(4.6), 3.95, 0.85, 0.95, F=F); s.box_frame(F, at(4.6) - 0.52, at(4.6) + 0.52, 3.85, 5.0, w=0.12, d=0.12, mat="IW_Bldg_KuraWhite"); half = (F.L - s.sb) / 2; mid = s.sb + half
        for q in [1.6 + 0.95 * i for i in range(int((F.L - 2.0) / 0.95))]:
            if abs(q - 4.6) > 0.8:
                a = at(q); tube(s.dm, [F.P(a, 3.02, 0.0), F.P(a, 3.0, 0.13), F.P(a, 3.10, 0.15)], 0.013, IRON, sides=5); fbox(s.dm, F, a - 0.055, a + 0.055, 2.965, 3.075, 0.0, 0.022, "IW_Bldg_KuraWhite")
        for k in range(2):                                                                         # plaster bands that follow the verge
            for sg in (-1, 1):
                t = lambda q: s.top + (half - abs(q - mid)) * s.pitch - 0.16 - 0.11 * k
                q0, q1 = mid, mid + sg * half; e = 0.075 - 0.035 * k; P = F.P; X = [(at(q0), t(q0)), (at(q1), t(q1)), (at(q1), t(q1) - 0.11), (at(q0), t(q0) - 0.11)]
                s.dm.poly_n([P(a, z, e) for a, z in X], F.n, "IW_Bldg_KuraWhite"); s.dm.poly_n([P(X[2][0], X[2][1], 0), P(X[3][0], X[3][1], 0), P(X[3][0], X[3][1], e), P(X[2][0], X[2][1], e)], DOWN, "IW_Bldg_KuraWhite")
    Fs = s.L if r.random() < 0.5 else s.R; right = Fs is s.R; q = 5.4; acunit(s.mb, Fs, q if right else Fs.L - q, 0.12, bracket=False); gas_meter(s.mb, Fs, 7.0 if right else Fs.L - 7.0)
    back_fill(s.mb, s.b, s.B, s.base, [s.base, 3.25], "machiya")


Machiya.sides_kura = _sides_kura


def build_machiya(mb, b, rng):
    """W§4 D / W§3.6: merchant house on the old highway, the doll shop in it."""
    CTX.era = "s40"; base = 0.15; s = Machiya(mb, b, base, [base, 3.45], rng); rng.random(); lit = rng.random() < 0.7; door_at = int(rng.random() * 3)   # the same row as ever: the door keeps its bay
    cloth = _HOUSES.get(b["id"], _suika)(s, lit, door_at); b["roof"] = "masked"
    if cloth:
        s.strip(0.35, s.W - 0.35, s.z1 - 0.62, 0.42, "IW_Bldg_" + cloth, d=0.44)
