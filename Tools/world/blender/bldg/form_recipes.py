"""form_recipes.py - the forms of the detached houses of the town (type A), one function per recipe of research/F1_house_forms.md section 2, and the rooms that make
their windows. A recipe sets the plan, the roofs, balcony and porch of a Form and says which rooms stand along its walls; rooms() turns a room into the window
it has in that period on that side of the compass: sweep windows to the garden, small frosted ones in the wet zone to the north (R1.4).
form_choice.py decides which house gets which recipe."""
from .forms import OLD, WIDTHS

PARTS = {}                  # recipe name -> function


def recipe(fn):
    PARTS[fn.__name__.strip("_").upper()] = fn
    return fn


# ============================================================================================== rooms -> windows
def window_of(f, room, side, floor, width):
    """[(widths to try, height, sill, kind, options)] of a room on a side of the house."""
    old, r, head = f.era in OLD, f.r, f.head[floor - 1]
    sun, dark = side == f.sun, side == f.shade
    new = f.era in ("h10", "r1")
    W = lambda *w: tuple(x for x in w if x <= width - 0.12)
    if room in ("living", "washitsu", "room"):
        if sun and floor == 1:
            big = W(3.47, 2.56, 1.65) if old and width > 4.3 and room != "washitsu" else W(2.56, 1.65)
            if big:
                return big, head, 0.0, "floor", dict(shutter=True)
            return W(1.19, 0.74), 1.10, head - 1.10, "sash", dict(shutter=True)              # the end of a room beside a car port: too short for one to the floor
        if room == "washitsu" or not dark:
            h = 1.10 if not (old and room == "washitsu") else 1.05
            return W(1.65, 1.19, 0.74), h, head - h, "sash", dict(shutter=not dark and (floor == 1 or old), grille=floor == 1 and old and r.random() < 0.5)
        return W(1.65, 1.19, 0.74), 0.90, head - 0.90, "sash", dict(grille=floor == 1 and r.random() < 0.4)
    if room == "bed":
        if sun:
            return W(1.65, 1.19) if not old or r.random() < 0.6 else W(2.56, 1.65), 1.10 if old else r.choice((1.10, 1.30)), None, "sash", dict(shutter=old or f.era == "h1")
        return (W(0.74, 0.60) if dark or new else W(1.19, 0.74)), 0.90, None, "sash", {}
    if room == "kids":
        return W(1.65, 1.19, 0.74), 0.90 if dark else 1.10, None, "sash", dict(shutter=sun and old)
    if room == "sweep":                                         # floor-length window of an upper room, to a balcony
        return W(1.65), head, 0.05, "floor", dict(shutter=old or f.era == "h1")
    if room == "sweep2":
        return W(2.56, 1.65), head, 0.05, "floor", dict(shutter=old or f.era == "h1")
    if room == "kitchen":
        return W(1.65, 1.19, 0.74) if width > 2.2 else W(1.19, 0.74), 0.70, None, "small", dict(grille=old or r.random() < 0.3)
    if room == "dining":
        return W(1.65, 1.19), 1.10, None, "sash", dict(shutter=sun)
    if room == "bath":
        return W(0.74, 0.60), 0.60, None, "louver" if old else "frosted", dict(frost=True, grille=True)
    if room == "wash":
        return W(0.60), 0.60 if old else 0.70, None, "frosted", dict(frost=True, grille=floor == 1 and r.random() < 0.6)
    if room == "wc":
        return W(0.60) if old else W(0.36, 0.60), 0.60 if old else 0.90, None, "frosted", dict(frost=True, grille=floor == 1 and old)
    if room == "stair":
        return W(0.60), 0.90, None, "small", dict(frost=True)
    if room == "hall":
        return W(0.60, 0.36) if old else W(0.36), 0.90 if old else 1.17, None, "slit" if not old else "small", dict(frost=True)
    if room == "slits":
        return W(0.36), 1.17, None, "slit", dict(frost=False)
    if room == "bay":
        return W(1.65, 1.19), 1.20, None, "bay", {}
    return None


