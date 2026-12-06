"""Fig 16: Episode 1 file arithmetic (F§11) against the recording. Panel A: level steps predicted from file volumes vs measured in the recordings
(ep1_file_check.csv, rows with file_prediction). Panel B: scare-to-bed ratio predicted from file volumes vs measured (findings_recordings.md R§1 table;
hollow = recording limited, measured value is a lower bound)."""
from _figcommon import *
import numpy as np
def rec(name):
    with open(os.path.join(ROOT, "evidence", "recordings", name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))
A = []
for r in rec("ep1_file_check.csv"):
    if r["file_prediction"]:
        A.append((f"{r['item']}  [{r['rec_id']}]", fnum(r["file_prediction"]), fnum(r["recording_value"]), fnum(r["n"])))
# panel B rows: findings_recordings.md R§1 (file arithmetic LU, recording LU, limited?)
B = [("crouch-look eerie 0.7 (night bed)", 26.7, 16.4, True), ("small jumpscare 0.353", 15.6, 13.3, True),
     ("exit-door jumpScare1 1.0 (night bed)", 36.5, 18.3, True), ("eerie over loud night bed (R-E1-b, clip domain)", 31.8, 28.6, False)]
fig = plt.figure(figsize=(W, 8.4))
axa = fig.add_axes([0.30, 0.52, 0.66, 0.30]); axb = fig.add_axes([0.30, 0.14, 0.66, 0.28])
def dumb(ax, rows, xlab, lim_flags=None):
    for i, row in enumerate(rows):
        pred, meas = row[1], row[2]
        lim = lim_flags[i] if lim_flags else False
        ax.plot([pred, meas], [i, i], color="#a0aec0", lw=2.5, zorder=1)
        ax.plot(pred, i, "o", ms=16, color=C["bed"], zorder=2)
        ax.plot(meas, i, "o", ms=8, mfc="white" if lim else C["shot"], mec=C["shot"], mew=2, zorder=3)
        d = meas - pred
        ax.text(max(pred, meas) + 0.8, i, f"{d:+.2f} dB" if not lim_flags else f"{d:+.1f} LU" + (" (lower bound)" if lim else ""), va="center", fontsize=10.5, color="#2d3748")
    ax.set_yticks(range(len(rows))); ax.set_yticklabels([r[0] for r in rows], fontsize=10.5); ax.invert_yaxis(); ax.set_xlabel(xlab); ax.grid(axis="y", visible=False)
dumb(axa, A, "level step (dB)")
axa.set_xlim(-14, 21)
axa.set_title("A  level steps: file prediction vs recording (differences of 0.02-0.10 dB: the arithmetic is confirmed)", loc="left", fontsize=11.5)
dumb(axb, B, "scare peak above the bed (LU)", [b[3] for b in B])
axb.set_xlim(0, 52)
axb.set_title("B  scare-to-bed ratio: file arithmetic vs recording (limited recordings can only be lower bounds)", loc="left", fontsize=11.5)
axa.plot([], [], "o", ms=13, color=C["bed"], label="predicted from file volumes / code"); axa.plot([], [], "o", ms=10, color=C["shot"], label="measured in the recording")
axb.plot([], [], "o", ms=10, mfc="white", mec=C["shot"], mew=2, label="measured, limited: lower bound")
axa.legend(loc="center right", fontsize=10, framealpha=0.95); axb.legend(loc="lower right", fontsize=10, framealpha=0.95)
title(fig, 16, "Episode 1 file arithmetic against the recording",
      "Predicted values come from the decoded game files (clip volume, mixer, scale) and the code; measured values from the gameplay recordings R-E1-a (no commentary) and R-E1-b.")
foot(fig, "CAVEAT: R-E1-a passes a brick-wall limiter near -10 dBFS, so its scare peaks are lower bounds (panel B hollow); all recording levels are relative (re-encoded uploads), only differences inside one recording are used.\n"
          "Sources: evidence/recordings/ep1_file_check.csv (panel A); findings_recordings.md R§1 table (panel B values copied: 26.7/16.4, 15.6/13.3, 36.5/18.3, 31.8/28.6). Drawn by fig_16_ep1_file_arithmetic.py.")
save(fig, "fig_16_ep1_file_arithmetic.png")
