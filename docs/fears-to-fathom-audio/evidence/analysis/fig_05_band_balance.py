"""Fig 05: band-energy balance (plan bands) of beds, stings, footsteps, voice. Data: clip_measurements.csv band_db_* (dB of total power).
Group value = linear mean of the per-clip power shares, shown in dB re total."""
from _figcommon import *
import numpy as np
M = {r["name"]: r for r in rows("clip_measurements.csv")}
def pick(pred): return [r for n, r in M.items() if pred(n)]
G = {
 "beds (INSOMNIA, darkScene, menu Drone, horror builder)": pick(lambda n: n.startswith(("y2mate", "darkScene", "Drone", "horror builder"))),
 "stings (jumpScare1, eerie, small jumpscare, glass shatter, glitchBeforeQuit)": pick(lambda n: n in ("jumpScare1", "eerie", "small jumpscare", "glass shatter", "glitchBeforeQuit")),
 "footsteps in use (wood 5 + carpet 5)": pick(lambda n: n.startswith(("WOOD FLOOR", "Carpet"))),
 "player voice (hmm, hah, burp, hesitation 1-7, little scared)": pick(lambda n: n in ("hmm", "hah", "burp", "little scared when see hello grandpa") or n.startswith("hesitation")),
}
B = ["sub", "bass", "low_mid", "mid", "upper_mid", "presence", "air"]
LAB = ["sub\n20-60", "bass\n60-250", "low-mid\n250-500", "mid\n0.5-2k", "upper-mid\n2-4k", "presence\n4-8k", "air\n8-16k"]
cols = [C["bed"], C["shot"], C["step"], C["amber"]]
fig = plt.figure(figsize=(W, 7.8))
ax = fig.add_axes([0.06, 0.30, 0.92, 0.58])
wd = 0.2
res = {}
for gi, (g, rs) in enumerate(G.items()):
    sh = np.array([[10 ** (fnum(r[f"band_db_{b}"]) / 10) for b in B] for r in rs])
    sh = np.nan_to_num(sh)
    m = sh.mean(axis=0); res[g] = 10 * np.log10(m + 1e-12)
    x = np.arange(len(B)) + (gi - 1.5) * wd
    ax.bar(x, np.maximum(res[g], -60) + 60, width=wd * 0.92, bottom=-60, color=cols[gi], label=f"{g}  (n={len(rs)})")
    # whisker: min..max over clips
    lo = 10 * np.log10(sh.min(axis=0) + 1e-12); hi = 10 * np.log10(sh.max(axis=0) + 1e-12)
    ax.vlines(x, np.maximum(lo, -60), np.maximum(hi, -60), color="#2d3748", lw=1.1)
ax.set_xticks(range(len(B))); ax.set_xticklabels([l + " Hz" if i == 0 else l for i, l in enumerate(LAB)], fontsize=11)
ax.set_ylim(-60, 2); ax.set_ylabel("dB re total energy of the clip")
ax.legend(loc="upper left", fontsize=10.5, ncol=1, bbox_to_anchor=(0.0, -0.13), frameon=False)
ax.grid(axis="x", visible=False)
bed = list(res.values())
for gi, g in enumerate(G):
    lt250 = 10 * np.log10(10 ** (res[g][0] / 10) + 10 ** (res[g][1] / 10))
    fig.text(0.62, 0.20 - gi * 0.045, f"{['4 beds and drones (2 gameplay beds: 86-88 %)','stings','footsteps','voice'][gi]}: {100 * 10 ** (lt250 / 10):.0f} % of energy below 250 Hz", fontsize=11, color=cols[gi], fontweight="bold")
title(fig, 5, "Band-energy balance: beds vs stings vs footsteps vs voice",
      "Bars: mean share of clip energy per band (power mean over clips); whiskers: lowest and highest clip. Beds and steps share the same low band; stings sit higher.")
foot(fig, "Source: evidence/files/clip_measurements.csv band_db_* (audiometrics 1.0.0, plan section 4 bands). Beds = INSOMNIA 86.4 %, darkScene 87.8 %, menu Drone 94.2 %, horror builder 60.2 % (mean 82 %); F§12 quotes the two gameplay beds (86-88 %). Drawn by fig_05_band_balance.py.")
save(fig, "fig_05_band_balance.png")
