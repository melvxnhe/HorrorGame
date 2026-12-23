"""make_icons.py - the phone's UI sprites (owner: phone, PLAN C3; redrawn for FR-372). Our own shapes, drawn here; no icon font, no
brand marks (rule 5, RP R2-R4).

    /home/user/bpyvenv/bin/python Tools/game/clips/make_icons.py [out dir]

Writes PNGs to Assets/Game/Art/Phone/Icons/ at two pixels per canvas unit (sharp up to 4K), drawn at 4x that size and reduced with a
box filter; deterministic. White-on-transparent glyphs are tinted at run time by the uGUI Image colour; ph_frame, ph_glare and
ph_app_* carry their own colours. Import settings (pixels per unit 200, 9-slice borders) are set by Game.EditorTools.PhoneImportRules.
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(REPO, "Assets", "Game", "Art", "Phone", "Icons")
K = 4
W = (255, 255, 255, 255)
CLEAR = (0, 0, 0, 0)


class Pen:
    """A square drawing of n x n pixels in coordinates 0..100, K times oversampled, strokes with round ends."""

    def __init__(self, n, bg=CLEAR):
        self.n, self.s = n, n * K
        self.im = Image.new("RGBA", (self.s, self.s), bg)
        self.d = ImageDraw.Draw(self.im)

    def p(self, v):
        return v * self.s / 100.0

    def pts(self, pts):
        return [(self.p(x), self.p(y)) for x, y in pts]

    def line(self, pts, w, col=W, closed=False):
        q = self.pts(pts)
        if closed:
            q = q + [q[0]]
        r = self.p(w) / 2
        for a, b in zip(q, q[1:]):
            dx, dy = b[0] - a[0], b[1] - a[1]
            ln = math.hypot(dx, dy) or 1.0
            nx, ny = -dy / ln * r, dx / ln * r
            self.d.polygon([(a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny), (b[0] - nx, b[1] - ny), (a[0] - nx, a[1] - ny)], fill=col)
        for x, y in q:
            self.d.ellipse([x - r, y - r, x + r, y + r], fill=col)

    def poly(self, pts, col=W):
        self.d.polygon(self.pts(pts), fill=col)

    def disc(self, x, y, r, col=W):
        x, y, r = self.p(x), self.p(y), self.p(r)
        self.d.ellipse([x - r, y - r, x + r, y + r], fill=col)

    def ring(self, x, y, r, w, col=W, a0=0, a1=360):
        n = max(8, int((a1 - a0) / 3))
        self.line([(x + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), y + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)], w, col)

    def rect(self, x0, y0, x1, y1, r=0, col=W):
        self.d.rounded_rectangle([self.p(x0), self.p(y0), self.p(x1), self.p(y1)], radius=self.p(r), fill=col)

    def frame(self, x0, y0, x1, y1, r, w, col=W):
        self.d.rounded_rectangle([self.p(x0), self.p(y0), self.p(x1), self.p(y1)], radius=self.p(r), outline=col, width=int(round(self.p(w))))

    def out(self):
        return self.im.resize((self.n, self.n), Image.BOX)

    def save(self, name):
        self.out().save(os.path.join(OUT, name + ".png"))


def rounded(n, r, name):
    im = Image.new("RGBA", (n * K, n * K), (255, 255, 255, 0))
    ImageDraw.Draw(im).rounded_rectangle([0, 0, n * K - 1, n * K - 1], radius=r * K, fill=W)
    im.resize((n, n), Image.BOX).save(os.path.join(OUT, name + ".png"))


# ---------------------------------------------------------------------------------------------------------------- the device
def sdf_round_rect(n, m, r):
    """Signed distance (px, negative inside) to a rounded square of size n - 2m in an n x n picture; also the outward normal."""
    y, x = np.mgrid[0:n, 0:n].astype(np.float64) + 0.5
    h = n / 2.0 - m
    qx, qy = np.abs(x - n / 2.0) - (h - r), np.abs(y - n / 2.0) - (h - r)
    ax, ay = np.maximum(qx, 0), np.maximum(qy, 0)
    d = np.hypot(ax, ay) + np.minimum(np.maximum(qx, qy), 0) - r
    nx = np.where(qx > qy, 1.0, 0.0)
    ny = 1.0 - nx
    ln = np.hypot(ax, ay)
    corner = (qx > 0) & (qy > 0)
    nx = np.where(corner, ax / np.maximum(ln, 1e-6), nx) * np.sign(x - n / 2.0)
    ny = np.where(corner, ay / np.maximum(ln, 1e-6), ny) * np.sign(y - n / 2.0)
    return d, nx, ny


def device_frame(n=256, r=124, w=9.0):
    """The aluminium band seen from the front: a rounded edge, so its shade runs across the thickness (bright chamfer outside, a dark
    line where the glass begins) and with the side the light falls on (upper left). 9-slice safe: along a side nothing changes."""
    q = 3
    d, nx, ny = sdf_round_rect(n * q, 0, r * q)
    t = np.clip(-d / (w * q), 0, 1)                                  # 0 at the outer edge, 1 at the glass
    light = 0.5 + 0.5 * np.clip(-0.55 * nx - 0.83 * ny, -1, 1)       # 1 = facing the light
    ridge = np.exp(-((t - 0.22) / 0.16) ** 2)
    v = 0.20 + 0.16 * light + ridge * (0.16 + 0.40 * light) - 0.18 * np.clip((t - 0.7) / 0.3, 0, 1)
    a = np.clip(0.5 - d, 0, 1) * np.clip(0.5 + (d + w * q), 0, 1)
    rgb = np.stack([v * 0.985, v * 0.99, v * 1.01], -1)
    out = np.dstack([np.clip(rgb, 0, 1), a])
    pre = out.copy(); pre[..., :3] *= out[..., 3:]
    small = pre.reshape(n, q, n, q, 4).mean((1, 3))
    al = np.maximum(small[..., 3:], 1e-6)
    res = np.dstack([small[..., :3] / al, small[..., 3]])
    Image.fromarray((np.clip(res, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA").save(os.path.join(OUT, "ph_frame.png"))


def shadow(n=256, margin=56, r=100):
    d, _, _ = sdf_round_rect(n, margin, r - 30)
    a = np.clip(1 - (d + 10) / (margin + 6), 0, 1)
    a = a * a * (3 - 2 * a)
    im = np.zeros((n, n, 4)); im[..., 3] = a
    Image.fromarray((im * 255 + 0.5).astype(np.uint8), "RGBA").save(os.path.join(OUT, "ph_shadow.png"))


def glare(w=208, h=460):
    """What a glass front shows of the sky above the street: one wide soft band and a narrow one beside it, falling to the right,
    strongest at the top, gone at half height. Shown at a few per cent (PhoneUiBuilder)."""
    y, x = np.mgrid[0:h, 0:w].astype(np.float64)
    u = (x / w) + (y / h) * 1.15                                     # lines of equal u run down to the left
    def band(c, half, soft):
        return np.clip((half + soft - np.abs(u - c)) / soft, 0, 1)
    a = 0.62 * band(0.30, 0.26, 0.05) + 1.0 * band(0.76, 0.07, 0.03) * 0.8
    a *= np.clip(1 - (y / h) / 0.72, 0, 1) ** 0.8
    rng = np.random.default_rng(7)
    a = np.clip(a + rng.uniform(-0.5, 0.5, a.shape) / 255, 0, 1)
    im = np.ones((h, w, 4)); im[..., 3] = a
    Image.fromarray((im * 255 + 0.5).astype(np.uint8), "RGBA").save(os.path.join(OUT, "ph_glare.png"))


def shade(w=8, h=256):
    """A soft edge: opaque at the bottom, nothing at the top (behind text on pictures; turned over for the top)."""
    t = (np.arange(h) + 0.5) / h
    a = (t * t * (3 - 2 * t))[:, None] * np.ones((1, w))
    im = np.ones((h, w, 4)); im[..., 3] = a
    Image.fromarray((im * 255 + 0.5).astype(np.uint8), "RGBA").save(os.path.join(OUT, "ph_shade.png"))


# ---------------------------------------------------------------------------------------------------------------- glyphs
def heart_pts(scale, cy=48.0):
    r = []
    for i in range(0, 360, 4):
        t = math.radians(i)
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        r.append((50 + x * scale, cy - y * scale))
    return r


def bubble_pts(cx=50, cy=46, rx=38, ry=32):
    """A round speech bubble with its tail at the lower left, one outline."""
    r = []
    for i in range(0, 361, 5):
        a = 128 + i * 338 / 360.0                                     # leaves a gap at the lower left
        r.append((cx + rx * math.cos(math.radians(a)), cy + ry * math.sin(math.radians(a))))
    return r + [(20, 87)]


def glyphs():
    p = Pen(128); p.disc(50, 50, 50); p.save("ph_circle")
    p = Pen(128); p.ring(50, 50, 44, 11); p.save("ph_ring")
    p = Pen(128); p.poly(heart_pts(2.75, 47)); p.save("ph_heart")
    p = Pen(128); p.poly(heart_pts(2.75, 47)); p.poly(heart_pts(2.2, 46.2), CLEAR); p.save("ph_heart_outline")
    p = Pen(128); q = bubble_pts(); p.line(q, 7.5, closed=True); [p.disc(x, 46, 4.6) for x in (34, 50, 66)]; p.save("ph_comment")
    p = Pen(128); q = [(89, 13), (62, 88), (45, 56), (12, 40)]; p.line(q, 7.5, closed=True); p.line([(45, 56), (87, 15)], 7.5); p.save("ph_share")
    p = Pen(128)                                                     # a map pin: round head running out into a point
    head = [(50 + 33 * math.cos(math.radians(a)), 38 + 33 * math.sin(math.radians(a))) for a in range(150, 391, 6)]
    p.poly(head + [(50, 97)]); p.disc(50, 38, 12.5, CLEAR); p.save("ph_pin")
    p = Pen(128); p.line([(62, 18), (32, 50), (62, 82)], 11); p.save("ph_back")
    p = Pen(128); q = [(31, 19), (80, 50), (31, 81)]; p.poly(q); p.line(q, 9, closed=True); p.save("ph_play")
    p = Pen(128); q = [(50, 10), (75, 84), (50, 70), (25, 84)]; p.poly(q); p.line(q, 4, closed=True); p.save("ph_north")
    p = Pen(128); p.ring(42, 42, 27, 9); p.line([(63, 63), (86, 86)], 11); p.save("ph_search")
    p = Pen(128); p.line([(20, 52), (42, 74), (82, 28)], 11); p.save("ph_check")


def cone(n, name, deg=60):
    """Heading cone: a wedge pointing up from the centre, fading out with distance."""
    y, x = np.mgrid[0:n * K, 0:n * K].astype(np.float64)
    c = n * K / 2.0
    dx, dy = x + 0.5 - c, c - (y + 0.5)
    r = np.hypot(dx, dy)
    a = np.abs(np.degrees(np.arctan2(dx, dy)))
    al = np.clip(1.1 * (1 - r / c), 0, 1) ** 1.1 * np.clip((deg / 2 - a) / 5.0 + 0.5, 0, 1) * (r < c)
    al = al.reshape(n, K, n, K).mean((1, 3))
    im = np.ones((n, n, 4)); im[..., 3] = al
    Image.fromarray((im * 255 + 0.5).astype(np.uint8), "RGBA").save(os.path.join(OUT, name + ".png"))


# ---------------------------------------------------------------------------------------------------------------- places on the map
def pois():
    n = 96
    p = Pen(n); p.rect(20, 34, 68, 74, 12); p.rect(20, 34, 68, 52, 3); p.ring(70, 50, 11, 7, a0=-95, a1=95); p.line([(24, 84), (66, 84)], 6)     # a cup
    p.line([(36, 24), (36, 15)], 5.5); p.line([(51, 24), (51, 15)], 5.5); p.save("ph_poi_cafe")
    p = Pen(n); p.poly([(50, 14), (90, 50), (10, 50)]); p.line([(12, 49), (50, 15), (88, 49)], 7); p.rect(22, 44, 78, 86, 4); p.rect(42, 60, 58, 86, 2, CLEAR); p.save("ph_poi_home")
    p = Pen(n); p.rect(24, 12, 76, 74, 13); p.rect(32, 26, 68, 46, 4, CLEAR); p.disc(37, 60, 5, CLEAR); p.disc(63, 60, 5, CLEAR)
    p.line([(36, 78), (26, 90)], 6.5); p.line([(64, 78), (74, 90)], 6.5); p.save("ph_poi_station")
    p = Pen(n); p.line([(12, 20), (50, 25), (88, 20)], 9); p.line([(22, 40), (78, 40)], 7); p.line([(32, 26), (28, 86)], 8.5); p.line([(68, 26), (72, 86)], 8.5); p.rect(46, 24, 54, 42); p.save("ph_poi_shrine")
    p = Pen(n); p.poly([(50, 12), (90, 34), (10, 34)]); p.line([(12, 34), (50, 14), (88, 34)], 5); p.line([(14, 84), (86, 84)], 8)
    for x in (24, 41, 59, 76):
        p.line([(x, 43), (x, 72)], 8)
    p.save("ph_poi_museum")
    p = Pen(n); q = [(18, 74)] + [(50 + 25 * math.cos(math.radians(a)), 42 + 27 * math.sin(math.radians(a))) for a in range(180, 361, 10)] + [(82, 74)]
    p.poly(q); p.line(q, 6, closed=True); p.disc(50, 12, 5.5); p.ring(50, 80, 8, 6, a0=15, a1=165); p.save("ph_poi_bell")
    p = Pen(n); p.poly([(18, 36), (82, 36), (88, 86), (12, 86)]); p.line([(18, 36), (82, 36), (88, 86), (12, 86)], 6, closed=True); p.ring(50, 36, 17, 7, a0=180, a1=360)
    p.line([(33, 50), (33, 47)], 5, CLEAR); p.line([(67, 50), (67, 47)], 5, CLEAR); p.save("ph_poi_store")
    p = Pen(n); p.rect(18, 14, 82, 78, 11); p.rect(27, 26, 73, 50, 4, CLEAR); p.disc(32, 64, 5, CLEAR); p.disc(68, 64, 5, CLEAR); p.rect(25, 76, 37, 90, 3); p.rect(63, 76, 75, 90, 3); p.save("ph_poi_bus")


# ---------------------------------------------------------------------------------------------------------------- app icons (coloured)
def plate(n, top, bottom, r=0.27):
    """A rounded plate with a quiet gradient, a lighter upper edge and a darker lower one."""
    q = K
    d, nx, ny = sdf_round_rect(n * q, 0, n * q * r)
    t = (np.arange(n * q) + 0.5)[:, None] / (n * q)
    a, b = np.array(top, float) / 255, np.array(bottom, float) / 255
    rgb = a[None, None] * (1 - t[..., None]) + b[None, None] * t[..., None]
    rgb = np.broadcast_to(rgb, (n * q, n * q, 3)).copy()
    e = np.clip(1 + d / (1.6 * q), 0, 1)[..., None]
    rgb = np.clip(rgb + e * (-ny[..., None]) * 0.13, 0, 1)
    al = np.clip(0.5 - d, 0, 1)
    return Image.fromarray((np.dstack([rgb, al]) * 255 + 0.5).astype(np.uint8), "RGBA")


def app(name, top, bottom, draw, n=160):
    p = Pen(n)
    p.im = plate(n, top, bottom); p.d = ImageDraw.Draw(p.im)
    alpha = p.im.getchannel("A")
    draw(p)
    p.im.putalpha(alpha)
    p.save(name)


def apps():
    def messages(p):                                                 # two bubbles, the front one written on
        back = (150, 180, 190, 255)
        p.rect(40, 24, 80, 54, 12, back); p.poly([(68, 50), (77, 50), (76, 63)], back)
        p.rect(19, 38, 63, 70, 13, (244, 241, 236, 255)); p.poly([(26, 64), (38, 68), (25, 81)], (244, 241, 236, 255))
        for i in range(3):
            p.disc(30.5 + i * 10.5, 54, 3.3, (47, 72, 88, 255))

    def feed(p):                                                     # two slabs and the gap between them (the app's name means gap)
        g = (236, 232, 226, 255)
        p.rect(24, 22, 43, 70, 6, g); p.rect(57, 30, 76, 78, 6, g)
        p.rect(47, 22, 53, 78, 3, (255, 176, 0, 255))

    def maps(p):                                                     # a signpost at a fork
        w = (255, 255, 255, 255)
        p.line([(50, 20), (50, 84)], 7, w)
        p.poly([(24, 26), (66, 26), (77, 34.5), (66, 43), (24, 43)], w); p.line([(25, 27), (66, 27), (75, 34.5), (66, 42), (25, 42)], 3, w, True)
        c = (190, 217, 255, 255)
        p.poly([(76, 49), (36, 49), (25, 57), (36, 65), (76, 65)], c); p.line([(75, 50), (36, 50), (27, 57), (36, 64), (75, 64)], 3, c, True)

    def port(p):                                                     # a scooter
        w = (255, 255, 255, 255)
        p.line([(63, 26), (72, 66)], 7, w); p.line([(52, 25), (65, 25)], 7, w); p.line([(31, 70), (60, 70), (67, 49)], 7, w)
        p.disc(28, 74, 10.5, w); p.disc(28, 74, 4.2, (92, 62, 158, 255)); p.disc(74, 74, 10.5, w); p.disc(74, 74, 4.2, (92, 62, 158, 255))

    app("ph_app_messages", (66, 98, 117), (38, 60, 75), messages)
    app("ph_app_feed", (30, 30, 31), (10, 10, 11), feed)
    app("ph_app_map", (74, 144, 250), (32, 98, 214), maps)
    app("ph_app_share", (122, 88, 196), (84, 54, 148), port)


def main():
    os.makedirs(OUT, exist_ok=True)
    rounded(128, 44, "ph_round22")       # bubbles, cards (9-slice border 48 px = 24 units)
    rounded(128, 24, "ph_round12")       # buttons (border 28)
    rounded(256, 124, "ph_body")         # the glass front, radius 62 units (border 126)
    rounded(256, 100, "ph_screen")       # the lit screen, radius 50 = front less the 12 units of band and black edge (border 102)
    device_frame()
    shadow()
    glare()
    shade()
    glyphs()
    cone(192, "ph_cone")
    pois()
    apps()
    print("icons written to", os.path.relpath(OUT, REPO))


if __name__ == "__main__":
    main()
