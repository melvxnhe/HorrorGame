"""Fig 02: the mix as built per scene state (F§11 table). Values transcribed from findings_assets.md F§11
(bed = short-term p50, events = momentary max, LUFS as built = clip level x source volume x scale x distance gain).
Clip-level cross-check numbers live in clip_as_built.csv (integrated/k_ungated basis, so not identical)."""
from _figcommon import *
from matplotlib.lines import Line2D

# (label, bed, [(kind, lo, hi, text)], ratio text)   kinds: bed, step, shot, other
S = [
 ("Menu",                         -28.9, [("shot", -27.3, -21.4, "hover / click")], ""),
 ("Evening start (Bed rig)",      -48.2, [("shot", -13.7, -13.7, "alarm 0.75 at 0.9 m")], "alarm +34.5 LU"),
 ("Evening, quiet room",          -48.2, [("step", -45.7, -35.3, "steps 0.9"), ("shot", -21.3, -21.3, "notif")], "steps +2.5..+12.9 | notif +26.8"),
 ("Evening, loud",                -36.1, [("step", -45.7, -35.3, "steps 0.9"), ("shot", -21.3, -21.3, "notif"), ("other", -46.6, -46.6, "fridge 2 m")], "steps -9.6..+0.8 | notif +14.8"),
 ("Evening, sofa",                -36.1, [("other", -29.8, -29.8, "TV 4.7 m"), ("other", -46.6, -46.6, "eating")], "TV +6.3"),
 ("Evening sting (eerie strings)",-36.1, [("shot", -32.5, -32.5, "sting")], "+3.6 (quiet bed +15.6)"),
 ("Night start (t < 82 s)",       -43.6, [("other", -58.6, -58.6, "darkScene")], "builder 15 LU over night bed"),
 ("Night, quiet (hide room)",     -58.6, [("step", -56.1, -45.7, "steps 0.272")], "steps +2.5..+12.9"),
 ("Night, loud",                  -44.6, [("step", -56.1, -45.7, "steps 0.272")], "steps -11.5..-1.1"),
 ("Night window (stare / crouch)",-44.6, [("shot", -26.0, -12.8, "little scared .. small jumpscare .. eerie")], "+21.6 / +31.8"),
 ("Night shatter (hide room)",    -58.6, [("shot", -31.3, -31.3, "glass 10.9 m")], "+27.3"),
 ("Doorbell",                     -44.6, [("shot", -26.6, -23.0, "7 m / 4.7 m")], "+18..+22 (quiet +32)"),
 ("Intruder steps / creak",       -44.6, [("shot", -49.2, -43.3, "creak / intruder")], "+1.3 / -4.6"),
 ("Exit-door scare (bed cut)",    -44.6, [("shot", -17.5, 0.7, "glitch 0.7 + jumpScare1 1.0 (sum)")], "+45 (loud) / +59 (quiet bed)"),
 ("Chase (beds cut)",             -44.6, [("shot", -4.1, 0.7, "3D jumpScare1, 3.6 m to 0 m")], "+40.5..+45.3"),
 ("Ending",                       None,  [("shot", -20.3, -10.9, "ending music 0.7")], "beds cut"),
]
col = dict(step=C["step"], shot=C["shot"], other=C["other"])
fig = plt.figure(figsize=(W, 9.8))
ax = fig.add_axes([0.20, 0.13, 0.56, 0.76])
n = len(S)
for i, (lab, bed, items, ratio) in enumerate(S):
    y = n - 1 - i
    if bed is not None:
        ax.plot([bed], [y], marker="D", color=C["bed"], ms=9, zorder=5)
    for kind, lo, hi, txt in items:
        if abs(hi - lo) < 0.01:
            ax.plot([lo], [y], marker="o", color=col[kind], ms=9, zorder=4)
        else:
            ax.plot([lo, hi], [y, y], color=col[kind], lw=9, alpha=0.75, solid_capstyle="round", zorder=3)
        ax.text((lo + hi) / 2, y + 0.2, txt, fontsize=9, va="bottom", ha="center", color=col[kind])
    if ratio:
        ax.text(1.02, y, ratio, transform=ax.get_yaxis_transform(), fontsize=10, va="center", color=C["ink"])
ax.set_yticks(range(n)); ax.set_yticklabels([s[0] for s in S][::-1], fontsize=11)
ax.set_xlim(-68, 14); ax.set_ylim(-0.7, n - 0.3)
ax.set_xlabel("LUFS as built (clip level x source volume x PlayOneShot scale x distance gain)")
ax.axvline(-23, color="#a0aec0", ls="--", lw=1); ax.text(-22.5, -0.6, "EBU -23", fontsize=9, color="#718096", ha="left", va="center")
ax.text(1.02, n - 0.25, "scare / event vs bed (LU)", transform=ax.get_yaxis_transform(), fontsize=10.5, fontweight="bold", va="bottom")
ax.grid(axis="y", visible=False)
leg = [Line2D([], [], marker="D", color=C["bed"], ls="", ms=9, label="bed (short-term p50)"),
       Line2D([], [], color=C["step"], lw=8, alpha=.75, label="footsteps (range over clips)"),
       Line2D([], [], marker="o", color=C["shot"], ls="", ms=9, label="one-shot / sting (momentary max)"),
       Line2D([], [], marker="o", color=C["other"], ls="", ms=9, label="other (fridge, TV, eating, menu bed)")]
ax.legend(handles=leg, loc="upper center", bbox_to_anchor=(0.5, -0.07), ncol=4, fontsize=10.5, frameon=False)
title(fig, 2, "The mix as built: levels per scene state and scare-to-bed ratios",
      "The game is quiet: evening bed -48/-36, night bed -59/-45 LUFS; the night stings are 20-45 LU above the bed; the exit-door sting peaks at +0.7 LUFS.")
foot(fig, "Source: evidence/files/findings_assets.md F§11 (file arithmetic, nobody listened), values from clip_as_built.csv + geometry. Ratios = event M max minus bed ST p50; LIKELY, T17 recordings to check. Drawn by fig_02_mix_as_built.py.")
save(fig, "fig_02_mix_as_built.png")
