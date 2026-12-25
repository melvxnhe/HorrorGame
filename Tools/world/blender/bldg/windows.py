"""windows.py - windows of every kind and period: frame, sashes, insect screen, glass with a room behind it, sill, rain shutters (roller, or sliding with their pocket), grilles, canopies, bamboo blinds,
bay windows, and the light of a lit window on the wall round it (that geometry: window_rims.py). Contracts: Design/AssetQuality/buildings/MODULES.md. Measures: research/F4_F8_openings_fittings.md.

How a window is put together (depths from the face of its frame, which stands `pr` before the wall):
    frame ring, 30 / 34 / 42 mm wide (jamb, head, sill)          0          its inner faces run back to the rear sash
    insect screen on one half                                    -4 mm      its net is the pane quad itself: the shader shows sash, glass and room behind it
    right sash, always the one in front as seen from the street  -22 mm     glass 8 mm behind its face
    left sash                                                    -54 mm
What one sees through the glass is a recipe of 16 bits in the texture coordinates (pane_uv; IwWindowRooms.cginc reads it), the same by day, in the evening and at night: the material only says whether the
lamp burns. Which rooms a home has, which of them are lit when, what hangs in them: class Home. New choices draw from rows of their own (own_rng), the old rows are drawn as before, so nothing else moves."""
import json
import math
import os

import window_rims
import wlib

from .core import CTX, FILL, M, MATERIALS, REPO, STATS, T, V, Fa, dmb, dot, fbox, fill_on, mul, own_rng, pole_pieces, poles_on, props_on, slots
from .walls import cut

# ------------------------------------------------------------------------------------------------ materials
# Shares of the core windows (LI-13): 9 % lit evening and night, 20 % only in the evening (their registry entries <name>_Night are dark glass: IwNightEmissives swaps them in the night scene), 5 % only at
# night; back-land houses keep more rooms lit at night. By day every window wears IW_Window_Dark (IwWorldConfig.DayDarkWindows). All of them show the same rooms: shader Iwatsuki/Window, IW_ROOM (looks/glass.json).
LAMP = (0.92, 0.92, 0.92)
FLAT_GLOW = 0.33             # mean light of a lit window as a share of its lamp: _FlatGlow in looks/glass.json, what the light bake sees
FLAT = (1.00, 0.92, 0.95, 0.88, 0.62, 1.00, 0.80, 0.90, 0.90, 1.05, 0.85, 1.20, 1.15, 1.15, 0.95, 1.05)      # by cloth: IW_FLAT in IwWindowRooms.cginc
# two lamps per material, chosen by one bit of the pane: bulbs and warm tubes (2700, 3000 K) | neutral and cold ones (4000 to 5000, 6500 K); research 1.7: most Japanese rooms are lit white
TINT = {"LitWarm": ((1.0, 0.76, 0.50), (1.0, 0.86, 0.66)), "LitCool": ((0.97, 0.99, 0.90), (0.84, 0.95, 1.0)), "LitNight": ((0.97, 0.99, 0.90), (1.0, 0.81, 0.56))}


def _two(lit):
    return {"shader": "Iwatsuki/Window", "props": {"_TintA": list(TINT[lit][0]) + [1.0], "_TintB": list(TINT[lit][1]) + [1.0]}}      # (the shader is named here too: a material without one would be laid into the paint atlas)


M("IW_Window_Dark", (1, 1, 1), None, None, 0.93, extra={"shader": "Iwatsuki/Window"}, note="unlit glass of a house, with the room and the curtains behind it")
M("IW_Window_LitWarm", (1, 1, 1), None, None, 0.93, emission=LAMP, extra=_two("LitWarm"), note="warm lit window, evening and night (W§8)")
M("IW_Window_LitCool", (1, 1, 1), None, None, 0.93, emission=LAMP, extra=_two("LitCool"), note="window lit in neutral or cold white, evening and night")
M("IW_Window_LitNight", (1, 1, 1), None, None, 0.93, emission=LAMP, extra=_two("LitNight"), night=True, note="windows that light only in the night scene")
M("IW_Window_LitWarmEve", (1, 1, 1), None, None, 0.93, emission=LAMP, extra=_two("LitWarm"), note="warm lit window in the evening only; its _Night entry is dark glass (people go to bed)")
M("IW_Window_LitWarmEve_Night", (1, 1, 1), None, None, 0.93, extra={"shader": "Iwatsuki/Window"}, note="night state of IW_Window_LitWarmEve: unlit (same recipe)")
M("IW_Window_LitCoolEve", (1, 1, 1), None, None, 0.93, emission=LAMP, extra=_two("LitCool"), note="white lit window in the evening only")
M("IW_Window_LitCoolEve_Night", (1, 1, 1), None, None, 0.93, extra={"shader": "Iwatsuki/Window"}, note="night state of IW_Window_LitCoolEve: unlit")
# frames
M("IW_Bldg_SashSilver", (0.63, 0.65, 0.62), None, None, 0.42, 0.55, finish="alu")
M("IW_Bldg_SashBronze", (0.27, 0.23, 0.18), None, None, 0.40, 0.45, finish="alu_bronze")
M("IW_Bldg_SashBlack", (0.105, 0.105, 0.11), None, None, 0.38, 0.35, finish="alu_bronze")
M("IW_Bldg_SashWhite", (0.86, 0.86, 0.84), None, None, 0.45, 0.0, finish="steel_paint")
M("IW_Bldg_SashGrey", (0.58, 0.565, 0.54), None, None, 0.42, 0.35, finish="alu")
M("IW_Bldg_PullDark", (0.05, 0.05, 0.05), None, None, 0.3, 0.0, finish="plastic", note="recessed pulls and gaps of the sashes")
# shutters, grilles, blinds
M("IW_Bldg_Amado", (0.82, 0.82, 0.80), T("Amado"), T("Amado", "Normal"), 0.3, 0.3, note="rain shutters: u 0-0.5 roller slats, 0.5-0.75 sliding panel, 0.75-1 pocket; v in metres")
M("IW_Bldg_AmadoBrown", (0.60, 0.50, 0.42), T("Amado"), T("Amado", "Normal"), 0.3, 0.3)
M("IW_Bldg_Grille", (0.9, 0.9, 0.9), T("Grille"), None, 0.4, 0.5, cutout=True)
AMADO = ("IW_Bldg_Amado", "IW_Bldg_AmadoBrown")

# ------------------------------------------------------------------------------------------------ the recipe of a window
LIVING, LIVING_OLD, KITCHEN, KITCHEN_OLD, TATAMI, TATAMI_B, BED, CHILD, STUDY, STAIR, CORRIDOR, WASH, OFFICE, OFFICE_B, EMPTY, STORE = range(16)      # cells of Bldg_WinRooms
BARE, OPEN, LACE_DRAPE, HALF_DRAWN, SHUT, LACE, VENETIAN, VENETIAN_UP, ROLLER, SHOJI, VERTICAL, FROST, FROST_OLD, WIRED, CAFE, LOW_FROST = range(16)
IVORY, BEIGE, BROWN, MOSS, BLUE, ROSE, GREY, NAVY = range(8)
GLASS, NET, NET_OPEN, SUDARE = range(4)
FRAME_TONE = {"IW_Bldg_SashBronze": 0, "IW_Bldg_SashBlack": 0, "IW_Bldg_SteelDark": 0, "IW_Bldg_SashSilver": 1, "IW_Bldg_AluFrame": 1, "IW_Bldg_SashGrey": 1, "IW_Bldg_SashWhite": 2}      # else wood: 3


class Recipe:
    __slots__ = ("room", "hue", "alt", "cloth", "thing")

    def __init__(self, room=LIVING, hue=0, alt=0, cloth=LACE, thing=0):
        self.room, self.hue, self.alt, self.cloth, self.thing = room, hue, alt, cloth, thing


def pane_uv(k, q0, q1, r0, r1, pane=GLASS, thing=None):
    """Corners of a pane that covers q0-q1 x r0-r1 of the glass of its window (0-1, twelfths): whole numbers of 1/32 say what is behind it, the rest where on the window we are. With twelfths the player's
    16-bit texture coordinates hold every corner exactly."""
    i, j = k.room + 16 * k.hue + 128 * k.alt, k.cloth + 16 * (k.thing if thing is None else thing) + 64 * pane; u, v = [[(c - 128 + 0.125 + 0.75 * q) / 32.0 for q in p] for c, p in ((i, (q0, q1)), (j, (r0, r1)))]
    return [(u[0], v[0]), (u[1], v[0]), (u[1], v[1]), (u[0], v[1])]


