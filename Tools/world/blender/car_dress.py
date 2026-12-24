"""car_dress.py - small things that every parked and driving car of a Japanese street has and that break up its plain glass and roof (graphics round 2, P5;
DECISIONS FR-334): smoked rain visors over the door windows, black roof mouldings, rear wiper, inner mirror, inspection sticker and drive recorder
behind the windscreen, a folded silver sun shade on some parked cars. LOD0 only, no new material, no new draw. Called by streets_cars.Car.build()."""
import math

from mathutils import Matrix, Vector


def visors(c, SC):
    """Strip over the door windows, 5.5 cm deep, standing off the glass at its lower edge."""
    m = c.m
    for d0, d1, _ in c.sp["windows"]:
        if not any(a - 0.4 < (d0 + d1) / 2 < b for a, b in c.sp["doors"]) or d1 - d0 < 0.35:
            continue
        n = max(3, int(round((d1 - d0) / 0.16)))
        for sg in (1, -1):
            rows = []
            for i in range(n + 1):
                d = d0 + 0.012 + (d1 - d0 - 0.024) * i / n
                ring = {nm: (x, z) for nm, x, z in c.ring(d)[0]}
                zt = ring["I"][1] - 0.004
                e = min(1.0, min(i, n - i) / 1.0 + 0.45)                       # the ends run out towards the frame
                zb = max(zt - 0.058 * e, ring["H"][1] + 0.05)
                if zt - zb < 0.012:
                    rows.append(None)
                    continue
                rows.append((c.P(d, sg * (c.surf_x(d, zt) + 0.004), zt), c.P(d, sg * (c.surf_x(d, (zt + zb) / 2) + 0.015), (zt + zb) / 2),
                             c.P(d, sg * (c.surf_x(d, zb) + 0.019), zb), c.P(d, sg * (c.surf_x(d, zb) + 0.012), zb + 0.001)))
            for a, b in zip(rows, rows[1:]):
                if a and b:
                    for k in range(3):
                        m.poly([a[k], b[k], b[k + 1], a[k + 1]], SC.TRIM, out=(sg, 0, 0.3) if k < 2 else (0, 0, -1))


def roof_lines(c, SC):
    """The two black mouldings that cover the roof seams."""
    m = c.m
    a, b = c.sp["ws"][1] + 0.03, c.sp["rg"][0] - 0.03
    n = max(4, int((b - a) / 0.35))
    for sg in (1, -1):
        row = []
        for i in range(n + 1):
            d = a + (b - a) * i / n
            ring = {nm: (x, z) for nm, x, z in c.ring(d)[0]}
            (xk, zk), (xj, zj) = ring["K"], ring["J"]
            t = 0.35
            x, z = xk + (xj - xk) * t, zk + (zj - zk) * t
            row.append([c.P(d, sg * (x + o), z + 0.0035 - (zk - zj) / (xj - xk) * o) for o in (-0.007, 0.007)])
        for p, q in zip(row, row[1:]):
            m.poly([p[0], q[0], q[1], p[1]], SC.TRIM, out=(0, 0, 1))


def rear_wiper(c, SC):
    m = c.m
    d0, d1 = c.sp["rg"]
    d1 = min(d1, c.Lb - 0.004)
    z1 = max(c.top(d1), c.belt(d1) + 0.06)
    zt = c.top(d0)
    if zt - z1 < 0.15:
        return

    def at(z):                                                       # station of the rear glass at height z
        lo, hi = d0, d1
        for _ in range(24):
            mid = (lo + hi) / 2
            if c.top(mid) > z:
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2
    za, zb = z1 + 0.05, z1 + 0.10
    pa, pb = c.P(at(za), 0.0, za), c.P(at(zb), 0.0, zb)
    up = (pb - pa).normalized()
    n = Vector((0, up.z, -up.y))
    if n.y < 0:
        n = -n
    p0 = pa + n * 0.012
    m.cyl(p0 - n * 0.02, p0 + n * 0.012, 0.018, 8, SC.TRIM, cap1=True)
    a = p0 + n * 0.006
    b = p0 + Vector((-0.27, 0, 0)) + up * 0.035 + n * 0.004
    d = (b - a).normalized()
    R = Matrix((d, n.cross(d) * -1, n)).transposed()
    m.rbox((a + b) / 2, ((b - a).length, 0.014, 0.010), 0.002, SC.TRIM, R=R)
    mid = a + (b - a) * 0.72
    m.rbox(mid - n * 0.006 + up * 0.004, (0.30, 0.010, 0.012), 0.002, SC.TRIM, R=R)


def cabin_bits(c, SC):
    """Inner mirror, drive recorder, inspection sticker at the top of the windscreen; sun shade on parked cars."""
    m = c.m
    ws0, ws1 = c.sp["ws"]
    d = ws1 - 0.10
    z = c.top(d) - c.sp["crown"]
    y = c.Y(d)
    m.rbox((0.0, y + 0.085, z - 0.075), (0.235, 0.028, 0.062), 0.012, SC.TRIM)
    m.box((0.0, y + 0.06, z - 0.035), (0.018, 0.018, 0.06), SC.TRIM)
    m.rbox((0.11, y + 0.02, z - 0.055), (0.075, 0.045, 0.045), 0.010, SC.TRIM)               # drive recorder, left of the mirror
    q = d - 0.02
    zz = c.top(q) - c.sp["crown"]
    sl = (c.P(q, 0, zz) - c.P(q - 0.05, 0, c.top(q - 0.05) - c.sp["crown"])).normalized()
    n = Vector((0, -sl.z, sl.y))
    p = c.P(q, -0.045, zz) - n * 0.022 - sl * 0.03
    m.poly([p + Vector((-0.015, 0, 0)) - sl * 0.015, p + Vector((0.015, 0, 0)) - sl * 0.015, p + Vector((0.015, 0, 0)) + sl * 0.015,
            p + Vector((-0.015, 0, 0)) + sl * 0.015], SC.DET, [SC.uvr("clear", f=0.4)[:2]] * 4, out=n)
    if not c.o.get("shade"):
        return
    # accordion of silver foil behind the windscreen, 16 folds
    a, b = ws0 + 0.10, ws1 - 0.07
    k, w = 16, min(c.hw(b), c.hw(a)) - c.tum(b) - 0.14
    u0, v0, u1, v1 = SC.uvr("chrome", f=0.2)
    col = []
    for i in range(k + 1):
        x = -w + 2 * w * i / k
        dz = 0.045 + (0.018 if i % 2 else 0.0)
        col.append([c.P(s, x, c.top(s) - c.sp["crown"] * (0.25 + 0.75 * (abs(x) / w) ** 2) - dz) for s in (a, (a + b) / 2, b)])
    for i in range(k):
        g = v0 + (v1 - v0) * (0.25 if i % 2 else 0.7)
        for j in range(2):
            m.poly([col[i][j], col[i + 1][j], col[i + 1][j + 1], col[i][j + 1]], SC.DET, [((u0 + u1) / 2, g)] * 4, out=(0, -1, 0.6))


def dress(c, SC):
    """Everything for one full-detail car (SC = the streets_cars module)."""
    if c.lod or c.k == "taxi_ud":
        return
    k = c.k
    if k in ("kei_tall", "kei_height", "minivan", "kei_van"):
        visors(c, SC)
    if k != "kei_truck":
        roof_lines(c, SC)
        rear_wiper(c, SC)
    if type(c).__name__ != "RideCar" and k != "kei_truck":
        cabin_bits(c, SC)
