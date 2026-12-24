"""make_stills.py - the pictures of the short-video app Sukima (owner: phone, PLAN 1 #9, C7, RP R3; redone for DECISIONS FR-373).

    1. Unity:  Game.EditorTools.PhoneClipRender.StillsBatch [-stills Tools/game/clips/stills.json] [-stillsOut Temp/phone_stills]
    2. python: /home/user/bpyvenv/bin/python Tools/game/clips/make_stills.py [--src Temp/phone_stills]

The feed shows stills with a slow pan / zoom (Game.FeedApp) until real clips are encoded (encode_clips.sh). Step 1 photographs the finished
town of the game from eye height at 1080 x 1920, without the camcorder look: one view per clip, listed in stills.json. Step 2 makes each a
picture of a phone of today, a different thing from the game's own picture:
  * the phone's tone mapping: dark parts lifted by their surroundings, bright windows held back, a firm contrast on top;
  * its colour: warmer or cooler by the account's taste (`look` in the list), saturation up;
  * its small sensor: noise that is smeared away in the dark, edges sharpened again, light spilling around lamps at night;
  * the app's compression: soft 8 x 8 blocks, stronger in the dark.
Writes Assets/Game/Art/Phone/Feed/feed_<name>.jpg, 540 x 960. Names are those of Assets/Game/Content/feed.json.
"""
import argparse
import io
import json
import os

import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(REPO, "Assets", "Game", "Art", "Phone", "Feed")
W, H = 540, 960
# white balance (red, blue), saturation, contrast
LOOKS = {"plain": (1.00, 1.00, 1.02, 0.55), "warm": (1.05, 0.94, 1.04, 0.60), "cool": (0.95, 1.07, 0.98, 0.60), "soft": (1.03, 0.99, 0.94, 0.35), "vivid": (1.01, 1.02, 1.12, 0.70)}


def blur(a, r):
    """Gaussian blur of a 0..1 picture or field (PIL, 8 bit is enough for these masks)."""
    im = Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))
    return np.asarray(im, np.float32) / 255.0


def luma(a):
    return a @ np.array((0.299, 0.587, 0.114), np.float32)


def phone_look(img, night, look, seed, lift=1.0):
    rng = np.random.default_rng(seed); wr, wb, sat, con = LOOKS[look]
    a = np.asarray(img.convert("RGB").resize((W, H), Image.LANCZOS), np.float32) / 255.0
    if night:                                                                   # lamps spill in the small lens
        hot = np.clip(luma(a) - 0.62, 0, 1)[..., None] * a
        a = np.clip(a + blur(np.clip(hot * 1.8, 0, 1), 9) * 0.55 + blur(np.clip(hot * 1.8, 0, 1), 34) * 0.40, 0, 1)
    # tone mapping: every region is pulled towards a common middle
    y = luma(a); base = 0.7 * blur(y, 46) + 0.3 * blur(y, 14)
    goal = 0.36 if night else 0.42                                              # night mode: long exposure, much lift
    k = np.clip((goal / np.maximum(base, 0.015)) ** ((0.62 if night else 0.38) * lift), 0.70, 5.0 if night else 3.0)
    a = a * k[..., None]
    curve = lambda v: (1 - np.exp(-v * 1.55)) / (1 - np.exp(-1.55))             # soft shoulder; mostly on the brightest channel, so an
    m = np.maximum(a.max(-1, keepdims=True), 1e-4)                              # orange lamp stays orange
    a = 0.3 * np.minimum(curve(a), 1) + 0.7 * a / m * np.minimum(curve(m), 1)
    a *= np.array((wr, 1.0, wb), np.float32)
    a = np.clip(a, 0, 1); s = a * a * (3 - 2 * a); a = a * (1 - con * 0.5) + s * con * 0.5
    y = luma(a)[..., None]; a = np.clip(y + (a - y) * sat, 0, 1)
    # sensor: grain where it was dark, chroma smeared, then sharpened
    dark = np.clip(1.15 - y * 1.6, 0.15, 1)
    n = rng.normal(0, 0.026 if night else 0.014, (H, W, 1)).astype(np.float32); a = np.clip(a + n * dark, 0, 1)
    y = luma(a)[..., None]; c = a - y; c = np.stack([blur(c[..., i] * 0.5 + 0.5, 2.2 if night else 1.2) * 2 - 1 for i in range(3)], -1)
    a = np.clip(y + c, 0, 1)
    yy = np.linspace(-1, 1, H)[:, None]; xx = np.linspace(-1, 1, W)[None, :]
    a *= (1 - 0.10 * (xx * xx * 0.4 + yy * yy * 0.6) ** 1.5)[..., None]
    im = Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).filter(ImageFilter.UnsharpMask(radius=1.3, percent=95, threshold=2))
    buf = io.BytesIO(); im.save(buf, "JPEG", quality=34 if night else 44, subsampling=2); buf.seek(0)
    return Image.blend(im, Image.open(buf).convert("RGB"), 0.5)


def main():
    p = argparse.ArgumentParser(); p.add_argument("--list", default=os.path.join(HERE, "stills.json")); p.add_argument("--src", default=os.path.join(REPO, "Temp", "phone_stills")); p.add_argument("--out", default=OUT)
    a = p.parse_args()
    os.makedirs(a.out, exist_ok=True)
    with open(a.list, encoding="utf-8") as f:
        stills = json.load(f)
    for i, s in enumerate(stills):
        img = Image.open(os.path.join(a.src, s["name"] + ".png"))
        phone_look(img, s.get("scene") == "night", s.get("look", "plain"), 2000 + i, s.get("lift", 1.0)).save(os.path.join(a.out, "feed_%s.jpg" % s["name"]), "JPEG", quality=84, subsampling=2)
    print("%d stills written to %s" % (len(stills), a.out))


if __name__ == "__main__":
    main()
