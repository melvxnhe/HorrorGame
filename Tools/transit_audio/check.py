"""check.py - measures the transit clips (Assets/Iwatsuki/Audio/Transit/) and runs the phase B asset hygiene check on them.

1. Table per clip: length, channels, loop / one-shot, sample peak, true peak, LUFS-I (K-weighted level for clips under 0.4 s, where
   the gated LUFS-I has no block), RMS, DC offset, first / last sample, and for loops the wrap seam (audiometrics.loop_seam:
   level step dB, jump_z, slope_z) plus the raw |x[0] - x[-1]|.
2. `Tools/audio_check.py assets` on the folder as it is (uncategorised: rate, channels, true peak <= -1.0, clipping, stereo corr).
3. The same on a /tmp copy with `<file>.check.json` sidecars {"loop": true} for the long loops, so A-LOOP (seam, silence run,
   ST p10 - p50) runs too. The relay cycles (0.75 / 0.9 s) are too short for the 3 s ST window: their seam is in table 1.
4. --png DIR: a spectrogram PNG per clip (log frequency 30 Hz - 24 kHz, 90 dB range) for a look at aliasing / clipping.
Run:  /home/user/ftf_audio_work/venv/bin/python -I Tools/transit_audio/check.py [--png /tmp/transit_spec]
Exit code 1 if any check FAILs.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "town_audio"))
import townlib as tl  # noqa: E402

am = tl.am
sys.path.insert(0, HERE)
import transit_audio as T  # noqa: E402

FOLDER = os.path.join(tl.REPO, "Assets", "Iwatsuki", "Audio", "Transit")
CHECKER = os.path.join(tl.REPO, "Tools", "audio_check.py")
SHORT_LOOPS = ("Taxi_Indicator", "Bus_Indicator")


def db(v):
    return 20 * np.log10(max(v, 1e-12))


def spectrogram_png(x, path, title_h=0):
    from PIL import Image
    m = x.mean(axis=1)
    nfft, hop = 2048, 256
    win = np.hanning(nfft)
    frames = max(1, (len(m) - nfft) // hop + 1)
    if len(m) < nfft:
        m = np.pad(m, (0, nfft - len(m)))
        frames = 1
    S = np.array([np.abs(np.fft.rfft(m[i * hop:i * hop + nfft] * win)) for i in range(frames)]).T
    S = 20 * np.log10(S + 1e-9)
    S -= S.max()
    f = np.fft.rfftfreq(nfft, 1 / T.FS)
    rows = 400
    fl = np.geomspace(30, 24000, rows)
    idx = np.clip(np.searchsorted(f, fl), 0, len(f) - 1)
    img = S[idx][::-1]
    img = np.clip((img + 90) / 90, 0, 1)
    cols = max(frames, 200)
    im = Image.fromarray((img * 255).astype(np.uint8)).resize((min(cols, 1600), rows))
    im.save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--png", default=None)
    a = ap.parse_args()
    kinds = {name: kind for name, _, kind, _, _ in T.CLIPS}
    print("%-18s %6s %2s %-5s %7s %7s %8s %7s %8s %9s %s" % ("clip", "len_s", "ch", "kind", "peak", "TP", "LUFS-I", "RMS",
                                                          "DC", "x0/xN", "seam (loops): step_dB jump_z slope_z |x0-xN|"))
    bad = 0
    for name, _, kind, _, _ in T.CLIPS:
        p = os.path.join(FOLDER, name + ".wav")
        x = tl.read(p)
        dur = len(x) / T.FS
        peak = db(np.max(np.abs(x)))
        tp = tl.tp_db(x)
        li = tl.lufs_i(x)
        lvl = "%7.1f" % li if np.isfinite(li) else "%6.1fK" % am.k_weighted_level(x, T.FS)
        r = db(np.sqrt(np.mean(x ** 2)))
        dc = float(np.max(np.abs(x.mean(axis=0))))
        edge = "%.0e/%.0e" % (np.max(np.abs(x[0])), np.max(np.abs(x[-1])))
        seam = ""
        if kind == "loop":
            s = am.loop_seam(x, T.FS)
            jump = float(np.max(np.abs(x[0] - x[-1])))
            seam = "%5.2f %5.2f %5.2f %.1e" % (s["level_step_db"], s["jump_z"], s["slope_z"], jump)
            if name not in SHORT_LOOPS and not s["seamless"]:
                bad += 1
                seam += "  NOT SEAMLESS"
        elif np.max(np.abs(x[0])) > 1e-4 or np.max(np.abs(x[-1])) > 1e-4:
            bad += 1
            edge += " EDGE!"
        if tp > T.TP_MAX:
            bad += 1
        print("%-18s %6.2f %2d %-5s %7.1f %7.1f %8s %7.1f %8.1e %9s %s" % (name, dur, x.shape[1], kind, peak, tp, lvl, r, dc, edge, seam))
        if a.png:
            os.makedirs(a.png, exist_ok=True)
            spectrogram_png(x, os.path.join(a.png, name + ".png"))
    print("TABLE problems: %d" % bad)

    py = sys.executable
    print("\n== audio_check.py assets %s" % os.path.relpath(FOLDER, tl.REPO))
    r1 = subprocess.run([py, CHECKER, "assets", FOLDER], capture_output=True, text=True)
    fails = [ln for ln in r1.stdout.splitlines() if ln.startswith("FAIL")]
    print("\n".join(fails + [ln for ln in r1.stdout.splitlines() if ln.startswith("SUMMARY")]))

    tmp = tempfile.mkdtemp(prefix="transit_check_")
    try:
        for name, _, kind, _, _ in T.CLIPS:
            shutil.copy(os.path.join(FOLDER, name + ".wav"), tmp)
            if kind == "loop" and name not in SHORT_LOOPS:
                with open(os.path.join(tmp, name + ".wav.check.json"), "w") as fh:
                    json.dump({"loop": True}, fh)
        print("\n== audio_check.py assets (copy with loop sidecars: A-LOOP on the long loops)")
        r2 = subprocess.run([py, CHECKER, "assets", tmp], capture_output=True, text=True)
        out = r2.stdout.splitlines()
        print("\n".join([ln for ln in out if ln.startswith("FAIL") or "A-LOOP" in ln] + [ln for ln in out if ln.startswith("SUMMARY")]))
    finally:
        shutil.rmtree(tmp)
    return 1 if (bad or r1.returncode or r2.returncode) else 0


if __name__ == "__main__":
    sys.exit(main())
