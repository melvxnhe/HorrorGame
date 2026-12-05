"""Fig 08: level over time across the loop wrap of the two beds (F§13). The clip is concatenated with itself and the
momentary loudness (400 ms, ungated, K-weighted, audiometrics) is plotted around the wrap. Decoded clips are local only."""
from _figcommon import *
import numpy as np, glob
import audiometrics as am
def load(sub):
    x, fs = am.load(glob.glob(os.path.join(CLIPS, f"*{sub}*.wav"))[0]); return x, fs

fig = plt.figure(figsize=(W, 9.2))
gs = fig.add_gridspec(2, 2, left=0.065, right=0.975, top=0.88, bottom=0.08, hspace=0.45, wspace=0.14, width_ratios=[2.1, 1])
a = fig.add_subplot(gs[0, :]); b = fig.add_subplot(gs[1, 0]); z = fig.add_subplot(gs[1, 1])

def wrapplot(ax, sub, pre, post, col, volhi, vollo, label):
    x, fs = load(sub); n = len(x); dur = n / fs
    seg = np.vstack([x[n - int(pre * fs):], x[:int(post * fs)]])
    t, L = am.momentary(seg, fs, hop_s=0.1)
    t = t - pre                       # 0 = the wrap
    L = np.where(np.isfinite(L), L, -100.0)
    ax.plot(t, L, color=col, lw=1.8)
    ax.axvline(0, color=C["shot"], lw=1.6, ls="--"); ax.text(0.3, -92, "loop wrap", color=C["shot"], fontsize=10.5, va="bottom")
    ax.set_ylim(-100, -10); ax.set_xlim(-pre, post)
    ax.set_xlabel("time relative to the loop wrap (s)"); ax.set_ylabel("momentary LUFS (clip level)")
    ax.fill_between(t, -100, L, color=col, alpha=0.10)
    ax.set_title(label, loc="left", fontsize=13)
    return x, fs, t, L, dur

# INSOMNIA: 439.9 s loop
x, fs, t, L, dur = wrapplot(a, "INSOMNIA", 70, 25, C["bed"], 0.2, 0.05, "Evening bed INSOMNIA (440 s loop, 2D, volume 0.05 / 0.2): about 25 s fade-out, 6.66 s of digital silence, 2 s fade-in")
tail_sil, lead_sil = 2.37, 4.29            # clip_measurements.csv trail_silence_s / lead_silence_s (F§13)
M = {r["name"][:12]: r for r in rows("clip_measurements.csv")}
r = [v for k, v in M.items() if k.startswith("y2mate")][0]
tail_sil, lead_sil = fnum(r["trail_silence_s"]), fnum(r["lead_silence_s"])
a.axvspan(-tail_sil, lead_sil, color="#e53e3e", alpha=0.18)
a.annotate(f"{tail_sil + lead_sil:.2f} s true silence\n(trail {tail_sil:.2f} + lead {lead_sil:.2f} s)", xy=(0.8, -97), xytext=(8, -80), fontsize=11, color=C["shot"], arrowprops=dict(arrowstyle="->", color=C["shot"]))
a.annotate("about 25 s fade-out\n(-32 to -38, then silence)", xy=(-15, -41), xytext=(-45, -85), fontsize=11, arrowprops=dict(arrowstyle="->", color=C["ink"]))
a.text(-69, -96, "bed drops out for about 30 s every 7.3 min; first 4.3 s after scene start also silent", ha="left", fontsize=10.5, color="#4a5568")

# darkScene 119.4 s loop
x2, fs2, t2, L2, dur2 = wrapplot(b, "darkScene", 30, 15, C["purple"], 0.1, 0.02, "Night bed darkScene (119 s loop, 2D, volume 0.02 / 0.1): 10 s hole, then restart at full level")
b.annotate("last ~10 s near silence\n(-65 to -81 LUFS)", xy=(-9, -70), xytext=(-29, -92), fontsize=11, arrowprops=dict(arrowstyle="->", color=C["ink"]))
b.annotate("hard attack after the wrap\n(seam step 70.6 dB, jump_z 45)", xy=(0.6, -22), xytext=(3.5, -50), fontsize=11, color=C["shot"], arrowprops=dict(arrowstyle="->", color=C["shot"]))

# zoom of the waveform around the darkScene wrap (+-40 ms), left channel
n = len(x2); h = int(0.04 * fs2)
w = np.concatenate([x2[n - h:, 0], x2[:h, 0]]); tt = (np.arange(len(w)) - h) / fs2 * 1000
z.plot(tt, w, color=C["purple"], lw=1.0); z.axvline(0, color=C["shot"], ls="--", lw=1.5)
jump = abs(x2[0, 0] - x2[-1, 0])
z.set_xlabel("time relative to the wrap (ms)"); z.set_ylabel("sample value (full scale 1.0)")
z.set_title("darkScene waveform at the wrap: click", loc="left", fontsize=13)
z.text(0.04, 0.95, f"last 40 ms ~ silence (-87 dBFS)\nfirst 40 ms peak {20*np.log10(np.max(np.abs(x2[:h])) + 1e-12):.0f} dBFS\nsample jump at the wrap {np.abs(x2[0]-x2[-1]).max():.3f} FS\n(at volume 0.1: about -36 dBFS)", transform=z.transAxes, va="top", fontsize=10.5, color=C["shot"])
title(fig, 8, "Loop defects of the two beds: level over time across the wrap",
      "Both beds are 2D loops that play for the whole scene. The evening bed has a 30 s dropout every 7.3 min, the night bed a 10 s hole and a click every 2 min.")
foot(fig, "Source: decoded clips (local only) via tools/audiometrics.py momentary(); numbers match clip_measurements.csv loop_seam_* / lead_silence_s / trail_silence_s and findings_assets.md F§13. Drawn by fig_08_loop_defects.py.")
save(fig, "fig_08_loop_defects.png")
