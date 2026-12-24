#!/usr/bin/env python3
"""Unit tests for the lane-graph maths in build_lanes.py and a consistency check of the committed lane graph.

  python3 Tools/world/traffic/test_build_lanes.py
"""
import json
import math
import os
import sys
import unittest

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_lanes as bl  # noqa: E402


class LaneMaths(unittest.TestCase):
    def test_offset_left_is_left_hand_side(self):
        # heading north (+z): left is west (-x)
        out = bl.offset_left(np.array([[0.0, 0.0], [0.0, 10.0]]), 2.0)
        self.assertAlmostEqual(out[0][0], -2.0, places=6)
        self.assertAlmostEqual(out[1][0], -2.0, places=6)

    def test_min_radius_of_a_circle(self):
        a = np.linspace(0, math.pi / 2, 200)
        pts = np.stack([10 * np.cos(a), 10 * np.sin(a)], 1)
        self.assertAlmostEqual(bl.min_radius(pts), 10.0, delta=0.15)

    def test_min_radius_of_a_straight_line_is_huge(self):
        self.assertGreater(bl.min_radius(np.array([[0.0, 0.0], [0.0, 20.0]])), 1e6)

    def test_turn_path_ends_and_radius(self):
        # left turn (LHT inside turn): heading east, then north
        p0, t0 = np.array([-20.0, -2.0]), np.array([1.0, 0.0])
        p3, t3 = np.array([2.0, 20.0]), np.array([0.0, 1.0])
        for delta in (0.0, 0.5, 1.0):
            path = bl.turn_path(p0, t0, p3, t3, 1.0, delta, 5.0)
            self.assertIsNotNone(path)
            np.testing.assert_allclose(path[0], p0, atol=1e-9)
            np.testing.assert_allclose(path[-1], p3, atol=1e-9)
            self.assertGreaterEqual(bl.min_radius(path), 5.0 * 0.9)
            # the arc keeps away from the inner corner (here near (0, 0)) by at least about delta
            d0 = np.linalg.norm(bl.turn_path(p0, t0, p3, t3, 1.0, 0.0, 5.0), axis=1).min()
            self.assertGreaterEqual(np.linalg.norm(path, axis=1).min() + 1e-6, d0)

    def test_turn_path_needs_room(self):
        p0, t0 = np.array([-3.0, -2.0]), np.array([1.0, 0.0])
        p3, t3 = np.array([2.0, 3.0]), np.array([0.0, 1.0])
        self.assertIsNone(bl.turn_path(p0, t0, p3, t3, 1.0, 1.0, 8.0))

    def test_smooth_shift_covers_need_and_is_smooth(self):
        s = np.arange(0.0, 60.0, 1.0)
        need = np.zeros_like(s)
        need[28:32] = 1.6
        d = bl.smooth_shift(need, s, 1.0 / 6.0)
        self.assertTrue((d >= need - 1e-9).all())
        self.assertAlmostEqual(d[0], 0.0, places=6)
        self.assertAlmostEqual(d[-1], 0.0, places=6)
        # second difference stays small: no kink a driver would make
        self.assertLess(np.abs(np.diff(d, 2)).max(), 0.12)

    def test_runs_of(self):
        s = np.arange(0.0, 6.0, 1.0)
        self.assertEqual(bl.runs_of([False, True, True, False, True, True], s), [[1.0, 3.0], [4.0, 5.0]])

    def test_resample_spacing(self):
        r = bl.resample(np.array([[0.0, 0.0], [10.0, 0.0]]), 1.0)
        self.assertEqual(len(r), 11)
        self.assertTrue(np.allclose(np.diff(r[:, 0]), 1.0))


class CommittedGraph(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.G = json.load(open(bl.OUT, encoding="utf-8"))

    def test_links_resolve(self):
        lanes = {l["id"] for l in self.G["lanes"]}
        for c in self.G["connectors"]:
            self.assertIn(c["from"], lanes)
            self.assertIn(c["to"], lanes)
        for p in self.G["portals"]:
            self.assertIn(p["lane"], lanes)

    def test_connectors_join_lane_ends(self):
        lanes = {l["id"]: l for l in self.G["lanes"]}
        for c in self.G["connectors"]:
            a, b = lanes[c["from"]]["pts"][-1], lanes[c["to"]]["pts"][0]
            self.assertLess(math.dist(a, c["pts"][0]), 0.05, c["id"])
            self.assertLess(math.dist(b, c["pts"][-1]), 0.05, c["id"])

    def test_turn_radii(self):
        lim = {"car": 4.4, "kei": 3.5}
        for c in self.G["connectors"] + self.G["lanes"]:
            if c["cls"] == "car":
                self.assertGreaterEqual(c["minRadius"], 3.4 if c.get("turn") == "round" else lim[c["box"]], c["id"])

    def test_turns_are_driven_at_the_speed_of_their_bend(self):
        # faster than this the nose of a vehicle swings visibly too fast (FR-51)
        for c in self.G["connectors"]:
            if c["turn"] in ("left", "right", "round"):
                self.assertLessEqual(c["speed"] ** 2 / c["minRadius"], 3.5 + 0.15, c["id"])

    def test_no_road_ends_at_the_closed_crossing_for_small_vehicles(self):
        # FR-50: whoever drives up to the closure turns round there; full-size cars do not
        cfg = json.load(open(bl.CONFIG, encoding="utf-8"))
        rounds = [c for c in self.G["connectors"] if c["turn"] == "round"]
        self.assertEqual(len(rounds), len(cfg["turn_rounds"]))
        for c in rounds:
            self.assertEqual(c["box"], "kei")
            self.assertEqual(c["from"].rsplit("_", 1)[0], c["to"].rsplit("_", 1)[0])

    def test_every_lane_has_a_way_out(self):
        nxt = {}
        for c in self.G["connectors"]:
            nxt.setdefault(c["from"], []).append(c["to"])
        exits = {p["lane"] for p in self.G["portals"] if p["kind"] in ("sink", "lot")}
        for l in self.G["lanes"]:
            seen, stack, ok = set(), [l["id"]], False
            while stack:
                x = stack.pop()
                if x in exits:
                    ok = True
                    break
                if x in seen:
                    continue
                seen.add(x)
                stack.extend(nxt.get(x, []))
            self.assertTrue(ok, l["id"])

    def test_left_hand_traffic(self):
        # on a two-lane road the car lane lies left of the centre line in its own direction of travel
        lanes = [l for l in self.G["lanes"] if l["cls"] == "car" and not l["shared"]]
        self.assertTrue(lanes)
        for l in lanes:
            self.assertGreater(l.get("offset", 1.0), 0.0)


if __name__ == "__main__":
    unittest.main(verbosity=1)
