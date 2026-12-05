"""Fig 07: footstep timing and gain (K§2: intervals 0.74 / 0.60-0.62 / 1.24 s; gain 0.9 evening vs 0.272 night) and the level of the 5 wood clips as built."""
from _figcommon import *
import numpy as np
fig = plt.figure(figsize=(W, 8.6))
gs = fig.add_gridspec(2, 2, left=0.07, right=0.97, top=0.88, bottom=0.11, hspace=0.45, wspace=0.18, height_ratios=[1, 1.15])
a = fig.add_subplot(gs[0, :]); b = fig.add_subplot(gs[1, 0]); c = fig.add_subplot(gs[1, 1])

# A: step timelines over 7 s. Walk 0.74 s every step; sprint alternates 0.60/0.62; crouch 1.24 s (K§2, step_timing.py)
modes = [("walk 1.5 m/s", [0.74], 0.725, C["step"]), ("sprint 2.0 m/s", [0.60, 0.62], 0.600, C["bed"]), ("crouch 0.75 m/s", [1.24], 1.225, C["amber"])]
T = 7.0
for i, (lab, iv, ideal, col) in enumerate(modes):
    y = 2 - i; t = 0.3; k = 0; ts = []
    while t < T:
        ts.append(t); t += iv[k % len(iv)]; k += 1
    a.vlines(ts, y - 0.28, y + 0.28, color=col, lw=3)
    a.vlines(np.arange(0.3, T, ideal), y - 0.36, y - 0.28, color="#a0aec0", lw=1.5)
    mean = 0.615 if len(iv) > 1 else iv[0]   # K§2: sprint mean 0.615 s (1.625 steps/s)
    a.text(T + 0.1, y, f"{lab}\nmeasured {('%.2f / %.2f s alternating, mean %.3f' % (iv[0], iv[1], mean)) if len(iv) > 1 else ('%.2f s' % iv[0])}\n{1/mean:.2f} steps/s, ideal {ideal:.3f} s (= bob {1/(2*ideal):.2f} Hz x 2)" if False else
           f"{lab}: {('%.2f / %.2f s' % (iv[0], iv[1])) if len(iv) > 1 else ('%.2f s' % iv[0])}  ({1/mean:.2f} steps/s)\nideal {ideal:.3f} s = 2 steps per bob cycle", va="center", fontsize=10.5, color=col)
a.set_xlim(0, T + 3.0); a.set_ylim(-0.7, 2.6); a.set_yticks([]); a.set_xlabel("time (s); coloured ticks = steps as coded (0.02 s physics ticks), grey ticks below = ideal 1 / (2 x bob rate)")
a.set_title("Step timing is the head-bob phase: two steps per bob cycle, no stride counter", loc="left", fontsize=13); a.grid(axis="y", visible=False)

# B: gain
vals = [("evening\nPlayOneShot 0.9", 0.9, C["amber"]), ("night\nPlayOneShot 0.272", 0.272, C["bed"])]
for i, (l, v, col) in enumerate(vals):
    db = 20 * np.log10(v)
    b.bar(i, db, color=col, width=0.55); b.text(i, db - 0.4, f"{db:.1f} dB", ha="center", va="top", fontsize=12, fontweight="bold", color=C["ink"])
b.annotate("", xy=(1.42, 20 * np.log10(0.272)), xytext=(1.42, 20 * np.log10(0.9)), arrowprops=dict(arrowstyle="<->", color=C["shot"], lw=2))
b.text(1.47, -6.2, "10.4 dB\nquieter\nat night", color=C["shot"], fontsize=12, fontweight="bold", va="center")
b.set_xticks([0, 1]); b.set_xticklabels([v[0] for v in vals]); b.set_ylim(-14, 1); b.set_xlim(-0.6, 2.2)
b.set_ylabel("gain (dB)"); b.set_title("Step gain: no pitch or volume randomisation", loc="left", fontsize=13); b.grid(axis="x", visible=False)

# C: wood clips as built (clip_as_built.csv, lufs_level basis)
A = rows("clip_as_built.csv")
wood = [r for r in A if r["clip"].startswith("WOOD FLOOR")]
names = sorted({r["clip"] for r in wood})
ev = {r["clip"]: fnum(r["as_built_db"]) for r in wood if r["scene"] == "Scene 1"}
nt = {r["clip"]: fnum(r["as_built_db"]) for r in wood if r["scene"] == "Scene 1 Dark"}
x = np.arange(len(names))
for xi, n in enumerate(names):
    c.plot([xi, xi], [ev[n], nt[n]], color="#a0aec0", lw=2, zorder=1)
    c.text(xi + 0.12, ev[n], f"{ev[n]:.1f}", va="center", fontsize=10, color=C["amber"])
    c.text(xi + 0.12, nt[n], f"{nt[n]:.1f}", va="center", fontsize=10, color=C["bed"])
c.scatter(x, [ev[n] for n in names], s=110, color=C["amber"], zorder=3, label="evening (0.9)")
c.scatter(x, [nt[n] for n in names], s=110, color=C["bed"], marker="s", zorder=3, label="night (0.272)")
c.set_ylim(-58, -29); c.set_xlim(-0.5, len(names) - 0.4)
c.set_xticks(x); c.set_xticklabels([n.replace("WOOD FLOOR ", "") for n in names]); c.set_ylabel("as-built LUFS (clip level x gain)")
sp = max(ev.values()) - min(ev.values())
c.set_title(f"The 5 wood clips: {sp:.1f} LU spread (F§11: 10.4 LU on momentary max)", loc="left", fontsize=13)
c.legend(loc="upper right", fontsize=10.5, frameon=False); c.grid(axis="x", visible=False)
c.text(0.02, 0.04, "uniform random choice with repeats:\n2 of 5 steps are much louder than the other 3", transform=c.transAxes, fontsize=10, color=C["shot"], va="bottom")
title(fig, 7, "Footstep timing, step gain and wood-clip levels (Episode 1)",
      "Intervals from step_timing.py on the FirstPersonAIO code (CONFIRMED); clip levels from clip_as_built.csv (file arithmetic, LUFS k-ungated for clips < 1.2 s).")
foot(fig, "Sources: evidence/code/findings_code.md K§2; scripts_analysis.md section 2; evidence/files/clip_as_built.csv; findings_assets.md F§11. Drawn by fig_07_footstep_timing.py.")
save(fig, "fig_07_footstep_timing.png")
