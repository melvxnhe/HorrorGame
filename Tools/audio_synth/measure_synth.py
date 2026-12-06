#!/usr/bin/env python3
"""measure_synth - measure every synthesised asset with audiometrics and check it against its spec numbers.

    python measure_synth.py <dir> [--checks]
"""
import glob
import os
import sys

import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "docs", "fears-to-fathom-audio", "tools"))
import audiometrics as am  # noqa: E402


def silence_runs(x, thr=1e-5, min_s=0.05, fs=48000):
    a = np.max(np.abs(am.as_2d(x)), axis=1) < thr
    runs, i, n = [], 0, len(a)
    while i < n:
        if a[i]:
            j = i
            while j < n and a[j]:
                j += 1
            if (j - i) / fs > min_s:
                runs.append((i / fs, (j - i) / fs))
            i = j
        else:
            i += 1
    return runs


def measure_file(path):
    x, fs = sf.read(path, dtype="float64", always_2d=True)
    d = {"name": os.path.relpath(path).split("synth/")[-1][:-4] if "synth/" in path else os.path.basename(path)[:-4]}
    d["fs"], d["dur"], d["ch"] = fs, len(x) / fs, x.shape[1]
    d["tp"] = float(am.true_peak_dbtp(x, fs))
    d["peak"] = float(am.sample_peak_dbfs(x))
    d["kw"] = float(am.k_weighted_level(x, fs))
    d["lufs"] = float(am.integrated_loudness(x, fs)) if d["dur"] >= 3 else float("nan")
    d["centroid"] = float(am.spectral_centroid(x, fs))
    b = am.band_energies(x, fs)
    d["pct250"] = 100 * (10 ** (b["sub"] / 10) + 10 ** (b["bass"] / 10))
    d["presence"] = b["presence"]
    st = am.stereo_metrics(x, fs)
    d["corr"] = st["corr"] if x.shape[1] > 1 else float("nan")
    if d["dur"] >= 3:
        d["lra"] = float(am.loudness_range(x, fs))
        _, s = am.short_term(x, fs)
        d["st"] = am.series_stats(s)
    else:
        d["lra"] = float("nan")
        d["st"] = None
    ls = am.loop_seam(x, fs)
    d["seam"] = ls
    d["sil"] = silence_runs(x, fs=fs)
    d["hfcut"] = float(am.hf_cutoff_hz(x, fs))
    d["x"], d["fs_"] = x, fs
    return d


def fmt(v, f="%.1f"):
    return "-" if v is None or (isinstance(v, float) and not np.isfinite(v)) else f % v


