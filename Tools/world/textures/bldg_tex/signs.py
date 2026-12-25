"""signs.py - sign atlases and pictures of shop fronts, shutters and goods (owner: buildings; materials in blender/bldg/signs.py, shops.py). Invented names only (W§5a)."""
import json
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .common import JP, LAYOUT, SANS_B, SANS_R, SERIF_B, TEX, _fit_font, _sash_frame, fbm, grey3, log, normal_from_height, save, streaks, to_img


def tex_shutter():
    """Steel roller shutter of garages and closed shops, light grey (its colour comes from the material): 30 slats, one curtain of 2.0 m width and full height. The lips of the slats hold dust and rust, more of it
    at the foot; hands and bumpers have polished and dented a stretch at hip height. The slats only change upwards, so the normal map is narrow."""
    rng = np.random.default_rng(113); n = 1024
    y = (np.arange(n) + 0.5) / n; f = (y * 30) % 1; up = 1 - y                         # 0 at the upper lip of a slat, 1 at the lower one
    prof = np.where(f < 0.84, np.sin(np.clip(f / 0.84, 0, 1) * math.pi) ** 0.55, -0.35)
    big, mid, fine = fbm(n, 3, rng, 4), fbm(n, 10, rng, 4), fbm(n, 60, rng, 3)
    v = np.ones((n, n)) * 0.74 + 0.06 * prof[:, None] + 0.10 * (big - 0.5) + 0.05 * (fine - 0.5)
    tone = rng.normal(0, 0.014, 30)[(y * 30).astype(int)][:, None]; v = v + tone
    lip = np.exp(-(((f - 0.90) % 1 - 0.0) / 0.06) ** 2) + np.exp(-((1 - (f - 0.90) % 1) / 0.06) ** 2)
    v *= 1 - 0.40 * lip[:, None]; v *= 1 - 0.20 * streaks(n, rng, strength=0.9); foot = np.clip((up * -1 + 0.16) / 0.16, 0, 1)[:, None]
    c = grey3(v) * (1 - 0.35 * foot[..., None] * (0.4 + mid[..., None]))
    r = np.clip((lip[:, None] * 0.55 + foot * 0.55 + (mid - 0.5) * 1.6 + (fine - 0.5) * 0.9 - 0.62) * 4, 0, 1)
    c = c * (1 - 0.75 * r[..., None]) + np.array([0.36, 0.23, 0.15]) * (0.7 + 0.6 * fine[..., None]) * 0.75 * r[..., None]
    save("Shutter", np.clip(c, 0, 1), normal_from_height(np.tile(prof[:, None], (1, n)), 3.0))
    p = os.path.join(TEX, "Bldg_Shutter", "Bldg_Shutter_Normal.png"); Image.open(p).resize((64, n), Image.BOX).save(p, optimize=True)


