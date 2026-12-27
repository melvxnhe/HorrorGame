#!/usr/bin/env python3
"""variants.py - no twins: which piece, turn and size every plant of the layout takes (asset quality update, plants; BRIEF.md "No twins").

  python3 Tools/world/plants/variants.py                 writes Assets/Iwatsuki/Layout/plants/variants.json (10 seconds)
  python3 Tools/world/plants/variants.py --check         writes nothing: counts twins before and after, says whether the file is up to date; exit 1 = out of date or a twin that could be avoided
  python3 Tools/world/plants/variants.py --list weeds    the twins that are left, one line each

A twin is a second plant with the same mesh within 6 m (trees 15 m) whose front looks within 40 degrees of the same bearing. The layout says pieces[variant % n] and a bearing, nothing about
neighbours. This file is read by IwWorldBuilder.Plants.cs (VariedPlants) and bench_world.py; an id that is not in it, or whose piece the kit does not have any more, keeps the rule of the layout.
**Run it again after every build.py --merge that adds or removes pieces**: more variants in kind_to_kit = fewer twins. Same input = same file; a new variant of one kind does not change the others.

What may change, by kind ("turn"):
  free      any bearing and a size of 0.92 to 1.08: plants without a front (weeds, grass, shrubs, trees)
  quarter   steps of 90 degrees: trees with a square grate in the pavement
  half      turned round or not: what has two equal sides (crop rows)
  fixed     only the piece: what stands along a wall (beds, pots, hedges, curtains, climbers), sunflowers (they look east)
Shrubs and trees that have no plant of their own mesh near them stay as they are: their places were checked against houses, lamps and wires.

A family can say more in its KINDS (pl_<family>.py), all optional:
  "turn": "free" | "quarter" | "half" | "fixed"
  "symmetric": ["Tree_Hedge", ...]             these pieces of a fixed kind may be turned by 180 degrees
  "sets": [["Tree_StreetTree", "Tree_StreetTree_F"], ["Tree_StreetTree_B"], ...]      pieces that may stand for each other (one species); the layout's variant picks the set. Without it every
                                               piece of the kind may stand anywhere, but street trees, garden trees, broadleaf trees and junipers stay the piece the layout says
  "by": {"crop": {"taro": ["Tree_CropRow_Taro"], ...}}      pieces for a value of the layout (crop, species): taken when it costs no twin
  "wish_cost": 9                               what a piece costs that is not one of "by" (0.4; a twin costs 1 to 3): more than 3 = never another one (a curved bed in a straight row)
  "turn_by": {"id": {"v_hedge_001": 90, ...}}               degrees added to the bearing of the layout, for a value of the layout
  "weights": {"Tree_Potted_7": 0.3}            seldom ones (a dead plant); 1 = as often as the others
"""
import argparse
import collections
import hashlib
import json
import math
import os
import random
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
LAYOUT = "Assets/Iwatsuki/Layout/iwatsuki_layout.json"
PLACES = "Assets/Iwatsuki/Layout/plants"
NAME = "variants.json"
BAKED = "Tools/world/materials/nature_baked_ids.json"
KIT = "Tools/world/plants/kit"

NEAR, NEAR_TREE, ANGLE = 6.0, 15.0, 40.0
TREES = ("street_tree", "crape_myrtle", "garden_tree", "broadleaf", "cherry", "weeping_willow", "ginkgo", "pine_niwaki", "juniper_column", "bamboo")
TURN = {"weeds": "free", "tall_weeds": "free", "grass_patch": "free", "shrub": "free", "broadleaf": "free", "garden_tree": "free", "cherry": "free", "weeping_willow": "free", "ginkgo": "free",
        "pine_niwaki": "free", "bamboo": "free", "street_tree": "quarter", "crape_myrtle": "quarter", "crop_row": "half"}                                                    # all others: fixed
OWN = ("street_tree", "garden_tree", "broadleaf", "juniper_column")                 # without "sets" the piece of the layout stays: species, or a height of its own
ONLY_IF_TWIN = TREES + ("shrub",)
SCALE = (0.92, 1.08)
SMALLEST = 0.66
LAYOUT_KEYS = ("kind", "variant", "facing", "pos", "crop", "species")


