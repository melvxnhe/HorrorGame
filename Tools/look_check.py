#!/usr/bin/env python3
"""look_check.py - measure one screenshot (or a folder of them) against the report's §10.12 checks.

Report: docs/fears-to-fathom-visuals/README.md ("§" = its sections). Needs only numpy + Pillow.

    python3 Tools/look_check.py capture.png                  # table on stdout, exit 0 = all PASS
    python3 Tools/look_check.py capture.png --json out.json --md-row
    python3 Tools/look_check.py Captures/m1/                 # batch: every *.png in the folder
    python3 Tools/look_check.py shot.png --expect-luma 22,25 --ui-overlay-roi 700,900,520,120

Checks (letters as in the brief; §10.12 item numbers in brackets)
  a  grain    [1] row-difference spectrum of dark flat areas peaks at 240 cycles / screen height
  b  bleed    [2] colour trails to the RIGHT of vertical edges only; horizontal edges stay sharp; the
                  bleed has the preset's SIZE: tap spacing fitted from the edges = 2.0 px (2.5 px Menu)
                  +-20 %, the same px at 1080p and 1440p (§10.7). The state comes from the sidecar
                  "cameraState" (or --state; sidecar "bleedPx" overrides the expected spacing)
  c  ui       [3] overlay-UI ROIs show no colour trail, menu-UI ROIs show one
  d  luma     [4] whole-frame mean luma (BT.601, 8-bit) inside the expected range; blacks not lifted.
                  Default range = §10.12 value +-15 % per frame (reason at STATE_DEFAULT_LUMA)
  e  artifacts[5] no periodic row (scanline) pattern, no radial darkening, and no screen pixelation
                  (exec. summary item 3, §10.11). Radial darkening is ENFORCED ONLY on frames marked
                  flatField (the two grey-box ChartFlatGrey frames); on every other frame corner/centre
                  is informational, because room content sets it. A vignette is therefore caught by the
                  grey-box flat chart only. That is sufficient because the look chain is the same
                  FtfRecipeLook component in every scene: a vignette added to it shows on the chart.

Status per check: PASS, FAIL, N/A (could not be measured: counts as FAIL unless skipped), SKIP, and for checks listed in
the sidecar "expectFail" (negative controls): XFAIL (failed as expected), XPASS / XNA (did not fail: the control is broken).
Exit code 0 only if every applicable check is PASS, SKIP or XFAIL.

---------------------------------------------------------------------------------------------------
SIDECAR SCHEMA  (<image>.json next to <image>.png, or --meta file.json; every field optional)
---------------------------------------------------------------------------------------------------
{
  "scene":       "GreyBox",                  # free text, goes into the LOOK_LOG row
  "timeOfDay":   "evening" | "night" | "menu",
  "cameraState": "WalkingLit",               # FtfRecipeLook.CameraState name, or "Death"
  "resolution":  [1920, 1080],               # checked against the PNG size (warning if different)
  "expectLuma":  [22.0, 25.0],               # mean-luma pass range (8-bit BT.601 units)
  "bleedPx":     2.0,                        # (b) expected tap spacing in px; default from cameraState
                                             # (Menu 2.5, other states 2.0; no state: 2.0 or 2.5 accepted)
  "gitCommit":   "abc1234",                  # optional; else `git rev-parse --short HEAD`
  "capturedUtc": "2026-12-02T10:00:00Z",     # optional; else the time of the check
  "rois": {                                  # pixel rectangles [x, y, w, h], origin TOP-LEFT
    "darkFlat":       [[x, y, w, h], ...],   # (a) use these instead of the automatic search
    "verticalEdge":   [[...], ...],          # (b) search vertical edges only inside these
    "horizontalEdge": [[...], ...],          # (b) search horizontal edges only inside these
    "uiOverlay":      [[...], ...],          # (c) text drawn AFTER the filter: must be crisp
    "uiMenu":         [[...], ...],          # (c) text drawn BEFORE the filter: must be smeared
    "flatField":      false                  # (e) true = the frame is a uniformly lit flat card
  },
  "skip":  ["a", "b"],                       # checks that do not apply ("a".."e" or grain, bleed,
                                             # ui, luma, artifacts); replaces the state default
  "expectFail": ["b"],                       # negative-control captures: these checks are run and must FAIL.
                                             # FAIL -> XFAIL (counts as pass), PASS -> XPASS and N/A -> XNA (count as fail)
  "notes": "free text for the LOOK_LOG row"
}
UI ROIs must contain the text plus >= 32 px of plain background on the left and right (the trail
is looked for up to 30 px beside the glyphs). Edge ROIs need >= 70 px of flat surface on both sides
of each edge (the bleed reaches 43 px at bleed 2.0, 54 px in the menu, §4.1).
If the sidecar has no "skip", STATE_DEFAULT_SKIP below is used for its cameraState.
If it has no "expectLuma", STATE_DEFAULT_LUMA is used when the state has a §10.12 target.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import glob
import json
import math
import os
import subprocess
import sys

import numpy as np

# ===================================================================================================
# THRESHOLDS (named constants; each cites where it comes from)
# ===================================================================================================
# ---- (a) grain grid -------------------------------------------------------------------------------
GRAIN_LINES = 240                 # §4.1 row 4, §10.12 item 1: grid of 240 rows per screen height
GRAIN_FREQ_TOL = 0.015            # +-1.5 % (+-3.6 c/H): the report found the peak at "exactly 240/H" on
                                  # 7 heights (§4.3 table). Lossless captures land on 240.0 c/H every time
                                  # (86 of 86 passing frames, Unity and synthetic, 1080p and 1440p); the Hann
                                  # main lobe of the 4x padded spectrum is about +-2 c/H. Was 2.5 % (+-6 c/H)
                                  # until M2: a grain-free grey-box frame (LampEdge-grainOff, 1080p) showed a
                                  # content line at 236 c/H that the wider window accepted as the grid.
                                  # Rejects 200 / 256 / 480-row grids (17 % / 7 % / harmonic set) as before
GRAIN_SNR_MIN = 12.0              # peak / median spectrum. Report fig 9 shows 35-50 in JPEG frames;
                                  # pure noise gives max/median ~5-6 over the tolerance window
GRAIN_FOREIGN_MAX = 1.0           # "no stronger peak elsewhere" (brief): non-harmonic peak / 240 peak
GRAIN_DOMINANCE_MIN = 0.8         # the 240 line must be >= 80 % of the strongest line in the band.
                                  # A true 240 grid makes 240 the strongest line (1080p) or ties it
                                  # with its harmonics (1440p: 240/480/720 within ~15 %); a 480-row
                                  # grid at 1080p aliases a weak 240 line (~5 % of its 480 line)
GRAIN_HARMONICS = 8               # harmonics of 240 (aliased into 0..H/2) are not "foreign"
GRAIN_BAND_LO = 60.0              # c/H; below this content and lighting gradients dominate
DARKFLAT_TILE = 32                # px tile for the automatic dark-flat search
DARKFLAT_MAX_LUMA = 110.0         # "dark" (report: dark wall crops, fig 9); keeps away from clipping
DARKFLAT_MAX_RANGE = 8.0          # max-min of 9x9-box-blurred luma inside a tile (8-bit levels):
                                  # grain alone stays < ~5 (menu grain 0.033 x1.36), any edge exceeds
DARKFLAT_MIN_ROWS_FRAC = 0.25     # need valid dark-flat pixels in >= 25 % of the rows
GRAIN_STD_REF = (1.3, 1.9)        # informational: §4.3 table "std ~1.3-1.9 levels, brighten-only"
# ---- (b) bleed ---------------------------------------------------------------------------------------
EDGE_MIN_STEP = 20.0              # luma step (8-bit) for an edge to be measured
EDGE_STRIP = 40                   # rows (cols) averaged per edge sample; kills grain, keeps edges
BLEED_TAIL_WIN = 50               # px window for the chroma tail beside an edge: kernel reach is
                                  # 43 px at bleed 2.0, 54 px at 2.5 (§4.1 row 7, §4.3)
BLEED_REF_WIN = 16                # px plateau beyond the tail window used as the chroma reference
VEDGE_TAIL_WIN = 24               # px window above/below horizontal edges (vertical direction)
VEDGE_REF_WIN = 8
RIGHT_SHARE_MIN = 0.75            # right tail / (left + right): one-sided bleed ~0.95, symmetric 0.5,
                                  # mirrored ~0.05 ("nothing to the left", §1 item 1, §4.3)
TAIL_MIN_NORM = 0.008             # median mean-chroma-deviation in the 50-px right window / luma step.
                                  # Reference chain: ~0.014 on grey (luma-only) edges, 0.06-0.11 on
                                  # coloured ones; no bleed leaves ~0.002 (noise). 4x noise floor
BLEED_EXTENT90_RANGE = (6.0, 60.0)  # px from the luma 50 % point to where 90 % of the chroma change
                                  # is done. §4.3: predicted 26 px, real frames 11-20 px, visible
                                  # 20-40 px, reach 43 (54 menu); loose bounds catch "no bleed" and
                                  # a grossly scaled bleed only. The SIZE rule is the tap-spacing fit below
# Bleed SIZE (review R3, DECISIONS L31). The tap spacing in screen px is estimated per vertical edge
# and must match the preset: 2.0 px, 2.5 px in the menu (§4.1 row 7, §4.2), the same px at every
# resolution (§10.7: scaleBleedWithResolution = false). Method (_bleed_fit): the strip-mean RGB profile
# of an edge is split, by least squares with the report's transposed-YIQ matrices (§4.3), into the
# step response of the luma taps SY = E*kY and of the chroma taps SC = E*kC, where E is the unknown
# scene edge. For the true spacing b, SY*kC(b) == SC*kY(b) whatever E is (convolution commutes), so b
# is the grid value with the smallest mismatch. This cancels the scene edge, which the luma 10-90 %
# width, the ghost distance and the chroma extent do not: on the grey-box captures at bleed 2.0 they
# read 4.1-9.0 px, 9.5-16.5 px and 22-28 px depending on the edge (soft lamp-lit edges, bloom), and
# scene blur grows with resolution, so they cannot tell a 1440p frame with scaled bleed from content.
BLEED_FIT_GRID = (0.0, 6.0, 0.05) # px: candidate tap spacings (lo, hi, step)
BLEED_FIT_RES_MAX = 0.06          # an edge counts only if its mismatch (rms, in units of the step) is
                                  # <= 0.06. Measured: reference chain 0.003-0.043 (night, x2 gain grain);
                                  # grey-box rising edges 0.004-0.046; falling edges onto clamped black
                                  # (ChartBars, 151 -> 2 levels: the undershoot is cut at 0) 0.073-0.077
                                  # with a wrong b of 1.3-1.45. Scene features inside the window (a dark
                                  # crease 10 px after a LampEdge edge) give 0.023-0.05 and b 0.8-1.35:
                                  # these are outvoted by the median
BLEED_FIT_MAX_EDGES = 80          # edges fitted per frame (evenly spread over the samples)
STATE_BLEED_PX = {"Menu": 2.5}    # §4.1 row 7, §4.2: bleed 2.5 in the menu, 2.0 in every other preset
BLEED_PX_DEFAULT = 2.0
BLEED_PX_REL_RANGE = (0.8, 1.2)   # median fitted spacing / expected spacing. Controls (test_look_check.py):
                                  # reference chain 2.0 -> 2.00 (1080p, 1440p), menu 2.5 -> 2.50, x0.5 (1.0)
                                  # -> 1.05, x2 (4.0) -> 3.55 (window-limited, still far out), scaled with
                                  # resolution at 1440p (2.667) -> 2.65 (ratio 1.33), menu scaled (3.33) ->
                                  # 3.30, menu x0.5 -> 1.25, menu x2 -> 3.95. Real captures (Captures/greybox, 1080p and 1440p): bleed-2.0
                                  # states 1.85-2.05 (ratio 0.93-1.03), menu 2.50-2.55 (1.00-1.02);
                                  # evening Desk 1.75-1.83 (0.88-0.91). 0.8 sits between x0.5 (0.53) and
                                  # the lowest real frame (0.88); 1.2 between the highest real (1.03) and
                                  # resolution-scaled (1.32)
HWIDTH_REF = (2.0, 4.0)           # informational: §4.3 horizontal 10-90 % width (real 2.0-4.0). Content-
                                  # dependent on our captures (4.1-9.0 px at bleed 2.0): not a pass rule
GHOST_REF = (11.0, 15.0)          # informational: §10.12 item 2 "faint ghost edge about 11-15 px out".
                                  # Grey-box at bleed 2.0: 11.0-12.2 px on sharp chart/lamp edges, 14.3-16.5
                                  # on soft RoomWide edges, 9.5 on one night frame: not a pass rule
VWIDTH_MAX = 2.5                  # px; §4.3: vertical 10-90 % width 0.3-2.2 (pred. 0.8-1.6) + margin
VTAIL_MAX_RATIO = 0.5             # vertical chroma tail (above/below horizontal edges, noise-
                                  # subtracted) must stay below max(0.5 x horizontal right tail,
                                  # TAIL_MIN_NORM): i.e. below what counts as a visible trail
                                  # ("nothing vertically", §1 item 1, §4.3 kernel shape)
MIN_VEDGES = 2                    # vertical-edge samples needed
MIN_HEDGES = 2                    # horizontal-edge samples needed
# ---- (c) UI ------------------------------------------------------------------------------------------
UI_DIST = 30                      # px beside glyphs searched for a trail (menu trail ~25 px, §4.3 UI)
UI_MIN_DIST = 3                   # ignore the first 2 px (glyph anti-aliasing is symmetric)
# trail = (mean RGB deviation right of the text - same left of it) / text contrast, background-
# corrected per row. Crisp overlay text ~0.00-0.01, text through the recipe chain 0.03-0.2
UI_TRAIL_MAX_OVERLAY = 0.02       # overlay: no colour trail (§10.12 item 3, §4.3 UI row)
UI_TRAIL_MIN_MENU = 0.025         # menu: must carry a trail (§10.12 item 3)
UI_EDGE_WIDTH_X_MAX_OVERLAY = 2.0 # px; overlay: median 10-90 % width of glyph edges along x (the bleed
                                  # direction). Fig 5 / §4.3 UI row: overlay subtitle edges "about 1-2 px",
                                  # 3D/filtered edges 2.0-4.0 px horizontally (§4.3 table). Measured: overlay
                                  # 0.9-1.6 px (PIL text and TextMesh Pro SDF text, white and #F4E352, 1080p
                                  # and 1440p); text through the recipe chain 3.0-5.3 px
UI_EDGE_ANISO_MAX_OVERLAY = 1.3   # overlay: x width / y width. Anti-aliasing (TMP SDF, supersampling)
                                  # widens both axes alike (measured 0.7-1.0); the one-sided horizontal
                                  # kernel widens x only (filtered text 1.65-2.2), §4.3 "horizontal
                                  # structures stay sharp in the vertical"
UI_MIN_EDGES = 30                 # glyph edges needed for the width measures
# Informational only: "sharpness" (90th pct of the adjacent-pixel luma step / contrast). It was the
# overlay rule up to M1 (>= 0.7) but depends on the anti-aliasing: TMP SDF text gives 0.70 +- 0.01 at
# 1080p and 1440p (one 1440p capture 0.698), PIL text 1.0, so it cannot separate reliably near 0.7.
# ---- (d) luma ----------------------------------------------------------------------------------------
LUMA_WEIGHTS = (0.299, 0.587, 0.114)   # BT.601 on 8-bit gamma values (as the report measures)
BLACK_P1_MAX = 6.0                # 1st-percentile luma: fig 30 "blacks not lifted (1st percentile
                                  # 1-6 for most groups)". Grain is brighten-only but h^3 is near 0
                                  # in ~10 % of cells, so even x2.0 gain keeps p1 of black areas ~0-2
# defaults when the sidecar gives no expectLuma (§10.12 item 4 nominal values, +-15 % per frame)
# (WalkingLit / SeatedLit only exist in the evening scene, WalkingDark only at night, §4.2)
STATE_DEFAULT_LUMA = {"WalkingLit": 23.5, "SeatedLit": 23.5, "WalkingDark": 12.5, "Menu": 23.0}
DEFAULT_LUMA_TOL = 0.15           # per-frame tool tolerance (23.5 -> 19.98-27.02), wider than §10.12's
                                  # "23-24" on purpose (Lead decision, review R10, DECISIONS L32): the
                                  # report's number is a scene AVERAGE over a longplay's walking seconds;
                                  # single poses vary around it, and bake-to-bake variation is about +-0.8.
                                  # The Lead's approval rule is stricter than this tool: the two views the
                                  # report names (evening walking in the living room, sofa) must read
                                  # 23-24 in the built player
# ---- (e) artifacts -----------------------------------------------------------------------------------
SCANLINE_PERIODS = range(2, 9)    # row periods tested: H/2 ... H/8 cycles per screen height
SCANLINE_SNR_MAX = 25.0           # line power / local median in the row-mean difference spectrum
SCANLINE_MIN_PP = 0.5             # ... AND the pattern's peak-to-peak amplitude (row means folded at that
                                  # period, trend removed) must reach 0.5 of an 8-bit level. §10.12 item 5 is
                                  # about a visible pattern; a scanline overlay modulates rows by percent
                                  # (-10 % control: 1-3 levels). On very smooth frames (16-px BlurHole of the
                                  # drowsy states) the SNR alone flagged a 0.1-level alternation (M1 fix round)
VIGNETTE_MIN_RATIO = 0.95         # judged ONLY on flatField frames (see header, check e). Flat field: corner/centre luma (§4.1 "Not in the stack": no
                                  # vignette; fig 30 measured 1.02 for Ep1 frames). 5 % allows an
                                  # imperfectly lit card
VIGNETTE_CORNER = 0.10            # corner patch size (fraction of W and H)
VIGNETTE_CENTRE = 0.20            # centre patch size
PIXEL_RUN_MIN = 3                 # columns in runs of >= 3 identical columns count as pixelated.
                                  # The recipe itself can make PAIRS of identical columns in flat
                                  # areas (2-px point-sampled taps over 6-px grain cells at 1440p)
PIXEL_DUP_COL_MAX = 0.10          # max fraction of columns in such runs. Full-res output (exec.
                                  # summary item 3, §10.11) has ~0; NN pixelation to 320 rows ~1.0
PIXEL_DUP_ROW_MAX = 0.50          # ... AND identical adjacent rows. The 240-row grain makes rows
                                  # repeat inside a cell on flat content (~0.2 of rows in the test
                                  # scenes); NN pixelation to 320 rows gives ~0.7. Both axes must look
                                  # blocky, so flat frames without grain are not called pixelated
# ---- states ------------------------------------------------------------------------------------------
STATE_DEFAULT_SKIP = {            # §4.2 / §10.5: states whose extras defeat a check by design
    "DrowsyBedLit": ["a", "b"],   # 16-px BlurHole + dream warp blur grain and edges (§4.1 rows 10-11)
    "DrowsyBedDark": ["a", "b"],
    "Death": ["a", "b", "e"],     # 382x576 Real VHS downsample: no 240 grid by design (fig 6)
}
CHECK_IDS = ["a", "b", "c", "d", "e"]
CHECK_NAMES = {"a": "grain", "b": "bleed", "c": "ui", "d": "luma", "e": "artifacts"}
_NAME_TO_ID = {v: k for k, v in CHECK_NAMES.items()}


# ===================================================================================================
# helpers
# ===================================================================================================
def load_rgb(path: str) -> np.ndarray:
    from PIL import Image
    im = Image.open(path)
    if im.mode not in ("RGB", "RGBA"):
        im = im.convert("RGB")
    return np.asarray(im, dtype=np.float32)[..., :3]


def luma(rgb):
    w = LUMA_WEIGHTS
    return rgb[..., 0] * w[0] + rgb[..., 1] * w[1] + rgb[..., 2] * w[2]


def chroma(rgb):
    """BT.601 Cb, Cr (8-bit units, no offset) -> (..., 2)."""
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    cb = -0.168736 * r - 0.331264 * g + 0.5 * b
    cr = 0.5 * r - 0.418688 * g - 0.081312 * b
    return np.stack([cb, cr], -1)


def box_filter(a, ry, rx):
    """Mean over a (2ry+1) x (2rx+1) window, edge-replicated."""
    p = np.pad(a.astype(np.float64), ((ry + 1, ry), (rx + 1, rx)), mode="edge")
    c = p.cumsum(0).cumsum(1)
    s = c[2 * ry + 1:, 2 * rx + 1:] - c[:-2 * ry - 1, 2 * rx + 1:] - c[2 * ry + 1:, :-2 * rx - 1] \
        + c[:-2 * ry - 1, :-2 * rx - 1]
    return (s / ((2 * ry + 1) * (2 * rx + 1))).astype(np.float32)


def roi_mask(shape, rois):
    m = np.zeros(shape, bool)
    for x, y, w, h in rois or []:
        m[max(y, 0):max(y + h, 0), max(x, 0):max(x + w, 0)] = True
    return m


def _f(v, nd=2):
    if v is None or (isinstance(v, float) and not math.isfinite(v)):
        return None
    return round(float(v), nd)


def _alias(f, H):
    """Fold a frequency in cycles/screen-height into [0, H/2]."""
    f = f % H
    return H - f if f > H / 2 else f


def _crossing(s, level, start):
    """First sub-pixel position >= start where s rises through level (s[start] < level)."""
    for i in range(start + 1, len(s)):
        if s[i] >= level and s[i - 1] < level:
            d = s[i] - s[i - 1]
            return i - 1 + ((level - s[i - 1]) / d if d else 0.0)
    return None


# ===================================================================================================
# (a) grain grid
# ===================================================================================================
def find_dark_flat(Y, exclude):
    H, W = Y.shape
    T = DARKFLAT_TILE
    blur = box_filter(Y, 4, 4)
    mask = np.zeros((H, W), bool)
    for y0 in range(0, H - T + 1, T):
        for x0 in range(0, W - T + 1, T):
            t = Y[y0:y0 + T, x0:x0 + T]
            b = blur[y0:y0 + T, x0:x0 + T]
            if t.mean() <= DARKFLAT_MAX_LUMA and t.max() < 250 and b.max() - b.min() <= DARKFLAT_MAX_RANGE:
                mask[y0:y0 + T, x0:x0 + T] = True
    mask &= ~exclude
    return mask


def check_grain(Y, rois, exclude):
    H, W = Y.shape
    res = {"id": "a", "name": "grain"}
    if rois:
        mask = roi_mask(Y.shape, rois) & ~exclude
        res["region"] = "sidecar/--roi"
    else:
        mask = find_dark_flat(Y, exclude)
        res["region"] = "auto"
    pair = mask[1:] & mask[:-1]
    cnt = pair.sum(1)
    d = np.abs(np.diff(Y, axis=0)) * pair
    valid = cnt >= 32
    res["dark_flat_pixels"] = int(mask.sum())
    res["valid_rows"] = int(valid.sum())
    if valid.sum() < DARKFLAT_MIN_ROWS_FRAC * H:
        res.update(status="N/A", reason=f"no suitable dark flat region (valid rows {int(valid.sum())} "
                                        f"< {DARKFLAT_MIN_ROWS_FRAC:.0%} of {H})")
        return res
    m = np.zeros(H - 1)
    m[valid] = d[valid].sum(1) / cnt[valid]
    m[~valid] = m[valid].mean()
    m -= m.mean()
    m *= np.hanning(len(m))
    nfft = 4 * H
    P = np.abs(np.fft.rfft(m, nfft)) ** 2
    fch = np.arange(len(P)) * H / nfft                      # cycles per screen height
    band = (fch >= GRAIN_BAND_LO) & (fch <= H / 2)
    nl = min(GRAIN_LINES, H)
    tol = GRAIN_FREQ_TOL * nl
    family = sorted({_alias(k * nl, H) for k in range(1, GRAIN_HARMONICS + 1)})
    near = np.zeros_like(band)
    for f in family:
        near |= np.abs(fch - f) <= max(tol, 2.0)
    win = band & (np.abs(fch - nl) <= tol)
    med = float(np.median(P[band & ~near])) if (band & ~near).any() else float(np.median(P[band]))
    pk_i = int(np.argmax(np.where(win, P, -1)))
    peak = float(P[pk_i])
    snr = peak / med if med > 0 else (float("inf") if peak > 0 else 0.0)
    foreign = band & ~near
    fo_i = int(np.argmax(np.where(foreign, P, -1)))
    glob_i = int(np.argmax(np.where(band, P, -1)))
    # grain amplitude (informational): high-pass luma on the mask
    hp = (Y - box_filter(Y, 8, 16))[mask]
    std = float(hp.std())
    skew = float(((hp - hp.mean()) ** 3).mean() / std ** 3) if std > 0 else 0.0
    res.update(
        peak_cph=_f(fch[pk_i], 1), peak_snr=_f(snr, 1), expected_cph=nl, tol_cph=_f(tol, 1),
        cell_height_px=_f(H / nl, 2),
        strongest_cph=_f(fch[glob_i], 1), strongest_snr=_f(P[glob_i] / med if med > 0 else float("inf"), 1),
        foreign_peak_cph=_f(fch[fo_i], 1), foreign_ratio=_f(P[fo_i] / peak if peak > 0 else float("inf"), 3),
        harmonic_family_cph=[_f(f, 1) for f in family],
        grain_std=_f(std, 2), grain_skew=_f(skew, 2), grain_std_ref=list(GRAIN_STD_REF),
    )
    dom = peak / float(P[glob_i]) if P[glob_i] > 0 else 0.0
    res["dominance"] = _f(dom, 3)
    foreign_ratio = P[fo_i] / peak if peak > 0 else float("inf")      # no division by zero on a grain-free ROI
    ok = snr >= GRAIN_SNR_MIN and foreign_ratio < GRAIN_FOREIGN_MAX and dom >= GRAIN_DOMINANCE_MIN
    reason = []
    if dom < GRAIN_DOMINANCE_MIN:
        reason.append(f"240 line is not the dominant one (strongest at {fch[glob_i]:.0f} c/H, "
                      f"240 = {dom:.2f} of it)")
    if snr < GRAIN_SNR_MIN:
        reason.append(f"no line at {nl} c/H (SNR {snr:.1f} < {GRAIN_SNR_MIN})")
    if peak > 0 and foreign_ratio >= GRAIN_FOREIGN_MAX:
        reason.append(f"stronger non-240 peak at {fch[fo_i]:.0f} c/H")
    res.update(status="PASS" if ok else "FAIL",
               reason="; ".join(reason) or f"peak {fch[pk_i]:.1f} c/H, SNR {snr:.0f}")
    return res


# ===================================================================================================
# (b) bleed
# ===================================================================================================
def _edge_samples(Y, C, mask, tail_win, ref_win, lplat, rplat, max_samples=400):
    """Find edges along axis 1 (x) of Y (strip-averaged over EDGE_STRIP rows) and measure them.
    lplat/rplat: (a, b) offsets of the luma plateaus relative to the candidate position."""
    H, W = Y.shape
    out = []
    S = EDGE_STRIP
    need_l = tail_win + ref_win + 6
    need_r = tail_win + ref_win + 6
    for r0 in range(0, H - S + 1, S):
        rows = slice(r0, r0 + S)
        mrow = mask[rows].all(0)
        if not mrow.any():
            continue
        p = Y[rows].mean(0)
        g = np.zeros(W)
        g[4:-4] = p[8:] - p[:-8]
        cand = np.where((np.abs(g) >= EDGE_MIN_STEP) & mrow)[0]
        taken = -10 ** 9
        for xe in cand:
            if xe - taken < 12:
                continue
            lo, hi = max(xe - 8, 0), min(xe + 9, W)
            if abs(g[xe]) < np.abs(g[lo:hi]).max():
                continue
            if xe - need_l - 10 < 0 or xe + need_r + 30 >= W:
                continue
            YL = p[xe + lplat[0]:xe + lplat[1]].mean()
            YR = p[xe + rplat[0]:xe + rplat[1]].mean()
            step = YR - YL
            if abs(step) < EDGE_MIN_STEP:
                continue
            s = (p - YL) / step
            st = xe - 12
            if s[st] >= 0.1:
                continue
            x10 = _crossing(s, 0.1, st)
            x50 = _crossing(s, 0.5, st)
            x90 = _crossing(s, 0.9, st)
            if x10 is None or x50 is None or x90 is None or x90 - x10 > 20:
                continue
            i10, i90 = int(math.floor(x10)), int(math.ceil(x90))
            # flat surround: left side untouched, right side beyond the luma ringing
            tol = 0.2 * abs(step) + 3.0
            left = p[i10 - need_l:i10 - 1]
            right = p[i90 + 20:i90 + need_r]
            if i10 - need_l < 0 or i90 + need_r > W:
                continue
            if np.abs(left - YL).max() > tol or np.abs(right - YR).max() > tol:
                continue
            # every row must carry the step (no edge ends / slants inside the strip)
            yl_r = Y[rows, xe + lplat[0]:xe + lplat[1]].mean(1)
            yr_r = Y[rows, xe + rplat[0]:xe + rplat[1]].mean(1)
            if np.any(np.sign(yr_r - yl_r) != np.sign(step)) or np.any(np.abs(yr_r - yl_r) < 0.5 * abs(step)):
                continue
            c = C[rows].mean(0)                                     # (W, 2)
            CL = c[i10 - tail_win - ref_win:i10 - tail_win].mean(0)
            CR = c[i90 + tail_win:i90 + tail_win + ref_win].mean(0)
            eL = np.linalg.norm(c[i10 - tail_win:i10] - CL, axis=1)
            eR = np.linalg.norm(c[i90 + 1:i90 + 1 + tail_win] - CR, axis=1)
            # noise floor: the same deviation measure inside the reference plateaus themselves
            nL = float(np.linalg.norm(c[i10 - tail_win - ref_win:i10 - tail_win] - CL, axis=1).mean())
            nR = float(np.linalg.norm(c[i90 + tail_win:i90 + tail_win + ref_win] - CR, axis=1).mean())
            tl, tr = max(float(eL.mean()) - nL, 0.0), max(float(eR.mean()) - nR, 0.0)
            # extent: where the chroma deviation from the right plateau drops below 10 % / 8 %
            eR_full = np.linalg.norm(c[i10:i90 + 1 + tail_win] - CR, axis=1)
            emax = float(eR_full.max())
            ext90 = ext8 = None
            if emax >= 2.0:
                above = np.where(eR_full > 0.1 * emax)[0]
                ext90 = float(i10 + above[-1] + 1 - x50)
                above8 = np.where(eR_full > 0.08 * emax)[0]
                ext8 = float(i10 + above8[-1] + 1 - x50)
            # luma ghost: steepest return from the overshoot, 3..25 px right of x50
            seg = s[i90:int(x50) + 26]
            ghost = None
            if len(seg) > 3:
                ds = np.diff(seg)
                j = int(np.argmin(ds))
                if ds[j] < -0.02:
                    ghost = float(i90 + j + 0.5 - x10)
            out.append(dict(pos=int(xe), strip=int(r0), step=float(step), x10=x10, x50=x50, x90=x90,
                            width=float(x90 - x10), tail_left=tl / abs(step), tail_right=tr / abs(step),
                            right_share=tr / (tl + tr) if tl + tr > 0 else 0.5, noise=(nL + nR) / 2 / abs(step), chroma_peak=emax,
                            extent90=ext90, extent8=ext8, overshoot=float(seg.max() - 1) if len(seg) else None,
                            ghost=ghost))
            taken = xe
            if len(out) >= max_samples:
                return out
    return out


def _round_sample(e):
    return {k: (_f(val, 3) if isinstance(val, (float, np.floating)) else val) for k, val in e.items()}


def _med(vals):
    v = [x for x in vals if x is not None]
    return float(np.median(v)) if v else None


# Recipe constants for the size fit, copied from FtfRecipeCommon.hlsl (same as Tools/ftf_reference.py;
# test_look_check.py asserts they are identical). The checker stays standalone (numpy + Pillow only).
_FTF_RGB2YIQ = np.array([[0.2989, 0.5959, 0.2115], [0.5870, -0.2744, -0.5229], [0.1140, -0.3216, 0.3114]])
_FTF_YIQ2RGB = np.array([[1.000196, 1.000073, 0.999989], [0.955984, -0.271989, -1.106017],
                         [0.621137, -0.647014, 1.702974]])
_FTF_LUMA_W = np.array([0.15869, 0.48605, 0.33810, 0.15869, 0.01121, -0.06666, -0.07528, -0.04335,
                        -0.00587, 0.01512, 0.01671, 0.00850, 0.00116, -0.00083, 0.00061, 0.00171,
                        0.00077, -0.00116, -0.00222, -0.00173, -0.00051, 0.00030])
_FTF_CHROMA_W = np.array([0.10098, 0.09722, 0.09259, 0.08723, 0.08129, 0.07494, 0.06833, 0.06164,
                          0.05500, 0.04855, 0.04239, 0.03661, 0.03128, 0.02645, 0.02211, 0.01829,
                          0.01496, 0.01211, 0.00969, 0.00768, 0.00601, 0.00466])
_BGRID = np.round(np.arange(BLEED_FIT_GRID[0], BLEED_FIT_GRID[1] + 1e-9, BLEED_FIT_GRID[2]), 3)
# tap k of the recipe reads floor(x + 0.5 - (k + 0.5) * b): a delay of ceil((k + 0.5) * b - 0.5) px
_BDELAYS = np.array([[int(math.ceil((k + 0.5) * b - 0.5)) for k in range(len(_FTF_LUMA_W))] for b in _BGRID])


def _bleed_fit(rgb, e, lplat=(-40, -12)):
    """Tap spacing (px) that best explains one vertical-edge sample, and the rms mismatch (step units).
    See BLEED_FIT_* above. Returns (b, residual) or None."""
    S = EDGE_STRIP
    r0, xe = e["strip"], e["pos"]
    i10, i90 = int(math.floor(e["x10"])), int(math.ceil(e["x90"]))
    W = rgb.shape[1]
    lo, hi = i10 - 12, i90 + BLEED_TAIL_WIN + BLEED_REF_WIN
    if lo < 0 or hi > W:
        return None
    p = rgb[r0:r0 + S].mean(0).astype(np.float64)                    # (W, 3) strip-mean RGB
    left = p[xe + lplat[0]:xe + lplat[1]].mean(0)
    right = p[i90 + BLEED_TAIL_WIN:hi].mean(0)                      # beyond the 50-px tail window
    myiq = _FTF_RGB2YIQ @ (right - left)                            # the step in the bleed's YIQ space
    A = np.stack([_FTF_YIQ2RGB[:, 0] * myiq[0], _FTF_YIQ2RGB[:, 1:] @ myiq[1:]], 1)   # RGB per unit SY, SC
    if np.linalg.norm(A[:, 0]) < 1e-6 or np.linalg.norm(A[:, 1]) < 1e-6:
        return None
    sol = np.linalg.lstsq(A, (p[lo:hi] - left).T, rcond=None)[0]    # (2, n): SY(x), SC(x), 0 -> 1
    n = hi - lo
    pad = int(_BDELAYS.max()) + 1
    idx = np.arange(n)[None, None, :] - _BDELAYS[:, :, None] + pad   # (grid, taps, n)
    sy = np.concatenate([np.zeros(pad), sol[0]])[idx]               # left of the window: settled (0)
    sc = np.concatenate([np.zeros(pad), sol[1]])[idx]
    a = np.einsum("k,gkn->gn", _FTF_CHROMA_W, sy)                   # SY * kC(b)
    c = np.einsum("k,gkn->gn", _FTF_LUMA_W, sc)                     # SC * kY(b)
    err = np.sqrt(((a - c) ** 2).mean(1))
    j = int(np.argmin(err))
    return float(_BGRID[j]), float(err[j])


def expected_bleed_px(state, meta):
    """(expected tap spacing in px or None, source). None = state unknown: accept 2.0 and 2.5."""
    if meta.get("bleedPx") is not None:
        return float(meta["bleedPx"]), "sidecar bleedPx"
    if state:
        return float(STATE_BLEED_PX.get(state, BLEED_PX_DEFAULT)), f"preset {state}"
    return None, "no cameraState: 2.0 (gameplay) or 2.5 (menu) accepted"


def check_bleed(rgb, Y, rois_v, rois_h, exclude, state=None, meta=None):
    res = {"id": "b", "name": "bleed"}
    C = chroma(rgb)
    H, W = Y.shape
    mv = roi_mask(Y.shape, rois_v) if rois_v else np.ones_like(exclude)
    mh = roi_mask(Y.shape, rois_h) if rois_h else np.ones_like(exclude)
    v = _edge_samples(Y, C, mv & ~exclude, BLEED_TAIL_WIN, BLEED_REF_WIN, (-40, -12), (24, 40))
    h = _edge_samples(Y.T, C.transpose(1, 0, 2), (mh & ~exclude).T, VEDGE_TAIL_WIN, VEDGE_REF_WIN,
                      (-24, -10), (10, 24))
    res["n_vertical_edges"] = len(v)
    res["n_horizontal_edges"] = len(h)
    if len(v) < MIN_VEDGES or len(h) < MIN_HEDGES:
        res.update(status="N/A", reason=f"not enough measurable edges (vertical {len(v)}, horizontal "
                                        f"{len(h)}; need {MIN_VEDGES}/{MIN_HEDGES} with >= 70 px flat surround)")
        return res
    share = _med([e["right_share"] for e in v])
    tr = _med([e["tail_right"] for e in v])
    tl = _med([e["tail_left"] for e in v])
    ext90 = _med([e["extent90"] for e in v])
    ext8 = _med([e["extent8"] for e in v])
    hw = _med([e["width"] for e in v])
    vw = _med([e["width"] for e in h])
    vt = _med([max(e["tail_left"], e["tail_right"]) for e in h])
    res.update(right_share=_f(share, 3), tail_right_norm=_f(tr, 3), tail_left_norm=_f(tl, 3),
               asymmetry_ratio=_f(tr / tl if tl and tl > 0 else float("inf"), 1),
               extent90_px=_f(ext90, 1), extent8_px=_f(ext8, 1),
               ghost_px_from_x10=_f(_med([e["ghost"] for e in v]), 1),
               overshoot=_f(_med([e["overshoot"] for e in v]), 3),
               hwidth_px=_f(hw, 2), vwidth_px=_f(vw, 2), vertical_tail_norm=_f(vt, 3),
               hwidth_ref=list(HWIDTH_REF), ghost_ref=list(GHOST_REF), vwidth_max=VWIDTH_MAX)
    # size: tap spacing fitted per edge (BLEED_FIT_*), median over the edges that fit
    step_i = max(1, int(math.ceil(len(v) / BLEED_FIT_MAX_EDGES)))
    fits = []
    for e in v[::step_i]:
        fr = _bleed_fit(rgb, e)
        if fr is not None:
            e["bleed_fit_px"], e["bleed_fit_res"] = fr
            fits.append(fr)
    good = [b for b, r in fits if r <= BLEED_FIT_RES_MAX]
    exp_px, exp_src = expected_bleed_px(state, meta or {})
    if exp_px is None:
        lim = (BLEED_PX_REL_RANGE[0] * BLEED_PX_DEFAULT, BLEED_PX_REL_RANGE[1] * STATE_BLEED_PX["Menu"])
    else:
        lim = (BLEED_PX_REL_RANGE[0] * exp_px, BLEED_PX_REL_RANGE[1] * exp_px)
    bpx = float(np.median(good)) if len(good) >= MIN_VEDGES else None
    res.update(bleed_px_fit=_f(bpx, 2), bleed_px_expected=exp_px, bleed_px_expected_source=exp_src,
               bleed_px_range=[_f(lim[0], 2), _f(lim[1], 2)], bleed_fit_edges=len(good),
               bleed_fit_rejected=len(fits) - len(good))
    reason = []
    size_na = None
    if bpx is None:
        size_na = (f"bleed size not measurable ({len(good)} edges fit the recipe kernel, need {MIN_VEDGES}; "
                   f"{len(fits) - len(good)} rejected)")
    elif not (lim[0] <= bpx <= lim[1]):
        reason.append(f"bleed size {bpx:.2f} px outside {lim[0]:.2f}-{lim[1]:.2f} px ({exp_src}"
                      f"{'' if exp_px is None else f', expected {exp_px:g} px'}; same px at every resolution, §10.7)")
    if share < RIGHT_SHARE_MIN:
        reason.append(f"trail not right-only (right share {share:.2f} < {RIGHT_SHARE_MIN})")
    if tr < TAIL_MIN_NORM:
        reason.append(f"no right trail ({tr:.3f} < {TAIL_MIN_NORM})")
    if ext90 is None or not (BLEED_EXTENT90_RANGE[0] <= ext90 <= BLEED_EXTENT90_RANGE[1]):
        reason.append(f"chroma extent90 {ext90} px outside {BLEED_EXTENT90_RANGE}")
    if vw > VWIDTH_MAX:
        reason.append(f"horizontal edges soft vertically ({vw:.2f} px > {VWIDTH_MAX})")
    vt_lim = max(VTAIL_MAX_RATIO * tr, TAIL_MIN_NORM)
    if vt > vt_lim:
        reason.append(f"vertical colour tail ({vt:.3f} > {vt_lim:.3f})")
    if hw <= vw:
        reason.append("vertical edges not softer than horizontal ones")
    if reason:
        res.update(status="FAIL", reason="; ".join(reason + ([size_na] if size_na else [])))
    elif size_na:
        res.update(status="N/A", reason=size_na)
    else:
        res.update(status="PASS", reason=f"right share {share:.2f}, bleed {bpx:.2f} px (expect {lim[0]:.2f}-"
                                         f"{lim[1]:.2f}), extent90 {ext90:.0f} px, widths H {hw:.1f} / V {vw:.1f} px")
    res["vertical_edge_samples"] = [_round_sample(e) for e in v[:60]]
    res["horizontal_edge_samples"] = [_round_sample(e) for e in h[:60]]
    return res


# ===================================================================================================
# (c) UI
# ===================================================================================================
def _run_dist(g):
    """For a boolean row array g (W,), distance to the nearest True strictly to the left / right."""
    W = g.shape[-1]
    idx = np.arange(W)
    last = np.where(g, idx, -10 ** 6)
    last = np.maximum.accumulate(last, axis=-1)
    dl = idx - np.concatenate([np.full(g.shape[:-1] + (1,), -10 ** 6), last[..., :-1]], -1)
    nxt = np.where(g, idx, 10 ** 6)
    nxt = np.minimum.accumulate(nxt[..., ::-1], axis=-1)[..., ::-1]
    dr = np.concatenate([nxt[..., 1:], np.full(g.shape[:-1] + (1,), 10 ** 6)], -1) - idx
    return dl, dr


def _glyph_edge_widths(n, max_span=12):
    """10-90 % widths (px, sub-pixel) of glyph edges along axis 1 of n (0 = background, 1 = glyph core).
    An edge counts only if it has >= 2 px of plain background (n < 0.1) on one side and >= 2 px of glyph core
    (n >= 0.9) on the other, within max_span px: thin strokes that never reach the core are not measured."""
    out = []
    for row in n:
        lo = row < 0.1
        hi = row >= 0.9
        W = len(row)
        i = 1
        while i < W - 2:
            if lo[i] and lo[i - 1]:
                # rising edge: background at i-1, i -> core at j, j+1
                j = i + 1
                while j < min(i + max_span, W - 1) and not hi[j]:
                    j += 1
                if j < W - 1 and hi[j] and hi[j + 1] and j - i <= max_span:
                    seg = row[i:j + 1]
                    if np.all(np.diff(seg) >= -0.05):
                        x10 = _crossing(seg, 0.1, 0)
                        x90 = _crossing(seg, 0.9, 0)
                        if x10 is not None and x90 is not None:
                            out.append(x90 - x10)
                    i = j
                    continue
            if hi[i] and hi[i - 1]:
                # falling edge: core at i-1, i -> background at j, j+1 (measured mirrored)
                j = i + 1
                while j < min(i + max_span, W - 1) and not lo[j]:
                    j += 1
                if j < W - 1 and lo[j] and lo[j + 1] and j - i <= max_span:
                    seg = 1.0 - row[i:j + 1]
                    if np.all(np.diff(seg) >= -0.05):
                        x10 = _crossing(seg, 0.1, 0)
                        x90 = _crossing(seg, 0.9, 0)
                        if x10 is not None and x90 is not None:
                            out.append(x90 - x10)
                    i = j
                    continue
            i += 1
    return out


def measure_ui_roi(rgb, roi):
    x, y, w, h = roi
    sub = rgb[max(y, 0):y + h, max(x, 0):x + w]
    Y = luma(sub)
    C = chroma(sub)
    if sub.shape[0] < 8 or sub.shape[1] < 2 * UI_DIST + 8:
        return {"status": "N/A", "reason": "ROI too small"}
    border = np.concatenate([Y[:4].ravel(), Y[-4:].ravel(), Y[:, :4].ravel(), Y[:, -4:].ravel()])
    ybg = float(np.median(border))
    dev = np.abs(Y - ybg)
    contrast = float(np.percentile(dev, 99.5))
    if contrast < 20:
        return {"status": "N/A", "reason": f"no text found (contrast {contrast:.1f} levels)"}
    g = dev >= 0.5 * contrast
    dl, dr = _run_dist(g)
    d0 = UI_MIN_DIST
    R = (~g) & (dl >= d0) & (dl <= UI_DIST) & (dr > UI_DIST)
    L = (~g) & (dr >= d0) & (dr <= UI_DIST) & (dl > UI_DIST)
    F = (~g) & (dl > UI_DIST) & (dr > UI_DIST)
    if R.sum() < 20 or L.sum() < 20 or F.sum() < 50:
        return {"status": "N/A", "reason": "ROI lacks plain background beside the text "
                                           f"(need >= {UI_DIST + 2} px left and right)"}
    # background colour per row (median of far-from-text pixels of that row; ROI median fallback)
    bg_all = np.median(sub[F], axis=0)
    bg = np.empty((sub.shape[0], 3), np.float32)
    for i in range(sub.shape[0]):
        fi = F[i]
        bg[i] = np.median(sub[i][fi], axis=0) if fi.sum() >= 8 else bg_all
    e = np.linalg.norm(sub - bg[:, None, :], axis=-1)        # RGB deviation: chroma trail + luma ghost
    floor = float(e[F].mean())
    er, el = float(e[R].mean()) - floor, float(e[L].mean()) - floor
    trail = (er - el) / contrast                              # one-sided excess, background cancels
    # sharpness: steepest adjacent-pixel luma step at glyph edges / contrast (informational)
    edge = g[:, 1:] ^ g[:, :-1]
    dx = np.abs(np.diff(Y, axis=1))
    sharp = float(np.percentile(dx[edge], 90)) / contrast if edge.any() else None
    # glyph edge widths along x (the bleed direction) and along y, background -> glyph core (0..1)
    nrm = np.clip((Y - ybg) / (np.sign(np.median(Y[g]) - ybg) * contrast if g.any() else contrast), 0, None)
    wx = _glyph_edge_widths(nrm)
    wy = _glyph_edge_widths(nrm.T)
    return {"trail": _f(trail, 3), "right": _f(er / contrast, 3), "left": _f(el / contrast, 3),
            "contrast": _f(contrast, 1), "sharpness": _f(sharp, 3), "bg_luma": _f(ybg, 1),
            "noise_floor": _f(floor, 2),
            "edge_width_x": _f(float(np.median(wx)), 2) if wx else None, "n_edges_x": len(wx),
            "edge_width_y": _f(float(np.median(wy)), 2) if wy else None, "n_edges_y": len(wy)}


def check_ui(rgb, overlay, menu):
    res = {"id": "c", "name": "ui", "rois": []}
    if not overlay and not menu:
        res.update(status="SKIP", reason="no UI ROI declared (nothing to check)")
        return res
    allok = True
    na = False
    for mode, rois in (("overlay", overlay), ("menu", menu)):
        for roi in rois:
            m = measure_ui_roi(rgb, roi)
            m.update(mode=mode, roi=list(roi))
            if m.get("status") == "N/A":
                na = True
            elif mode == "overlay":
                wx, wy = m.get("edge_width_x"), m.get("edge_width_y")
                if m["n_edges_x"] < UI_MIN_EDGES or m["n_edges_y"] < UI_MIN_EDGES or not wy:
                    m.update(status="N/A", reason=f"too few measurable glyph edges ({m['n_edges_x']} x, "
                                                  f"{m['n_edges_y']} y; need {UI_MIN_EDGES})")
                    na = True
                    res["rois"].append(m)
                    continue
                aniso = wx / wy
                m["edge_aniso"] = _f(aniso, 2)
                ok = (m["trail"] <= UI_TRAIL_MAX_OVERLAY and wx <= UI_EDGE_WIDTH_X_MAX_OVERLAY
                      and aniso <= UI_EDGE_ANISO_MAX_OVERLAY)
                m["status"] = "PASS" if ok else "FAIL"
                m["verdict"] = "crisp" if ok else "smeared"
                allok &= ok
            else:
                ok = m["trail"] >= UI_TRAIL_MIN_MENU
                m["status"] = "PASS" if ok else "FAIL"
                m["verdict"] = "smeared" if ok else "crisp (no trail)"
                allok &= ok
            res["rois"].append(m)
    if na:
        res.update(status="N/A", reason="; ".join(f"{r['mode']} {r['roi']}: {r['reason']}" for r in res["rois"] if r.get("status") == "N/A"))
    else:
        res.update(status="PASS" if allok else "FAIL",
                   reason=", ".join(f"{r['mode']} {r['verdict']} (trail {r['trail']:.3f}, edge x {r.get('edge_width_x')} px"
                                    f"{', x/y ' + str(r['edge_aniso']) if 'edge_aniso' in r else ''})" for r in res["rois"]))
    return res


# ===================================================================================================
# (d) luma
# ===================================================================================================
def check_luma(Y, expect, exclude, expect_src):
    res = {"id": "d", "name": "luma"}
    vals = Y[~exclude] if exclude.any() else Y.ravel()
    mean = float(vals.mean())
    p01, p1, p5, p50 = (float(v) for v in np.percentile(vals, [0.1, 1, 5, 50]))
    res.update(mean=_f(mean), p0_1=_f(p01), p1=_f(p1), p5=_f(p5), median=_f(p50),
               black_p1_max=BLACK_P1_MAX, frac_zero=_f((vals < 0.5).mean(), 4),
               expect=[_f(v) for v in expect] if expect else None, expect_source=expect_src)
    reason = []
    lifted = p1 > BLACK_P1_MAX
    if lifted:
        reason.append(f"blacks lifted (p1 {p1:.1f} > {BLACK_P1_MAX})")
    if not expect:
        res.update(status="N/A", reason="no expected luma range (sidecar expectLuma / --expect-luma)"
                   + ("; " + reason[0] if reason else ""))
        return res
    if not (expect[0] <= mean <= expect[1]):
        reason.append(f"mean {mean:.1f} outside {expect[0]:.1f}-{expect[1]:.1f}")
    res.update(status="FAIL" if reason else "PASS",
               reason="; ".join(reason) or f"mean {mean:.1f} in {expect[0]:.1f}-{expect[1]:.1f}, p1 {p1:.1f}")
    return res


# ===================================================================================================
# (e) scanlines / vignette / pixelation
# ===================================================================================================
def _run_fraction(same, k):
    """Fraction of positions that lie in a run of >= k identical neighbours (same[i]: i == i+1)."""
    n = len(same) + 1
    inrun = np.zeros(n, bool)
    i = 0
    while i < len(same):
        if same[i]:
            j = i
            while j < len(same) and same[j]:
                j += 1
            if j - i + 1 >= k:
                inrun[i:j + 1] = True
            i = j
        else:
            i += 1
    return float(inrun.mean())


def check_artifacts(rgb, Y, exclude, flat_field):
    res = {"id": "e", "name": "artifacts"}
    H, W = Y.shape
    keep = ~exclude
    cnt = keep.sum(1)
    r = np.where(cnt > 0, (Y * keep).sum(1) / np.maximum(cnt, 1), np.nan)
    r = np.where(np.isnan(r), np.nanmean(r), r)
    dr = np.diff(r)
    dr = (dr - dr.mean()) * np.hanning(len(dr))
    n = len(dr)
    P = np.abs(np.fft.rfft(dr)) ** 2
    f = np.arange(len(P)) / n                              # cycles per pixel
    lines = {}
    worst = (0.0, None)
    for p in SCANLINE_PERIODS:
        k = int(round(n / p))
        k = min(k, len(P) - 1)
        pk = P[max(k - 1, 0):k + 2].max()
        sel = (np.abs(f - 1.0 / p) <= 0.04) & (np.abs(np.arange(len(P)) - k) > 3)
        med = float(np.median(P[sel])) if sel.any() else float(np.median(P))
        snr = float(pk / med) if med > 0 else float("inf")
        lines[f"H/{p}"] = _f(snr, 1)
        if snr > worst[0]:
            worst = (snr, p)
    # amplitude of the worst period: remove the trend with a p-row moving average, fold the residual at p
    pp = 0.0
    if worst[1]:
        p = worst[1]
        ker = np.ones(p) / p
        trend = np.convolve(np.pad(r, (p, p), mode="edge"), ker, mode="same")[p:-p]
        res_ = (r - trend)[p:-p]
        prof = np.array([res_[j::p].mean() for j in range(p)])
        pp = float(prof.max() - prof.min())
    scan_ok = worst[0] <= SCANLINE_SNR_MAX or pp < SCANLINE_MIN_PP
    # vignette
    cw, chh = max(int(VIGNETTE_CORNER * W), 1), max(int(VIGNETTE_CORNER * H), 1)
    corners = [Y[:chh, :cw], Y[:chh, -cw:], Y[-chh:, :cw], Y[-chh:, -cw:]]
    cx0, cx1 = int((0.5 - VIGNETTE_CENTRE / 2) * W), int((0.5 + VIGNETTE_CENTRE / 2) * W)
    cy0, cy1 = int((0.5 - VIGNETTE_CENTRE / 2) * H), int((0.5 + VIGNETTE_CENTRE / 2) * H)
    centre = float(Y[cy0:cy1, cx0:cx1].mean())
    cm = [float(c.mean()) for c in corners]
    ratio = (float(np.mean(cm)) / centre) if centre > 0 else None
    min_ratio = (min(cm) / centre) if centre > 0 else None
    vig_ok = True
    if flat_field:
        vig_ok = min_ratio is not None and min_ratio >= VIGNETTE_MIN_RATIO
    # pixelation
    colsame = np.all(rgb[:, 1:] == rgb[:, :-1], axis=(0, 2))
    rowsame = np.all(rgb[1:] == rgb[:-1], axis=(1, 2))
    dup_c = _run_fraction(colsame, PIXEL_RUN_MIN)
    dup_r = float(rowsame.mean())
    pix_ok = not (dup_c > PIXEL_DUP_COL_MAX and dup_r > PIXEL_DUP_ROW_MAX)
    res.update(scanline_snr=lines, scanline_worst=f"H/{worst[1]}" if worst[1] else None,
               scanline_worst_snr=_f(worst[0], 1), scanline_snr_max=SCANLINE_SNR_MAX,
               scanline_worst_pp=_f(pp, 3), scanline_min_pp=SCANLINE_MIN_PP,
               vignette_corner_centre=_f(ratio, 3), vignette_min_corner_centre=_f(min_ratio, 3),
               vignette_mode="flat-field (judged)" if flat_field else "content (informational)",
               dup_columns_frac=_f(dup_c, 4), dup_rows_frac=_f(dup_r, 4),
               dup_columns_max=PIXEL_DUP_COL_MAX, dup_rows_max=PIXEL_DUP_ROW_MAX)
    reason = []
    if not scan_ok:
        reason.append(f"periodic row pattern at H/{worst[1]} (SNR {worst[0]:.0f} > {SCANLINE_SNR_MAX}, "
                      f"{pp:.2f} levels peak-to-peak >= {SCANLINE_MIN_PP})")
    if not vig_ok:
        reason.append(f"radial darkening on flat field (corner/centre {min_ratio:.3f} < {VIGNETTE_MIN_RATIO})")
    if not pix_ok:
        reason.append(f"screen pixelation ({dup_c:.0%} of columns in runs of >= {PIXEL_RUN_MIN} identical "
                      f"columns, {dup_r:.0%} identical adjacent rows)")
    res.update(status="FAIL" if reason else "PASS",
               reason="; ".join(reason) or (f"no row pattern (worst SNR {worst[0]:.0f}, {pp:.2f} levels p-p), corner/centre "
                                            f"{ratio:.2f}{'' if flat_field else ' (info)'}, full-res"))
    return res


# ===================================================================================================
# driver
# ===================================================================================================
def _parse_roi(s):
    v = [int(round(float(t))) for t in s.replace(" ", "").split(",")]
    if len(v) != 4:
        raise argparse.ArgumentTypeError("ROI must be x,y,w,h")
    return v


def _norm_skip(items):
    out = set()
    for s in items or []:
        s = str(s).strip().lower()
        if s in CHECK_IDS:
            out.add(s)
        elif s in _NAME_TO_ID:
            out.add(_NAME_TO_ID[s])
        elif s:
            raise ValueError(f"unknown check in skip: {s!r}")
    return out


def _git_commit(path):
    """Short HEAD of the repo holding the image, else of the repo holding this script. "-dirty" is
    appended when tracked files outside Captures/ are modified (review R4): the frame may then come
    from code that is not in that commit. Untracked files and capture output do not count."""
    for d in (os.path.dirname(os.path.abspath(path)), os.path.dirname(os.path.abspath(__file__))):
        try:
            run = lambda *a, cwd=d: subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True,
                                                   timeout=10)
            out = run("rev-parse", "--short", "HEAD").stdout.strip()
            if out:
                top = run("rev-parse", "--show-toplevel").stdout.strip() or d
                st = run("status", "--porcelain", "--untracked-files=no", "--", ".", ":!Captures", cwd=top)
                return out + ("-dirty" if st.returncode == 0 and st.stdout.strip() else "")
        except Exception:
            pass
    return "-"


def load_meta(png, meta_path=None):
    p = meta_path or os.path.splitext(png)[0] + ".json"
    if p and os.path.exists(p):
        with open(p, "r", encoding="utf-8") as fh:
            return json.load(fh), p
    return {}, None


def check_image(path, args=None, meta=None):
    """Run all checks on one PNG. args: argparse namespace (or None); meta: sidecar dict (or None ->
    look for <image>.json). Returns the result dict (JSON-serialisable)."""
    a = args or argparse.Namespace(meta=None, roi=[], vedge_roi=[], hedge_roi=[], ui_overlay_roi=[],
                                   ui_menu_roi=[], expect_luma=None, flat_field=False, skip=None,
                                   luma_exclude_ui=False, state=None)
    meta_src = None
    if meta is None:
        meta, meta_src = load_meta(path, getattr(a, "meta", None))
    rgb = load_rgb(path)
    H, W = rgb.shape[:2]
    Y = luma(rgb)
    rois = meta.get("rois", {}) or {}
    state = getattr(a, "state", None) or meta.get("cameraState")
    tod = meta.get("timeOfDay")
    dark = list(getattr(a, "roi", []) or []) or rois.get("darkFlat") or []
    vedge = list(getattr(a, "vedge_roi", []) or []) or rois.get("verticalEdge") or []
    hedge = list(getattr(a, "hedge_roi", []) or []) or rois.get("horizontalEdge") or []
    ovl = list(getattr(a, "ui_overlay_roi", []) or []) + list(rois.get("uiOverlay") or [])
    men = list(getattr(a, "ui_menu_roi", []) or []) + list(rois.get("uiMenu") or [])
    flat = bool(getattr(a, "flat_field", False) or rois.get("flatField") or meta.get("flatField"))
    warnings = []
    if getattr(a, "skip", None) is not None:
        skip = _norm_skip(a.skip)
        skip_src = "--skip"
    elif "skip" in meta:
        skip = _norm_skip(meta["skip"])
        skip_src = "sidecar"
    else:
        skip = _norm_skip(STATE_DEFAULT_SKIP.get(state, []))
        skip_src = f"default for {state}" if skip else "none"
    xfail = _norm_skip(meta.get("expectFail") or [])
    if xfail & skip:
        warnings.append(f"checks both skipped and expected to fail: {sorted(xfail & skip)} (skip wins)")
    expect, expect_src = None, None
    if getattr(a, "expect_luma", None):
        expect, expect_src = a.expect_luma, "--expect-luma"
    elif meta.get("expectLuma"):
        expect, expect_src = [float(v) for v in meta["expectLuma"]], "sidecar"
    elif state:
        nom = STATE_DEFAULT_LUMA.get(state)
        if nom:
            expect = [nom * (1 - DEFAULT_LUMA_TOL), nom * (1 + DEFAULT_LUMA_TOL)]
            expect_src = f"default §10.12 {nom} +-{DEFAULT_LUMA_TOL:.0%}"
    ui_ex = roi_mask(Y.shape, ovl + men)
    if meta.get("resolution") and list(meta["resolution"]) != [W, H]:
        warnings.append(f"sidecar resolution {meta['resolution']} != image {W}x{H}")

    checks = {}
    runners = {
        "a": lambda: check_grain(Y, dark, ui_ex),
        "b": lambda: check_bleed(rgb, Y, vedge, hedge, ui_ex, state, meta),
        "c": lambda: check_ui(rgb, ovl, men),
        "d": lambda: check_luma(Y, expect, ui_ex if getattr(a, "luma_exclude_ui", False) else np.zeros_like(ui_ex), expect_src),
        "e": lambda: check_artifacts(rgb, Y, ui_ex, flat),
    }
    for cid in CHECK_IDS:
        if cid in skip:
            checks[cid] = {"id": cid, "name": CHECK_NAMES[cid], "status": "SKIP", "reason": f"skipped ({skip_src})"}
        else:
            try:
                checks[cid] = runners[cid]()
            except Exception as ex:                                  # never crash a batch
                checks[cid] = {"id": cid, "name": CHECK_NAMES[cid], "status": "N/A", "reason": f"error: {ex!r}"}
    for cid in xfail - skip:
        c = checks[cid]
        st = c["status"]
        c["expected"] = "FAIL"
        c["status"] = {"FAIL": "XFAIL", "PASS": "XPASS"}.get(st, "XNA")
        c["reason"] = ("failed as expected (negative control): " if st == "FAIL" else
                       f"expected FAIL but got {st} (negative control broken): ") + str(c.get("reason", ""))
    ok = all(c["status"] in ("PASS", "SKIP", "XFAIL") for c in checks.values())
    return {
        "file": os.path.abspath(path), "sidecar": meta_src, "width": W, "height": H,
        "scene": meta.get("scene", "-"), "timeOfDay": tod or "-", "cameraState": state or "-",
        "gitCommit": meta.get("gitCommit") or _git_commit(path),
        "timeUtc": meta.get("capturedUtc") or _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%d %H:%M"),
        "notes": meta.get("notes", ""), "warnings": warnings, "skip": sorted(skip), "expectFail": sorted(xfail - skip),
        "result": "PASS" if ok else "FAIL", "checks": checks,
    }


def _cell(c, short):
    st = c["status"]
    return f"{short} {st}" if short else st


def md_row(r):
    c = r["checks"]
    a, b, ui, d, e = c["a"], c["b"], c["c"], c["d"], c["e"]
    ga = (f"{a.get('peak_cph')} c/H SNR {a.get('peak_snr')}" if "peak_cph" in a else "") if a["status"] != "SKIP" else ""
    gb = (f"share {b.get('right_share')}, 90% @{b.get('extent90_px')} px, taps {b.get('bleed_px_fit')} px"
          if "right_share" in b else "") if b["status"] != "SKIP" else ""
    gc = ", ".join(f"{x['mode']} {x.get('verdict', x.get('status'))}" for x in ui.get("rois", [])) if ui["status"] != "SKIP" else ""
    exp = d.get("expect")
    gd = f"{d.get('mean')} ({exp[0]}-{exp[1]})" if exp and "mean" in d else (f"{d.get('mean')} (no target)" if "mean" in d else "")
    ge = (f"worst {e.get('scanline_worst')} SNR {e.get('scanline_worst_snr')}, c/c {e.get('vignette_corner_centre')}"
          if "scanline_worst" in e else "") if e["status"] != "SKIP" else ""
    notes = "; ".join([x for x in [r.get("notes", "")] + r["warnings"] +
                       [f"{k}: {v['reason']}" for k, v in c.items() if v["status"] in ("FAIL", "N/A", "XPASS", "XNA", "XFAIL")] if x])
    cells = [r["timeUtc"], r["gitCommit"], r["scene"], r["timeOfDay"], r["cameraState"],
             f"{r['width']}x{r['height']}", _cell(a, ga), _cell(b, gb), _cell(ui, gc), _cell(d, gd),
             _cell(e, ge), r["result"], notes.replace("|", "/")]
    return "| " + " | ".join(str(x) for x in cells) + " |"


def print_table(r, out=sys.stdout):
    print(f"\n{r['file']}  ({r['width']}x{r['height']}, scene {r['scene']}, {r['timeOfDay']}, "
          f"{r['cameraState']}; sidecar {r['sidecar'] or 'none'})", file=out)
    for w in r["warnings"]:
        print(f"  WARNING: {w}", file=out)
    for cid in CHECK_IDS:
        c = r["checks"][cid]
        print(f"  ({cid}) {c['name']:<10} {c['status']:<5} {c.get('reason', '')}", file=out)
        if c["status"] in ("SKIP",):
            continue
        if cid == "a" and "peak_cph" in c:
            print(f"        peak {c['peak_cph']} c/H (expect {c['expected_cph']}+-{c['tol_cph']}), SNR {c['peak_snr']}; "
                  f"strongest {c['strongest_cph']} c/H; largest non-harmonic {c['foreign_peak_cph']} c/H "
                  f"(x{c['foreign_ratio']}); grain std {c['grain_std']} skew {c['grain_skew']} (info)", file=out)
        if cid == "b" and "right_share" in c:
            print(f"        {c['n_vertical_edges']} vertical / {c['n_horizontal_edges']} horizontal edge samples; "
                  f"right share {c['right_share']} (tail R {c['tail_right_norm']} / L {c['tail_left_norm']}, "
                  f"ratio {c['asymmetry_ratio']}); chroma 90% {c['extent90_px']} px, 8% {c['extent8_px']} px; "
                  f"ghost {c['ghost_px_from_x10']} px; 10-90 width H {c['hwidth_px']} / V {c['vwidth_px']} px; "
                  f"vertical tail {c['vertical_tail_norm']}", file=out)
            print(f"        bleed tap spacing (fit) {c['bleed_px_fit']} px over {c['bleed_fit_edges']} edges "
                  f"({c['bleed_fit_rejected']} rejected), expect {c['bleed_px_range'][0]}-{c['bleed_px_range'][1]} px "
                  f"({c['bleed_px_expected_source']}); ghost / H width are informational", file=out)
        if cid == "c":
            for x in c.get("rois", []):
                print(f"        {x['mode']:<7} {x['roi']}: {x.get('status')} trail {x.get('trail')} (right "
                      f"{x.get('right')} left {x.get('left')}); glyph edge 10-90 width x {x.get('edge_width_x')} / "
                      f"y {x.get('edge_width_y')} px (n {x.get('n_edges_x')}/{x.get('n_edges_y')}); sharpness "
                      f"{x.get('sharpness')} (info) {x.get('reason', '')}", file=out)
        if cid == "d" and "mean" in c:
            print(f"        mean {c['mean']} (target {c['expect']} from {c['expect_source']}); p0.1 {c['p0_1']} "
                  f"p1 {c['p1']} p5 {c['p5']} median {c['median']}", file=out)
        if cid == "e" and "scanline_snr" in c:
            print(f"        row-pattern SNR {c['scanline_snr']} (worst {c['scanline_worst_pp']} levels p-p); corner/centre {c['vignette_corner_centre']} "
                  f"(min {c['vignette_min_corner_centre']}, {c['vignette_mode']}); identical columns "
                  f"{c['dup_columns_frac']}, rows {c['dup_rows_frac']}", file=out)
    print(f"  RESULT: {r['result']}", file=out)


def build_parser():
    ap = argparse.ArgumentParser(description="Check a screenshot against §10.12 of the FtF look report.")
    ap.add_argument("paths", nargs="+", help="PNG file(s) or folder(s) (batch: every *.png inside)")
    ap.add_argument("--meta", help="sidecar JSON (default: <image>.json); single image only")
    ap.add_argument("--state", help="camera state (overrides sidecar cameraState)")
    ap.add_argument("--roi", type=_parse_roi, action="append", default=[], help="dark flat ROI x,y,w,h for (a)")
    ap.add_argument("--vedge-roi", type=_parse_roi, action="append", default=[], help="vertical-edge ROI for (b)")
    ap.add_argument("--hedge-roi", type=_parse_roi, action="append", default=[], help="horizontal-edge ROI for (b)")
    ap.add_argument("--ui-overlay-roi", type=_parse_roi, action="append", default=[], help="overlay text ROI (c)")
    ap.add_argument("--ui-menu-roi", type=_parse_roi, action="append", default=[], help="menu text ROI (c)")
    ap.add_argument("--expect-luma", type=lambda s: [float(v) for v in s.split(",")], help="lo,hi for (d)")
    ap.add_argument("--luma-exclude-ui", action="store_true", help="exclude UI ROIs from the mean luma")
    ap.add_argument("--flat-field", action="store_true", help="frame is a uniformly lit flat card (judge vignette)")
    ap.add_argument("--skip", type=lambda s: [v for v in s.split(",") if v], help="checks to skip, e.g. a,b")
    ap.add_argument("--json", help="write all measurements to this JSON file")
    ap.add_argument("--md-row", action="store_true", help="print one LOOK_LOG.md table row per image")
    ap.add_argument("--quiet", action="store_true", help="no table on stdout")
    return ap


def main(argv=None):
    a = build_parser().parse_args(argv)
    files = []
    for p in a.paths:
        if os.path.isdir(p):
            files += sorted(glob.glob(os.path.join(p, "*.png")) + glob.glob(os.path.join(p, "*.PNG")))
        else:
            files.append(p)
    if not files:
        print("no PNG files found", file=sys.stderr)
        return 2
    if a.meta and len(files) > 1:
        print("--meta applies to a single image only", file=sys.stderr)
        return 2
    results = []
    for f in files:
        r = check_image(f, a)
        results.append(r)
        if not a.quiet:
            print_table(r)
    if len(results) > 1:
        print("\nSUMMARY")
        for r in results:
            st = " ".join(f"{cid}:{r['checks'][cid]['status']}" for cid in CHECK_IDS)
            print(f"  {r['result']:<4}  {st}  {os.path.basename(r['file'])}")
        print(f"  {sum(r['result'] == 'PASS' for r in results)}/{len(results)} PASS")
    if a.md_row:
        for r in results:
            print(md_row(r))
    if a.json:
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump(results[0] if len(results) == 1 else results, fh, indent=1, ensure_ascii=False,
                      default=lambda o: o.item() if hasattr(o, "item") else str(o))
    return 0 if all(r["result"] == "PASS" for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