def tex_shopfront():
    """Picture fronts that have no room of their own (ST-9): ShopFront 2 x 2 = offices and shops with drawn blinds, a half drawn curtain, a
    counter in the dark, plants (goods in the part that shader Iwatsuki/Window repeats as shelves: glass.json _ShopPic). The convenience store has a
    real room since graphics loop r2 (tex_store_goods)."""
    import shop_textures as st
    n = 1024; h = n // 2
    img = st.closed_fronts(n)
    d = ImageDraw.Draw(img)
    for k in range(4):
        _sash_frame(d, n, (k % 2) * h + 3, (k // 2) * h + 3, (k % 2) * h + h - 4, (k // 2) * h + h - 4, col=(60, 60, 60))
    a = np.asarray(img, float) / 255
    m = Image.new("RGB", (n, n)); dm = ImageDraw.Draw(m)
    for k in range(4):
        _sash_frame(dm, n, (k % 2) * h + 3, (k // 2) * h + 3, (k % 2) * h + h - 4, (k // 2) * h + h - 4, col=(255, 255, 255))
    fr = np.asarray(m).max(-1) > 100
    save("ShopFront", img, emission=to_img(np.clip(a * 0.9, 0, 1) * (~fr)[..., None]))


SIGN_STYLE = {   # colour names in the layout -> (background, text)
    "red": (158, 26, 38), "white": (236, 230, 212), "blue": (24, 60, 146), "green": (20, 94, 62), "yellow": (228, 182, 48),
    "black": (22, 20, 20), "gold": (205, 165, 70), "brown": (95, 60, 35), "cream": (235, 222, 190), "teal": (0, 140, 140),
    "orange": (235, 120, 30), "dark_grey": (50, 52, 55), "purple": (92, 40, 130),
}


def flips(text):
    """ST-12: half of the shops with a white band get the band in their colour with white letters (fixed by the name)."""
    return bool(text) and sum(ord(c) * (i + 3) for i, c in enumerate(text)) % 2 == 0


def sign_light(img, cells, tubes=2, vertical=False, dead=()):
    """ST-12: emission of a sign box: the drawing at 45-62 % with the soft bands of its tubes and darker long edges, so that colours stay
    colours and letters stay readable (it was the drawing itself: white bands clipped). The profile runs only across the box, so the
    plain board beside the lettering continues it (buildings.text_board). dead: cells whose upper tube is burnt out."""
    a = np.asarray(img, float) / 255
    out = np.zeros_like(a)
    for i, (x0, y0, x1, y1) in enumerate(cells):
        c = a[y0:y1, x0:x1]
        n = c.shape[1] if vertical else c.shape[0]
        t = (np.arange(n) + 0.5) / n
        p = sum(np.exp(-((t - (k + 0.5) / tubes) / 0.17) ** 2) for k in range(tubes)) if i not in dead else np.exp(-((t - 0.80) / 0.20) ** 2) * 0.9
        p = 0.46 + 0.19 * p if i not in dead else 0.10 + 0.42 * p
        p = p * (0.80 + 0.20 * np.clip(np.minimum(t, 1 - t) * 9, 0, 1))
        out[y0:y1, x0:x1] = c ** 1.1 * (p[None, :, None] if vertical else p[:, None, None])
    return to_img(out)


def sign_wear(img, cells, seed):
    """Weather on the plates: faded top, streaks, darker lower edge."""
    r = np.random.default_rng(seed)
    a = np.asarray(img, float) / 255
    for x0, y0, x1, y1 in cells:
        h, w = y1 - y0, x1 - x0
        y = np.linspace(0, 1, h)[:, None]
        st = np.clip((np.asarray(Image.fromarray((r.random((1, max(4, w // 9))) * 255).astype(np.uint8)).resize((w, 1), Image.BICUBIC), float) / 255 - 0.62) * 3, 0, 1)
        k = 1 - 0.13 * st * (0.3 + 0.7 * y) - 0.10 * np.clip((y - 0.90) * 10, 0, 1) - 0.06 * np.clip((0.06 - y) * 16, 0, 1)
        a[y0:y1, x0:x1] = a[y0:y1, x0:x1] * k[..., None] * 0.97 + 0.012
    return to_img(a)


def _draw_band(img, box, text, bg, fg, font=SANS_B, sub=None, border=None, cross=False, stripe=None):
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=bg)
    if stripe:
        for k, col in enumerate(stripe):
            hh = (y1 - y0) * 0.09
            d.rectangle([x0, y1 - hh * (len(stripe) - k), x1, y1 - hh * (len(stripe) - k - 1)], fill=col)
    if border:
        d.rectangle(box, outline=border, width=6)
    tx0 = x0 + 14
    if cross:  # white cross on red, medical sign (W§3.3)
        s = (y1 - y0) * 0.72; cx = x0 + (y1 - y0) * 0.55; cy = (y0 + y1) / 2; t = s * 0.3
        d.rectangle([cx - s / 2, cy - t / 2, cx + s / 2, cy + t / 2], fill=(250, 250, 250))
        d.rectangle([cx - t / 2, cy - s / 2, cx + t / 2, cy + s / 2], fill=(250, 250, 250))
        tx0 = x0 + (y1 - y0) * 1.1
    if not text:
        d.rectangle([x0 + 10, y0 + 10, x1 - 10, y1 - 10], outline=fg, width=3)
        return
    bh = (y1 - y0) * (0.56 if sub else 0.76)
    f = _fit_font(font, text, (x1 - tx0) - 24, bh)
    cy = (y0 + y1) / 2 - ((y1 - y0) * 0.14 if sub else 0)
    d.text(((tx0 + x1) / 2, cy), text, font=f, fill=fg, anchor="mm")
    if sub:
        fs = _fit_font(SANS_R, sub, (x1 - tx0) - 40, (y1 - y0) * 0.2)
        d.text(((tx0 + x1) / 2, y1 - (y1 - y0) * 0.16), sub, font=fs, fill=fg, anchor="mm")


VERT_ROTATE = set("ー－-—―〜～…‥")   # characters turned 90 deg in vertical writing
VERT_SMALL = set("ぁぃぅぇぉっゃゅょゎァィゥェォッャュョヮヵヶ")   # small kana sit in the upper right of their square in vertical writing (FR 14-11)


def _draw_vertical(img, box, text, bg, fg, font=SANS_B):
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=bg)
    d.rectangle(box, outline=fg, width=4)
    chars = [c for c in text if c.strip()]
    step = (y1 - y0 - 20) / max(1, len(chars))
    size = int(min(step * 0.92, (x1 - x0) * 0.8))
    f = ImageFont.truetype(font, size, index=JP)
    for k, ch in enumerate(chars):
        cx, cy = (x0 + x1) / 2, y0 + 10 + step * (k + 0.5)
        if ch in VERT_ROTATE:   # long vowel / dashes stand vertical in tategaki (review 2026-12-09)
            t = Image.new("RGBA", (int(size * 1.3), int(size * 1.3)), (0, 0, 0, 0))
            ImageDraw.Draw(t).text((t.width / 2, t.height / 2), ch, font=f, fill=fg, anchor="mm")
            t = t.rotate(-90, resample=Image.BICUBIC)
            img.paste(t, (int(cx - t.width / 2), int(cy - t.height / 2)), t)
        else:
            o = size * 0.12 if ch in VERT_SMALL else 0
            d.text((cx + o, cy - o), ch, font=f, fill=fg, anchor="mm")


def _sign_cells(uses):
    """[(key before a rename or None, key, drawing args)] in layout order -> [(key, ...args)], one per atlas cell. A shop renamed by
    build_layout.fr_names keeps the cell of its old name when nobody else shows it; otherwise its new cell goes to the end. So a rename
    moves no other sign and the buildings' UVs stay (FR 14-10)."""
    cells = {}
    for was, key, args in uses:
        cells.setdefault(was or key, {}).setdefault(key, args)
    kept, new = [], []
    for old, ks in cells.items():
        ks = sorted(ks.items(), key=lambda kv: kv[0] != old)       # stable: the shop that kept the name first
        kept.append(ks[0])
        new += ks[1:]
    return [(k,) + a for k, a in kept + new]


def tex_signs():
    """Sign atlases of all houses but the shops of the town (types C and D of the core have boards of their own: shopboards.py): Bldg_SignBand (2048 x 1024, cells 512 x 128,
    bands / plates / station name), Bldg_SignVert (512², cells 128 x 512). Index json maps sign keys -> uv rects (u0, v0, u1, v1), v from the bottom."""
    with open(LAYOUT, encoding="utf-8") as f:
        L = json.load(f)
    band_uses, vert_uses = [], []      # (key before a rename or None, key, (text, bg, fg, font, sub, cross, stripe) / (text, bg, fg))

    def addb(key, *args, was=None):
        band_uses.append((was, key, args))

    def addv(key, *args, was=None):
        vert_uses.append((was, key, args))

    by_building = {}
    for b in L["buildings"]:
        rec = {}
        s = b.get("shop"); nb, nv = len(band_uses), len(vert_uses)
        if s:
            cols = s.get("colors") or ["white", "blue"]
            c0 = SIGN_STYLE.get(cols[0], (240, 238, 230))
            c1 = SIGN_STYLE.get(cols[1] if len(cols) > 1 else "black", (20, 20, 20))
            name = s.get("name_ja") or ""
            was = s.get("name_was")
            old = lambda k: k.replace(name, was) if was else None  # noqa: E731
            kind = s.get("sign", "band")
            if not name:   # backdrop shop without a name: a blank coloured band (no text, W§5a)
                key = f"blank:{cols[0]}:{cols[1]}"
                addb(key, "", c0, c1, SANS_B, None, False, None); rec["band"] = key
            elif kind == "vertical":
                key = f"v:{name}:{cols[0]}:{cols[1]}"
                addv(key, name, c0, c1, was=old(key)); rec["vert"] = key
            elif b["id"] == "b_p2_clinic":
                addb("clinic", name, SIGN_STYLE["red"], SIGN_STYLE["white"], SANS_B, None, True, None)
                addv("clinic_v", name, SIGN_STYLE["white"], SIGN_STYLE["red"])
                rec["band"] = "clinic"; rec["vert"] = "clinic_v"
            elif b["id"] == "b_p3_store":
                addb("store", name, SIGN_STYLE["white"], SIGN_STYLE["purple"], SANS_B, None, False,
                     [SIGN_STYLE["yellow"], SIGN_STYLE["purple"]])     # stripe rows: yellow over purple (review 2026-12-09)
                rec["band"] = "store"
            elif kind == "roof" and b["type"] == "D":
                key = f"r:{name}"
                addb(key, name, SIGN_STYLE["black"], SIGN_STYLE["gold"], SERIF_B, None, False, None, was=old(key)); rec["roof"] = key
            elif kind == "raised_letters":
                key = f"raised:{name}"
                addb(key, name, (226, 224, 216), (120, 118, 110), SERIF_B, None, False, None); rec["raised"] = key
            elif kind == "low_wall":
                key = f"museum:{name}"
                addb(key, name, SIGN_STYLE["dark_grey"], SIGN_STYLE["white"], SERIF_B, None, False, None); rec["plate"] = key
            else:
                bg, fg = ((c1, SIGN_STYLE["white"]) if flips(name) and cols[1] != "black" else (SIGN_STYLE["white"], c1)) if cols[0] == "white" else (c0, c1)
                key = f"b:{name}:{cols[0]}:{cols[1]}"
                addb(key, name, bg, fg, SANS_B, None, False, None, was=old(key))
                rec["roof" if kind == "roof" else "band"] = key
        if b.get("apartment_name"):
            key = f"apt:{b['apartment_name']}"
            addb(key, b["apartment_name"], (226, 222, 210), (60, 55, 50), SERIF_B, None, False, None,
                 was=f"apt:{b['apartment_name_was']}" if b.get("apartment_name_was") else None)
            rec["apt"] = key
        if b["type"] in ("C", "D") and b.get("zone") == "core":          # the record stays (other modules ask whether there is a roof sign), the cells go
            del band_uses[nb:], vert_uses[nv:]
        if rec:
            by_building[b["id"]] = rec
    # station name boards (W§5, W§5a): white panel, kanji + hiragana + roman, no operator logo
    addb("station", "岩槻駅", (246, 246, 244), (20, 22, 26), SANS_B, "いわつき  Iwatsuki", False, None)
    addb("bell", "時の鐘", (60, 45, 32), (235, 225, 200), SERIF_B, None, False, None)

    band_items, vert_items = _sign_cells(band_uses), _sign_cells(vert_uses)
    N, NH = 2048, 1024; cw, ch = 512, 128
    cols_n = N // cw
    img = Image.new("RGB", (N, NH), (128, 128, 128))
    index = {"band": {}, "vert": {}, "by_building": by_building}
    for i, it in enumerate(band_items):
        key, text, bg, fg, font, sub, cross, stripe = it
        cx, cy = (i % cols_n) * cw, (i // cols_n) * ch
        assert cy + ch <= NH, "band atlas full"
        _draw_band(img, (cx + 2, cy + 2, cx + cw - 3, cy + ch - 3), text, bg, fg, font, sub, None, cross, stripe)
        index["band"][key] = [(cx + 2) / N, 1 - (cy + ch - 3) / NH, (cx + cw - 3) / N, 1 - (cy + 2) / NH]
    boxes = [(cx * cw + 2, cy * ch + 2, cx * cw + cw - 2, cy * ch + ch - 2) for cy, cx in (divmod(i, cols_n) for i in range(len(band_items)))]
    dead = [i for i, it in enumerate(band_items) if it[1] == "喫茶 松風"]          # one old box with a burnt-out tube
    save("SignBand", sign_wear(img, boxes, 141), emission=sign_light(img, boxes, dead=dead))
    N2 = 512; vw, vh = 128, 512
    img = Image.new("RGB", (N2, N2), (128, 128, 128))
    for i, it in enumerate(vert_items):
        key, text, bg, fg = it
        cx, cy = (i % (N2 // vw)) * vw, (i // (N2 // vw)) * vh
        assert cy + vh <= N2, "vertical atlas full"
        _draw_vertical(img, (cx + 2, cy + 2, cx + vw - 3, cy + vh - 3), text, bg, fg)
        index["vert"][key] = [(cx + 2) / N2, 1 - (cy + vh - 3) / N2, (cx + vw - 3) / N2, 1 - (cy + 2) / N2]
    boxes = [((i % (N2 // vw)) * vw + 2, (i // (N2 // vw)) * vh + 2, (i % (N2 // vw)) * vw + vw - 2, (i // (N2 // vw)) * vh + vh - 2) for i in range(len(vert_items))]
    save("SignVert", sign_wear(img, boxes, 142), emission=sign_light(img, boxes, vertical=True))
    os.makedirs(os.path.join(TEX, "Bldg_SignBand"), exist_ok=True)
    with open(os.path.join(TEX, "Bldg_SignBand", "Bldg_Signs_index.json"), "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False, indent=1, sort_keys=True)
    log(f"signs: {len(band_items)} band cells, {len(vert_items)} vertical cells")


def tex_lattice():
    """Machiya lattice (koshi, cut-out): dense vertical dark timber bars, 1 m x full height."""
    n = 512
    a = np.zeros((n, n)); rgb = np.stack([np.full((n, n), 0.20), np.full((n, n), 0.15), np.full((n, n), 0.11)], -1)
    for x in range(0, n, 26):
        a[:, x:x + 14] = 1
    a[:16, :] = 1; a[-16:, :] = 1
    save("Lattice", rgb, alpha=a)


def tex_shop_goods():
    import shop_textures
    shop_textures.tex_shop_goods()


def tex_store_goods():
    """Goods, fridges and posters of the convenience store (store_textures.py; graphics loop r2, FR-314)."""
    import store_textures
    store_textures.tex_store_goods()


def tex_shop_shutters():
    import shop_textures
    shop_textures.tex_shop_shutters()


from .shopboards import tex_shop_boards, tex_shop_tile      # noqa: E402      (drawn with this module: --only=signs)

ALL = [tex_shop_boards, tex_shop_tile, tex_shutter, tex_shopfront, tex_lattice, tex_signs, tex_shop_goods, tex_store_goods, tex_shop_shutters]