# ------------------------------------------------------------------------------------------------ who lives here
_TYPES, _TV = {}, []


def _town():
    """Type of every building, and the windows behind which a television flickers (IwWorldBuilder.SmallLife.cs looks for dark panes there)."""
    if not _TYPES:
        with open(wlib.LAYOUT_PATH, encoding="utf-8") as f:
            _TYPES.update((b["id"], b["type"]) for b in json.load(f)["buildings"])
        with open(os.path.join(os.path.dirname(wlib.LAYOUT_PATH), "iwatsuki_smalllife.json"), encoding="utf-8") as f:
            _TV.extend(tuple(w) for t in json.load(f)["televisions"] for w in t["windows"])
    return _TYPES


def television(F, a, z):
    """Does a television flicker behind a window with its middle here?"""
    if CTX.xf is None:
        return False
    _town(); p = F.P(a, z); c, s = math.cos(CTX.xf[0]), math.sin(CTX.xf[0]); x, y = p[0] * c - p[1] * s + CTX.xf[1], p[0] * s + p[1] * c + CTX.xf[2]; return any(abs(t[0] - x) < 1.1 and abs(t[2] - y) < 1.1 and abs(t[1] - z) < 0.8 for t in _TV)


# room -> chance that its lamp burns (evening and night, evening only, night only) in a home where somebody is in: at 18:40 people cook, eat and sit; at 22:00 they bathe and go to bed
BURNS = {LIVING: (0.34, 0.42, 0.02), LIVING_OLD: (0.34, 0.42, 0.02), KITCHEN: (0.07, 0.58, 0.02), KITCHEN_OLD: (0.07, 0.58, 0.02), TATAMI: (0.10, 0.22, 0.05), TATAMI_B: (0.08, 0.16, 0.05), BED: (0.06, 0.12, 0.30),
         CHILD: (0.17, 0.26, 0.06), STUDY: (0.10, 0.10, 0.05), STAIR: (0.07, 0.16, 0.03), CORRIDOR: (0.05, 0.12, 0.04), WASH: (0.05, 0.22, 0.14), OFFICE: (0.10, 0.36, 0.0), OFFICE_B: (0.10, 0.36, 0.0), EMPTY: (0, 0, 0), STORE: (0.02, 0.05, 0.0)}
AT_HOME = 0.85