def _read(path):
    with open(os.path.join(REPO, path), encoding="utf-8") as f:
        return f.read()


def _ls(path):
    p = os.path.join(REPO, path)
    return sorted(os.listdir(p)) if os.path.isdir(p) else []


def turn_between(a, b):
    return abs((a - b + 180.0) % 360.0 - 180.0)


def rnd(*key):
    """0..1 out of names: the same on every machine and in every run."""
    return int.from_bytes(hashlib.sha1("|".join(str(k) for k in key).encode()).digest()[:6], "big") / float(1 << 48)


class Plant:
    __slots__ = ("id", "kind", "x", "z", "facing", "reach", "options", "piece", "yaw", "scale", "near", "first", "fixed", "wish", "lay")

    def __init__(self, id_, kind, x, z, facing, reach, piece, fixed=False):
        self.id, self.kind, self.x, self.z, self.facing, self.reach, self.piece, self.first, self.fixed = id_, kind, x, z, facing, reach, piece, piece, fixed
        self.yaw, self.scale, self.near, self.options, self.wish, self.lay = 0.0, 1.0, [], [], None, None


class Kinds:
    """kind_to_kit as the scene builder sees it after build.py --merge."""
    def __init__(self, read=_read, ls=_ls):
        base = json.loads(read(BAKED))
        self.kinds, self.baked, self.kit = {k: dict(v) for k, v in base["kind_to_kit"].items()}, set(base["baked_ids"]), dict(base["kit"])
        for f in ls(KIT):
            if f.endswith(".json"):
                d = json.loads(read(KIT + "/" + f))
                self.kit.update(d.get("kit") or {})
                for k, v in (d.get("kind_to_kit") or {}).items():
                    self.kinds.setdefault(k, {}).update(v)

    def pieces(self, kind):
        return self.kinds.get(kind, {}).get("pieces") or []

    def turn(self, kind):
        return self.kinds.get(kind, {}).get("turn") or TURN.get(kind, "fixed")

    def allowed(self, v):
        """The pieces that may stand here, the layout's own one first; and those that fit a value of the layout best."""
        d, ps = self.kinds[v["kind"]], self.pieces(v["kind"])
        n = int(v.get("variant", 0))
        own = ps[n % len(ps)]
        if d.get("sets"):
            s = [p for p in d["sets"][n % len(d["sets"])] if p in ps]
            ok = s or [own]
        else:
            ok = [own] if v["kind"] in OWN else list(ps)
        wish = None
        for key, table in (d.get("by") or {}).items():
            if v.get(key) in table:
                wish = [p for p in table[v[key]] if p in ok] or wish
        return own, ok, wish


def plants(kinds, read=_read, ls=_ls):
    """Every plant that is an object of its own: those of the layout and, unmovable, those of the places files."""
    out = []
    for v in json.loads(read(LAYOUT))["vegetation"]:
        if v["id"] in kinds.baked or not kinds.pieces(v["kind"]):
            continue
        own, ok, wish = kinds.allowed(v)
        p = Plant(v["id"], v["kind"], v["pos"][0], v["pos"][1], v.get("facing", 0.0), NEAR_TREE if v["kind"] in TREES else NEAR, own)
        p.options, p.wish, p.lay = ok, wish, v
        out.append(p)
    of = {piece: k for k, d in kinds.kinds.items() for piece in d.get("pieces") or []}
    for f in ls(PLACES):
        if f.endswith(".json") and f != NAME:
            for d in json.loads(read(PLACES + "/" + f)).get("pieces", []):
                kind = of.get(d["piece"], "")
                tree = kind in TREES or (kinds.kit.get(d["piece"]) or {}).get("class") in ("tree", "landmark")
                for i, row in enumerate(d["at"]):
                    q = Plant("%s/%s_%03d" % (f[:-5], d["piece"], i), "(places) " + f[:-5], row[0], row[2], row[3] if len(row) > 3 else 0.0, NEAR_TREE if tree else NEAR, d["piece"], True)
                    out.append(q)
    return out


