#!/usr/bin/env python3
"""validate_layout.py - checks Assets/Iwatsuki/Layout/iwatsuki_layout.json (owner: layout). Fails loudly.

Run:  /home/user/bpyvenv/bin/python Tools/world/layout/validate_layout.py [layout.json]
Checks: duplicate ids, references to missing ids, overlapping building footprints, buildings on lots / the mound /
road surfaces (polyline buffered by width/2 + pavement of that side), > 4 overlapping Mixed lamp ranges (§10.3 step 6),
spawns and walk route inside buildings, the spawn `start` on a pavement and off every carriageway (FR 07-1), the stop lines of the signal
junctions on the half of the arriving traffic (FR 07-6), one shop name on two doors within 100 m (FR 14-10), posts, signs, signals and mirrors in the crown of a tree (FR-559), forbidden real names (W§5a).
Prints counts per type and the W§4 shares.
Exit code 1 on any error.
"""
import json
import os
import sys
from collections import Counter

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import plants_r2  # noqa: E402
from geom import point_in_poly, poly_overlap, rect_poly, sample_perimeter, signed_dist_to_polyline, points_in_poly  # noqa

REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
DEFAULT = os.path.join(REPO, "Assets", "Iwatsuki", "Layout", "iwatsuki_layout.json")

# Real business / maker / operator names that must never appear (W§5a). Lower-case compare for Latin.
DENY = ["ヨロ研", "yoroken", "にぎわい交流館", "nigiwai", "東武", "tōbu", "tobu", "セブン", "seven", "7-eleven",
        "ローソン", "lawson", "ファミリーマート", "ファミマ", "familymart", "ミニストップ", "ministop", "デイリーヤマザキ",
        "toyota", "トヨタ", "honda", "ホンダ", "nissan", "日産", "suzuki", "スズキ", "daihatsu", "ダイハツ", "mazda",
        "マツダ", "subaru", "スバル", "yamaha", "ヤマハ", "kawasaki", "カワサキ", "久月", "東玉", "タイムズ", "times24",
        "三井のリパーク", "リパーク", "マツモトキヨシ", "ウエルシア", "表札"]

LISTS = ["roads", "junctions", "lots", "buildings", "walls", "poles", "wires", "lamps", "props", "vegetation",
         "emitters", "spawns", "boundaries"]

SHARE_TARGET = {"A": 40, "B": 15, "C": 15, "D": 3, "E": 10, "F": 10, "I": 10}


def _seg_x(a, b, c, d):
    """True when segments a-b and c-d properly intersect (2D)."""
    def cr(o, p, q):
        return (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0])
    d1, d2, d3, d4 = cr(c, d, a), cr(c, d, b), cr(a, b, c), cr(a, b, d)
    return (d1 > 0) != (d2 > 0) and (d3 > 0) != (d4 > 0) and d1 * d2 < 0 and d3 * d4 < 0


