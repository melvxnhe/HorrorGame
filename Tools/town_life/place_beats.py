"""place_beats.py - writes Assets/Iwatsuki/Audio/Beats/beats.json (Living Iwatsuki M2, BUILD_PROMPT 6.1): where each place beat sits.
Picks real layout buildings next to the two walk routes (deterministic: nearest to fixed route stations, spaced >= 40 m apart),
puts the emitter just inside a front window (ground floor 1.4 m, upstairs 4.3 m) and the zone on the street in front of it.
Story-neutral and flagged placeholder (no story content). Re-run after a layout change. Run: python3 Tools/town_life/place_beats.py
"""
import json, math, os
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.normpath(os.path.join(HERE, "..", ".."))
L = json.load(open(os.path.join(REPO, "Assets/Iwatsuki/Layout/iwatsuki_layout.json")))
OUT = os.path.join(REPO, "Assets/Iwatsuki/Audio/Beats/beats.json")

route = [tuple(p) for p in L["walk_route"]] + [tuple(p) for p in L["walk_route_2"]]
def dist_route(p):
    best = 1e9
    for a, b in zip(route, route[1:]):
        ax, az = a[0], a[-1]; bx, bz = b[0], b[-1]
        dx, dz = bx - ax, bz - az; l2 = dx * dx + dz * dz or 1e-9
        t = max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - az) * dz) / l2))
        best = min(best, math.hypot(p[0] - ax - t * dx, p[1] - az - t * dz))
    return best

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
        if any(math.hypot(s[0] - u[0], s[1] - u[1]) < min_gap for u in used): continue
        cands.append((dr, b["id"], b))
    cands.sort(key=lambda c: (round(c[0], 1), c[1]))
    if len(cands) <= skip: raise SystemExit("no building for %s" % types)
    b = cands[skip][2]; used.append(street(b)); return b

def beat(id_, cat, b, clips, window_hm, scenes, chance, cooldown, loop=False, minS=0, maxS=0, upstairs=False, radius=16.0, db=0.0, visual="", note=""):
    return {"id": id_, "category": cat, "placeholder": True, "building": b["id"], "facing": b.get("facing", 0.0), "emitter": window(b, upstairs),
            "zone": {"x": street(b)[0], "z": street(b)[1], "radius": radius},
            "window": window_hm, "scenes": scenes, "chance": chance, "cooldownSeconds": cooldown,
            "variations": [{"clip": c, "db": db} for c in clips], "loop": loop, "minSeconds": minS, "maxSeconds": maxS,
            "flag": "", "visual": visual, "note": note}

ALL = ["evening", "night", "day"]; EN = ["evening", "night"]
beats = []
beats.append(beat("neighbours_wall", "voices", pick({"A", "B"}), ["Beat_Neighbours_Wall"], ["18:00", "23:30"], EN, 0.8, 600, True, 18, 30, note="voices through a wall, unintelligible"))
beats.append(beat("family_window", "voices", pick({"A", "B"}), ["Beat_Family_Window"], ["18:30", "20:45"], EN, 0.8, 600, True, 18, 30, note="a family at dinner behind an open window"))
beats.append(beat("kitchen_window", "kitchen", pick({"A", "B"}), ["Beat_Kitchen_Window"], ["18:45", "21:30"], EN, 0.7, 600, True, 15, 30, db=-3.0, note="washing up after dinner"))
beats.append(beat("tv_talk", "tv", pick({"A", "B", "E"}), ["Beat_TV_Talk"], ["18:00", "01:00"], EN, 0.9, 480, True, 20, 40, upstairs=True, visual="tv_flicker", db=-1.0, note="TV talk show, no real programme"))
beats.append(beat("tv_brass", "tv", pick({"A", "B", "E"}), ["Beat_TV_Brass"], ["18:00", "22:30"], EN, 0.7, 480, True, 20, 40, visual="tv_flicker", db=-2.0, note="brass band on TV, no real programme"))
beats.append(beat("dog_gate", "dog", pick({"A"}), ["Beat_Dog_Gate"], ["07:00", "22:30"], ALL, 0.6, 300, radius=12.0, db=-3.0, note="dog behind a gate barks at the passer-by"))
beats.append(beat("furin_eave", "chime", pick({"A", "B"}), ["Beat_Furin"], ["00:00", "24:00"], ALL, 0.9, 90, radius=12.0, db=-8.0, note="風鈴 under an eave"))
beats.append(beat("shutter_down", "oneshot", pick({"C"}), ["Beat_Shutter_Down"], ["19:00", "21:30"], EN, 0.6, 900, radius=18.0, db=-3.0, note="a garage / shop shutter rolled down for the night"))
beats.append(beat("scooter_start", "vehicle", pick({"C", "A"}), ["Beat_Scooter_Start"], ["17:00", "23:00"], ALL, 0.5, 600, radius=18.0, db=-3.0, note="scooter started in a driveway"))
bb = pick({"A", "B"})
beats.append(beat("bike_bell", "bike", bb, ["Beat_BikeBell_1", "Beat_BikeBell_2", "Beat_BikeBell_3"], ["06:00", "22:30"], ALL, 0.5, 240, radius=14.0, db=-5.0, note="a passing cyclist rings (emitter at the street, not a window)"))
beats[-1]["emitter"] = [street(bb, 1.5)[0], 1.1, street(bb, 1.5)[1]]

doc = {"version": 1, "placeholder": True,
       "note": "Living Iwatsuki M2 place beats. Generated by Tools/town_life/place_beats.py from the layout; story-neutral (no story content). Levels in dB are AudioSource gains on the -17 (loops) / -14 (one-shots) LUFS-I clips; estimates (loop at 8 m about R_E + 2 LU), listening check open (HUMAN_TODO).",
       "global": {"minGapSeconds": 20, "maxGapSeconds": 40, "checkHz": 5, "voices": 3, "minDistance": 2.0, "maxDistance": 30.0},
       "beats": beats}
json.dump(doc, open(OUT, "w"), indent=1, ensure_ascii=False)
for b in beats: print("%-16s %-8s %-22s emitter %s zone %s" % (b["id"], b["category"], b["building"], b["emitter"], (b["zone"]["x"], b["zone"]["z"])))