def checks(d):
    """name -> list of (label, ok, text)"""
    n = d["name"]
    r = []
    ok = lambda lbl, c, t: r.append((lbl, bool(c), t))
    bed = n in ("bed_evening", "bed_night", "menu_drone")
    if n in ("bed_evening", "bed_night"):
        ok(">=80% <250Hz", d["pct250"] >= 80, "%.1f%%" % d["pct250"])
        ok("presence<=-30", d["presence"] <= -30, "%.1f" % d["presence"])
        ok("centroid", 120 <= d["centroid"] <= 300, "%.0f" % d["centroid"])
        lo, hi = (0.5, 0.85) if n == "bed_evening" else (0.3, 0.6)
        ok("corr", lo <= d["corr"] <= hi, "%.2f" % d["corr"])
        ok("ST p10>=p50-6", d["st"]["p10"] >= d["st"]["p50"] - 6, "%.1f/%.1f" % (d["st"]["p10"], d["st"]["p50"]))
        ok("no silence", not d["sil"], str(len(d["sil"])))
        ok("seam", d["seam"]["seamless"], "")
        ok("dur>=120", d["dur"] >= 120, "")
        ok("TP<=-3", d["tp"] <= -3.0 + 0.05, "%.1f" % d["tp"])
    if n == "drone_night_open":
        ok("dur 60-90", 60 <= d["dur"] <= 90, "%.1f" % d["dur"])
        sp = d["st"]["p95"] - d["st"]["p50"]
        ok("p95-p50 5-9", 5 <= sp <= 9, "%.1f" % sp)
        ok("ends silent", float(np.max(np.abs(d["x"][-48:]))) == 0.0, "")
        ok("TP<=-3", d["tp"] <= -2.95, "%.1f" % d["tp"])
    if n == "room_hum":
        ok("LRA<=1", d["lra"] <= 1.0, "%.2f" % d["lra"])
        ok("centroid 200-400", 200 <= d["centroid"] <= 400, "%.0f" % d["centroid"])
        ok("seam", d["seam"]["seamless"], "")
        ok("no silence", not d["sil"], "")
        ok("mono", d["ch"] == 1, "")
    if n == "alarm_loop":
        ok("dur>=2", d["dur"] >= 2, "")
        ok("seam", d["seam"]["seamless"], "")
        b = am.band_energies(d["x"], d["fs_"], bands=(("a", 2000, 4000), ("t", 20, 24000)))
        ok("2-4k dominant", b["a"] > -3, "%.1f dB" % b["a"])
        ok("mono", d["ch"] == 1, "")
    if n == "alarm_off_click":
        ok("dur 0.1-0.5", 0.1 <= d["dur"] <= 0.5, "%.2f" % d["dur"])
    if n == "heartbeat":
        ok("centroid~50", 40 <= d["centroid"] <= 62, "%.0f" % d["centroid"])
        ok("TP<=-1", d["tp"] <= -0.99, "%.2f" % d["tp"])
        ok("dur 5-7", 5 <= d["dur"] <= 7, "")
        # tempo check: onset spacing of the lub peaks
    if n == "glitch_swell":
        te, e = am.rms_envelope(d["x"], d["fs_"], win_s=0.1, hop_s=0.05)
        t_pk = float(te[int(np.argmax(e))])
        ok("TP<=-1", d["tp"] <= -0.99, "%.2f" % d["tp"])
        ok("hf cutoff ~8k", 6000 <= d["hfcut"] <= 10500, "%.0f" % d["hfcut"])
        ok("peak ~3.7s", 3.2 <= t_pk <= 4.2, "%.1f" % t_pk)
    if n == "doorbell":
        ok("TP<=-1", d["tp"] <= -0.99, "%.2f" % d["tp"])
        ok("dur 3-6", 3 <= d["dur"] <= 6, "")
        a = np.abs(d["x"][:, 0])
        k = int(np.argmax(a[:int(0.1 * d["fs_"])] > 0.9 * a[:int(0.1 * d["fs_"])].max()))
        ok("rise<=10ms", k / d["fs_"] - 0.02 <= 0.010, "%.1f ms" % ((k / d["fs_"] - 0.02) * 1000))
    if n == "menu_drone":
        ok("corr~0.6", 0.5 <= d["corr"] <= 0.7, "%.2f" % d["corr"])
        ok("seam", d["seam"]["seamless"], "")
        ok("dur>=90", d["dur"] >= 90, "")
        ok("no silence", not d["sil"], "")
        ok("ST p10>=p50-6", d["st"]["p10"] >= d["st"]["p50"] - 6, "%.1f/%.1f" % (d["st"]["p10"], d["st"]["p50"]))
        ok("TP<=-3", d["tp"] <= -2.95, "%.1f" % d["tp"])
    if n == "car_drive_loop":
        ok("seam", d["seam"]["seamless"], "")
        ok("dur>=10", d["dur"] >= 10, "")
        b = am.band_energies(d["x"], d["fs_"], bands=(("m", 200, 2000), ("l", 20, 200)))
        ok("200-2k present", b["m"] > -12, "%.1f dB" % b["m"])
    if n in ("ui_hover", "ui_click"):
        ok("TP<=-1", d["tp"] <= -0.99, "%.2f" % d["tp"])
        ok("dur", abs(d["dur"] - (0.07 if n == "ui_hover" else 0.3)) < 0.005, "%.3f" % d["dur"])
    if n.startswith("test_sine"):
        ok("peak -20.00", abs(d["peak"] + 20.0) < 0.01, "%.4f" % d["peak"])
    if n == "test_pink_mono":
        rms = am.rms_dbfs(d["x"])
        ok("rms -20", abs(rms + 20) < 0.1, "%.2f" % rms)
    if "step_" in n:
        ok("dur .15-.40", 0.15 <= d["dur"] <= 0.40 + 1e-6, "%.3f" % d["dur"])
        ok("TP<=-1", d["tp"] <= -0.99, "%.1f" % d["tp"])
        ok("mono", d["ch"] == 1, "")
        x = d["x"][:, 0]
        on = int(np.argmax(np.abs(x) > 0.05 * np.abs(x).max()))
        ok("start<=5ms", on / d["fs_"] <= 0.005, "%.1f ms" % (on / d["fs_"] * 1000))
        c3 = int(0.3 * d["fs_"])
        tot = float(np.sum(x ** 2))
        ok("dry", tot > 0 and (tot - float(np.sum(x[:c3] ** 2))) / tot < 0.01 + 1e-9, "")
        if "wood" in n:
            ok("centroid 200-350", 200 <= d["centroid"] <= 350, "%.0f" % d["centroid"])
    return r


