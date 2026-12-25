"""form_choice.py - which house has which form, period, wall, roof and balcony. The town was not planned: neighbours differ. All detached houses of the walkable core are
decided together, one after the other in the order of the layout, each against the ones near it that are already decided; everything is deterministic."""
import json
import math
import os

from .core import REPO, seed_of

# what a recipe needs: kinds of the layout's roof, (variant, period) pairs, widths, how it likes the compass of its front (S, N, E, W), how many of 71 it may be
RECIPES = {
    "A1": dict(roof=("hip_tile",), forms=(("w", "s40"), ("g", "s40"), ("s", "s50"), ("w", "s50"), ("g", "s50")), wmin=7.0, front="SNEW"),
    "A5": dict(roof=("hip_tile", "hip"), forms=(("b", "s50"), ("n", "s50"), ("b", "h1"), ("n", "h1")), wmin=7.0, front="SNEW"),
    "A4": dict(roof=("hip_tile", "hip"), forms=(("p", "s50"), ("b", "s50"), ("p", "h1"), ("b", "h1")), wmin=5.5, front="SNEW"),
    "A3": dict(roof=("hip",), forms=(("r", "s50"), ("b", "s50")), wmin=6.9, front="SEW"),
    "A8": dict(roof=("hip",), forms=(("e", "h10"), ("s", "h1")), wmin=7.8, front="SEWN"),
    "A11": dict(roof=("hip", "gable"), forms=(("h", "h10"), ("g", "h10"), ("h", "r1"), ("u", "r1"), ("g", "h1")), wmin=6.6, front="NEW"),
    "A2": dict(roof=("gable",), forms=(("b", "s40"), ("c", "s50"), ("n", "s50")), wmin=5.6, front="SNEW"),
    "A6": dict(roof=("gable",), forms=(("s", "h1"), ("r", "h1"), ("p", "h10")), wmin=7.6, front="SNEW"),
    "A7": dict(roof=("gable",), forms=(("m", "h1"), ("m", "h10"), ("o", "h10")), wmin=6.6, front="SNEW"),
    "A9": dict(roof=("gable",), forms=(("i", "h10"), ("c", "h10"), ("d", "h1")), wmin=7.1, front="SEWN"),
    "A10": dict(roof=("gable",), forms=(("a", "r1"), ("t", "r1"), ("g", "r1")), wmin=6.6, front="SEWN"),
    "A12": dict(roof=("gable",), forms=(("m", "h1"),), wmin=5.6, wmax=6.9, front="SNEW"),
    "A13": dict(roof=("gable",), forms=(("s", "s40"), ("h", "s50"), ("m", "s50")), wmin=6.9, front="SNEW"),
}
SHARE = {"A1": 7, "A5": 7, "A4": 7, "A3": 3, "A8": 4, "A11": 9, "A2": 6, "A6": 6, "A7": 6, "A9": 6, "A10": 5, "A12": 2, "A13": 6}