def rooms(f, side, floor, cells, lo=None, hi=None, slide=0.7):
    """Rooms along one side, in plan order; each takes its share of the wall and puts its window near the middle of it. None = closets, blank wall."""
    n = f.W if side in "FB" else f.D
    rs = f.runs_of(side, floor)
    if not rs:
        return
    lo = max(min(r.lo for r in rs), 0.0 if lo is None else lo)
    hi = min(max(r.hi for r in rs), n if hi is None else hi)
    total = sum(c[1] for c in cells)
    x = lo
    for c in cells:
        w = (hi - lo) * c[1] / total
        spec = window_of(f, c[0], side, floor, w) if c[0] else None
        if spec:
            ws, h, sill, kind, kw = spec
            head = f.head[floor - 1]
            if sill is None:
                sill = head - h
            kw = dict(kw)
            if len(c) > 2:
                kw.update(c[2])
            f.win(side, floor, x + w / 2, ws, h, sill, kind, slide=max(slide, w * 0.35), **kw)
        x += w


def stair_window(f, side, cands):
    """The window half way up the stairs: it stands across the line of the floor, so that piece of wall runs over both storeys (only where both have one look)."""
    if f.low != f.high and not f.columns:
        return False
    q = (f.p if side in "FB" else f.q) / 2
    for pos in cands:
        pos = round(pos / q) * q
        rs = [r for fl in (1, 2) for r in f.runs_of(side, fl)]
        if all(o[1] <= r.a(pos) - 0.5 or o[0] >= r.a(pos) + 0.5 for r in rs for o in r.occ) and (f.through(side, pos) or f.low == f.high and f.column(side, pos - 0.45, pos + 0.45)):
            return f.place(side, 1, pos, 0.60, 0.90, 2.20, "small", frost=True)
    return False


# ============================================================================================== rooms of the four sides
def ground_front(f, lo=None, hi=None, first=2.10):
    """Front of the ground floor beside the door, which takes the first 2.1 m."""
    lo = first if lo is None else lo
    hi = f.W if hi is None else hi
    w = hi - lo
    if w < 0.8:
        return
    if f.sun == "F":
        if w > 5.6:
            rooms(f, "F", 1, [("living", 1.0), ("washitsu", 0.72)], lo, hi)
        elif w > 4.2 and f.r.random() < 0.6:
            rooms(f, "F", 1, [("hall", 1.0), ("living", w - 1.0)], lo, hi)
        else:
            rooms(f, "F", 1, [("living", 1.0)], lo, hi)
    elif f.sun == "B":
        cells = [("wc", 1.15), ("bath", 1.7), ("kitchen", 2.3)]
        if w > 5.7:
            cells.insert(1, ("wash", 1.2))
        if w < 4.3:
            cells = [("wc", 1.1), ("kitchen", max(1.6, w - 1.1))]
        rooms(f, "F", 1, cells, lo, hi, slide=0.35)
    elif f.sun == "R":                          # garden behind the far flank: the living room has the corner
        rooms(f, "F", 1, [("wc", 1.1), ("room", 2.4)] if w < 5.0 else [("wc", 1.1), ("hall", 1.0), ("room", 3.0)], lo, hi)
    else:                                       # garden on the door's flank: the kitchen has the far corner
        rooms(f, "F", 1, [("washitsu", 2.6), ("kitchen", 2.2)] if w > 4.6 else [("dining", 1.0)], lo, hi)


def ground_rest(f, skip=()):
    """The other three sides of the ground floor. The wet rooms lie together (R1.4: small windows within 2 to 4 m, the rest of that wall is blank)."""
    r, D = f.r, f.D
    wet = [[("bath", 1.8), ("wash", 1.3), ("wc", 1.0)], [("wc", 1.0), ("wash", 1.3), ("bath", 1.8)]][r.random() < 0.5]
    todo = {}
    if f.sun == "F":
        todo["B"] = [("back", 1.4), ("kitchen", 2.4), (None, 0.6)] + wet[:2]
        if r.random() < 0.5:
            todo["B"].reverse()
        todo["L"] = [(None, 2.4), ("wc", 1.2), ("stair", 1.4), (None, max(0.1, D - 5.0))] if r.random() < 0.5 else [(None, 2.4), ("hall", 1.2), (None, D - 5.2), ("wash", 1.6)]
        todo["R"] = [("room", 3.2), (None, 1.0), ("kitchen" if f.role["R"] == "E" else "wash", 2.4), (None, max(0.1, D - 6.6))]
    elif f.sun == "B":
        todo["B"] = [("washitsu", 2.9), ("living", 4.6)] if r.random() < 0.6 else [("living", 4.4), ("washitsu", 3.0)]
        if f.W < 6.9:
            todo["B"] = [("living", 1.0)]
        todo["L"] = [(None, 2.3), ("wash" if f.role["L"] == "W" else "hall", 1.4), (None, 1.0), ("washitsu", 2.6)]
        todo["R"] = [("kitchen" if f.role["R"] == "E" else "bath", 2.2), ("back", 1.4), (None, 0.8), ("room", 3.0)]
    else:
        s, o = f.sun, f.shade
        front = 2.2 if s == "L" else 0.2
        todo[s] = [(None, front), ("living", 4.0), ("washitsu", max(2.0, D - front - 4.2))]
        todo[o] = [(None, 2.2 if o == "L" else 0.6)] + wet + [("back", 1.4)]
        if D > 8.6:
            todo[o].insert(1, ("stair", 1.2))
        todo["B"] = [("washitsu", 2.6), (None, 1.2), ("kitchen", 2.4)] if s == "L" else [("kitchen", 2.4), (None, 1.2), ("washitsu", 2.6)]
    for k, cells in todo.items():
        if k in skip:
            continue
        for i, c in enumerate(cells):
            if c[0] == "back":
                n = f.W if k in "FB" else f.D
                x = n * (sum(q[1] for q in cells[:i]) + c[1] / 2) / sum(q[1] for q in cells)
                f.back.append((k, x))
        rooms(f, k, 1, [(None if c[0] == "back" else c[0], *c[1:]) for c in cells])


