"""test_window_uv.py - do the recipes of the windows survive the way into the game? A pane carries 16 bits and its place on the glass in its texture coordinates (bldg/windows.py, pane_uv); Unity's player
keeps those as 16-bit floats. Encodes every recipe at every corner the kit uses, rounds to 16 bits, takes it apart as the vertex shader does (IwWindow.shader, vert) and compares.
    /home/user/bpyvenv/bin/python Tools/world/blender/test_window_uv.py"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bldg import windows as W  # noqa: E402

corners = [k / 12 for k in range(13)]                          # sashes: halves and quarters; louvre slats: sixths and twelfths; low rows: a quarter
bad = n = 0
for room in range(16):
    for hue in range(8):
        for alt in range(2):
            for pane in range(4):
                for cloth in range(16):
                    thing = (room + cloth) % 4; k = W.Recipe(room, hue, alt, cloth, thing); a = np.array([W.pane_uv(k, q, q1, r, r1, pane) for q, q1, r, r1 in ((0, 1, 0, 1), (0, 0.5, 0.25, 1), (corners[1], corners[7], corners[5], corners[11]))])
                    g = a.astype(np.float16).astype(np.float32) * np.float32(32); i = np.floor(g); q = (g - i - np.float32(0.125)) / np.float32(0.75); iu, iv = i[..., 0] + 128, i[..., 1] + 128; n += a.shape[0] * 4
                    want = np.array([[(q0, r0), (q1, r0), (q1, r1), (q0, r1)] for q0, q1, r0, r1 in ((0, 1, 0, 1), (0, 0.5, 0.25, 1), (corners[1], corners[7], corners[5], corners[11]))]); ok = (iu == room + 16 * hue + 128 * alt) & (iv == cloth + 16 * thing + 64 * pane) & (np.abs(q - want).max(-1) < 1e-6); bad += int((~ok).sum())
print("%d corners of 16,384 recipes through 16-bit floats: %d wrong" % (n, bad)); raise SystemExit(bad > 0)
