#!/usr/bin/env python3
"""Build clip_contexts.csv: one row per (clip, playing context) with the volume chain, from sources.csv
(serialized AudioSource volume), clip_refs.csv and the script analysis (evidence/code/scripts_analysis.md,
sections 3-9: PlayOneShot scales, Start() overrides). Input of measure_clips.py (--contexts).

    python build_clip_contexts.py --sources S.csv --clips clips.csv --out clip_contexts.csv

volume_basis: serialized = AudioSource volume in the scene; script_override = value set by code
(soundManager/audioControl, alarmSoundFadeIn); default_source = Unity default AudioSource (LeanPlaySound);
assumed = source not mapped, 1.0 assumed. Only code facts here, no distance attenuation (3D sources are
quieter at the listener, see spatial_blend/min_distance in sources.csv)."""
import argparse
import csv

P1, PD = "Scene 1", "Scene 1 Dark"
# (clip(s), scene, path_id or '', scale, volume_override or '', loop override or '', basis, note)
SA = "scripts_analysis.md"
MANUAL = []
NEVER_PLAYED = {"creepy hello placeholder", "HELLO DADA", "hello grandpa jumpscare"}  # scripts_analysis s5.1


def add(clips, scene, pid, scale=1.0, vol="", loop="", basis="serialized", note="", ctx=""):
    for c in (clips if isinstance(clips, (list, tuple)) else [clips]):
        MANUAL.append(dict(clip=c, scene=scene, path_id=str(pid), scale=scale, vol=vol, loop=loop,
                           basis=basis, note=note, ctx=ctx))


FOOT = ["WOOD FLOOR FOOT 1", "WOOD FLOOR FOOT 3", "WOOD FLOOR FOOT 4", "WOOD FLOOR FOOT 6", "WOOD FLOOR FOOT 7",
        "Grass_01", "Grass_02", "Grass_03", "Grass_04", "Concrete-01", "Concrete-02", "Concrete-03",
        "Concrete-04", "Concrete-05", "Carpet-01", "Carpet-02", "Carpet-03", "Carpet-04", "Carpet-05"]
add(FOOT, P1, 9055, 0.9, ctx="footstep PlayOneShot Volume/10 (FirstPersonAIO)", note=f"{SA} s3: 0.9 evening; surface set chosen by floor PhysicMaterial")
add(FOOT, PD, 9783, 0.272, ctx="footstep PlayOneShot Volume/10 (FirstPersonAIO)", note=f"{SA} s3: 0.272 night")
for sc, a, b, c in ((P1, 9036, 9038, 9039), (PD, 9761, 9763, 9764)):
    add(["door_open_004", "door_close_003"], sc, a, ctx="door one-shot, downstairs door source")
    add(["door_open_004", "door_close_003"], sc, b, vol=0.05, basis="script_override",
        ctx="door one-shot, upstairs door (globalDoorVolume)", note="soundManager.Start forces 0.05")
    add(["door_open_004", "door_close_003"], sc, c, vol=0.05, basis="script_override",
        ctx="door one-shot, upstairs door (1) (globalDoorVolume)", note="soundManager.Start forces 0.05")
add(["door_open_004", "door_close_003"], PD, 9774, ctx="exit door one-shot (DoorHelloGrandpa)")
add(["refrigerator open", "Refrigerator Close"], P1, 9025, ctx="fridge door one-shot")
add(["refrigerator open", "Refrigerator Close"], PD, 9753, ctx="fridge door one-shot")
add(["Blind up", "Blind down"], P1, 9027, 0.5, ctx="blind one-shot (blindVolume 0.5)")
add(["Blind up", "Blind down"], PD, 9754, 0.5, ctx="blind one-shot (blindVolume 0.5)")
for sc in (P1, PD):
    add("alarm off", sc, "", 0.5, vol=1.0, basis="assumed", ctx="alarm-off one-shot (sleepCamRaycast)",
        note="scale 0.5 from code; source volume not mapped, 1.0 assumed")
add(["tv on", "tv off"], P1, 9035, ctx="TV body source one-shot")
for sc, a, b in ((P1, 9045, 9047), (PD, 9772, 9775)):
    add(["radio 1", "radio 2", "radio gloomy sunday rev"], sc, a, loop=True, ctx="radio loop (source set to loop by code)")
    add(["click 1", "click 2", "click 3"], sc, b, ctx="radio switch click (child source)")
add(["hmm", "hah"], P1, 9046, 0.2, ctx="book click one-shot (scale 0.2)")
add(["hmm", "hah"], PD, 9773, 0.2, ctx="book click one-shot (scale 0.2)")
add("burp", P1, 9054, 0.2, ctx="burp one-shot (scale 0.2)")
add("plastic drop", P1, 9022, ctx="plate throw one-shot")
add("plastic drop", PD, 9787, ctx="plate throw one-shot")
add("oven", P1, 9018, ctx="oven loop clip via Play() on stove source")
add(["oven start", "oven ding", "oven take"], P1, 9053, ctx="oven child source (Stove/ding)")
add("foodHereSound", P1, 9023, ctx="sink Play()")
add(["bottle drop 1", "bottle drop 2", "bottle drop 3", "drinking water 1", "drinking water 2"], P1, 9041, ctx="bottle one-shot")
add(["bottle drop 1", "bottle drop 2", "bottle drop 3", "drinking water 1", "drinking water 2"], PD, 9788, ctx="bottle one-shot")
for sc in (P1, PD):
    add(["Thud", "Click"], sc, "", 1.0, vol=1.0, basis="default_source",
        ctx="phone UI LeanPlaySound (new default 2D source, Data.Volume 1.0)")
