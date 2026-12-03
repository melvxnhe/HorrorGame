#!/usr/bin/env python3
"""test_look_check.py - proves look_check.py with frames from the numpy reference renderer.

    python3 Tools/test_look_check.py            # all controls (about 3 minutes)
    python3 Tools/test_look_check.py --keep DIR # also keep the PNGs + sidecars for inspection

Positive controls: synthetic scenes rendered by ftf_reference.py at 1920x1080 and 2560x1440 for
WalkingLit, WalkingDark and Menu must PASS (a) grain, (b) bleed, (e) artifacts (and (d) luma with the
§10.12 default targets the scenes were calibrated to). Overlay text composited after the filter
must pass as overlay, text composited before the filter must pass as menu.
Negative controls must FAIL the check they target (listed per control). Bleed size (b): x0.5 and x2
of the preset at 1080p and 1440p, bleed scaled with resolution at 1440p (gameplay and menu), menu x0.5 / x2,
and a menu frame labelled as a gameplay state must FAIL (b); a menu frame without a state must PASS.
Robustness: every rendered frame has tear bands and row jitter (verified below), and two extra
frames force several large tear bands + full jitter.
Exit code 0 only if every assertion holds.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ftf_reference as R            # noqa: E402
import look_check as LC              # noqa: E402
import make_test_scenes as M         # noqa: E402

RESULTS = []
FAILS = []
SIZE_ROWS = []                       # (label, resolution, result) for the bleed-size table


def save(img, name, outdir, meta):
    from PIL import Image
    p = os.path.join(outdir, name + ".png")
    Image.fromarray(img).save(p)
    with open(os.path.join(outdir, name + ".json"), "w") as fh:
        json.dump(meta, fh, indent=1)
    return p


def run(img, name, outdir, meta, expect):
    """expect: dict check-id -> expected status ('PASS' / 'FAIL')."""
    p = save(img, name, outdir, meta)
    r = LC.check_image(p)
    st = {c: r["checks"][c]["status"] for c in LC.CHECK_IDS}
    ok = all(st[c] == s for c, s in expect.items())
    line = f"{'ok  ' if ok else 'BAD '} {name:<42} " + " ".join(f"{c}:{st[c]:<4}" for c in LC.CHECK_IDS)
    want = " want " + ",".join(f"{c}={s}" for c, s in expect.items())
    print(line + want)
    if not ok:
        for c, s in expect.items():
            if st[c] != s:
                print(f"       ({c}) {r['checks'][c].get('reason')}")
        FAILS.append(name)
    RESULTS.append((name, st, expect, ok, r))
    return r


def soft_text(img, text, xy, size, color, ss=4, blur=0.6, margin=40):
    """Like make_test_scenes.draw_text, but the glyph coverage is rendered 4x supersampled, box-downsampled and
    slightly blurred, which gives ~1.5 px anti-aliasing ramps on both axes (TextMesh Pro SDF text measured 1.6 px)."""
    from PIL import Image, ImageDraw, ImageFilter
    H, W = img.shape[:2]
    big = Image.new("L", (W * ss, H * ss), 0)
    d = ImageDraw.Draw(big)
    f = M._font(size * ss)
    d.text((xy[0] * ss, xy[1] * ss), text, fill=255, font=f)
    bb = d.textbbox((xy[0] * ss, xy[1] * ss), text, font=f)
    mask = big.resize((W, H), Image.BOX).filter(ImageFilter.GaussianBlur(blur))
    a = (np.asarray(mask, dtype=np.float32) / 255.0)[..., None]
    col = np.asarray(color, dtype=np.float32)
    if img.dtype == np.uint8:
        out = np.clip(np.floor(img.astype(np.float32) * (1 - a) + col * a + 0.5), 0, 255).astype(np.uint8)
    else:
        out = (img * (1 - a) + (col / 255.0) * a).astype(np.float32)
    x0, y0 = max(bb[0] // ss - margin, 0), max(bb[1] // ss - margin, 0)
    x1, y1 = min(bb[2] // ss + margin, W), min(bb[3] // ss + margin, H)
    return out, [int(x0), int(y0), int(x1 - x0), int(y1 - y0)]


def frame_with_tears(H, start=3):
    """First frame >= start whose C# generator gives at least one active tear band and |jitter| > 0.2."""
    f = start
    while True:
        b = R.tear_bands(f, H)
        if any(t[3] for t in b) and abs(R.jitter_value(f, 0.5)) > 0.2:
            return f
        f += 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--keep", help="directory to keep the generated PNGs and sidecars")
    a = ap.parse_args(argv)
    outdir = a.keep or tempfile.mkdtemp(prefix="look_check_test_")
    os.makedirs(outdir, exist_ok=True)
    t0 = time.time()

    # ------------------------------------------------------------------ positive controls
    print("== positive controls (expect a, b, d, e PASS)")
    clean = {}
    for (W, H) in ((1920, 1080), (2560, 1440)):
        fr = frame_with_tears(H)
        bands = [t for t in R.tear_bands(fr, H) if t[3]]
        print(f"   {W}x{H}: frame {fr}, active tear bands {bands}, jitter {R.jitter_value(fr, 0.5):+.3f} px")
        for state, scene, tod in (("WalkingLit", M.room(H, W, "evening"), "evening"),
                                  ("WalkingDark", M.room(H, W, "night"), "night"),
                                  ("Menu", M.menu(H, W), "menu")):
            out = R.render(scene, state, frame=fr)
            clean[(state, H)] = (scene, out, fr)
            r = run(out, f"pos_{state}_{H}p", outdir,
                    {"scene": "synthetic", "timeOfDay": tod, "cameraState": state, "resolution": [W, H]},
                    {"a": "PASS", "b": "PASS", "d": "PASS", "e": "PASS"})
            if state in ("WalkingLit", "Menu"):
                SIZE_ROWS.append((f"{state} preset ({2.5 if state == 'Menu' else 2.0} px)", f"{H}p", r))

    # robustness: forced heavy tears + full jitter
    print("== robustness: forced tear bands + jitter 0.5 px")
    for (W, H) in ((1920, 1080), (2560, 1440)):
        bands = [(int(H * 0.30), 8, int(H * 0.30) - 4, 1), (int(H * 0.55), 7, int(H * 0.55) - 3, 1),
                 (int(H * 0.81), 6, int(H * 0.81) - 2, 1)]
        out = R.render(M.room(H, W, "evening"), "WalkingLit", frame=11, tear_bands=bands, jitter_value=0.5)
        run(out, f"robust_tears_jitter_{H}p", outdir,
            {"scene": "synthetic", "timeOfDay": "evening", "cameraState": "WalkingLit"},
            {"a": "PASS", "b": "PASS", "d": "PASS", "e": "PASS"})

    # flat field positive (vignette judged)
    H, W = 1080, 1920
    ff = R.render(M.flat_field(H, W), "WalkingLit", frame=5)
    run(ff, "pos_flat_field", outdir, {"cameraState": "WalkingLit", "rois": {"flatField": True},
                                       "skip": ["a", "b", "d"]}, {"e": "PASS"})

    # ------------------------------------------------------------------ UI controls
    print("== UI controls")
    for (W, H) in ((1920, 1080), (2560, 1440)):
        s = H / 1080
        fr = frame_with_tears(H)
        # overlay subtitle drawn after the filter on the WalkingLit room
        lit = clean[("WalkingLit", H)][1]
        img, roi_o = M.draw_text(lit, "I should get some sleep.", (int(0.30 * W), int(0.86 * H)),
                                 size=int(40 * s), color=(244, 227, 82))
        run(img, f"ui_overlay_after_filter_{H}p", outdir,
            {"cameraState": "WalkingLit", "timeOfDay": "evening", "rois": {"uiOverlay": [roi_o]}},
            {"c": "PASS", "a": "PASS", "b": "PASS", "e": "PASS"})
        # menu text drawn before the filter on the menu backdrop
        mscene, roi_m = M.draw_text(M.menu(H, W), "NEW GAME", (int(0.08 * W), int(0.30 * H)),
                                    size=int(64 * s), color=(235, 235, 235))
        mscene, roi_m2 = M.draw_text(mscene, "Quit", (int(0.08 * W), int(0.45 * H)),
                                     size=int(64 * s), color=(200, 60, 40))
        mout = R.render(mscene, "Menu", frame=fr)
        run(mout, f"ui_menu_before_filter_{H}p", outdir,
            {"cameraState": "Menu", "timeOfDay": "menu", "rois": {"uiMenu": [roi_m, roi_m2]}},
            {"c": "PASS", "e": "PASS"})
        # negatives: overlay text that went through the filter; menu text that did not
        sc, roi_bad_o = M.draw_text(M.room(H, W, "evening"), "I should get some sleep.",
                                    (int(0.30 * W), int(0.86 * H)), size=int(40 * s),
                                    color=(244, 227, 82))
        run(R.render(sc, "WalkingLit", frame=fr), f"neg_overlay_through_filter_{H}p", outdir,
            {"cameraState": "WalkingLit", "rois": {"uiOverlay": [roi_bad_o]}}, {"c": "FAIL"})
        img, roi_bad_m = M.draw_text(clean[("Menu", H)][1], "NEW GAME", (int(0.08 * W), int(0.30 * H)),
                                     size=int(64 * s), color=(235, 235, 235))
        run(img, f"neg_menu_not_filtered_{H}p", outdir,
            {"cameraState": "Menu", "rois": {"uiMenu": [roi_bad_m]}}, {"c": "FAIL"})
        # soft anti-aliased overlay text (TextMesh Pro SDF-like: ~1.5 px edge ramps on both axes), white and
        # #F4E352: crisp after the filter, smeared when it goes through it (M1 fix round, overlay rule)
        for col, cname in (((255, 255, 255), "white"), ((244, 227, 82), "yellow")):
            img, roi_s = soft_text(lit, "Subtitle text, soft AA", (int(0.30 * W), int(0.80 * H)), int(40 * s), col)
            run(img, f"ui_overlay_soft_aa_{cname}_{H}p", outdir,
                {"cameraState": "WalkingLit", "rois": {"uiOverlay": [roi_s]}}, {"c": "PASS"})
            sc, roi_s2 = soft_text(M.room(H, W, "evening"), "Subtitle text, soft AA", (int(0.30 * W), int(0.80 * H)),
                                   int(40 * s), col)
            run(R.render(sc, "WalkingLit", frame=fr), f"neg_overlay_soft_aa_through_filter_{cname}_{H}p", outdir,
                {"cameraState": "WalkingLit", "rois": {"uiOverlay": [roi_s2]}}, {"c": "FAIL"})

    # ------------------------------------------------------------------ negative controls
    print("== negative controls (the named check must FAIL)")
    meta = {"scene": "synthetic", "timeOfDay": "evening", "cameraState": "WalkingLit"}
    for (W, H) in ((1920, 1080), (2560, 1440)):
        scene, base, fr = clean[("WalkingLit", H)]
        tag = f"{H}p"
        # (a) grain
        run(R.render(scene, "WalkingLit", frame=fr, noise_lines=480), f"neg_grain_480_rows_{tag}", outdir, meta,
            {"a": "FAIL", "b": "PASS"})
        run(R.render(scene, "WalkingLit", frame=fr, noise_lines=200), f"neg_grain_200_rows_{tag}", outdir, meta,
            {"a": "FAIL", "b": "PASS"})
        run(R.render(scene, "WalkingLit", frame=fr, grain=0.0), f"neg_grain_off_{tag}", outdir, meta,
            {"a": "FAIL", "b": "PASS"})
        # (b) bleed
        run(R.render(scene, "WalkingLit", frame=fr, bleed_direction=-1), f"neg_bleed_mirrored_{tag}", outdir,
            meta, {"b": "FAIL", "a": "PASS"})
        run(R.render(scene, "WalkingLit", frame=fr, bleed_symmetric=True), f"neg_bleed_symmetric_taps_{tag}",
            outdir, meta, {"b": "FAIL", "a": "PASS"})
        run(R.render(scene, "WalkingLit", frame=fr, bleed_vertical=True), f"neg_bleed_also_vertical_{tag}",
            outdir, meta, {"b": "FAIL"})
        run(R.render(scene, "WalkingLit", frame=fr, bleed_px=0.0), f"neg_bleed_off_{tag}", outdir, meta,
            {"b": "FAIL", "a": "PASS"})
        # (b) bleed SIZE (review R3): x0.5 and x2 of the 2.0-px preset fail; the correct size passes above
        for bpx, nm in ((1.0, "x0.5"), (4.0, "x2")):
            r = run(R.render(scene, "WalkingLit", frame=fr, bleed_px=bpx), f"neg_bleed_size_{nm}_{tag}", outdir,
                    meta, {"b": "FAIL", "a": "PASS"})
            SIZE_ROWS.append((f"WalkingLit {nm} ({bpx} px)", tag, r))
        # symmetric Gaussian horizontal blur instead of the one-sided bleed (applied before the gain)
        run(gauss_instead_of_bleed(scene, fr), f"neg_symmetric_gauss_blur_{tag}", outdir, meta,
            {"b": "FAIL"})
        # (d) lifted blacks
        run(np.clip(base.astype(np.int32) + 8, 0, 255).astype(np.uint8), f"neg_lifted_blacks_{tag}", outdir,
            meta, {"d": "FAIL"})
        # (e) scanlines: every second row darkened by 10 %
        sl = base.astype(np.float32)
        sl[::2] *= 0.9
        run(np.floor(sl + 0.5).astype(np.uint8), f"neg_scanlines_{tag}", outdir, meta, {"e": "FAIL"})
        sl = base.astype(np.float32)
        sl[::3] *= 0.92
        run(np.floor(sl + 0.5).astype(np.uint8), f"neg_scanlines_every_3rd_row_{tag}", outdir, meta, {"e": "FAIL"})
        # (e) pixelation: nearest-neighbour to 320 rows and back
        run(pixelate(base, 320), f"neg_pixelated_320_{tag}", outdir, meta, {"e": "FAIL"})
        # (e) amplitude floor (M1 fix round): on the very smooth drowsy frame (16-px BlurHole), a sub-visible
        # 0.15-level alternation of the row means must PASS, a 10 % scanline on every 2nd row must still FAIL
        dmeta = {"scene": "synthetic", "timeOfDay": "night", "cameraState": "DrowsyBedDark"}
        drow = R.render(M.room(H, W, "night"), "DrowsyBedDark", frame=fr).astype(np.float32)
        tiny = drow.copy()
        rows = np.arange(H) % 2 == 0
        rng = np.random.default_rng(5)
        tiny[rows] += (rng.random(tiny[rows].shape[:2]) < 0.15)[..., None]     # +1 level on 15 % of even-row pixels
        run(np.clip(tiny, 0, 255).astype(np.uint8), f"pos_drowsy_subvisible_row_alternation_{tag}", outdir, dmeta, {"e": "PASS"})
        sl = drow.copy()
        sl[::2] *= 0.9
        run(np.floor(sl + 0.5).astype(np.uint8), f"neg_scanlines_drowsy_{tag}", outdir, dmeta, {"e": "FAIL"})
    # (b) bleed size: resolution scaling and the per-state expectation (review R3, §10.7, §4.2)
    print("== bleed size: same px at every resolution, menu 2.5 px (the state comes from the sidecar)")
    W, H = 2560, 1440
    scene, base, fr = clean[("WalkingLit", H)]
    r = run(R.render(scene, "WalkingLit", frame=fr, scale_bleed_with_resolution=True),
            "neg_bleed_scaled_with_resolution_1440p", outdir, meta, {"b": "FAIL", "a": "PASS"})
    SIZE_ROWS.append(("WalkingLit scaled with resolution (2.667 px)", "1440p", r))
    mscene, mbase, mfr = clean[("Menu", H)]
    mmeta = {"scene": "synthetic", "timeOfDay": "menu", "cameraState": "Menu"}
    r = run(R.render(mscene, "Menu", frame=mfr, scale_bleed_with_resolution=True),
            "neg_menu_bleed_scaled_with_resolution_1440p", outdir, mmeta, {"b": "FAIL"})
    SIZE_ROWS.append(("Menu scaled with resolution (3.333 px)", "1440p", r))
    mscene, mbase, mfr = clean[("Menu", 1080)]
    for bpx, nm in ((1.25, "x0.5"), (5.0, "x2")):
        r = run(R.render(mscene, "Menu", frame=mfr, bleed_px=bpx), f"neg_menu_bleed_size_{nm}_1080p", outdir,
                mmeta, {"b": "FAIL"})
        SIZE_ROWS.append((f"Menu {nm} ({bpx} px)", "1080p", r))
    # the menu's 2.5 px is right for Menu and wrong for a gameplay state; without a state both are accepted
    r = run(mbase, "neg_menu_frame_labelled_WalkingLit_1080p", outdir, dict(mmeta, cameraState="WalkingLit"),
            {"b": "FAIL"})
    SIZE_ROWS.append(("Menu frame (2.5 px) labelled WalkingLit", "1080p", r))
    r = run(mbase, "pos_menu_frame_no_state_1080p", outdir, {"scene": "synthetic"}, {"b": "PASS"})
    SIZE_ROWS.append(("Menu frame (2.5 px), no cameraState", "1080p", r))
    consts_ok = (np.allclose(LC._FTF_RGB2YIQ, R.FTF_RGB2YIQ) and np.allclose(LC._FTF_YIQ2RGB, R.FTF_YIQ2RGB)
                 and np.allclose(LC._FTF_LUMA_W, R.FTF_LUMA_W) and np.allclose(LC._FTF_CHROMA_W, R.FTF_CHROMA_W))
    print(f"{'ok  ' if consts_ok else 'BAD '} look_check's copy of the bleed constants equals ftf_reference.py")
    if not consts_ok:
        FAILS.append("bleed_constants")
    print("     bleed size measurements (b):  fitted taps | expected | H 10-90 width | ghost | chroma extent90 | (b)")
    for label, tag, rr in SIZE_ROWS:
        b = rr["checks"]["b"]
        print(f"     {label:<46} {tag:<5} {str(b.get('bleed_px_fit')):>5} px | {str(b.get('bleed_px_range')):<12} | "
              f"{str(b.get('hwidth_px')):>5} | {str(b.get('ghost_px_from_x10')):>5} | {str(b.get('extent90_px')):>5} | "
              f"{b['status']}")

    # (e) vignette on a flat field
    H, W = 1080, 1920
    yy, xx = np.mgrid[0:H, 0:W]
    rr = np.sqrt(((xx + 0.5) / W - 0.5) ** 2 + ((yy + 0.5) / H - 0.5) ** 2) / np.sqrt(0.5)
    vig = 1.0 - 0.35 * rr ** 2
    vf = np.floor(ff.astype(np.float32) * vig[..., None] + 0.5).astype(np.uint8)
    run(vf, "neg_vignette_flat_field", outdir, {"cameraState": "WalkingLit", "rois": {"flatField": True},
                                                "skip": ["a", "b", "d"]}, {"e": "FAIL"})
    # vignette on a normal frame is informational only: must not fail (e) by itself
    scene, base, fr = clean[("WalkingLit", 1080)]
    vb = np.floor(base.astype(np.float32) * vig[..., None] + 0.5).astype(np.uint8)
    r = run(vb, "info_vignette_content_frame", outdir, meta, {"e": "PASS"})
    print(f"       (content-frame corner/centre {r['checks']['e']['vignette_corner_centre']} is informational)")

    # ------------------------------------------------------------------ N/A and skip semantics
    print("== N/A handling: an unmeasurable check fails the frame unless skipped")
    H, W = 1080, 1920
    df = R.render(M.dark_flat(H, W), "WalkingLit", frame=4)
    r = run(df, "na_dark_flat_no_edges", outdir, {"cameraState": "WalkingLit"}, {"a": "PASS", "b": "N/A"})
    r2 = run(df, "na_dark_flat_skip_b", outdir, {"cameraState": "WalkingLit", "skip": ["bleed", "luma"]},
             {"a": "PASS", "b": "SKIP", "e": "PASS"})
    sem_ok = r["result"] == "FAIL" and r2["result"] == "PASS"
    print(f"{'ok  ' if sem_ok else 'BAD '} overall result {r['result']} without skip (want FAIL), "
          f"{r2['result']} with skip (want PASS)")
    if not sem_ok:
        FAILS.append("na_semantics")

    # ------------------------------------------------------------------ expectFail (negative-control captures)
    print("== expectFail: a negative-control capture asserts the FAIL of the check it exercises")
    scene, base, fr = clean[("WalkingLit", 1080)]
    xm = {"cameraState": "WalkingLit", "timeOfDay": "evening", "skip": ["luma"]}
    bo = R.render(scene, "WalkingLit", frame=fr, bleed_px=0.0)
    r1 = run(bo, "xfail_bleed_off_expect_b", outdir, dict(xm, expectFail=["bleed"]), {"b": "XFAIL", "a": "PASS"})
    go = R.render(scene, "WalkingLit", frame=fr, grain=0.0)
    r2 = run(go, "xfail_grain_off_expect_a", outdir, dict(xm, expectFail=["a"]), {"a": "XFAIL", "b": "PASS"})
    r3 = run(base, "xpass_correct_frame_expect_b", outdir, dict(xm, expectFail=["b"]), {"b": "XPASS"})
    x_ok = r1["result"] == "PASS" and r2["result"] == "PASS" and r3["result"] == "FAIL"
    print(f"{'ok  ' if x_ok else 'BAD '} results {r1['result']}/{r2['result']} for the expected failures (want PASS), "
          f"{r3['result']} when the expected failure does not happen (want FAIL)")
    if not x_ok:
        FAILS.append("expectfail_semantics")

    # ------------------------------------------------------------------ other states (informational)
    print("== other camera states (informational; state default skips applied)")
    for state, var in (("SeatedLit", "evening"), ("SeatedDarkNoGain", "night"), ("AwakeBed", "evening"),
                       ("DrowsyBedLit", "evening"), ("DrowsyBedDark", "night")):
        out = R.render(M.room(H, W, var), state, frame=3, time=1.0)
        p = save(out, f"info_{state}_1080p", outdir, {"cameraState": state, "timeOfDay": var})
        rr = LC.check_image(p)
        print(f"     {state:<18} " + " ".join(f"{c}:{rr['checks'][c]['status']:<4}" for c in LC.CHECK_IDS)
              + "  " + "; ".join(f"{c}: {rr['checks'][c]['reason']}" for c in LC.CHECK_IDS
                                 if rr['checks'][c]['status'] in ("FAIL", "N/A"))[:300])

    # ------------------------------------------------------------------ CLI smoke test
    print("== CLI smoke test (batch mode, --json, --md-row)")
    import subprocess
    js = os.path.join(outdir, "batch.json")
    sub = os.path.join(outdir, "cli")
    os.makedirs(sub, exist_ok=True)
    for name in ("pos_WalkingLit_1080p", "neg_grain_off_1080p"):
        for ext in (".png", ".json"):
            with open(os.path.join(outdir, name + ext), "rb") as src, open(os.path.join(sub, name + ext), "wb") as dst:
                dst.write(src.read())
    cp = subprocess.run([sys.executable, os.path.join(HERE, "look_check.py"), sub, "--json", js, "--md-row",
                         "--quiet"], capture_output=True, text=True)
    rows = [ln for ln in cp.stdout.splitlines() if ln.startswith("| ")]
    cli_ok = cp.returncode == 1 and len(rows) == 2 and all(ln.count("|") == 14 for ln in rows) and os.path.exists(js)
    print(f"{'ok  ' if cli_ok else 'BAD '} batch exit code {cp.returncode} (want 1: one frame fails), "
          f"{len(rows)} md rows, json {'written' if os.path.exists(js) else 'missing'}")
    for ln in rows:
        print("       " + ln[:200])
    if not cli_ok:
        FAILS.append("cli")
        print(cp.stdout[-2000:], cp.stderr[-2000:])

    # ------------------------------------------------------------------ summary
    n = len(RESULTS) + 1
    print(f"\n{n - len(FAILS)}/{n} controls as intended in {time.time() - t0:.0f} s"
          + (f"; FAILED: {', '.join(FAILS)}" if FAILS else ""))
    if a.keep:
        print(f"frames kept in {outdir}")
    else:
        import shutil
        shutil.rmtree(outdir, ignore_errors=True)
    return 1 if FAILS else 0


def gauss_instead_of_bleed(scene, fr, sigma=3.0):
    """The recipe chain with the one-sided bleed replaced by a symmetric Gaussian along rows."""
    H, W = scene.shape[:2]
    p = R.apply_preset("WalkingLit")
    a = R.pass_a(scene, fr, p["grain"], p["noise_lines"], R.jitter_value(fr, 0.5), R.tear_bands(fr, H))
    r = int(3 * sigma)
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k /= k.sum()
    pad = np.pad(a, ((0, 0), (r, r), (0, 0)), mode="edge")
    out = sum(pad[:, i:i + W] * k[i] for i in range(2 * r + 1))
    return R.gain_pass(out, p["brightness"], p["gamma"])


def pixelate(img, rows):
    H, W = img.shape[:2]
    cols = int(round(W * rows / H))
    yi = (np.arange(rows) * H / rows + H / rows / 2).astype(int)
    xi = (np.arange(cols) * W / cols + W / cols / 2).astype(int)
    small = img[yi][:, xi]
    yb = np.minimum((np.arange(H) * rows / H).astype(int), rows - 1)
    xb = np.minimum((np.arange(W) * cols / W).astype(int), cols - 1)
    return small[yb][:, xb]


if __name__ == "__main__":
    sys.exit(main())
