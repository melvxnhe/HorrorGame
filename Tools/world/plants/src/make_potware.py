"""make_potware.py - packs the CC0 surface scans (ambientCG) that tex_pots.py paints the pots from into potware.npz (JPEG 512 x 512 each). Run once; the npz is committed.

    python -I make_potware.py <folder with the downloads>      <folder>/<Id>/<Id>_1K-JPG_Color.jpg, from https://ambientcg.com/get?file=<Id>_1K-JPG.zip
"""
import io
import os
import sys

import numpy as np
from PIL import Image

IDS = ["GlazedTerracotta001", "GlazedTerracotta002", "Clay005", "Concrete036", "Ground048", "Ground106", "Ground104", "Moss002", "Planks009", "Rust007", "PaintedPlaster014", "Styrofoam005", "ThatchedRoof001A", "Bamboo001C"]


def main(src):
    out = {}
    for i in IDS:
        im = Image.open(os.path.join(src, i, i + "_1K-JPG_Color.jpg")).convert("RGB").resize((512, 512), Image.LANCZOS)
        b = io.BytesIO()
        im.save(b, "JPEG", quality=91, subsampling=0)
        out[i] = np.frombuffer(b.getvalue(), np.uint8)
    np.savez(os.path.join(os.path.dirname(os.path.abspath(__file__)), "potware.npz"), **out)


if __name__ == "__main__":
    main(sys.argv[1])
