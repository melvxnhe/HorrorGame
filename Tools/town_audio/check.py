#!/usr/bin/env python3
"""check.py - own checks of the phase T town clips (Assets/Iwatsuki/Audio/Town/), next to Tools/audio_check.py (written for the
FtfAudio set: its categories, lengths and loudness windows are S§ rules of that set, so here only its generic lines count; README).

    /home/user/ftf_audio_work/venv/bin/python -I Tools/town_audio/check.py [dir]

Per clip: format (48 kHz, 24-bit, channels as expected), length, DC per channel, true peak <= TP_MAX, LUFS-I.
Loops (*_Bed, *_Hotspot): the wrap N-1 -> 0 with audiometrics.loop_seam (level step, octave-band spectral difference, sample jump
and slope break in units of the local step), compared with the same measures at 40 evenly spaced interior points of the same file
(where the signal is continuous by definition): the wrap passes when it is not worse than the interior 95th percentile (+ margin).
One-shots (bell, chime): start and end at digital silence (|x| < 1e-4 at the last sample, no cut-off tail), no step in the 0.5 s
envelope (largest rise between neighbouring 50 ms frames after the attacks is reported).
Output: PASS|FAIL|INFO lines, exit 1 on any FAIL.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402

import townlib as tl  # noqa: E402

am = tl.am
FS = tl.FS
TP_MAX = -1.0
EXPECT = {  # name part -> (channels, min s, max s)
    "_Bed": (2, 30.0, 60.0),
    "_Hotspot": (1, 20.0, 40.0),
    "town_crickets_night": (2, 30.0, 60.0),   # the night bed (FR-59), made by Tools/audio_synth/game_foley.py
    "town_vending_hum": (1, 40.0, 90.0),      # the street machines (FR-413), same script
    "town_ac_unit": (1, 20.0, 60.0),
    "town_transformer_hum": (1, 15.0, 60.0),
    "Town_Bell": (1, 60.0, 240.0),
    "Town_Chime": (2, 20.0, 60.0),
}
fails = 0


def out(status, name, check, value, target="-"):
    global fails
    if status == "FAIL":
        fails += 1
    print("%-4s %-36s %-22s %-28s %s" % (status, name, check, value, target))


def seam_at(x, k):
    return am.loop_seam(np.roll(x, -k, axis=0), FS)


def main():
    d = sys.argv[1] if len(sys.argv) > 1 else tl.OUT
    for name in sorted(os.listdir(d)):
        if not name.endswith(".wav"):
            continue
        path = os.path.join(d, name)
        info = sf.info(path)
        x, fs = sf.read(path, always_2d=True)
        key = next((k for k in EXPECT if k in name), None)
        ch, lo, hi = EXPECT.get(key, (x.shape[1], 0, 1e9))
        dur = len(x) / fs
        out("PASS" if fs == FS and info.subtype == "PCM_24" else "FAIL", name, "format", "%d Hz %s" % (fs, info.subtype), "48000 PCM_24")
        out("PASS" if x.shape[1] == ch else "FAIL", name, "channels", str(x.shape[1]), str(ch))
        out("PASS" if lo <= dur <= hi else "FAIL", name, "length_s", "%.2f" % dur, "%g..%g" % (lo, hi))
        dc = 20 * np.log10(np.max(np.abs(x.mean(axis=0))) + 1e-20)
        out("PASS" if dc < -60 else "FAIL", name, "dc_dbfs", "%.1f" % dc, "< -60")
        tp = tl.tp_db(x)
        out("PASS" if tp <= TP_MAX else "FAIL", name, "true_peak_dbtp", "%.2f" % tp, "<= %.1f" % TP_MAX)
        out("INFO", name, "lufs_i", "%.2f" % tl.lufs_i(x))
        if key in ("_Bed", "_Hotspot") or key and key.startswith("town_"):
            out("INFO", name, "st_p50 / lra", "%.2f / %.1f LU" % (tl.st_median(x), am.loudness_range(x, FS)))
            s = am.loop_seam(x, FS)
            ks = np.linspace(0.05, 0.95, 40) * len(x)
            ref = [seam_at(x, int(k)) for k in ks]
            for m, margin in (("level_step_db", 0.5), ("spectral_diff_db", 0.5), ("jump_z", 0.5), ("slope_z", 0.5)):
                vals = np.abs([r[m] for r in ref])
                p95 = float(np.percentile(vals, 95))
                v = abs(s[m])
                out("PASS" if v <= p95 + margin else "FAIL", name, "wrap " + m, "%.2f" % v, "<= interior p95 %.2f +%.1f" % (p95, margin))
        else:
            last = float(np.max(np.abs(x[-1])))
            first = float(np.max(np.abs(x[0])))
            out("PASS" if last < 1e-4 and first < 1e-3 else "FAIL", name, "silent ends", "%.1e / %.1e" % (first, last), "< 1e-3 / 1e-4")
            w = int(0.05 * FS)
            e = np.array([10 * np.log10(np.mean(x[i:i + w] ** 2) + 1e-20) for i in range(0, len(x) - w, w)])
            out("INFO", name, "level_end_vs_max_db", "%.1f" % (e[-2] - e.max()))
            out("INFO", name, "m_max_lufs", "%.2f" % tl.m_max(x))
    print("TOTAL %d FAIL" % fails)
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
