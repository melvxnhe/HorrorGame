"""Emptiness audit of the Iwatsuki layout (fill pass U2, 2026-12-09).

Asked by the human: "fill every space that's sort of empty". This script measures where the playable core has open ground with
nothing on it, so the fill pass has a number to work against and the reviewer can check the result.

Raster 0.5 m over the playable core (bnd_core). A cell is "open ground" when it is inside the core, not road carriageway, not
inside a building footprint and not railway land. "Dressing" = every prop, vegetation item, wall, pole, lamp and building
footprint edge. A cell is EMPTY when the nearest dressing is more than --empty metres away (default 4 m).
Only cells the player can see matter: open ground within --reach metres (default 30 m) of a road centre line or walk route.

Also reports bare building fronts: each 10 m stretch of a core building front (from the street) with no prop or vegetation within
3 m in front of it.

Outputs:
  Captures/world/fill/empty_heatmap.png    map with empty cells in red (darker = farther from dressing)
  Tools/world/fill/empty_report.json       totals, per-lot and per-area numbers, the 40 largest empty patches (centre, area)
Run with the bpy venv (numpy, scipy, Pillow):  /home/user/bpyvenv/bin/python Tools/world/fill/audit_empty.py
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "Tools", "world", "layout"))
import geom  # noqa: E402

LAYOUT = os.path.join(ROOT, "Assets", "Iwatsuki", "Layout", "iwatsuki_layout.json")
RES = 0.5

# footprint radius (m) per kit prefix; anything else 0.6
PROP_R = {"Prop_KeiCar": 1.7, "Prop_Minivan": 2.0, "Prop_Car": 1.9, "Prop_BicycleShelter": 2.0, "Prop_VendingMachine": 0.8,
          "Prop_RoadworksBarrier": 0.8, "Prop_Bicycle": 0.8, "Prop_NoticeBoard": 0.8, "Prop_InfoBoard": 0.8}


# flat items (< 0.4 m tall) do not count as dressing for the 4 m rule (review U2-1, lead SHOULD 1)
FLAT_KITS = {"Prop_WheelStop", "Prop_LockPlate"}
FLAT_KINDS = {"weeds", "grass_patch", "flower_bed"}


def prop_radius(kit):
    for k, r in PROP_R.items():
        if kit.startswith(k):
            return r
    return 0.6


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--empty", type=float, default=4.0)
    ap.add_argument("--reach", type=float, default=30.0)
    ap.add_argument("--layout", default=LAYOUT)
    ap.add_argument("--tag", default="", help="suffix for the output files, e.g. _before")
    a = ap.parse_args()

    L = json.load(open(a.layout))
    core = np.array(next(b for b in L["boundaries"] if b["id"] == "bnd_core")["polyline"], float)
    x0, z0 = core.min(0) - 2
    x1, z1 = core.max(0) + 2
    W, H = int((x1 - x0) / RES), int((z1 - z0) / RES)
    xs = x0 + (np.arange(W) + 0.5) * RES
    zs = z0 + (np.arange(H) + 0.5) * RES
    X, Z = np.meshgrid(xs, zs)
    P = np.stack([X.ravel(), Z.ravel()], 1)

    def poly_mask(poly):
        poly = np.asarray(poly, float)
        lo, hi = poly.min(0), poly.max(0)
        sel = (P[:, 0] >= lo[0]) & (P[:, 0] <= hi[0]) & (P[:, 1] >= lo[1]) & (P[:, 1] <= hi[1])
        m = np.zeros(len(P), bool)
        if sel.any():
            m[sel] = geom.points_in_poly(P[sel], poly)
        return m.reshape(H, W)

    def line_mask(line, r):
        line = np.asarray(line, float)
        lo, hi = line.min(0) - r, line.max(0) + r
        sel = (P[:, 0] >= lo[0]) & (P[:, 0] <= hi[0]) & (P[:, 1] >= lo[1]) & (P[:, 1] <= hi[1])
        m = np.zeros(len(P), bool)
        if sel.any() and len(line) > 1:
            d, _ = geom.signed_dist_to_polyline(P[sel], line)
            m[sel] = d <= r
        return m.reshape(H, W)

    def disc(c, r, m):
        i = int((c[1] - z0) / RES)
        j = int((c[0] - x0) / RES)
        rr = max(1, int(np.ceil(r / RES)))
        for di in range(-rr, rr + 1):
            for dj in range(-rr, rr + 1):
                if di * di + dj * dj <= rr * rr and 0 <= i + di < H and 0 <= j + dj < W:
                    m[i + di, j + dj] = True

    inside = poly_mask(core)
    road = np.zeros((H, W), bool)
    reach_lines = []
    for r in L["roads"]:
        if r["kind"] == "railway":
            continue
        road |= line_mask(r["polyline"], r["width"] / 2.0)
        reach_lines.append(r["polyline"])
    for k in ("walk_route", "walk_route_2"):
        if L.get(k):
            reach_lines.append(L[k])
    rail = np.zeros((H, W), bool)
    for lot in L["lots"]:
        if lot["use"] == "railway_land":
            rail |= poly_mask(lot["outline"])
    bldg = np.zeros((H, W), bool)
    dress = np.zeros((H, W), bool)
    for b in L["buildings"]:
        fp = geom.rect_poly(b["center"], b["size"], b["facing"])
        if np.linalg.norm(np.asarray(b["center"]) - core.mean(0)) > 400:
            continue
        bldg |= poly_mask(fp)
    # building edges count as dressing (a wall beside you is not open ground)
    edge = bldg & ~ndimage.binary_erosion(bldg)
    dress |= edge
    for w in L["walls"]:
        dress |= line_mask(w["polyline"], 0.3)
    for p in L["props"]:
        if p["kit"] in FLAT_KITS:
            continue
        disc((p["pos"][0], p["pos"][2]), prop_radius(p["kit"]), dress)
    for v in L["vegetation"]:
        if v["kind"] in FLAT_KINDS:   # review U2-1 lead SHOULD 1: only items >= 0.4 m tall count as dressing
            continue
        disc(v["pos"], max(0.4, float(v.get("radius", 0.5))), dress)
    for p in L["poles"]:
        disc(p["pos"], 0.3, dress)
    for lp in L["lamps"]:
        disc((lp["pos"][0], lp["pos"][2]), 0.3, dress)
    mound = np.zeros((H, W), bool)
    if L.get("mound"):
        mound = poly_mask(L["mound"]["outline"])
        dress |= mound  # the wooded mound is full by itself

    lotm = np.zeros((H, W), bool)
    for lot in L["lots"]:
        if lot["use"] != "railway_land":
            lotm |= poly_mask(lot["outline"])
    walk = np.zeros((H, W), bool)   # pavements: kerb line + sidewalk width
    for r in L["roads"]:
        if r["kind"] == "railway":
            continue
        swm = max([(sw or {}).get("width", 0.0) for sw in (r.get("sidewalk_left"), r.get("sidewalk_right"))] + [0.0])
        walk |= line_mask(r["polyline"], r["width"] / 2.0 + swm + 0.3)
    near_bldg = ndimage.binary_dilation(bldg, iterations=int(2.0 / RES))   # eaves strip, passages and front setbacks up to 2 m

    reach = np.zeros((H, W), bool)
    for ln in reach_lines:
        reach |= line_mask(ln, a.reach)

    open_ground = inside & ~road & ~bldg & ~rail & reach
    dist = ndimage.distance_transform_edt(~dress) * RES
    empty = open_ground & (dist > a.empty)
    # review U2-1 (layout MUST 2): open ground that is in no lot, no pavement and not right beside a building renders as bare base dirt
    unlotted = open_ground & ~lotm & ~walk & ~near_bldg & ~mound

    # sidewalks are long thin strips; count them separately from yards/lots
    lab, n = ndimage.label(empty)
    patches = []
    for k in range(1, n + 1):
        idx = np.argwhere(lab == k)
        area = len(idx) * RES * RES
        if area < 4:
            continue
        ci, cj = idx.mean(0)
        patches.append({"centre": [round(x0 + (cj + 0.5) * RES, 1), round(z0 + (ci + 0.5) * RES, 1)], "area_m2": round(area, 1),
                        "max_dist_m": round(float(dist[lab == k].max()), 1)})
    patches.sort(key=lambda p: -p["area_m2"])

    lots = []
    for lot in L["lots"]:
        if lot["use"] == "railway_land":
            continue
        m = poly_mask(lot["outline"]) & inside
        if not m.any():
            continue
        e = (m & empty).sum()
        lots.append({"id": lot["id"], "use": lot["use"], "area_m2": round(m.sum() * RES * RES, 1),
                     "empty_m2": round(e * RES * RES, 1), "empty_pct": round(100.0 * e / max(1, m.sum()), 1)})

    # bare building fronts
    bare, fronts = 0, 0
    pv = [(p["pos"][0], p["pos"][2]) for p in L["props"]] + [tuple(v["pos"]) for v in L["vegetation"]]
    pv = np.array(pv, float)
    bare_list = []
    for b in L["buildings"]:
        if b.get("zone") != "core":
            continue
        w, d = b["size"]
        f = geom.bdir(b["facing"])
        r = geom.bdir(b["facing"] + 90.0)
        c = np.asarray(b["center"], float) + f * d / 2.0
        nseg = max(1, int(round(w / 10.0)))
        for s in range(nseg):
            mid = c + r * (-w / 2.0 + (s + 0.5) * w / nseg)
            probe = mid + f * 1.5
            ij = (int((probe[1] - z0) / RES), int((probe[0] - x0) / RES))
            if not (0 <= ij[0] < H and 0 <= ij[1] < W and reach[ij] and inside[ij]):
                continue
            fronts += 1
            rel = pv - mid
            along = np.abs(rel @ r)
            out = rel @ f
            hit = ((along <= w / nseg / 2.0 + 0.5) & (out >= -0.5) & (out <= 3.0)).any()
            if not hit:
                bare += 1
                bare_list.append({"building": b["id"], "at": [round(mid[0], 1), round(mid[1], 1)]})

    og = open_ground.sum() * RES * RES
    em = empty.sum() * RES * RES
    rep = {"params": {"empty_m": a.empty, "reach_m": a.reach, "res_m": RES, "layout_version": L["meta"].get("version")},
           "open_ground_m2": round(og, 1), "empty_m2": round(em, 1), "empty_pct": round(100.0 * em / max(og, 1), 2),
           "mean_dist_to_dressing_m": round(float(dist[open_ground].mean()), 2),
           "p90_dist_to_dressing_m": round(float(np.percentile(dist[open_ground], 90)), 2),
           "unlotted_m2": round(unlotted.sum() * RES * RES, 1),
           "unlotted_pct": round(100.0 * unlotted.sum() / max(open_ground.sum(), 1), 2),
           "front_segments": fronts, "bare_front_segments": bare,
           "bare_front_pct": round(100.0 * bare / max(1, fronts), 1),
           "lots": lots, "largest_empty_patches": patches[:40], "bare_fronts": bare_list}
    out_json = os.path.join(ROOT, "Tools", "world", "fill", "empty_report%s.json" % a.tag)
    json.dump(rep, open(out_json, "w"), indent=1, ensure_ascii=False)

    # heatmap
    img = np.full((H, W, 3), 236, np.uint8)
    img[~inside] = (200, 200, 200)
    img[road & inside] = (90, 90, 95)
    img[bldg] = (150, 140, 125)
    img[rail & inside] = (140, 120, 100)
    img[dress] = (40, 120, 40)
    t = np.clip((dist - a.empty) / 8.0, 0, 1)
    red = np.stack([255 - 60 * t, 120 - 120 * t, 120 - 120 * t], -1).astype(np.uint8)
    img[unlotted & ~empty] = (235, 200, 120)   # ochre: bare ground in no lot
    img[empty] = red[empty]
    im = Image.fromarray(img[::-1])
    im = im.resize((W * 2, H * 2), Image.NEAREST)
    dr = ImageDraw.Draw(im)
    dr.text((10, 10), "U2 emptiness audit%s: empty (>%.0f m from any dressing, <%.0f m from a road/route) = %.0f m2 of %.0f m2 open ground (%.1f %%); "
            "bare fronts %d/%d; ochre = ground in no lot %.0f m2" % (a.tag, a.empty, a.reach, em, og, rep["empty_pct"], bare, fronts, rep["unlotted_m2"]), fill=(0, 0, 0))
    for k, p in enumerate(patches[:15]):
        px = int((p["centre"][0] - x0) / RES * 2)
        py = int((H - (p["centre"][1] - z0) / RES) * 2)
        dr.text((px, py), str(k + 1), fill=(0, 0, 160))
    od = os.path.join(ROOT, "Captures", "world", "fill")
    os.makedirs(od, exist_ok=True)
    im.save(os.path.join(od, "empty_heatmap%s.png" % a.tag))
    print("open ground %.0f m2, empty %.0f m2 (%.1f %%), mean dist %.2f m, p90 %.2f m, bare fronts %d/%d (%.0f %%), unlotted %.0f m2 (%.1f %%)" % (
        og, em, rep["empty_pct"], rep["mean_dist_to_dressing_m"], rep["p90_dist_to_dressing_m"], bare, fronts, rep["bare_front_pct"],
        rep["unlotted_m2"], rep["unlotted_pct"]))
    for p in patches[:12]:
        print("  patch", p)
    for l in sorted(lots, key=lambda l: -l["empty_m2"])[:12]:
        try:
            print("  lot", l)
        except BrokenPipeError:
            break


if __name__ == "__main__":
    main()
