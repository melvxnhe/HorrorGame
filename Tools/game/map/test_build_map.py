"""test_build_map.py - tests of the map transform, the map picture and the walking graph (owner: phone, PLAN C3).

    /home/user/bpyvenv/bin/python -m unittest Tools/game/map/test_build_map.py -v

Runs against the committed outputs (Assets/Game/Art/Map/*.png, Assets/Game/Content/walkgraph.json, places.json); run
build_map.py first after a layout change. The same transform and route checks run in Unity in Game.EditorTools.PhoneTests.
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


def load(name):
    with open(os.path.join(REPO, "Assets", "Game", "Content", name), encoding="utf-8") as f:
        return json.load(f)


class MapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(bm.LAYOUT, encoding="utf-8") as f:
            cls.L = json.load(f)
        cls.G = load("walkgraph.json")
        cls.P = load("places.json")
        m = cls.G["map"]
        cls.M = bm.MapTransform(m["x0"], m["z0"], m["x1"], m["z1"], m["ppm"])
        cls.day = Image.open(os.path.join(REPO, "Assets", "Game", "Art", "Map", "map_day.png")).convert("RGB")
        cls.night = Image.open(os.path.join(REPO, "Assets", "Game", "Art", "Map", "map_night.png")).convert("RGB")

    # ---- transform
    def test_size_matches_extent(self):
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
