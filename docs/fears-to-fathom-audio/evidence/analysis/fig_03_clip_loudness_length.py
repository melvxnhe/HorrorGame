"""Fig 03: clip loudness (lufs_level) per category (strip + box) and clip length histogram. Data: clip_measurements.csv."""
from _figcommon import *
import numpy as np
M = rows("clip_measurements.csv")
cats = {}
for r in M:
    cats.setdefault(r["category"].rstrip("?"), []).append((fnum(r["lufs_level"]), fnum(r["duration_s"]), r["name"]))
order = sorted(cats, key=lambda k: -len(cats[k]))
fig = plt.figure(figsize=(W, 7.6))
ax = fig.add_axes([0.11, 0.11, 0.46, 0.74]); bx = fig.add_axes([0.67, 0.11, 0.31, 0.74])
rng = np.random.default_rng(3)
allv = []
for i, k in enumerate(order):
    v = np.array([a for a, _, _ in cats[k]]); allv += list(v)
    ax.boxplot([v], positions=[i], widths=0.5, orientation="horizontal", showfliers=False, patch_artist=True,
               boxprops=dict(fc="#edf2f7", ec="#4a5568"), medianprops=dict(color=C["shot"], lw=2), whiskerprops=dict(color="#4a5568"), capprops=dict(color="#4a5568"))
    ax.scatter(v, i + rng.uniform(-0.18, 0.18, len(v)), s=26, color=C["bed"], alpha=0.8, zorder=4)
    ax.text(3.0, i, f"n={len(v)}  spread {v.max()-v.min():.1f} LU", va="center", fontsize=10, color=C["ink"])
allv = np.array(allv)
ax.set_yticks(range(len(order))); ax.set_yticklabels(order); ax.invert_yaxis()
ax.set_xlim(-52, 20); ax.axvline(np.median(allv), color=C["amber"], ls="--", lw=1.5)
ax.text(np.median(allv) + 0.5, len(order) - 0.55, f"median {np.median(allv):.1f}", color=C["amber"], fontsize=10)
ax.set_xlabel("clip loudness (LUFS; integrated, or K-weighted ungated for clips < 1.2 s)")
ax.set_title(f"All {len(allv)} clips: {allv.min():.1f} to {allv.max():.1f} LUFS, SD {allv.std(ddof=1):.1f} LU, no normalisation", fontsize=12.5, loc="left", pad=8)
ax.grid(axis="y", visible=False)
d = np.array([b for _, b, _ in sum(cats.values(), [])])
bins = np.logspace(np.log10(0.1), np.log10(500), 21)
bx.hist(d, bins=bins, color=C["step"], alpha=0.85, ec="white")
from matplotlib.ticker import MaxNLocator
bx.yaxis.set_major_locator(MaxNLocator(integer=True))
bx.set_xscale("log"); bx.set_xlabel("clip length (s, log axis)"); bx.set_ylabel("number of clips")
for t, l in ((1, "1 s"), (10, "10 s"), (60, "1 min"), (300, "5 min")):
    bx.axvline(t, color="#a0aec0", lw=0.8)
bx.set_title(f"Length: median {np.median(d):.1f} s, {np.sum(d<1)} clips < 1 s, {np.sum(d>60)} > 60 s\ntotal {d.sum()/60:.0f} min", fontsize=12.5, loc="left", pad=8)
title(fig, 3, "Clip loudness per category and clip length distribution (91 clips, Episode 1)",
      "Category labels are the T8 guesses from names (the '?' was dropped). Each dot is one clip; the red bar is the category median.")
foot(fig, "Source: evidence/files/clip_measurements.csv (lufs_level, duration_s; audiometrics 1.0.0). F§12 text: footsteps 13.8 LU, scares 34.8, voice 34.7, ambience 30.0, foley 21.1. Drawn by fig_03_clip_loudness_length.py.")
save(fig, "fig_03_clip_loudness_length.png")
