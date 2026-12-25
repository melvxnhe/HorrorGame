"""win_rooms.py - the rooms one sees through the windows of the town, built from simple solids and rendered with Blender's Cycles: Bldg_WinRooms_Color.png, 4 x 4 rooms.

    /home/user/bpyvenv/bin/python Tools/world/textures/win_rooms.py [--only=0,4] [--draft] [--out=<folder>]      (about 6 s per room; needs the python that has bpy)

Every room is 3.6 m wide, 2.4 m high (offices 2.6) and 3.6 m deep, open towards the street. The camera stands so far before it that the open front fills the picture and the back wall 0.62 of it: that is
the picture the shader looks points up in (RoomBehind in IwWindowRooms.cginc). The light is that of one ceiling lamp, neutral white; its colour comes from the material of the window. Measures of Japanese
rooms and lamps: Design/AssetQuality/buildings/research/F4_F8_openings_fittings.md, 1.6. Ordinary rooms and nothing else: nobody in them, no writing, no brands, nothing that tells a story.
Coordinates here: x to the right, y up, z away from the window. All own work."""
import math
import os
import sys

import numpy as np

BACK, CELL = 0.62, 512
NAMES = ["living, new", "living, older", "kitchen with table", "old kitchen", "tatami room", "tatami room with alcove", "bedroom", "child's room", "study", "stair hall", "corridor", "washroom", "office", "office, older", "empty flat", "store room"]


