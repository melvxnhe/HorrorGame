# Review A (evidence and accuracy) of `docs/fears-to-fathom-audio/README.md`, Draft v1

Reviewer A, fresh eyes, 2026-12-06. Scope: every [C] and [C rec] claim against its evidence file, labels, numbers, pointers, figures, rule 5.

**How I checked.** I read all nine evidence summaries (F, K, KS, M, R, RX, P, S, X) and the CSVs they cite. I went back to the primary source where that was cheap:
- **Decompiled code.** `micInput.cs`, `micProcess.cs`, `openBlinds.cs`, `jumpscareCube.cs`, `horrorEventsHandler.cs`, `carSpawner.cs`, `FirstPersonAIO.cs` (footstep branch).
- **Serialized fields.** `t12_fields.json`: footstep Volume 9.0 / 2.72, `audioControl` 0.05/0.2 and 0.02/0.1, car spawner 10-60 s and 4-15 m/s, `jumpscareWaitTime` 3.0.
- **CSVs, recomputed.** `sources.csv`, `clip_measurements.csv`, `clip_as_built.csv`, `clip_refs.csv`, `scares.csv`, `ep1_file_check.csv`, `measurements.csv`, `reuse.csv`, `episode_ui_reuse.csv`, `recordings_log.csv` and the match tables.
- **Clips re-measured with `audiometrics.py` 1.0.0.** Bed short-term p50, sting momentary max, wood K-levels, the jumpScare1 + glitch sum peak, and bed band energies and centroids.
- **Recording re-measured.** A 50 ms RMS trace of R-E1-a around the exit-door scare.
- **Self-tests.** I ran the 33 tests of `test_audiometrics.py`; all pass.
- **Rule 5.** I grepped the repo for game audio, code and subtitle strings.

**Severity.** Critical: the box or summary states something false that Phase B would build on. Major: a wrong [C] / [C rec] claim, or a label two steps too strong, in a priority section. Minor: a number, wording, pointer or label slip that does not change a conclusion.

**Result: 0 critical, 8 major, 25 minor.**

---

## Issues

### A-01 · major · A§8.2 table, row "`eerie strings` | +31.8 LU (over the quiet night bed) | 26.7 LU"; also A§8.1 row 1

**What is wrong.** This row describes the wrong clip and the wrong bed state.
- The +31.8 LU (design state) and the 26.7 LU (as played) belong to the crouch-look **`eerie`** clip: source `sounds/EERIE`, 0.7, 3.5 s, rise 57 ms, night window.
- They do not belong to **`eerie strings`**: the evening "Stare Grandpa" sting, 15 s, rise 0.6 s.
- The +31.8 is over the **loud** night bed (0.1, a LIKELY state), not the quiet one. Over the quiet night bed the value would be +45.8.
- The design-state ratio of `eerie strings` is +3.6 LU over the loud evening bed (+15.6 over the quiet one).
- A§8.1 row 1 repeats the mix-up: it gives the window events "`eerie strings` … or a low hit". The window events are actually `eerie` (crouch-look) and `small jumpscare` (mic stare); `eerie strings` is the evening stare only.

**Evidence.**
- F§11, row "Night window": `eerie` 0.7 → −12.8, ratio +31.8 over the bed LIKELY at 0.1.
- F§11, row "Evening sting (`eerie strings`)": +3.6 / +15.6.
- `scares.csv`, rows R-E1-a@333.81 and @509.48: `matched_clip = eerie`, `file_ratio_lu` 26.73 / 16.84.
- `sources.csv` 9781 (`EERIE`, `eerie`, 0.7) and 9024 (`Stare Grandpa`, `eerie strings`, 1.0).
- KS§5.1 inventory.
- Re-measured as built: `eerie` M max −12.8, `eerie strings` −32.5, darkScene ST p50 at 0.1 −44.6. So −12.8 − (−44.6) = 31.8.

**Fix.**
- Rename the A§8.2 row to "crouch-look `eerie` (night window)", with "+31.8 LU over the loud night bed (bed state [L])" in the design-state column.
- Add a row "`eerie strings` (evening stare) | +3.6 LU over the loud evening bed (+15.6 over the quiet one) | not in R-E1-a | [C] | F§11".
- In A§8.1 row 1, split the rows. "Evening stare: `eerie strings` (15 s, rise 0.6 s), restarted every frame for up to 3 s." "Night window: crouch-look `eerie` (3.5 s, rise 57 ms) and mic-stare `small jumpscare` (rise 24 ms, 87.5 % below 250 Hz)."

### A-02 · major · Box line 2 "15-30 LU over the bed as played"; A§1 #4 "Stings are 15-30 LU above the bed as played … [C] / [C rec]"

**What is wrong.**
- **The label.** The source labels this sentence **[L]**: R§3, "[L] Scare-to-bed 15-30 LU where not limited". The box carries no label, and A§1 #4 upgrades the sentence to [C rec].
- **The range.** The unlimited measurements span 11.5-30.0 LU (Ep 3: 20.7-30.0; Ep 4: 11.5-25.3). Fig 13's own reading says "11 to 30 LU … median 21". The Ep 1 values (15.6-36.5) are file arithmetic, not "as played" measurements (A-08).

**Evidence.** `scares.csv` `ratio_lu`, Ep 3 non-screen events 20.66 / 22.31 / 28.16 / 30.03 and Ep 4 scares 11.47 / 15.38 / 16.25 / 21.14 / 25.30. R§3 bullet 2. Fig 13 "Reading".

**Fix.**
- Box: "… about 11-30 LU over the bed where the recording is not limited (Ep 3-4, medians 16-25 LU) …"
- A§1 #4: "Stings sit 11-30 LU above the bed in the unlimited Ep 3-4 recordings (medians 25.2 / 16.3 LU) [C rec]. The '15-30 LU' summary is [L]. Ep 1 file arithmetic: design state up to +45 LU over the cut bed [C]."

