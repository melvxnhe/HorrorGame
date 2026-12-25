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
        # saddle clamp on the concrete, with its screw
        zc, cx, n = 0.105, W / 2 + 0.058, s(18, 6, 4)
        line = [(-0.034, 0.0), (-0.0205, 0.0)] + [(-0.0186 * math.cos(math.pi * i / n), 0.0125 + 0.0186 * math.sin(math.pi * i / n)) for i in range(n + 1)] + [(0.0205, 0.0), (0.034, 0.0)]
        q.add("clamp", G.box((0.074, 0.028, 0.024), (cx, y - 0.0325, zc), 0.002, s(3, 1, 0), "galv"))
        q.add("strap", G.loft([[(cx + u, y - 0.018 - v - h, zc + z) for z, h in ((-0.010, 0), (0.010, 0), (0.010, 0.0016), (-0.010, 0.0016))] for u, v in line], "galv"))
        if q.upto(0):
            q.add("strap_screw", G.bolt(0.005, "pan", True, q.hi, mat="stainless").array([at((cx + u, y - 0.0196, zc), (0, -1, 0), spin=a) for u, a in ((-0.028, 20), (0.028, 65))], share=True))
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


def plate(d, mm, font):
    """Name plate: black print on bare aluminium (invented)."""
    ink = (28, 27, 26, 255)
    d.rectangle((mm(4), mm(3), mm(146), mm(43)), outline=ink, width=mm(0.35))
    d.text((mm(9), mm(6)), "屋外用配線キャビネット", font=font(7.4), fill=ink)
    for i, (a, b) in enumerate((("形　式", "SK-70A"), ("定　格", "100/200V  60A  50Hz"), ("製造番号", "1104-0837"))):
        z = 17.0 + i * 8.2
        d.line((mm(4), mm(z - 0.6), mm(146), mm(z - 0.6)), fill=ink, width=mm(0.25))
        d.text((mm(9), mm(z + 0.9)), a, font=font(5.0, False), fill=ink)
        d.text((mm(42), mm(z + 0.9)), b, font=font(5.2, False), fill=ink)
    d.line((mm(38), mm(16.4), mm(38), mm(43)), fill=ink, width=mm(0.25))


def danger(d, mm, font):
    """Warning film."""
    d.rounded_rectangle((0, 0, mm(90) - 1, mm(120) - 1), mm(4), fill=(243, 199, 28, 255))
    d.polygon([(mm(45), mm(10)), (mm(80), mm(70)), (mm(10), mm(70))], fill=(22, 21, 20, 255))
    d.polygon([(mm(45), mm(18.5)), (mm(72.5), mm(65.8)), (mm(17.5), mm(65.8))], fill=(243, 199, 28, 255))
    d.polygon([(mm(x), mm(y)) for x, y in ((49.5, 28), (37, 48), (44.5, 48), (39.5, 61.5), (54, 43), (46.5, 43), (53, 28))], fill=(22, 21, 20, 255))
    d.text((mm(45), mm(84.5)), "危　険", font=font(16.5), fill=(178, 26, 22, 255), anchor="mm")
    d.text((mm(45), mm(105)), "さわるな", font=font(12.5), fill=(22, 21, 20, 255), anchor="mm")


def checked(d, mm, font):
    d.rounded_rectangle((0, 0, mm(46) - 1, mm(30) - 1), mm(1.5), fill=(236, 238, 230, 255))
    d.rectangle((0, 0, mm(46), mm(9.5)), fill=(38, 112, 70, 255))
    d.text((mm(23), mm(4.8)), "点 検 済", font=font(6.2), fill=(240, 242, 235, 255), anchor="mm")
    d.text((mm(23), mm(15.5)), "令和 5 年 10 月", font=font(4.6, False), fill=(30, 30, 30, 255), anchor="mm")
    d.text((mm(23), mm(23.5)), "次回  令和 8 年", font=font(4.0, False), fill=(30, 30, 30, 255), anchor="mm")


def bill(d, mm, font):
    d.rectangle((0, 0, mm(105), mm(74)), fill=(232, 230, 222, 255))
    d.text((mm(52), mm(18)), "お知らせ", font=font(13), fill=(30, 52, 120, 255), anchor="mm")
    for i in range(6):
        d.line((mm(9), mm(33 + i * 6), mm(96 - (i * 13) % 31), mm(33 + i * 6)), fill=(70, 70, 74, 255), width=mm(1.1))