N = "IW_Bldg_"
# clothes: ground floor, upper floor, accent field, belt, fascia, pipes, metal of shutters; by period
CLOTHES = {
    "s40": (("MortarBeige", "MortarBeige", "MortarBeige", None, "FasciaBrown", "PipeBrown"), ("TimberDark", "PlasterWhite", "TimberDark", "FasciaBrown", "FasciaBrown", "PipeBrown"),
            ("MortarSand", "MortarSand", "MortarSand", None, "FasciaBrown", "PipeGrey"), ("MortarGrey", "SidingGreen", "MortarGrey", None, "Fascia", "PipeGrey"),
            ("SidingCream", "SidingCream", "SidingCream", None, "FasciaBrown", "PipeIvory"), ("MortarOlive", "MortarOlive", "MortarOlive", None, "FasciaBrown", "PipeBrown"),
            ("MortarGrey", "MortarGrey", "MortarGrey", None, "Fascia", "PipeGrey"), ("SidingBlue", "SidingCream", "SidingBlue", None, "Fascia", "PipeGrey")),
    "s50": (("MortarBeige", "MortarBeige", "BrickTile", None, "FasciaBrown", "PipeBrown"), ("MortarSand", "PlasterWhite", "MortarSand", "FasciaBrown", "FasciaBrown", "PipeBrown"),
            ("MortarRose", "MortarRose", "MortarRose", None, "FasciaBrown", "PipeBrown"), ("MortarOlive", "MortarOlive", "MortarOlive", None, "FasciaBrown", "PipeBrown"),
            ("PlasterWhite", "PlasterWhite", "Stone", None, "FasciaBrown", "PipeIvory"), ("SidingGreen", "SidingCream", "SidingGreen", None, "FasciaBrown", "PipeGrey"),
            ("BrickTile", "MortarBeige", "BrickTile", "FasciaBrown", "FasciaBrown", "PipeBrown"), ("MortarGrey", "MortarGrey", "MortarGrey", None, "Fascia", "PipeGrey"),
            ("MortarBrown", "MortarSand", "MortarBrown", "FasciaBrown", "FasciaBrown", "PipeBrown"), ("SidingBlue", "SidingBlue", "SidingBlue", None, "Fascia", "PipeGrey")),
    "h1": (("SidingBrickCream", "MortarBeige", "SidingBrickBrown", "Fascia", "Fascia", "PipeIvory"), ("BrickTile", "PlasterWhite", "BrickTile", "Fascia", "Fascia", "PipeIvory"),
           ("SidingBrickBrown", "MortarSand", "SidingBrickBrown", "FasciaBrown", "FasciaBrown", "PipeBrown"), ("MortarRose", "MortarRose", "BrickTile", "Fascia", "Fascia", "PipeIvory"),
           ("SidingBrickGrey", "ConcreteWhite", "SidingBrickGrey", "Fascia", "Fascia", "PipeGrey"), ("MortarBlue", "MortarBlue", "Stone", None, "Fascia", "PipeGrey"),
           ("MortarBrown", "MortarBeige", "MortarBrown", "FasciaBrown", "FasciaBrown", "PipeBrown"), ("SidingBrickCream", "SidingBrickCream", "SidingBrickBrown", None, "FasciaBrown", "PipeBrown")),
    "h10": (("SidingBrickBrown", "SidingBrickCream", "SidingBrickBrown", "FasciaBrown", "FasciaBrown", "PipeBrown"), ("SidingBrickGrey", "WhitePanel", "SidingBrickGrey", "Fascia", "Fascia", "PipeGrey"),
            ("SidingBrickCream", "SidingBrickWhite", "SidingBrickBrown", "Fascia", "Fascia", "PipeIvory"), ("BrickTile", "SidingBrickCream", "BrickTile", "Fascia", "Fascia", "PipeIvory"),
            ("SidingBrickDark", "SidingBrickWhite", "SidingBrickDark", "Fascia", "Fascia", "PipeGrey"), ("MortarOlive", "SidingBrickCream", "MortarOlive", "Fascia", "Fascia", "PipeIvory"),
            ("SidingBrickWhite", "MortarBlue", "SidingBrickGrey", "Fascia", "Fascia", "PipeGrey")),
    "r1": (("SidingBrickWhite", "SidingBrickWhite", "SidingBrickDark", None, "SteelDark", "PipeGrey"), ("WhitePanel", "WhitePanel", "TimberDark", None, "SteelDark", "PipeGrey"),
           ("SidingBrickGrey", "SidingBrickGrey", "Galvalume", None, "SteelDark", "PipeGrey"), ("Galvalume", "Galvalume", "TimberDark", None, "SteelDark", "PipeGrey"),
           ("SidingBrickCream", "SidingBrickCream", "SidingBrickDark", None, "FasciaBrown", "PipeBrown")),
}
TONE = {"MortarBeige": "beige", "SidingBrickCream": "beige", "SidingCream": "beige", "MortarSand": "sand", "PlasterWhite": "white", "ConcreteWhite": "white", "WhitePanel": "white",
        "SidingBrickWhite": "white", "MortarGrey": "grey", "SidingBrickGrey": "grey", "SidingMetal": "grey", "MortarOlive": "olive", "SidingGreen": "olive", "MortarRose": "rose",
        "MortarBlue": "blue", "SidingBlue": "blue", "MortarBrown": "brown", "Galvalume": "dark", "SidingBrickDark": "dark", "TimberDark": "timber", "BrickTile": "brick",
        "SidingBrickBrown": "brick", "Stone": "grey"}
