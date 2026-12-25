"""assetlib_example.py - the sample to copy from: an outdoor electricity cabinet, made completely with assetlib.py (read its manual first).

  nice -n 10 /home/user/bpyvenv/bin/python Tools/world/blender/assetlib_example.py [--size 2048] [--fast] [--no-pictures] [--out /tmp/assetlib_example]

Nothing goes into Assets. A real family writes the same way, with out=None (then textures, FBX and registry go to their places in the project).
Order of work: 1 build(q) = the shape, once for all levels; 2 STACK = what it is made of and what happened to it; 3 pictures at 0.5 m, 1.5 m, 5 m; again.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import assetlib as A  # noqa: E402
from assetlib import G, L, at  # noqa: E402

W, D = 0.70, 0.36                    # cabinet, metres
Z0, Z1 = 0.215, 1.265                # sheet box from / to
FY = -D / 2                          # its front
LIP = 0.024                          # sheet edge round the door
DW, DH, DZ = W - 2 * LIP - 0.006, Z1 - Z0 - 2 * LIP - 0.006, (Z0 + Z1) / 2


def cabinet(q):
    """The shape. q.hi: the high-poly (screws with slots, welds, real sheet edges); q.lod 0, 1, 2: what the game draws."""
    s = q.seg
    # ---- concrete foot, cast in a form: chamfered top edge
    foot = G.box((0.82, 0.48, 0.20), (0, 0, 0.06), mat="concrete").bevel(0.014, s(1, 1, 1, 0), where=lambda c, d: c[:, 2] > 0.15).bevel(0.0025, s(3, 0))
    q.add("foot", foot.texels(0.85).drop(lambda c, n: n[:, 2] < -0.9))
    # ---- channel frame between foot and sheet
    q.add("base", G.box((W - 0.012, D - 0.02, 0.058), (0, 0, 0.187), 0.003, s(3, 1, 0), "galv").drop(lambda c, n: abs(n[:, 2]) > 0.9).texels(0.8))
    if q.upto(1):
        tabs = [(x, FY + 0.012 - 0.024, 0.163) for x in (-0.27, 0.27)]
        for x, y, z in tabs:
            q.add("tab", G.box((0.06, 0.05, 0.006), (x, y, z), 0.0012, s(2, 1, 0), "galv"))
            q.add("anchor", G.bolt(0.012, "nut", q.upto(0), q.hi, 0.012, "galv").tf(at((x, y - 0.002, z + 0.003), spin=17 if x > 0 else 41)))
    # ---- sheet box: a pan with an opening in front, the door stands in it
    r = 0.0035
    t = 0.0016
    side = [(0.0, D)] + G.arc((0.0, r), (r, 0.0), (0, 0), s(5, 2, 1, 0) or 1) + [(LIP - 0.001, 0.0), (LIP, 0.001), (LIP, 0.016), (LIP - 0.009, 0.016)]
    box = G.pan(W, Z1 - Z0, side if q.upto(1) else [(0, D), (0, 0)], 0.0045, s(5, 2, 1, 0), close=(True, q.lod > 1)).move(0, FY, DZ)
    q.add("body", box.texels(0.45, lambda c, n: (n[:, 1] > 0.9) | (n[:, 2] < -0.9)))
    if q.upto(1):
        # dark inside behind the gap, and the rubber that lies in it
        q.add("gasket", G.frame(W - 2 * LIP + 0.018, Z1 - Z0 - 2 * LIP + 0.018, 0.017, 0.006, 0.0022, s(5, 1, 0) or 1, mat="rubber").move(0, FY + 0.0100, DZ).drop(lambda c, n: n[:, 1] > 0.9))
    # ---- door: folded sheet, two pressed fields, louvres
    door = [(0.0, 0.017)] + G.arc((0.0, r), (r, 0.0), (0, 0), s(5, 2, 1, 0) or 1)
    if q.upto(1):
        q.add("door", G.pan(DW, DH, door, 0.004, s(5, 2, 0)).move(0, FY - 0.002, DZ))
    lou = [(x, FY - 0.002, 0.345 + i * 0.030) for i in range(7) for x in (-0.125, 0.125)]
    if q.upto(0):
        q.add("louvre", G.louvre(0.19, 0.019, 0.0075, q.hi).array(lou))
    # ---- rain roof: slopes to the front, edges folded down, drip lip
    rw, rd = W + 0.056, D + 0.075
    k = s(4, 2, 1, 1)
    roof = [(0.0, 0.040)] + G.arc((0.0, 0.004), (0.004, 0.0), (0, 0), k)
    lid = G.pan(rw, rd, roof, 0.006, s(4, 2, 1, 0), "paint", close=(False, True)).rot("x", -90)
    lid = G.Piece.join([lid, G.pan(rw, rd, [(0.0, 0.040), (0.0016, 0.040), (0.0016, 0.004)], 0.006, s(4, 2, 1, 0), "paint", close=(False, True)).rot("x", -90).flip().texels(0.5)]) if q.upto(1) else lid
    lid = lid.bend(lambda c: c + [0, 0, 1] * ((c[:, 1:2] + rd / 2) * 0.035 + 0.006 * (1 - (2 * c[:, 0:1] / rw) ** 2) * (c[:, 2:3] > -0.02)))
    q.add("roof", lid.move(0, FY + D / 2 - 0.018, Z1 + 0.018))
    if q.hi:
        q.add("body", G.weld([(-W / 2 + 0.002, FY + 0.012, Z0 + 0.0), (-W / 2 + 0.002, D / 2, Z0)], 0.004, 0.0012, normal=(-1, 0, -0.6), mat="paint"))
    # ---- hinges with their flaps and screws
    for z in (0.40, 0.74, 1.08) if q.upto(1) else ():
        x = -W / 2 + LIP + 0.003
        q.add("hinge", G.hinge(0.085, 0.0065, 3, 0.021, q.hi, mat="stainless").move(x, FY - 0.0085, z))
        for sx in (-1, 1):
            for dz in (-0.027, 0.027):
                q.add("hinge_screw", G.bolt(0.005, "pan", False, q.hi, mat="stainless").tf(at((x + sx * 0.0155, FY - 0.0052, z + dz), (0, -1, 0), spin=(z * 977 + dz * 3000 + sx * 31) % 90)) if q.upto(0) else None)
    # ---- lift-and-turn handle: cast plate, trough, lever, lock
    hx, hz = W / 2 - LIP - 0.052, 0.77
    n = s(10, 4, 2)
    if q.upto(1):
        e = s(4, 2, 1)
        plate = [(0.0, 0.0)] + G.arc((0.0, -0.0045), (0.0035, -0.008), (0.0, -0.008), e)[0:] + [(0.0065, -0.008), (0.0075, -0.0072), (0.0085, -0.0028)]
        q.add("handle", G.pan(0.044, 0.178, plate, 0.0219, n, "zinc").move(hx, FY - 0.002, hz))
        lev = [(0.0, 0.004)] + G.arc((0.0, -0.0010), (0.0045, -0.0055), (0.0, -0.0055), e)
        L = G.pan(0.0215, 0.118, lev, 0.0105, n, "zinc").bend(lambda c: c - [0, 1, 0] * (0.004 * ((0.059 - c[:, 2:3]) / 0.118).clip(0, 1) ** 2))
        q.add("lever", L.move(hx, FY - 0.0075, hz + 0.017))
        cyl = [(0.0098, 0.0), (0.0098, 0.0075), (0.0090, 0.0083), (0.0076, 0.0083)] + ([(0.0074, 0.0075), (0.0, 0.0075)] if q.hi else [(0.0, 0.0083)])
        lock = G.lathe(cyl, s(40, 14, 8), "chrome")
        q.add("lock", lock.tf(at((hx, FY - 0.0048, hz - 0.066), (0, -1, 0))))
        if q.hi:
            q.add("lock", G.box((0.0016, 0.004, 0.0078), (hx, FY - 0.0118, hz - 0.066), mat="dark"))
    # ---- name plate with rivets (the print comes from STACK)
    if q.upto(0):
        q.add("plate", G.box((0.150, 0.0012, 0.046), (-0.02, FY - 0.0027, 1.150), 0.0004, s(2, 0), "alu").texels(1.5, lambda c, n: n[:, 1] < -0.5))
        for sx in (-1, 1):
            q.add("rivet", G.bolt(0.0032, "rivet", False, q.hi, mat="alu").tf(at((-0.02 + sx * 0.069, FY - 0.0033, 1.150), (0, -1, 0))))
    # ---- steel conduit into the side, with bushing, lock nut and saddle; a grey plastic one into the bottom
    y = 0.03
    P = [(W / 2 + 0.058, y, -0.04), (W / 2 + 0.058, y, 0.50), (W / 2 - 0.004, y, 0.50)]
    q.add("conduit", G.pipe(P, 0.0168, s(40, 12, 8, 6), 0.045, s(16, 5, 3, 2), "galv", caps=(False, False)))
    if q.upto(1):
        q.add("bush", G.lathe([(0.0168, 0.0), (0.0255, 0.0), (0.0265, 0.001), (0.0265, 0.011), (0.0255, 0.012), (0.0205, 0.0125), (0.0205, 0.026), (0.0195, 0.027), (0.0168, 0.027)],
                              s(48, 14, 8), "galv").tf(at((W / 2 + 0.0002, y, 0.50), (1, 0, 0))))
        zc = 0.115
        strap = [(-0.030, 0), (-0.019, 0.0), (-0.0178, 0.003)] + [(-0.0186 * math.cos(a), 0.0145 + 0.0186 * math.sin(a)) for a in [math.pi * i / s(16, 6, 4) for i in range(s(16, 6, 4) + 1)]] + [(0.0178, 0.003), (0.019, 0.0), (0.030, 0)]
        a = G.sweep(G.rect(0.020, 0.0016), [(W / 2 + 0.058 + u, y - v, zc) for u, v in strap], "galv", up=(0, 0, 1)) if False else None
        ring = [[(W / 2 + 0.058 + u, y + 0.0145 - v - h, zc + z) for z, h in ((-0.010, 0), (0.010, 0), (0.010, 0.0016), (-0.010, 0.0016))] for u, v in strap]
        a = G.loft(ring, "galv")
        del a
    F = [(-0.215, 0.05, 0.15)] + [(-0.215, 0.05, 0.19)]
    q.add("flex", G.pipe(F, 0.02, s(24, 8, 6, 4), mat="plastic"))
    # ---- earth wire: green, leaves the frame by a lug and goes into the ground beside the foot
    if q.upto(1):
        w = [(-W / 2 - 0.004, -0.02, 0.187), (-W / 2 - 0.03, -0.022, 0.190), (-0.418, -0.03, 0.176), (-0.4255, -0.035, 0.145), (-0.427, -0.045, 0.07), (-0.432, -0.05, -0.02)]
        q.add("earth", G.pipe(G.fillet(w, 0.02, s(6, 2, 1)), 0.0042, s(16, 6, 4), mat="green"))
        q.add("lug", G.bolt(0.008, "hex", True, q.hi, mat="stainless").tf(at((-W / 2 + 0.006, -0.02, 0.187), (-1, 0, 0), spin=12)))
    # ---- roof screws, body screws at the side
    if q.upto(0):
        for x in (-0.30, 0.0, 0.30):
            q.add("roof_screw", G.bolt(0.006, "hex", True, q.hi, mat="stainless").tf(at((x, FY + D / 2 - 0.018 - rd / 2, Z1 - 0.001), (0, -1, 0), spin=x * 100)))


STACK = [
    L.enamel("paint", (0.60, 0.61, 0.565), gloss=0.60, age=0.55),
    L.zinc("galv", age=0.55), L.metal("stainless", "stainless", age=0.3), L.metal("alu", "aluminium", brush=(1, 0, 0)), L.metal("zinc", "zinc_cast", age=0.5), L.metal("chrome", "chrome"),
    L.rubber("rubber"), L.concrete("concrete", worn=0.45), L.plastic("plastic", (0.42, 0.43, 0.44)), L.plastic("green", (0.16, 0.36, 0.20), age=0.6), L.plain("dark", (0.035, 0.034, 0.032), 0.1),
    L.dents("paint", [((0.20, FY, 0.47), 0.07, 0.0022), ((-0.35, -0.02, 0.62), 0.09, 0.003), ((-0.10, FY, 0.30), 0.035, 0.0012)]),
    L.chips("paint", amount=0.42), L.rust("paint", 0.30), L.streaks("rust"),
    L.scratches("paint", 260), L.rain(strength=0.5), L.splash(0.32), L.dust(0.5), L.corners(0.3),
]

if __name__ == "__main__":
    a = sys.argv[1:]
    size = int(a[a.index("--size") + 1]) if "--size" in a else 2048
    out = a[a.index("--out") + 1] if "--out" in a else "/tmp/assetlib_example"
    r = A.make("Prop_SampleCabinet", "sample", cabinet, STACK, size, out=out)
    if "--no-pictures" not in a:
        A.preview(r, out, {"view_5m": ((2.2, -4.5, 1.6), (0, 0, 0.75), 40), "view_1m5": ((0.75, -1.45, 1.35), (0.02, -0.1, 0.72), 50),
                           "view_0m5_door": ((0.30, -0.62, 1.02), (0.12, FY, 0.92), 50), "view_0m5_foot": ((0.45, -0.72, 0.42), (0.18, -0.1, 0.22), 50),
                           "view_0m5_top": ((-0.45, -0.60, 1.52), (-0.12, -0.05, 1.22), 50)}, (1600, 900) if "--fast" not in a else (960, 540), 40)