### A-03 · major · A§7.1 row "Interval in recordings | … the same two clusters in Ep 2-4 | [C rec]"; A§7.3 row "2-4 | same two cadence clusters as Ep 1 … | [C rec]"

**What is wrong.** The evidence says the opposite. Cadence in Ep 2-6 rests on unverified onset runs and is **[L] at best**. The medians are 0.48 s (Ep 2), 0.93 s (Ep 3), 0.58 s (Ep 4), not the Ep 1 clusters at 0.62 / 0.75 s. Fig 15, placed right under this table, says so in its subtitle.

**Evidence.**
- R§4: "[L] Cadence Ep 2-6 (onset-auto runs, unverified …): Ep 2 0.48 s, Ep 3 0.93 s, Ep 4 0.58 s".
- RX§4, cadence column and its last bullet: "Cadence comparisons for Ep 2-6 rest on unverified onset runs [L at best]".
- Fig 15 subtitle: "Ep 2-6 rest on unverified onset detections, so cadence there is LIKELY, not confirmed".
- On "no pitch spread": [C rec] holds only for Ep 3 (4 steps). Ep 4 carpet hits sit at pitch 1.00 (R§5 "All reuse plays at pitch 1.00"). Ep 2 has one hit.

**Fix.**
- A§7.1: "Interval in recordings | Ep 1: clusters at 0.62 s and 0.75-0.77 s (R-E1-a, n 32) [C rec]. Ep 2-6 onset runs (unverified): 0.48 / 0.93 / 0.58 / 0.63 s medians, not comparable [L]."
- A§7.3 last row: "2-4 | matched Ep 1 steps all at pitch 1.00 (Ep 3 [C rec], Ep 4 carpet [C rec], Ep 2 one hit [L]); cadence not comparable (unverified onset runs) | [L] | R§4, RX§4".

### A-04 · major · Box line 4 "No speech and no score in Ep 1"; A§1 #7 "Ep 1 has no recorded speech … [C]"; A§9 row 1 "Recorded speech in Ep 1: none [C]"

**What is wrong.**
- **The evidence says this is unchecked.** The two 8 kHz radio clips and the two TV video tracks were never checked for speech. Nobody listened, and no speech detector was run on them.
- **The report contradicts itself.** A§7.2 calls `radio 1/2` "two 8 kHz mono speech files". A§5 lists "8 kHz 2 (radio speech)". A§9 has a row "Radio voice (Ep 1)".
- **What is [C].** There is no voiced narration, dialogue or player speech. Speech inside the radio and TV assets is open.

**Evidence.**
- K§5: "Possible speech exists only inside the TV video tracks and the 8 kHz radio clips (unchecked)."
- KS§6, last bullet. RX§6 row Ep 1: "TV video tracks and 8 kHz radio clips unchecked for speech". P§6: "TV-video and radio speech unchecked".
- F§12 measures only the band-limit of the radio files: centroid 922 / 584 Hz, nothing above 4 kHz. It says nothing about content.

**Fix.**
- Box 4: "No voiced narration, dialogue or player speech in Ep 1 and no score: the story is on-screen text. Whether the radio and TV tracks carry speech was not checked."
- A§1 #7 and A§9 row 1: "no voiced narration or dialogue [C] (K§5); radio and TV tracks unchecked for speech".
- A§7.2 and A§5: replace "speech files" / "(radio speech)" with "8 kHz mono files (content unchecked)".
- A§9: rename "Radio voice (Ep 1)" to "Radio band-limit (Ep 1)".

### A-05 · major · Box line 4 "Voiced video/phone screens appear from Ep 3"; A§1 #7 "voiced screens in Ep 3-4 … [C rec] Ep 2-4"; A§9 row "Ep 3-4 | voiced screens (videos, phone/radio) … [C rec]"; A§13 Speech row

**What is wrong.**
- **Ep 3 is [L] in the evidence, not [C rec].** The voiced content is one credited TV voice role, and the TV spans read only 0-4 % speech.
- **Ep 4 radio/phone voice is [L].** The speech flag fires in only 1-5 % of most spans (one at 21.7 %).
- **What is [C rec].** Only the Ep 4 videos (credits plus a 35 % speech span).

**Evidence.**
- RX§6 row Ep 3: "[L] one voiced video; NPC dialogue voicing [S]". The TV spans read 0-4 %.
- RX§6 row Ep 4: "[C rec] voiced videos …; radio voice [L]".
- RX§15 #6.

**Fix.**
- Box 4: "Voiced video screens appear in Ep 4 (likely already in Ep 3)."
- A§1 #7: "voiced videos in Ep 4 [C rec]; one voiced TV video in Ep 3 and voiced radio in Ep 4 [L]".
- A§9 row: split into "Ep 3 | one credited voice role (in-game TV show); speech flag 0-4 % in TV spans | [L]" and "Ep 4 | voiced training/interview videos [C rec]; radio voice [L]".
- A§13 Speech row, Ep 3 cell: "voiced TV video [L]".

### A-06 · major · A§10 row "Credits song | the loudest stretch of each run: +1.7 to +4.6 LU over the run's integrated level in Ep 1-4 | [C rec]"

**What is wrong.** The credits or ending music is **not** the loudest stretch of any of the four runs. In every run a scare segment, and in Ep 4 a tower interior, is louder. The +1.7 to +4.6 LU figure is right; the "loudest stretch" part is wrong. RX§7 bullet 1 and RX§13 #6 carry the same error.

**Evidence.** `measurements.csv` `lufs_i_rel_rec`, segments ≥ 8 s:

| Run | Loudest segments | Credits / ending |
|---|---|---|
| R-E1-a | after-scare +6.64, exit-door scare +6.21, menu+credits +3.21 | ending +2.88 |
| R-E2-a | "figure at door and ending flash" +7.00 | credits +3.79 |
| R-E3-a | figure scare +11.77, close-up +9.80 | credits +1.68 |
| R-E4-a | tower interior and radio +6.01 | credits +4.55 |

**Fix.** "Credits / ending song | +1.7 to +4.6 LU over the run's integrated level in Ep 1-4: louder than every bed, below the scare segments (+6 to +12 LU) | [C rec] | RX§7, `measurements.csv`". Also fix RX§7 and RX§13 #6 (evidence; Lead's call).

### A-07 · major · A§12 row "Loudest sustained layer in normal play | the loud evening bed at −36.1 LUFS | [C]"

**What is wrong.** F§11 lists louder sustained layers in normal play:
- the TV soundtrack on the sofa: −29.8 LUFS ST p50, 6.3 LU over the bed, a 124 s looping video track;
- the alarm at the evening start: −13.7, a constant tone after the ≥ 15 s fade-in;
- the night opening drone: p95 −36.6;
- the ending music: ST p50 −20.3.

The bed is the loudest *bed*, not the loudest sustained layer. Fig 2 (placed above this table) shows the TV at −29.8 to the right of the bed.

**Evidence.** F§11 rows "Evening start", "Evening, sofa" and "Ending". `clip_as_built.csv`. Fig 2.

**Fix.** "Loudest bed in normal play | the loud evening bed at −36.1 LUFS; louder sustained layers come only from props in their room (TV on the sofa −29.8, alarm −13.7) and the ending music (−20.3); the game is very quiet between events | [C] | F§11".

### A-08 · major · A§8.2 column header "As played (R-E1-a)" with labels [C rec]; "36.5 LU (limited upload)"

**What is wrong.**
- **The numbers are file arithmetic, not measurements.** The "as played" values 26.7 / 15.6 / 36.5 are as-built clip levels plus the +8.3 dB chain offset, set against the bed window measured in R-E1-a. They are not measured scare ratios (`scares.csv` `file_peak_lufs_m` 9.05 = +0.7 + 8.3 for jumpScare1).
- **The measured values are lower.** They are 16.4 / 13.3 / 18.3 LU, limited.
- **"(limited upload)" points the wrong way.** 36.5 is the value with the limiter removed.
- **[C rec] needs two segments.** jumpScare1 and small jumpscare are single events. The crouch-look `eerie` has three readings that disagree: 26.7 and 16.8 in R-E1-a, −0.5 in R-E1-b (commentary).

**Evidence.**
- `scares.csv`: `ratio_lu` against `file_ratio_lu`; `file_peak_lufs_m` = F§11 M max + 8.3.
- R§1, paragraph "Two file-derived ratios": "Both are file-derived".

**Fix.**
- Rename the column "As played: file arithmetic against the bed present in R-E1-a".
- Label it "[C] arithmetic, bed state from R-E1-a (one event each)".
- Give `eerie` as "26.7 (first run; 16.8 in the second)".
- For jumpScare1: "36.5 LU (measured 18.3, held down by the upload's limiter)".

### A-09 · minor · A§5 row "Clip references | 87 scene/prefab references to clips: 53 evening + 13 shared + 18 night + 3 menu"

**What is wrong.** "Evening" and "shared" are swapped. 53 clips are shared by both gameplay scenes and 13 are evening-only. The 87 counts referenced **clips**; there are 276 reference rows.

**Evidence.** `clip_refs.csv` recount: 87 distinct clips. The scene sets are (Scene 1 + Scene 1 Dark) 53, Scene 1 Dark only 18, Scene 1 only 13, main menu 3. F§8, F§14.

**Fix.** "87 of 91 clips are referenced: 53 in both gameplay scenes + 13 evening only + 18 night only + 3 menu only".

### A-10 · minor · A§1 #4 "No random or timer-driven stinger exists in Ep 1"; A§8.1 row "Random or timed ambient stingers | none"

**What is wrong.** The doorbell is a timer-driven scare sound with a random interval: an integer-uniform 12-23 s after a first ring at +10 s. A§8.1's own doorbell row calls it "the only repeating scare sound". KS§5.7 words it as "no timer-driven scare other than the doorbell".

**Evidence.** `horrorEventsHandler.cs` l.244 `Random.Range(12, 24)`. KS§5.3, KS§5.7.

**Fix.** "Apart from the doorbell loop after the shatter (every 12-23 s), Ep 1 has no random or timer-driven stinger [C]."

### A-11 · minor · A§1 #8 "no visible meter in Ep 1 [C]"; A§11 row "Meter … **Ep 1 never shows a meter** [C]"; A§13 "Mic meter on screen: no"

**What is wrong.** The evidence confirms two facts: the Slider is inactive at load, and no code calls `SetActive` on it. "Never shown" is LIKELY, because animation bindings were not checked.

**Evidence.** M§1 bullet 5 ("never shown at all is LIKELY (animation bindings not checked)"). M§3 Meter table, row "Visibility". M "Not done / open" bullet 2.

**Fix.** "the meter Slider is inactive and no code activates it [C]; Ep 1 therefore never shows a meter [L]".

### A-12 · minor · A§12 row "Clipping in the game itself | … the game clips its own output on the big scare | [C]"

**What is wrong.** Only the sum exceeding full scale is confirmed. Whether the output actually clips depends on the path after Unity: F§9 calls it "LIKELY clipped at the device if the path after Unity is fixed-point".

**Evidence.** F§9 "Master volume" bullet. Re-measured: jumpScare1 + 0.7 × glitchBeforeQuit at the 48 kHz analysis rate gives sample peak +1.54 dBFS and true peak +1.58 dBTP. At the clips' native 44.1 kHz the sample peak is +1.47 dBFS.