def upper_rest(f, skip=()):
    """Upper floor, every side that the recipe did not do itself."""
    r = f.r
    for k in "FBLR":
        if k in skip or not f.runs_of(k, 2):
            continue
        n = sum(q.L for q in f.runs_of(k, 2))
        if k == f.sun:
            if n > 6.2:
                cells = [("bed", 1.0), ("bed", 1.0)] if r.random() < 0.7 else [("bed", 1.2), ("kids", 1.0), (None, 0.3)]
            else:
                cells = [("kids", 1.0)] if n < 4.2 else [("kids", 1.0), ("bed", 1.0)]
        elif k == f.shade:
            cells = r.choice(([("hall", 1.3), ("kids", 2.2)], [("kids", 2.2), (None, 1.0), ("wc", 1.0)], [("wc", 1.0), (None, 0.8), ("kids", 2.4)]))
            if k == "F":
                cells = [("hall", 1.4), ("kids", 2.0), ("bed", 1.6)] if n > 6.0 else [("hall", 1.2), ("kids", 2.2)]
        elif f.role[k] == "E" or k in "FB":
            cells = [("kids", 1.4), (None, 0.5), ("bed", 1.2)] if n > 5.0 else [("kids", 1.0)]
        else:
            cells = [("bed", 1.0), (None, 1.4)] if r.random() < 0.5 else [(None, 1.2), ("bed", 1.0), (None, 0.4)]
        rooms(f, k, 2, cells, slide=0.9)


def balcony_on(f, side, p0, p1, kind, depth=0.91, window="sweep2", **kw):
    """Balcony before the upper wall with a sweep window behind it."""
    w = p1 - p0
    c = (p0 + p1) / 2
    if w > 4.4:
        rooms(f, side, 2, [("sweep", 1.0), ("sweep", 1.0)], p0, p1, slide=0.5)
    else:
        rooms(f, side, 2, [(window if w > 3.0 else "sweep", 1.0)], p0, p1, slide=0.5)
    f.balconies.append(dict(side=side, p0=p0, p1=p1, kind=kind, depth=depth, **kw))
    return c


def side_balcony(f, kind):
    """Balcony on the garden side when that is a flank with room for it or the back (R1.5: 0.5 m to the boundary stay free)."""
    k = f.sun
    if k == "F":
        return False
    if f.gap(k) < (1.45 if k in "LR" else 1.3):
        return False
    rs = f.runs_of(k, 2)
    r = max(rs, key=lambda q: q.L)
    if any(s.kind == "roof" for s in r.segs):
        return False
    w = min(3.64, r.L - 0.7)
    lo = r.lo + 0.35 if f.r.random() < 0.5 else r.hi - 0.35 - w
    balcony_on(f, k, lo, lo + w, kind)
    if r.L - w > 2.2:
        a, b = (lo + w + 0.1, r.hi) if lo - r.lo < 1.0 else (r.lo, lo - 0.1)
        rooms(f, k, 2, [("kids", 1.0)], a, b)
    return True