def validate(L, gaps=None, verbose=True):
    errors = []
    warns = []

    def err(msg):
        errors.append(msg)

    # ---- ids --------------------------------------------------------------------------------------------------
    ids = Counter()
    for k in LISTS:
        for it in L.get(k, []):
            if "id" not in it:
                err("%s item without id: %s" % (k, str(it)[:80]))
                continue
            ids[it["id"]] += 1
    for f in L["railway"].get("fence", []):
        ids[f["id"]] += 1
    if L["railway"].get("crossing"):
        ids[L["railway"]["crossing"]["id"]] += 1
    ids[L["mound"]["id"]] += 1
    for k, v in ids.items():
        if v > 1:
            err("duplicate id %s (x%d)" % (k, v))
    roads = {r["id"]: r for r in L["roads"]}
    poles = {p["id"]: p for p in L["poles"]}
    lamps = {p["id"]: p for p in L["lamps"]}
    bld = {b["id"]: b for b in L["buildings"]}
    # ---- references -------------------------------------------------------------------------------------------
    for j in L["junctions"]:
        for r in j["roads"]:
            if r not in roads:
                err("junction %s -> missing road %s" % (j["id"], r))
    cr = L["railway"].get("crossing")
    if cr and cr["road"] not in roads:
        err("crossing -> missing road %s" % cr["road"])
    for p in L["poles"]:
        if p["lamp"] is not None and p["lamp"] not in lamps:
            err("pole %s -> missing lamp %s" % (p["id"], p["lamp"]))
    for l in L["lamps"]:
        if l["pole"] is not None and l["pole"] not in poles:
            err("lamp %s -> missing pole %s" % (l["id"], l["pole"]))
    for w in L["wires"]:
        if w["from"] not in poles:
            err("wire %s from missing pole %s" % (w["id"], w["from"]))
        if isinstance(w["to"], str) and w["to"] not in poles:
            err("wire %s to missing pole %s" % (w["id"], w["to"]))
        if w.get("building") and w["building"] not in bld:
            err("wire %s -> missing building %s" % (w["id"], w["building"]))
    for b in L["buildings"]:
        if b.get("frontage") and b["frontage"] not in roads:
            err("building %s -> missing road %s" % (b["id"], b["frontage"]))
    for p in L["props"]:
        if not p["kit"].startswith("Prop_"):
            err("prop %s kit %s does not start with Prop_" % (p["id"], p["kit"]))
    for s in ("origin", "west", "mound", "plaza", "start"):
        if s not in ids:
            err("spawn %s missing" % s)
    for k in ["P%d" % i for i in range(14)]:
        if k not in L["points"]:
            err("point %s missing" % k)
    # ---- geometry: buildings ---------------------------------------------------------------------------------
    polys = {b["id"]: rect_poly(b["center"], b["size"], b["facing"]) for b in L["buildings"]}
    keys = list(polys)
    cell = 25.0
    grid = {}
    for k in keys:
        p = polys[k]
        for gx in range(int(np.floor(p[:, 0].min() / cell)), int(np.floor(p[:, 0].max() / cell)) + 1):
            for gz in range(int(np.floor(p[:, 1].min() / cell)), int(np.floor(p[:, 1].max() / cell)) + 1):
                grid.setdefault((gx, gz), []).append(k)
    seen = set()
    for lst in grid.values():
        for i in range(len(lst)):
            for j in range(i + 1, len(lst)):
                a, b = lst[i], lst[j]
                if (a, b) in seen:
                    continue
                seen.add((a, b))
                if poly_overlap(polys[a], polys[b], shrink=0.02):
                    err("building overlap %s / %s" % (a, b))
    exempt_lot = {("canopy", "plaza"), ("I_station", "railway_land")}
    for lot in L["lots"]:
        if lot["use"] == "building":
            continue
        q = np.array(lot["outline"])
        for k in keys:
            b = bld[k]
            if (b["type"], lot["use"]) in exempt_lot:
                continue
            if poly_overlap(polys[k], q, shrink=0.02):
                err("building %s on lot %s (%s)" % (k, lot["id"], lot["use"]))
    mo = np.array(L["mound"]["outline"])
    for k in keys:
        if poly_overlap(polys[k], mo, shrink=0.02):
            err("building %s on the mound" % k)
    # roads
    for k in keys:
        b = bld[k]
        if b["type"] in ("I_station",):
            continue
        pts = sample_perimeter(polys[k], 0.5)
        for r in L["roads"]:
            line = np.array(r["polyline"], float)
            hw = r["width"] / 2
            cl = hw + (r["sidewalk_left"]["width"] if r["sidewalk_left"] else 0)
            crr = hw + (r["sidewalk_right"]["width"] if r["sidewalk_right"] else 0)
            if (pts[:, 0].max() < line[:, 0].min() - 15 or pts[:, 0].min() > line[:, 0].max() + 15 or
                    pts[:, 1].max() < line[:, 1].min() - 15 or pts[:, 1].min() > line[:, 1].max() + 15):
                continue
            d, side = signed_dist_to_polyline(pts, line)
            need = np.where(side > 0, cl, crr)
            if (d < need - 0.01).any() or points_in_poly(line, polys[k]).any():
                err("building %s intersects road %s (min clearance %.2f m short)" % (k, r["id"],
                                                                                    float((need - d).max())))
    # ---- spawns / walk route -------------------------------------------------------------------------------
    for s in L["spawns"]:
        p = (s["pos"][0], s["pos"][2])
        for k in keys:
            if point_in_poly(p, polys[k]):
                err("spawn %s inside building %s" % (s["id"], k))
        if point_in_poly(p, mo):
            err("spawn %s on the mound" % s["id"])
    for s in (s for s in L["spawns"] if s["id"] == "start"):       # the player stands here at the start of a new game
        on = []
        for r in L["roads"]:
            d, side = signed_dist_to_polyline(np.array([[s["pos"][0], s["pos"][2]]], float), np.array(r["polyline"], float))
            walk = r["sidewalk_left"] if side[0] > 0 else r["sidewalk_right"]
            if d[0] < r["width"] / 2:
                err("spawn start on the carriageway of %s (%.2f m from its centre line)" % (r["id"], d[0]))
            elif walk and d[0] < r["width"] / 2 + walk["width"]:
                on.append((r["id"], walk["kerb_height"]))
        if not on:
            err("spawn start is not on a pavement")
        elif abs(s["pos"][1] - on[0][1]) > 0.02:
            err("spawn start at y %.2f, the pavement is at %.2f" % (s["pos"][1], on[0][1]))
    # ---- stop lines: left-hand traffic, so the driver who comes in has the line on the left of the centre line ----
    for j in L["junctions"]:
        if not j["signal"]:
            continue
        c, n = np.array(j["pos"], float), 0
        for rid in j["roads"]:
            for mk in roads[rid].get("markings", []):
                v = np.array(mk["at"], float) - c
                if mk["kind"] != "stop_line" or np.linalg.norm(v) > 25.0:
                    continue
                f = np.radians(mk["facing"])                       # the driver's direction of travel, towards the junction
                off = v[0] * np.cos(f) - v[1] * np.sin(f)          # > 0 = on his right-hand side
                n += 1
                if v @ np.array([np.sin(f), np.cos(f)]) > 0 or off > -0.5:
                    err("stop line of %s at %s lies on the half of the leaving traffic (%+.2f m from the centre line)" % (rid, j["id"], off))
        if n < 3:
            err("junction %s has only %d stop lines" % (j["id"], n))
    for rk in ("walk_route", "walk_route_2"):
        for i, p in enumerate(L.get(rk, [])):
            for k in keys:
                if point_in_poly(p, polys[k]):
                    err("%s point %d inside building %s" % (rk, i, k))
            if point_in_poly(p, mo):
                err("%s point %d on the mound" % (rk, i))
        # every route segment stays clear of boundary lines (the walker could not follow it)
        rt = L.get(rk, [])
        for i in range(len(rt) - 1):
            for bd in L["boundaries"]:
                pl = bd["polyline"]
                for j in range(len(pl) - 1):
                    if _seg_x(rt[i], rt[i + 1], pl[j], pl[j + 1]):
                        err("%s segment %d crosses boundary %s" % (rk, i, bd["id"]))
    # ---- props, poles, trees, lamps inside buildings ----------------------------------------------------------
    things = [("prop " + p["id"], (p["pos"][0], p["pos"][2])) for p in L["props"]]
    things += [("pole " + p["id"], tuple(p["pos"])) for p in L["poles"]]
    things += [("lamp " + p["id"], (p["pos"][0], p["pos"][2])) for p in L["lamps"] if p["kind"] != "wall_box"]      # a wall box hangs on the built wall; the outline here is larger than the house (R5M-1)
    things += [("tree " + p["id"], tuple(p["pos"])) for p in L["vegetation"] if p["kind"] not in ("weeds", "grass_patch")]
    under_slab = {"lamp " + p["id"] for p in L["lamps"] if p["kind"] == "canopy" and p["pos"][1] < 3.0}
    for nm, p in things:
        gx, gz = int(np.floor(p[0] / cell)), int(np.floor(p[1] / cell))
        for k in grid.get((gx, gz), []):
            if bld[k]["type"] in ("canopy", "bell_tower"):
                continue
            if nm in under_slab and bld[k].get("ground") == "pilotis":      # the front half of such a house is an open hall: a lamp under its slab stands free (FR-627)
                f, c = np.radians(bld[k]["facing"]), bld[k]["center"]
                if (p[0] - c[0]) * np.sin(f) + (p[1] - c[1]) * np.cos(f) > 0.5:
                    continue
            if point_in_poly(p, polys[k]):
                err("%s inside building %s" % (nm, k))
    # ---- mixed lamps -------------------------------------------------------------------------------------------
    mixed = [l for l in L["lamps"] if l["mixed"]]
    maxov = 0
    if mixed:
        mp = np.array([[l["pos"][0], l["pos"][2]] for l in mixed])
        rg = np.array([l["range"] for l in mixed])
        x0, z0 = mp.min(0) - rg.max()
        x1, z1 = mp.max(0) + rg.max()
        gx, gz = np.meshgrid(np.arange(x0, x1, 1.0), np.arange(z0, z1, 1.0))
        g = np.stack([gx.ravel(), gz.ravel()], 1)
        cnt = (np.linalg.norm(g[:, None, :] - mp[None], axis=2) < rg[None]).sum(1)
        maxov = int(cnt.max())
        if maxov > 4:
            err("%d Mixed lamp ranges overlap somewhere (max 4, §10.3 step 6)" % maxov)
    # ---- crowns (FR-559) ----------------------------------------------------------------------------------------
    for t, i, d, need in plants_r2.crowns(L):
        err("%s stands in the crown of %s (%.2f m from the trunk, needs %.2f)" % (i, t, d, need))
    # ---- names ----------------------------------------------------------------------------------------------
    named = [(b["shop"]["name_ja"], b) for b in L["buildings"] if (b.get("shop") or {}).get("name_ja")]
    named += [(b["apartment_name"], b) for b in L["buildings"] if b.get("apartment_name")]
    for i, (n, a) in enumerate(named):
        for m, b in named[i + 1:]:
            d = float(np.hypot(a["center"][0] - b["center"][0], a["center"][1] - b["center"][1]))
            if n == m and d < 100.0:
                err("the name %s stands on %s and %s, %.0f m apart" % (n, a["id"], b["id"], d))
    blob = json.dumps(L, ensure_ascii=False).lower()
    for n in DENY:
        if n.lower() in blob:
            err("forbidden real name in layout: %s" % n)
    # ---- report ---------------------------------------------------------------------------------------------
    if verbose:
        print("== layout counts ==")
        for k in LISTS:
            print("  %-11s %5d" % (k, len(L.get(k, []))))
        tc = Counter(b["type"] for b in L["buildings"])
        print("  buildings by type:", dict(sorted(tc.items())))
        zc = Counter((b["zone"], b["type"]) for b in L["buildings"])
        print("  core buildings by type:", {t: n for (z, t), n in sorted(zc.items()) if z == "core"})
        print("  lots by use:", dict(Counter(l["use"] for l in L["lots"])))
        print("  props by kit:", dict(sorted(Counter(p["kit"] for p in L["props"]).items())))
        print("  vegetation by kind:", dict(sorted(Counter(v["kind"] for v in L["vegetation"]).items())))
        print("  lamps by kind:", dict(Counter(l["kind"] for l in L["lamps"])), "mixed:", len(mixed),
              "max mixed overlap:", maxov)
        print("  wires:", dict(Counter(w.get("kind", "?") for w in L["wires"])))
        # W§4 shares by frontage length (core, street-facing)
        fr = Counter()
        for b in L["buildings"]:
            if b["zone"] == "core" and b.get("frontage") and b["type"] in "ABCDEF":
                fr[b["type"]] += b["size"][0]
        for lot in L["lots"]:
            if lot.get("frontage") and lot["use"] in ("coin_parking", "empty_lot", "vegetable_plot"):
                o = np.array(lot["outline"])
                fr["I"] += float(np.linalg.norm(o[1] - o[0]))
        tot = sum(fr.values()) or 1
        print("  W§4 frontage shares (core, by metres of frontage; target):")
        for t in "ABCDEFI":
            print("    %s %5.1f %%  (%s)   %6.0f m" % (t, 100 * fr[t] / tot, SHARE_TARGET[t], fr[t]))
        for rk in ("walk_route", "walk_route_2"):
            if len(L.get(rk, [])) > 1:
                ln = float(np.linalg.norm(np.diff(np.array(L[rk]), axis=0), axis=1).sum())
                print("  %s length %.0f m = %.0f s at 1.5 m/s" % (rk.replace("_", " "), ln, ln / 1.5))
    if errors:
        print("VALIDATION FAILED: %d errors" % len(errors))
        for e in errors[:80]:
            print("  ERROR", e)
        if len(errors) > 80:
            print("  ... %d more" % (len(errors) - 80))
        return False
    print("VALIDATION OK")
    return True


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT
    with open(path, encoding="utf-8") as f:
        L = json.load(f)
    sys.exit(0 if validate(L) else 1)