add([f"hesitation{i}" for i in range(1, 8)], P1, 9055, 0.3, ctx="hesitation one-shot (UNREACHABLE in v1.1.2)", note="thisIsAnExitDoor = 0 on all doors")
add([f"hesitation{i}" for i in range(1, 8)], PD, 9783, 0.3, ctx="hesitation one-shot (UNREACHABLE in v1.1.2)", note="thisIsAnExitDoor = 0 on all doors")
add("little scared when see hello grandpa", PD, 9783, 0.7, ctx="mic-stare one-shot on player source")
add("jumpScare1", PD, 9768, ctx="exit-door jumpscare (2D)")
add("jumpScare1", PD, 9784, ctx="chase-start sting (3D at the figure)")
add("glitchBeforeQuit", PD, 9781, ctx="death glitch on EERIE source")
# ambience beds: script-set levels
add("y2mate.com - INSOMNIA - Dark Hallway (Horror AmbienceScary SoundscapeDroneWhite Noise)_bGQinoTqBkI", P1, 9050,
    vol=0.05, loop=True, basis="script_override", ctx="bed, quiet (door closed, audioControl initaialVolume)")
add("y2mate.com - INSOMNIA - Dark Hallway (Horror AmbienceScary SoundscapeDroneWhite Noise)_bGQinoTqBkI", P1, 9050,
    vol=0.2, loop=True, basis="script_override", ctx="bed, loud (door open, audioControl maxVolume)")
add("darkScene horror ambience", PD, 9778, vol=0.02, loop=True, basis="script_override",
    ctx="bed, quiet (door closed, audioControl initaialVolume)")
add("darkScene horror ambience", PD, 9778, vol=0.1, loop=True, basis="script_override",
    ctx="bed, loud (door open, audioControl maxVolume)")
add("SW011_Alarms_Siren_High-Pitch_Constant-Tone_High-Rate_8", P1, 9029, vol=0.75, loop=True, basis="script_override",
    ctx="alarm clock after alarmSoundFadeIn (ramp 0 to >=0.75 over >=15 s)")
add("SW011_Alarms_Siren_High-Pitch_Constant-Tone_High-Rate_8", PD, 9756, vol=0.0, loop=True, basis="script_override",
    ctx="alarm clock, silent at night (fade-in disabled)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sources", required=True)
    ap.add_argument("--clips", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    src = list(csv.DictReader(open(a.sources, newline="", encoding="utf-8")))
    by_pid = {(r["scene"], r["path_id"]): r for r in src}
    clips = [r["name"] for r in csv.DictReader(open(a.clips, newline="", encoding="utf-8"))]
    done_manual_srcs = {(m["scene"], m["path_id"], m["clip"]) for m in MANUAL}
    rows = []
    # 1. sources with a clip assigned in the scene (skip those overridden by the manual table)
    overridden = {(m["scene"], m["path_id"], m["clip"]) for m in MANUAL if m["basis"] == "script_override"}
    for r in src:
        if not r["clip_name"] or (r["scene"], r["path_id"], r["clip_name"]) in overridden:
            continue
        rows.append(dict(clip=r["clip_name"], scene=r["scene"], context="AudioSource " + r["object_path"],
                         path_id=r["path_id"], source_object=r["object_path"], source_volume=float(r["volume"]),
                         scale=1.0, volume_override="", loop=r["loop"], volume_basis="serialized",
                         spatial_blend=r["spatial_blend"],
                         note="never played (playOnAwake off, no Play() caller): looped flag moot"
                         if r["clip_name"] in NEVER_PLAYED else ""))
    # 2. manual (script) contexts
    for m in MANUAL:
        r = by_pid.get((m["scene"], m["path_id"]))
        sv = float(r["volume"]) if r else ""
        ov = m["vol"]
        eff = float(ov) if ov != "" else sv
        rows.append(dict(clip=m["clip"], scene=m["scene"], context=m["ctx"], path_id=m["path_id"],
                         source_object=r["object_path"] if r else "", source_volume=eff, scale=m["scale"],
                         volume_override=ov, loop=m["loop"] if m["loop"] != "" else "False",  # PlayOneShot/Play() of a one-off ignores the source loop flag
                         volume_basis=m["basis"], spatial_blend=r["spatial_blend"] if r else "0.0",
                         note=m["note"]))
    have = {r["clip"] for r in rows}
    for c in clips:
        if c not in have:
            rows.append(dict(clip=c, scene="", context="none found (unreferenced or loaded by name)", path_id="",
                             source_object="", source_volume="", scale="", volume_override="", loop="False",
                             volume_basis="none", spatial_blend="", note="no AudioSource/script reference"))
    cols = ["clip", "scene", "context", "path_id", "source_object", "source_volume", "scale", "volume_override",
            "loop", "volume_basis", "spatial_blend", "note"]
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, cols)
        w.writeheader()
        w.writerows({k: r.get(k, "") for k in cols} for r in rows)
    print(len(rows), "contexts ->", a.out)


if __name__ == "__main__":
    main()