# ============================================================================================== the recipes
@recipe
def _a1(f, v):
    """Old tile house: the upper floor is a hat on a broad skirt. Variants: w wrap (front and door's flank), s skirt on three sides, g porch wing with its own gable."""
    W, D, r = f.W, f.D, f.r
    uv = f.mv(D * 0.22)
    if v == "g":
        gw, gd = f.mu(2.73), f.mv(0.91)
        u0 = f.mu(1.0) if W > 7.6 else 0.0
        f.ground(0, gw, 0, D); f.ground(0, W, gd, D)
        f.upper(u0, W, uv, D)
    else:
        u0 = f.mu(W * (0.33 if v == "w" else 0.16))
        u1 = W if v == "w" else f.mu(W - 1.0)
        f.ground(0, W, 0, D)
        f.upper(u0, u1, uv, D)
    p, e, g = 0.45, f.t["eave"], f.t["verge"]
    f.zl = 3.02
    x0, x1 = (u0, u1) if v != "g" else (u0, W)
    f.plate(p, e)
    axis = "u" if (x1 - x0) >= (D - uv) - 0.3 else "v"
    short = min(x1 - x0, D - uv)
    f.irimoya(x0, x1, uv, D, f.zp, p, e, g, short * 0.22, axis, "IW_Bldg_PlasterWhite")
    lo = ("eave", 0.40, f.t["lower"])
    end = ("verge", 0.24)
    if v == "w":
        f.body(0, W, 0, D, f.zl, low=True, F=lo, L=lo, R=end, B=end)
    elif v == "s":
        f.body(0, W, 0, D, f.zl, low=True, F=lo, L=lo, R=lo, B=end)
    else:
        f.body(0, W, gd, D, f.zl, low=True, F=lo, L=lo if u0 > 0 else end, R=end, B=end)
        f.gable(0, gw, 0, D, f.zl, 0.40, 0.42, 0.42, "v", low=True, B=("wall",), L=lo)         # its left slope goes on in the lower roof beside the upper floor
    f.look.update(layers=5, oni=0.9, low_layers=2)
    f.door_style = "slide"
    f.door_lim = (0.15, gw - 0.12) if v == "g" else None

    def openings():
        ground_front(f, first=gw + 0.1 if v == "g" else 2.10)
        ground_rest(f)
        if f.sun == "F":
            rooms(f, "F", 2, [("bed", 1.0)] if x1 - x0 < 5.0 else [("bed", 1.0), ("kids", 0.8)], slide=0.8)
        upper_rest(f, skip=("F",) if f.sun == "F" else ())
    return openings


@recipe
def _a5(f, v):
    """Render house of the eighties with a lower roof round the door's corner and a balcony on the other half. Variant n: no balcony, the lower roof runs through."""
    W, D = f.W, f.D
    u0, uv, ub = f.mu(W * 0.20), f.mv(1.82), f.mu(W * 0.56)
    f.ground(0, W, 0, D)
    f.upper(u0, W, uv, D)
    p, e = 0.45, f.t["eave"]
    f.zl = 3.04
    f.plate(p, e)
    f.hip(u0, W, uv, D, f.zp, p, e)
    lo, end = ("eave", 0.40, f.t["lower"]), ("verge", 0.22)
    if v == "n":
        f.body(0, W, 0, D, f.zl, low=True, F=lo, L=lo, R=end, B=end)
    else:
        f.body(0, ub, 0, D, f.zl, low=True, F=lo, L=lo, R=("wall",), B=end)
        f.deck(ub, W, 0, uv, f.f2 + 0.02, "box" if f.r.random() < 0.65 else "rail")
    f.look.update(layers=3, oni=0.6)
    f.door_style = "slide" if f.era == "s40" or f.r.random() < 0.3 else "carved"

    def openings():
        ground_front(f)
        ground_rest(f)
        if v == "n":
            upper_rest(f)
        else:
            rooms(f, "F", 2, [("kids", 1.0)], u0, ub, slide=0.8)
            rooms(f, "F", 2, [("sweep2", 1.0)], ub, W, slide=0.4)
            upper_rest(f, skip=("F",))
    return openings


@recipe
def _a4(f, v):
    """Plain two-storey block of the late seventies and eighties: hip roof, shutter boxes in one line, a narrow lower roof over the ground floor front (variant p)
    or a balcony before the middle (variant b)."""
    W, D = f.W, f.D
    f.ground(0, W, 0, D); f.upper(0, W, 0, D)
    p, e = (0.45 if f.tile else 0.32), f.t["eave"]
    f.plate(p, e)
    f.hip(0, W, 0, D, f.zp, p, e)
    if v == "p":
        f.canopy(0.0, W, 0.62, f.f2 - 0.30, 0.38)
    f.look.update(layers=2, oni=0.5)
    f.door_style = "slide" if f.era in OLD and f.tile else "carved"
    f.hood = v != "p"

    def openings():
        ground_front(f)
        ground_rest(f)
        if v == "b" and f.sun != "B" and f.front_clear >= 1.0:
            m = f.mu(W * 0.30)
            rooms(f, "F", 2, [("kids", 1.0)], 0, m, slide=0.4)
            balcony_on(f, "F", m, f.mu(m + 3.64 if W - m > 4.6 else W - 0.5), "steel")
            if W - m > 5.4:
                rooms(f, "F", 2, [("bed", 1.0)], m + 3.7, W, slide=0.4)
            upper_rest(f, skip=("F",))
        else:
            if f.sun != "F" and side_balcony(f, "steel" if f.era in OLD else "alu"):
                upper_rest(f, skip=(f.sun,))
            else:
                upper_rest(f)
    return openings