**Fix.** "the summed exit-door layers reach +1.54 dBFS (48 kHz analysis), over full scale with no limiter [C]; clipping at the output is [L]".

### A-13 · minor · A§1 #6 "recorded sting tails equal the clip tails (ratio 0.98-1.17)"; A§8.2 bullet "No added reverb: the decay of stings …"; A§13 Evolution "tails still equal clip tails where an Ep 1 clip is reused"

**What is wrong.** The 0.98-1.17 range comes from the Ep 1 **glass and doorbell** (3D one-shots, not stings) and from one sting, Ep 4 jumpScare1. In the other reuse cases the jumpScare1 tail ratio is 4.49 (Ep 1), 1.66 (Ep 2) and 1.81 (Ep 3). Those are explained by an overlaid glitch layer, not proven equal. "Tails still equal where reused" holds only for Ep 4.

**Evidence.** `scares.csv` `tail_ratio_rec_clip`: glass 1.12, doorbells 1.12 / 1.17, R-E4-a jumpScare1 0.98, R-E1-a 4.49, R-E2-a 1.66, R-E3-a 1.81. R§3 bullet 4.

**Fix.**
- A§1 #6: "unlimited one-shots decay like their clips (Ep 1 glass and doorbell 1.12-1.17, Ep 4 jumpScare1 0.98)".
- A§13: "where a reused clip can be measured alone (Ep 4 jumpScare1) its tail equals the clip's; elsewhere an overlaid glitch layer lengthens it".

### A-14 · minor · "What this report rests on" "22 min of raw clips"; A§2 "Ep 6 has 22 min of clips"; A§13 "22 min of clips"; A§16.2 "R-E6-a1..a5 | 21 min 48 s"

**What is wrong.** The five clips add up to 300.3 + 300.3 + 223.4 + 300.4 + 144.3 = 1268.7 s = **21 min 9 s**. `sources.md` added 300 + 300 + 223 + 300 + 144 = 1267 s wrongly and wrote 21 min 48 s.

**Evidence.** `recordings_log.csv` `duration_s`. `sources.md` row R-E6.

**Fix.** "21 min 9 s" in A§16.2 and "21 min" elsewhere. Also correct `sources.md`.

### A-15 · minor · A§4 row Rolloff "min distance 1.0 m on 70 of 85 (47 of the 3D ones)"

**What is wrong.** Against the table's own split (57 fully 3D), only 45 fully 3D sources have min 1.0 m. The 47 also counts the two water bottles (blend 0.914 and 0.936).

**Evidence.** `sources.csv` recount: 45 with blend 1 and min 1.0; 47 with blend ≥ 0.9.

**Fix.** "(45 of the 57 fully 3D ones, 47 counting the two water bottles at blend 0.91-0.94)".

### A-16 · minor · A§6.1 Spectrum bullet "All four looping beds average 82 %"; fig 5 legend "4 looping beds"

**What is wrong.** One of the four, `horror builder`, is explicitly **not** looped (A§6.1 table: "not looped"; KS§4.1). The 82 % mean itself is right: 86.4 / 87.8 / 94.2 / 60.2.

**Fix.** "The four beds and drones (INSOMNIA, darkScene, menu drone, the non-looped night drone) average 82 %".

### A-17 · minor · A§4, caption under fig 9 "Fig 9 uses nominal min distances (cars 6.0 / 7.7 m)"

**What is wrong.** 6.0 m (6.035) is the police siren. The four cars are 6.55-7.66 m. Fig 9's own legend reads "6.0-7.7 m (5): cars, police siren".

**Evidence.** `sources.csv` 9019 / 9032 / 9034 / 9052 / 9786.

**Fix.** "Fig 9 draws the edges of the 6.0-7.7 m group (siren 6.0 m, cars 6.6-7.7 m); …".

### A-18 · minor · pointers

These pointers do not resolve, or resolve to the wrong place:
- **A§10 menu drone reuse.** The row "Menu drone reuse … R§5" points to R§5, which has no menu-drone row. The finding is in RX§7, RX§9 and `episode_bed_reuse.csv`.
- **A§16.1 R range.** "R§0-5": `findings_recordings.md` runs R§0-R§7.
- **A§16.1 KS range.** "KS§1-9": `scripts_analysis.md` runs §1-§11.
- **A§6.1 "Outdoor wind, insects, clock tick | none".** It cites F§10 and KS§3, and neither states this absence. The basis is the clip catalogue (F§5, `clips.csv`).
- **A§3 "Audio code".** The row is cited to K§1 / K§8 and says "no audio manager class". A game class `soundManager` exists (KS§4.2).

**Fix.** Change the pointers to RX§7 / `episode_bed_reuse.csv`; R§0-7; KS§1-11; F§5 / `clips.csv`. Reword A§3 to "no central audio manager or service: `soundManager` only sets the bed and two door volumes at Start".

### A-19 · minor · A§13 row "Menu hover / click reused | yes | yes | yes"; box line 3 "menu sounds return"

**What is wrong.** For the 0.06 s hover and the 0.55 s click, the NCC test is not specific:
- the time-reversed copies score 0.79 (hover) and 0.95 (click) even in R-E1-a;
- in R-E3-a the random-position null maximum for the click is 0.994, against a match of 0.996.

RX§9 calls the whole-file search for these clips "cannot decide" in Ep 5-6; the same caveat applies to the click in Ep 2-4. Hover in Ep 3-4 (0.998 / 1.000) is strong.

**Evidence.** `episode_ui_reuse.csv` rows R-E1-a hover / click (`null_reversed` 0.788 / 0.948). `reuse.csv` R-E3-a click (`null_max` 0.994).

