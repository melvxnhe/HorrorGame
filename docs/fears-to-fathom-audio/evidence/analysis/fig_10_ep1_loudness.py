"""Fig 10: Episode 1 loudness over time in R-E1-a (momentary 0.4 s + short-term 3 s LUFS), scene bands from segments.csv,
events from scares.csv / events.csv / ep1_file_check.csv. Recording levels are relative (re-encoded upload, brick-wall limited near -10 dBFS)."""
from _figcommon import *
import numpy as np
from _loudcache import series
tm, m, ts, s = series("R-E1-a"); t = tm
RT = "../evidence/recordings"
def rec(name):
    with open(os.path.join(ROOT, "evidence", "recordings", name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))
seg = [r for r in rec("segments.csv") if r["rec_id"] == "R-E1-a"]
sc = [r for r in rec("scares.csv") if r["rec_id"] == "R-E1-a"]
ev = [r for r in rec("events.csv") if r["rec_id"] == "R-E1-a"]
fig = plt.figure(figsize=(W, 8.4))
ax = fig.add_axes([0.06, 0.20, 0.925, 0.58])
band = {"menu": "#e9d8fd", "evening": "#feebc8", "night": "#bee3f8"}
for r in seg:
    a, b = fnum(r["start_s"]), fnum(r["end_s"])
    ax.axvspan(a, b, color=band[r["scene"]], alpha=0.55, lw=0)
# scene labels (merge consecutive same scene+ending)
def lab(a, b, txt, y=0):
    ax.text((a + b) / 2, 1.012, txt, ha="center", va="bottom", fontsize=10.2, color="#2d3748", fontweight="bold", transform=ax.get_xaxis_transform())
lab(0, 18.9, "menu", -3.5); lab(18.9, 269.77, "evening (INSOMNIA bed)", -3.5); lab(269.77, 451, "night (darkScene + builder)", -3.5)
lab(451, 482, "ending", -3.5); lab(491, 549, "menu / night, 2nd run", -3.5)
ax.plot(t, m, color="#90cdf4", lw=0.8, label="momentary (400 ms)")
ax.plot(ts, s, color=C["bed"], lw=2.0, label="short-term (3 s)")
# events
for r in sc:
    x0 = fnum(r["t0_s"]); lim = r["limited"] == "yes"
    ax.axvline(x0, color=C["shot"], lw=1.0, ls="-" if lim else "--", alpha=0.8)
ax.axvspan(520.02 - 5.67, 520.02, color="#4a5568", alpha=0.25, lw=0)
ax.annotate("5.7 s quiet: beds stopped, only steps\nbefore jumpScare1 (exit door)", xy=(517.2, -52), xytext=(430, -62), fontsize=10, color="#2d3748",
            arrowprops=dict(arrowstyle="->", color="#4a5568"))
names = {333.81: "eerie", 337.80: "small\njumpscare", 374.92: "glass", 398.94: "doorbell", 416.94: "doorbell", 438.96: "doorbell", 509.48: "eerie 2", 520.02: "jumpScare1"}
for r in sc:
    x0 = fnum(r["t0_s"]); nm = names.get(round(x0, 2), "")
    dy = {333.81: 0, 337.80: 4.5, 509.48: 0, 520.02: 0}.get(round(x0, 2), 0)
    ax.text(x0 + (0.8 if round(x0, 2) != 509.48 else -0.8), -1.0, nm, rotation=90, fontsize=9.5, color=C["shot"], va="top", ha="left" if round(x0, 2) != 509.48 else "right")
# Bed level steps: gain tracking of the INSOMNIA clip in R-E1-a (3 s windows, crosscheck X-01/X-02): quiet -17.7 dB until ~115 s,
# loud -5.6 dB from ~116 s, back to -17.7 dB at ~233 s. The auto level-jump candidates at 69 s and 98 s (events.csv) are NOT bed steps.
for xx, txt, ha in ((115.5, "bed step +12 dB\n(0.05 -> 0.2) at ~115-116 s", "left"), (233.0, "bed step -12 dB\n(0.2 -> 0.05) at ~232-234 s", "right")):
    ax.axvline(xx, color=C["amber"], lw=1.6, ls=":")
    ax.text(xx + (1 if ha == "left" else -1), -66 if ha == "left" else -59.5, txt, ha=ha, fontsize=9.5, color=C["amber"], va="bottom")
ax.axvline(269.77, color=C["purple"], lw=1.8)
ax.text(271, -66, "night start\n(bed swap, steps -10.4 dB)", fontsize=9.5, color=C["purple"], va="bottom")
ax.set_xlim(0, 548.7); ax.set_ylim(-70, 0)
ax.set_xlabel("time in recording (s)"); ax.set_ylabel("loudness (LUFS, relative)")
ax.plot([], [], color=C["shot"], lw=1.2, label="scare, limited (peak is a lower bound)"); ax.plot([], [], color=C["shot"], lw=1.2, ls="--", label="scare, not limited")
ax.legend(loc="lower left", bbox_to_anchor=(0.0, 1.07), fontsize=10.2, ncol=4, framealpha=0.95, frameon=False)
title(fig, 10, "Episode 1 loudness over time: scenes, level steps and scares (R-E1-a, 549 s)",
      "Dark line = short-term (3 s), light = momentary (400 ms). Bands: scene from segments.csv. Red lines: scares from scares.csv (solid = peak limited, so a lower bound).")
foot(fig, "CAVEAT: R-E1-a passes a brick-wall limiter near -10 dBFS, so scare peaks are LOWER BOUNDS; the upload is re-encoded and all levels are RELATIVE, not game levels.\n"
          "Sources: recordings/segments.csv, scares.csv, events.csv, ep1_file_check.csv; bed steps at ~115-116 s / ~232-234 s from gain tracking of the bed clip (crosscheck X-01); loudness via audiometrics.py. Drawn by fig_10_ep1_loudness.py.")
fig.text(0.06, 0.12, "Reading: walking and room tone swing the short-term level between -50 and -18 LUFS; the quiet night stretches (355-440 s) fall to about -50 to -54 LUFS, and each scare or doorbell\n"
         "jumps 13-29 LU above that. Amber lines: the two evening bed level steps (+12 / -12 dB), verified against the files (Fig 16). Grey band before 520 s: 5.7 s with the beds stopped (only the player's steps).",
         fontsize=10.6, color="#2d3748", va="top")
save(fig, "fig_10_ep1_loudness.png")
