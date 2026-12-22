"""place_beats.py - writes Assets/Iwatsuki/Audio/Beats/beats.json (Living Iwatsuki M2, BUILD_PROMPT 6.1): where each place beat sits.
Picks real layout buildings next to the two walk routes (deterministic: nearest first, spaced >= 30 m apart), puts the emitter just inside
a front window (ground floor 1.4 m, upstairs 4.3 m) and the zone on the street in front of it. Only places a walker can hear count: the
emitter at most EMITTER_MAX m from the walk graph of the phone map, the zone on it (FR-56; the two routes were joined into one line
through the blocks before, and the shop shutter stood 40 m from the nearest street).
Story-neutral and flagged placeholder (no story content). Re-run after a layout or walk graph change (after Tools/game/map/build_map.py).
Run: python3 Tools/town_life/place_beats.py
"""
import json, math, os
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.normpath(os.path.join(HERE, "..", ".."))
L = json.load(open(os.path.join(REPO, "Assets/Iwatsuki/Layout/iwatsuki_layout.json")))
OUT = os.path.join(REPO, "Assets/Iwatsuki/Audio/Beats/beats.json")

W = json.load(open(os.path.join(REPO, "Assets/Game/Content/walkgraph.json")))
EMITTER_MAX = 12.0

def seg_dist(p, a, b):
    dx, dz = b[0] - a[0], b[1] - a[1]; l2 = dx * dx + dz * dz or 1e-9
    t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dz) / l2))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dz)

routes = [[(p[0], p[-1]) for p in L[k]] for k in ("walk_route", "walk_route_2")]
ROUTE = [ab for r in routes for ab in zip(r, r[1:])]                       # each route on its own: nothing between them
NODE = [(n["x"], n["z"]) for n in W["nodes"]]
WALK = [(NODE[e["a"]], NODE[e["b"]]) for e in W["edges"]]
def dist_route(p): return min(seg_dist(p, a, b) for a, b in ROUTE)
def dist_walk(p): return min(seg_dist(p, a, b) for a, b in WALK)

def front(b):
    f = math.radians(b.get("facing", 0.0)); return math.sin(f), math.cos(f)

def window(b, upstairs):
    fx, fz = front(b); depth = b["size"][1] if len(b["size"]) > 1 else 8.0
    c = b["center"]; d = depth / 2 - 0.4
    return [round(c[0] + fx * d, 2), 4.3 if upstairs and b.get("storeys", 1) > 1 else 1.4, round(c[1] + fz * d, 2)]

def street(b, out=5.0):
    fx, fz = front(b); depth = b["size"][1] if len(b["size"]) > 1 else 8.0
    c = b["center"]; d = depth / 2 + out
    return [round(c[0] + fx * d, 2), round(c[1] + fz * d, 2)]

used = []
def pick(types, near_route=18.0, min_gap=30.0, skip=0):
    cands = []
    for b in L["buildings"]:
        if b["type"] not in types: continue
        s = street(b); dr = dist_route(s)
        if dr > near_route: continue
        w = window(b, False)
        if dist_walk((w[0], w[2])) > EMITTER_MAX or dist_walk(s) > EMITTER_MAX: continue
        if any(math.hypot(s[0] - u[0], s[1] - u[1]) < min_gap for u in used): continue
        cands.append((dr, b["id"], b))
    cands.sort(key=lambda c: (round(c[0], 1), c[1]))
    if len(cands) <= skip: raise SystemExit("no building for %s" % types)
    b = cands[skip][2]; used.append(street(b)); return b

# Where the light of a TV is seen (centre x, y, z, width, height in metres; the sound stays at the emitter): measured in the building models. The old
# quads hung free in the air, one before the glass of the café, one over the gallery of the flats (FIX4).
SCREENS = {"tv_talk": [-21.635, 4.61, -2.185, 0.95, 0.85],      # kitchen window behind its bars on the first gallery of b_west_brown4
           "tv_brass": [-27.892, 1.996, 36.464, 0.80, 0.44]}       # the TV set on the back wall of 喫茶ひぐらし (shop_rooms.cafe)