def neighbours(ps):
    cell = NEAR_TREE
    grid = collections.defaultdict(list)
    for i, p in enumerate(ps):
        grid[int(p.x // cell), int(p.z // cell)].append(i)
    for i, p in enumerate(ps):
        gx, gz = int(p.x // cell), int(p.z // cell)
        p.near = [(ps[j], d) for a in (-1, 0, 1) for b in (-1, 0, 1) for j in grid.get((gx + a, gz + b), ())
                  if j != i and (d := math.hypot(p.x - ps[j].x, p.z - ps[j].z)) < max(p.reach, ps[j].reach)]


def is_twin(p, q, d):
    return p.piece == q.piece and d < max(p.reach, q.reach) and turn_between(p.facing + p.yaw, q.facing + q.yaw) < ANGLE


def twins(ps):
    """[(plant, [its twins])]"""
    out = [(p, [q for q, d in p.near if is_twin(p, q, d)]) for p in ps]
    return [(p, t) for p, t in out if t]


def yaws(kinds, p, piece):
    how = kinds.turn(p.kind)
    if how == "fixed" and piece in (kinds.kinds[p.kind].get("symmetric") or ()) or how == "fixed" and (kinds.kit.get(piece) or {}).get("symmetric"):
        how = "half"
    more = next((float(t[p.lay[k]]) for k, t in (kinds.kinds[p.kind].get("turn_by") or {}).items() if p.lay and p.lay.get(k) in t), 0.0)          # a bearing of the layout that means something else
    return [(y + more) % 360 for y in {"free": [5.0 * k for k in range(72)], "quarter": [0.0, 90.0, 180.0, 270.0], "half": [0.0, 180.0]}.get(how, [0.0])]


ROADS = []


def keep_off_the_road(kinds, p):
    """The size with which a patch of grass reaches at most 15 cm over the edge of a carriageway (cars and brooms keep it short there), down to SMALLEST."""
    if not ROADS:
        lay = json.loads(_read(LAYOUT))
        ROADS.extend((a, b, r["width"] / 2) for r in lay["roads"] for a, b in zip(r["polyline"], r["polyline"][1:]))
    edge = 1e9
    for a, b, half in ROADS:
        dx, dz = b[0] - a[0], b[1] - a[1]
        t = min(1.0, max(0.0, ((p.x - a[0]) * dx + (p.z - a[1]) * dz) / max(dx * dx + dz * dz, 1e-9)))
        edge = min(edge, math.hypot(p.x - a[0] - t * dx, p.z - a[1] - t * dz) - half)
    k = kinds.kit.get(p.piece) or {}
    size = p.lay["height"] / k.get("model_height", 1.0)
    reach = k.get("model_radius", 0.5) * size
    return round(min(p.scale, max(SMALLEST, (edge + 0.15) / reach)), 3)


def solve(kinds, ps):
    """Kind by kind (a new variant of one kind leaves the others alone): a start by the hash of the id, then every plant in turn takes what fits its neighbours best; what is
    stuck is shaken with less and less force. Costs: a twin 1 to 3 (3 = side by side), a piece that does not fit the crop 0.4, the same mesh turned away up to 0.15, and little for a piece that is used more
    than its share."""
    for kind in sorted({p.kind for p in ps if not p.fixed}):
        own = [p for p in ps if p.kind == kind]
        mixed = any(len(p.options) > 1 for p in own)
        free = kinds.turn(kind) == "free"
        weight = kinds.kinds[kind].get("weights") or {}
        share = {q: max(float(weight.get(q, 1.0)), 0.01) for q in kinds.pieces(kind)}
        for p in own:
            p.near = [(q, d) for q, d in p.near if q.fixed or q.kind == kind or q.kind < kind or set(q.options) & set(p.options)]
        lone = kind in ONLY_IF_TWIN
        wrong = float(kinds.kinds[kind].get("wish_cost", 0.4))
        move = [p for p in own if not lone or p.wish and p.piece not in p.wish or any(is_twin(p, q, d) for q, d in p.near)]
        if not move:
            continue
        moving = {id(p) for p in move}
        choice = {id(p): [(o, y) for o in p.options for y in yaws(kinds, p, o)] for p in move}
        used = collections.Counter(p.piece for p in own)

        def cost(p, piece, yaw, total):
            c, f = 0.0, p.facing + yaw
            for q, d in p.near:
                if q.piece == piece:
                    r = max(p.reach, q.reach)
                    c += 1.0 + 2.0 * (1.0 - d / r) if d < r and turn_between(f, q.facing + q.yaw) < ANGLE else 0.15 * (1.0 - min(d / r, 1.0))
            if p.wish and piece not in p.wish:
                c += wrong
            return c + 0.06 * used[piece] / share[piece] / total * len(share)

        rng = random.Random("plants:variants:" + kind)
        for p in move:                                                              # start: a piece by its share, a bearing by the hash
            used[p.piece] -= 1
            t, at = sum(share[o] for o in p.options), rnd(p.id, "piece")
            if mixed:
                for o in p.options:
                    at -= share[o] / t
                    if at < 0:
                        break
                p.piece = o
            y = yaws(kinds, p, p.piece)
            p.yaw = y[int(rnd(p.id, "yaw") * len(y))]
            used[p.piece] += 1
        best, kept = None, None
        for heat in (0.0, 0.6, 0.4, 0.25, 0.12, 0.05, 0.0, 0.0):
            for _ in range(12):
                changed = 0
                for p in sorted(move, key=lambda q: rnd(q.id, "order")):
                    opts = choice[id(p)]
                    used[p.piece] -= 1
                    now = cost(p, p.piece, p.yaw, len(own))
                    few = opts if len(opts) <= 24 else [opts[int(rng.random() * len(opts))] for _ in range(24)] + ([o for o in opts if o[0] == p.piece] if heat == 0 and now >= 1.0 else [])
                    cand = [(cost(p, o, y, len(own)) + heat * rng.random() * 3.0 + 1e-4 * rnd(p.id, o, y), o, y) for o, y in few if (o, y) != (p.piece, p.yaw)]
                    if cand:
                        c, o, y = min(cand)
                        if c < now - 1e-3 + (heat * rng.random() * 3.0 if heat else 0.0):
                            p.piece, p.yaw, changed = o, y, changed + 1
                    used[p.piece] += 1
                score = sum(1.0 + 2.0 * (1.0 - d / max(p.reach, q.reach)) for p in move for q, d in p.near if is_twin(p, q, d)) + wrong * sum(1 for p in move if p.wish and p.piece not in p.wish)
                if best is None or score < best - 1e-9:
                    best, kept = score, [(p.piece, p.yaw) for p in move]
                if not changed and heat == 0.0:
                    break
        for p, (o, y) in zip(move, kept):
            p.piece, p.yaw = o, y
        if free:
            for p in move:
                p.scale = round(SCALE[0] + (SCALE[1] - SCALE[0]) * rnd(p.id, "scale"), 3)
                if kind in ("weeds", "tall_weeds", "grass_patch"):
                    p.scale = keep_off_the_road(kinds, p)


def source_hash(kinds, ps):
    """What the file was made from: the plants of the layout and what kind_to_kit says about their kinds."""
    h = hashlib.sha1()
    for p in ps:
        h.update((p.id + json.dumps({k: p.lay.get(k) for k in LAYOUT_KEYS}, sort_keys=True) if p.lay else "%s %.3f %.3f %.1f" % (p.id, p.x, p.z, p.facing)).encode())
    used = sorted({p.kind for p in ps if not p.fixed})
    h.update(json.dumps({k: {q: kinds.kinds[k].get(q) for q in ("pieces", "turn", "symmetric", "sets", "by", "turn_by", "weights", "wish_cost")} for k in used}, sort_keys=True).encode())
    h.update(json.dumps(sorted(p for k in used for p in kinds.pieces(k) if (kinds.kit.get(p) or {}).get("symmetric"))).encode())
    return h.hexdigest()[:16]


def text(kinds, ps):
    own = [p for p in ps if not p.fixed]
    changed = [p for p in own if p.piece != p.first or p.yaw or p.scale != 1.0]
    rows = ",\n".join('  "%s": ["%s", %g, %g]' % (p.id, p.piece, p.yaw, p.scale) for p in sorted(changed, key=lambda q: q.id))
    lists = ",\n".join('  "%s": %s' % (k, json.dumps(kinds.pieces(k))) for k in sorted({p.kind for p in own}))
    return ('{"_comment": "Made by Tools/world/plants/variants.py, not by hand. items: id of the layout -> piece, degrees added to its facing, factor on its height. '
            'kinds: the pieces it was made with.",\n "source": "%s",\n "kinds": {\n%s\n },\n "items": {\n%s\n }}\n') % (source_hash(kinds, ps), lists, rows)


def table(read=_read, exists=None):
    """{id: (piece, yaw, scale)} for bench_world.py and census.py; {} without a file."""
    path = PLACES + "/" + NAME
    if not (exists or (lambda p: os.path.exists(os.path.join(REPO, p))))(path):
        return {}
    return {k: tuple(v) for k, v in json.loads(read(path))["items"].items()}


def apply_file(kinds, ps):
    """What the scene builder makes of the file on disk (VariedPlants in IwWorldBuilder.Plants.cs)."""
    t, lost = table(), 0
    for p in ps:
        p.piece, p.yaw, p.scale = p.first, 0.0, 1.0
        if not p.fixed and p.id in t:
            if t[p.id][0] in kinds.pieces(p.kind):
                p.piece, p.yaw, p.scale = t[p.id]
            else:
                lost += 1
    return lost


def report(kinds, ps, old, new):
    """One line per kind; returns the number of plants with a twin although a turn or an unused piece would avoid it."""
    a, b = collections.Counter(p.kind for p, _ in old), collections.Counter(p.kind for p, _ in new)
    total, bad = collections.Counter(p.kind for p in ps), 0
    print("%-22s %6s %7s %7s  %6s  %s" % ("kind", "plants", "before", "now", "pieces", "turn"))
    for k in sorted(total, key=lambda q: -total[q]):
        n = len(kinds.pieces(k))
        note = ""
        if b[k] and not k.startswith("("):
            most = max(sum(1 for q, d in p.near if d < p.reach and set(q.options) & set(p.options)) for p, _ in new if p.kind == k)
            if kinds.turn(k) == "free":
                bad += b[k]
                note = "  AVOIDABLE"
            else:
                note = "  up to %d places of this kind within reach of one plant: more variants needed" % most
        print("%-22s %6d %7d %7d  %6s  %s%s" % (k, total[k], a[k], b[k], n or "", kinds.turn(k) if n else "", note))
    print("%-22s %6d %7d %7d" % ("all", len(ps), len(old), len(new)))
    return bad


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--list", metavar="KIND")
    a = ap.parse_args()
    kinds = Kinds()
    ps = plants(kinds)
    neighbours(ps)
    all_near = [p.near for p in ps]
    old = [(p, t) for p, t in twins(ps)]
    path = os.path.join(REPO, PLACES, NAME)
    if a.check or a.list:
        lost = apply_file(kinds, ps)
        now = twins(ps)
        if a.list:
            for p, t in now:
                if p.kind == a.list:
                    print("%s %s %.0f  %s" % (p.id, p.piece, (p.facing + p.yaw) % 360, ", ".join("%s %.1f m" % (q.id, math.hypot(p.x - q.x, p.z - q.z)) for q in t)))
            return 0
        bad = report(kinds, ps, old, now)
        want = source_hash(kinds, ps)
        have = json.loads(_read(PLACES + "/" + NAME)).get("source") if os.path.exists(path) else "no file"
        ok = want == have and not lost and not bad
        print("VARIANTS %s: %d plants with a twin (%d without the file)%s%s" % ("PASS" if ok else "FAIL", len(now), len(old), "" if want == have else "; the file is out of date: run variants.py",
                                                                               "; %d places name a piece that the kind does not have" % lost if lost else ""))
        return 0 if ok else 1
    solve(kinds, ps)
    for p, n in zip(ps, all_near):                                                  # solve looks at less than the count does
        p.near = n
    out = text(kinds, ps)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(out)
    bad = report(kinds, ps, old, twins(ps))
    print("written: %s, %d plants changed" % (os.path.relpath(path, REPO), sum(1 for p in ps if p.piece != p.first or p.yaw or p.scale != 1.0)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
