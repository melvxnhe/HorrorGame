"""Fig 11: loudness over time of one clean longplay per episode (R-E2-a, R-E3-a, R-E4-a), small multiples, scares from scares.csv.
Short-term (3 s) LUFS; scene strip from segments.csv. Levels are relative (re-encoded uploads); R-E2-a is limited near -10 dBFS."""
from _figcommon import *
import numpy as np
from _loudcache import series
def rec(name):
    with open(os.path.join(ROOT, "evidence", "recordings", name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))
seg_all, sc_all = rec("segments.csv"), rec("scares.csv")
recs = [("R-E2-a", "Episode 2 (R-E2-a, 2079 s): car, gas station, forest, motel", True),
        ("R-E3-a", "Episode 3 (R-E3-a, 2546 s): house, computer, store, cameras", False),
        ("R-E4-a", "Episode 4 (R-E4-a, 3763 s): drive, diner, tower, forest", False)]
SCN = {"intro": "#cbd5e0", "drive": "#90cdf4", "gas": "#fbd38d", "forest": "#9ae6b4", "motel": "#fbb6ce", "transition": "#e2e8f0", "house": "#b794f4",
       "phone": "#faf089", "computer": "#81e6d9", "street": "#a0aec0", "store": "#fbd38d", "cameras": "#68d391", "diner": "#fbd38d",
       "ranger": "#feb2b2", "tower": "#d6bcfa", "gameplay": "#cbd5e0"}
fig = plt.figure(figsize=(W, 12.2))
H = 0.215; gap = 0.06
for i, (rid, ttl, lim) in enumerate(recs):
    y0 = 0.835 - i * (H + gap) - H + 0.02
    ax = fig.add_axes([0.06, y0, 0.925, H - 0.035])
    tm, m, ts, s = series(rid)
    k = 10
    ax.plot(ts[::k], s[::k], color=C["bed"], lw=1.0)
    dur = ts[-1]
    # scene strip
    strip = fig.add_axes([0.06, y0 + H - 0.033, 0.925, 0.012]); strip.axis("off"); strip.set_xlim(0, dur)
    for r in seg_all:
        if r["rec_id"] != rid: continue
        a, b = fnum(r["start_s"]), fnum(r["end_s"])
        sc = r["scene"].split()[0]
        strip.axvspan(a, b, color=SCN.get(sc, "#e2e8f0"), lw=0)
    for r in sc_all:
        if r["rec_id"] != rid: continue
        x0 = fnum(r["t0_s"]); lim_ev = r["limited"] == "yes"
        ax.axvline(x0, color=C["shot"], lw=1.0, alpha=0.8)
        nm = "jumpScare1" if "jumpScare1" in r["kind"] else ""
        if nm: ax.text(x0 + dur * 0.004, -3, nm, rotation=90, fontsize=9.5, color=C["shot"], va="top", fontweight="bold")
    ax.set_xlim(0, dur); ax.set_ylim(-75, 0)
    ax.set_title(ttl, loc="left", fontsize=12.5, pad=16)
    ax.set_ylabel("short-term LUFS")
    if i == 2: ax.set_xlabel("time in recording (s)", labelpad=2)
    ax.text(0.995, 0.04, "levels relative; limiter near -10 dBFS: scare peaks are lower bounds" if lim else "levels relative", transform=ax.transAxes, ha="right", fontsize=9.5, color="#718096")
# legend of scene colours
import matplotlib.patches as mp
used = ["drive", "gas", "forest", "motel", "house", "computer", "street", "store", "cameras", "diner", "tower", "intro"]
labels = {"drive": "car / drive", "gas": "gas station", "forest": "forest", "motel": "motel", "house": "house", "computer": "computer UI", "street": "street", "store": "store", "cameras": "cameras", "diner": "diner", "tower": "tower", "intro": "title / text cards"}
fig.legend([mp.Patch(color=SCN[u]) for u in used], [labels[u] for u in used], loc="upper left", bbox_to_anchor=(0.06, 0.935), ncol=6, fontsize=10, frameon=False, title="scene strip above each panel", title_fontsize=10, alignment="left")
title(fig, 11, "Loudness over time of one clean longplay per episode, scares marked",
      "Short-term (3 s) LUFS; red lines = scares from scares.csv (jumpScare1 named). Gaps to -75 are digital silence or black cuts. Ep 4 also marks two transients (throw, gunshot) at 613 s and 849 s.")
foot(fig, "CAVEAT: all levels are relative (re-encoded uploads, loudness-normalised); R-E2-a passes a brick-wall limiter near -10 dBFS, so its scare peaks are lower bounds."
          "\nSources: recordings/segments.csv, scares.csv; loudness via audiometrics.py. Drawn by fig_11_longplay_loudness.py.")
save(fig, "fig_11_longplay_loudness.png")
