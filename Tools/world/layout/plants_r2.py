#!/usr/bin/env python3
"""plants_r2.py - garden trees beside street lamps (graphics round 2, package P6, DECISIONS FR-343): leaves that a lamp shines through are the only green
one sees at night. Kind garden_tree: variant 0 a round evergreen, 1 a crape myrtle in bloom (Tools/world/blender/nature_kit.py).

build_layout.py calls run() at the end. The committed layout has entries that later steps wrote (the cafe), so a change of these trees alone goes in with
    python3 Tools/world/layout/plants_r2.py          # replaces the entries v_g2_* of the committed layout, touches nothing else
The places were looked for beside every lamp (Tools/world/textures/town_ground_mask.png): soft ground of a yard, 2 m or more from the house wall, 1 m from the
road, 0.4 m from any wall, clear of parked cars, props and poles, 2-5 m from the lamp, 7 m or less from a walk route.
"""
import json
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
OUT_JSON = os.path.join(REPO, "Assets", "Iwatsuki", "Layout", "iwatsuki_layout.json")
PREFIX = "v_g2_"
# name: position, height, crown radius, facing, variant
TREES = (("lane_mound", (31.06, 66.44), 4.6, 1.75, 40.0, 0),            # lamp_lane_mound_R02
         ("lane_mound_far", (55.44, 88.31), 4.3, 1.8, 205.0, 1),        # lamp_sec_lane_mound_R03
         ("p6_cross", (48.31, 127.81), 4.4, 1.7, 110.0, 0),             # lamp_sec_p6_cross_L01
         ("p1_south", (-32.94, 1.44), 4.4, 1.7, 300.0, 0),              # lamp_p1_south_L00
         ("pref2", (277.44, -20.06), 4.4, 1.85, 75.0, 1))               # lamp_pref2_lantern_R02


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
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(layout, f, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
