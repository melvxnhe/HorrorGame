"""Fig 13: scare-to-bed ratio per episode (dot plot from recordings/scares.csv ratio_lu = peak momentary LUFS minus the short-term bed level).
Hollow = the peak is a lower bound (limited = yes: brick-wall limiter near -10 dBFS in R-E1-a/R-E2-a, 0 dBFS clipping in the Ep 6 clips)."""
from _figcommon import *
import numpy as np
def rec(name):
    with open(os.path.join(ROOT, "evidence", "recordings", name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))
sc = rec("scares.csv")
def cat(k):
    k = k.lower()
    if "jumpscare1" in k: return "jumpScare1 (same clip)", C["shot"], "*"
    if k.startswith("sting") or "eerie" in k: return "Ep 1 stings (eerie / small jumpscare)", C["amber"], "D"
    if "doorbell" in k or "glass" in k or "thunder" in k or "transient" in k: return "ambient or transient (doorbell, glass, thunder)", C["bed"], "o"
    return "other scare (figure, creature, face, sting)", C["purple"], "s"
fig = plt.figure(figsize=(W, 8.2))
ax = fig.add_axes([0.07, 0.15, 0.66, 0.70])
eps = [1, 2, 3, 4, 6]
rng = np.random.RandomState(3)
seen = {}
for r in sc:
    ep = int(r["episode"]); y = eps.index(ep)
    x = fnum(r["ratio_lu"]); lim = r["limited"] == "yes"
    lab, col, mk = cat(r["kind"])
    yy = y + rng.uniform(-0.22, 0.22)
    ms = 15 if mk == "*" else 9
    ax.plot(x, yy, marker=mk, ms=ms, mfc="white" if lim else col, mec=col, mew=1.8, ls="none", zorder=3)
    seen[lab] = (col, mk)
    if r["rec_id"] == "R-E1-b": ax.annotate("R-E1-b eerie sting\n(commentary suspected)", (x, yy), (x + 1.5, yy + 0.3), fontsize=9, arrowprops=dict(arrowstyle="-", color="#718096"))
for i, ep in enumerate(eps):
    xs = [fnum(r["ratio_lu"]) for r in sc if int(r["episode"]) == ep and r["limited"] != "yes"]
    if len(xs) >= 3: ax.plot([np.median(xs)] * 2, [i - 0.38, i + 0.38], color="#2d3748", lw=2.2, zorder=2)
ax.set_yticks(range(len(eps))); ax.set_yticklabels([f"Episode {e}" for e in eps]); ax.invert_yaxis()
ax.set_xlim(-5, 42); ax.set_xlabel("scare peak (momentary) above the bed (short-term) in LU")
ax.grid(axis="y", visible=False)
for lab, (col, mk) in seen.items(): ax.plot([], [], marker=mk, color=col, ls="none", ms=10, label=lab)
ax.plot([], [], marker="o", mfc="white", mec="#4a5568", mew=1.8, ls="none", ms=10, label="hollow = limited: lower bound")
ax.plot([], [], color="#2d3748", lw=2.2, label="median, 3+ non-limited events")
fig.legend(*ax.get_legend_handles_labels(), loc="lower left", bbox_to_anchor=(0.745, 0.12), fontsize=9.8, framealpha=0.95)
ax.set_title("each marker one event in scares.csv (26 events; Ep 5 has none, R-E1-b is a second take of Ep 1)", loc="left", fontsize=11.5)
tx = fig.add_axes([0.745, 0.30, 0.24, 0.55]); tx.axis("off")
n_lim = sum(r["limited"] == "yes" for r in sc)
x_all = [fnum(r["ratio_lu"]) for r in sc if r["limited"] != "yes" and r["episode"] in ("3", "4")]
tx.text(0, 1, "Reading", fontsize=12, fontweight="bold", va="top")
tx.text(0, 0.95, f"- {len(sc)} events, {n_lim} limited (hollow):\n  their ratio is a lower bound.\n- Ep 3 and Ep 4 (no limiter)\n  show the real spread: scares sit\n  {min(x_all):.0f} to {max(x_all):.0f} LU over the bed,\n  median {np.median(x_all):.0f} LU (n {len(x_all)}).\n- jumpScare1 is the same clip in\n  every episode, yet the ratio\n  differs (11 to 22 LU measured)\n  because the bed it lands on\n  differs, not the clip.\n- Ep 1 doorbells reach 23 to 29 LU\n  although limited.\n- Ratios are within-recording\n  differences, so they survive\n  the re-encoding; absolute\n  levels do not.", fontsize=10.5, va="top", color="#2d3748", linespacing=1.4)
title(fig, 13, "Scare-to-bed ratio per episode",
      "Peak momentary loudness of the event minus the short-term bed level before it, in LU. Hollow markers are lower bounds (limited peaks).")
foot(fig, "CAVEAT: R-E1-a and R-E2-a pass a brick-wall limiter near -10 dBFS and the Ep 6 clips clip at 0 dBFS, so those ratios are LOWER BOUNDS; all recording levels are relative (re-encoded uploads).\n"
          "Source: evidence/recordings/scares.csv (ratio_lu, limited). Drawn by fig_13_scare_to_bed.py.")
save(fig, "fig_13_scare_to_bed.png")
