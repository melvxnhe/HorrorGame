"""shophouses.py - the shop houses of the town (type C), one function per shop: what stood there, what is left of it, how the family lives above it. Parts: shopkit.py; rooms
behind the glass: shops.shopfront(). Names and trades: Tools/world/layout/NAMES.md. The places of the doors are those of the layout pass (the first two numbers of the house's
own row), so that nothing else in the town moves. Contracts: Design/AssetQuality/buildings/MODULES.md."""
import math

from .core import CTX, M, Z, bevel_slab, dmb, fbox, frect, own_rng, rect_uv, tube
from .walls import wall_mat_of
from .roofs import flat_rainpipe, rainpipe
from .fittings import acunit, elec_meter, gas_meter, porch_lamp, pot_plant, tv_antenna, vent_hood
from .house import back_fill, side_fill, side_windows, storey_plan
from .marks import mark
from .shopkit import Shop, board_of
from .windows import window
from entrances import door

STEEL, BROWN, DARK, RUST = "IW_Bldg_SteelGrey", "IW_Bldg_SteelBrown", "IW_Bldg_SteelDark", "IW_Bldg_RustBrown"
CLOSED, HOLIDAY, OBON = ("n_closed", 0.42, 0.295), ("n_holiday", 0.36, 0.24), ("n_obon", 0.30, 0.43)


def _note(n, leaf):
    return n + (leaf,)


# =============================================================================================== shops with a painted board and closed shutters
def _yugiri(s):
    """Three storeys of 1978 on two units: a clothes shop that gave up long ago, and the snack bar that is still there."""
    F, W = s.F, s.W
    s.shell("IW_Bldg_MortarBeige", "IW_Bldg_MortarBeige", "flat"); s.frame("IW_Bldg_ShopTileBrown", 0.34, 0.34, 0.40)
    s.shutters(0.55, 4.15, [(1, "grey_rust", 0.0), (1, "brown", 0.035)], hood=STEEL, notices=[])
    s.board("gone_a", 2.35, 2.86, depth=0.10)
    s.skin(4.42, W - 0.341, 0.1, 3.16, "IW_Bldg_ShopTileWine", [(6.72, 7.58, 0.1, 2.16), (5.02, 6.12, 1.18, 2.02)], d=0.06)
    door(s.mb, F, 7.15, 0.8, 2.0, "steel", z=s.base, canopy=False); window(s.mb, F, 5.57, 1.25, 0.96, 0.70, s.rng, small=True, hisashi=0, frame=BROWN)
    s.awning("a_yugiri", 7.0, 2.98, drop=0.34, ribs=2); s.blade("yugiri_v", W - 0.42, 3.45, "all")
    a1, a2 = s.fl[1], s.fl[2]
    fbox(s.mb, F, 0.345, W - 0.345, a2 - 0.30, a2 - 0.06, 0.0, 0.03, "IW_Bldg_Concrete")
    s.win(1.75, a1 + 0.95, 1.65, 1.15, cover="slab", rail=True); s.win(4.35, a1 + 1.25, 0.75, 0.75, small=True, grille=True); s.win(5.85, a1 + 0.95, 1.20, 1.15, cover="slab", amado="IW_Bldg_Amado")
    s.bal(2.55, 3.5, a2, laundry=True); s.win(5.85, a2 + 0.95, 1.65, 1.15, amado="IW_Bldg_Amado")


def _nobe(s):
    """Motorcycles and cars, 1979: steel frame, sheet front, three wide shutters; one hangs half open on the dark workshop."""
    F, W = s.F, s.W
    s.shell("IW_Bldg_SidingIvory", "IW_Bldg_SidingMetal", "lean", z_side=5.75, roof="IW_Roof_MetalBlue")

    def workshop(s, a0, a1, deep):
        s.tyres(a1 - 0.45, -1.55, 5); s.tyres(a1 - 1.12, -1.65, 3); s.tin(a1 - 1.75, -1.5, 2); s.tin(a1 - 2.05, -1.42, 1, mat="IW_Bldg_ShopRed")
        fbox(s.dm, F, a1 - 3.0, a1 - 1.9, s.base + 0.80, s.base + 0.86, -deep + 0.02, -deep + 0.62, "IW_Bldg_Pallet", skip_back=False); fbox(s.dm, F, a1 - 2.95, a1 - 2.0, s.base, s.base + 0.80, -deep + 0.05, -deep + 0.55, DARK)
    s.shutters(0.55, 10.05, [(1, "steel", 0.0), (1, "blue_dent", 0.0), (1, "steel", 1.18)], h=2.78, hood=None, post="IW_Bldg_ShopRed", inside=workshop, notices=[_note(HOLIDAY, 1)])
    s.clad(0.30, 0.55, 0.1, 2.98, "IW_Bldg_ShopRed", 0.05); s.clad(10.05, 10.30, 0.1, 2.98, "IW_Bldg_ShopRed", 0.05)
    s.board("nobe", 5.3, 3.02, depth=0.20, full=(0.35, 10.25)); door(s.mb, F, 11.15, 0.8, 2.0, "steel", z=s.base, canopy=True)
    s.tyres(10.52, 0.30, 4, r=0.27)
    s.louvres(0.45, 4.2, 4.35, 6.72, "IW_Bldg_CaseSteel", d=0.12, pitch=0.16)
    for a in (5.6, 7.9, 10.2):
        s.win(a, 4.45, 1.75, 1.05, cover="tin" if a < 9 else None, frame="IW_Bldg_AluFrame")
    acunit(s.mb, F, 11.25, 4.35, bracket=True); s.flue(s.R, 3.2, 2.3, 6.3, 0.07)