@recipe
def _a3(f, v):
    """Terrace house of the seventies: the ground floor runs forward under a flat roof with a railing, above it a very low hip with a wide thin eave."""
    W, D = f.W, f.D
    uv = f.mv(1.82)
    f.ground(0, W, 0, D); f.upper(0, W, uv, D)
    p, e = 0.26, 0.85
    f.plate(p, e)
    f.hip(0, W, uv, D, f.zp, p, e)
    f.deck(0, W, 0, uv, f.f2 + 0.02, "rail" if v == "r" else "box")
    f.look.update(layers=1, oni=0.0)
    f.door_style = "carved"

    def openings():
        ground_front(f)
        ground_rest(f)
        if f.sun == "B":
            rooms(f, "F", 2, [("kids", 1.0), ("sweep", 1.0)], slide=0.7)
        else:
            rooms(f, "F", 2, [("sweep", 0.8), ("sweep2", 1.2)], slide=0.7)
        upper_rest(f, skip=("F",))
    return openings


@recipe
def _a8(f, v):
    """Around 2000: main hip and a gable wing that stands forward over both storeys, a solid balcony between them."""
    W, D = f.W, f.D
    uw, sv = f.mu(W * 0.58), f.mv(0.91)
    f.ground(0, W, 0, D)
    f.upper(uw, W, 0, D); f.upper(0, W, sv, D)
    p, e = 0.45, f.t["eave"]
    f.plate(p, e)
    f.hip(0, W, sv, D, f.zp, p, e)
    f.gable(uw, W, 0, sv + (W - uw) / 2 * 1.25 + 0.3, f.zp, 0.55 if v == "s" else 0.45, e, 0.42, "v", B=("wall",), inner=())
    f.zones.append(("F", 1, uw, W, f.accent)); f.zones.append(("F", 2, uw, W, f.accent))
    f.look.update(layers=2, oni=0.45)
    f.door_style = "carved" if f.era == "h1" else "modern"

    def openings():
        rooms(f, "F", 1, [("room", 1.0)] if f.sun != "B" else [("kitchen", 1.0)], uw, W, slide=0.4)
        ground_front(f, hi=uw)
        ground_rest(f)
        rooms(f, "F", 2, [("sweep", 1.0), ("hall" if f.sun == "B" else "kids", 0.9)], 0, uw)
        rooms(f, "F", 2, [("bay" if f.r.random() < 0.4 else "kids", 1.0)], uw, W, slide=0.3)
        upper_rest(f, skip=("F",))
    f.deck(0, uw, 0, sv, f.f2 + 0.02, "box")
    return openings


@recipe
def _a11(f, v):
    """Builder row: a tall hip with a one-storey block at its feet that has its own low hip (variant g: gables instead)."""
    W, D = f.W, f.D
    uv, uw = f.mv(1.82), f.mu(W * 0.62)
    f.ground(0, uw, 0, D); f.ground(0, W, uv if f.r.random() < 0.6 else f.mv(0.91), D)
    f.upper(0, W, uv, D)
    p, e = (0.45 if v == "h" else 0.50), f.t["eave"]
    f.plate(p, e)
    f.zl = 3.05
    back = f.G[1][2] + D / 2
    if v == "h":
        f.hip(0, W, uv, D, f.zp, p, e)
        f.hip(0, uw, 0, uv + 1.0, f.zl, 0.40, f.t["lower"], low=True, B=("wall",))
    else:
        f.gable(0, W, uv, D, f.zp, p, e, f.t["verge"], "u" if v == "u" else "v")
        f.gable(0, uw, 0, uv + 1.0, f.zl, 0.45, f.t["lower"], 0.30, "v", low=True, B=("wall",))
    if back < uv - 0.1:
        f.body(uw - 0.6, W, back, uv + 0.6, f.zl, low=True, F=("eave", 0.40, f.t["lower"]), L=("wall",), R=("eave", 0.40, f.t["lower"]) if v == "h" else ("verge", 0.2))
    f.look.update(layers=1, oni=0.4)
    f.door_style = "modern" if f.era != "h1" else "carved"

    def openings():
        if f.sun == "F":
            rooms(f, "F", 1, [("wc", 1.0), ("room", 2.0)], 2.0, uw, slide=0.3)
            rooms(f, "F", 1, [("living", 1.0)], uw, W, slide=0.3)
        else:
            rooms(f, "F", 1, [("wc", 1.0), ("bath" if f.sun == "B" else "room", 1.4)], 2.0, uw, slide=0.3)
            rooms(f, "F", 1, [("kitchen" if f.sun != "R" else "room", 1.0)], uw, W, slide=0.3)
        ground_rest(f)
        done = side_balcony(f, "alu" if f.era != "r1" else "box")
        upper_rest(f, skip=(f.sun,) if done else ())
    return openings