R = "IW_Roof_"
# roofs by period; the layout's colour comes first when the period knows it
ROOFS = {"tile": {"grey": R + "TileGrey", "dark_grey": R + "TileDark", "blue_glazed": R + "TileBlue", "dark_metal": R + "TileDark"},
         "s40": (R + "TileGrey", R + "MetalRed", R + "MetalBlue", R + "TileDark"), "s50": (R + "TileBlue", R + "TileDark", R + "MetalBlue", R + "SlateGrey", R + "MetalRed"),
         "h1": (R + "SlateDark", R + "TileDark", R + "SlateGrey", R + "TileBlue"), "h10": (R + "SlateDark", R + "SlateGrey", R + "MetalDark"),
         "r1": (R + "MetalDark", R + "Galvalume", R + "SlateDark")}
SHEET_ONLY = ("A3",)                    # too flat for tiles

# houses whose place in the walk asks for a form of its own: id -> (recipe, variant, period)
HAND = {}

_town = {}


def layout():
    if "L" not in _town:
        with open(os.path.join(REPO, "Assets", "Iwatsuki", "Layout", "iwatsuki_layout.json"), encoding="utf-8") as f:
            _town["L"] = json.load(f)
    return _town["L"]


def front_of(b):
    return "NESW"[int(((b["facing"] + 45) % 360) // 90)]


def gaps(b):
    """Free metres before each side of a house (house frame: F front, R right, B back, L left), as far as another building."""
    if "boxes" not in _town:
        _town["boxes"] = [(o["id"], o["center"][0], o["center"][1], math.radians(180 - o["facing"]), o["size"][0] / 2, o["size"][1] / 2) for o in layout()["buildings"]]
    th = math.radians(180 - b["facing"]); c, s = math.cos(th), math.sin(th)
    W, D = b["size"]; cx, cy = b["center"]
    near = [o for o in _town["boxes"] if o[0] != b["id"] and abs(o[1] - cx) + abs(o[2] - cy) < 45]
    out = {}
    for k, (nx, ny), h, e in (("F", (0, -1), D / 2, W / 2), ("R", (1, 0), W / 2, D / 2), ("B", (0, 1), D / 2, W / 2), ("L", (-1, 0), W / 2, D / 2)):
        best = 9.0
        for i in range(9):
            t = -e + 2 * e * i / 8
            px, py = nx * h - ny * t, ny * h + nx * t
            wx, wy, dx, dy = cx + px * c - py * s, cy + px * s + py * c, nx * c - ny * s, nx * s + ny * c
            for _, ox, oy, oth, hw, hd in near:
                oc, os_ = math.cos(oth), math.sin(oth)
                qx, qy = (wx - ox) * oc + (wy - oy) * os_, -(wx - ox) * os_ + (wy - oy) * oc
                vx, vy = dx * oc + dy * os_, -dx * os_ + dy * oc
                t0, t1 = 0.0, best
                for q, v, hh in ((qx, vx, hw), (qy, vy, hd)):
                    if abs(v) < 1e-9:
                        if abs(q) > hh:
                            t0, t1 = 1.0, 0.0
                    else:
                        a, b_ = sorted(((-hh - q) / v, (hh - q) / v)); t0, t1 = max(t0, a), min(t1, b_)
                if t0 < t1:
                    best = t0
        out[k] = best
    yd = float(b.get("yard_depth", 0.0) or 0.0)
    if b.get("frontage"):
        out["F"] = min(out["F"], max(0.5, 2 * yd))        # the eave stays over the own yard
    return out


def _dice(b, *w):
    return (seed_of(b["id"], "choice", *w) % 9973) / 9973.0


def _roof_mats(b, name, era):
    if b["roof"] == "hip_tile":
        return [ROOFS["tile"][b.get("roof_color", "grey")]]
    own = {"grey": ("SlateGrey", "TileGrey", "Galvalume"), "dark_grey": ("SlateDark", "TileDark", "MetalDark"), "blue_glazed": ("TileBlue", "MetalBlue"), "dark_metal": ("MetalDark", "Galvalume")}
    m = list(ROOFS[era])
    first = [R + n for n in own.get(b.get("roof_color", "grey"), ()) if R + n in m]
    m = first + [x for x in m if x not in first]
    if name in SHEET_ONLY:
        m = [R + "MetalDark", R + "MetalBlue", R + "MetalRed"]
    return m


def town():
    """{id: dict(recipe, variant, era, clothes, roof)} of every detached house of the core."""
    if "who" in _town:
        return _town["who"]
    houses = [b for b in layout()["buildings"] if b["type"] == "A" and b["zone"] == "core"]
    who, count, forms_n = {}, {}, {}
    order = [b for b in houses if b["id"] in HAND] + [b for b in houses if b["id"] not in HAND]
    for b in order:
        W = b["size"][0]; fr = front_of(b)
        near = sorted(((math.hypot(b["center"][0] - o["center"][0], b["center"][1] - o["center"][1]), who[o["id"]]) for o in houses if o["id"] in who and o is not b), key=lambda t: t[0])
        near = [(d, w) for d, w in near if d < 60.0][:7]
        def close(d): return 1.0 / (1.0 + (d / 14.0) ** 2)
        best = None
        hand = HAND.get(b["id"])
        for name, c in RECIPES.items():
            if hand and hand[0] != name or not hand and (b["roof"] not in c["roof"] or not c["wmin"] <= W <= c.get("wmax", 99) or fr not in c["front"]):
                continue
            for v, era in c["forms"]:
                if hand and hand[1:] != (v, era):
                    continue
                cost = 2.2 * count.get(name, 0) / SHARE[name] + 1.6 * forms_n.get((name, v, era), 0) / (SHARE[name] / len(c["forms"])) * 0.5
                cost += 0.12 * c["front"].index(fr)
                for d, w in near:
                    k = close(d)
                    cost += k * (3.2 * (w["recipe"] == name) + 2.2 * (w["recipe"] == name and w["variant"] == v) + 0.5 * (w["era"] == era))
                cost += 0.35 * _dice(b, name, v, era)
                if best is None or cost < best[0]:
                    best = (cost, name, v, era)
        _, name, v, era = best
        pick = None
        for i, cl in enumerate(CLOTHES[era]):
            cost = 0.5 * _dice(b, "cloth", i)
            wall = b.get("wall")
            cost += 0.0 if (TONE[cl[1]] in ("grey", "white", "blue")) == (wall == "mortar_grey") or cl[0].startswith("Siding") == (wall == "siding_metal") else 0.25
            for d, w in near:
                k = close(d)
                cost += k * (2.0 * (TONE[w["clothes"][1]] == TONE[cl[1]]) + 1.0 * (TONE[w["clothes"][0]] == TONE[cl[0]]) + 1.5 * (w["clothes"][:2] == cl[:2]))
            if pick is None or cost < pick[0]:
                pick = (cost, cl)
        roof = None
        for i, m in enumerate(_roof_mats(b, name, era)):
            cost = 0.45 * i + 0.2 * _dice(b, "roof", i) + sum(close(d) * 1.4 * (w["roof"] == m) for d, w in near)
            if roof is None or cost < roof[0]:
                roof = (cost, m)
        who[b["id"]] = dict(recipe=name, variant=v, era=era, clothes=pick[1], roof=roof[1])
        count[name] = count.get(name, 0) + 1; forms_n[(name, v, era)] = forms_n.get((name, v, era), 0) + 1
    _town["who"] = who
    return who


def of(b):
    """The choice for a house; one that is not in the core of the layout gets a plain one by its id."""
    w = town().get(b["id"])
    if w:
        return w
    names = [n for n, c in RECIPES.items() if b.get("roof") in c["roof"] and c["wmin"] <= b["size"][0] <= c.get("wmax", 99)] or ["A4"]
    name = names[int(_dice(b, "far") * len(names)) % len(names)]
    f = RECIPES[name]["forms"]; v, era = f[int(_dice(b, "form") * len(f)) % len(f)]
    cl = CLOTHES[era][int(_dice(b, "cl") * len(CLOTHES[era])) % len(CLOTHES[era])]
    return dict(recipe=name, variant=v, era=era, clothes=cl, roof=_roof_mats(b, name, era)[0])


if __name__ == "__main__":          # table for the report: python -m bldg.form_choice (in Tools/world/blender)
    rows = town()
    for i, w in rows.items():
        print("%-24s %-4s %s %-4s %-18s %-18s %s" % (i, w["recipe"], w["variant"], w["era"], *w["clothes"][:2], w["roof"][8:]))