class Stage:
    """A room (or a shelf with things, win_things.py) in Blender."""

    def __init__(self, w=3.6, h=2.4, d=3.6, seed=0):
        import bpy
        self.bpy = bpy; bpy.ops.wm.read_factory_settings(use_empty=True); self.w, self.h, self.d = w, h, d; self.rng = np.random.default_rng(700 + seed); self.mats = {}; self.scene = bpy.context.scene

    # ---- paint
    def mat(self, c, rough=0.6, grain=None, k=0.12, glow=0.0, scale=1.0):
        """c: colour (Gamma 0-1); grain None | "x" "y" "z" (wood along this axis) | "cloth" | "spots"; k: strength"""
        key = (tuple(c), rough, grain, k, glow, scale)
        if key in self.mats:
            return self.mats[key]
        m = self.bpy.data.materials.new("m%d" % len(self.mats)); n, l = m.node_tree.nodes, m.node_tree.links; b = n["Principled BSDF"]; lin = [max(0.0, q) ** 2.2 for q in c] + [1.0]
        b.inputs["Base Color"].default_value = lin; b.inputs["Roughness"].default_value = rough
        if glow:
            b.inputs["Emission Color"].default_value = lin; b.inputs["Emission Strength"].default_value = glow
        if grain:
            t = n.new("ShaderNodeTexNoise"); g = n.new("ShaderNodeNewGeometry"); mp = n.new("ShaderNodeMapping"); r = n.new("ShaderNodeMapRange"); mx = n.new("ShaderNodeMix"); mx.data_type = "RGBA"
            s = {"x": (1.6, 26, 40), "y": (26, 26, 1.6), "z": (26, 1.6, 40), "cloth": (90, 90, 90), "spots": (7, 7, 7)}[grain]; mp.inputs["Scale"].default_value = [q * scale for q in s]; t.inputs["Detail"].default_value = 4
            l.new(g.outputs["Position"], mp.inputs["Vector"]); l.new(mp.outputs["Vector"], t.inputs["Vector"]); l.new(t.outputs["Fac"], r.inputs["Value"]); r.inputs["From Min"].default_value, r.inputs["From Max"].default_value = 0.3, 0.7
            mx.inputs["A"].default_value = [q * (1 - k * 1.6) for q in lin[:3]] + [1]; mx.inputs["B"].default_value = [min(1, q * (1 + k)) for q in lin[:3]] + [1]; l.new(r.outputs["Result"], mx.inputs["Factor"]); l.new(mx.outputs["Result"], b.inputs["Base Color"])
        self.mats[key] = m; return m

    # ---- solids
    def _add(self, o, m, smooth=False, turn=0.0, at=None):
        o.data.materials.append(m)
        if smooth:
            for p in o.data.polygons:
                p.use_smooth = True
        if turn:
            o.rotation_euler[2] = turn
        return o

    def box(self, x0, x1, y0, y1, z0, z1, m, bev=0.006, turn=0.0):
        """turn: about the upright axis through the middle"""
        import bmesh
        me = self.bpy.data.meshes.new("b"); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, verts=bm.verts, vec=(x1 - x0, z1 - z0, y1 - y0)); b = min(bev, 0.24 * min(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)))
        if b > 0.001:
            bmesh.ops.bevel(bm, geom=bm.edges[:], offset=b, segments=2, affect="EDGES", profile=0.6)
        bm.to_mesh(me); bm.free(); o = self.bpy.data.objects.new("b", me); self.scene.collection.objects.link(o); o.location = ((x0 + x1) / 2, (z0 + z1) / 2, (y0 + y1) / 2); return self._add(o, m, turn=turn)

    def cyl(self, x, y0, y1, z, r, m, r2=None, seg=28, axis="y"):
        """Upright cylinder or cone between y0 and y1; axis "x" / "z": lying, x (z) runs from y0 to y1 and the second number is the height."""
        import bmesh
        me = self.bpy.data.meshes.new("c"); bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=abs(y1 - y0)); bm.to_mesh(me); bm.free(); o = self.bpy.data.objects.new("c", me); self.scene.collection.objects.link(o)
        if axis == "y":
            o.location = (x, z, (y0 + y1) / 2)
        elif axis == "x":
            o.location = ((y0 + y1) / 2, z, x); o.rotation_euler[1] = math.pi / 2
        else:
            o.location = (x, (y0 + y1) / 2, z); o.rotation_euler[0] = math.pi / 2
        self._add(o, m, True); s = o.modifiers.new("e", "EDGE_SPLIT"); s.split_angle = 0.7; return o

    def ball(self, x, y, z, rx, m, ry=None, rz=None, seg=24):
        import bmesh
        me = self.bpy.data.meshes.new("s"); bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=1.0); bm.to_mesh(me); bm.free(); o = self.bpy.data.objects.new("s", me); self.scene.collection.objects.link(o)
        o.location = (x, z, y); o.scale = (rx, rz or rx, ry or rx); return self._add(o, m, True)

    def leaf(self, x, y, z, L, wide, up, yaw, m, droop=0.5):
        """One bent leaf from (x, y, z), length L, rising at `up` radians, pointing to yaw."""
        k = 6; v, f = [], []; cu, a = 0.0, up; px, py = 0.0, 0.0
        for i in range(k + 1):
            t = i / k; w = wide * math.sin(math.pi * min(1, 0.08 + 0.92 * t) ** 0.8) * 0.5 if i < k else 0.0; d = (math.cos(yaw), math.sin(yaw)); s = (-d[1], d[0])
            v += [(x + d[0] * px + s[0] * w, z + d[1] * px + s[1] * w, y + py + 0.15 * w), (x + d[0] * px, z + d[1] * px, y + py), (x + d[0] * px - s[0] * w, z + d[1] * px - s[1] * w, y + py + 0.15 * w)]
            px += math.cos(a) * L / k; py += math.sin(a) * L / k; a -= droop * 2.2 / k
            if i < k:
                q = 3 * i; f += [(q, q + 1, q + 4, q + 3), (q + 1, q + 2, q + 5, q + 4)]
        me = self.bpy.data.meshes.new("l"); me.from_pydata(v, [], f); o = self.bpy.data.objects.new("l", me); self.scene.collection.objects.link(o); return self._add(o, m, True)

    def plant(self, x, y, z, s, m=None, n=22, long_=False):
        """A pot plant; s = height over the pot."""
        r = self.rng; pot = self.mat((0.80, 0.77, 0.72) if r.random() < 0.6 else (0.55, 0.36, 0.26)); self.cyl(x, y, y + 0.32 * s, z, 0.15 * s, pot, 0.20 * s); g = [self.mat((0.16 + 0.05 * i, 0.36 + 0.06 * i, 0.14 + 0.03 * i), 0.45) for i in range(4)]
        for i in range(n):
            a = i * 2.4; up = r.uniform(0.5, 1.45); L = s * r.uniform(0.45, 0.85) * (1.25 if long_ else 1); self.leaf(x + 0.05 * s * math.cos(a), y + 0.32 * s + (0 if long_ else r.uniform(0, 0.35) * s), z + 0.05 * s * math.sin(a), L, L * (0.12 if long_ else 0.42), up, a, g[i % 4], r.uniform(0.3, 0.9))

    # ---- the shell of the room
    def shell(self, wall=(0.90, 0.88, 0.83), floor=(0.66, 0.50, 0.34), ceil=(0.93, 0.93, 0.90), floor_grain="z", base=(0.55, 0.42, 0.30), back=None, boards=0.0, cornice=True):
        w, h, d = self.w, self.h, self.d; t = 0.1; W = self.mat(wall, 0.8, "spots", 0.03); F = self.mat(floor, 0.35 if floor_grain != "cloth" else 0.9, floor_grain, 0.10); C = self.mat(ceil, 0.85)
        self.box(-t, w + t, -t, 0, -0.02, d + t, F, 0); self.box(-t, w + t, h, h + t, -0.02, d + t, C, 0); self.box(-t, 0, 0, h, -0.02, d + t, W, 0); self.box(w, w + t, 0, h, -0.02, d + t, W, 0); self.box(0, w, 0, h, d, d + t, self.mat(back, 0.8, "spots", 0.03) if back else W, 0)
        if base:
            b = self.mat(base, 0.5); self.box(0, w, 0, 0.06, d - 0.012, d, b, 0); self.box(0, 0.012, 0, 0.06, 0, d, b, 0); self.box(w - 0.012, w, 0, 0.06, 0, d, b, 0)
            if cornice:
                self.box(0, w, h - 0.035, h, d - 0.02, d, b, 0); self.box(0, 0.02, h - 0.035, h, 0, d, b, 0); self.box(w - 0.02, w, h - 0.035, h, 0, d, b, 0)
        if boards:
            k = self.mat([q * 0.62 for q in floor], 0.6)
            for i in range(1, int(w / boards)):
                self.box(i * boards - 0.0015, i * boards + 0.0015, 0, 0.0012, 0, d, k, 0)

    def lamp(self, x=None, z=None, r=0.27, y=None, square=False, glow=9.0):
        """The round flat lamp under the ceiling of nearly every room."""
        x = self.w / 2 if x is None else x; z = self.d * 0.5 if z is None else z; y = self.h if y is None else y; g = self.mat((1, 1, 1), 0.5, glow=glow); e = self.mat((0.86, 0.85, 0.82), 0.4)
        if square:
            self.box(x - r, x + r, y - 0.11, y - 0.02, z - r, z + r, g, 0.01); wood = self.mat((0.50, 0.33, 0.20), 0.5)
            for s in (-1, 1):
                self.box(x + s * r - 0.012, x + s * r + 0.012, y - 0.125, y - 0.01, z - r - 0.012, z + r + 0.012, wood, 0.002); self.box(x - r, x + r, y - 0.125, y - 0.01, z + s * r - 0.012, z + s * r + 0.012, wood, 0.002)
        else:
            self.cyl(x, y - 0.10, y - 0.035, z, r * 0.93, g, r); self.cyl(x, y - 0.035, y, z, r * 1.03, e)
        self.point(x, y - 0.22, z, 42.0)

    def tube(self, x, z, L=1.2, along="x", glow=11.0, power=34.0, y=None):
        y = self.h if y is None else y; g = self.mat((1, 1, 1), 0.5, glow=glow); e = self.mat((0.90, 0.90, 0.88), 0.4); a, b = (L / 2, 0.055) if along == "x" else (0.055, L / 2)
        self.box(x - a, x + a, y - 0.035, y, z - b * 1.5, z + b * 1.5, e, 0.003); self.box(x - a, x + a, y - 0.07, y - 0.035, z - b * 0.5, z + b * 0.5, g, 0.01); self.point(x, y - 0.16, z, power)

    def point(self, x, y, z, power, r=0.16):
        L = self.bpy.data.lights.new("p", "POINT"); L.energy = power; L.shadow_soft_size = r; o = self.bpy.data.objects.new("p", L); self.scene.collection.objects.link(o); o.location = (x, z, y)

    # ---- furniture
    def door(self, x, side="back", w=0.78, h=2.0, m=None, glass=False, z=None):
        c = m or (0.62, 0.46, 0.31); D = self.mat(c, 0.4, "y", 0.10); E = self.mat([q * 0.86 for q in c], 0.45); k = self.mat((0.72, 0.71, 0.68), 0.25)
        if side == "back":
            b = self.d; self.box(x - 0.05, x + w + 0.05, 0, h + 0.05, b - 0.03, b, E, 0.004); self.box(x, x + w, 0.01, h, b - 0.045, b - 0.02, D, 0.004); self.box(x + 0.06, x + 0.17, 0.98, 1.005, b - 0.09, b - 0.07, k, 0.004)
            if glass:
                self.box(x + w * 0.62, x + w * 0.82, 0.35, h - 0.25, b - 0.05, b - 0.044, self.mat((0.45, 0.50, 0.50), 0.2), 0.002)
        else:
            a, s = (0.0, 1) if side == "left" else (self.w, -1); q = lambda p0, p1: (min(a + s * p0, a + s * p1), max(a + s * p0, a + s * p1))
            self.box(*q(0, 0.03), 0, h + 0.05, z - 0.05, z + w + 0.05, E, 0.004); self.box(*q(0.02, 0.045), 0.01, h, z, z + w, D, 0.004); self.box(*q(0.07, 0.09), 0.98, 1.005, z + 0.06, z + 0.17, k, 0.004)

    def cabinet(self, x0, x1, y0, y1, z0, z1, c, cols=2, rows=1, grain="y", face="front", glass=0, knob=(0.70, 0.69, 0.66)):
        """A cupboard: body, door leaves with gaps, handles. face: the side with the doors: front (towards the window), left, right (= towards smaller / larger x)."""
        B = self.mat([q * 0.80 for q in c], 0.5); L = self.mat(c, 0.42, grain, 0.08); K = self.mat(knob, 0.3); self.box(x0, x1, y0, y1, z0, z1, B, 0.004); g = 0.004
        a0, a1 = (x0, x1) if face == "front" else (z0, z1)
        for i in range(cols):
            for j in range(rows):
                u0, u1 = a0 + (a1 - a0) * i / cols + g, a0 + (a1 - a0) * (i + 1) / cols - g; v0, v1 = y0 + (y1 - y0) * j / rows + g, y0 + (y1 - y0) * (j + 1) / rows - g; M = self.mat((0.36, 0.40, 0.40), 0.12) if glass and j >= rows - glass else L; e = 0.5 * (u0 + u1) + (0.36 if i % 2 == 0 else -0.36) * (u1 - u0) if cols > 1 else 0.5 * (u0 + u1); wide = (v1 - v0) < 0.3
                f = lambda p, q, d0, d1, m, b=0.002: self.box(p[0], p[1], q[0], q[1], z0 - d1, z0 - d0, m, b) if face == "front" else (self.box(x1 + d0, x1 + d1, q[0], q[1], p[0], p[1], m, b) if face == "right" else self.box(x0 - d1, x0 - d0, q[0], q[1], p[0], p[1], m, b))
                f((u0, u1), (v0, v1), 0, 0.016, M); f(((u0 + u1) / 2 - 0.06, (u0 + u1) / 2 + 0.06) if wide else (e - 0.006, e + 0.006), ((v0 + v1) / 2 - 0.006, (v0 + v1) / 2 + 0.006) if wide else ((v0 + v1) / 2 - 0.06, (v0 + v1) / 2 + 0.06), 0.016, 0.034, K)

    def shelf(self, x0, x1, y0, y1, z0, z1, c, n=5, fill="books", back=True, face="front"):
        """Open shelves with books, files or boxes."""
        M = self.mat(c, 0.5, "y", 0.08); t = 0.018; r = self.rng; turn = face != "front"
        if turn:                                              # along a side wall: the shelf runs into the depth
            self.box(x0, x1, y0, y1, z0, z0 + t, M, 0.002); self.box(x0, x1, y0, y1, z1 - t, z1, M, 0.002)
        else:
            self.box(x0, x0 + t, y0, y1, z0, z1, M, 0.002); self.box(x1 - t, x1, y0, y1, z0, z1, M, 0.002); self.box(x0, x1, y0, y1, z1 - 0.008, z1, self.mat([q * 0.8 for q in c], 0.6), 0) if back else None
        for i in range(n + 1):
            y = y0 + (y1 - y0 - t) * i / n; self.box(x0, x1, y, y + t, z0, z1, M, 0.002)
            if i == n or fill is None:
                continue
            H = (y1 - y0) / n - t - 0.015; u, end = (z0 if turn else x0) + t + 0.01, (z1 if turn else x1) - t - 0.02
            while u < end:
                q = r.random()
                if fill == "books" and q < 0.12:
                    u += r.uniform(0.05, 0.22); continue
                if fill == "books":
                    w, h, k = r.uniform(0.014, 0.045), H * r.uniform(0.62, 0.92), r.uniform(0.6, 0.85); col = [(0.80, 0.78, 0.70), (0.50, 0.20, 0.16), (0.22, 0.30, 0.42), (0.30, 0.42, 0.32), (0.72, 0.60, 0.36), (0.88, 0.87, 0.84), (0.25, 0.24, 0.25), (0.62, 0.68, 0.74)][r.integers(8)]
                elif fill == "files":
                    w, h, k = r.uniform(0.05, 0.085), H * 0.9, 0.9; col = [(0.30, 0.42, 0.62), (0.82, 0.82, 0.80), (0.46, 0.55, 0.44), (0.32, 0.33, 0.36), (0.78, 0.68, 0.44)][r.integers(5)]
                else:
                    w, h, k = r.uniform(0.24, 0.42), H * r.uniform(0.5, 0.9), 0.95; col = [(0.68, 0.52, 0.35), (0.74, 0.58, 0.40), (0.84, 0.83, 0.79), (0.45, 0.53, 0.60)][r.integers(4)]
                w = min(w, end - u + 0.01); m = self.mat([q2 * r.choice((0.9, 1.0, 1.06)) for q2 in col], 0.6)
                if turn:
                    s = x1 if face == "right" else x0; dep = (x1 - x0) * k; self.box(s - dep if face == "right" else s, s if face == "right" else s + dep, y + t, y + t + h, u, u + w - 0.002, m, 0.002)
                else:
                    self.box(u, u + w - 0.002, y + t, y + t + h, z1 - (z1 - z0) * k, z1 - 0.01, m, 0.002)
                u += w + (r.uniform(0.0, 0.10) if fill == "boxes" else 0)

    def table(self, x0, x1, y, z0, z1, c, leg=0.05, t=0.03):
        M = self.mat(c, 0.35, "x", 0.10); self.box(x0, x1, y - t, y, z0, z1, M, 0.006)
        for x in (x0 + 0.03, x1 - 0.03 - leg):
            for z in (z0 + 0.03, z1 - 0.03 - leg):
                self.box(x, x + leg, 0, y - t, z, z + leg, M, 0.003)

    def chair(self, x, z, c, turn=0.0, seat=(0.55, 0.50, 0.42)):
        """Dining chair; its back stands at the far side at turn 0."""
        M = self.mat(c, 0.4); S = self.mat(seat, 0.8); objs = [self.box(x - 0.20, x + 0.20, 0.40, 0.45, z - 0.20, z + 0.20, S, 0.012)]
        for a in (-0.18, 0.18):
            objs += [self.box(x + a - 0.016, x + a + 0.016, 0, 0.40, z - 0.18, z - 0.15, M, 0.003), self.box(x + a - 0.016, x + a + 0.016, 0, 0.82, z + 0.17, z + 0.20, M, 0.003)]
        objs += [self.box(x - 0.18, x + 0.18, 0.66, 0.80, z + 0.175, z + 0.195, M, 0.004)]
        for o in objs if turn else ():
            px, pz = o.location[0] - x, o.location[1] - z; c_, s_ = math.cos(turn), math.sin(turn); o.location[0], o.location[1] = x + px * c_ - pz * s_, z + px * s_ + pz * c_; o.rotation_euler[2] += turn

    def picture(self, x, y, w, h, c=(0.70, 0.66, 0.55), frame=(0.35, 0.26, 0.18), side="back", z=0.0):
        """A framed picture: fields of colour, no motif."""
        r = self.rng; F = self.mat(frame, 0.4); P = self.mat((0.90, 0.89, 0.85), 0.7); n = 4
        q = (lambda a0, a1, b0, b1, d0, d1, m: self.box(x + a0, x + a1, y + b0, y + b1, self.d - d1, self.d - d0, m, 0.001)) if side == "back" else (lambda a0, a1, b0, b1, d0, d1, m: self.box(d0, d1, y + b0, y + b1, z + a0, z + a1, m, 0.001)) if side == "left" else (lambda a0, a1, b0, b1, d0, d1, m: self.box(self.w - d1, self.w - d0, y + b0, y + b1, z + a0, z + a1, m, 0.001))
        q(0, w, 0, h, 0, 0.018, F); q(0.02, w - 0.02, 0.02, h - 0.02, 0.018, 0.020, P)
        for i in range(n):
            col = [min(1, max(0.1, k * r.uniform(0.6, 1.25))) for k in c]; q(0.06 * w + 0.02, w - 0.06 * w - 0.02, 0.08 * h + 0.02 + i * (h * 0.80 - 0.04) / n, 0.08 * h + 0.02 + (i + 1) * (h * 0.80 - 0.04) / n, 0.020, 0.0215, self.mat(col, 0.8))

    def clock(self, x, y, side="back", z=0.0, r=0.14):
        d = self.d; M, F, K = self.mat((0.45, 0.33, 0.22), 0.4), self.mat((0.93, 0.92, 0.88), 0.5), self.mat((0.12, 0.12, 0.12), 0.5); self.cyl(x, d - 0.035, d, y, r, M, axis="z"); self.cyl(x, d - 0.038, d - 0.034, y, r * 0.88, F, axis="z")
        self.box(x - 0.006, x + 0.006, y - 0.01, y + r * 0.45, d - 0.044, d - 0.040, K, 0); self.box(x - 0.01, x + r * 0.68, y - 0.004, y + 0.004, d - 0.044, d - 0.040, K, 0)

    # ---- the picture
    def shoot(self, size=CELL, samples=96, cam=None, alpha=False):
        """RGBA float, linear, top row first."""
        b, s = self.bpy, self.scene; w, h, d = self.w, self.h, self.d; c = b.data.cameras.new("c"); o = b.data.objects.new("c", c); s.collection.objects.link(o); s.camera = o; back = d * BACK / (1 - BACK)
        c.sensor_fit = "HORIZONTAL"; c.sensor_width = 36.0; c.lens = 36.0 * back / w; c.clip_end = 100; o.location = (w / 2, -back, h / 2); o.rotation_euler = (math.pi / 2, 0, 0); r = s.render; r.resolution_x, r.resolution_y = round(size * 1.5), round(size * 1.5 * h / w); r.engine = "CYCLES"
        if cam:
            cam(c, o, r)
        y = s.cycles; y.device = "CPU"; y.samples = samples; y.use_denoising = True; y.denoiser = "OPENIMAGEDENOISE"; y.seed = 5; y.max_bounces = 5; y.diffuse_bounces = 4; y.glossy_bounces = 2; y.sample_clamp_indirect = 4.0; y.caustics_reflective = y.caustics_refractive = False; r.threads_mode = "FIXED"; r.threads = 2; r.film_transparent = alpha
        if s.world is None:
            s.world = b.data.worlds.new("w")
        bg = s.world.node_tree.nodes.get("Background") or s.world.node_tree.nodes.new("ShaderNodeBackground"); s.view_settings.view_transform = "Raw"; r.image_settings.file_format = "OPEN_EXR"; r.image_settings.color_depth = "32"; r.image_settings.color_mode = "RGBA"
        if not cam:
            bg.inputs[0].default_value = (1, 1, 1, 1); bg.inputs[1].default_value = 0.10
        import tempfile
        with tempfile.TemporaryDirectory() as t:
            r.filepath = t + "/a.exr"; b.ops.render.render(write_still=True); i = b.data.images.load(t + "/a.exr"); i.colorspace_settings.name = "Non-Color"; a = np.empty(i.size[0] * i.size[1] * 4, np.float32); i.pixels.foreach_get(a); a = a.reshape(i.size[1], i.size[0], 4)[::-1].copy(); b.data.images.remove(i)
        return a