def _marusan(s):
    """Rice merchant, 1976, three storeys: striped awning, the sign of the house in a ring, sacks and the polishing machine behind a shutter that is half up."""
    F, W = s.F, s.W
    s.shell("IW_Bldg_WhitePanel", "IW_Bldg_WhitePanel", "flat"); s.frame("IW_Bldg_ShopTileCream", 0.55, 0.45, 0.0, z1=3.24)
    a1, a2 = s.fl[1], s.fl[2]

    def store(s, a0, a1, deep):
        s.sacks((a0 + a1) / 2 + 0.25, -0.75, 4); s.sacks((a0 + a1) / 2 - 0.68, -0.85, 2); x = a0 + 0.45
        fbox(s.dm, F, x, x + 0.75, s.base, s.base + 1.05, -1.95, -1.35, "IW_Bldg_ShopGreen", skip_back=False); fbox(s.dm, F, x + 0.12, x + 0.60, s.base + 1.05, s.base + 1.70, -1.88, -1.45, "IW_Bldg_ShopGreen", skip_back=False); s.drum(x + 0.36, s.base + 1.70, -1.66, 0.12, 0.35, "IW_Bldg_TinCan", 10, r1=0.30)
    s.shutters(0.70, 4.75, [(1, "cream", 0.0), (1.05, "cream", 0.0)], post="IW_Bldg_ShopGreen", notices=[_note(OBON, 1)])
    s.shutters(4.95, 6.95, [(1, "green", 1.32)], inside=store)
    s.awning("a_marusan", 3.86, 3.17, drop=0.42, ribs=6, torn=[(0.80, 0.90, 0.35)]); s.board("marusan", 3.86, 3.36, depth=0.12)
    door(s.mb, F, 7.8, 0.8, 2.0, "carved", z=s.base, canopy=True); elec_meter(s.mb, F, 7.22, 1.6)
    s.plate("shio", 0.28, 1.75, 0.055)
    s.win(1.75, a1 + 1.12, 1.65, 1.10, cover="tin"); s.win(4.35, a1 + 1.12, 1.65, 1.10, cover="tin", rail=True); s.win(6.95, a1 + 1.12, 1.20, 1.10, amado="IW_Bldg_Amado")
    s.bal(5.35, 4.6, a2, laundry=True, ac=True); s.win(1.75, a2 + 0.95, 1.65, 1.10, amado="IW_Bldg_Amado")


def _kobato(s):
    """Wool and buttons: the pink awning has not been washed for years, the posters are pale, the paper on the shutter says closed."""
    F, W = s.F, s.W
    s.shell("IW_Bldg_PlasterWhite", "IW_Bldg_WhitePanel", "mask", roof="IW_Roof_MetalRed"); s.frame("IW_Bldg_ShopTileNavy", 0.58, 0.50, 0.44)
    s.shutters(0.75, 7.15, [(1, "cream", 0.0), (1, "cream", 0.05), (0.9, "steel", 0.0)], post="IW_Bldg_ShopCream", notices=[_note(CLOSED, 0)])
    s.awning("a_kobato", 3.95, 3.22, drop=0.36, ribs=7, sag=0.042, torn=[(0.10, 0.17, 0.75)]); s.board("kobato", 3.1, 3.40, depth=0.12); s.paper("p_wool", 0.29, 1.55, 0.061, tilt=0.03)
    door(s.mb, F, 7.98, 0.8, 2.0, "back", z=s.base, canopy=True)
    s.win(2.35, 4.45, 1.65, 1.20, cover="slab", rail=True); s.win(6.15, 4.45, 1.65, 1.20, cover="slab", amado="IW_Bldg_Amado", closed_p=1.0)


def _kureda(s):
    """Seals and rubber stamps, about 1970: a narrow show window beside three shutters, ribbed green sheet over the upper floor, an enamelled blade that rusts at its seams."""
    F, W = s.F, s.W
    s.shell("IW_Bldg_MortarGrey", "IW_Bldg_SidingMetal", "mask", roof="IW_Roof_Galvalume"); s.case(0.24, W - 0.24, 3.34, s.H - 0.06, "IW_Bldg_SidingGreen", 0.17)
    s.shutters(0.60, 5.45, [(1, "grey_rust", 0.0), (1, "grey", 0.02), (0.9, "grey_rust", 0.0)], h=2.40, post=RUST, notices=[_note(CLOSED, 1)])
    s.board("kureda", 3.02, 2.66, depth=0.05, full=(0.55, 5.55))
    s.front_glass(5.70, 6.75, [(1, "blind")], z0=0.85, z1=2.40, transom=2.0, base_mat="IW_Bldg_ShopTileMoss", frame=BROWN); s.paper("p_seal", 6.92, 1.62, 0.006, tilt=-0.02)
    door(s.mb, F, 7.54, 0.8, 2.0, "back", z=s.base, canopy=True); s.blade("kureda_v", 0.62, 3.75, d0=0.34)
    s.dm.poly_n([F.P(4.4, 4.6, 0.176), F.P(6.2, 4.6, 0.176), F.P(6.2, 5.6, 0.176), F.P(4.4, 5.6, 0.176)], F.n, "IW_Window_Dark", rect_uv((0.02, 0.77, 0.23, 0.98)))
    for x0, x1, y0, y1 in ((4.34, 6.26, 4.54, 4.60), (4.34, 6.26, 5.60, 5.66), (4.34, 4.40, 4.60, 5.60), (6.20, 6.26, 4.60, 5.60), (5.27, 5.33, 4.60, 5.60)):
        fbox(s.dm, F, x0, x1, y0, y1, 0.17, 0.20, "IW_Bldg_AluFrame")