PARAMS = {
    "bed_evening": ("N01", "180 s stereo loop; circular noise body hp32/lp170 (order 3) + mid layer 200-750 Hz, rho 0.72, slow noise-envelope motion, 3 drone partials 55/82.5/110 Hz; LUFS-I -24, TP cap -3"),
    "bed_night": ("N02", "180 s stereo loop; body lp150, sub rumble lp60, mid 180-800, rho 0.48, deeper independent per-channel motion, 4 sparse wrapped swell bumps, partials 41/61.5 Hz; LUFS-I -24, TP cap -3"),
    "drone_night_open": ("N03", "82 s stereo, no loop; noise body lp125 + 5 detuned partials 49-146.5 Hz entering over a 64 s build (-13.5 dB -> 0), cos^2 18 s fade-out to digital zero, 50 ms fade-in; LUFS-I -24"),
    "room_hum": ("N04", "60 s mono loop; 50 Hz harmonics 50-800 Hz, 4 inharmonic motor partials (137.35/211.7/323.4/443.2 Hz), light broadband 90-1400 Hz, +-0.1 dB breathing; LUFS-I -24"),
    "alarm_loop": ("N10", "2 s mono loop; 2 cycles of 4 x 0.1 s beeps (0.15 s pitch) at 2.7 kHz + weak 3rd harmonic, 3 ms ramps; file boundary inside a beep; peak -6 dBFS"),
    "alarm_off_click": ("N10", "0.15 s mono button click: 0.9-4.2 kHz noise tick + 780 Hz body; peak -4 dBFS"),
    "heartbeat": ("N18", "6 s mono; 5 beats at 55 bpm, lub 64->44 Hz sweep + dub 70->50 Hz (0.30 s later, 0.62 gain), lp 110 Hz; peak -1.5 dBFS"),
    "glitch_swell": ("N15", "6 s mono; randomly gated noise / grain stutter / sample-hold / bit-crush segments, swell envelope peak at 3.7 s then 0.75 s decay, lp ~6.5 kHz (order 20 filtfilt); peak -1.5 dBFS"),
    "doorbell": ("N20", "5 s mono; E5 (659.26) ding then C5 (523.25) dong 0.6 s later, 6 partials ratios 0.5/1/2/2.76/4.17/5.43 with decay 2.6-0.35 s, 0.4 s end fade; peak -1.5 dBFS"),
    "menu_drone": ("N21", "120 s stereo loop; 9 swelling pad voices (Bb1-E4), 5 harmonics each, per-channel detuned copies (corr tuned by common/independent weights 0.78/0.63) + 60-700 Hz noise; LUFS-I -24"),
    "car_drive_loop": ("N09", "12 s mono loop; engine fundamental 34 Hz x 14 harmonics (lp 420) with periodic wobble + tyre noise 200-2000 Hz + wind <250 Hz; LUFS-I -24"),
    "ui_hover": ("N13", "0.07 s soft tick (1.5-5 kHz noise + 1750 Hz ping); peak -6 dBFS"),
    "ui_click": ("N13", "0.3 s soft low click (105-165 Hz thump + 0.2-1.8 kHz noise tick); peak -6 dBFS"),
    "test_sine_1k_stereo_m20": ("S11.1", "10 s 1 kHz dual-mono, 16-bit PCM, sample peak 3277/32768 = -20.00 dBFS"),
    "test_sine_1k_mono_m20": ("S11.1", "10 s 1 kHz mono, 16-bit PCM, sample peak -20.00 dBFS"),
    "test_pink_mono": ("S11.1", "3 s mono pink noise (1/sqrt f above 20 Hz), RMS -20 dBFS, 24-bit"),
}
STEP_PARAMS = {
    "wood": "modal body 125-300 Hz (4 random modes, tau 30-70 ms), heel + toe transient 40-70 ms apart, 70-120 Hz board knock, light 150-700 Hz noise",
    "carpet": "softer: modes 90-200 Hz, tau 20-40 ms, 5 ms attack, 100-360 Hz noise",
    "grass": "2 modes 150-420 Hz + 0.9-5 kHz noise with random crackle micro-bursts, lp 7 kHz",
    "paving": "modes 300-900 Hz + 0.6-3 kHz noise, 1.5 ms attack",
}