# ------------------------------------------------------------------------------------------------ the rooms
OAK, WALNUT, BIRCH, WHITE = (0.72, 0.55, 0.37), (0.42, 0.28, 0.18), (0.82, 0.70, 0.53), (0.90, 0.89, 0.86)


def sofa(s, x0, x1, z0, z1, c, back="far"):
    M = s.mat(c, 0.9, "cloth", 0.10); s.box(x0 + 0.01, x1 - 0.01, 0.06, 0.40, z0 + 0.012, z1 - 0.012, M, 0.03)
    if back == "left":
        s.box(x0, x0 + 0.20, 0.09, 0.78, z0 + 0.006, z1 - 0.006, M, 0.05); n = 2
        for i in range(n):
            a = z0 + 0.14 + (z1 - z0 - 0.28) * i / n; s.box(x0 + 0.18, x1 + 0.02, 0.38, 0.52, a + 0.01, a + (z1 - z0 - 0.28) / n - 0.01, M, 0.04)
        s.box(x0, x1, 0.10, 0.58, z0, z0 + 0.14, M, 0.04); s.box(x0, x1, 0.10, 0.58, z1 - 0.14, z1, M, 0.04)
    else:
        s.box(x0, x1, 0.10, 0.78, z1 - 0.20, z1, M, 0.05); s.box(x0, x0 + 0.14, 0.10, 0.58, z0, z1, M, 0.04); s.box(x1 - 0.14, x1, 0.10, 0.58, z0, z1, M, 0.04)
        for i in range(2):
            a = x0 + 0.14 + (x1 - x0 - 0.28) * i / 2; s.box(a + 0.01, a + (x1 - x0 - 0.28) / 2 - 0.01, 0.38, 0.52, z0 - 0.02, z1 - 0.18, M, 0.04)