def _matsukaze(s):
    """Coffee house of 1977, closed: brick to the hip, curtains drawn, half-timbering nailed on white plaster, a round wooden plaque."""
    F, W = s.F, s.W
    s.shell("IW_Bldg_PlasterWhite", "IW_Bldg_MortarBeige", "mask", low="IW_Bldg_BrickTile", z_low=3.12, roof="IW_Roof_MetalRed", coping=BROWN); T_ = "IW_Bldg_TimberDark"
    s.front_glass(0.70, 4.60, [(1.1, "win"), (1.0, "win"), (1.1, "win")], z0=0.95, z1=2.42, transom=2.05, frame=BROWN, base_mat="IW_Bldg_BrickTile")
    s.awning("a_matsukaze", 2.65, 2.98, drop=0.42, ribs=4, sag=0.038, torn=[(0.55, 0.66, 0.5)])
    if s.niche(5.05, 6.45, 0.95, 1.95, 0.42, wall="IW_Bldg_ShopCream", floor="IW_Bldg_ShopCream"):            # case of the wax dishes, empty
        frect(s.mb, F, 5.05, 6.45, 0.95, 1.95, -0.02, "IW_Window_Dark", rect_uv((0.27, 0.80, 0.36, 0.95)))
    for x0, x1, y0, y1 in ((4.98, 6.52, 0.88, 0.95), (4.98, 6.52, 1.95, 2.02), (4.98, 5.05, 0.95, 1.95), (6.45, 6.52, 0.95, 1.95)):
        fbox(s.dm, F, x0, x1, y0, y1, -0.03, 0.035, BROWN)
    door(s.mb, F, 7.4, 0.8, 2.0, "carved", z=s.base, canopy=False, frame=BROWN); fbox(s.mb, F, 6.72, W - 0.05, 2.36, 2.44, 0.0, 0.50, BROWN)
    for z, t in ((3.12, 0.17), (4.12, 0.12), (6.86, 0.17)):                                                      # boards
        fbox(s.mb, F, 0.0, W, z, z + t, 0.0, 0.035, T_)
    for a in (0.0, 1.55, 3.80, 5.20, 7.45, W - 0.14):
        fbox(s.mb, F, a, a + 0.14, 3.29, 6.86, 0.0, 0.030, T_)
    for a0, a1 in ((0.14, 1.55), (W - 0.14, 7.59)):
        P = F.P; w = 0.13 if a1 > a0 else -0.13; s.mb.poly_n([P(a0, 4.26, 0.024), P(a0 + w, 4.26, 0.024), P(a1, 6.84, 0.024), P(a1 - w, 6.84, 0.024)], F.n, T_)
    q = board_of("matsukaze"); n = 18; u = q["uv"]; c = [(math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)) for i in range(n)]; a, z, r = 4.57, 5.35, 0.53
    s.mb.poly_n([F.P(a + x * r, z + y * r, 0.13) for x, y in c], F.n, "IW_Bldg_ShopBoards", [((u[0] + u[2]) / 2 + x * (u[2] - u[0]) * 0.482, (u[1] + u[3]) / 2 + y * (u[3] - u[1]) * 0.482) for x, y in c])
    for i in range(n):
        p, k = c[i], c[(i + 1) % n]; s.mb.poly_n([F.P(a + p[0] * r, z + p[1] * r, 0.0), F.P(a + k[0] * r, z + k[1] * r, 0.0), F.P(a + k[0] * r, z + k[1] * r, 0.13), F.P(a + p[0] * r, z + p[1] * r, 0.13)], (F.r[0] * (p[0] + k[0]), F.r[1] * (p[0] + k[0]), p[1] + k[1]), T_)
    s.win(2.74, 4.45, 1.55, 1.20, frame=BROWN, rail=True); s.win(6.40, 4.45, 1.55, 1.20, frame=BROWN)


def _miura(s):
    """Electrical goods, 1981: slats before the upper floor, the name in faded red, a washing machine nobody fetched."""
    F, W = s.F, s.W
    s.shell("IW_Bldg_MortarGrey", "IW_Bldg_MortarGrey", "lean", z_side=5.75, roof="IW_Roof_MetalBlue")
    s.shutters(0.45, 5.70, [(1, "blue_dent", 0.0), (1, "blue", 0.0), (1, "blue_dent", 0.03)], h=2.44, post="IW_Bldg_ShopCream", notices=[_note(HOLIDAY, 2)])
    s.clad(0.18, 0.45, 0.1, 2.66, "IW_Bldg_ShopSqWhite", 0.04); s.clad(5.70, 5.97, 0.1, 2.66, "IW_Bldg_ShopSqWhite", 0.04)
    s.board("miura", W / 2, 2.72, depth=0.22); s.louvres(0.80, W - 0.80, 3.84, 6.90, "IW_Bldg_ShopCream", d=0.22, pitch=0.16, upright=True); s.louvres(0.30, 0.79, 3.84, 6.90, "IW_Bldg_ShopRed", d=0.24, pitch=0.16, upright=True); s.louvres(W - 0.79, W - 0.30, 3.84, 6.90, "IW_Bldg_ShopRed", d=0.24, pitch=0.16, upright=True)
    s.win(2.6, 4.35, 1.65, 1.10); s.win(5.4, 4.35, 1.65, 1.10)
    s.washer(6.30, 0.05); s.paper("p_aircon", 5.835, 1.62, 0.046, tilt=0.02); door(s.mb, F, 7.04, 0.8, 2.0, "steel", z=s.base, canopy=False); tv_antenna(s.mb, -W / 2 + 1.0, -s.D / 2 + 1.6, s.H - 0.5, own_rng("aerial"))


def _yukishita(s):
    """Butcher, 1978: white tiles, red and white cloth, the counter under a dark sales window, one shutter."""
    F, W = s.F, s.W
    s.shell("IW_Bldg_SidingIvory", "IW_Bldg_WhitePanel", "mask", roof="IW_Roof_Galvalume"); s.frame("IW_Bldg_ShopSqWhite", 0.46, 0.40, 0.0, z1=3.26)
    s.shutters(0.60, 2.75, [(1, "steel", 0.0)], h=2.40, post="IW_Bldg_ShopRed", notices=[_note(OBON, 0)])
    s.front_glass(2.95, 5.35, [(1, "blind"), (1, "win")], z0=1.26, z1=2.40, transom=2.02, base_mat="IW_Bldg_ShopSqWhite"); s.showcase(4.15, 2.2, d0=0.012, depth=0.46)
    s.skin(2.75, 2.95, 0.1, 2.46, "IW_Bldg_ShopSqWhite", d=0.04); s.skin(5.35, 5.60, 0.1, 2.46, "IW_Bldg_ShopSqWhite", d=0.04); s.paper("p_croquette", 3.35, 1.62, -0.052)
    s.awning("a_yukishita", 3.35, 3.20, drop=0.42, ribs=6); s.board("yukishita", 3.35, 3.40, depth=0.14)
    door(s.mb, F, 6.17, 0.8, 2.0, "steel", z=s.base, canopy=False); s.win(1.95, 4.50, 1.65, 1.15, cover="slab"); s.win(4.05, 4.80, 0.75, 0.80, small=True); s.win(5.75, 4.50, 1.20, 1.15, cover="slab", amado="IW_Bldg_Amado"); s.flue(s.L, s.D - 1.3, 2.4, 6.2, 0.10)


