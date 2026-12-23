#!/usr/bin/env python3
"""cafe_layout.py - layout patch for よたか珈琲店 (Design/PhaseC/CAFE_DESIGN.md §2, §4; WORLD.md layout schema). Owner: café modeller.

Run AFTER Tools/world/layout/build_layout.py (which rewrites the layout and NAMES.md from scratch):
    /home/user/bpyvenv/bin/python Tools/world/cafe/cafe_layout.py            # patch + validator
    /home/user/bpyvenv/bin/python Tools/world/cafe/cafe_layout.py --check    # report only, write nothing

Deterministic and idempotent: a second run finds b_cafe_yotaka already in place and rewrites the same JSON.
What it does (each change is printed):
  1. b_pref2_dollshop (人形の松葉屋) -> b_cafe_yotaka, type "cafe", 12.0 x 14.0, same front line and facing 145, grown 1 m to the
     SW (junction) and 3 m to the back (CD§2). Kept at the same list index (stable order). Its service-drop wire follows.
  2. Fill items inside the new footprint or the 1.5 m SW side passage (x 12.0-13.5) or right in front of the entrance are removed
     or moved (props, vegetation, poles, lamps, walls).
  3. Café layout props where a street kit fits (Prop_BicycleRack + 2 Prop_Bicycle on the pavement edge, Prop_GatePost at the side
     passage), two potted olives (vegetation `potted`) by the door, two `ac_unit` emitters (side wall brackets, roof).
     The passage gate leaf, the block wall, the bin enclosure, the A-board and the stand sign are the café's own geometry
     (Cafe_Outside chunk / Cafe_* kit, Assets/Game/Content/cafe.json), not layout props (a layout prop kit must be Prop_*).
  4. NAMES.md: rewritten with the same table format as build_layout.write_names(), 人形の松葉屋 dropped when no longer used,
     よたか珈琲店 and 喫茶 よたか added as invented.
Then runs Tools/world/layout/validate_layout.py on the result.
"""
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, "Tools", "world", "layout"))
import cafe_common as C  # noqa: E402

LAYOUT = os.path.join(REPO, "Assets", "Iwatsuki", "Layout", "iwatsuki_layout.json")
NAMES = os.path.join(REPO, "Tools", "world", "layout", "NAMES.md")

OLD_ID, NEW_ID = "b_pref2_dollshop", "b_cafe_yotaka"
OLD_NAME = "人形の松葉屋"
NEW_NAMES = {
    "よたか珈琲店": "invented; café of the player's workplace (small Saitama chain, fiction), replaces 人形の松葉屋 (CD§1)",
    "喫茶 よたか": "invented; old kissaten name kept on the café's lit stand sign (CD§1)",
}
PASSAGE_X = (12.0, 13.5)          # CD§2: 1.5 m side passage on the SW side
YARD_BACK = 15.6                  # back yard wall line (local y)
ENTRANCE_KEEP = (9.6, 12.6, -3.0, 0.0)   # keep the door approach clear (local x0, x1, y0, y1)


def r2(v):
    return round(v, 2)


def cafe_building(old):
    cx, cz = C.to_world(C.WIDTH / 2, C.DEPTH / 2)
    return {
        "id": NEW_ID, "type": "cafe", "zone": "core", "center": [r2(cx), r2(cz)], "size": [C.WIDTH, C.DEPTH],
        "facing": C.FACING, "storeys": 2, "height": C.PARAPET + C.FFL, "roof": "flat", "roof_color": "grey",
        "wall": "plaster_white", "ground": "shop_glass",
        "front": {"wall": "none", "gate": "none", "parking_pad": False},
        "shop": {"name_ja": "よたか珈琲店", "sign": "band", "colors": ["charcoal", "white"], "old_name_ja": "喫茶 よたか"},
        "variant": 0,
        "notes": "Phase C café (Design/PhaseC/CAFE_DESIGN.md): 1979 kissaten taken over by a small chain in 2019; built by "
                 "Tools/world/cafe/cafe_build.py (Cafe_* chunks and kit), skipped by buildings.py (type cafe)",
        "label": "I", "frontage": old.get("frontage", "pref2"), "side": old.get("side", "L"), "yard_depth": old.get("yard_depth", 0.6),
        "built_by": "Tools/world/cafe/cafe_build.py", "replaces": OLD_ID,
    }


def in_zone(x, y):
    """Local point inside the footprint (+0.3 m) or the side passage / back yard."""
    if -0.3 <= x <= C.WIDTH + 0.3 and -0.3 <= y <= C.DEPTH + 0.3:
        return "footprint"
    if PASSAGE_X[0] <= x <= PASSAGE_X[1] + 0.2 and -0.6 <= y <= YARD_BACK + 0.2:
        return "side passage"
    if -0.6 <= x <= PASSAGE_X[1] + 0.2 and C.DEPTH <= y <= YARD_BACK + 0.2:
        return "back yard"
    x0, x1, y0, y1 = ENTRANCE_KEEP
    if x0 <= x <= x1 and y0 <= y <= y1:
        return "entrance approach"
    return None


