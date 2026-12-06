"""Fig 15: footstep cadence (median interval per run) and level spread (SD of step level inside a run) per episode, from recordings/footsteps.csv.
Filled = clip-matched runs (NCC >= 0.6 against the Ep 1 step clips; only Ep 1 is confirmed by the files). Hollow = onset-auto runs, UNVERIFIED (any periodic transient passes)."""
from _figcommon import *
import numpy as np
def rec(name):
    with open(os.path.join(ROOT, "evidence", "recordings", name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))
rs = [r for r in rec("footsteps.csv") if "pooled" not in r["detection"]]
eps = [1, 2, 3, 4, 5, 6]
rng = np.random.RandomState(5)
fig = plt.figure(figsize=(W, 8.0))
axs = [fig.add_axes([0.06, 0.15, 0.42, 0.68]), fig.add_axes([0.56, 0.15, 0.42, 0.68])]
for ax, key, lab in ((axs[0], "interval_median_s", "median step interval in a run (s)"), (axs[1], "level_sd_db", "step level SD inside a run (dB)")):
    for r in rs:
        ep = int(r["episode"]); v = fnum(r[key])
        if np.isnan(v): continue
        matched = r["detection"].startswith("clip-matched")
        x = eps.index(ep) + rng.uniform(-0.2, 0.2)
        col = C["step"] if matched else C["other"]
        ax.plot(x, v, "o", ms=8 + 0.35 * fnum(r["n_steps"]), mfc=col if matched else "white", mec=col, mew=1.6, alpha=0.9)
    ax.set_xticks(range(len(eps)))
    labs = []
    for e in eps:
        n_m = sum(1 for r in rs if int(r["episode"]) == e and r["detection"].startswith("clip-matched")); n_a = sum(1 for r in rs if int(r["episode"]) == e) - n_m
        labs.append(f"Ep {e}\n{n_m} matched\n{n_a} auto")
    ax.set_xticklabels(labs, fontsize=10.5); ax.set_ylabel(lab); ax.grid(axis="x", visible=False)
axs[0].axhline(0.75, color=C["amber"], ls="--", lw=1.4); axs[0].text(5.45, 0.755, "walk 0.74 s (code)", color=C["amber"], fontsize=9.5, ha="right", va="bottom")
axs[0].axhline(0.62, color=C["shot"], ls="--", lw=1.4); axs[0].text(5.45, 0.615, "sprint 0.60-0.62 s", color=C["shot"], fontsize=9.5, ha="right", va="top")
axs[0].set_ylim(0.3, 1.45); axs[1].set_ylim(0, 11.5)
axs[0].set_title("cadence: one marker per run (size = number of steps)", loc="left", fontsize=12)
axs[1].set_title("level spread: SD of step level inside a run", loc="left", fontsize=12)
axs[1].text(0.99, 0.97, "Ep 1 code: no volume randomisation (gain SD 0.13-0.24 dB inside a state).\nThis SD is of raw step levels in the mix, so it includes the level\ndifferences between step clips and the bed underneath.", transform=axs[1].transAxes, fontsize=9.8, ha="right", va="top", color="#2d3748")
axs[0].plot([], [], "o", mfc=C["step"], mec=C["step"], label="clip-matched to Ep 1 step clips (NCC 0.6+; weak below 0.8)"); axs[0].plot([], [], "o", mfc="white", mec=C["other"], mew=1.6, label="onset-auto run: UNVERIFIED")
axs[0].legend(loc="upper left", fontsize=10, framealpha=0.95)
title(fig, 15, "Footstep cadence and level spread per episode",
      "Ep 1 confirmed (walk about 0.75 s, sprint about 0.62 s, matched against the step clips); Ep 2-6 rest on unverified onset detections, so cadence there is LIKELY, not confirmed.")
foot(fig, "CAVEAT: all recording levels are relative (re-encoded uploads); R-E1-a / R-E2-a are limited near -10 dBFS (steps are far below it). Auto runs accept any periodic transient (footsteps, car or machinery clicks).\n"
          "Source: evidence/recordings/footsteps.csv (runs with 3+ steps; pooled rows excluded). 'matched' = onset runs matched to an Ep 1 clip at NCC >= 0.6 (run level); for clip reuse at NCC >= 0.9 see R§5 and recordings/match_tables/. Drawn by fig_15_footstep_cadence.py.")
save(fig, "fig_15_footstep_cadence.png")
