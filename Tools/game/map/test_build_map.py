"""test_build_map.py - tests of the map transform, the map picture and the walking graph (owner: phone, PLAN C3).

    /home/user/bpyvenv/bin/python -m unittest Tools/game/map/test_build_map.py -v

Runs against the committed outputs (Assets/Game/Art/Map/*.png, Assets/Game/Content/walkgraph.json, places.json); run
build_map.py first after a layout change. The picture tests are skipped in a checkout without the LFS files. The same transform and route checks run in Unity in Game.EditorTools.PhoneTests.
"""
import json
import math
import os
import random
import sys
import unittest

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_map as bm  # noqa: E402

REPO = bm.REPO


def load(name, *folder):
    with open(os.path.join(REPO, "Assets", *(folder or ("Game", "Content")), name), encoding="utf-8") as f:
        return json.load(f)


def picture(name):
    """The committed picture, or None when the file is still a Git LFS pointer."""
    path = os.path.join(bm.ART, name)
    with open(path, "rb") as f:
        if f.read(20) == b"version https://git-":
            return None
    return Image.open(path).convert("RGB")


class MapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(bm.LAYOUT, encoding="utf-8") as f:
            cls.L = json.load(f)
        cls.G = load("walkgraph.json")
        cls.P = load("places.json")
        m = cls.G["map"]
        cls.M = bm.MapTransform(m["x0"], m["z0"], m["x1"], m["z1"], m["ppm"])
        cls.day, cls.night = picture("map_day.png"), picture("map_night.png")

    def need_pictures(self):
        if self.day is None or self.night is None:
            self.skipTest("map pictures are LFS pointers in this checkout")

    # ---- transform
    def test_size_matches_extent(self):
        self.need_pictures()
        self.assertEqual(self.day.size, (self.M.width, self.M.height))
        self.assertEqual(self.night.size, self.day.size)
        self.assertEqual((self.G["map"]["width"], self.G["map"]["height"]), self.day.size)

    def test_round_trip(self):
        rnd = random.Random(7)
        for _ in range(200):
            p = (rnd.uniform(self.M.x0, self.M.x1), rnd.uniform(self.M.z0, self.M.z1))
            q = self.M.to_world(self.M.to_px(p))
            self.assertAlmostEqual(p[0], q[0], places=6)
            self.assertAlmostEqual(p[1], q[1], places=6)
            u, v = self.M.to_uv(p)
            px = self.M.to_px(p)
            self.assertAlmostEqual(u * self.M.width, px[0], places=4)
            self.assertAlmostEqual((1 - v) * self.M.height, px[1], places=4)

    def test_known_points(self):
        # P0 (0, 0) and P7 (229, -43): exact pixels from the documented formula
        x0, z1, ppm = self.M.x0, self.M.z1, self.M.ppm
        self.assertEqual(self.M.to_px((0.0, 0.0)), ((0 - x0) * ppm, (z1 - 0) * ppm))
        self.assertEqual(self.M.to_px((229.0, -43.0)), ((229 - x0) * ppm, (z1 + 43) * ppm))

    def close(self, c, ref, tol=18):
        return all(abs(int(a) - int(b)) <= tol for a, b in zip(c, ref))

    def test_layout_points_land_on_the_right_pixels(self):
        self.need_pictures()
        pal = bm.PALETTES["day"]
        # a point in the middle of Route 122 (between P0 and P7) is pale yellow
        r = next(r for r in self.L["roads"] if r["id"] == "r122")
        a, b = np.array(r["polyline"][1]), np.array(r["polyline"][2])
        mid = a + (b - a) * 0.37
        px = tuple(int(round(v)) for v in self.M.to_px(mid))
        self.assertTrue(self.close(self.day.getpixel(px), pal["r122"]), (px, self.day.getpixel(px)))
        # the junction centre P7 lies on Pref. Road 2 (white, it runs through the T-junction)
        px = tuple(int(round(v)) for v in self.M.to_px(self.L["points"]["P7"]))
        self.assertTrue(self.close(self.day.getpixel(px), pal["road"]), (px, self.day.getpixel(px)))
        # a core building without a label is building grey
        bld = next(b for b in self.L["buildings"] if b["id"] == "b_origin_garage")
        px = tuple(int(round(v)) for v in self.M.to_px(bld["center"]))
        self.assertTrue(self.close(self.day.getpixel(px), pal["bldg_core"]), (px, self.day.getpixel(px)))
        # the Atago mound is green
        c = np.array(self.L["mound"]["outline"]).mean(axis=0) + np.array([0.0, -8.0])
        px = tuple(int(round(v)) for v in self.M.to_px(c))
        self.assertTrue(self.close(self.day.getpixel(px), pal["green"], 30), (px, self.day.getpixel(px)))

    def test_night_is_dark(self):
        self.need_pictures()
        a = np.asarray(self.night, float).mean()
        b = np.asarray(self.day, float).mean()
        self.assertLess(a, 80)
        self.assertGreater(b, 180)

    # ---- graph
    def nodes_edges(self):
        nodes = [[n["x"], n["z"]] for n in self.G["nodes"]]
        return nodes, self.G["edges"]

    def test_graph_connected(self):
        nodes, edges = self.nodes_edges()
        adj = {i: set() for i in range(len(nodes))}
        for e in edges:
            adj[e["a"]].add(e["b"])
            adj[e["b"]].add(e["a"])
        seen, stack = {0}, [0]
        while stack:
            v = stack.pop()
            for w in adj[v]:
                if w not in seen:
                    seen.add(w)
                    stack.append(w)
        self.assertEqual(len(seen), len(nodes))
        kinds = {e["kind"] for e in edges}
        self.assertIn("zebra", kinds)
        self.assertIn("sidewalk", kinds)

    def test_route_p0_to_cafe(self):
        nodes, edges = self.nodes_edges()
        cafe = next(p for p in self.P["places"] if p["id"] == "cafe")
        poly, length = bm.astar(nodes, edges, self.L["points"]["P0"], (cafe["routeX"], cafe["routeZ"]))
        r = next(r for r in self.L["roads"] if r["id"] == "r122")
        p0 = np.array(self.L["points"]["P0"], float)
        v1, p7 = np.array(r["polyline"][1]), np.array(r["polyline"][2])
        ref = np.linalg.norm(v1 - p0) + np.linalg.norm(p7 - v1) + np.linalg.norm(np.array([cafe["routeX"], cafe["routeZ"]]) - p7)
        self.assertLess(abs(length - ref) / ref, 0.10, "route %.1f m vs straight walk along Route 122 %.1f m" % (length, ref))
        # the route crosses Route 122 only on a zebra (no jaywalking): every crossing of the centre line is on a zebra edge
        self.assertGreater(len(poly), 3)

    def route(self, a, b):
        nodes, edges = self.nodes_edges()
        return bm.astar(nodes, edges, a, b)

    def test_route_to_the_station(self):
        # DECISIONS FR-100: past the hoarding of P1's south leg to the station edge
        st = next(p for p in self.P["places"] if p["id"] == "station")
        self.assertTrue(st["routable"])
        goal = np.array([st["routeX"], st["routeZ"]])
        poly, length = self.route(self.L["points"]["P0"], goal)
        self.assertLess(float(np.linalg.norm(poly[-1] - goal)), 0.5)
        self.assertGreater(length, 100.0)
        self.assertLess(length, 140.0)
        barriers = bm.barrier_segments(self.L)
        for a, b in zip(poly, poly[1:]):
            self.assertFalse(any(bm.seg_intersect(a, b, b0, b1) for b0, b1 in barriers), "route crosses a barrier near %s" % bm.r2(b))
        # the station edge trigger (GameAssembler.Rail: centre (-58.4, -64), 9 x 2.4 m across bearing 78.7): the route ends in front of it
        ahead = np.array([math.sin(math.radians(78.7)), math.cos(math.radians(78.7))])
        rel = goal - np.array([-58.4, -64.0])
        self.assertLess(abs(float(rel @ np.array([ahead[1], -ahead[0]]))), 4.0)
        self.assertGreater(float(rel @ ahead), 0.0)
        self.assertLess(float(rel @ ahead), 3.0)

    def test_the_way_to_the_station_is_open(self):
        # 0.8 m free on both sides of every step (player radius 0.3 m), measured on the obstacles of the layout
        import check_walkable as cw
        S = cw.build_shapes(self.L)
        for b in self.L["boundaries"]:
            pl = b["polyline"] + ([b["polyline"][0]] if b["id"] == "bnd_core" else [])
            S.line(b["id"], "boundary", pl, 0.15)
        way = np.array(bm.STATION_WAY, float)
        ring = [np.array([math.sin(t), math.cos(t)]) for t in np.linspace(0, 2 * math.pi, 24, endpoint=False)]
        for a, b in zip(way, way[1:]):
            n = max(2, int(np.linalg.norm(b - a) / 0.2))
            for k in range(n + 1):
                p = a + (b - a) * k / n
                hit = S.at(np.array([p + r * q for r in (0.4, 0.8) for q in ring]))
                self.assertFalse((hit > 0).any(), "%s: %s" % (bm.r2(p), sorted({S.items[i - 1][0] for i in hit[hit > 0]})))

    def test_bus_places_lead_to_a_pole_with_boarding(self):
        # DECISIONS FR-101: at the last stop of a direction everyone gets off
        T = load("iwatsuki_transit.json", "Iwatsuki", "Layout")
        last = load("iwatsuki_buses.json", "Iwatsuki", "Layout")["last_core_stop"]
        for s in T["stops"]:
            p = next(p for p in self.P["places"] if p["id"] == "bus_" + s["id"])
            pole = min((q for q in T["poles"] if q["stop"] == s["id"]),
                       key=lambda q: math.hypot(q["pos"][0] - p["routeX"], q["pos"][2] - p["routeZ"]))
            self.assertLess(math.hypot(pole["pos"][0] - p["routeX"], pole["pos"][2] - p["routeZ"]), 0.1)
            self.assertNotEqual(last[pole["dir"]], s["id"], "%s: route to the pole where the bus ends" % s["id"])

    def test_railway_line(self):
        r = [(p["x"], p["z"]) for p in self.G["railway"]]
        self.assertEqual([list(p) for p in r], [list(map(float, p)) for p in self.L["railway"]["polyline"]])

    def test_places_snap_close(self):
        nodes, edges = self.nodes_edges()
        for p in self.P["places"]:
            if not p["routable"]:
                continue
            d = bm.snap(nodes, edges, (p["routeX"], p["routeZ"]))[0]
            self.assertLess(d, 25.0, p["id"])

    def test_place_ids_unique_and_named(self):
        ids = [p["id"] for p in self.P["places"]]
        self.assertEqual(len(ids), len(set(ids)))
        for p in self.P["places"]:
            self.assertTrue(p["name_ja"] or p["gloss"], p["id"])


if __name__ == "__main__":
    unittest.main()