def _tabata(s):
    """Liquor, rice and tobacco, 1980: green awning in rags, enamel plates, a rusty sign; closed for years."""
    F, W = s.F, s.W
    s.shell("IW_Bldg_MortarBeige", "IW_Bldg_MortarBeige", "lean", z_side=5.75, roof="IW_Roof_MetalRed"); s.frame("IW_Bldg_ShopTileSlate", 0.44, 0.36, 0.0, z1=3.30)
    s.shutters(0.60, 4.75, [(1, "grey_rust", 0.0), (1, "green", 0.06)], post=RUST, notices=[])
    s.awning("a_tabata", 2.72, 3.20, drop=0.48, ribs=5, sag=0.050, torn=[(0.55, 0.80, 0.85), (0.05, 0.10, 0.5)], pipe=RUST); s.board("tabata", 3.05, 3.42, depth=0.14, rim=RUST)
    s.plate("tabako", 5.02, 1.72); s.plate("shio", 5.02, 1.06); door(s.mb, F, 5.69, 0.8, 2.0, "back", z=s.base, canopy=True); s.win(1.85, 4.52, 1.65, 1.10, cover="tin", rail=True); s.win(4.70, 4.52, 1.65, 1.10, cover="tin", amado="IW_Bldg_AmadoBrown", closed_p=1.0)
    s.tin(4.94, 0.10, 1, mat=RUST)


def _aoyagi(s):
    """Scrolls, sliding doors and screens, the oldest of the row: boards to the lintel, a lean-to of sheet over the shutters, tiles above."""
    F, W = s.F, s.W; T_ = "IW_Bldg_TimberDark"
    s.shell("IW_Bldg_MortarGrey", "IW_Bldg_MortarGrey", "gable", low=T_, z_low=3.10, roof="IW_Roof_TileGrey", pitch=0.42); z = 3.42; e = 0.62; k = 0.30
    s.shutters(0.70, 5.90, [(1, "brown", 0.0), (1, "brown", 0.0), (1, "brown", 0.02)], h=2.30, post=T_, notices=[_note(OBON, 1)]); s.board("aoyagi", 3.30, 2.46, depth=0.05, rim=T_)
    P = F.P; m = "IW_Roof_MetalRed"
    s.mb.poly_n([P(-0.12, z, 0.0), P(W + 0.12, z, 0.0), P(W + 0.12, z - k, e), P(-0.12, z - k, e)], (F.n[0], F.n[1], 2.0), m); s.mb.poly_n([P(-0.12, z - 0.04, 0.0), P(W + 0.12, z - 0.04, 0.0), P(W + 0.12, z - k - 0.04, e), P(-0.12, z - k - 0.04, e)], (-F.n[0], -F.n[1], -2.0), "IW_Bldg_Soffit")
    frect(s.mb, F, -0.12, W + 0.12, z - k - 0.04, z - k, e, m)
    for x, sg in ((-0.12, -1), (W + 0.12, 1)):
        s.mb.poly_n([P(x, z, 0), P(x, z - 0.04, 0), P(x, z - k - 0.04, e), P(x, z - k, e)], (F.r[0] * sg, F.r[1] * sg, 0), m)
    for i in range(int(W / 0.9) + 1):
        x = 0.06 + (W - 0.20) * i / int(W / 0.9); fbox(s.dm, F, x, x + 0.075, 2.94, 3.02, 0.0, e - 0.08, T_); fbox(s.dm, F, x + 0.005, x + 0.070, 2.60, 2.94, 0.0, 0.07, T_)
    tube(s.dm, [P(-0.10, z - k - 0.02, e + 0.06), P(W + 0.10, z - k - 0.045, e + 0.06)], 0.05, "IW_Bldg_PipeBrown", sides=5, half=True, up=(0, 0, 1))
    door(s.mb, F, 7.11, 0.8, 2.0, "back", z=s.base, canopy=False, frame=BROWN); s.blade("aoyagi_v", W - 0.42, 3.62, rim=RUST)
    for a in (1.9, 4.9):
        s.win(a, 4.15, 1.65, 1.15, frame=BROWN); frect(s.dm, F, a - 0.92, a + 0.92, 4.05, 5.38, 0.085, "IW_Bldg_Lattice", [(0, 0), (1.84, 0), (1.84, 1), (0, 1)])
        for zz in (4.02, 5.36):
            fbox(s.dm, F, a - 0.95, a + 0.95, zz, zz + 0.045, 0.02, 0.095, BROWN)


def _shigisawa(s):
    """Painter: his own house is his sample card. Cans at the door, the ladder on its hooks."""
    F, W = s.F, s.W; a1, a2 = s.fl[1], s.fl[2]
    s.shell("IW_Bldg_MortarBeige", "IW_Bldg_SidingCream", "mask", roof="IW_Roof_MetalBlue", low="IW_Bldg_SidingBlue", z_low=3.22); fbox(s.mb, F, 0, W, 3.20, 3.28, 0.0, 0.03, "IW_Bldg_Fascia")
    s.shutters(0.45, 4.45, [(1, "blue", 0.0)], h=2.55, hood="IW_Bldg_Fascia", notices=[_note(("n_parking", 0.46, 0.294), 0)]); s.board("shigisawa", 2.75, 3.42, depth=0.10); s.ladder(0.75, 0.02, z=4.62, L=3.4, n=12)
    door(s.mb, F, 5.53, 0.8, 2.0, "steel", z=s.base, canopy=True); s.tin(4.80, 0.06, 3); s.tin(4.80, 0.32, 1, mat="IW_Bldg_ShopRed"); s.paper("p_paint", 4.80, 1.75, 0.005)
    s.win(5.35, a1 + 1.15, 1.20, 1.10, cover="tin"); s.bal(2.55, 3.4, a2, laundry=True); s.win(5.35, a2 + 0.95, 1.20, 1.10)


