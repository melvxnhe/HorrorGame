"""Fig 17: cross-episode reuse matrix: clip x episode, cell = NCC of the Ep 1 clip found in the recording (recordings/reuse.csv).
Confirmed when NCC clearly exceeds the null distribution of the same test (null_p99); Ep 1 jumpScare1 is the file-known reference. Cells without a test are grey."""
from _figcommon import *
import numpy as np
def rec(name):
    with open(os.path.join(ROOT, "evidence", "recordings", name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))
rows_ = rec("reuse.csv")
clips = ["jumpScare1", "button hover", "mm button click", "notif"]
eps = {"R-E1-a": 1, "R-E2-a": 2, "R-E3-a": 3, "R-E4-a": 4}
M = np.full((len(clips), 4), np.nan); info = {}
for r in rows_:
    i, j = clips.index(r["clip"]), eps[r["rec_id"]] - 1
    M[i, j] = fnum(r["ncc"]); info[(i, j)] = r
fig = plt.figure(figsize=(W, 7.4))
ax = fig.add_axes([0.14, 0.14, 0.52, 0.66])
from matplotlib.colors import LinearSegmentedColormap
cm = LinearSegmentedColormap.from_list("n", ["#fed7d7", "#fefcbf", "#2f855a"])
ax.imshow(np.ma.masked_invalid(M), cmap=cm, vmin=0.7, vmax=1.0, aspect="auto")
for i in range(len(clips)):
    for j in range(4):
        r = info.get((i, j))
        if r is None:
            ax.add_patch(plt.Rectangle((j - 0.5, i - 0.5), 1, 1, fc="#edf2f7", ec="white", lw=3))
            ax.text(j, i, "no test\n(Ep 1 clips come\nfrom the files)", ha="center", va="center", fontsize=9.5, color="#718096"); continue
        ok = r["verdict"] == "reuse confirmed"; ref = "reference" in r["what"]
        ax.add_patch(plt.Rectangle((j - 0.5, i - 0.5), 1, 1, fill=False, ec="white" if ok else C["shot"], lw=3 if ok else 4))
        ax.text(j, i - 0.12, f"{fnum(r['ncc']):.3f}", ha="center", va="center", fontsize=15, fontweight="bold", color=C["ink"])
        ax.text(j, i + 0.22, ("file-known reference" if ref else ("reuse confirmed" if ok else "NOT confirmed")) + f"\nt = {fnum(r['t_s']):.0f} s;  null p99 {fnum(r['null_p99']):.2f}", ha="center", va="center", fontsize=9, color="#2d3748")
ax.set_xticks(range(4)); ax.set_xticklabels([f"Ep {e}\n({r})" for r, e in eps.items()], fontsize=11); ax.xaxis.tick_top()
ax.set_yticks(range(len(clips))); ax.set_yticklabels(clips, fontsize=12); ax.grid(False)
for sp in ax.spines.values(): sp.set_visible(False)
tx = fig.add_axes([0.70, 0.14, 0.285, 0.66]); tx.axis("off")
tx.text(0, 1, "Reading", fontsize=12, fontweight="bold", va="top")
tx.text(0, 0.94, "- Cell = normalised cross-correlation (NCC) of\n  the Ep 1 clip with the recording at the best\n  lag; the null distribution (same test at\n  random positions) tops out at 0.06-0.65\n  (null p99 in each cell).\n- jumpScare1, button hover and menu click are\n  the same files in Ep 2, 3 and 4 (NCC 0.94 to\n  1.00): these clips are reused as they are.\n- The phone notification is confirmed in Ep 2\n  (0.972) and Ep 3 (0.978); in Ep 4 it reaches\n  only 0.807, below the other matches: NOT\n  confirmed (possibly a changed clip).\n- The matching jumpScare1 spectra differ in Ep 2-4\n  (spectral correlation 0.81-0.88 vs 0.998 in\n  Ep 1): the mix or effects on it possibly differ.", fontsize=10.2, va="top", color="#2d3748", linespacing=1.4)
title(fig, 17, "Cross-episode reuse of Episode 1 sound clips",
      "Which Ep 1 clips can be found again in the Ep 2-4 recordings. Colour = NCC (0.7 red to 1.0 green); red frame = not confirmed.")
foot(fig, "CAVEAT: recordings are re-encoded uploads and R-E1-a / R-E2-a pass a limiter near -10 dBFS (NCC is level-independent, so reuse detection is not affected; gains are). Ep 5 and Ep 6 were not tested.\n"
          "Source: evidence/recordings/reuse.csv (ncc, null_p99, verdict, t_s). Drawn by fig_17_reuse_matrix.py.")
save(fig, "fig_17_reuse_matrix.png")