def living_new(s):
    s.shell(floor=(0.76, 0.61, 0.43), boards=0.15, base=(0.88, 0.86, 0.82)); s.lamp(r=0.30); s.door(2.50, m=(0.80, 0.70, 0.55), glass=True); sofa(s, 0.02, 0.88, 0.9, 2.75, (0.50, 0.52, 0.50), "left"); s.box(0.10, 0.30, 0.52, 0.86, 1.25, 1.62, s.mat((0.72, 0.52, 0.28), 0.9, "cloth"), 0.06)
    s.cabinet(3.14, 3.58, 0.0, 0.42, 0.9, 2.7, BIRCH, 3, 1, "x", "left"); s.box(3.30, 3.36, 0.47, 1.12, 1.25, 2.38, s.mat((0.03, 0.03, 0.035), 0.12), 0.006); s.box(3.24, 3.44, 0.42, 0.48, 1.65, 1.98, s.mat((0.08, 0.08, 0.08)), 0.004)
    s.table(1.32, 2.25, 0.36, 1.45, 2.10, BIRCH); s.box(1.05, 2.60, 0, 0.012, 1.15, 2.55, s.mat((0.74, 0.70, 0.62), 0.95, "cloth", 0.16), 0.003); s.picture(0.95, 1.25, 0.75, 0.52, (0.45, 0.60, 0.62)); s.clock(2.10, 2.02); s.plant(0.45, 0, 3.15, 0.95); s.shelf(1.25, 2.05, 0.0, 0.78, 3.30, 3.58, BIRCH, 2, "books")
    s.box(1.6, 1.86, 0.36, 0.375, 1.65, 1.85, s.mat((0.84, 0.82, 0.78)), 0.002); s.cyl(2.03, 0.36, 0.45, 1.85, 0.04, s.mat((0.35, 0.45, 0.55), 0.3))