def _ayukai(s):
    """Florist: striped cloth, green tiles, the bucket stand outside the shutter."""
    F, W = s.F, s.W; a1, a2 = s.fl[1], s.fl[2]
    s.shell("IW_Bldg_PlasterWhite", "IW_Bldg_MortarBeige", "flat"); s.frame("IW_Bldg_ShopSqGreen", 0.42, 0.36, 0.0, z1=3.24)
    s.shutters(0.55, 4.30, [(1, "green", 0.0), (1, "cream", 0.0)], post="IW_Bldg_ShopGreen", notices=[_note(HOLIDAY, 1)])
    s.awning("a_ayukai", 2.42, 3.18, drop=0.40, ribs=4); s.buckets(1.55, 0.02, 2, 1.75, 0.65); s.buckets(3.62, 0.02, 1, 1.15, 0.35); s.paper("p_flower", 4.58, 1.62, 0.005)
    door(s.mb, F, 5.21, 0.8, 2.0, "carved", z=s.base, canopy=True); s.blade("ayukai_v", W - 0.40, 3.60); s.win(2.15, a1 + 1.0, 1.65, 1.15, cover="slab", rail=True); s.win(4.35, a1 + 1.25, 0.75, 0.80, small=True)
    s.win(1.95, a2 + 0.95, 1.65, 1.10, cover="slab", amado="IW_Bldg_Amado"); s.win(4.45, a2 + 0.95, 1.20, 1.10, cover="slab"); acunit(s.mb, F, 3.25, a2 - 0.72, bracket=True)


def _udono(s):
    """Barber, 1975: small blue tiles, frosted glass, the pole that turns until closing time."""
    F, W = s.F, s.W
    s.shell("IW_Bldg_PlasterWhite", "IW_Bldg_MortarGrey", "mask", low="IW_Bldg_ShopSqAqua", z_low=2.66, roof="IW_Roof_MetalBlue"); s.frame("IW_Bldg_ShopTileNavy", 0.40, 0.40, 0.42, z0=2.70)
    s.front_glass(0.55, 4.55, [(1.25, "blind"), (1.0, "door"), (1.0, "win")], z0=0.80, z1=2.42, transom=2.02, base_mat="IW_Bldg_ShopSqAqua"); s.board("udono", 2.55, 2.76, depth=0.16); s.barber_pole(5.15, 1.10, 0.22)
    fbox(s.mb, F, 0.40, 4.75, 2.52, 2.60, 0.0, 0.55, "IW_Bldg_Concrete"); door(s.mb, F, 6.31, 0.8, 2.0, "steel", z=s.base, canopy=True)
    s.win(2.05, 4.30, 1.65, 1.20, cover="slab", rail=True); s.win(5.05, 4.30, 1.65, 1.20, cover="slab"); s.drum(4.86, s.base, 0.22, 0.13, 0.24, "IW_Bldg_PotTerracotta", 8, top=False, r1=0.16); s.drum(4.86, s.base + 0.20, 0.22, 0.12, 0.42, "IW_Bldg_PlantLeafDark", 7, r1=0.24)


def _shirasagi(s):
    """Dry cleaner, 1991: blue awning, a wide window with drawn blinds, the pipe of the boiler."""
    F, W = s.F, s.W; a1, a2 = s.fl[1], s.fl[2]
    s.shell("IW_Bldg_WhitePanel", "IW_Bldg_WhitePanel", "mask", roof="IW_Roof_Galvalume"); s.frame("IW_Bldg_ShopSqWhite", 0.40, 0.0, 0.0, z1=3.26)
    s.shutters(0.55, 3.05, [(1, "blue", 0.0)], h=2.42, notices=[_note(OBON, 0)]); s.front_glass(3.25, 7.05, [(1.2, "blind"), (1.0, "door"), (1.2, "blind")], z0=0.55, z1=2.42, base_mat="IW_Bldg_ShopSqWhite")
    s.awning("a_shirasagi", 3.75, 3.20, drop=0.36, ribs=7); s.board("shirasagi", 3.75, 3.40, depth=0.14); s.paper("p_price", 3.80, 1.55, -0.055); door(s.mb, F, 7.82, 0.8, 2.0, "carved", z=s.base, canopy=True)
    s.win(1.95, a1 + 1.15, 1.65, 1.10, cover="slab"); s.win(5.05, a1 + 1.15, 1.65, 1.10, cover="slab", amado="IW_Bldg_Amado"); s.win(7.55, a1 + 1.35, 0.75, 0.75, small=True); s.bal(5.10, 4.2, a2, laundry=True, ac=True); s.win(1.75, a2 + 0.95, 1.65, 1.10); s.flue(s.R, 1.6, 2.2, s.top - 0.4, 0.13)


# =============================================================================================== shops with a room behind the glass
def _glass(s, edges, door_i, head, front, **kw):
    from .shops import shopfront
    shopfront(s.mb, s.F, edges[0], edges[-1], head, lit=kw.pop("lit", True), rng=s.rng, door_at=door_i, floor=s.base, frame=front, edges=edges, **kw)


def _hibari(s):
    """Chemist, 1988: concrete frame in white mosaic, glass over the whole width, red letters on the roof."""
    F, W = s.F, s.W; a1, a2 = s.fl[1], s.fl[2]
    s.shell("IW_Bldg_MosaicWhite", "IW_Bldg_ConcreteWhite", "flat"); _glass(s, [0.55, 3.15, 6.0, 7.9, 9.70, 11.45], 2, 2.62, "IW_Bldg_AluFrame", sill="IW_Bldg_ShopSqGreen")
    s.board("hibari_band", 6.0, 2.72, "shop", depth=0.20, full=(0.40, 11.60)); bevel_slab(s.mb, F, 0.0, W, 3.24, 3.36, 0.0, 0.42, "IW_Bldg_Concrete", bev=0.015)
    for x in (0.0, 3.86, 7.72, W - 0.42):
        fbox(s.mb, F, x, x + 0.42, 3.36, s.H - 0.52, 0.0, 0.10, "IW_Bldg_MosaicWhite", extra_skip=[(0, 0, -1)])
    fbox(s.mb, F, 0.0, W, s.H - 0.52, s.H - 0.05, 0.0, 0.104, "IW_Bldg_MosaicWhite")
    for zf in (a1, a2):
        for m in (2.14, 6.0, 9.86):
            window(s.mb, F, m, zf + 0.95, 2.9, 1.35, s.rng, office=True, hisashi=0)
    z = s.H + 0.28; d0 = -0.62; s.board("hibari_roof", W / 2, z, "shop", depth=0.26, d0=d0)
    for i in range(6):
        a = W / 2 - 3.8 + 7.6 * i / 5
        for p, q in (((a, s.H - 0.45, d0 + 0.05), (a, z + 1.10, d0 + 0.05)), ((a, s.H - 0.45, d0 - 0.75), (a, z + 0.95, d0 + 0.02))):
            tube(s.dm, [F.P(*p), F.P(*q)], 0.028, RUST if i % 2 else STEEL, sides=4)
    for zz in (z + 0.25, z + 0.85):
        tube(s.dm, [F.P(W / 2 - 3.9, zz, d0 - 0.03), F.P(W / 2 + 3.9, zz, d0 - 0.03)], 0.022, STEEL, sides=4)