def beat(id_, cat, b, clips, window_hm, scenes, chance, cooldown, loop=False, minS=0, maxS=0, upstairs=False, radius=16.0, db=0.0, visual="", note=""):
    return {"id": id_, "category": cat, "placeholder": True, "building": b["id"], "facing": b.get("facing", 0.0), "emitter": window(b, upstairs),
            "zone": {"x": street(b)[0], "z": street(b)[1], "radius": radius},
            "window": window_hm, "scenes": scenes, "chance": chance, "cooldownSeconds": cooldown,
            "variations": [{"clip": c, "db": db} for c in clips], "loop": loop, "minSeconds": minS, "maxSeconds": maxS,
            "flag": "", "visual": visual, "screen": SCREENS.get(id_, []), "note": note}

ALL = ["evening", "night", "day"]; EN = ["evening", "night"]
beats = []
beats.append(beat("family_window", "voices", pick({"A", "B"}), ["Beat_Family_Window"], ["18:30", "20:45"], EN, 0.8, 600, True, 18, 30, note="a family at dinner behind an open window"))
beats.append(beat("tv_talk", "tv", pick({"A", "B", "E"}), ["Beat_TV_Talk"], ["18:00", "01:00"], EN, 0.9, 480, True, 20, 40, upstairs=True, visual="tv_flicker", db=-1.0, note="TV talk show, no real programme"))
beats.append(beat("tv_brass", "tv", pick({"A", "B", "E"}), ["Beat_TV_Brass"], ["18:00", "22:30"], EN, 0.7, 480, True, 20, 40, visual="tv_flicker", db=-2.0, note="brass band on TV, no real programme"))
beats.append(beat("dog_gate", "dog", pick({"A"}), ["Beat_Dog_Gate"], ["07:00", "22:30"], ALL, 0.6, 300, radius=12.0, db=-3.0, note="dog behind a gate barks at the passer-by"))
beats.append(beat("furin_eave", "chime", pick({"A", "B"}), ["Beat_Furin"], ["00:00", "24:00"], ALL, 0.9, 90, radius=12.0, db=-8.0, note="風鈴 under an eave"))
beats.append(beat("scooter_start", "vehicle", pick({"C", "A"}), ["Beat_Scooter_Start"], ["17:00", "23:00"], ALL, 0.5, 600, radius=18.0, db=-3.0, note="scooter started in a driveway"))
bb = pick({"A", "B"})
beats.append(beat("bike_bell", "bike", bb, ["Beat_BikeBell_1", "Beat_BikeBell_2", "Beat_BikeBell_3"], ["06:00", "22:30"], ALL, 0.5, 240, radius=14.0, db=-5.0, note="a passing cyclist rings (emitter at the street, not a window)"))
beats[-1]["emitter"] = [street(bb, 1.5)[0], 1.1, street(bb, 1.5)[1]]
# picked last: these three stood where nobody walks before FR-56, the others keep their houses
beats.append(beat("neighbours_wall", "voices", pick({"A", "B"}), ["Beat_Neighbours_Wall"], ["18:00", "23:30"], EN, 0.8, 600, True, 18, 30, note="voices through a wall, unintelligible"))
beats.append(beat("kitchen_window", "kitchen", pick({"A", "B"}), ["Beat_Kitchen_Window"], ["18:45", "21:30"], EN, 0.7, 600, True, 15, 30, db=-3.0, note="washing up after dinner"))
beats.append(beat("shutter_down", "oneshot", pick({"C"}), ["Beat_Shutter_Down"], ["19:00", "21:30"], EN, 0.6, 900, radius=18.0, db=-3.0, note="a garage / shop shutter rolled down for the night"))

doc = {"version": 1, "placeholder": True,
       "note": "Living Iwatsuki M2 place beats. Generated by Tools/town_life/place_beats.py from the layout; story-neutral (no story content). Levels in dB are AudioSource gains on the -17 (loops) / -14 (one-shots) LUFS-I clips; estimates (loop at 8 m about R_E + 2 LU), listening check open (HUMAN_TODO).",
       "global": {"minGapSeconds": 20, "maxGapSeconds": 40, "checkHz": 5, "voices": 3, "minDistance": 2.0, "maxDistance": 30.0},
       "beats": beats}
json.dump(doc, open(OUT, "w"), indent=1, ensure_ascii=False)
for b in beats: print("%-16s %-8s %-22s emitter %s zone %s" % (b["id"], b["category"], b["building"], b["emitter"], (b["zone"]["x"], b["zone"]["z"])))