def living_old(s):
    s.shell(wall=(0.84, 0.78, 0.66), floor=(0.47, 0.32, 0.20), boards=0.09, base=(0.36, 0.24, 0.16)); s.lamp(r=0.27); w = s.mat((0.52, 0.36, 0.23), 0.5, "y", 0.12)
    for z0, z1 in ((0, s.d),):
        s.box(0, 0.02, 0.06, 0.92, z0, z1, w, 0.002); s.box(s.w - 0.02, s.w, 0.06, 0.92, z0, z1, w, 0.002)
    s.box(0, s.w, 0.06, 0.92, s.d - 0.02, s.d, w, 0.002); s.cabinet(0.15, 1.65, 0, 0.80, 3.12, 3.56, WALNUT, 4, 1); s.cabinet(0.15, 1.65, 0.80, 1.72, 3.24, 3.56, WALNUT, 3, 1, glass=1); s.door(2.35, m=(0.48, 0.32, 0.20), glass=True)
    c = s.mat((0.62, 0.25, 0.22), 0.95, "cloth", 0.2); s.box(0.85, 2.75, 0, 0.02, 0.85, 2.60, s.mat((0.45, 0.30, 0.26), 0.95, "cloth", 0.25), 0.004); s.box(1.10, 2.50, 0.10, 0.34, 1.10, 2.35, c, 0.05); s.table(1.30, 2.30, 0.385, 1.28, 2.18, WALNUT, t=0.035); s.cyl(1.72, 0.385, 0.46, 1.75, 0.11, s.mat((0.52, 0.38, 0.22), 0.6), 0.13)
    for a in range(4):
        s.ball(1.68 + 0.05 * (a % 2), 0.47 + 0.01 * a, 1.72 + 0.05 * (a // 2), 0.036, s.mat((0.92, 0.55, 0.12), 0.5))
    s.cabinet(3.10, 3.56, 0, 0.48, 1.0, 2.3, WALNUT, 2, 2, "x", "left"); s.box(3.22, 3.40, 0.50, 1.06, 1.2, 2.1, s.mat((0.03, 0.03, 0.03), 0.15), 0.01); s.picture(1.80, 1.45, 0.42, 0.60, (0.60, 0.62, 0.50)); s.clock(0.9, 2.02, r=0.15); s.picture(0, 1.20, 0.62, 0.42, (0.62, 0.55, 0.40), side="left", z=1.3)


def kitchen_new(s):
    s.shell(wall=(0.92, 0.91, 0.88), floor=(0.68, 0.53, 0.37), boards=0.15, base=(0.86, 0.84, 0.80)); s.lamp(1.8, 1.45, 0.26); d = s.d; steel, W = s.mat((0.72, 0.73, 0.73), 0.25), WHITE; s.box(0.05, 2.62, 0.85, 1.55, d - 0.012, d, s.mat((0.86, 0.88, 0.87), 0.2), 0)
    s.cabinet(0.05, 2.62, 0.0, 0.82, d - 0.62, d, W, 5, 2); s.box(0.03, 2.64, 0.82, 0.86, d - 0.65, d, steel, 0.004); s.cabinet(0.05, 1.75, 1.60, 2.28, d - 0.36, d, W, 4, 1); s.box(1.80, 2.60, 1.62, 1.74, d - 0.52, d, steel, 0.004); s.box(1.98, 2.42, 1.74, 2.38, d - 0.40, d, steel, 0.004)
    s.box(1.85, 2.50, 0.86, 0.872, d - 0.52, d - 0.10, s.mat((0.06, 0.06, 0.06), 0.1), 0.002); s.cyl(2.03, 0.875, 1.0, d - 0.30, 0.10, s.mat((0.62, 0.18, 0.14), 0.3)); s.cyl(0.95, 0.86, 1.14, d - 0.12, 0.014, steel); s.cyl(0.95, d - 0.34, d - 0.12, 1.14, 0.012, steel, axis="z")
    s.box(0.30, 0.55, 0.86, 1.06, d - 0.35, d - 0.08, s.mat((0.25, 0.25, 0.26), 0.4), 0.02); s.cabinet(2.78, 3.42, 0.02, 1.78, d - 0.68, d - 0.02, (0.80, 0.81, 0.80), 1, 3, None, knob=(0.5, 0.5, 0.5)); s.table(1.0, 2.6, 0.72, 1.15, 1.95, OAK); s.chair(1.45, 2.12, OAK); s.chair(2.15, 2.15, OAK, 0.2); s.chair(1.40, 0.95, OAK, math.pi); s.chair(2.2, 0.92, OAK, math.pi - 0.15)
    s.cyl(1.8, 0.72, 0.78, 1.5, 0.12, s.mat((0.85, 0.84, 0.80), 0.4), 0.15); s.box(2.25, 2.42, 0.72, 0.84, 1.5, 1.60, s.mat((0.82, 0.86, 0.88)), 0.01); s.shelf(0.02, 0.36, 0, 1.55, 1.1, 2.3, BIRCH, 4, "boxes", face="left"); s.clock(2.95, 2.08); s.box(0.7, 0.9, 0.86, 1.10, d - 0.30, d - 0.10, s.mat((0.86, 0.85, 0.82), 0.3), 0.03)


def kitchen_old(s):
    s.shell(wall=(0.86, 0.82, 0.72), floor=(0.60, 0.50, 0.36), floor_grain="spots", base=(0.45, 0.33, 0.22)); s.tube(1.7, 1.7, 0.75); d = s.d; steel = s.mat((0.66, 0.67, 0.67), 0.28); tile, joint = s.mat((0.80, 0.84, 0.82), 0.2), s.mat((0.62, 0.64, 0.62), 0.8); s.box(0.0, 2.45, 0.80, 1.62, d - 0.012, d, joint, 0)
    for i in range(22):
        for j in range(7):
            s.box(0.004 + i * 0.111, 0.107 + i * 0.111, 0.804 + j * 0.111, 0.907 + j * 0.111, d - 0.017, d - 0.010, tile, 0)
    c = (0.70, 0.76, 0.70); s.cabinet(0.02, 1.70, 0, 0.76, d - 0.58, d, c, 4, 1, None); s.box(0.0, 1.72, 0.76, 0.80, d - 0.60, d, steel, 0.004); s.cabinet(0.02, 1.70, 1.66, 2.22, d - 0.34, d, c, 4, 1, None); s.cabinet(1.74, 2.42, 0, 0.62, d - 0.58, d, c, 1, 1, None); s.box(1.76, 2.38, 0.64, 0.80, d - 0.50, d - 0.06, s.mat((0.78, 0.76, 0.70), 0.35), 0.01)
    s.cyl(1.92, 0.80, 0.93, d - 0.28, 0.10, s.mat((0.80, 0.70, 0.30), 0.35)); s.cyl(2.22, 0.80, 0.86, d - 0.28, 0.12, s.mat((0.10, 0.10, 0.10), 0.4), 0.14); s.box(1.80, 2.36, 1.55, 1.60, d - 0.28, d, steel, 0.004)
    for x in (0.25, 0.45, 0.62):
        s.cyl(x, 0.80, 0.80 + 0.12 + 0.05 * (x > 0.4), d - 0.14, 0.035, s.mat((0.35 + x, 0.40, 0.30), 0.4))
    s.cabinet(2.62, 3.52, 0, 0.90, d - 0.45, d, (0.55, 0.39, 0.25), 2, 1); s.cabinet(2.62, 3.52, 0.90, 1.85, d - 0.38, d, (0.55, 0.39, 0.25), 3, 1, glass=1); s.cabinet(2.95, 3.56, 0.02, 1.62, 1.75, 2.38, (0.80, 0.80, 0.77), 1, 2, None, "left", knob=(0.45, 0.45, 0.45)); s.table(0.85, 1.95, 0.70, 1.35, 2.05, (0.62, 0.47, 0.30)); s.chair(1.15, 2.22, WALNUT, seat=(0.62, 0.30, 0.24)); s.chair(1.7, 1.12, WALNUT, math.pi, (0.62, 0.30, 0.24))
    s.box(1.2, 1.5, 0.70, 0.78, 1.55, 1.75, s.mat((0.76, 0.62, 0.40)), 0.01); s.clock(2.2, 2.0, r=0.12)


def tatami_floor(s):
    m, e = s.mat((0.74, 0.70, 0.48), 0.8, "x", 0.10, scale=6), s.mat((0.20, 0.26, 0.20), 0.8); w, d = s.w, s.d
    s.box(0, w, -0.02, 0.004, 0, d, m, 0)
    for z in (0.0, 0.9, 1.8, 2.7, 3.57):
        s.box(0, w, 0.004, 0.0052, z, z + 0.028, e, 0); s.box(0, w, 0.004, 0.0052, z - 0.03, z, e, 0) if z else None
    for x, z in ((1.8, 0), (0.9, 0.9), (2.7, 0.9), (1.8, 1.8), (0.9, 2.7), (2.7, 2.7)):
        s.box(x - 0.028, x + 0.028, 0.004, 0.0053, z, z + 0.9, e, 0)


def fusuma(s, x0, x1, n, c=(0.88, 0.85, 0.76), h=1.80, edge=(0.16, 0.12, 0.09)):
    d = s.d; E, P, K = s.mat(edge, 0.3), s.mat(c, 0.85, "spots", 0.04), s.mat((0.30, 0.26, 0.18), 0.35); wood = s.mat((0.66, 0.50, 0.33), 0.5, "x", 0.1); w = (x1 - x0) / n; s.box(x0 - 0.1, x1 + 0.1, h, h + 0.09, d - 0.08, d, wood, 0.004)
    for i in range(n):
        o = 0.03 if i % 2 else 0.0; a = x0 + i * w; s.box(a, a + w, 0.01, h, d - 0.05 - o, d - 0.02 - o, E, 0.003); s.box(a + 0.022, a + w - 0.022, 0.035, h - 0.025, d - 0.053 - o, d - 0.045 - o, P, 0.001); kx = a + (w - 0.09 if i % 2 == 0 else 0.09); s.cyl(kx, d - 0.056 - o, d - 0.05 - o, 0.85, 0.028, K, axis="z")


def posts(s, xs, c=(0.62, 0.46, 0.30)):
    M = s.mat(c, 0.5, "y", 0.12); L = s.mat(c, 0.5, "x", 0.1); d = s.d
    for x in xs:
        s.box(x - 0.05, x + 0.05, 0, s.h, d - 0.06, d, M, 0.004)
    for a in (0.0, s.w - 0.1):
        s.box(a, a + 0.1, 0, s.h, d - 0.1, d, M, 0.004)
    s.box(0, 0.025, 1.80, 1.89, 0, d, L, 0.003); s.box(s.w - 0.025, s.w, 1.80, 1.89, 0, d, L, 0.003)


def tatami_a(s):
    s.shell(wall=(0.74, 0.70, 0.56), ceil=(0.78, 0.67, 0.50), base=None); tatami_floor(s); s.box(0, s.w, s.h - 0.004, s.h, 0, s.d, s.mat((0.78, 0.66, 0.48), 0.7, "z", 0.14), 0)
    for i in range(1, 8):
        s.box(0, s.w, s.h - 0.03, s.h, i * 0.45 - 0.012, i * 0.45 + 0.012, s.mat((0.60, 0.46, 0.30), 0.6), 0)
    posts(s, (0.45, 3.15)); fusuma(s, 0.5, 3.1, 3); s.lamp(square=True, r=0.25, y=s.h - 0.30); s.cyl(1.8, s.h - 0.32, s.h, 1.8, 0.008, s.mat((0.2, 0.2, 0.2))); s.table(1.15, 2.45, 0.34, 1.35, 2.15, (0.40, 0.25, 0.15), 0.06, 0.04); z = s.mat((0.36, 0.30, 0.42), 0.95, "cloth", 0.1)
    for x, q in ((1.45, 0.75), (2.15, 0.72), (1.5, 2.3), (2.2, 2.32)):
        s.box(x - 0.27, x + 0.27, 0.005, 0.06, q, q + 0.54, z, 0.025)
    s.cabinet(0.03, 0.48, 0, 0.88, 1.7, 2.75, (0.52, 0.35, 0.22), 2, 3, "x", "right"); s.cyl(1.72, 0.34, 0.41, 1.72, 0.045, s.mat((0.34, 0.40, 0.34), 0.4)); s.cyl(1.95, 0.34, 0.45, 1.80, 0.07, s.mat((0.42, 0.30, 0.22), 0.5), 0.06); s.box(3.40, 3.56, 0.005, 0.60, 2.2, 3.1, s.mat((0.62, 0.55, 0.42), 0.9, "cloth"), 0.03)


def tatami_b(s):
    s.shell(wall=(0.78, 0.74, 0.62), ceil=(0.78, 0.67, 0.50), base=None); tatami_floor(s); posts(s, (1.80,)); s.lamp(1.9, 1.7, 0.26, s.h - 0.02); d = s.d; w = s.mat((0.50, 0.34, 0.21), 0.35, "x", 0.12)
    s.box(0.1, 1.75, 0, 0.12, d - 0.65, d, w, 0.006); s.box(0.1, 1.75, 1.95, s.h, d - 0.62, d - 0.55, s.mat((0.74, 0.70, 0.56), 0.9), 0.002); s.box(0.1, 1.75, 1.88, 1.96, d - 0.66, d - 0.52, w, 0.004); s.box(1.72, 1.86, 0, s.h, d - 0.68, d - 0.52, s.mat((0.56, 0.38, 0.23), 0.4, "y", 0.2), 0.02)
    s.box(0.70, 1.12, 0.50, 1.72, d - 0.02, d - 0.008, s.mat((0.70, 0.66, 0.52), 0.85), 0.001); s.box(0.75, 1.07, 0.72, 1.50, d - 0.024, d - 0.018, s.mat((0.92, 0.90, 0.83), 0.85), 0); s.cyl(0.50, 0.67, 1.15, d - 0.02, 0.012, w, axis="x"); s.box(0.82, 0.98, 0.90, 1.02, d - 0.026, d - 0.023, s.mat((0.45, 0.48, 0.46), 0.9), 0); s.box(0.86, 1.03, 1.10, 1.13, d - 0.026, d - 0.023, s.mat((0.45, 0.48, 0.46), 0.9), 0)
    s.cyl(1.38, 0.12, 0.40, d - 0.32, 0.05, s.mat((0.30, 0.38, 0.42), 0.25), 0.075)
    for i in range(7):
        s.leaf(1.38, 0.40, d - 0.32, 0.36, 0.03, 1.0 + 0.09 * i, i * 1.1, s.mat((0.25, 0.42, 0.20), 0.6), 0.3)
    fusuma(s, 1.92, 3.48, 2, (0.84, 0.82, 0.72)); s.cabinet(3.10, 3.56, 0, 1.25, 1.0, 2.05, (0.56, 0.38, 0.24), 1, 5, "x", "left", knob=(0.20, 0.18, 0.15)); s.box(1.2, 2.3, 0.005, 0.02, 1.1, 2.2, s.mat((0.52, 0.55, 0.48), 0.95, "cloth", 0.2), 0.003); s.table(1.35, 2.15, 0.32, 1.3, 1.95, (0.45, 0.29, 0.17)); s.box(0.03, 0.30, 0, 0.75, 1.3, 2.1, s.mat((0.62, 0.47, 0.30), 0.5, "y"), 0.005)


def bedroom(s):
    s.shell(wall=(0.90, 0.87, 0.81), floor=(0.62, 0.47, 0.32), boards=0.12, base=(0.84, 0.81, 0.76)); s.lamp(r=0.25); d = s.d; L = s.mat((0.90, 0.89, 0.86), 0.9, "cloth", 0.05); q = s.mat((0.55, 0.62, 0.70), 0.95, "cloth", 0.08); s.box(0.05, 1.10, 0.08, 0.32, 1.35, 3.45, s.mat(OAK, 0.5, "z"), 0.01); s.box(0.06, 1.09, 0.30, 0.48, 1.40, 3.42, L, 0.05); s.box(0.04, 1.13, 0.40, 0.55, 1.38, 2.75, q, 0.06); s.box(0.25, 0.85, 0.47, 0.60, 2.95, 3.35, L, 0.06); s.box(0.04, 1.12, 0.1, 0.92, 3.46, 3.54, s.mat(OAK, 0.5, "x"), 0.01)
    s.cabinet(1.22, 1.62, 0, 0.45, 3.15, 3.55, OAK, 1, 2, "x"); s.cyl(1.42, 0.45, 0.62, 3.35, 0.035, s.mat((0.80, 0.78, 0.74), 0.3)); s.cyl(1.42, 0.60, 0.78, 3.35, 0.11, s.mat((0.92, 0.88, 0.78), 0.8), 0.07); s.cabinet(1.95, 3.55, 0, 2.15, d - 0.55, d, (0.88, 0.86, 0.81), 4, 1, None); s.cabinet(3.10, 3.56, 0, 0.78, 1.0, 2.1, OAK, 2, 3, "x", "left"); s.box(3.52, 3.56, 0.95, 1.65, 1.25, 1.75, s.mat((0.52, 0.55, 0.56), 0.05), 0.004)
    s.picture(0.35, 1.35, 0.5, 0.4, (0.66, 0.55, 0.52)); s.box(1.30, 2.50, 0, 0.012, 1.4, 2.4, s.mat((0.66, 0.60, 0.55), 0.95, "cloth", 0.15), 0.003)


def child(s):
    s.shell(wall=(0.88, 0.90, 0.88), floor=(0.80, 0.66, 0.47), boards=0.12, base=(0.90, 0.88, 0.84)); s.lamp(r=0.27); d = s.d; O = BIRCH; s.table(1.55, 2.70, 0.72, d - 0.62, d - 0.04, O); s.shelf(1.55, 2.70, 1.10, 1.62, d - 0.28, d, O, 1, "books"); s.cabinet(2.32, 2.68, 0.02, 0.66, d - 0.58, d - 0.06, O, 1, 3, "x"); r = s.mat((0.72, 0.30, 0.22), 0.8)
    s.box(1.85, 2.25, 0.40, 0.46, d - 1.02, d - 0.62, r, 0.03); s.box(1.87, 2.23, 0.52, 0.86, d - 1.04, d - 1.00, r, 0.03); s.cyl(2.05, 0.08, 0.40, d - 0.82, 0.025, s.mat((0.3, 0.3, 0.3))); s.cyl(2.05, 0.02, 0.07, d - 0.82, 0.24, s.mat((0.3, 0.3, 0.3)))
    s.box(0.04, 1.02, 0.10, 0.34, 1.35, 3.45, s.mat(O, 0.5, "z"), 0.01); s.box(0.05, 1.01, 0.32, 0.46, 1.38, 3.43, s.mat((0.92, 0.91, 0.88), 0.9), 0.04); b = s.mat((0.36, 0.55, 0.66), 0.9, "cloth"); s.box(0.03, 1.05, 0.38, 0.54, 1.36, 2.8, b, 0.05); s.box(0.22, 0.82, 0.46, 0.58, 2.98, 3.36, s.mat((0.95, 0.90, 0.70), 0.9), 0.05)
    s.shelf(3.24, 3.57, 0, 1.15, 0.9, 2.5, O, 3, "boxes", face="right"); s.ball(3.40, 1.31, 1.25, 0.13, s.mat((0.30, 0.50, 0.66), 0.3)); s.cyl(3.40, 1.15, 1.20, 1.25, 0.08, s.mat((0.25, 0.22, 0.2)))
    for i, (x, y, c) in enumerate(((0.30, 1.35, (0.86, 0.70, 0.35)), (0.82, 1.42, (0.45, 0.66, 0.55)), (2.90, 1.40, (0.80, 0.50, 0.42)))):
        s.box(x, x + 0.42, y, y + 0.58, d - 0.004, d - 0.001, s.mat((0.94, 0.93, 0.90), 0.8), 0); s.cyl(x + 0.21, d - 0.007, d - 0.003, y + 0.34, 0.14, s.mat(c, 0.8), axis="z"); s.box(x + 0.06, x + 0.36, y + 0.06, y + 0.12, d - 0.007, d - 0.003, s.mat([q * 0.8 for q in c], 0.8), 0)
    s.box(1.25, 1.50, 0, 0.32, d - 0.50, d - 0.12, s.mat((0.75, 0.62, 0.30), 0.7), 0.02); s.ball(2.7, 0.11, 1.5, 0.11, s.mat((0.86, 0.86, 0.80), 0.5)); s.box(1.25, 2.6, 0, 0.012, 1.0, 2.1, s.mat((0.55, 0.68, 0.58), 0.95, "cloth", 0.15), 0.003)


def study(s):
    s.shell(wall=(0.86, 0.83, 0.76), floor=(0.55, 0.40, 0.27), boards=0.12); s.lamp(r=0.22); d = s.d; s.shelf(0.05, 1.05, 0, 2.05, d - 0.32, d - 0.01, WALNUT, 6, "books"); s.shelf(1.07, 2.07, 0, 2.05, d - 0.32, d - 0.01, WALNUT, 6, "books"); s.shelf(0.02, 0.30, 0, 1.70, 1.4, 2.9, WALNUT, 5, "books", face="left")
    s.table(2.75, 3.56, 0.72, 1.1, 2.5, OAK); s.box(3.30, 3.34, 0.85, 1.20, 1.50, 2.08, s.mat((0.04, 0.04, 0.045), 0.15), 0.004); s.box(3.22, 3.42, 0.72, 0.85, 1.74, 1.84, s.mat((0.1, 0.1, 0.1)), 0.004); s.box(2.95, 3.10, 0.72, 0.74, 1.55, 2.0, s.mat((0.75, 0.75, 0.74)), 0.004); k = s.mat((0.20, 0.21, 0.24), 0.8); s.box(2.20, 2.65, 0.42, 0.50, 1.58, 2.02, k, 0.03); s.box(2.16, 2.22, 0.55, 1.05, 1.60, 2.00, k, 0.03); s.cyl(2.42, 0.06, 0.42, 1.8, 0.03, k); s.cyl(2.42, 0.02, 0.07, 1.8, 0.27, k)
    s.cyl(3.35, 0.72, 0.75, 1.25, 0.08, k); s.cyl(3.35, 0.75, 1.10, 1.25, 0.012, k); s.box(2.3, 2.75, 0, 0.35, d - 0.42, d - 0.06, s.mat((0.70, 0.54, 0.36), 0.7), 0.004); s.box(2.36, 2.68, 0.35, 0.62, d - 0.40, d - 0.10, s.mat((0.76, 0.60, 0.42), 0.7), 0.004); s.picture(2.5, 1.35, 0.6, 0.45, (0.50, 0.52, 0.48))


def stairs(s):
    s.shell(wall=(0.90, 0.88, 0.82), floor=(0.62, 0.46, 0.31), boards=0.12); d = s.d; T, R = s.mat((0.60, 0.43, 0.28), 0.35, "x", 0.1), s.mat((0.88, 0.86, 0.80), 0.7); n = 11
    for i in range(n):
        x = 0.35 + i * 0.235; y = 0.21 * (i + 1); s.box(x, x + 0.27, y - 0.032, y, d - 0.95, d - 0.03, T, 0.004); s.box(x + 0.02, 3.6, y - 0.21, y - 0.03, d - 0.93, d - 0.03, R, 0.001)
    rail = s.mat((0.52, 0.36, 0.22), 0.3)
    for i in range(0, n, 1):
        x = 0.47 + i * 0.235; y = 0.21 * (i + 1); s.cyl(x, y, min(2.36, y + 0.78), d - 0.92, 0.011, s.mat((0.25, 0.23, 0.22), 0.4))
    a = s.box(0, 3.35, -0.025, 0.025, d - 0.95, d - 0.89, rail, 0.01); a.location = (0.40 + 1.32, d - 0.92, 0.95 + 1.12); a.rotation_euler = (0, -math.atan2(0.21, 0.235), 0); s.box(0.30, 0.38, 0, 1.10, d - 0.96, d - 0.88, rail, 0.01)
    s.door(0, "right", z=1.0, m=(0.70, 0.55, 0.38)); s.cabinet(0.02, 0.36, 0, 0.90, 1.0, 1.9, (0.84, 0.78, 0.66), 2, 1, "y", "right"); s.cyl(0.18, 0.90, 1.06, 1.35, 0.05, s.mat((0.46, 0.52, 0.56), 0.3), 0.035); s.picture(0, 1.25, 0.45, 0.36, (0.55, 0.6, 0.5), side="left", z=1.25); s.lamp(1.7, 1.5, 0.15)


def corridor(s):
    s.shell(wall=(0.88, 0.85, 0.78), floor=(0.58, 0.43, 0.29), boards=0.12); d = s.d; W = s.mat((0.88, 0.85, 0.78), 0.8, "spots", 0.03); s.box(0, 1.05, 0, s.h, 1.35, d, W, 0); s.box(2.60, s.w, 0, s.h, 1.35, d, W, 0); b = s.mat((0.45, 0.33, 0.22), 0.5)
    s.box(1.05, 1.062, 0, 0.06, 1.35, d, b, 0); s.box(2.588, 2.60, 0, 0.06, 1.35, d, b, 0); s.door(1.42, m=(0.62, 0.44, 0.28), glass=True); s.box(0.15, 0.90, 0.01, 2.0, 1.31, 1.35, s.mat((0.64, 0.46, 0.30), 0.4, "y"), 0.004); s.box(2.72, 3.47, 0.01, 2.0, 1.31, 1.35, s.mat((0.64, 0.46, 0.30), 0.4, "y"), 0.004); k = s.mat((0.72, 0.71, 0.68), 0.25); s.box(0.72, 0.84, 0.98, 1.0, 1.26, 1.29, k, 0.003); s.box(2.78, 2.90, 0.98, 1.0, 1.26, 1.29, k, 0.003)
    s.lamp(1.82, 2.3, 0.13); s.point(1.8, 2.1, 0.7, 9.0); s.box(1.10, 1.36, 0, 0.75, 2.2, 2.9, s.mat((0.72, 0.60, 0.44), 0.5, "y"), 0.005); s.plant(1.24, 0.75, 2.5, 0.3, n=12); s.box(1.35, 2.35, 0, 0.01, 1.6, 2.6, s.mat((0.50, 0.42, 0.38), 0.95, "cloth", 0.2), 0.002)


def washroom(s):
    s.shell(wall=(0.90, 0.91, 0.90), floor=(0.74, 0.73, 0.69), floor_grain="spots", base=(0.86, 0.85, 0.82)); s.lamp(1.8, 1.6, 0.18); d = s.d; w = s.mat((0.92, 0.92, 0.91), 0.25); s.cabinet(0.35, 1.45, 0, 0.72, d - 0.55, d, (0.88, 0.87, 0.84), 3, 1, None); s.box(0.33, 1.47, 0.72, 0.84, d - 0.58, d, w, 0.03); s.box(0.42, 1.38, 1.02, 1.82, d - 0.12, d - 0.10, s.mat((0.60, 0.64, 0.64), 0.04), 0.004); s.box(0.35, 1.45, 0.98, 1.86, d - 0.10, d, w, 0.01); s.cyl(0.9, 0.84, 1.0, d - 0.14, 0.014, s.mat((0.75, 0.75, 0.75), 0.15))
    s.box(1.72, 2.36, 0.05, 1.02, d - 0.62, d - 0.04, w, 0.03); s.cyl(2.04, d - 0.635, d - 0.60, 0.50, 0.20, s.mat((0.20, 0.21, 0.23), 0.1), axis="z"); s.box(1.72, 2.36, 0.04, 0.10, d - 0.66, d - 0.02, s.mat((0.70, 0.70, 0.69)), 0.01); s.shelf(1.70, 2.38, 1.35, 1.95, d - 0.32, d, WHITE, 2, "boxes"); s.door(2.62, m=(0.84, 0.80, 0.72)); t = s.mat((0.62, 0.74, 0.74), 0.95, "cloth", 0.15); s.box(0.02, 0.06, 0.85, 1.50, 1.7, 2.15, t, 0.015); s.cyl(0.05, 1.55, 2.4, 1.50, 0.01, s.mat((0.75, 0.75, 0.75), 0.2), axis="z")
    s.shelf(3.26, 3.57, 0, 1.7, 1.1, 2.0, WHITE, 5, "boxes", face="right"); s.box(0.15, 0.55, 0, 0.45, 1.1, 1.5, s.mat((0.85, 0.80, 0.66), 0.8, "cloth", 0.2), 0.03)


def office_ceiling(s):
    k = s.mat((0.72, 0.72, 0.70), 0.8)
    for i in range(1, 6):
        s.box(i * 0.6 - 0.006, i * 0.6 + 0.006, s.h - 0.003, s.h, 0, s.d, k, 0); s.box(0, s.w, s.h - 0.003, s.h, i * 0.6 - 0.006, i * 0.6 + 0.006, k, 0)


def desk(s, x0, x1, z0, z1, c=(0.80, 0.80, 0.78), screen=True, turn=1):
    s.box(x0, x1, 0.69, 0.72, z0, z1, s.mat(c, 0.4), 0.005); m = s.mat((0.62, 0.63, 0.63), 0.5); s.box(x0, x0 + 0.03, 0, 0.69, z0, z1, m, 0.003); s.box(x1 - 0.03, x1, 0, 0.69, z0, z1, m, 0.003); s.box(x1 - 0.42, x1 - 0.03, 0.05, 0.66, z0 + 0.05, z1 - 0.05, m, 0.004); b = s.mat((0.05, 0.05, 0.055), 0.2)
    if screen:
        x = x0 + (x1 - x0) * 0.40; z = (z0 + z1) / 2 + 0.12 * turn; s.box(x - 0.27, x + 0.27, 0.84, 1.17, z - 0.015, z + 0.015, b, 0.005); s.box(x - 0.03, x + 0.03, 0.72, 0.86, z + 0.01, z + 0.03, b, 0.002); s.box(x - 0.22, x + 0.22, 0.72, 0.735, z - 0.35 * turn - 0.07, z - 0.35 * turn + 0.07, s.mat((0.30, 0.30, 0.31)), 0.004)
    p = s.rng.uniform(0.0, 0.2); s.box(x1 - 0.36, x1 - 0.12, 0.72, 0.76 + p * 0.5, z0 + 0.15, z0 + 0.46, s.mat((0.88, 0.87, 0.83)), 0.004)


def ochair(s, x, z, turn=1):
    k = s.mat((0.26, 0.31, 0.40), 0.85); s.box(x - 0.23, x + 0.23, 0.42, 0.49, z - 0.22, z + 0.22, k, 0.03); s.box(x - 0.20, x + 0.20, 0.56, 0.92, z - 0.24 * turn - 0.02, z - 0.24 * turn + 0.02, k, 0.02); g = s.mat((0.2, 0.2, 0.2), 0.5); s.cyl(x, 0.07, 0.42, z, 0.025, g); s.cyl(x, 0.03, 0.07, z, 0.25, g)


def office_a(s):
    s.shell(wall=(0.90, 0.90, 0.87), floor=(0.52, 0.54, 0.56), floor_grain="cloth", base=(0.45, 0.46, 0.48), cornice=False); office_ceiling(s); d = s.d; s.tube(1.0, 1.4, 1.2, "z"); s.tube(2.7, 1.4, 1.2, "z"); s.tube(1.0, 2.9, 1.2, "z", power=22); s.tube(2.7, 2.9, 1.2, "z", power=22); s.shelf(0.05, 1.35, 0, 1.80, d - 0.38, d, (0.76, 0.76, 0.74), 5, "files"); s.cabinet(1.40, 2.30, 0, 1.80, d - 0.42, d, (0.78, 0.78, 0.75), 2, 2, None); s.door(2.65, m=(0.80, 0.79, 0.74))
    desk(s, 0.55, 1.75, 1.15, 1.80); desk(s, 1.80, 3.00, 1.15, 1.80); desk(s, 0.55, 1.75, 1.84, 2.50, turn=-1); desk(s, 1.80, 3.00, 1.84, 2.50, turn=-1); ochair(s, 1.0, 0.75); ochair(s, 2.35, 0.80); ochair(s, 1.1, 2.85, -1); ochair(s, 2.3, 2.85, -1); s.box(1.35, 2.35, 1.95, 2.0, d - 0.42, d - 0.05, s.mat((0.70, 0.55, 0.38)), 0.004)


def office_b(s):
    s.shell(wall=(0.86, 0.85, 0.80), floor=(0.60, 0.58, 0.52), floor_grain="spots", base=(0.40, 0.40, 0.40), cornice=False); office_ceiling(s); d = s.d; s.tube(1.8, 1.0, 1.2); s.tube(1.8, 2.5, 1.2); s.cabinet(0.05, 1.0, 0, 0.88, d - 0.42, d, (0.62, 0.66, 0.64), 2, 1, None); s.cabinet(0.05, 1.0, 0.89, 1.78, d - 0.42, d, (0.62, 0.66, 0.64), 2, 1, None, glass=1)
    s.box(1.20, 2.75, 0.95, 1.85, d - 0.03, d - 0.01, s.mat((0.66, 0.67, 0.67), 0.4), 0.003); s.box(1.23, 2.72, 0.98, 1.82, d - 0.034, d - 0.028, s.mat((0.95, 0.95, 0.94), 0.25), 0); s.box(2.90, 3.50, 0, 1.0, d - 0.65, d - 0.05, s.mat((0.80, 0.80, 0.77), 0.4), 0.02); s.box(2.94, 3.46, 1.0, 1.12, d - 0.62, d - 0.10, s.mat((0.42, 0.44, 0.46), 0.4), 0.02); desk(s, 1.25, 2.65, 1.5, 2.2, (0.66, 0.68, 0.64)); ochair(s, 1.85, 2.55, -1); s.plant(0.35, 0, 0.9, 1.0); s.shelf(3.24, 3.57, 0, 1.75, 0.8, 2.2, (0.66, 0.68, 0.66), 5, "files", face="right"); s.clock(2.2, 2.2, r=0.15)


def empty(s):
    s.shell(wall=(0.91, 0.90, 0.86), floor=(0.70, 0.54, 0.37), boards=0.15, base=(0.86, 0.84, 0.79)); d = s.d; s.cabinet(0.30, 1.95, 0.02, 2.05, d - 0.05, d, (0.88, 0.85, 0.78), 2, 1, None); s.door(2.45, m=(0.72, 0.58, 0.42)); s.cyl(1.8, s.h - 0.03, s.h, 1.8, 0.05, s.mat((0.92, 0.91, 0.88), 0.4)); s.point(1.8, s.h - 0.35, 1.8, 46); s.box(3.57, 3.6, 1.15, 1.27, 2.7, 2.78, s.mat((0.95, 0.95, 0.93)), 0.004); s.box(3.40, 3.60, 1.95, 2.25, 0.8, 1.6, s.mat((0.92, 0.92, 0.89), 0.4), 0.02)


def store(s):
    s.shell(wall=(0.80, 0.78, 0.72), floor=(0.55, 0.53, 0.49), floor_grain="spots", base=None); s.tube(1.8, 1.5, 0.6, power=30); d = s.d; M = (0.55, 0.58, 0.58); s.shelf(0.10, 1.75, 0.05, 1.95, d - 0.45, d - 0.02, M, 4, "boxes", back=False); s.shelf(1.80, 3.45, 0.05, 1.95, d - 0.45, d - 0.02, M, 4, "boxes", back=False); s.shelf(0.03, 0.42, 0.05, 1.6, 0.8, 2.6, M, 3, "boxes", face="left")
    r = s.rng
    for x, y, z, w, h in ((2.9, 0, 1.2, 0.5, 0.36), (2.95, 0.36, 1.25, 0.42, 0.30), (2.85, 0, 1.85, 0.55, 0.42), (2.25, 0, 2.3, 0.45, 0.30)):
        s.box(x, x + w, y, y + h, z, z + 0.45, s.mat([q * r.uniform(0.9, 1.08) for q in (0.72, 0.56, 0.38)], 0.7), 0.004); s.box(x + w / 2 - 0.03, x + w / 2 + 0.03, y + h - 0.002, y + h + 0.0015, z, z + 0.45, s.mat((0.82, 0.70, 0.50), 0.4), 0)
    s.box(1.2, 1.26, 0, 1.0, 2.3, 2.75, s.mat((0.62, 0.62, 0.60), 0.4), 0.004); s.box(1.30, 1.36, 0, 1.0, 2.3, 2.75, s.mat((0.62, 0.62, 0.60), 0.4), 0.004)


ROOMS = [living_new, living_old, kitchen_new, kitchen_old, tatami_a, tatami_b, bedroom, child, study, stairs, corridor, washroom, office_a, office_b, empty, store]


def develop(a, mean=0.47):
    """Linear light -> Gamma values 0-1: every room gets the same middle, what is brighter than its walls is held under 0.88, lamps are 1 (the shader makes them glow)."""
    from PIL import Image
    L = a[..., :3] @ np.array([0.30, 0.59, 0.11]); e = mean ** 2.2 / np.median(L[L < np.percentile(L, 96)]); t = np.power(np.maximum(a[..., :3] * e, 0), 1 / 2.2); y = np.where(t < 0.58, t, 0.58 + 0.30 * (1 - np.exp(-(t - 0.58) / 0.30))); hot = np.clip((L * e - 3.0) / 4.0, 0, 1)[..., None]
    y = y + (1.0 - y) * hot; return np.stack([np.asarray(Image.fromarray(y[..., c].astype(np.float32)).resize((CELL, CELL), Image.LANCZOS)) for c in range(3)], -1).clip(0, 1)


def rooms(only=None, draft=False, log=print):
    out = np.zeros((4 * CELL, 4 * CELL, 3), np.float32)
    for i, f in enumerate(ROOMS):
        if only and i not in only:
            continue
        s = Stage(h=2.6 if i in (12, 13) else 2.4, seed=i); f(s); a = develop(s.shoot(samples=24 if draft else 128)); out[(i // 4) * CELL:(i // 4 + 1) * CELL, (i % 4) * CELL:(i % 4 + 1) * CELL] = a; log("room", i, NAMES[i], "mean %.3f" % a.mean())
    return out


if __name__ == "__main__":
    from PIL import Image
    arg = dict((q[2:].split("=", 1) + [""])[:2] for q in sys.argv[1:]); a = rooms([int(q) for q in arg["only"].split(",")] if arg.get("only") else None, "draft" in arg)
    d = arg.get("out") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../Assets/Iwatsuki/Art/Textures/Bldg_WinRooms"); os.makedirs(d, exist_ok=True); Image.fromarray((a * 255 + 0.5).astype(np.uint8)).save(os.path.join(d, "Bldg_WinRooms_Color.png"), optimize=True)
