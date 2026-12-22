"""streets_fill_textures.py - procedural textures of the fill-pass U2 street props (streets owner; Tools/world/fill/PLAN.md "streets").

Writes Assets/Iwatsuki/Art/Textures/Streets_Fill_<Name>/Streets_Fill_<Name>_Color.png (+ _Emission) at 1024 x 1024 through the helpers
of streets_textures.py (same fonts, noise and save rules). Own work: numpy noise + Pillow drawing, fixed seeds, deterministic.
Japanese text: Noto Sans / Serif CJK JP (SIL OFL 1.1). Text is generic only (W§5a): 消火栓, 消火器, 駐車禁止, 公衆電話, 喫煙所,
バス停 / 本町二丁目 (district + chome, allowed), 時刻表, 営業中, 氷, 冷やし中華, 大売出し, 雛人形, 水ようかん, 入居者募集, 健康診断, 売地, 管理地, 危険 / 高電圧.
No operator, maker, shop or phone number.

Run:  /home/user/bpyvenv/bin/python Tools/world/textures/streets_fill_textures.py   (about 10 s; also run by streets_fill.py --tex)
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import streets_textures as T  # noqa: E402
from streets_textures import N, canvas, font, fbm, pnoise, rgba, save, text_fit, to_img  # noqa: E402


def grime(img, seed, amount=0.06, scale=(48, 12, 4)):
    """Soft weathering on a sign / panel: multiplies the image by 1 - amount * noise (keeps the mean within a few %)."""
    a = np.asarray(img.convert("RGB").resize((N, N), Image.LANCZOS)).astype(np.float64) / 255.0
    f = fbm("grime:" + seed, scale, (1.0, 0.5, 0.3))
    k = 1.0 - amount * np.clip(f, -1.5, 2.5)
    return to_img(a * k[..., None])


def wood(name, seed, base=(0.78, 0.7, 0.58), rings=11.0, contrast=0.12):
    """Neutral light wood grain (tinted per material in the registry); grain runs along U (planar UVs: along x on boards that run along x). Tile 1 m."""
    y, x = np.mgrid[0:N, 0:N] / N
    warp = pnoise(seed + "w", 90) * 0.03 + pnoise(seed + "w2", 24) * 0.008
    g = np.sin((y + warp) * 2 * np.pi * rings * 4 + pnoise(seed + "p", 140) * 2.0)   # grain along U (boards run along their u)
    fine = pnoise(seed + "f", 3)
    streak = pnoise(seed + "s", 30) * 0.5
    v = 1.0 + contrast * (0.55 * g + 0.25 * fine + 0.3 * streak)
    rgb = np.array(base)[None, None, :] * v[..., None]
    save(name, to_img(np.clip(rgb, 0, 1)))


def weld_mesh(name, colour=(0.33, 0.58, 0.38), cell=64, wire=7):
    """Green-coated welded mesh (garbage cage): square cells `cell` px, wires `wire` px; alpha cut-out (1 UV = 1024 px)."""
    y, x = np.mgrid[0:N, 0:N]
    on = ((x % cell) < wire) | ((y % cell) < wire)
    shade = 0.9 + 0.1 * (((x % cell) < wire) * 1.0)
    rgb = np.ones((N, N, 3)) * np.array(colour) * shade[..., None]
    save(name, rgba(rgb, on.astype(np.float64)))


def crate_side(name):
    """Bottle-crate side: rectangular lattice with a hand hole near the top; alpha cut-out. UV 0-1 over one side."""
    img = Image.new("L", (N, N), 0)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, N - 1, 90), fill=255)              # bottom rim (texture is drawn top-down: flip later)
    d.rectangle((0, N - 150, N - 1, N - 1), fill=255)      # top band with the hand hole
    d.rectangle((0, 0, 60, N - 1), fill=255)
    d.rectangle((N - 61, 0, N - 1, N - 1), fill=255)
    for k in range(1, 6):
        xx = k * N // 6
        d.rectangle((xx - 22, 0, xx + 22, N - 1), fill=255)
    for yy in (330, 600):
        d.rectangle((0, yy - 20, N - 1, yy + 20), fill=255)
    d.rounded_rectangle((N // 2 - 170, N - 120, N // 2 + 170, N - 50), radius=30, fill=0)    # hand hole
    a = np.asarray(img.transpose(Image.FLIP_TOP_BOTTOM)).astype(np.float64) / 255.0
    rgb = np.ones((N, N, 3)) * (0.95 + 0.05 * pnoise("crate", 8))[..., None]
    save(name, rgba(np.clip(rgb, 0, 1), a))


def sign_hydrant():
    # 0.4 x 0.8 m board: red 消火栓 over a white 駐車禁止 panel (generic regulatory text)
    img = canvas(500, 1000, (238, 238, 232))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 500, 560), fill=(206, 32, 28))
    d.rectangle((14, 14, 486, 546), outline=(250, 250, 250), width=8)
    text_fit(d, (30, 30, 470, 530), "消火栓", (255, 255, 255), 300, vertical=True)
    d.rectangle((0, 560, 500, 1000), fill=(242, 242, 236))
    text_fit(d, (30, 600, 470, 760), "駐車禁止", (200, 30, 30), 130)
    text_fit(d, (30, 790, 470, 960), "火の用心", (40, 40, 40), 120)
    save("Fill_Hydrant", grime(img, "hyd", 0.05))


def sign_fire_ext():
    # front of the red box: 消火器 in white, a small white band at the bottom
    img = canvas(600, 1000, (200, 30, 26))
    d = ImageDraw.Draw(img)
    d.rectangle((40, 40, 560, 960), outline=(235, 230, 225), width=10)
    text_fit(d, (80, 80, 520, 780), "消火器", (255, 255, 255), 260, vertical=True)
    d.rectangle((60, 820, 540, 930), fill=(245, 245, 240))
    text_fit(d, (70, 830, 530, 920), "火災の時に", (190, 30, 30), 70)
    save("Fill_FireExt", grime(img, "fe", 0.05))


def sign_bus():
    # round stop plate (both sides): white disc, green ring, stop name and バス停; outside the disc = pole-grey (UV disc only)
    img = canvas(N, N, (150, 150, 150))
    d = ImageDraw.Draw(img)
    d.ellipse((8, 8, N - 8, N - 8), fill=(40, 125, 80))
    d.ellipse((70, 70, N - 70, N - 70), fill=(246, 246, 240))
    text_fit(d, (150, 300, N - 150, 560), "本町二丁目", (30, 30, 30), 200)
    d.rectangle((200, 600, N - 200, 610), fill=(40, 125, 80))
    text_fit(d, (230, 640, N - 230, 800), "バス停", (40, 125, 80), 150)
    save("Fill_BusSign", grime(img, "bus", 0.04))
    # timetable box face: header and a grid of departure minutes (made-up numbers, no operator)
    img = canvas(600, 1000, (244, 244, 238))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 600, 120), fill=(40, 125, 80))
    text_fit(d, (20, 10, 580, 110), "時刻表", (255, 255, 255), 90)
    text_fit(d, (20, 130, 580, 190), "本町二丁目  平日", (30, 30, 30), 50)
    r = np.random.default_rng(42)
    f = font(34, bold=False)
    for k, h in enumerate(range(6, 22)):
        y = 210 + k * 47
        d.line((20, y - 6, 580, y - 6), fill=(180, 180, 175), width=2)
        d.text((40, y + 14), "%d" % h, fill=(40, 125, 80), font=font(34), anchor="lm")
        mins = sorted(r.choice(np.arange(0, 60, 5), size=r.integers(1, 4), replace=False))
        d.text((130, y + 14), "  ".join("%02d" % m for m in mins), fill=(30, 30, 30), font=f, anchor="lm")
    save("Fill_BusTimetable", grime(img, "tt", 0.04))


def sign_phone():
    # header band of the booth, one face (repeated on 4 sides): 公衆電話 on light grey-green; emission = the text panel at night
    img = canvas(1000, 250, (215, 222, 218))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 1000, 250), outline=(120, 135, 128), width=10)
    text_fit(d, (60, 20, 940, 230), "公衆電話", (40, 105, 75), 170)
    save("Fill_PhoneHeader", img)
    em = img.convert("RGB").point(lambda v: int(v * 0.75))
    save("Fill_PhoneHeader", em, "Emission")


def sign_small():
    # 喫煙所 plate
    img = canvas(800, 400, (245, 245, 240))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 800, 400), outline=(40, 90, 160), width=18)
    text_fit(d, (40, 40, 760, 360), "喫煙所", (40, 90, 160), 260)
    save("Fill_Smoking", img)
    # utility-box warning plate: yellow, 危険 / 高電圧
    img = canvas(600, 400, (238, 200, 40))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 600, 400), outline=(30, 30, 30), width=14)
    text_fit(d, (40, 30, 560, 210), "危険", (25, 25, 25), 170)
    text_fit(d, (40, 220, 560, 370), "高電圧 さわるな", (25, 25, 25), 110)
    save("Fill_Warn", img)


def clock_face():
    # white dial, 12 bars, hands at 6:40 (the evening scene is set at 18:40, WORLD.md); outside the dial = rim grey
    img = canvas(N, N, (170, 172, 172))
    d = ImageDraw.Draw(img)
    c = N / 2
    d.ellipse((10, 10, N - 10, N - 10), fill=(248, 248, 244))
    for k in range(60):
        a = np.radians(k * 6)
        r0 = 430 if k % 5 else 380
        w = 6 if k % 5 else 22
        d.line((c + r0 * np.sin(a), c - r0 * np.cos(a), c + 470 * np.sin(a), c - 470 * np.cos(a)), fill=(25, 25, 25), width=w)
    for ang, L, w in ((6 * 40, 400, 18), (30 * 6 + 20, 270, 28)):   # minute hand at 40, hour hand between 6 and 7
        a = np.radians(ang)
        d.line((c - 40 * np.sin(a), c + 40 * np.cos(a), c + L * np.sin(a), c - L * np.cos(a)), fill=(20, 20, 20), width=w)
    d.ellipse((c - 26, c - 26, c + 26, c + 26), fill=(20, 20, 20))
    save("Fill_Clock", img)


def nobori():
    """Shop flags (幟), drawn 256 x 1024 (0.45 x 1.8 m) and stretched to the square texture; UV 0-1 over the flag."""
    flags = [
        ("Nobori_0", (205, 30, 32), "営業中", (255, 255, 255), (255, 255, 255)),
        ("Nobori_1", (246, 246, 242), "氷", (205, 30, 32), (40, 90, 175)),
        ("Nobori_2", (250, 215, 50), "冷やし中華", (200, 35, 30), (40, 90, 175)),
        ("Nobori_3", (205, 30, 32), "大売出し", (255, 236, 80), (255, 255, 255)),
        # FIX4: banners that belong to the shop behind them (build_layout.BANNERS): dolls, summer sweets, flats to let, a clinic
        ("Nobori_4", (112, 28, 74), "雛人形", (250, 240, 214), (222, 184, 96)),
        ("Nobori_5", (226, 240, 236), "水ようかん", (28, 92, 104), (96, 164, 160)),
        ("Nobori_6", (24, 118, 82), "入居者募集", (255, 255, 255), (250, 214, 60)),
        ("Nobori_7", (244, 248, 246), "健康診断", (22, 96, 160), (22, 96, 160)),
    ]
    for name, bg, txt, fg, edge in flags:
        img = canvas(256, 1024, bg)
        d = ImageDraw.Draw(img)
        d.rectangle((0, 0, 30, 1024), fill=(250, 250, 246))         # pole sleeve (チチ) side
        for y in range(40, 1024, 120):
            d.rectangle((6, y, 24, y + 30), fill=(200, 200, 196))
        d.rectangle((30, 0, 256, 60), fill=edge)
        if name == "Nobori_1":                                       # 氷: blue waves at the bottom, big red glyph
            for k in range(5):
                y0 = 820 + k * 40
                d.arc((30, y0 - 30, 150, y0 + 30), 200, 340, fill=(40, 90, 175), width=10)
                d.arc((140, y0 - 30, 256, y0 + 30), 200, 340, fill=(40, 90, 175), width=10)
            text_fit(d, (40, 120, 250, 760), txt, fg, 220, serif=True)
        else:
            text_fit(d, (40, 90, 250, 1000), txt, fg, 200, vertical=True, serif=True)
        save("Fill_" + name, grime(img, name, 0.04))


def a_board():
    # A-frame stand board face: white board with a green frame, いらっしゃいませ / 営業中 / 本日のおすすめ
    img = canvas(700, 1000, (244, 242, 232))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 700, 1000), outline=(50, 110, 70), width=26)
    text_fit(d, (60, 60, 640, 200), "いらっしゃいませ", (50, 110, 70), 90)
    d.rectangle((70, 230, 630, 520), fill=(205, 40, 36))
    text_fit(d, (90, 250, 610, 500), "営業中", (255, 255, 255), 220)
    text_fit(d, (60, 560, 640, 700), "本日のおすすめ", (40, 40, 40), 90)
    text_fit(d, (60, 720, 640, 900), "お気軽にどうぞ", (40, 80, 160), 110)          # three of the four boards stand at doll shops: no drinks there
    save("Fill_ABoard", grime(img, "ab", 0.04))


def sale_signs():
    for k, (big, small) in enumerate((("売地", "現地"), ("管理地", "立入禁止"))):
        img = canvas(1000, 750, (246, 246, 240))
        d = ImageDraw.Draw(img)
        d.rectangle((0, 0, 1000, 750), outline=(30, 70, 150), width=24)
        text_fit(d, (60, 50, 940, 520), big, (200, 30, 30) if k == 0 else (30, 70, 150), 380)
        d.rectangle((60, 540, 940, 550), fill=(30, 70, 150))
        text_fit(d, (60, 570, 940, 710), small, (30, 30, 30), 120)
        save("Fill_SaleSign_%d" % k, grime(img, "sale%d" % k, 0.06))


def produce():
    """2 x 2 atlas of box contents seen from above: tomatoes, cucumbers, eggplants, peaches (August)."""
    img = canvas(N, N, (120, 90, 60))
    d = ImageDraw.Draw(img)
    r = np.random.default_rng(7)
    H = N // 2
    # tomatoes (0, 0) top-left in image = UV (0, 0.5)-(0.5, 1)
    for _ in range(46):
        x, y, rr = r.uniform(20, H - 20), r.uniform(20, H - 20), r.uniform(36, 48)
        d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=(int(r.uniform(190, 225)), int(r.uniform(35, 60)), 30))
        d.ellipse((x - rr * 0.4, y - rr * 0.55, x - rr * 0.05, y - rr * 0.2), fill=(240, 140, 110))
        d.ellipse((x - 6, y - 6, x + 6, y + 6), fill=(60, 110, 40))
    # cucumbers (1, 0)
    for _ in range(26):
        x, y = r.uniform(H + 30, N - 30), r.uniform(30, H - 30)
        a = r.uniform(-0.5, 0.5)
        L = r.uniform(110, 150)
        d.line((x - L * np.cos(a), y - L * np.sin(a), x + L * np.cos(a), y + L * np.sin(a)), fill=(70, 125, 50), width=30)
        d.line((x - L * np.cos(a), y - L * np.sin(a) - 6, x + L * np.cos(a), y + L * np.sin(a) - 6), fill=(110, 165, 80), width=8)
    # eggplants (0, 1)
    for _ in range(30):
        x, y = r.uniform(30, H - 30), r.uniform(H + 30, N - 30)
        rr = r.uniform(34, 44)
        d.ellipse((x - rr * 1.5, y - rr, x + rr * 1.5, y + rr), fill=(70, 35, 85))
        d.ellipse((x - rr * 0.8, y - rr * 0.6, x - rr * 0.1, y - rr * 0.3), fill=(140, 100, 150))
        d.ellipse((x + rr * 1.2, y - 12, x + rr * 1.7, y + 12), fill=(60, 100, 50))
    # peaches (1, 1)
    for _ in range(30):
        x, y, rr = r.uniform(H + 30, N - 30), r.uniform(H + 30, N - 30), r.uniform(46, 56)
        d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=(240, int(r.uniform(160, 190)), 140))
        d.ellipse((x - rr * 0.5, y - rr * 0.5, x + rr * 0.2, y + rr * 0.3), fill=(230, 120, 110))
    img = img.filter(ImageFilter.GaussianBlur(1.2))
    save("Fill_Produce", img)


def pad_concrete():
    """Cast-in-place parking-pad concrete (lot use parking_pad): broom finish across V, light mottling, a dark contraction joint
    along the tile border (one tile = 3.6 m: joints every 3.6 m). Normal map from the broom ridges."""
    y, x = np.mgrid[0:N, 0:N]
    broom = pnoise("pad:broom", 1.2) * 0.6 + np.sin(y / N * 2 * np.pi * 360 + pnoise("pad:bw", 60) * 3) * 0.4
    broom = broom * (0.6 + 0.4 * np.abs(pnoise("pad:bm", 40)))
    mott = fbm("pad:m", (160, 50, 12), (1.0, 0.5, 0.3))
    v = 0.6 + 0.025 * broom + 0.035 * mott
    stain = np.clip(pnoise("pad:st", 120) - 1.2, 0, 2) * 0.05     # a few oil / tyre stains
    v = v - stain
    jw = 5                                                           # 18 mm joint at 3.6 m / 1024 px
    joint = (x < jw) | (y < jw)
    v = np.where(joint, 0.2, v)
    edge = ((x >= jw) & (x < jw + 3)) | ((y >= jw) & (y < jw + 3))
    v = np.where(edge, v * 0.85, v)
    rgb = np.stack([v * 1.0, v * 0.99, v * 0.955], -1)
    save("Fill_PadConcrete", to_img(np.clip(rgb, 0, 1)))
    h = broom * 0.5 + np.where(joint, -4.0, 0.0)
    save("Fill_PadConcrete", T.normal_from_height(h, 1.2), "Normal")


def bamboo():
    """Takegaki (bamboo fence) face: vertical split culms 30 mm wide with nodes; tile 1 m (UV in metres). Light straw colour."""
    y, x = np.mgrid[0:N, 0:N] / N
    culm = 34                                                         # culms per metre
    u = (x * culm) % 1.0
    idx = np.floor(x * culm)
    rnd = np.random.default_rng(3).uniform(0.9, 1.08, culm + 1)[idx.astype(int)]
    round_ = np.sqrt(np.clip(1 - (2 * u - 1) ** 2, 0, 1))
    gap = (u < 0.06) | (u > 0.94)
    off = np.random.default_rng(4).uniform(0, 1, culm + 1)[idx.astype(int)]
    node = np.abs(((y * 3.2 + off) % 1.0) - 0.5) < 0.012
    v = rnd * (0.72 + 0.22 * round_) * (1 + 0.04 * pnoise("bam", 6))
    v = np.where(node, v * 0.78, v)
    v = np.where(gap, 0.18, v)
    rgb = np.stack([v * 0.86, v * 0.78, v * 0.52], -1)
    save("Fill_Bamboo", to_img(np.clip(rgb, 0, 1)))
    h = np.where(gap, -2.0, round_) - node * 0.5
    save("Fill_Bamboo", T.normal_from_height(h, 1.5), "Normal")


def alu_bars():
    """Aluminium lattice fence infill (wall kind aluminium_fence): vertical 25 mm bars every 100 mm over a 1.2 m tile (u), full height
    (v); bars shaded across (round-ish extrusion), alpha cut-out between them. Light silver."""
    y, x = np.mgrid[0:N, 0:N]
    per = N / 12.0                                   # 12 bars per 1.2 m
    u = (x % per) / per
    on = u < 0.25
    t = np.clip(u / 0.25, 0, 1)
    shade = 0.78 + 0.22 * np.sin(t * np.pi)
    v = 0.74 * shade * (1 + 0.02 * pnoise("alu", 6))
    rgb = np.stack([v, v * 0.995, v * 0.975], -1)
    save("Fill_AluBars", rgba(np.clip(rgb, 0, 1), on.astype(np.float64)))


def ground_base():
    """U2 round 2 (review streets S2): leftover ground between lots (IW_Ground_Base). Lighter and more varied than Streets_Dirt:
    large patches of compacted earth, grey gravel spread with stones, and dry-grass / moss tinted earth, fine grain over all
    (RESEARCH_U2 9: gravel and earth 0.45-0.6 in daylight photos; kept at about 0.36 mean so the base stays below the lots).
    Tile 4 m (UVs in metres, tiling 0.25)."""
    r = T.rng("gbase:stones")
    big = fbm("gbase:big", (300, 120, 40), (1.0, 0.6, 0.3))
    mid = fbm("gbase:mid", (60, 20, 6), (1.0, 0.6, 0.4))
    fine = pnoise("gbase:fine", 2) * 0.6 + pnoise("gbase:fine2", 5) * 0.4
    grav = np.clip((big - 0.15) * 2.2, 0, 1)                         # gravel where the big noise is high
    grass = np.clip((-fbm("gbase:grass", (220, 70, 20), (1.0, 0.5, 0.3)) - 0.25) * 2.0, 0, 1) * (1 - grav)
    earth = np.stack([0.425 + 0.05 * mid, 0.375 + 0.045 * mid, 0.30 + 0.04 * mid], -1)
    gravel = np.stack([0.40 + 0.04 * mid, 0.385 + 0.04 * mid, 0.355 + 0.035 * mid], -1)
    dry = np.stack([0.39 + 0.04 * mid, 0.385 + 0.04 * mid, 0.27 + 0.03 * mid], -1)
    img = earth * (1 - grav[..., None]) + gravel * grav[..., None]
    img = img * (1 - grass[..., None]) + dry * grass[..., None]
    # stones: dense in gravel, sparse on earth; light top, darker gap below
    st = r.random((N, N))
    dens = 0.88 - 0.12 * grav
    stone = (st > dens + 0.08).astype(float)
    stone = np.asarray(Image.fromarray((stone * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3))).astype(float) / 255
    sv = r.uniform(0.45, 0.62, (N, N))
    stone_rgb = np.stack([sv * 1.01, sv, sv * 0.96], -1)
    img = img * (1 - stone[..., None] * 0.7) + stone_rgb * stone[..., None] * 0.7
    shadow = np.roll(stone, 2, 0) * (1 - stone)
    img = img * (1 - shadow[..., None] * 0.25)
    img = img * (1 + 0.05 * fine)[..., None]
    save("Fill_GroundBase", to_img(np.clip(img, 0, 1)))
    h = mid * 0.3 + stone * 0.8 + fine * 0.1
    save("Fill_GroundBase", T.normal_from_height(h, 1.0), "Normal")


def main():
    T.WRITTEN.clear()
    alu_bars()
    wood("Fill_Wood", "wood")
    weld_mesh("Fill_WeldMesh")
    crate_side("Fill_CrateSide")
    sign_hydrant()
    sign_fire_ext()
    sign_bus()
    sign_phone()
    sign_small()
    clock_face()
    nobori()
    a_board()
    sale_signs()
    produce()
    pad_concrete()
    bamboo()
    ground_base()
    print("[streets_fill] textures written:", len(T.WRITTEN))
    return list(T.WRITTEN)


if __name__ == "__main__":
    main()