**Fix.** "Menu hover reused Ep 3-4 [C rec], Ep 2 [L]; menu click [L] (short clip, reversed-copy null up to 0.95)".

### A-20 · minor · A§13 Evolution "Scares get rarer as episodes get longer"

**What is wrong.** The rate is not monotonic in length. Ep 2 (35 min) has 0.3 stings per 10 min; Ep 3 (42 min) has 0.9 and Ep 4 (63 min) 0.8.

**Fix.** "Ep 1 has by far the highest sting rate; in Ep 2-4 stings stay at 0.3-0.9 per 10 min, packed into the last part of each episode."

### A-21 · minor · A§10 row "Under gameplay | no music in any episode's walking segments | [C] Ep 1, [C rec] Ep 2-4"

**What is wrong.** No music detector was run on the walking segments, and nobody listened. RX§7 supports only "no gameplay score is credited" (frames).
- For Ep 1 the night opening drone (`horror builder`, category `music?`, called "the night 'music bed'" in KS§4.1) plays under the first 82 s of night walking.
- The radio song is in-world music under gameplay.

**Fix.** "No score under gameplay: none in Ep 1 code apart from the once-only night drone and the in-world radio [C]; no gameplay score credited in Ep 2-4 [C rec, credits frames]; absence of music in walking segments not measured [L]."

### A-22 · minor · A§1 #3 "[C rec] Ep 3-4" for the quiet gap; A§8.2 bullet "Quiet before the hit: 5.7 s"; fig 10 "5.7 s digital silence"

**What is wrong.**
- **One event per episode.** Ep 3 and Ep 4 each have a single event. This is the same situation as the jumpScare1 reuse (X-28), but the X-28 note is missing here.
- **The silence is not continuous.** The R-E1-a trace has digital silence only from 514.55 s to 516.45 s. Then come the player's night carpet steps (bursts around −35 dBFS RMS) with digital silence between them, until the sting at 520.0 s.
- **So the measure is "quiet", not "silence".** The 5.67 s (`quiet_before_s`) is "below bed − 20 LU". R§1's "digital silence from 514.9 s" does not match either (514.55 s by my trace; 520.02 − 514.9 = 5.1 s).

**Evidence.** My 50 ms RMS trace of `recordings/R-E1-a/audio_48k_f32.wav`, 508-522 s. `scares.csv` `quiet_before_s` 5.67 / 3.87 / 4.52.

**Fix.**
- A§1 #3: "[C rec] as a series-level statement (one event each in Ep 3 and Ep 4, two independent recordings)".
- A§8.2: "5.7 s with the beds stopped (only the player's steps between digital silence)".

### A-23 · minor · A§3 row "Later episodes | 'Made with Unity' on every itch page … | [L]"

**What is wrong.** The label is too weak. "Made with Unity" is first-party text, which counts as [C] under plan §5. P§1 labels it [C].

**Fix.** Split: "'Made with Unity' on every itch page (Ep 1-5) [C] (D-08); no middleware named anywhere [C as a negative]; Ep 6 code base refactored [C] (D-10)".

### A-24 · minor · A§9 row "Player vocalisations (Ep 1) | … dry, close, dual-mono, no processing | [C]"

**What is wrong.** The measures are [C]: dual-mono, floor −47.5 … −62.6 dBFS, full bandwidth. "Dry, close, no processing" is the inference F§12 labels LIKELY.

**Fix.** "dual-mono, full band, noise floor −47.5 … −62.6 dBFS [C]; dry, close, unprocessed recording [L]".

### A-25 · minor · A§7.2 row Radio "the first clip clicks at its 9.6 s loop point | [C]"

**What is wrong.** F§13 confirms a seam discontinuity (jump 0.0148 FS, slope break). The audible click is "LIKELY".

**Fix.** "… the first clip has a non-seamless loop point every 9.6 s [C] (audible click [L])".

### A-26 · minor · A§1 #10 "44 targets, 41 of them measured on offline renders or assets with the same tool that measured the game"

**What is wrong.** The count of 44 holds. But six targets use no `audiometrics` function: A-2PC, A-REP and A-SURF (event log only), A-MIC (Unity tests), A-LOOK and A-LIST.

**Fix.** "44 targets: 38 measured with `audiometrics.py` on renders or assets, 3 from the event log, 3 by Unity tests and the existing checks".

### A-27 · minor · A§14.3 preset `Diegetic3D` "radio / TV | 0.95 | Log | 1.5", tagged "Blend, rolloff and min distances are [Ep1]"

**What is wrong.** Only the TV has these values in Ep 1 (0.956, 1.56 m). The Ep 1 radio is blend 1.0 with min 1.0 m.

**Evidence.** `sources.csv` 9045 / 9772 (D_Radio): blend 1.0, min 1.0.

**Fix.** "`Diegetic3D` … [Ep1 TV values; Ep 1 radio was blend 1, min 1 m: ours for the radio]".

### A-28 · minor · Box line 1 "the beds sit at about −36 LUFS (evening) and −45 LUFS (night) as built"

**What is wrong.** The values are right (re-measured −36.1 / −44.6 ST p50) but describe the loud state only. The quiet state is −48.2 / −58.6 and covers the bedroom and hide-room time.

**Fix.** "… the beds sit at about −36 (evening) and −45 LUFS (night) as built in their loud state, 12-14 dB lower in the quiet one".

### A-29 · minor · Box line 4 "music exists only in the world (radio) and at the end"

**What is wrong.** Two kinds of music are left out:
- the menu drone (A§10 calls it "Music in Ep 1");
- the night opening drone (K§6 lists it as music).

**Fix.** "music is in the world (radio), in the menu and at the end; the night opens with a once-only drone".

### A-30 · minor · A§8.1 row "Hide in the room | 8 s of waiting, then a glass shatter at 11 s"