HAND = (W / 2 - LIP - 0.052, FY, 0.79)                                           # where hands reach
STACK = [
    # what it is made of
    L.enamel("paint", (0.565, 0.57, 0.52), gloss=0.60, age=0.55),
    L.zinc("galv", age=0.55), L.metal("stainless", "stainless", age=0.3), L.metal("alu", "aluminium", brush=(1, 0, 0)), L.metal("zinc", "zinc_cast", age=0.5), L.metal("chrome", "chrome"),
    L.rubber("rubber"), L.concrete("concrete", kind="old", worn=0.40, age=0.55), L.plastic("plastic", (0.42, 0.43, 0.44)), L.plastic("green", (0.16, 0.36, 0.20), age=0.6), L.plain("dark", (0.035, 0.034, 0.032), 0.1),
    # prints
    L.sign(A.label(0.150, 0.046, plate), (-0.02, FY - 0.0035, 1.150), 0.150, 0.046, gloss=0.42, on="alu"),
    L.sticker(A.label(0.105, 0.074, bill), (0.10, FY - 0.002, 0.645), 0.105, 0.074, turn=-2, torn=0.72, age=0.9, bleach=0.7, on="paint", seed=4),
    L.sticker(A.label(0.090, 0.120, danger), (-0.02, FY - 0.002, 0.985), 0.090, 0.120, turn=0.6, age=0.5, bleach=0.35, lift="br", on="paint"),
    L.sticker(A.label(0.046, 0.030, checked), (0.215, FY - 0.002, 1.150), 0.046, 0.030, turn=1.5, age=0.25, bleach=0.15, on="paint", seed=2),
    # what happened to it, in this order
    L.dents("paint", [((0.16, FY, 0.47), 0.07, 0.0020), ((-0.35, -0.02, 0.62), 0.09, 0.0028), ((-0.12, FY, 0.30), 0.035, 0.0010)]),
    L.chips("paint", amount=0.45, where=lambda s: s.spot((W / 2 - LIP, FY, 0.77), 0.16)), L.rust("paint", 0.30), L.rust("stainless", 0.12, 0.1, seed=3),
    L.scratches("paint", 160), L.scratches("paint", 40, 0.07, 0.0005, (1, 0, -0.3), 25, where=lambda s: s.spot(HAND, 0.18), seed=5),
    L.grime(0.45), L.rain(strength=0.5), L.streaks("rust", n=260, strength=0.55), L.streaks("crack", (0.78, 0.77, 0.73), n=60, length=0.08, on="concrete"),
    L.touch([((HAND[0], FY - 0.012, 0.76), 0.055)], "zinc"), L.fingers(HAND, 0.06, 0.5),
    L.splash(0.32, 0.55), L.moss(0.35, "concrete", 0.10), L.tide("paint", 0.35), L.dust(0.5), L.corners(0.3),
]

if __name__ == "__main__":
    a = sys.argv[1:]
    size = int(a[a.index("--size") + 1]) if "--size" in a else 2048
    out = a[a.index("--out") + 1] if "--out" in a else "/tmp/assetlib_example"
    r = A.make("Prop_SampleCabinet", "sample", cabinet, STACK, size, out=out)
    if "--no-pictures" not in a:
        sh = {"view_5m": ((2.4, -4.4, 1.6), (0.1, 0, 0.72), 40), "view_1m5": ((0.72, -1.55, 1.30), (0.05, -0.1, 0.70), 50),
              "view_0m5_door": ((0.33, -0.64, 1.02), (0.12, FY, 0.93), 50), "view_0m5_foot": ((0.52, -0.66, 0.36), (0.24, -0.1, 0.17), 50),
              "view_0m5_top": ((-0.50, -0.56, 1.50), (-0.14, -0.08, 1.20), 50)}
        if "--shots" in a:
            sh = {k: v for k, v in sh.items() if any(x in k for x in a[a.index("--shots") + 1].split(","))}
        A.preview(r, out, sh, (1600, 900) if "--fast" not in a else (960, 540), 48 if "--fast" not in a else 24)