def _obaido(s):
    """Sweets: the yellow board with the brush letters over a wine-red cloth, brown tiles round white plaster."""
    F, W = s.F, s.W
    s.shell("IW_Bldg_PlasterWhite", "IW_Bldg_MortarBeige", "mask", roof="IW_Roof_MetalRed"); s.frame("IW_Bldg_ShopTileBrown", 0.44, 0.44, 0.42); _glass(s, [0.55, 2.05, 3.73, 5.40, 6.95], 1, 2.60, BROWN, sill="IW_Bldg_ShopTileBrown")
    s.awning("a_obaido", W / 2, 3.18, drop=0.30, ribs=5, sag=0.016); s.board("obaido", W / 2, 3.38, "shop", depth=0.20, rim=BROWN)
    s.win(2.35, 4.52, 1.65, 1.20, cover="tin", frame=BROWN, rail=True); s.win(5.25, 4.52, 1.20, 1.20, cover="tin", frame=BROWN)


def _tsukishiro(s):
    """Estate agent, 1992: cream tiles over the whole front, a green box with one dead tube, lists of flats in the glass."""
    F, W = s.F, s.W; a1, a2 = s.fl[1], s.fl[2]
    s.shell("IW_Bldg_ShopTileCream", "IW_Bldg_MortarGrey", "flat"); _glass(s, [0.45, 2.165, 4.03, 5.85, 7.61], 1, 2.62, "IW_Bldg_AluFrame", sill="IW_Bldg_ShopTileSlate"); s.board("tsukishiro", W / 2, 2.74, "shop", depth=0.24, full=(0.12, W - 0.12))
    for a in (2.05, 6.0):
        window(s.mb, F, a, a1 + 0.95, 2.6, 1.30, s.rng, office=True, hisashi=0)
    for z in (a2 - 0.16, s.H - 0.55):
        fbox(s.mb, F, 0.0, W, z, z + 0.14, 0.0, 0.06, "IW_Bldg_Concrete")
    s.bal(2.75, 4.0, a2, laundry=True, ac=True); s.win(6.25, a2 + 0.95, 1.65, 1.15, cover="slab")


def _arai(s):
    """Tatami maker, 1974: plaster and moss-green tiles, the red of the sign has gone pink, one corner of it is broken."""
    F, W = s.F, s.W; a1, a2 = s.fl[1], s.fl[2]
    s.shell("IW_Bldg_MortarGrey", "IW_Bldg_MortarGrey", "mask", roof="IW_Roof_MetalBlue"); s.frame("IW_Bldg_ShopTileMoss", 0.36, 0.36, 0.42); _glass(s, [0.42, 2.26, 4.22, 6.06], 1, 2.58, "IW_Bldg_AluFrame", sill="IW_Bldg_ShopTileMoss")
    fbox(s.mb, F, 0.36, W - 0.36, 2.62, 2.70, 0.0, 0.50, "IW_Bldg_Concrete"); s.board("arai", W / 2, 2.78, "shop", depth=0.18)
    s.win(2.0, a1 + 0.95, 1.65, 1.15, cover="tin", rail=True); s.win(4.65, a1 + 0.95, 1.20, 1.15, cover="tin"); s.win(2.0, a2 + 0.90, 1.65, 1.10, cover="tin", amado="IW_Bldg_Amado", closed_p=1.0); s.win(4.65, a2 + 0.90, 1.20, 1.10, cover="tin")


def _kaneko(s):
    """Noodles in a pencil of a house: boards round the front, black board, a red paper lantern, the family's washing over it."""
    F, W = s.F, s.W; a1, a2 = s.fl[1], s.fl[2]
    s.shell("IW_Bldg_SidingMetal", "IW_Bldg_SidingMetal", "flat", low="IW_Bldg_TimberDark", z_low=3.30); _glass(s, [0.30, 2.16, 3.95, 5.88], 0, 2.60, BROWN, sill="IW_Bldg_TimberDark"); s.board("ramen", 3.55, 2.74, "shop", depth=0.12, rim=BROWN, full=(0.30, W - 0.30))
    fbox(s.mb, F, -0.02, W + 0.02, 3.30, 3.38, 0.0, 0.46, BROWN); s.blade("kaneko_v", W - 0.42, 3.55, "shop"); lantern(s, 2.35, 1.72, 0.30)
    s.win(1.75, a1 + 1.0, 1.65, 1.10); s.win(4.05, a1 + 1.25, 0.75, 0.75, small=True); s.bal(W / 2, 3.6, a2, laundry=True)


def lantern(s, a, z, d, r=0.17, h=0.44):
    """Red paper lantern."""
    pr = [(0.55, 0.0), (0.92, 0.18), (1.0, 0.5), (0.92, 0.82), (0.55, 1.0)]
    for (r0, h0), (r1, h1) in zip(pr, pr[1:]):
        s.drum(a, z + h0 * h, d, r * r0, (h1 - h0) * h, "IW_Bldg_ShopRed", 10, r1=r * r1, top=False)
    for zz in (z - 0.035, z + h):
        s.drum(a, zz, d, r * 0.60, 0.035, DARK, 10)
    s.dm.poly_n([s.F.P(a + r * 0.6 * math.cos(t), z - 0.035, d + r * 0.6 * math.sin(t)) for t in [2 * math.pi * i / 10 for i in range(10)]], (0, 0, -1), DARK); fbox(s.dm, s.F, a - 0.008, a + 0.008, z + h + 0.03, z + h + 0.16, d - 0.008, d + 0.008, DARK, skip_back=False); fbox(s.dm, s.F, a - 0.012, a + 0.012, z + h + 0.15, z + h + 0.175, 0.0, d + 0.02, DARK)