**What is wrong.** The shatter comes 11 s after the 8 s wait, at 19 s after entering, not at 11 s.

**Evidence.** KS§5.3. `horrorEventsHandler.cs` l.177 / l.192.

**Fix.** "lit windows after 8 s, glass shatter 11 s later (19 s after entering)".

### A-31 · minor · A§1 #4 "3.3 per 10 min in the 9-minute Ep 1"; R§2 "three coded stings in the first run"

**What is wrong.** R-E1-a is not one 9-minute run. It holds one full run (to the ending at 451-482 s), then the menu, then a partial second run (491-549 s). The exit-door jumpScare1 (520 s) and the second `eerie` (509 s) fall in the second run (fig 10 band "menu / night, 2nd run"). So 3.3 is a rate per recording time across 1.1 runs. It is not the rate of one playthrough: the first run holds only 2 coded stings. R§2's "in the first run" is wrong too.

**Fix.** "3.3 per 10 min of R-E1-a (one full run plus a partial second run; 9 min 9 s)".

### A-32 · minor · Label definitions (README "Labels", line 28) against plan §5

**What is wrong.**
- **The README definition is narrower.** It defines [C] as "CONFIRMED from Ep 1 files or code". Plan §5 also counts "measured with a script in this folder" and first-party developer text.
- **Recording measurements then carry [C].** Examples:
  - A§6.1 "In the longplay … (R§1 [C])";
  - A§12 "File arithmetic check … [C]";
  - the A§13 Ep 1 column, declared all [C]: the 206 Hz bed centroid, 3.3 / 10 min and 15.6-36.5 LU there are recording-derived.
- **Developer text carries no label.** A§11 rows "Store text … | developer".

**Fix.** Copy plan §5's [C] definition into the README label line ("… or measured here against the Ep 1 files, or first-party developer text"). Mark the Ep 1 recording-derived cells in A§13 "[C rec] R-E1-a". Give the A§11 "Store text" row [C] (D-01, D-02).

### A-33 · minor · A§6.1 "Room tone (fridge) | 3D, min 1.19 m"; A§4 "room tone 1.19 m"

**What is wrong.** 1.19 m is the evening value. The night fridge source (9770) has min 1.0 m (F§9 table, KS§4.1).

**Fix.** "3D, min 1.19 m (evening) / 1.0 m (night)".

---

## Checked and found sound (no issue)

- **Rule 5.** Nothing from the game is tracked:
  - no audio, video, `.cs`, `.dll` or asset files under `docs/fears-to-fathom-audio` (git ls-files), and no file over 2 MB;
  - none of the 36 subtitle strings from the decompiled `ShowSub` calls occurs in the folder;
  - fenced blocks over 15 lines are our own (folder layout in S, pseudo-code in M§4, signal-flow diagram in F§9, the plan);
  - the only game code quoted is the two one-liners in M§3.
- **Mic maths.** Re-read in the code; it holds:
  - `micInput.cs` l.11 (128 samples), l.21 (999 s, 44.1 kHz, `devices[0]`), l.33 (`GetPosition(null)`), l.41 (squared max);
  - `micProcess.cs` l.22 (20·log10 of the squared value) and l.28-29 (Remap −70…0, `MoveTowards`, rr 1.5);
  - `openBlinds.cs` (−20 < db < 1; DoStare 0.2 s / +5 s, `ach_02`).
  - −10 dBFS threshold, meter 0.714 at the threshold, 0.429 at −20 dBFS, 0 → 1 in 0.667 s.
- **Footstep timing.** Recomputed from `cycle += v/(1+0.2·f·v)·dt/f`, f 1.5: walk 0.725 → 37 ticks = 0.74 s, sprint 0.600 → 0.60 / 0.62 s, crouch 1.225 → 1.24 s. Volume 9.0 / 2.72 gives −10.39 dB.
- **Exit door.** `jumpscareWaitTime` 3.0 (serialized), sting `WaitForSeconds(0.2)`, quit `WaitForSeconds(11)`: 11.2 s after the figure.

---

## Sample list (claim → verdict)