def write_readme(rows, path):
    L = ["Synthesised assets of Phase B (audio). Own work by this project, regenerable with ftf_synth.py",
         "(python ftf_synth.py --out <dir>); deterministic seeds; no external material, no Fears to Fathom sound used.",
         "Measured with docs/fears-to-fathom-audio/tools/audiometrics.py via measure_synth.py. 48 kHz; 24-bit WAV",
         "(test sines 16-bit). Beds, drone, hum, car, menu music are normalised to LUFS-I -24 (TP cap -3 dBTP);",
         "runtime level is set by AudioSource volume / mixer. Footsteps: each clip K-weighted ungated level -20 +-0.5 LU, TP <= -1.",
         ""]
    for d in rows:
        n = d["name"]
        if n.startswith("step_"):
            continue
        nid, par = PARAMS.get(n, ("?", ""))
        lu = fmt(d["lufs"]) if np.isfinite(d["lufs"]) else "K%.1f" % d["kw"]
        L.append("%s [%s] %.2f s, %d ch" % (n, nid, d["dur"], d["ch"]))
        L.append("  parameters: " + par)
        L.append("  measured: LUFS-I %s, TP %.1f dBTP, centroid %.0f Hz, %.1f%% <250 Hz, presence %.1f dB, corr %s, LRA %s, loop_seam %s (step %.1f dB, jump_z %.1f, slope_z %.1f)" % (
            lu, d["tp"], d["centroid"], d["pct250"], d["presence"], fmt(d["corr"], "%.2f"), fmt(d["lra"], "%.2f"),
            d["seam"]["seamless"], d["seam"]["level_step_db"], d["seam"]["jump_z"], d["seam"]["slope_z"]))
        L.append("")
    for k in ("wood", "carpet", "grass", "paving"):
        r = [d for d in rows if d["name"].startswith("step_" + k)]
        if not r:
            continue
        kw = [d["kw"] for d in r]
        L.append("step_%s_01..%02d [N05-N08] mono, %.2f-%.2f s" % (k, len(r), min(d["dur"] for d in r), max(d["dur"] for d in r)))
        L.append("  parameters: " + STEP_PARAMS[k] + "; per-clip randomised modes, timing, noise colour")
        L.append("  measured: K-level median %.1f, spread %.2f LU, centroid median %.0f Hz, max TP %.1f dBTP" % (
            np.median(kw), max(kw) - min(kw), np.median([d["centroid"] for d in r]), max(d["tp"] for d in r)))
        L.append("")
    open(path, "w").write("\n".join(L))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    root = args[0] if args else "/home/user/ftf_audio_work/synth"
    files = sorted(glob.glob(os.path.join(root, "*.wav")) + glob.glob(os.path.join(root, "footsteps", "*", "*.wav")))
    rows, allchecks = [], {}
    for f in files:
        d = measure_file(f)
        d["name"] = os.path.relpath(f, root)[:-4].replace("footsteps/", "").split("/")[-1]
        rows.append(d)
        allchecks[d["name"]] = checks(d)
    hdr = "%-26s %6s %2s %7s %6s %6s %6s %7s %5s %5s %-26s %s" % (
        "file", "dur", "ch", "LUFS-I", "TP", "centr", "%<250", "pres dB", "corr", "LRA", "loop_seam", "sil_runs")
    print(hdr)
    print("-" * len(hdr))
    for d in rows:
        s = d["seam"]
        seam = "%s st%.1f j%.1f s%.1f" % ("OK " if s["seamless"] else "no ", s["level_step_db"], s["jump_z"], s["slope_z"])
        lu = fmt(d["lufs"]) if np.isfinite(d["lufs"]) else "K%.1f" % d["kw"]
        print("%-26s %6.2f %2d %7s %6.1f %6.0f %6.1f %7.1f %5s %5s %-26s %s" % (
            d["name"], d["dur"], d["ch"], lu, d["tp"], d["centroid"], d["pct250"], d["presence"],
            fmt(d["corr"], "%.2f"), fmt(d["lra"], "%.2f"), seam,
            ",".join("%.1f+%.2fs" % r for r in d["sil"]) or "-"))
    print("\nSTEP SETS (K-weighted ungated level):")
    for k in ("wood", "carpet", "grass", "paving"):
        v = [d["kw"] for d in rows if d["name"].startswith("step_" + k)]
        if v:
            print("  %-7s n=%d median %.2f spread %.2f LU centroid(median) %.0f Hz" % (
                k, len(v), np.median(v), max(v) - min(v), np.median([d["centroid"] for d in rows if d["name"].startswith("step_" + k)])))
    wm = [d["kw"] for d in rows if d["name"].startswith("step_wood")]
    cm = [d["kw"] for d in rows if d["name"].startswith("step_carpet")]
    if wm and cm:
        print("  carpet-wood median diff %.2f LU (limit +-2)" % (np.median(cm) - np.median(wm)))
    wc = np.median([d["centroid"] for d in rows if d["name"].startswith("step_wood")]) if wm else 0
    cc = np.median([d["centroid"] for d in rows if d["name"].startswith("step_carpet")]) if cm else 0
    if wm and cm:
        print("  carpet centroid <= wood centroid: %s (%.0f vs %.0f)" % (cc <= wc, cc, wc))
    print("\nCHECKS (FAIL only):")
    nf = 0
    for name, cl in allchecks.items():
        for lbl, okv, txt in cl:
            if not okv:
                nf += 1
                print("  FAIL %-24s %-16s %s" % (name, lbl, txt))
    print("  %d failing checks of %d" % (nf, sum(len(c) for c in allchecks.values())))
    if "--readme" in sys.argv:
        write_readme(rows, os.path.join(HERE, "README_synth.txt"))
    if "--checks" in sys.argv:
        for name, cl in allchecks.items():
            print(name, " | ".join("%s=%s" % (l, t) for l, o, t in cl))


if __name__ == "__main__":
    main()