# =============================================================================================== garages and stores
def _garage(s, kind):
    """What a type C house without a shop is: the family over its garage, a builder's store in ribbed sheet, a former shop with a car in it. The doors keep their places."""
    F, W, b = s.F, s.W, s.b; left = s.rng.random() < 0.5 if b["id"] != "b_origin_garage" else False; sw = float(b.get("shutter_width") or min(3.5, W - 2.0)); s0 = 0.4 if left else W - 0.4 - sw; s1 = s0 + sw; ad = s1 + 0.9 if left else s0 - 0.9; far = W - 0.35 if left else 0.35
    r = s.r; T_ = "IW_Bldg_TimberDark"; top = s.H; free = (ad + 0.55, W - 0.3) if left else (0.3, ad - 0.55); fm = (free[0] + free[1]) / 2; wide = free[1] - free[0]; sm = (s0 + s1) / 2
    if kind == "sheet":                                                                  # store of a small firm, ribbed sheet all round
        s.shell("IW_Bldg_SidingMetal", "IW_Bldg_SidingMetal", "lean", z_side=top - 1.25, roof="IW_Roof_Galvalume"); s.shutters(s0, s1, [(1, "steel", 0.0)], h=2.5, notices=[_note(("n_parking", 0.52, 0.332), 0)])
        hood(s, s0, s1, 2.5, 0.40); door(s.mb, F, ad, 0.85, 2.0, "steel", z=s.base, canopy=True); porch_lamp(s.mb, F, ad, 0.85, s.base, z_canopy=s.base + 2.22)
        if b["id"] == "b_origin_garage":
            s.board("gone_b", 2.45, 5.35, depth=0.08); s.win(1.75, 3.95, 1.65, 0.95); s.win(5.85, 4.25, 1.65, 1.0, grille=True)
        else:
            for a in (W * 0.3, W * 0.72):
                s.win(a, 4.3, 1.55, 0.95)
    elif kind == "box":                                                                  # a front of ribbed sheet nailed before the old house, no window left
        s.shell("IW_Bldg_MortarGrey", "IW_Bldg_WhitePanel", "lean", z_side=top - 1.25, roof="IW_Roof_MetalBlue"); s.case(0.16, W - 0.16, 3.10, top - 0.08, "IW_Bldg_SidingBlue" if r.random() < 0.5 else "IW_Bldg_SidingCream", 0.15)
        s.shutters(s0, s1, [(1, "grey_rust", 0.0), (1, "grey", 0.03)], h=2.46, hood=None, post=RUST, notices=[_note(("n_parking", 0.52, 0.332), 1)]); door(s.mb, F, ad, 0.85, 2.0, "back", z=s.base, canopy=True); porch_lamp(s.mb, F, ad, 0.85, s.base, z_canopy=s.base + 2.22)
        s.board("gone_a", min(max(sm, 2.1), W - 2.1), 4.65, depth=0.08, d0=0.15); fbox(s.mb, F, 0.10, W - 0.10, 2.94, 3.02, 0.0, 0.55, STEEL)
    elif kind == "former":                                                               # a shop once: frame of tiles, the bare pipes of an awning, a car behind the shutters
        s.shell("IW_Bldg_MortarBeige", "IW_Bldg_MortarBeige", "lean", z_side=top - 1.20, roof="IW_Roof_MetalRed"); s.frame("IW_Bldg_ShopTileBrown", 0.32, 0.32, 0.40)
        s.shutters(s0 + 0.04, s1, [(1, "cream", 0.0), (1, "grey_rust", 0.0)], h=2.46, post=RUST, notices=[_note(("n_parking", 0.52, 0.332), 0)]); s.frame_only(sm, sw - 0.1, 3.12, out=0.80); s.board("gone_a", sm, 3.30, depth=0.08, rim=RUST)
        door(s.mb, F, ad, 0.85, 2.0, "back", z=s.base, canopy=True); porch_lamp(s.mb, F, ad, 0.85, s.base, z_canopy=s.base + 2.22); s.win(W * 0.30, 4.40, 1.65, 1.10, cover="tin", rail=True); s.win(W * 0.72, 4.40, 1.20, 1.10, cover="tin", amado="IW_Bldg_AmadoBrown", closed_p=1.0)
    elif kind == "barn":                                                                 # store with a loft door
        tone = r.choice(("IW_Bldg_SidingCream", "IW_Bldg_SidingGreen", "IW_Bldg_SidingIvory")); s.shell(tone, tone, "gable", roof="IW_Roof_MetalRed", pitch=0.30); s.shutters(s0, s1, [(1, "green", 0.0)], h=2.62, notices=[_note(("n_parking", 0.52, 0.332), 0)]); hood(s, s0, s1, 2.62, 0.34)
        door(s.mb, F, ad, 0.85, 2.0, "steel", z=s.base, canopy=True); porch_lamp(s.mb, F, ad, 0.85, s.base, z_canopy=s.base + 2.22); a = W / 2; zf = 3.42
        for x0, x1 in ((a - 0.95, a + 0.01), (a - 0.01, a + 0.95)):
            fbox(s.mb, F, x0, x1, zf, zf + 1.85, 0.0, 0.05 if x0 < a - 0.5 else 0.056, "IW_Bldg_SidingBrown")
        fbox(s.dm, F, a - 1.15, a + 1.15, zf + 1.85, zf + 1.95, 0.0, 0.12, DARK); fbox(s.dm, F, a - 1.15, a + 1.15, zf - 0.06, zf, 0.0, 0.10, DARK); fbox(s.dm, F, a + 0.08, a + 0.11, zf + 0.7, zf + 1.0, 0.056, 0.10, STEEL)
        pipe = [F.P(a, zf + 2.25, 0.0), F.P(a, zf + 2.25, 0.85)]; tube(s.dm, pipe, 0.04, DARK, sides=4); tube(s.dm, [F.P(a, zf + 2.25, 0.75), F.P(a, zf + 1.98, 0.75)], 0.012, DARK, sides=4)
        if wide > 1.6:
            s.win(fm, 1.35, 1.2, 0.80, grille=True)
    else:                                                                                # "home": garage and front door below, the family above
        old = kind == "home_old"; wall = wall_mat_of(b); s.shell(wall, wall, "gable", roof="IW_Roof_TileGrey" if old else "IW_Roof_SlateGrey", pitch=0.40 if old else 0.36, low="IW_Bldg_SidingBrickBrown" if r.random() < 0.4 else ("IW_Bldg_SidingBrickCream" if r.random() < 0.5 else None), z_low=3.02)
        fbox(s.mb, F, 0.0, W, 3.00, 3.09, 0.0, 0.028, "IW_Bldg_FasciaBrown" if old else "IW_Bldg_Fascia"); s.shutters(s0, s1, [(1, "brown" if old else "steel", 0.0)], h=2.42, notices=[_note(("n_parking", 0.52, 0.332), 0)] if r.random() < 0.6 else []); hood(s, s0, s1, 2.42, 0.30, BROWN if old else STEEL)
        door(s.mb, F, ad, 0.85, 2.0, ("carved", "carved", "modern"), z=s.base, canopy=True); porch_lamp(s.mb, F, ad, 0.85, s.base, z_canopy=s.base + 2.22); tall = s.fl[1]
        if wide > 1.25:
            s.win(fm, 1.40, min(0.75, wide - 0.4), 0.75, small=True, grille=True)
        if W > 6.4:
            side = 1 if left else -1; s.bal(sm if W > 7.6 else W / 2, min(3.6, W - 1.2), tall, laundry=True, amado="IW_Bldg_AmadoBrown" if old else None); x = ad + 0.15 * side; s.win(min(max(x, 1.1), W - 1.1), tall + 0.95, 1.20, 1.10, amado="IW_Bldg_AmadoBrown" if old else "IW_Bldg_Amado")
        else:
            s.win(W * 0.30, tall + 0.95, 1.20, 1.10, cover="tin", rail=True); s.win(W * 0.72, tall + 0.95, 1.20, 1.10, cover="tin")


