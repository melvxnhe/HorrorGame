"""draw_map.py - 2D plans of the Iwatsuki layout (owner: layout). Called by build_layout.py, or standalone:

    /home/user/bpyvenv/bin/python Tools/world/layout/draw_map.py [layout.json]

Writes Captures/world/map_topdown.png (core, ~2400 px wide, ids readable when zoomed) and
       Captures/world/map_world.png   (whole world incl. backdrop ring and landmarks).
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from geom import bdir, rect_poly  # noqa: E402

REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT_DIR = os.path.join(REPO, "Captures", "world")
FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
FONT_B = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"

TYPE_COL = {"A": (222, 196, 150), "B": (95, 100, 110), "C": (120, 160, 210), "D": (150, 100, 60), "E": (196, 120, 90),
            "F": (230, 230, 245), "G": (70, 60, 50), "H": (210, 200, 170), "I_station": (200, 200, 200),
            "bell_tower": (120, 70, 40), "canopy": (40, 40, 40)}
LOT_COL = {"coin_parking": (150, 150, 160), "empty_lot": (205, 200, 150), "vegetable_plot": (160, 190, 110),
           "car_park": (165, 165, 172), "plaza": (200, 196, 190), "railway_land": (175, 160, 140),
           "building": (215, 210, 200), "garden": (170, 200, 140)}
WALL_COL = {"block": (120, 120, 120), "block_fence": (40, 40, 40), "chainlink": (90, 140, 90), "board": (130, 90, 50),
            "guardrail": (20, 20, 20), "steel_fence": (20, 20, 20), "low_stone": (60, 60, 60), "hoarding": (230, 200, 0)}
VEG_COL = {"juniper_column": (30, 90, 40), "pine_niwaki": (40, 100, 60), "weeping_willow": (120, 170, 80),
           "ginkgo": (200, 190, 40), "cherry": (230, 150, 180), "broadleaf": (40, 110, 50), "bamboo": (110, 160, 60),
           "shrub": (70, 130, 60), "weeds": (150, 170, 90), "grass_patch": (140, 180, 100), "hedge": (50, 120, 50),
           "potted": (90, 150, 70)}
PROP_COL = {"Prop_VendingMachine": (255, 0, 0), "Prop_KeiCar": (90, 90, 200), "Prop_Minivan": (40, 40, 140),
            "Prop_CurveMirror": (255, 140, 0), "Prop_TrafficSignalArm": (0, 170, 0), "Prop_PedSignal": (0, 120, 0),
            "Prop_GarbageNet": (0, 120, 180), "Prop_PostBox": (220, 0, 0), "Prop_StorePoleSign": (0, 150, 150)}


class View:
    def __init__(self, extent, width):
        self.x0, self.z0, self.x1, self.z1 = extent
        self.s = width / (self.x1 - self.x0)
        self.w = int(width)
        self.h = int((self.z1 - self.z0) * self.s)

    def __call__(self, p):
        return ((p[0] - self.x0) * self.s, (self.z1 - p[1]) * self.s)

    def pts(self, arr):
        return [self(p) for p in arr]


def offset_line(line, off):
    line = np.asarray(line, float)
    out = []
    for i in range(len(line)):
        if i == 0:
            t = line[1] - line[0]
        elif i == len(line) - 1:
            t = line[-1] - line[-2]
        else:
            t = (line[i + 1] - line[i - 1])
        t = t / (np.linalg.norm(t) + 1e-9)
        rn = np.array([t[1], -t[0]])
        out.append(line[i] + rn * off)
    return out


def draw(L, detail_extent=None):
    os.makedirs(OUT_DIR, exist_ok=True)
    core = L["bounds"]["core"]
    ext = detail_extent or [core[0] - 25, core[1] - 25, core[2] + 25, core[3] + 25]
    render(L, ext, 2400, os.path.join(OUT_DIR, "map_topdown.png"), detail=True)
    w = L["bounds"]["world"]
    render(L, [w[0], w[1], w[2], w[3]], 2400, os.path.join(OUT_DIR, "map_world.png"), detail=False)


def render(L, ext, width, path, detail=True):
    V = View(ext, width)
    img = Image.new("RGB", (V.w, V.h), (236, 233, 224))
    d = ImageDraw.Draw(img)
    fs = max(9, int(V.s * 2.0)) if detail else 10
    f_small = ImageFont.truetype(FONT, max(8, int(fs * 0.8)))
    f_med = ImageFont.truetype(FONT, fs + 3)
    f_big = ImageFont.truetype(FONT_B, fs + 12)
    # lots
    for lot in L["lots"]:
        d.polygon(V.pts(lot["outline"]), fill=LOT_COL.get(lot["use"], (200, 200, 200)), outline=(120, 120, 120))
    # mound
    m = L["mound"]
    d.polygon(V.pts(m["outline"]), fill=(80, 120, 70), outline=(40, 70, 40))
    d.line(V.pts(m["retaining_wall"]["polyline"]), fill=(170, 170, 170), width=max(2, int(V.s * 0.6)))
    # railway
    rw = L["railway"]
    rl = np.array(rw["polyline"])
    d.line(V.pts(rl), fill=(150, 135, 115), width=max(3, int(V.s * 8)))
    for o in (-1.9, 1.9):
        d.line(V.pts(offset_line(rl, o)), fill=(90, 60, 40), width=max(1, int(V.s * 1.0)))
    # roads: pavements, then asphalt, then strips / centre lines
    for r in L["roads"]:
        line = np.array(r["polyline"])
        hw = r["width"] / 2
        for key, sg in (("sidewalk_left", 1), ("sidewalk_right", -1)):
            swd = r[key]
            if swd:
                col = (205, 150, 140) if swd["paving"] == "redgrey" else (200, 200, 195)
                d.line(V.pts(offset_line(line, -sg * (hw + swd["width"] / 2))), fill=col,
                       width=max(1, int(V.s * swd["width"])), joint="curve")
    for r in L["roads"]:
        line = np.array(r["polyline"])
        col = (85, 85, 90) if r["kind"] != "backdrop" and r.get("zone") != "backdrop" else (120, 120, 125)
        d.line(V.pts(line), fill=col, width=max(2, int(V.s * r["width"])), joint="curve")
    for r in L["roads"]:
        line = np.array(r["polyline"])
        hw = r["width"] / 2
        if r.get("strip"):
            sgn = 1 if r["strip"]["side"] == "left" else -1
            c = (60, 160, 70) if r["strip"]["color"] == "green" else (170, 160, 60)
            d.line(V.pts(offset_line(line, -sgn * (hw - r["strip"]["width"] / 2))), fill=c,
                   width=max(1, int(V.s * r["strip"]["width"])))
        if r["centre_line"] == "orange":
            d.line(V.pts(line), fill=(240, 150, 30), width=max(1, int(V.s * 0.25)))
        for mk in r["markings"]:
            p = V(mk["at"])
            if mk["kind"] == "zebra":
                continue
            c = {"bike_arrow": (40, 90, 220), "stop_text": (255, 255, 255), "route_text": (255, 255, 255),
                 "stop_line": (255, 255, 255)}.get(mk["kind"], (255, 255, 255))
            rr = max(1.5, V.s * 0.5)
            d.ellipse([p[0] - rr, p[1] - rr, p[0] + rr, p[1] + rr], fill=c)
    for j in L["junctions"]:
        for z in j["zebras"]:
            d.line([V(z["a"]), V(z["b"])], fill=(250, 250, 250), width=max(2, int(V.s * 3.5)))
    # walls
    for w in L["walls"]:
        d.line(V.pts(w["polyline"]), fill=WALL_COL.get(w["kind"], (0, 0, 0)), width=max(1, int(V.s * 0.35)))
    # buildings
    for b in L["buildings"]:
        poly = rect_poly(b["center"], b["size"], b["facing"])
        col = TYPE_COL.get(b["type"], (180, 180, 180))
        if b["zone"] == "backdrop" and b["type"] in "ABCDEF":
            col = tuple(int(c * 0.75 + 236 * 0.25) for c in col)
        d.polygon(V.pts(poly), fill=col, outline=(30, 30, 30))
        # front edge marker
        fr = [poly[0], poly[1]]
        d.line(V.pts(fr), fill=(200, 30, 30), width=max(1, int(V.s * 0.3)))
    # vegetation
    for v in L["vegetation"]:
        p = V(v["pos"])
        rr = max(1.2, v["radius"] * V.s)
        col = VEG_COL.get(v["kind"], (60, 140, 60))
        if v["kind"] in ("weeds", "grass_patch"):
            d.ellipse([p[0] - rr, p[1] - rr, p[0] + rr, p[1] + rr], outline=col)
        else:
            d.ellipse([p[0] - rr, p[1] - rr, p[0] + rr, p[1] + rr], fill=col, outline=(20, 60, 20))
    # wires
    poles = {p["id"]: p for p in L["poles"]}
    for w in L["wires"]:
        a = poles[w["from"]]["pos"]
        if isinstance(w["to"], str):
            b = poles[w["to"]]["pos"]
        else:
            b = [w["to"][0], w["to"][2]]
        c = (30, 30, 30) if w.get("kind") != "service_drop" else (110, 110, 110)
        d.line([V(a), V(b)], fill=c, width=1 if w.get("kind") == "service_drop" or not detail else 2)
    # lamps
    for l in L["lamps"]:
        p = V([l["pos"][0], l["pos"][2]])
        col = (120, 200, 255) if l["color"] == "cool" else (255, 190, 60)
        if l["mixed"]:
            rr = l["range"] * V.s
            d.ellipse([p[0] - rr, p[1] - rr, p[0] + rr, p[1] + rr], outline=(230, 40, 40), width=2)
        rr = max(2, V.s * 0.9)
        d.ellipse([p[0] - rr, p[1] - rr, p[0] + rr, p[1] + rr], fill=col, outline=(0, 0, 0))
    # poles
    for pp in L["poles"]:
        p = V(pp["pos"])
        rr = max(1.5, V.s * 0.45)
        d.rectangle([p[0] - rr, p[1] - rr, p[0] + rr, p[1] + rr], fill=(0, 0, 0) if not pp["transformer"] else (150, 0, 150))
    # props
    for pr in L["props"]:
        p = V([pr["pos"][0], pr["pos"][2]])
        col = PROP_COL.get(pr["kit"], (255, 120, 200))
        rr = max(1.2, V.s * 0.45)
        if pr["kit"] in ("Prop_KeiCar", "Prop_Minivan"):
            poly = rect_poly([pr["pos"][0], pr["pos"][2]], (1.5, 3.4 if pr["kit"] == "Prop_KeiCar" else 4.7), pr["facing"])
            d.polygon(V.pts(poly), fill=col, outline=(0, 0, 0))
        else:
            d.ellipse([p[0] - rr, p[1] - rr, p[0] + rr, p[1] + rr], fill=col)
    # boundaries, core polygon
    for bnd in L["boundaries"]:
        col = {"invisible": (200, 0, 200), "barrier": (255, 60, 0), "road_closed": (255, 0, 0),
               "crossing_closed": (255, 0, 0), "hoarding": (230, 180, 0)}.get(bnd["kind"], (200, 0, 200))
        d.line(V.pts(bnd["polyline"]), fill=col, width=2 if bnd["kind"] == "invisible" else 4)
    c = L["bounds"]["core"]
    d.rectangle([V((c[0], c[3])), V((c[2], c[1]))], outline=(200, 0, 0), width=1)
    # walk route
    for rk, colr in (("walk_route", (0, 90, 255)), ("walk_route_2", (0, 170, 220))):
        wr = L.get(rk, [])
        for i in range(len(wr) - 1):
            if i % 2 == 0:
                d.line([V(wr[i]), V(wr[i + 1])], fill=colr, width=3)
    # spawns with view cones (90 deg horizontal = 60 deg vertical at 16:9)
    for s in L["spawns"]:
        p = np.array([s["pos"][0], s["pos"][2]])
        cone = [p, p + bdir(s["facing"] - 45) * 30, p + bdir(s["facing"] + 45) * 30]
        d.polygon(V.pts(cone), outline=(255, 0, 0))
        d.line([V(p), V(p + bdir(s["facing"]) * 34)], fill=(255, 0, 0), width=2)
        q = V(p)
        d.ellipse([q[0] - 5, q[1] - 5, q[0] + 5, q[1] + 5], fill=(255, 0, 0))
        d.text((q[0] + 6, q[1] + 4), "spawn:" + s["id"], fill=(200, 0, 0), font=f_med)
    # ids
    if detail:
        for b in L["buildings"]:
            if b["zone"] != "core" and not b["id"].startswith(("b_bell", "b_station", "b_condo", "b_museum")):
                continue
            q = V(b["center"])
            txt = b["id"][2:]
            d.text((q[0], q[1]), txt, fill=(0, 0, 0), font=f_small, anchor="mm")
            if b.get("shop") and b["shop"].get("name_ja"):
                d.text((q[0], q[1] + fs), b["shop"]["name_ja"], fill=(120, 0, 0), font=f_small, anchor="mm")
        for lot in L["lots"]:
            if lot["use"] in ("coin_parking", "empty_lot", "vegetable_plot", "plaza", "car_park"):
                q = V(np.mean(lot["outline"], axis=0))
                d.text(q, lot["use"], fill=(60, 60, 60), font=f_small, anchor="mm")
        for r in L["roads"]:
            pl = np.array(r["polyline"])
            mid = pl[len(pl) // 2] if len(pl) > 2 else pl.mean(0)
            q = V(mid)
            d.text((q[0], q[1] - fs), r["id"] + (" " + r["name_ja"] if r["name_ja"] else ""), fill=(0, 0, 160),
                   font=f_med, anchor="mm")
    else:
        for b in L["buildings"]:
            if b["type"] in ("G", "H", "I_station", "bell_tower"):
                q = V(b["center"])
                d.text((q[0], q[1] - 14), b.get("name_ja") or (b["shop"] or {}).get("name_ja") or b["id"],
                       fill=(0, 0, 0), font=f_med, anchor="mm")
    # points
    for k, p in L["points"].items():
        q = V(p)
        d.ellipse([q[0] - 6, q[1] - 6, q[0] + 6, q[1] + 6], outline=(0, 0, 0), width=2, fill=(255, 255, 0))
        d.text((q[0] + 8, q[1] - 22), k, fill=(0, 0, 0), font=f_big)
    # north arrow, scale bar, legend
    ax, ay = V.w - 80, 90
    d.polygon([(ax, ay - 60), (ax - 18, ay), (ax + 18, ay)], fill=(0, 0, 0))
    d.text((ax, ay + 18), "N", fill=(0, 0, 0), font=f_big, anchor="mm")
    sx, sy = 40, V.h - 50
    d.rectangle([sx, sy, sx + 50 * V.s, sy + 10], fill=(0, 0, 0))
    d.rectangle([sx + 10 * V.s, sy, sx + 20 * V.s, sy + 10], fill=(255, 255, 255))
    d.rectangle([sx + 30 * V.s, sy, sx + 40 * V.s, sy + 10], fill=(255, 255, 255))
    d.text((sx, sy - 28), "50 m", fill=(0, 0, 0), font=f_big)
    ly = 30
    d.text((30, ly), "Iwatsuki layout v%s  (%s)" % (L["meta"]["version"], os.path.basename(path)), fill=(0, 0, 0),
           font=f_big)
    ly += fs + 20
    for t, col in TYPE_COL.items():
        d.rectangle([30, ly, 50, ly + 14], fill=col, outline=(0, 0, 0))
        d.text((56, ly - 2), "type " + t, fill=(0, 0, 0), font=f_med)
        ly += 20
    for txt, col in (("pole (purple = transformer)", (0, 0, 0)), ("lamp cool / warm, red ring = Mixed range", (255, 190, 60)),
                     ("walk route (2: cyan)", (0, 90, 255)), ("boundary: magenta invisible, red closed", (200, 0, 200)),
                     ("red edge = building front", (200, 30, 30))):
        d.rectangle([30, ly, 50, ly + 14], fill=col)
        d.text((56, ly - 2), txt, fill=(0, 0, 0), font=f_med)
        ly += 20
    img.save(path, optimize=True)
    print("wrote", os.path.relpath(path, REPO), img.size)


if __name__ == "__main__":
    p = sys.argv[1] if len(sys.argv) > 1 else os.path.join(REPO, "Assets", "Iwatsuki", "Layout", "iwatsuki_layout.json")
    with open(p, encoding="utf-8") as f:
        draw(json.load(f))
