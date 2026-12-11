"""make_stills.py - placeholder media of the short-video app スキマ (owner: phone, PLAN 1 #9, C7, RP R3).

    /home/user/bpyvenv/bin/python Tools/game/clips/make_stills.py

Until real clips are rendered from the world scenes (see Assets/Game/Editor/PhoneClipRender.cs and Tools/game/clips/encode_clips.sh), the feed shows stills with a slow
pan / zoom (cheap Ken Burns, done at run time by Game.FeedApp). The stills are made here, deterministically, from OUR OWN
world renders: the Blender composition previews Captures/world/preview_<spawn>_<time>.png (Tools/world/blender/preview.py)
and the buildings owner's Pref. Road 2 view Captures/world/bldg_pref2.png (no FtfLook filter on any of them). Each is cropped to 9:16 around a chosen centre, scaled to 540 x 960 and given a "phone camera"
treatment so it reads as a phone video and not as the game's camcorder look:
  * exposure: phone auto-exposure lifts dark scenes (gamma lift + gain, stronger for night shots), slight saturation boost;
  * sharpening: unsharp mask (radius 1.6, 140 %), the over-sharpened edge of a small sensor;
  * sensor noise: seeded luminance noise, stronger at night;
  * compression: encoded once at a low JPEG quality on a half-size copy (8 x 8 blocks show at full size), then the final file
    as JPEG quality 82.
Writes Assets/Game/Art/Phone/Feed/feed_<nn>_<name>.jpg. The list below is mirrored by Assets/Game/Content/feed.json.
"""
import io
import os

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
SRC = os.path.join(REPO, "Captures", "world")
OUT = os.path.join(REPO, "Assets", "Game", "Art", "Phone", "Feed")
W, H = 540, 960

# (output name, source preview, crop centre as a fraction of the source width, crop height fraction, night)
STILLS = [
    ("01_origin_evening", "preview_origin_evening.png", 0.62, 1.00, False),
    ("02_west_evening", "preview_west_evening.png", 0.50, 1.00, False),
    ("03_mound_evening", "preview_mound_evening.png", 0.74, 1.00, False),
    ("04_plaza_evening", "preview_plaza_evening.png", 0.30, 1.00, False),
    ("05_crossing_evening", "preview_crossing_evening.png", 0.55, 1.00, False),
    ("06_overview_evening", "preview_overview_evening.png", 0.80, 0.92, False),
    ("07_origin_night", "preview_origin_night.png", 0.80, 1.00, True),
    ("08_mound_night", "preview_mound_night.png", 0.70, 1.00, True),
    ("09_crossing_night", "preview_crossing_night.png", 0.40, 1.00, True),
    ("10_plaza_night", "preview_plaza_night.png", 0.62, 1.00, True),
    ("11_pref2_corner", "bldg_pref2.png", 0.70, 1.00, False),   # the story clip: Pref. Road 2 at the café corner
]


def crop_916(img, cx, hfrac):
    sw, sh = img.size
    ch = int(round(sh * hfrac))
    cw = int(round(ch * 9 / 16))
    x = int(round(cx * sw - cw / 2))
    x = max(0, min(sw - cw, x))
    y = (sh - ch) // 2
    return img.crop((x, y, x + cw, y + ch)).resize((W, H), Image.LANCZOS)


def phone_look(img, night, seed):
    a = np.asarray(img, np.float32) / 255.0
    lift = 0.80 if night else 0.88           # gamma < 1 lifts the shadows (auto exposure)
    gain = 1.10 if night else 1.06
    a = np.clip(a ** lift * gain, 0, 1)
    rng = np.random.default_rng(seed)
    sigma = 0.035 if night else 0.015
    n = rng.normal(0.0, sigma, a.shape[:2]).astype(np.float32)[..., None]
    a = np.clip(a + n, 0, 1)
    img = Image.fromarray((a * 255 + 0.5).astype(np.uint8))
    img = ImageEnhance.Color(img).enhance(1.12)
    img = img.filter(ImageFilter.UnsharpMask(radius=1.6, percent=140, threshold=2))
    half = img.resize((W // 2, H // 2), Image.BILINEAR)
    buf = io.BytesIO()
    half.save(buf, "JPEG", quality=38, subsampling=2)
    buf.seek(0)
    blocky = Image.open(buf).convert("RGB").resize((W, H), Image.BILINEAR)
    return Image.blend(img, blocky, 0.55)


def main():
    os.makedirs(OUT, exist_ok=True)
    for i, (name, src, cx, hf, night) in enumerate(STILLS):
        img = Image.open(os.path.join(SRC, src)).convert("RGB")
        img = phone_look(crop_916(img, cx, hf), night, seed=1000 + i)
        img.save(os.path.join(OUT, "feed_%s.jpg" % name), "JPEG", quality=82, subsampling=2, optimize=False)
    print("%d stills written to %s" % (len(STILLS), os.path.relpath(OUT, REPO)))


if __name__ == "__main__":
    main()