def hood(s, a0, a1, h, d, mat=STEEL):
    """Box of a roller shutter over the opening."""
    from .core import pole_pieces
    for b0, b1, dd in pole_pieces(s.F, a0 - 0.1, a1 + 0.1, h + 0.2, d):
        bevel_slab(s.mb, s.F, b0, b1, h, h + 0.40, 0.0, dd, mat, bev=min(0.02, dd / 3)); fbox(s.dm, s.F, b0 + 0.004, b1 - 0.004, h - 0.008, h - 0.001, 0.02, max(0.03, dd - 0.02), DARK, skip_back=False)


_SHOPS = {"b_origin_cream3": _yugiri, "b_pref2_motoshop": _nobe, "b_r122n_04": _marusan, "b_r122n_05": _kobato, "b_r122n_08": _kureda, "b_r122n_11": _matsukaze, "b_r122s_01": _miura, "b_r122s_14": _yukishita,
          "b_p2nw_06": _tabata, "b_p2se_03": _aoyagi, "b_p2se_07": _shigisawa, "b_rrd_00": _ayukai, "b_mlnw_02": _udono, "b_lal_02": _shirasagi, "b_west_pharmacy3": _hibari, "b_pref2_yellowsign": _obaido,
          "b_r122n_06": _tsukishiro, "b_r122s_02": _arai, "b_p2nw_02": _kaneko}
_GARAGES = {"b_origin_garage": "sheet", "b_r122n_02": "home", "b_p2nw_01": "barn", "b_p2nw_09": "former", "b_p2se_04": "home_old", "b_lal_03": "home_old", "b_lar_00": "box", "b_u2_c_008": "home", "b_u2_c_014": "sheet", "b_u2_c_029": "barn", "b_u2_c_034": "box"}


def build_shop_house(mb, b, rng):
    """W§4 C: a shop, a former shop or a garage on the ground floor, the family above."""
    if b["id"] == "b_p3_store":
        from .shopstore import build_store
        return build_store(mb, b, rng)
    roof0 = b.setdefault("_roof", b["roof"]); b["roof"] = roof0; base = 0.1; fl, sh, _ = storey_plan(b, base, ground_h=3.2)
    s = Shop(mb, b, base, fl, rng); rng.random()                                           # (the old choice of a lit sign: the places of the doors follow after it)
    fn = _SHOPS.get(b["id"])
    if fn:
        if b.get("ground") == "shop_glass":
            rng.random()
        fn(s)
    else:
        kind = _GARAGES.get(b["id"]) or own_rng("garage").choice(("home", "home_old", "barn", "former", "box") if roof0 != "flat" else ("sheet", "box", "former")); _garage(s, kind)
    if s.kind != "flat":
        b["roof"] = "masked"                                                                 # no parapet: roof_kit() has nothing to put there
    ups = [z for z in fl[1:] if z + 2.35 < s.top]
    amado = "IW_Bldg_Amado" if s.r.random() < 0.5 else None
    for F2 in (s.R, s.B, s.L):
        side_windows(mb, F2, ups, sh, rng, density=0.45, amado=amado)
    Fside = s.R if s.r.random() < 0.5 else s.L
    if len(fl) > 1:
        acunit(mb, Fside, Fside.L * 0.5, fl[1] + 0.2, bracket=True)
    gas_meter(mb, Fside, 1.0)
    if s.kind == "flat":
        rainpipe(mb, s.L, s.D - 0.35, s.top)
    back_fill(mb, b, s.B, base, [fl[0]] + ups, "shop")
    for F2 in (s.R, s.L):
        side_fill(mb, F2, base, "shop")
    if s.kind == "flat":
        flat_rainpipe(mb, s.B, s.top)