class Home:
    """One household or office: its taste, its lamps, and what it has decided about its rooms so far."""

    def __init__(self, key, kind):
        r = own_rng("home", *key); era = CTX.era; self.kind = kind; self.in_ = r.random() < AT_HOME; self.white = r.random() < 0.62; self.cold = r.random() < 0.30; self.hues = [r.choice((IVORY, BEIGE, BEIGE, BROWN, MOSS, GREY) if era in ("s40", "s50", "h1") else (IVORY, IVORY, BEIGE, GREY, GREY, BLUE, NAVY)), r.choice((IVORY, BEIGE, MOSS, BLUE, ROSE, ROSE, NAVY, GREY))]
        self.screens = r.random() < (0.72 if era in ("s40", "s50") else 0.82); self.left = r.random() < 0.6; self.empty = kind == "flat" and r.random() < 0.13; self.blinds = r.random() < (0.10 if era in ("s40", "s50") else 0.28); self.plants = r.random() < 0.4; self.rooms = {}

    def pick(self, F, a, z, w, h, kind, r):
        """Which room this window belongs to: a kitchen looks north or to the side, the living room and the balcony doors south; what a floor already has comes less often again."""
        if self.empty:
            return EMPTY
        old = CTX.era in ("s40", "s50"); mix = CTX.era == "h1"; up = z > 2.6; L = (LIVING_OLD, 1.0) if old else (LIVING, 0.7) if mix else (LIVING, 1.0); K = KITCHEN_OLD if old or mix and r.random() < 0.5 else KITCHEN; south = 0.5 + 0.5 * dot(F.n, _south()); tatami = {"s40": 1.5, "s50": 1.3, "h1": 0.9, "h10": 0.45, "r1": 0.2}[CTX.era]
        if self.kind == "office":
            t = {OFFICE: 2.0 if not old else 0.8, OFFICE_B: 1.3 if not old else 2.0, CORRIDOR: 0.25, STORE: 0.25} if kind not in ("small", "frosted", "louver", "slit") else {WASH: 1.2, CORRIDOR: 0.8, STORE: 0.6, OFFICE_B: 0.5}
        elif self.kind == "shed":
            t = {STORE: 3.0, OFFICE_B: 1.0}
        elif kind in ("small", "frosted", "louver", "slit"):
            t = {K: 2.6, STUDY: 0.6, WASH: 0.5} if self.kind == "flat" else {WASH: 1.6, CORRIDOR: 0.9, STAIR: 1.6, STUDY: 0.7} if up else {WASH: 2.6, CORRIDOR: 1.0, K: 1.3, STAIR: 0.7}
        elif self.kind == "flat":
            t = {L[0]: 3.0, TATAMI: 1.6 * tatami, BED: 0.8} if kind == "floor" else {BED: 1.6, CHILD: 0.9, TATAMI_B: 1.0 * tatami, STUDY: 0.6}
        elif up:
            t = {BED: 1.8, CHILD: 1.5, TATAMI_B: 1.1 * tatami, STUDY: 0.7, L[0]: 0.25} if kind != "floor" else {BED: 2.0, TATAMI: 1.3 * tatami, CHILD: 0.9, L[0]: 0.5}
        else:
            t = {L[0]: 0.6 + 2.2 * south, TATAMI: (0.4 + 1.4 * south) * tatami, K: 2.4 - 1.8 * south, STUDY: 0.35, TATAMI_B: 0.7 * tatami, WASH: 0.15}
        has = [q[1] for q in self.rooms]
        for q in t:
            t[q] *= 0.22 if q in has and q not in (OFFICE, OFFICE_B, STORE) else 1.0
        u = r.random() * sum(t.values())
        for q, s in t.items():
            u -= s
            if u < 0:
                break
        return q

    def window(self, F, a, z, w, h, kind, office):
        """(material of the lamp or None, Recipe)"""
        r = own_rng("room", round(F.o[0], 2), round(F.o[1], 2), round(a, 2), round(z, 2)); room = self.pick(F, a, z, w, h, kind, r); key = (int(z // 2.7), room); tv = television(F, a, z + h / 2)
        if tv:
            room = LIVING if CTX.era in ("h10", "r1") else LIVING_OLD; key = (key[0], room, "tv"); self.rooms[key] = (None, r.choice((SHUT, HALF_DRAWN)), self.hues[0], 0)
        if key not in self.rooms:
            u = r.random(); both, eve, night = BURNS[room]; lit = None
            if self.in_ or self.kind in ("office", "shed"):
                lit = "both" if u < both else "eve" if u < both + eve else "night" if u < both + eve + night else None
            white = True if self.kind == "office" else (self.white if r.random() < 0.85 else not self.white) if room not in (WASH, STAIR, CORRIDOR) else r.random() < 0.4
            lamp, alt = (("LitCool" if white else "LitWarm"), int(self.cold if white else r.random() < 0.55)) if lit != "night" else ("LitNight", int(not white)); self.rooms[key] = ("IW_Window_" + lamp + ("Eve" if lit == "eve" else "") if lit else None, self.cloth(room, kind, z, r), self.hues[0] if room in (LIVING, LIVING_OLD, TATAMI) else r.choice((self.hues[1], self.hues[1], BLUE if room == CHILD else IVORY, ROSE if room in (CHILD, BED) else BEIGE)), alt)
        lit, cloth, hue, alt = self.rooms[key]; small = kind in ("small", "frosted", "louver", "slit")
        if small and cloth not in (FROST, FROST_OLD, WIRED, BARE) or not small and cloth in (FROST, FROST_OLD, WIRED):      # another window of the same room, of another kind: its own cloth, the same lamp
            cloth = self.cloth(room, kind, z, r)
        thing = r.choice((1, 2, 3)) if r.random() < (0.62 if room in (WASH, KITCHEN, KITCHEN_OLD) else 0.0 if room == EMPTY else 0.42 + 0.2 * self.plants) * (0.35 if h > 1.6 else 1.0) else 0
        return lit, Recipe(room, hue, alt, cloth, thing)

    def cloth(self, room, kind, z, r):
        e = CTX.era; u = r.random(); old = e in ("s40", "s50")
        if room == EMPTY:
            return FROST if kind in ("small", "frosted", "louver") else BARE
        if room in (WASH, CORRIDOR) and kind not in ("sash", "floor", "office") or kind in ("frosted", "louver") or kind == "small" and u < 0.62 or kind == "slit" and u < 0.45:
            u = r.random(); return (FROST_OLD if u < 0.50 else WIRED if u < 0.72 else FROST) if old else (FROST if u < 0.62 else WIRED if u < 0.9 else FROST_OLD) if e == "h1" else FROST
        if room in (OFFICE, OFFICE_B):
            return _take(r, (VENETIAN, 4.5), (VENETIAN_UP, 2.8), (VERTICAL, 2.2), (ROLLER, 0.35), (BARE, 1.6))
        if room == STORE:
            return _take(r, (BARE, 2), (VENETIAN_UP, 1), (ROLLER, 1))
        if room in (TATAMI, TATAMI_B):
            return _take(r, (SHOJI, 3.2 if old else 2.4), (LACE_DRAPE, 1.6), (LACE, 1.2), (HALF_DRAWN, 0.8), (LOW_FROST, 1.6 if old and kind == "floor" else 0.0))
        if kind in ("small", "slit") or room == STAIR:
            return _take(r, (BARE, 1.4), (LACE, 1.6), (CAFE, 1.0), (ROLLER, 0.5 if not old else 0.1), (VENETIAN, 0.5))
        if room in (KITCHEN, KITCHEN_OLD):
            return _take(r, (CAFE, 1.7 if kind != "floor" else 0.0), (LACE, 1.8), (BARE, 0.9), (VENETIAN, 0.9), (LACE_DRAPE, 0.9), (ROLLER, 0.4))
        if self.blinds and r.random() < 0.55:
            return _take(r, (VENETIAN, 2), (VENETIAN_UP, 2), (ROLLER, 1.5), (VERTICAL, 0.8 if kind == "floor" else 0.0))
        low = z < 2.6                                          # on the ground floor people close more
        return _take(r, (LACE_DRAPE, 4.0), (HALF_DRAWN, 1.8), (SHUT, 1.8 if low else 1.4), (LACE, 1.1), (OPEN, 0.7 if low else 1.1), (LOW_FROST, 0.9 if old and kind == "floor" else 0.0), (CAFE, 0.0))


def _take(r, *q):
    u = r.random() * sum(s for _, s in q)
    for k, s in q:
        u -= s
        if u < 0:
            return k
    return q[0][0]


def _south():
    from .core import world_to_local_dir
    return world_to_local_dir(0.0, -1.0)


def home_of(F, a, z, office):
    """The home behind this place of a facade: one per house, one per flat, one per floor of an office building."""
    t = _town().get(CTX.bid, "A"); k = int(max(0.0, z) // 2.7)
    if office or t == "F":
        key, kind = ("office", k), "office"
    elif t == "E":
        n = max(2, int(round(F.L / 4.3))); i = min(n - 1, max(0, int(a / (F.L / n)))); key, kind = ("flat", k, i if F.n[1] < 0 or abs(F.n[0]) > 0.5 else n - 1 - i), "flat"      # the corridor side counts the flats from the other end
    elif t == "J":
        key, kind = ("shed",), "shed"
    elif t == "C":
        key, kind = ("shop" if k == 0 else "over the shop",), "office" if k == 0 and own_rng("ground").random() < 0.5 else "house"
    else:
        key, kind = ("house",), "house"
    H = CTX.notes.setdefault("homes", {})
    if key not in H:
        H[key] = Home(key, kind)
    return H[key]


def _old_draws(rng, small):
    """The draws of the windows of before round 1, in their order. -> was it a dark window?"""
    r = rng.random(); row = 3 if small else rng.randrange(3)
    if CTX.fill is not None:
        V().randrange(4)
    if r >= 0.34 and CTX.fill is not None and CTX.fill.get("night_extra", 0.0) > 0.0 and V().random() < CTX.fill["night_extra"]:
        return False
    return r >= 0.34


def glass_for(rng, small=False, office=False, F=None, a=0.0, z=0.9, w=1.65, h=1.1, kind="sash"):
    """(material, Recipe) of a window."""
    STATS["windows"] += 1; _old_draws(rng, small); lit, k = home_of(F or Fa((0, 0, 0), (1, 0, 0), (0, -1, 0), 8.0), a, z, office).window(F or Fa((0, 0, 0), (1, 0, 0), (0, -1, 0), 8.0), a, z, w, h, kind, office); return _count(lit, F, a, z), k


def _count(lit, F, a, z):
    """Back-land houses keep more rooms lit at night (their yards were pitch black). Counts for the report."""
    if lit is None and F is not None and CTX.fill is not None and CTX.fill.get("night_extra", 0.0) > 0.0 and own_rng("late", round(F.o[0], 2), round(F.o[1], 2), round(a, 2), round(z, 2)).random() < CTX.fill["night_extra"] and not television(F, a, z + 0.6):
        STATS["lit_night_backland"] = STATS.get("lit_night_backland", 0) + 1; lit = "IW_Window_LitNight"
    STATS["lit_night" if lit == "IW_Window_LitNight" else "lit_evening_only" if lit and lit.endswith("Eve") else "lit" if lit else "dark"] = STATS.get("lit_night" if lit == "IW_Window_LitNight" else "lit_evening_only" if lit and lit.endswith("Eve") else "lit" if lit else "dark", 0) + 1; return lit or "IW_Window_Dark"


# ------------------------------------------------------------------------------------------------ parts, in the coordinates of a facade
def quad(mb, F, p, n, mat, uv=None):
    """p: corners (along, up, out)"""
    mb.poly_n([F.P(a, z, d) for a, z, d in p], n, mat, uv)


def ring(mb, F, A, B, d, mat, sides="lrbt"):
    """The face of a frame between the rectangles A (outer) and B (inner), mitred: 2 triangles a side."""
    (a0, a1, z0, z1), (b0, b1, y0, y1) = A, B
    for s, p in (("b", ((a0, z0), (a1, z0), (b1, y0), (b0, y0))), ("t", ((b0, y1), (b1, y1), (a1, z1), (a0, z1))), ("l", ((a0, z0), (b0, y0), (b0, y1), (a0, z1))), ("r", ((b1, y0), (a1, z0), (a1, z1), (b1, y1)))):
        if s in sides:
            quad(mb, F, [(u, z, d) for u, z in p], F.n, mat)


def bead(mb, F, B, d0, d1, mat, sides="lrbt", w=0.009):
    """The glazing bead of a sash: a slope from the edge B of its face (depth d1) to the glass (depth d0), w wide. It shows the same few millimetres from every side, where a square step
    would come and go in dashes from pixel to pixel."""
    a0, a1, z0, z1 = B; l, r, b, t = (w if q in sides else 0.0 for q in "lrbt"); i = (a0 + l, a1 - r, z0 + b, z1 - t); k = d1 - d0
    for s, p, n in (("l", ((a0, z0, d1), (i[0], i[2], d0), (i[0], i[3], d0), (a0, z1, d1)), F.r), ("r", ((a1, z0, d1), (i[1], i[2], d0), (i[1], i[3], d0), (a1, z1, d1)), mul(F.r, -1)),
                    ("b", ((a0, z0, d1), (a1, z0, d1), (i[1], i[2], d0), (i[0], i[2], d0)), (0, 0, 1)), ("t", ((a0, z1, d1), (a1, z1, d1), (i[1], i[3], d0), (i[0], i[3], d0)), (0, 0, -1))):
        if s in sides:
            quad(mb, F, p, (F.n[0] * w + n[0] * k, F.n[1] * w + n[1] * k, n[2] * k), mat)


def lip(mb, F, R, d0, d1, mat, sides="lrbt", out=False):
    """The faces from depth d0 to d1 along the sides of a rectangle: looking into it (a reveal) or, out=True, away from it (the sides of a block)."""
    a0, a1, z0, z1 = R; k = -1 if out else 1
    for s, p, n in (("l", ((a0, z0), (a0, z1)), mul(F.r, k)), ("r", ((a1, z0), (a1, z1)), mul(F.r, -k)), ("b", ((a0, z0), (a1, z0)), (0, 0, k)), ("t", ((a0, z1), (a1, z1)), (0, 0, -k))):
        if s in sides:
            quad(mb, F, [(*p[0], d0), (*p[1], d0), (*p[1], d1), (*p[0], d1)], n, mat)


def prism(mb, F, a0, a1, prof, mat, caps=True):
    """A moulding along the wall: profile [(out, up), ...] from the wall at the bottom round to the wall at the top; no face against the wall."""
    for (d0, z0), (d1, z1) in zip(prof[:-1], prof[1:]):
        quad(mb, F, [(a0, z0, d0), (a1, z0, d0), (a1, z1, d1), (a0, z1, d1)], (F.n[0] * (z1 - z0), F.n[1] * (z1 - z0), d0 - d1), mat)
    if caps:
        for a, n in ((a0, mul(F.r, -1)), (a1, F.r)):
            quad(mb, F, [(a, z, d) for d, z in prof], n, mat)


def snap(x):
    return round(x / 0.025) * 0.025


class Sash:
    """Style of the frames of a building: its period and the year its windows were bought."""

    def __init__(self):
        r = own_rng("sash"); e = CTX.era; self.mat = _take(r, *{"s40": (("Silver", 8), ("Bronze", 2)), "s50": (("Bronze", 5.5), ("Silver", 4), ("Black", 0.5)), "h1": (("Bronze", 4.5), ("Silver", 1.5), ("White", 2), ("Black", 2)),
                                                                "h10": (("White", 5), ("Grey", 2), ("Bronze", 3)), "r1": (("Black", 3.5), ("White", 3), ("Grey", 3.5))}[e])
        self.mat = "IW_Bldg_Sash" + self.mat; self.proud = 0.055 if e == "s40" or e == "s50" and r.random() < 0.35 else 0.020 if e != "r1" else 0.014; self.slim = 0.75 if e == "r1" else 0.88 if e == "h10" else 1.0; self.canopy = r.random() < {"s40": 0.65, "s50": 0.55, "h1": 0.30, "h10": 0.10, "r1": 0.06}[e]
        self.canopy_d = round(r.uniform(0.30, 0.45), 2); self.pocket = r.random() < {"s40": 0.85, "s50": 0.60, "h1": 0.20, "h10": 0.0, "r1": 0.0}[e]; self.grille = _take(r, *{"s40": (("bars", 3), ("diamond", 2)), "s50": (("bars", 3), ("diamond", 2)), "h1": (("bars", 3), ("diamond", 1), ("lying", 1.2))}.get(e, (("bars", 2), ("lying", 2)))); self.bay = r.random() < {"h1": 0.42, "h10": 0.34, "s50": 0.08}.get(e, 0.0)


def style():
    if "sash" not in CTX.notes:
        CTX.notes["sash"] = Sash()
    return CTX.notes["sash"]


def leaves(mb, dm, F, H, G, pr, fm, g, k, splits, net=None, open_=False, rail=0.0, stile=0.0185, near=True, tv=False):
    """Sliding sashes in the hole H = (a0, a1, z0, z1) of a frame whose face is at depth pr; G = the glass of the whole window; splits = twelfths where a sash ends ((0, 6, 12): two sashes).
    net = index of the half that has the insect screen, open_: its sash is pushed aside."""
    n = len(splits) - 1; q = [s / 12.0 for s in splits]; gx = [G[0] + (G[1] - G[0]) * v for v in q]; front = [i == 1 for i in range(n)] if n == 2 else [i in (0, n - 1) for i in range(n)]; pf, pb = pr - 0.022, pr - 0.054; tone = FRAME_TONE.get(fm, 3)
    for i in range(n):
        first, last = i == 0, i == n - 1; p = pf if front[i] else pb; m0, m1 = gx[i], gx[i + 1]
        if i == net:                                           # its frame, and the net as one pane before everything
            e = 0.0125; p0 = pr - 0.004; A = (H[0] + 0.002 if first else m0 - 0.014, H[1] - 0.002 if last else m1 + 0.014, H[2] + 0.004, H[3] - 0.004); B = (G[0] - e if first else m0 + 0.014, G[1] + e if last else m1 - 0.014, G[2] - e, G[3] + e); ring(dm, F, A, B, p0, fm)
            lip(dm, F, A, pb if n > 1 else pf, p0, fm, ("" if first else "l") + ("" if last else "r"), out=True); s0, s1 = [G[0] - e + (G[1] - G[0] + 2 * e) * v for v in (q[i], q[i + 1])]
            if G[3] - G[2] > 1.3:
                zr = G[2] + 0.42 * (G[3] - G[2]); quad(dm, F, [(B[0], zr, p0), (B[1], zr, p0), (B[1], zr + 0.022, p0), (B[0], zr + 0.022, p0)], F.n, fm)
            quad(mb, F, [(s0, G[2] - e, p0 - 0.006), (s1, G[2] - e, p0 - 0.006), (s1, G[3] + e, p0 - 0.006), (s0, G[3] + e, p0 - 0.006)], F.n, g, pane_uv(k, q[i], q[i + 1], 0, 1, NET_OPEN if open_ else NET, tone)); continue
        lf, rf = first or front[i] or front[i - 1] == front[i], last or front[i] or front[i + 1] == front[i]      # has it a stile of its own to be seen there, or does it end behind its neighbour's?
        A = (H[0] if first else m0 - (stile if front[i] else 0), H[1] if last else m1 + (stile if front[i] else 0), H[2], H[3]); B = (G[0] if first else m0 + stile if lf else m0, G[1] if last else m1 - stile if rf else m1, G[2], G[3]); ring(dm, F, A, B, p, fm, "bt" + ("l" if lf else "") + ("r" if rf else ""))
        if near:
            bead(dm, F, B, p - 0.0075 if not (tv and front[i]) else pb - 0.007, p, fm, "bt" + ("l" if lf else "") + ("r" if rf else ""), 0.009 if not (tv and front[i]) else 0.004)
            if front[i]:
                lip(dm, F, A, pb, p, fm, ("" if first else "l") + ("" if last else "r"), out=True)
        if not tv:
            quad(mb, F, [(m0, G[2], p - 0.008), (m1, G[2], p - 0.008), (m1, G[3], p - 0.008), (m0, G[3], p - 0.008)], F.n, g, pane_uv(k, q[i], q[i + 1], 0, 1))
        elif first:                                            # one pane behind both sashes: the light of the television is laid on one pane (IwWorldBuilder.SmallLife.cs, PanelOf)
            quad(mb, F, [(G[0], G[2], pb - 0.008), (G[1], G[2], pb - 0.008), (G[1], G[3], pb - 0.008), (G[0], G[3], pb - 0.008)], F.n, g, pane_uv(k, 0, 1, 0, 1))
        if rail:
            zr = G[2] + rail * (G[3] - G[2]); quad(dm, F, [(B[0], zr, p), (B[1], zr, p), (B[1], zr + 0.045, p), (B[0], zr + 0.045, p)], F.n, fm)
        if near and front[i] and n > 1:                        # the recessed pull in the outer stile
            zq = H[2] + (0.95 if G[3] - G[2] > 1.5 else 0.45 * (H[3] - H[2])); x = (B[1] + A[1]) / 2 if last else (A[0] + B[0]) / 2; quad(dm, F, [(x - 0.008, zq, p + 0.0035), (x + 0.008, zq, p + 0.0035), (x + 0.008, zq + 0.10, p + 0.0035), (x - 0.008, zq + 0.10, p + 0.0035)], F.n, "IW_Bldg_PullDark")


def frame_of(mb, dm, F, O, pr, back, fm, jamb, head, sill, sx, top, foot, near=True):
    """Outer frame of the opening O: face, inner faces, the sides that stand before the wall, sill with its ends, and behind them one flat ring in mb that keeps the wall closed when the small parts are gone.
    -> (hole, glass): rectangles; the glass measures whole 25 mm (the shader counts on it)."""
    H = (O[0] + jamb, O[1] - jamb, O[2] + sill, O[3] - head); gw, gh = snap(H[1] - H[0] - 2 * sx), snap(H[3] - H[2] - top - foot); m = (H[0] + H[1]) / 2; G = (m - gw / 2, m + gw / 2, H[3] - top - gh, H[3] - top)
    ring(dm, F, O, H, pr, fm); ring(mb, F, O, G, back - 0.012, fm)
    if near:
        lip(dm, F, H, back, pr, fm)
    if pr > 0.004:
        lip(dm, F, O, 0.0, pr, fm, "lrt", out=True)
    e = 0.012; d = pr + 0.026; prism(dm, F, O[0] - e, O[1] + e, [(0.0, O[2] - 0.020), (d - 0.004, O[2] - 0.024), (d, O[2] - 0.022), (d, O[2] - 0.004), (pr + 0.002, O[2] + 0.006)], fm)
    return H, G


# ------------------------------------------------------------------------------------------------ what is put before a window
def roller(mb, dm, F, O, pr, shut, mat, fm):
    """Roller shutter: box 134 mm out with a sloped top, guide rails, curtain of 54 mm slats let down by the share `shut`."""
    a0, a1, z0, z1 = O; paint = "IW_Bldg_SteelBrown" if mat == "IW_Bldg_AmadoBrown" else fm if fm in ("IW_Bldg_SashWhite", "IW_Bldg_SashSilver", "IW_Bldg_SashGrey") else "IW_Bldg_SteelGrey"; D = max(0.134, pr + 0.09)
    for b0, b1, d in pole_pieces(F, a0 - 0.055, a1 + 0.055, z1 + 0.12, D):
        k = d / D; prism(dm, F, b0, b1, [(0.0, z1 + 0.002), (d - 0.055 * k, z1 + 0.002), (d, z1 + 0.057), (d, z1 + 0.187), (d - 0.050 * k, z1 + 0.237), (0.0, z1 + 0.240)], paint)
    dr = pr + 0.034
    for r0 in (a0 - 0.048, a1 - 0.012):
        if pole_pieces(F, r0, r0 + 0.060, (z0 + z1) / 2, dr) == [(r0, r0 + 0.060, dr)]:
            fbox(dm, F, r0, r0 + 0.060, z0 - 0.026, z1 + 0.002, 0.0, dr, paint, extra_skip=[(0, 0, 1)])
    if shut > 0:
        zb = max(z1 - shut * (z1 - z0), z0 + 0.036); d = pr + 0.014; quad(mb, F, [(a0 + 0.004, zb, d), (a1 - 0.004, zb, d), (a1 - 0.004, z1 + 0.02, d), (a0 + 0.004, z1 + 0.02, d)], F.n, mat, [(0.01, 0.0), (0.49, 0.0), (0.49, z1 + 0.02 - zb), (0.01, z1 + 0.02 - zb)])
        prism(dm, F, a0 + 0.012, a1 - 0.012, [(d - 0.004, zb - 0.030), (d + 0.012, zb - 0.030), (d + 0.012, zb + 0.004), (d, zb + 0.010)], paint)


def _plane(F):
    return round(F.o[0], 2), round(F.o[1], 2), round(F.n[0], 2), round(F.n[1], 2)


def pocket_side(mb, F, O):
    """-> (a0, a1) of a shutter pocket beside the opening, or None: only where nothing else will want the wall (front and upper floors: the services of a house hang on its other walls below)."""
    from .walls import holes_on
    if not (F.n[1] < -0.9 or O[2] > 2.6):
        return None
    w = min(0.82, (O[1] - O[0]) / 2 + 0.03); hs = holes_on(mb, F); r = own_rng("pocket", round(O[0], 2), round(O[2], 2)); sides = [(O[0] - w, O[0] - 0.002), (O[1] + 0.002, O[1] + w)]; hs = [h for h in hs if not (h[0] < O[1] - 0.05 and h[1] > O[0] + 0.05 and h[2] < O[3] - 0.05 and h[3] > O[2] + 0.05)] + CTX.notes.get("pockets", {}).get(_plane(F), [])
    for a, b in sides if r.random() < 0.5 else sides[::-1]:
        if a > 0.12 and b < F.L - 0.12 and not any(h[0] < b + 0.10 and h[1] > a - 0.10 and h[2] < O[3] + 0.1 and h[3] > O[2] - 0.1 for h in hs) and len(pole_pieces(F, a, b, O[2] + 0.5, 0.16)) == 1 and not poles_on(F, a, b, O[2] + 0.5, 0.35):
            return a, b
    return None


def sliding(mb, dm, F, O, pr, side, shut, mat):
    """Sliding rain shutters: rails over window and pocket, the pocket 150 mm out, the panels drawn over the window (shut 1), half of it or none."""
    a0, a1, z0, z1 = O; paint = "IW_Bldg_SteelBrown" if mat == "IW_Bldg_AmadoBrown" else "IW_Bldg_SteelGrey"; s0, s1 = side; lo, hi = min(a0, s0) - 0.01, max(a1, s1) + 0.01; d = pr + 0.052; D = max(0.145, pr + 0.075)
    fbox(dm, F, lo, hi, z1 - 0.004, z1 + 0.030, 0.0, d + 0.006, paint); fbox(dm, F, a0 - 0.01, a1 + 0.01, z0 - 0.050, z0 - 0.025, 0.0, d + 0.004, paint)
    prism(dm, F, s0, s1, [(0.0, z0 - 0.055), (D, z0 - 0.055), (D, z0 - 0.050)], paint, caps=False); prism(dm, F, s0 - 0.012, s1 + 0.012, [(0.0, z1 + 0.052), (D + 0.014, z1 + 0.040), (D + 0.014, z1 + 0.056), (0.0, z1 + 0.078)], paint)
    for a, n in ((s0, mul(F.r, -1)), (s1, F.r)):
        quad(dm, F, [(a, z0 - 0.05, 0.0), (a, z0 - 0.05, D), (a, z1 + 0.045, D), (a, z1 + 0.045, 0.0)], n, paint)
    quad(dm, F, [(s0, z0 - 0.05, D), (s1, z0 - 0.05, D), (s1, z1 + 0.045, D), (s0, z1 + 0.045, D)], F.n, mat, [(0.752, 0.0), (0.998, 0.0), (0.998, z1 - z0 + 0.095), (0.752, z1 - z0 + 0.095)])
    if shut > 0:
        m = (a0 + a1) / 2; ps = [(m - 0.02, a1, d - 0.012), (a0, m + 0.02, d - 0.030)]; ps = ps if shut > 0.9 else [ps[0] if s0 > a1 - 0.1 else (a0, m + 0.02, d - 0.012)]
        for i, (b0, b1, dd) in enumerate(ps):
            quad(mb, F, [(b0, z0 - 0.026, dd), (b1, z0 - 0.026, dd), (b1, z1, dd), (b0, z1, dd)], F.n, mat, [(0.502, 0.0), (0.748, 0.0), (0.748, z1 - z0 + 0.026), (0.502, z1 - z0 + 0.026)])
            lip(dm, F, (b0, b1, z0 - 0.026, z1), dd - 0.016, dd, paint, "lr", out=True)


def pocketed(mb, dm, F, O, pr, shut, mat, fm):
    """Sliding shutters with their pocket on the side that is free; no side free: a roller shutter if it is down, else the window has none."""
    side = pocket_side(mb, F, O)
    if side:
        CTX.notes.setdefault("pockets", {}).setdefault(_plane(F), []).append((side[0], side[1], O[2], O[3])); sliding(mb, dm, F, O, pr, side, 1.0 if shut > 0.8 else 0.5 if shut else 0.0, mat); STATS["pockets"] = STATS.get("pockets", 0) + 1
    elif shut:
        roller(mb, dm, F, O, pr, shut, mat, fm)


def grille_bars(mb, F, a0, a1, z0, z1, d, mat="IW_Bldg_AluFrame", kind="bars"):
    """Window grille on brackets, outer face d before the wall: bars (men-goshi), 16 mm every 95 mm; diamond (lattice of flat bars, meshes of 75 mm); lying (flat bars across, against looks)."""
    t = 0.026; inner = (a0 + t, a1 - t, z0 + t, z1 - t); ring(mb, F, (a0, a1, z0, z1), inner, d, mat); lip(mb, F, (a0, a1, z0, z1), d - 0.018, d, mat, out=True); lip(mb, F, inner, d - 0.018, d, mat)
    if kind == "bars":
        for x in slots(a1 - a0 - 2 * t, 0.045, 0.095):
            x += a0 + t; b = (x - 0.008, x + 0.008, z0 + t, z1 - t); quad(mb, F, [(b[0], b[2], d - 0.002), (b[1], b[2], d - 0.002), (b[1], b[3], d - 0.002), (b[0], b[3], d - 0.002)], F.n, mat); lip(mb, F, b, d - 0.017, d - 0.002, mat, "lr", out=True)
    elif kind == "lying":
        for z in slots(z1 - z0 - 2 * t, 0.030, 0.058):
            z += z0 + t; b = (a0 + t, a1 - t, z - 0.017, z + 0.017); quad(mb, F, [(b[0], b[2], d - 0.002), (b[1], b[2], d - 0.002), (b[1], b[3], d - 0.002), (b[0], b[3], d - 0.002)], F.n, mat); lip(mb, F, b, d - 0.014, d - 0.002, mat, "bt", out=True)
    else:
        w, h = inner[1] - inner[0], inner[3] - inner[2]; e = 0.0065; step = 0.106
        for s in (1, -1):
            dd = d - 0.004 - (0.004 if s > 0 else 0.0); n = int((w + h) / step)
            for i in range(n + 1):
                c = (w + h - n * step) / 2 + i * step; p = [(x, y) for x, y in ((max(0.0, c - h), min(h, c)), (min(w, c), max(0.0, c - w)))]
                if abs(p[0][0] - p[1][0]) < 0.02:
                    continue
                (x0, y0), (x1, y1) = p; q = [(x0 - e, y0 - e), (x1 - e, y1 - e), (x1 + e, y1 + e), (x0 + e, y0 + e)]; q = [(min(w, max(0.0, x)), min(h, max(0.0, y))) for x, y in q]
                quad(mb, F, [(inner[0] + (x if s > 0 else w - x), inner[2] + y, dd) for x, y in q], F.n, mat)
    for a in (a0 + 0.012, a1 - 0.034):
        for z in (z0 + 0.05, z1 - 0.08):
            fbox(mb, F, a, a + 0.022, z, z + 0.026, 0.0, d - 0.018, mat)


def hood(dm, F, O, d, zt, mat):
    """Canopy over a window (kiri-yoke): folded sheet, its lower edge zt, 0.3 m wider on both sides, on two brackets."""
    for b0, b1, dd in pole_pieces(F, O[0] - 0.28, O[1] + 0.28, zt, d):
        prism(dm, F, b0, b1, [(0.0, zt + 0.016), (dd - 0.02, zt + 0.004), (dd - 0.02, zt - 0.012), (dd, zt - 0.012), (dd, zt + 0.040), (0.0, zt + 0.055 + 0.22 * dd)], mat)
    if d > 0.2:
        for a in (O[0] - 0.10, O[1] + 0.10):
            quad(dm, F, [(a - 0.0, zt + 0.012, 0.0), (a, zt - 0.16, 0.0), (a, zt + 0.004, d - 0.08)], mul(F.r, -1), mat); quad(dm, F, [(a + 0.004, zt + 0.012, 0.0), (a + 0.004, zt - 0.16, 0.0), (a + 0.004, zt + 0.004, d - 0.08)], F.r, mat)


def headroom(mb, F, a0, a1, z):
    """Metres from z up to the end of the wall that holds the facade there (eaves, gable), 0 if there is none."""
    best = 0.0
    for w in CTX.walls or []:
        if w.mb is mb and dot(w.d, F.r) > 0.999 and abs((F.o[0] - w.a[0]) * w.d[1] - (F.o[1] - w.a[1]) * w.d[0]) < 1e-3 and w.z0 < z:
            best = max(best, w.z1 - z)
    return best


def rail_before(dm, F, O, mat):
    """Low railing before the foot of an upper window: bedding hangs over it in the morning."""
    z0, z1, d = O[2] - 0.02, O[2] + 0.34, 0.20
    for z in (z0, z1 - 0.02, (z0 + z1) / 2):
        fbox(dm, F, O[0] - 0.05, O[1] + 0.05, z, z + 0.022, d - 0.022, d, mat, skip_back=False)
    for a in (O[0] - 0.05, (O[0] + O[1]) / 2 - 0.011, O[1] + 0.028):
        fbox(dm, F, a, a + 0.022, z0, z1, d - 0.044, d - 0.022, mat, skip_back=False, extra_skip=[(0, 0, 1), (0, 0, -1)])
        fbox(dm, F, a, a + 0.022, z0, z0 + 0.022, 0.0, d - 0.022, mat); fbox(dm, F, a, a + 0.022, z1 - 0.02, z1 + 0.002, 0.0, d - 0.022, mat)


def sudare(mb, dm, F, a0, a1, ztop, zbot, d, g, k, rolled=0.0):
    """Bamboo blind hung free before a window: the blind is a pane of the window's own material (one sees light and things through its reeds), a batten above and below, two cords to hooks in the wall.
    rolled: share that is rolled up at the top."""
    FILL["sudare"] += 1; S = snap(a1 - a0), snap(ztop - zbot); m = (a0 + a1) / 2; a0, a1, zbot = m - S[0] / 2, m + S[0] / 2, ztop - S[1]
    quad(mb, F, [(a0, zbot, d), (a1, zbot, d), (a1, ztop, d), (a0, ztop, d)], F.n, g, pane_uv(k, 0, 1, 0, 1, SUDARE, 0)); lip(dm, F, (a0, a1, zbot, ztop), d - 0.008, d, "IW_Bldg_Pallet", "lr", out=True)
    fbox(dm, F, a0 - 0.012, a1 + 0.012, ztop - 0.022, ztop + 0.006, d - 0.012, d + 0.010, "IW_Bldg_Pallet", skip_back=False); fbox(dm, F, a0 - 0.008, a1 + 0.008, zbot - 0.012, zbot + 0.010, d - 0.012, d + 0.008, "IW_Bldg_Pallet", skip_back=False)
    if rolled > 0:
        r = 0.022 + 0.030 * rolled; prism(dm, F, a0, a1, [(d - 0.01, zbot - 0.01 - 2 * r), (d + r * 0.6, zbot - 0.01 - 2 * r), (d + 1.4 * r, zbot - 0.01 - r), (d + r * 0.6, zbot - 0.01), (d - 0.01, zbot - 0.01)], "IW_Bldg_Pallet")
    for a in (a0 + 0.14, a1 - 0.14):
        fbox(dm, F, a - 0.003, a + 0.003, ztop + 0.006, ztop + 0.10, d - 0.004, d + 0.002, "IW_Bldg_SteelDark", skip_back=False, extra_skip=[(0, 0, 1), (0, 0, -1)]); fbox(dm, F, a - 0.006, a + 0.006, ztop + 0.095, ztop + 0.107, 0.0, d + 0.006, "IW_Bldg_SteelDark")


def window_sudare(mb, dm, F, O, G, has_box, g, k, d0):
    """Maybe hang a bamboo blind over a just-built window, by the builder's SUDARE_P (mid-August). -> height of its lower edge or None."""
    a0, a1, z0, z1 = O; p = (CTX.fill or {}).get("sudare_p", 0.0)
    if p <= 0 or a1 - a0 < 0.8:
        return None
    v = V()
    if v.random() >= p:
        return None
    long_ = v.random(); r = own_rng("sudare", round(a0, 2), round(z0, 2)); d = max(0.27 if has_box else 0.13, d0 + 0.05) + (r.uniform(0.0, 0.10) if z0 > 2.6 else 0.0); ztop = z1 + (0.30 if has_box else 0.10); rolled = r.random() < 0.25
    zb = ztop - (0.35 + 0.25 * long_) * (z1 - z0) if rolled else max(z0 + 0.15, ztop - (z1 - z0) * (0.55 + 0.4 * long_) - (0.30 if has_box else 0.10)); sudare(mb, dm, F, a0 - 0.05, a1 + 0.05, ztop, zb, d, g, k, 1.0 if rolled else 0.0); return zb


def side_fa(F, a, n):
    """The facade of a bay's cheek: at `a` on F, looking along n (= F.r or its opposite), from the left end as seen from outside."""
    r = (-n[1], n[0], 0.0); o = F.P(a, 0.0, 0.0); return Fa(o, r, n, 1.0)


def bay(mb, dm, F, O, g, k, fm, D, r):
    """Bay window (de-mado): box on the wall with two sashes before and a pane in each cheek, a small sloped roof, a floor on which things stand."""
    a0, a1, z0, z1 = O; ps, pw = 0.030, 0.045; trim = fm; R = (a0, a1, z0, z1); H = (a0 + 0.028, a1 - 0.028, z0 + 0.034, z1 - 0.030); gw, gh = snap(H[1] - H[0] - 0.076), snap(H[3] - H[2] - 0.090); m = (a0 + a1) / 2; G = (m - gw / 2, m + gw / 2, H[3] - 0.040 - gh, H[3] - 0.040)
    ring(dm, F, R, H, D, fm); lip(dm, F, H, D - 0.054, D, fm); ring(mb, F, R, G, D - 0.066, fm); leaves(mb, dm, F, H, G, D, fm, g, k, (0, 6, 12))
    for a, n in ((a0, mul(F.r, -1)), (a1, F.r)):
        S = side_fa(F, a, n); lo, hi = (0.0, D) if dot(S.r, F.n) > 0 else (-D, 0.0); A = (lo, hi, z0, z1); w = snap(D - 0.09); c = (lo + hi) / 2; B = (c - w / 2, c + w / 2, G[2], G[3])
        if D > 0.28:
            ring(dm, S, A, B, 0.0, fm); lip(dm, S, B, -0.010, 0.0, fm); ring(mb, S, A, B, -0.012, fm); quad(mb, S, [(B[0], B[2], -0.010), (B[1], B[2], -0.010), (B[1], B[3], -0.010), (B[0], B[3], -0.010)], n, g, pane_uv(k, 0, 1, 0, 1, GLASS, 0))
        else:
            quad(mb, S, [(lo, z0, 0.0), (hi, z0, 0.0), (hi, z1, 0.0), (lo, z1, 0.0)], n, fm)
    prism(dm, F, a0 - 0.035, a1 + 0.035, [(0.0, z0 - 0.062), (D + 0.010, z0 - 0.062), (D + 0.030, z0 - 0.045), (D + 0.030, z0 - 0.004), (0.0, z0 + 0.001)], trim); prism(dm, F, a0 - 0.055, a1 + 0.055, [(0.0, z1 - 0.002), (D + 0.050, z1 - 0.002), (D + 0.050, z1 + 0.046), (D * 0.35, z1 + 0.10), (0.0, z1 + 0.125)], trim)


def louver(mb, dm, F, H, G, pr, fm, g, k, r):
    """Louvre window: six or twelve slats of frosted glass in a frame, all at one slope."""
    n = 6 if H[3] - H[2] < 0.85 else 12; step = (G[3] - G[2]) / n; t = r.uniform(0.25, 0.75); da = 0.5 * step * t; dz = 0.5 * step * 1.12
    for x0, x1 in ((H[0], G[0]), (G[1], H[1])):
        fbox(dm, F, x0, x1, H[2], H[3], pr - 0.075, pr - 0.012, fm, extra_skip=[(0, 0, 1), (0, 0, -1)])
    quad(mb, F, [(G[0], H[2], pr - 0.070), (G[1], H[2], pr - 0.070), (G[1], H[3], pr - 0.070), (G[0], H[3], pr - 0.070)], F.n, "IW_Bldg_PullDark")
    for i in range(n):
        z = G[2] + (i + 0.5) * step; c = pr - 0.040; up = (F.n[0] * dz, F.n[1] * dz, da); quad(mb, F, [(G[0], z - dz, c + da), (G[1], z - dz, c + da), (G[1], z + dz, c - da), (G[0], z + dz, c - da)], up, g, pane_uv(k, 0, 1, i / n, (i + 1) / n))
        quad(dm, F, [(G[0], z - dz - 0.005, c + da - 0.002), (G[1], z - dz - 0.005, c + da - 0.002), (G[1], z - dz, c + da), (G[0], z - dz, c + da)], (F.n[0], F.n[1], -0.4), "IW_Bldg_SashSilver")


# ------------------------------------------------------------------------------------------------ the window
def kind_of(w, h, small, office, r):
    if h >= 1.7:
        return "slit" if w < 0.55 else "floor"
    if w < 0.5:
        return "slit"
    if office and not small:
        return "office"
    if small:
        return "louver" if w < 0.75 and h < 0.95 and r.random() < {"s40": 0.10, "s50": 0.24, "h1": 0.26, "h10": 0.08, "r1": 0.0}[CTX.era] else "small"
    return "sash"


def window(mb, F, a, z, w, h, rng, small=False, office=False, amado=None, grille=False, frame="IW_Bldg_AluFrame",
           cheap=False, glass=None, closed_p=0.3, kind=None, era=None, hisashi=None, screen=None):
    """A window with the clear opening w x h, middle at a, lower edge at z. amado: material of its rain shutters or None, closed_p: share of dark windows that have them down. grille: bars before it.
    kind: sash (two sliding sashes) floor (the same down to the floor) small frosted louver bay fix slit office, None = by its size. hisashi: depth of a canopy, None = by the period, 0 = none.
    screen=False: no insect screen. cheap: flat, for walls nobody comes near. glass: (material, Recipe). Returns the material of the pane."""
    fw = 0.05; O = (a - w / 2 - fw, a + w / 2 + fw, z - fw, z + h + fw); r = own_rng("window", round(F.o[0], 2), round(F.o[1], 2), round(a, 2), round(z, 2)); old_era = CTX.era
    if era:
        CTX.era = era
    kind = kind or kind_of(w, h, small, office, r); st = style(); fm = st.mat if frame == "IW_Bldg_AluFrame" else frame; closed = False
    if glass is None:
        STATS["windows"] += 1; dark = _old_draws(rng, small); lit, k = home_of(F, a, z, office).window(F, a, z, w, h, kind, office); down = bool(amado) and dark and rng.random() < closed_p; closed = down and lit is None and not television(F, a, z + h / 2); g = "IW_Window_Dark" if closed else _count(lit, F, a, z)
    else:
        g, k = glass; k = k if isinstance(k, Recipe) else Recipe(); down = False
    CTX.era = old_era; tv = television(F, a, z + h / 2)
    if amado:
        rng.random()                                           # (once the side of the shutters; the row goes on as before)
    dm = dmb(mb); is_cut = False if cheap else cut(mb, F, *O); ofs = 0.0 if is_cut or cheap else 0.075; pr = (st.proud if fm == st.mat else 0.020) + ofs; zt = O[3]; has_box = False; near = not cheap; face = None
    if cheap:
        G = (O[0] + 0.075, O[0] + 0.075 + snap(w - 0.05), O[2] + 0.10, O[2] + 0.10 + snap(h - 0.075)); G = (a - (G[1] - G[0]) / 2, a + (G[1] - G[0]) / 2, G[2], G[3]); ring(mb, F, O, G, 0.024, fm); quad(mb, F, [(G[0], G[2], 0.014), (G[1], G[2], 0.014), (G[1], G[3], 0.014), (G[0], G[3], 0.014)], F.n, g, pane_uv(k, 0, 1, 0, 1))
        if w > 0.75:
            quad(mb, F, [(a - 0.0185, G[2], 0.024), (a + 0.0185, G[2], 0.024), (a + 0.0185, G[3], 0.024), (a - 0.0185, G[3], 0.024)], F.n, fm)
        if amado:
            prism(mb, F, O[0] - 0.05, O[1] + 0.05, [(0.0, O[3]), (0.134, O[3]), (0.134, O[3] + 0.18), (0.0, O[3] + 0.235)], "IW_Bldg_SteelBrown" if amado == "IW_Bldg_AmadoBrown" else "IW_Bldg_SteelGrey")
        if closed:
            quad(mb, F, [(O[0], O[2], 0.034), (O[1], O[2], 0.034), (O[1], O[3], 0.034), (O[0], O[3], 0.034)], F.n, amado, [(0.01, 0), (0.49, 0), (0.49, O[3] - O[2]), (0.01, O[3] - O[2])]); g = amado; STATS["amado_closed"] += 1
        if grille:
            quad(mb, F, [(O[0], O[2], 0.10), (O[1], O[2], 0.10), (O[1], O[3], 0.10), (O[0], O[3], 0.10)], F.n, "IW_Bldg_Grille", [(0, 0), (1, 0), (1, 1), (0, 1)])
        rim(mb, F, (O[0], O[1], O[2], zt), g, k); return g
    # ---------------------------------------- a bay instead of a flat window
    free = not props_on(F, O[0] - 0.2, O[1] + 0.2, 0.75) and not poles_on(F, O[0], O[1], z, 0.7)
    if kind == "bay" or kind == "sash" and st.bay and is_cut and not (office or grille or tv) and 1.3 < w < 1.95 and h < 1.35 and glass is None and free and r.random() < 0.5 and headroom(mb, F, O[0], O[1], O[3]) > 0.25:
        D = 0.42 if z > 2.6 else 0.22; k.thing = k.thing or r.choice((1, 2, 3)); k.cloth = k.cloth if k.cloth not in (SHUT,) else LACE_DRAPE; bay(mb, dm, F, O, g, k, fm, D, r); rim(mb, F, (O[0], O[1], O[2], O[3]), g, k)
        STATS["bays"] = STATS.get("bays", 0) + 1; return g
    # ---------------------------------------- frame and sashes
    tall = kind == "floor"; s = st.slim; jamb, head, sill = 0.030 * s, 0.034 * s, (0.030 if tall else 0.042 * s); back = pr - (0.054 if kind != "louver" else 0.075); H, G = frame_of(mb, dm, F, O, pr, back, fm, jamb, head, sill, 0.041 * s, 0.043 * s, 0.085 if tall else 0.058 * s)
    pairs = kind in ("sash", "floor", "office") or kind in ("small", "frosted") and CTX.era in ("s40", "s50", "h1") and w > 0.55; whole = closed and (r.random() < 0.55 or not tall and r.random() < 0.3); shut = 0.0 if not closed else 1.0 if whole else r.choice((0.5, 0.67, 0.67, 0.33))
    if kind == "louver":
        k.cloth = k.cloth if k.cloth in (FROST, FROST_OLD) else FROST; louver(mb, dm, F, H, G, pr, fm, g, k, r)
    elif pairs:
        home = home_of(F, a, z, office); net = None; sc = screen if screen is not None else home.screens and kind != "office" and not tv
        if sc and shut < 1:
            net = (0 if home.left == (r.random() < 0.88) else 1) if w <= 2.4 else r.choice((0, 3))
        open_ = net is not None and g.startswith("IW_Window") and k.cloth not in (SHUT, SHOJI, FROST, FROST_OLD, WIRED) and k.room not in (EMPTY, WASH) and shut == 0 and r.random() < (0.16 if z > 2.6 else 0.10)
        if kind == "office" and w > 1.3 and CTX.era in ("h1", "h10", "r1") and own_rng("office glass").random() < 0.6:      # a fixed pane over a low row that opens
            zs = G[2] + (G[3] - G[2]) / 4; p = pr - 0.030; ring(dm, F, H, G, p + 0.008, fm); lip(dm, F, G, p, p + 0.008, fm)
            for q0, q1 in ((0, 0.25), (0.25, 1)):
                quad(mb, F, [(G[0], G[2] + (G[3] - G[2]) * q0, p), (G[1], G[2] + (G[3] - G[2]) * q0, p), (G[1], G[2] + (G[3] - G[2]) * q1, p), (G[0], G[2] + (G[3] - G[2]) * q1, p)], F.n, g, pane_uv(k, 0, 1, q0, q1))
            fbox(dm, F, G[0], G[1], zs - 0.022, zs + 0.022, p, pr - 0.006, fm, extra_skip=[F.r, mul(F.r, -1)])
        else:
            leaves(mb, dm, F, H, G, pr, fm, g, k, (0, 3, 6, 9, 12) if w > 2.4 else (0, 6, 12), net, open_, rail=0.36 if tall and CTX.era in ("s40", "s50") else 0.0, stile=0.026 if tall else 0.0185 * s, tv=tv)
    else:                                                      # one pane, hung or fixed; wide ones with a post
        leaves(mb, dm, F, H, G, pr + 0.006, fm, g, k, (0, 12)) if w < 0.95 else leaves(mb, dm, F, H, G, pr, fm, g, k, (0, 6, 12), stile=0.022)
    # ---------------------------------------- shutters
    proud = pr
    if amado:
        if st.pocket and w < 2.0 and CTX.rims is not None and (F.n[1] < -0.9 or O[2] > 2.6):
            # the pocket needs the wall beside the window, and only when all windows are cut one knows which side is free: built with the walls (window_rims.Rims.flush)
            CTX.rims.later.append(lambda: pocketed(mb, dm, F, O, pr, shut, amado, fm)); proud = pr + 0.06
        else:
            roller(mb, dm, F, O, pr, shut, amado, fm); has_box = True; proud = pr + 0.034; zt = min(zt, O[3] - shut * (O[3] - O[2]))
    if closed:
        STATS["amado_closed"] += 1; g = amado if shut > 0.99 else g
    if grille:
        kd = st.grille if not (small and st.grille == "lying" and w < 0.5) else "bars"; gm = "IW_Bldg_SteelDark" if fm == "IW_Bldg_SteelDark" else fm; grille_bars(dm, F, O[0] - 0.02, O[1] + 0.02, O[2] - 0.012, O[3] + 0.02, max(0.085, pr + 0.055), gm, kd)
    if fill_on() and not small and not office and not (closed and shut > 0.99 or down and not closed and False) and not down:      # summer sudare: the same windows as before
        blind = window_sudare(mb, dm, F, O, G, has_box, g, k, proud); zt = min(zt, blind or zt)
    elif down and not closed:
        blind = None
    else:
        blind = None
    # ---------------------------------------- canopy, rail, step
    want = hisashi if hisashi is not None else st.canopy_d if st.canopy and is_cut and not office and kind in ("sash", "floor", "small", "frosted", "louver") and glass is None else 0.0; top = O[3] + (0.30 if has_box else 0.12)
    if want and blind is None and (hisashi is not None or headroom(mb, F, O[0], O[1], top) > 0.55 and r.random() < 0.85 and O[0] > 0.35 and O[1] < F.L - 0.35):
        hood(dm, F, O, want if z > 2.6 or free else 0.22, top, "IW_Bldg_SteelBrown" if fm in ("IW_Bldg_SashBronze", "IW_Bldg_SashBlack") or amado == "IW_Bldg_AmadoBrown" else "IW_Bldg_SteelGrey"); STATS["hoods"] = STATS.get("hoods", 0) + 1
    if kind == "sash" and z > 2.6 and not grille and blind is None and hisashi is None and glass is None and CTX.era in ("s50", "h1") and not office and w > 1.3 and r.random() < 0.14 and not poles_on(F, O[0], O[1], z, 0.4):
        rail_before(dm, F, O, fm)
    if tall and 0.28 < z < 0.75 and free and is_cut:           # the stone one steps down on into the yard
        x = a + (0.25 if r.random() < 0.5 else -0.25) * w; fbox(dm, F, x - 0.42, x + 0.42, 0.0, max(0.12, z - 0.24), 0.03, 0.36, "IW_Bldg_ConcretePad", skip_back=False)
    rim(mb, F, (O[0], O[1], O[2], zt), g, k, frame=(H[0], H[1], H[2], min(H[3], zt), pr - 0.050, pr, MATERIALS[fm]["color"][:3])); return g


def lamp_light(g, k):
    """Mean light of a lit window on the things round it: its lamp x how much its curtains let out."""
    t = TINT[g.replace("IW_Window_", "").replace("Eve", "")][k.alt]; c = [e * v * FLAT_GLOW * FLAT[k.cloth] for e, v in zip(MATERIALS[g]["emission"], t)]; y = 0.3 * c[0] + 0.55 * c[1] + 0.15 * c[2]; return [min(1.0, y + 0.65 * (v - y)) for v in c]


def rim(mb, F, rect, g, q, picture="WinLit", frame=None):
    """Light of a lit opening on the wall round it (window_rims.py). rect = the part that is not behind a blind or shutter; q = the Recipe of a window, or a cell of the emission picture `picture` (doors)."""
    if CTX.rims is not None and g in window_rims.WHEN and rect[3] - rect[2] > 0.15:
        light = (lamp_light(g, q), 1.0) if isinstance(q, Recipe) else window_rims.cell_light(os.path.join(REPO, T(picture, "Emission")), q, MATERIALS[g]["emission"]); CTX.rims.note(mb, F, rect, g, *light, frame=frame)
