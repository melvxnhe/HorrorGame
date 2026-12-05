"""Fig 01: signal flow of the Episode 1 audio (F§9, K§8). Counts from sources.csv, listeners.csv, audio_settings.md."""
from _figcommon import *
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

fig = plt.figure(figsize=(W, 5.6))
ax = fig.add_axes([0, 0.07, 1, 0.78]); ax.set_xlim(0, 160); ax.set_ylim(0, 62); ax.axis("off")

def box(x, y, w, h, head, body, col, fc="#f7fafc"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4,rounding_size=1.2", fc=fc, ec=col, lw=2.2))
    ax.text(x + 1.2, y + h - 1.6, head, fontsize=13, fontweight="bold", va="top", color=C["ink"])
    ax.text(x + 1.2, y + h - 5.4, body, fontsize=10.6, va="top", color="#2d3748", linespacing=1.45)

def arrow(x0, y0, x1, y1, label=None, col="#4a5568"):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>", mutation_scale=22, lw=2.2, color=col))
    if label:
        ax.text((x0 + x1) / 2, (y0 + y1) / 2 + 1.8, label, fontsize=10, ha="center", color=col)

Y, H = 14, 40
box(1, Y, 23, H, "AudioClip x91",
    "Vorbis / PCM, decoded\nto PCM at scene load\n\nlevels span 46 LU\n(-48.6 to -2.7 LUFS)\nno normalisation\n\nplayed in 3 scenes:\nmenu, Scene 1,\nScene 1 Dark", C["bed"])
box(27, Y, 52, H, "AudioSource x85",
    "pitch 1.0 (never set)  Doppler 1  priority 128\n"
    "volume 0.0-1.0 (58 at 1.0) x PlayOneShot 0.2-1.0\n"
    "reverbZoneMix 1.0, bypass off, output group none\n\n"
    "2D, spatialBlend 0: 24 sources\n"
    "  stereo as stereo: beds, stings, steps, UI\n"
    "3D, spatialBlend 1: 57 sources\n"
    "  log rolloff 84 / linear 1, min 0.84-11.97 m,\n"
    "  max 500 m, spread 0, no occlusion, no HRTF\n"
    "partial blend 0.29-0.96: 4 (TV, horror builder)", C["purple"])
box(82, Y, 26, H, "FMOD master",
    "inside Unity\nAudioManager volume 1.0\n32 real / 512 virtual\nvoices, DSP buffer 1024\n\nno limiter, no pause,\nno ducking: sums can\nexceed full scale\n(+1.54 dBFS at the\nexit-door scare)", C["other"])
box(111, Y, 26, H, "Listener x10 (1 active)",
    "an AudioListener on each\nviewpoint rig camera;\nonly the active rig's is\nlive. Rigs switch under\nthe black hold of the\nfade (1 s / 0.5 s / 1 s).\nListener.volume 1.0,\nnever set", C["amber"])
box(140, Y, 19, H, "Stereo out",
    "device sample\nrate (AudioManager\nrate 0)\n\nonly the OS volume\nchanges level: no\nsettings menu, no\nPlayerPrefs key", C["step"])
for x0, x1 in ((24, 27), (79, 82), (108, 111), (137, 140)):
    arrow(x0 + 0.1, Y + H / 2, x1 - 0.1, Y + H / 2)

# absent-things strip
ax.add_patch(FancyBboxPatch((1, 1.5), 158, 8, boxstyle="round,pad=0.3,rounding_size=1", fc="#fff5f5", ec=C["shot"], lw=1.8))
ax.text(80, 5.5, "NOT PRESENT:  0 AudioMixer   0 reverb zones   0 AudioReverbFilter   0 low/high-pass, echo, chorus, distortion   0 ducking   0 spatializer",
        ha="center", va="center", fontsize=11.5, color=C["shot"], fontweight="bold")
ax.text(1, 58, "Only three run-time volume changes: audioControl bed 0.05 <-> 0.2 (evening) / 0.02 <-> 0.1 (night); "
        "two upstairs doors forced to 0.05; alarm fade 0 -> 0.75 over >= 15 s.", fontsize=10.8, color="#2d3748")
title(fig, 1, "Episode 1 audio signal flow: clip, AudioSource, one listener, output",
      "Unity 2018.4.14f1, itch build v1.1.2. All tone and space shaping is baked into the clips; nothing happens between source and device.")
foot(fig, "Sources: evidence/files/findings_assets.md F§9; sources.csv; listeners.csv; audio_settings.md; evidence/code/findings_code.md K§8. Drawn by fig_01_signal_flow.py.")
save(fig, "fig_01_signal_flow.png")