@recipe
def _a2(f, v):
    """Narrow gable to the street, low lean-tos on the far flank and at the back; ribbed sheet, two colours."""
    W, D = f.W, f.D
    uw, vb = f.mu(W - (0.91 if W < 7.0 else 1.365)), f.mv(D - (1.82 if D > 8.4 else 0.91))
    f.ground(0, W, 0, D)
    f.upper(0, uw, 0, vb)
    p, e, g = 0.40, 0.38, 0.38
    f.plate(p, e)
    f.zp = min(f.zp, f.f2 + 2.55)
    f.gable(0, uw, 0, vb, f.zp, p, e, g, "v")
    f.zl = 2.86
    f.body(0, W, 0, D, f.zl, low=True, R=("eave", 0.24, 0.22), B=("eave", 0.24, 0.22) if v == "b" else ("verge", 0.12), F=("verge", 0.12), L=("verge", 0.12))
    f.look.update(layers=2, oni=0.4)
    f.door_style = "slide"
    if v == "c":
        f.canopy(0.0, uw, 0.55, f.f2 - 0.32, 0.30)
        f.hood = False

    def openings():
        ground_front(f, hi=uw)
        ground_rest(f)
        rooms(f, "F", 2, [("room" if f.sun == "F" else "kids", 1.0)] if uw < 5.6 or f.r.random() < 0.6 else [("hall", 0.8), ("kids", 1.4)], slide=0.7)
        upper_rest(f, skip=("F",))
    return openings


@recipe
def _a13(f, v):
    """Small house of an estate around 1970: a tower with a hut. The door is in the one-storey wing, which has a gable of its own (m: or a lean-to)."""
    W, D = f.W, f.D
    uw, vb = f.mu(W * 0.36), f.mv(D * 0.84)
    back = f.mv(0.455) if f.front_clear > 1.0 and v == "s" else 0.0
    f.ground(uw, W, 0, D); f.ground(0, W, back, D)
    f.upper(uw, W, 0, vb)
    p, e, g = 0.42, 0.45, 0.42
    f.plate(p, e)
    f.zp = min(f.zp, f.f2 + 2.55)
    f.gable(uw, W, 0, vb, f.zp, p, e, g, "v")
    f.zl = 2.92
    if v != "m":
        f.gable(0, uw + 1.4, back, D, f.zl, 0.42, 0.40, 0.36, "v", low=True, R=("wall",), inner=(("R", None),) if D - vb > 0.3 else ())
        if D - vb > 0.3:
            f.body(uw - 0.2, W, vb - 0.4, D, f.zl, low=True, L=("wall",), F=("wall",), B=("eave", 0.36, 0.36), R=("verge", 0.24))
    else:
        f.body(0, W, 0, D, f.zl, low=True, L=("eave", 0.36, 0.40), B=("eave", 0.36, 0.40) if D - vb > 0.3 else ("verge", 0.2), F=("verge", 0.24), R=("verge", 0.24))
    f.look.update(layers=2, oni=0.45)
    f.canopy(uw, W, 0.60, f.f2 - 0.34, 0.34)
    f.door_style = "slide"
    f.hood = v == "m"

    def openings():
        ground_front(f, lo=max(uw, 2.05))
        ground_rest(f)
        rooms(f, "F", 2, [("room" if f.sun == "F" else "kids", 1.0)], slide=0.7)
        upper_rest(f, skip=("F",))
    return openings