| # | Claim (location) | Traced to | Verdict |
|---|---|---|---|
| 1 | Bed centroid < 500 Hz in every episode (box 1) | RX§2 medians 74-457 Hz; Ep 5 [S] | holds |
| 2 | 86-88 % below 250 Hz (box 1, A§1 #2) | recomputed `band_energies`: 86.4 / 87.8 % | holds |
| 3 | Beds −36 / −45 LUFS as built (box 1) | re-measured ST p50 −36.1 / −44.6 | holds (loud state only, A-28) |
| 4 | 0.3-0.9 stings / 10 min Ep 2-4 (box 2) | `scares.csv` + durations: 0.29 / 0.94 / 0.80 | holds |
| 5 | 3.3 / 10 min Ep 1 (box 2) | 3 / 548.7 s | holds as arithmetic; wording wrong (A-31) |
| 6 | 15-30 LU over the bed as played (box 2, A§1 #4) | R§3 [L]; `ratio_lu` 11.5-30.0 | label too strong (A-02) |
| 7 | Beds cut 3.9-5.7 s before the big hit (box 2) | `quiet_before_s` 5.67 / 3.87 / 4.52 | holds |
| 8 | One-shots at pitch 1.00 (box 3) | R§1, R§5, `reuse.csv` | holds |
| 9 | No mixer, reverb, filter, ducking (box 3, A§3) | F§1, F§4, KS§9 | holds |
| 10 | No pitch or level randomisation (box 3) | `FirstPersonAIO.cs` l.727-736; R§1 SD 0.13-0.24 dB | holds |
| 11 | No speech in Ep 1 (box 4, A§1 #7, A§9) | K§5, RX§6, P§6 "unchecked" | label too strong (A-04) |
| 12 | Voiced screens from Ep 3 (box 4) | RX§6 Ep 3 [L] | label too strong (A-05) |
| 13 | Mic fires once above −10 dBFS (box 5) | `openBlinds.cs`, `micInput.cs` | holds |
| 14 | Level bar from Ep 2 (box 5, A§11) | RX§8 frames | holds [C rec] |
| 15 | All AudioManager defaults (A§1 #1, A§3) | F§2, `audio_settings.md` | holds |
| 16 | Bed step reproduced within 0.1 dB (A§1 #2) | `ep1_file_check.csv` +12.12 / +14.08 vs 12.04 / 13.98 | holds |
| 17 | Beds stopped ≥ 3 s before the sting (A§1 #3) | `t12_fields.json` 3.0; `jumpscareCube.cs` | holds |
| 18 | Sting 0.2 s after the figure (A§1 #3) | `jumpscareCube.cs` l.83 | holds |
| 19 | Ep 1 big sting 36.5 LU as played (A§1 #4, A§8.2) | `scares.csv` `file_ratio_lu` | holds as arithmetic; mislabelled (A-08) |
| 20 | Design state up to +45 LU (A§1 #4) | re-measured +0.7 − (−44.6) = 45.3 | holds |
| 21 | No random or timer-driven stinger (A§1 #4) | doorbell `Random.Range(12,24)` | wrong (A-10) |
| 22 | Step intervals 0.74 / ~0.61 / 1.24 s (A§1 #5, A§7.1) | recomputed bob law | holds |
| 23 | Night steps −10.4 dB (A§1 #5, A§7.1) | Volume 9.0 / 2.72; recording −10.37 / −10.41 | holds |
| 24 | Sting tails equal clip tails 0.98-1.17 (A§1 #6) | `tail_ratio_rec_clip` | wording too general (A-13) |
| 25 | Radio band-limit baked in 8 kHz files (A§1 #6) | `clip_measurements.csv` presence −138 / −140 dB | holds |
| 26 | 128-sample squared peak per frame (A§1 #8) | `micInput.cs` l.11, l.29-48 | holds |
| 27 | No visible meter in Ep 1 [C] (A§1 #8, A§11) | M§1 "LIKELY" | label too strong (A-11) |
| 28 | Sum peak +1.54 dBFS (A§1 #9) | re-measured +1.54 (48 kHz) / +1.47 (44.1 kHz) | holds |
| 29 | 6.7 s silence every 7.3 min (A§1 #9) | lead 4.29 + trail 2.37 s; 440 s | holds |
| 30 | 30 dual-mono stereo files (A§1 #9, A§5) | `clip_measurements.csv` flags: 30 | holds |
| 31 | 44 targets (A§1 #10) | counted in A§15.2 | holds; "41 with the same tool" wrong (A-26) |
| 32 | 85 sources: 24 / 57 / 4 (A§4) | `sources.csv` recount | holds |
| 33 | Pitch 1, priority 128, Doppler 1 on all (A§4) | `sources.csv` | holds |
| 34 | Log 84, linear 1 (A§4) | `sources.csv` | holds |
| 35 | Min 1.0 m on 70 of 85 (A§4) | `sources.csv` | holds; "47 of the 3D" imprecise (A-15) |
| 36 | 58 sources at volume 1.0; 35 with a clip (A§4) | `sources.csv` | holds |
| 37 | Alarm fade 0 → 0.75 in 15 s (A§4) | 150 × 0.1 s, KS§9 | holds |
| 38 | Mono-2D offset −2.95 dB [C rec] (A§4) | `ep1_file_check.csv` +5.35 / +5.37 vs +8.3; R-E1-b −2.6 | holds |
| 39 | 91 clips, 1929.8 s (A§5) | `clip_measurements.csv` sum 1929.81 | holds |
| 40 | 61 stereo / 30 mono; rates 46/36/5/2/1/1 (A§5) | recount | holds |
| 41 | 7 clips at 0.0 dBFS, 11 within 0.1 dB (A§5) | recount | holds |
| 42 | Clip levels −48.6 … −2.7, median −28.2 (A§5) | recount | holds |
| 43 | 53 evening + 13 shared (A§5) | `clip_refs.csv` | wrong (A-09) |
| 44 | jumpScare1 TP +0.37 dBTP, 39 runs (A§5) | `clip_measurements.csv`, re-measured 0.370 | holds |
| 45 | Evening bed −48.2 / −36.1 (A§6.1) | re-measured | holds |
| 46 | Room tone −42.1 / −47.2 at min distance (A§6.1) | `clip_as_built.csv` | holds |
| 47 | Cars min 6.6-7.7 m, 10-60 s, 4-15 m/s (A§6.1) | `sources.csv` 6.55-7.66; `t12_fields.json` | holds |
| 48 | Centroids 175 / 198 Hz (A§6.1) | re-measured 175.6 / 198.2 | holds |
| 49 | Four looping beds average 82 % (A§6.1) | mean 82.15 %; builder not looped | wording wrong (A-16) |
| 50 | Bed correlation 0.84 / 0.30 (A§6.1) | `clip_measurements.csv` | holds |
| 51 | Ep 2-4 bed centroids, bass − mid, widths (A§6.2) | RX§2 | holds |
| 52 | Two steps per bob cycle (A§7.1) | `FirstPersonAIO.cs` `nextStepTime = headbobCycle + 0.5` | holds |
| 53 | Same cadence clusters in Ep 2-4 [C rec] (A§7.1, A§7.3) | R§4, RX§4, fig 15 | wrong (A-03) |
| 54 | Wood median −4.4 LU against the bed (A§7.1) | re-measured −40.46 vs −36.1 | holds |
| 55 | Wood spread 10.6 LU (A§7.1) | re-measured −31.76 … −42.36 | holds |
| 56 | Ep 3 wood at 356 s and 2365 s (A§7.3) | `match_R-E3-a.csv` | holds |
| 57 | Ep 4 carpet 8 hits, wood best 0.694 (A§7.3) | `match_R-E4-a.csv` | holds |
| 58 | Ep 2 Carpet-01 0.922 at 273.6 s (A§7.3) | `match_R-E2-a.csv` | holds |
| 59 | Quit 11.2 s after the figure (A§8.1) | `jumpscareCube.cs` l.83 + l.98 | holds |
| 60 | Doorbell 12-23 s integer uniform (A§8.1) | `horrorEventsHandler.cs` l.244 | holds |
| 61 | `eerie strings` as a window event (A§8.1) | KS§5.1, `sources.csv` | wrong (A-01) |
| 62 | `eerie strings` +31.8 over the quiet night bed (A§8.2) | F§11, re-measured | wrong (A-01) |
| 63 | `small jumpscare` +21.6 design state [C] (A§8.2) | re-measured −23.0; bed state [L] in F§11 | label too strong (A-01, A-08) |
| 64 | Notification +14.8 LU (A§8.2) | F§11 | holds |
| 65 | Ep 3 median 25.2 [20.7-30.0]; Ep 4 16.3 [11.5-25.3] (A§8.2) | recomputed from `scares.csv` | holds |
| 66 | Credits the loudest stretch of each run (A§10) | `measurements.csv` | wrong (A-06) |
| 67 | Credits +1.7 to +4.6 LU (A§10) | `measurements.csv` 1.68 / 4.55; RX§7 | holds |
| 68 | No music under walking in Ep 2-4 [C rec] (A§10) | RX§7 credits only | label too strong (A-21) |
| 69 | 999 s buffer at 44.1 kHz (A§11) | `micInput.cs` l.21 | holds |
| 70 | 17 % of the signal inspected at 60 fps (A§11) | 2.9 / 16.7 ms | holds |
| 71 | Meter (dB+70)/70, slew 1.5 /s (A§11) | `micProcess.cs` l.28-29; rr 1.5 | holds |
| 72 | Shake 0.2 s at +0.2 s, achievement at 5.2 s (A§11) | `openBlinds.cs` DoStare | holds |
| 73 | Loudest sustained layer = evening bed (A§12) | F§11 TV −29.8, alarm −13.7 | wrong (A-07) |
| 74 | Walking LRA 1.4-6.6 LU in 8 of 10 (A§12) | recomputed from `measurements.csv` | holds |
| 75 | Whole-run LRA 21 LU (A§12) | `recordings_log.csv` 21.10 | holds |
| 76 | Designed range about 59 LU (A§12) | 0.7 − (−58.6) | holds |
| 77 | jumpScare1 reuse NCC 0.967 / 0.940 / 0.944 (A§13) | `reuse.csv` | holds |
| 78 | Menu click reused Ep 2-4 [C rec] (A§13) | `episode_ui_reuse.csv` reversed null 0.95 | label too strong (A-19) |
| 79 | Scares rarer as episodes get longer (A§13) | 0.3 / 0.9 / 0.8 | wrong (A-20) |
| 80 | R-E6 21 min 48 s (A§16.2) | `recordings_log.csv` 1268.7 s | wrong (A-14) |
| 81 | 93 links; 11 items, 15 files (rests-on) | `links.csv`, `sources.md` | holds |
| 82 | 33 self-tests pass (rests-on, A§16.4) | ran `test_audiometrics.py` | holds |
| 83 | Anchor: Ep 1 walk −35.4 + 5 dB (A§14.1, S§0) | power sum −36.1 ⊕ −44.55 ⊕ −50 = −35.37 | holds |
| 84 | Hum R_E − 6.0, night 5.1 dB lower (A§14.4) | −42.1 vs −36.1; 20·log(0.5/0.9) | holds |
| 85 | A-MIC 0.429 and 0.667 s (A§15.2) | maths | holds |
| 86 | `Diegetic3D` geometry [Ep1] for the radio (A§14.3) | `sources.csv` radio 1.0 / 1.0 m | label too strong (A-27) |
| 87 | "Made with Unity" [L] (A§3) | D-08 first-party | label too weak (A-23) |

Totals: 87 claims traced. 69 hold; 7 of those need a wording or labelling fix (rows 3, 5, 19, 24, 31, 35, 49). 9 are wrong. 8 have a label that is too strong, 1 a label that is too weak.

## Overall verdict

The Ep 1 core of the report stands. Every number I traced to the files or the code re-measures or recomputes to the stated value, often to the decimal:
- the mic maths and the step intervals;
- the bed and sting levels as built and the +12 / +14 / −10.4 dB gains;
- the clip statistics, source counts, jumpScare1 sum peak and loop defects;
- the anchor arithmetic.

The weak spots are where the summary layer compresses the recording evidence. The 5-line box and A§1 lift several statements above their source label:
- the 15-30 LU scare range (an [L] in R§3, and too narrow);
- "no speech in Ep 1" (unchecked in K, RX and P);
- Ep 3 voiced screens (an [L] in RX§6);
- the Ep 2-4 footstep cadence (an [L] in R§4, shown as [L] in the report's own fig 15).

There are also outright errors in A§8.2 (`eerie strings` confused with the crouch-look `eerie`, with the wrong bed state), A§10 (credits "loudest stretch", refuted by `measurements.csv` in all four runs) and A§12 ("loudest sustained layer"). None of them reaches the A§14 / A§15 values, which follow S and are correctly built on the Ep 1 design-state numbers. So I rate nothing critical. Fix the 8 major items, mainly in the box, A§1, A§7, A§8.2, A§9, A§10 and A§12, before v2. Then the report meets plan §5. Rule 5 holds.
