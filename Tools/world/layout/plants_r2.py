#!/usr/bin/env python3
"""plants_r2.py - garden trees beside street lamps (graphics round 2, package P6, DECISIONS FR-343): leaves that a lamp shines through are the only green
one sees at night. Kind garden_tree: variant 0 a round evergreen, 1 a crape myrtle in bloom (Tools/world/blender/nature_kit.py).

build_layout.py calls run() at the end. The committed layout has entries that later steps wrote (the cafe), so a change of these trees alone goes in with
    python3 Tools/world/layout/plants_r2.py          # replaces the entries v_g2_* of the committed layout, touches nothing else
The places were looked for beside every lamp (Tools/world/textures/town_ground_mask.png): soft ground of a yard, 2 m or more from the house wall, 1 m from the
road, 0.4 m from any wall, clear of parked cars, props and poles, 2-5 m from the lamp, 7 m or less from a walk route.
FR-559 (critics C4D-1, C4G-8): a crown is wider than a trunk. No post, sign, signal or mirror inside the crown radius + 0.3 m: crowns() finds them,
validate_layout.py calls it. The fifth tree, at the corner of the first crossing (lamp_p1_south_L00), is gone: it stood in the pedestrian signal, on the
open corner and not in a yard, and hid the lit crossing and three lit windows.
"""
import json
import math
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
OUT_JSON = os.path.join(REPO, "Assets", "Iwatsuki", "Layout", "iwatsuki_layout.json")
PREFIX = "v_g2_"
# name: position, height, crown radius, facing, variant
TREES = (("lane_mound", (31.06, 66.44), 4.6, 1.75, 40.0, 0),            # lamp_lane_mound_R02
         ("lane_mound_far", (55.94, 88.31), 4.3, 1.8, 205.0, 1),        # lamp_sec_lane_mound_R03
         ("p6_cross", (49.06, 128.56), 4.4, 1.7, 110.0, 0),             # lamp_sec_p6_cross_L01
         ("pref2", (277.44, -20.06), 4.4, 1.85, 75.0, 1))               # lamp_pref2_lantern_R02

LOW_CROWNS = ("garden_tree", "street_tree", "crape_myrtle")             # the leaves start at 1.3 to 2.2 m, where signs and signal heads are
POSTS = ("Signal", "Mirror", "Sign", "Pole", "Post", "Board")           # kits (laundry poles aside) with something to see on a post


def crowns(layout, gap=0.3):
    """[(tree, thing, distance, distance it needs)] for everything on a post that stands in the crown of a street or yard tree."""
    things = [(p["id"], p["pos"][0], p["pos"][2]) for p in layout["props"] if any(k in p["kit"] for k in POSTS) and "Laundry" not in p["kit"]]
    things += [(p["id"], p["pos"][0], p["pos"][1]) for p in layout["poles"]]
    out = []
    for v in layout["vegetation"]:
        if v["kind"] in LOW_CROWNS:
            for i, x, z in things:
                d = math.hypot(v["pos"][0] - x, v["pos"][1] - z)
                if d < v["radius"] + gap:
                    out.append((v["id"], i, d, v["radius"] + gap))
    return out


def run(veg):
    """Puts the entries at the end of `veg` (old ones of this file go)."""
    veg[:] = [v for v in veg if not v["id"].startswith(PREFIX)] + [
        {"id": PREFIX + n, "kind": "garden_tree", "pos": list(p), "height": h, "radius": r, "facing": f, "variant": k, "label": "I",
         "species": "crape_myrtle" if k else "evergreen", "note": "yard tree in the light of a street lamp (FR-343)"} for n, p, h, r, f, k in TREES]
    print("P6 trees: %d garden trees beside lamps" % len(TREES))


def main():
    with open(OUT_JSON, encoding="utf-8") as f:
        layout = json.load(f)
    run(layout["vegetation"])
    bad = crowns(layout)
    for t, i, d, need in bad:
        print("  ERROR %s stands in the crown of %s (%.2f m from the trunk, needs %.2f)" % (i, t, d, need))
    if bad:
        return 1
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(layout, f, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