@recipe
def _a6(f, v):
    """Stepped gables, around 1990. s: a wide gable, a smaller one before it over the far wing, a third over the porch; r: the main ridge runs along the street and the
    wing's gable cuts into it; p: as s, but a lower roof beside the wing instead of the porch gable."""
    W, D = f.W, f.D
    uw, sv = f.mu(W * 0.54), f.mv(0.91)
    f.ground(uw, W, 0, D); f.ground(0, W, sv if v == "s" else 0.0, D)
    f.upper(uw, W, 0, D); f.upper(0, W, sv, D)
    p, e, g = 0.50, f.t["eave"], f.t["verge"]
    f.plate(p, e)
    main = f.gable(0, W, sv, D, f.zp, p, e, g, "u" if v == "r" else "v")
    if v == "r":
        f.gable(uw, W, 0, sv + (W - uw) / 2 + 0.6, f.zp, p, e, 0.40, "v", B=("wall",))
    else:
        wing = f.gable(uw, W, 0, sv, f.zp - 0.40, p, 0.42, 0.40, "v", B=("wall",))
        wing.group = [f.rect(-1, W + 1, sv, D)]
        f.inners.append((main, "F", [wing]))
    f.zl = 3.0
    if v == "s":
        f.porch_gable(0.10, f.mu(2.05) + 0.05, 0.0, sv, 2.80)
    else:
        f.body(0, uw, 0, sv + 0.5, f.zl, low=True, F=("eave", 0.42, 0.42), L=("verge", 0.22))
    f.look.update(layers=2, oni=0.5)
    f.door_style = "carved"
    f.hood = False

    def openings():
        rooms(f, "F", 1, [("living" if f.sun == "F" else ("bay" if f.sun != "B" else "kitchen"), 1.0)], uw, W, slide=0.3)
        ground_front(f, hi=uw)
        ground_rest(f)
        rooms(f, "F", 2, [("kids" if f.sun != "B" else "hall", 1.0)], 0, uw, slide=0.6)
        rooms(f, "F", 2, [("bay" if f.r.random() < 0.5 else "kids", 1.0)], uw, W, slide=0.3)
        done = f.sun != "F" and side_balcony(f, "alu")
        upper_rest(f, skip=("F", f.sun) if done else ("F",))
    return openings


@recipe
def _a7(f, v):
    """Gable to the street of the nineties; the ground floor stands back under the upper one: a dark slit under its chest."""
    W, D = f.W, f.D
    sv = f.mv(0.455)
    f.ground(0, W, sv, D); f.upper(0, W, 0, D)
    p, e, g = 0.50, f.t["eave"], f.t["verge"]
    f.plate(p, e)
    if v == "o":                                # ridge off the middle
        um = f.mu(W * 0.36)
        f.body(0, W, 0, D, f.zp, F=("verge", g), B=("verge", g), L=("eave", p * 1.28, e), R=("eave", p * 0.78, e))
        del um
    else:
        f.gable(0, W, 0, D, f.zp, p, e, g, "v")
    f.look.update(layers=2, oni=0.4)
    f.door_style = "carved" if f.era == "h1" else "modern"
    f.hood = False

    def openings():
        ground_front(f)
        ground_rest(f)
        big = f.sun != "B"
        rooms(f, "F", 2, [("hall", 0.9), ("bay" if big else "kids", 1.7), (None, 0.5)], slide=0.5)
        done = f.sun != "F" and side_balcony(f, "box" if f.era != "h1" else "alu")
        upper_rest(f, skip=("F", f.sun) if done else ("F",))
    return openings


@recipe
def _a9(f, v):
    """Plain long box around 2005, ridge along the street, its upper far corner cut out for a balcony (variant c: the balcony stands on the middle, variant d: none)."""
    W, D = f.W, f.D
    uc, vc = f.mu(W - 3.18), f.mv(1.365)
    f.ground(0, W, 0, D)
    if v == "i":
        f.upper(0, uc, 0, D); f.upper(0, W, vc, D)
    else:
        f.upper(0, W, 0, D)
    p, e, g = 0.42 if v != "d" else 0.35, f.t["eave"], f.t["verge"]
    f.plate(p, e)
    f.gable(0, W, 0, D, f.zp, p, e, g, "u")
    f.look.update(layers=1, oni=0.4)
    f.door_style = "modern"
    f.hood = True

    def openings():
        ground_front(f)
        ground_rest(f)
        skip = ("F",)
        if v == "i":
            rooms(f, "F", 2, [("slits", 0.8), ("kids", 1.6)] if uc > 3.4 else [("kids", 1.0)], 0, uc, slide=0.3)
            rooms(f, "F", 2, [("sweep", 1.0)], uc, W, slide=0.4)
        elif v == "c" and f.front_clear >= 1.0 and f.sun != "B":
            m = f.mu(W * 0.36)
            rooms(f, "F", 2, [("kids", 1.0)], 0, m, slide=0.3)
            balcony_on(f, "F", m, W - 0.1, "box")
        else:
            if f.sun != "F" and side_balcony(f, "box" if f.era == "h10" else "alu"):
                skip = ("F", f.sun)
            rooms(f, "F", 2, [("kids", 1.3), ("hall", 0.7), ("kids", 1.3)] if W > 7.0 else [("kids", 1.0), ("bed", 1.0)], slide=0.4)
        upper_rest(f, skip=skip)
    if v == "i":
        f.deck(uc, W, 0, vc, f.f2 + 0.02, "box")
        f.inset = (uc, W, 0, vc)
    return openings


