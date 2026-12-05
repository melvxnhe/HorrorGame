"""Fig 09: 3D rolloff curves for the actual minDistance groups of Ep 1 (F§9). Model (LIKELY): Unity logarithmic gain = min/d for d > min, 1 inside;
the single Linear source (horror builder, min 11.97 m, max 500 m): gain = 1 - (d - min)/(max - min). Counts from findings_assets.md F§9 table."""
from _figcommon import *
import numpy as np
d = np.logspace(np.log10(0.5), np.log10(40), 600)
def log_gain(mn): return 20 * np.log10(np.where(d > mn, mn / d, 1.0))
def lin_gain(mn, mx): return 20 * np.log10(np.clip(1 - (d - mn) / (mx - mn), 1e-6, 1) * np.where(d > mn, 1, 1))
groups = [("1.00 m (47): doors, blinds, radio, alarm, fridge doors", 1.0, 1.0, C["bed"]),
          ("1.19 m (1): evening fridge room tone", 1.19, 1.19, "#319795"),
          ("1.56 m (1): TV video sound", 1.56, 1.56, C["step"]),
          ("2.05-2.50 m (4): chase figure, stove, glass, doorbell", 2.05, 2.5, C["amber"]),
          ("3.10-3.44 m (2): intruder footsteps, dog bark", 3.1, 3.44, "#dd6b20"),
          ("6.0-7.7 m (5): cars, police siren", 6.0, 7.7, C["shot"])]
fig = plt.figure(figsize=(W, 8.2))
ax = fig.add_axes([0.065, 0.10, 0.62, 0.78])
for lab, lo, hi, col in groups:
    if hi > lo:
        ax.fill_between(d, log_gain(lo), log_gain(hi), color=col, alpha=0.28)
        ax.plot(d, log_gain(lo), color=col, lw=1.4); ax.plot(d, log_gain(hi), color=col, lw=1.4)
    else:
        ax.plot(d, log_gain(lo), color=col, lw=2.4)
    ax.plot([], [], color=col, lw=4, label=lab)
ax.plot(d, lin_gain(11.97, 500), color=C["purple"], lw=2.4, ls="--", label=f"11.97 m, LINEAR (1): horror builder ({float(lin_gain(11.97, 500)[np.argmin(abs(d - 30))]):.2f} dB at 30 m by the linear formula)")
ax.set_xscale("log"); ax.set_xlim(0.5, 40); ax.set_ylim(-30, 1.5)
ax.set_xticks([0.5, 1, 2, 4, 8, 16, 32]); ax.set_xticklabels(["0.5", "1", "2", "4", "8", "16", "32"])
ax.set_xlabel("distance from the listener (m)"); ax.set_ylabel("distance gain (dB)")
ax.legend(loc="lower left", fontsize=10.2, frameon=True, framealpha=0.95)
for dd, lab in ((0.9, "bed cam to alarm 0.9"), (4.7, "sofa to TV 4.7"), (13.0, "fridge from quiet room 13")):
    ax.axvline(dd, color="#a0aec0", lw=1, ls=":"); ax.text(dd * 1.03, 0.6, lab, rotation=90, fontsize=9, va="top", color="#4a5568")
ax.set_title("Gain vs distance by minDistance group (rolloff scale 1)", loc="left", fontsize=13)
# table at right
tx = fig.add_axes([0.70, 0.10, 0.285, 0.78]); tx.axis("off")
ds = (1, 2, 4, 8)
tx.text(0, 1.0, "gain (dB) at", fontsize=11.5, fontweight="bold", va="top")
tx.text(0.37, 1.0, "   ".join(f"{x:>2d} m" for x in ds) if False else "".join(f"{str(x) + ' m':>6s} " for x in ds), fontsize=11.5, fontweight="bold", va="top", family="DejaVu Sans Mono")
rowsd = [("min 1.00", 1.0), ("min 1.19", 1.19), ("min 1.56", 1.56), ("min 2.05", 2.05), ("min 2.50", 2.5), ("min 3.10", 3.1), ("min 3.44", 3.44), ("min 6.0", 6.0), ("min 7.7", 7.7)]
y = 0.92
for lab, mn in rowsd:
    g = [20 * np.log10(mn / x) if x > mn else 0.0 for x in ds]
    tx.text(0, y, lab, fontsize=11, va="top", family="DejaVu Sans Mono")
    tx.text(0.37, y, "".join(f"{v:6.1f} " for v in g).replace("-0.0", " 0.0"), fontsize=11, va="top", family="DejaVu Sans Mono")
    y -= 0.055
tx.text(0, y - 0.02, "Reading:\n- min 1 m: a prop 4 m away is 12 dB down,\n  the next room (6-8 m) 16-18 dB down.\n- no wall occlusion: fridge heard by\n  distance alone.\n- scare props (2-3.4 m) and cars/siren\n  (6-8 m) were set to carry: 4-11 dB\n  lost at 4-8 m.\n- horror builder is effectively 2D:\n  inside its 11.97 m min distance\n  everywhere in the house.\n- spread 0: every 3D source is a\n  point, panned by azimuth only.", fontsize=10.2, va="top", color="#2d3748", linespacing=1.4)
title(fig, 9, "3D rolloff curves for the minDistance groups actually used in Episode 1",
      "84 of 85 sources use logarithmic rolloff (gain = min / distance beyond min); max distance 500 m is never reached in the house. Shaded: groups with a range of min distances.")
foot(fig, "Source: evidence/files/findings_assets.md F§9 (table of 7 groups; model LIKELY: Unity/FMOD inverse-distance rolloff, rolloff scale 1), sources.csv min_distance / rolloff_mode. Drawn by fig_09_rolloff_curves.py.")
save(fig, "fig_09_rolloff_curves.png")