def main():
    check = "--check" in sys.argv
    with open(LAYOUT, encoding="utf-8") as f:
        L = json.load(f)
    log = []
    # ---- 1. building
    idx = next((i for i, b in enumerate(L["buildings"]) if b["id"] in (OLD_ID, NEW_ID)), None)
    if idx is None:
        print("FAIL neither", OLD_ID, "nor", NEW_ID, "in the layout"); return 1
    old = L["buildings"][idx]
    if old["id"] == OLD_ID:
        log.append("building %s (%s, %s x %s at %s) -> %s 12.0 x 14.0" % (OLD_ID, old["shop"]["name_ja"], old["size"][0], old["size"][1],
                                                                       old["center"], NEW_ID))
    L["buildings"][idx] = cafe_building(old)
    for w in L["wires"]:
        if w.get("building") in (OLD_ID, NEW_ID):
            if w.get("building") == OLD_ID:
                log.append("wire %s: building -> %s (drop point %s stays on the café front, upper floor)" % (w["id"], NEW_ID, w["to"]))
            w["building"] = NEW_ID
    # ---- 2. clear the footprint, passage, yard and entrance
    def loc2(p):
        return C.to_local(p[0], p[2] if len(p) == 3 else p[1])
    keep_props = []
    for p in L["props"]:
        if p["id"].startswith("pr_cafe_"):
            continue                                           # ours, re-added below
        x, y = loc2(p["pos"])
        z = in_zone(x, y)
        if z is None:
            keep_props.append(p); continue
        if p["kit"] == "Prop_Planter":
            nx, ny = 1.0, -1.45                                 # NE end of the front, out of the door approach
            wx, wz = C.to_world(nx, ny)
            log.append("prop %s (%s) at local (%.2f, %.2f) in the %s: moved to local (%.2f, %.2f) = world (%.2f, %.2f)" %
                       (p["id"], p["kit"], x, y, z, nx, ny, wx, wz))
            p["pos"] = [r2(wx), p["pos"][1], r2(wz)]
            keep_props.append(p)
        else:
            log.append("prop %s (%s) at local (%.2f, %.2f) in the %s: removed" % (p["id"], p["kit"], x, y, z))
    L["props"] = keep_props
    for key in ("vegetation", "poles", "lamps"):
        keep = []
        for it in L[key]:
            if it["id"].startswith("v_cafe_"):
                continue
            x, y = loc2(it["pos"])
            z = in_zone(x, y)
            if z:
                log.append("%s %s at local (%.2f, %.2f) in the %s: removed" % (key, it["id"], x, y, z))
                if key == "poles" or key == "lamps":
                    log.append("  WARN a %s was removed: check wires / lamps that reference it" % key[:-1])
                continue
            keep.append(it)
        L[key] = keep
    keep = []
    for w in L["walls"]:
        hit = [in_zone(*C.to_local(*q)) for q in w["polyline"]]
        if any(hit):
            log.append("wall %s (%s) has points in the café zones: removed" % (w["id"], w["kind"])); continue
        keep.append(w)
    L["walls"] = keep
    # fill lots (layout v6, U2) whose area lies mostly in the café zones: removed (a 7 x 7 sample grid; > 30 % inside).
    # Their ground surfaces would sit under the café floor or in the passage / yard. Rebased onto v6 by the lead 2026-12-11.
    import numpy as _np
    from validate_layout import poly_overlap as _overlap
    _foot = _np.array([C.to_world(x, y) for x, y in ((0, 0), (C.WIDTH, 0), (C.WIDTH, C.DEPTH), (0, C.DEPTH))])
    keep = []
    for lot in L.get("lots", []):
        poly = lot.get("outline") or []
        if len(poly) < 3 or lot.get("id", "").startswith("lot_cafe"):
            keep.append(lot); continue
        xs = [p[0] for p in poly]; zs = [p[1] for p in poly]
        def inside(px, pz):
            c = False; j = len(poly) - 1
            for i in range(len(poly)):
                xi, zi = poly[i]; xj, zj = poly[j]
                if (zi > pz) != (zj > pz) and px < (xj - xi) * (pz - zi) / (zj - zi + 1e-12) + xi: c = not c
                j = i
            return c
        n = hit = foot = 0
        for a in range(7):
            for b in range(7):
                px = min(xs) + (max(xs) - min(xs)) * (a + 0.5) / 7; pz = min(zs) + (max(zs) - min(zs)) * (b + 0.5) / 7
                if not inside(px, pz): continue
                n += 1
                z = in_zone(*C.to_local(px, pz))
                if z: hit += 1
                if z == "footprint": foot += 1
        if lot.get("use") != "building" and ((n and (hit / n > 0.3 or foot)) or _overlap(_foot, _np.array(poly), shrink=0.02)):
            log.append("lot %s (%s) is %d %% in the café zones: removed" % (lot["id"], lot.get("use"), round(100 * hit / n))); continue
        keep.append(lot)
    L["lots"] = keep
    # ---- 3. café props (street kits), olives, emitters
    def prop(pid, kit, x, y, facing, variant=0, note=None):
        wx, wz = C.to_world(x, y)
        d = {"id": pid, "kit": kit, "pos": [r2(wx), 0.0, r2(wz)], "facing": round(facing % 360.0, 2), "variant": variant, "label": "I",
             "site": "cafe"}
        if note:
            d["note"] = note
        L["props"].append(d)
    # bicycle rack on the pavement edge in front of the banquette window, kerb at local y -4.95; bikes nose-in from the shop side
    prop("pr_cafe_bikerack", "Prop_BicycleRack", 5.0, -4.30, C.F_STREET, note="café bicycle rack (CD§4), generic stands")
    prop("pr_cafe_bike_1", "Prop_Bicycle", 4.10, -3.35, C.F_STREET, variant=1, note="parked bicycle (CD§8 outside)")
    prop("pr_cafe_bike_2", "Prop_Bicycle", 5.75, -3.35, C.F_STREET, variant=4, note="parked bicycle (CD§8 outside)")
    prop("pr_cafe_gatepost", "Prop_GatePost", 13.42, 0.25, C.F_STREET, note="side passage gate post; the gate leaf is the café kit Cafe_SideGate (cafe.json)")
    for i, (x, y) in enumerate([C.OLIVE_1, C.OLIVE_2]):          # review C1-B D1: olive 2 moved NE (was 12.35), passage mouth >= 0.9 m
        wx, wz = C.to_world(x, y)
        L["vegetation"].append({"id": "v_cafe_olive_%d" % (i + 1), "kind": "potted", "pos": [r2(wx), r2(wz)], "height": 1.35, "radius": 0.35,
                                "facing": C.F_STREET, "variant": 2 + i, "label": "I", "note": "potted olive by the café door (CD§4)"})
    L["emitters"] = [e for e in L["emitters"] if not e["id"].startswith("em_cafe_")]
    for eid, (x, y, z) in (("em_cafe_ac_side", (12.25, 9.0, 2.6)), ("em_cafe_ac_roof", (8.0, 12.5, C.ROOF + 0.6)), ("em_cafe_ac_front", (6.55, -0.24, 4.5))):
        L["emitters"].append({"id": eid, "kind": "ac_unit", "pos": C.world3(x, y, z), "label": "I", "note": "café AC outdoor units (CD§4)"})
    # ---- 4. names
    used = json.dumps(L, ensure_ascii=False)
    rows = {}
    if os.path.exists(NAMES):
        for line in open(NAMES, encoding="utf-8"):
            m = re.match(r"^\| (.+?) \| (.+) \|$", line.rstrip("\n"))
            if m and m.group(1) != "Name" and not m.group(1).startswith("---"):
                rows[m.group(1)] = m.group(2)
    if OLD_NAME in rows and OLD_NAME not in used:
        log.append("NAMES.md: %s dropped (no longer in the layout)" % OLD_NAME)
        del rows[OLD_NAME]
    for n, note in NEW_NAMES.items():
        if rows.get(n) != note:
            log.append("NAMES.md: %s added" % n)
        rows[n] = note
    header = ["# Invented names in the Iwatsuki layout (W§5a)", "",
              "Written by `build_layout.py`; do not edit by hand. Every private shop, apartment, parking operator and "
              "chain name in `iwatsuki_layout.json` is **invented** for this game. None is meant to be a real business. "
              "They were checked only against the denylist in `validate_layout.py` and the author's knowledge, not "
              "against a business register: the human or lead should glance over them before release (a common "
              "surname shop could exist somewhere by chance). Real public names used on purpose (WORLD.md list): "
              "岩槻, 岩槻駅, 国道122号, 県道2号, 本町, さいたま市岩槻区本町 + 丁目, 時の鐘, 愛宕神社, 岩槻人形博物館.", "",
              "| Name | Note |", "|---|---|"]
    names_txt = "\n".join(header + ["| %s | %s |" % (n, rows[n]) for n in sorted(rows)]) + "\n"
    L["meta"].setdefault("notes", [])
    note = "Café patch: Tools/world/cafe/cafe_layout.py replaced b_pref2_dollshop by b_cafe_yotaka (Design/PhaseC/CAFE_DESIGN.md)."
    if note not in L["meta"]["notes"]:
        L["meta"]["notes"].append(note)
    for line in log:
        print("[cafe_layout]", line)
    if check:
        print("[cafe_layout] --check: nothing written"); return 0
    with open(LAYOUT, "w", encoding="utf-8") as f:
        json.dump(L, f, ensure_ascii=False, indent=1)
    with open(NAMES, "w", encoding="utf-8") as f:
        f.write(names_txt)
    print("[cafe_layout] wrote", os.path.relpath(LAYOUT, REPO), "and", os.path.relpath(NAMES, REPO))
    import validate_layout
    ok = validate_layout.validate(L)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