@recipe
def _a10(f, v):
    """White builder house of the 2010s: ridge off the middle or two slopes at two heights with a strip of wall between, a balcony box across the front, one dark
    field from the ground to the eave."""
    W, D = f.W, f.D
    f.ground(0, W, 0, D); f.upper(0, W, 0, D)
    e, g = f.t["eave"], f.t["verge"]
    if v == "t":                                # two slopes, the front one stands higher
        vm = f.mv(D * 0.42)
        f.plate(0.32, e)
        f.body(0, W, 0, vm, f.zp + 0.05, F=("eave", 0.36, e), B=("verge", 0.22), L=("verge", g), R=("verge", g), inner=(("B", None),))
        f.body(0, W, vm, D, f.zp, B=("eave", 0.20, e), F=("wall",), L=("verge", g), R=("verge", g))
    elif v == "g":                              # the high slope lies across: gable with unequal sides to the street
        f.plate(0.42, e)
        f.body(0, W, 0, D, f.zp, F=("verge", g), B=("verge", g), L=("eave", 0.62, e), R=("eave", 0.30, e))
    else:
        f.plate(0.50, e)
        f.body(0, W, 0, D, f.zp, F=("eave", 0.52, e), B=("eave", 0.27, e), L=("verge", g), R=("verge", g))
    f.look.update(layers=1, oni=0.0)
    f.door_style = "modern"
    f.columns.append(("F", 0.0, f.mu(2.05), f.accent))
    f.hood = True

    def openings():
        ground_front(f)
        ground_rest(f)
        skip = ("F",)
        cu = f.mu(2.05)
        if f.sun != "B" and f.front_clear >= 0.9:
            balcony_on(f, "F", cu + 0.05, W, "box")
        else:
            rooms(f, "F", 2, [("kids", 1.2), ("slits", 0.7), ("bed", 1.0)] if W > 7.2 else [("kids", 1.0), ("slits", 0.8)], cu, W, slide=0.4)
            if side_balcony(f, "box"):
                skip = ("F", f.sun)
        rooms(f, "F", 2, [("slits", 1.0)], 0.0, cu, slide=0.4)
        upper_rest(f, skip=skip)
    return openings


@recipe
def _a12(f, v):
    """Narrow house with the car underneath: door block and car port side by side under low gables, the upper floor behind and above them."""
    W, D = f.W, f.D
    uv, uw, vc = f.mv(1.82), f.mu(2.275), f.mv(4.55)
    pw = 0.16                                   # the wall that carries the far flank
    f.ground(0, uw, 0, D); f.ground(0, W, vc, D); f.ground(W - pw, W, 0, D)
    f.upper(0, W, uv, D)
    p, e, g = 0.45, f.t["eave"], f.t["verge"]
    f.plate(p, e)
    f.gable(0, W, uv, D, f.zp, p, e, g, "v")
    f.zl = 2.95
    f.gable(0, uw, 0, uv + 1.2, f.zl - 0.12, 0.45, 0.24, 0.30, "v", low=True, B=("wall",))
    f.gable(uw, W, 0, uv + 1.2, f.zl, 0.45, 0.24, 0.30, "v", low=True, B=("wall",))
    f.garage = (uw, W - pw, 0.0, vc, uv)
    f.look.update(layers=2, oni=0.4)
    f.door_style = "carved"
    f.hood = False

    def openings():
        ground_rest(f, skip=("R",))
        rooms(f, "R", 1, [("room", 1.0)], vc + 0.2, D)
        rooms(f, "F", 2, [("kids", 1.0), ("kids", 1.2)] if W > 5.8 else [("room", 1.0)], slide=0.5)
        upper_rest(f, skip=("F",))
    return openings
