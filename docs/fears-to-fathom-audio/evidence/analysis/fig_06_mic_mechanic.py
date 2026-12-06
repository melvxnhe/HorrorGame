"""Fig 06: microphone mechanic of Ep 1 (mic_system.md): game 'db' = 20*log10(level) with level = squared peak => 40*log10(peak);
trigger when -20 < db < 1 (peak > -10 dBFS); meter = (db+70)/70 = 1 + peak_dBFS/35, unclamped."""
from _figcommon import *
import numpy as np
L = np.linspace(-70, 3, 800)                      # input peak, dBFS
db = 2 * L                                        # 40*log10(p) = 2 * peak dBFS
raw = 1 + L / 35
fig = plt.figure(figsize=(W, 7.4))
a1 = fig.add_axes([0.06, 0.13, 0.40, 0.72]); a2 = fig.add_axes([0.56, 0.13, 0.41, 0.72])

a1.plot(L, db, color=C["bed"], lw=2.6)
a1.axhspan(-20, 1, color=C["shot"], alpha=0.12)
a1.axhline(-20, color=C["shot"], lw=1.5, ls="--"); a1.axvline(-10, color=C["shot"], lw=1.5, ls="--")
a1.text(-69, -9, "trigger window  -20 < db < 1", color=C["shot"], fontsize=11.5, fontweight="bold")
a1.annotate("peak -10 dBFS = game db -20\n(|x| = 0.316)", xy=(-10, -20), xytext=(-52, -42), fontsize=11, arrowprops=dict(arrowstyle="->", color=C["ink"]))
a1.text(-69, 14, "upper bound db < 1 (= +0.5 dBFS) never matters:\nfloat samples stay <= 1.0", fontsize=10, color="#4a5568", va="center")
a1.set_xlim(-70, 3); a1.set_ylim(-140, 25)
a1.set_xlabel("input peak of the newest 128-sample window (dBFS)"); a1.set_ylabel('game "db" = 20*log10(peak^2) = 40*log10(peak) = 2 x peak dBFS')
a1.set_title("Loudness measure and trigger window", loc="left", fontsize=13)
for lo, hi, lab, y in ((-60, -45, "quiet room", -128), (-30, -18, "desk mic speech", -118), (-18, -8, "headset speech", -108)):
    a1.annotate("", xy=(hi, y), xytext=(lo, y), arrowprops=dict(arrowstyle="<->", color=C["other"]))
    a1.text((lo + hi) / 2, y + 3, lab, ha="center", fontsize=9.5, color="#4a5568")

a2.plot(L, raw, color="#a0aec0", lw=1.6, ls="--", label="raw target 1 + peak/35 (unclamped)")
a2.plot(L, np.clip(raw, 0, 1.0), color=C["step"], lw=2.8, label="meter shown (0..1, slew 1.5/s)")
a2.axhline(5 / 7, color=C["shot"], lw=1.5, ls="--"); a2.axvline(-10, color=C["shot"], lw=1.5, ls="--")
a2.text(-69, 5 / 7 + 0.025, "trigger line 0.714 (= 5/7) at peak -10 dBFS", color=C["shot"], fontsize=11.5, fontweight="bold")
a2.axvspan(-10, 3, color=C["shot"], alpha=0.12); a2.text(-3.5, 0.08, "fires\n(peak > -10 dBFS)", ha="center", color=C["shot"], fontsize=10.5)
a2.axvline(-35, color=C["other"], lw=1.2, ls=":"); a2.text(-34.3, 0.97, "meter 0 at -35 dBFS", fontsize=10, color="#4a5568")
a2.set_xlim(-70, 3); a2.set_ylim(-1.05, 1.15)
a2.set_xlabel("input peak (dBFS)"); a2.set_ylabel("meter value  = (db + 70) / 70 = 1 + peak_dBFS / 35")
a2.set_title("Meter mapping and the 0.714 trigger line", loc="left", fontsize=13)
a2.legend(loc="lower right", fontsize=10.5, frameon=False)
title(fig, 6, "The microphone mechanic: peak level, trigger window and meter",
      "One loud frame is enough: the game 'dB' is twice the peak dBFS because the peak is squared before 20*log10; the trigger fires at any peak above -10 dBFS.")
foot(fig, "Source: evidence/code/mic_system.md (micInput.cs readers, CONFIRMED maths; 'samples <= 1.0' LIKELY). Typical-level ranges are the mic_system.md estimates (SPECULATION until recordings). Drawn by fig_06_mic_mechanic.py.")
save(fig, "fig_06_mic_mechanic.png")
