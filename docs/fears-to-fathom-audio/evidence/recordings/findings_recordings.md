# Findings from the public gameplay recordings (T17, key R)

Written 2026-12-05 by T17 (OPUS). Scripts: `tools/recordings/measure_common.py`, `measure_speech.py`,
`measure_segments.py`, `measure_ep1_check.py`, `measure_ceiling.py`, `measure_scares.py`, `measure_footsteps.py`,
`measure_reuse.py` (no game data in them). Data in `evidence/recordings/`: `measurements.csv` (347 segment rows),
`scares.csv` (26 events), `footsteps.csv` (92 runs + 13 pooled rows), and extra: `ep1_file_check.csv` (36 rows,
Ep 1 file arithmetic against the recordings), `reuse.csv` (13 rows, cross-episode clip reuse with null
distributions), `ltas_by_location.csv` (104 rows, 1/3-octave LTAS per location). Recordings and decoded clips stay
local (`/home/user/ftf_audio_work/`). No dialogue was transcribed.

Labels (plan §5): **[C]** confirmed from the Ep 1 files/code or measured here against them; **[C rec]** confirmed
from recordings only (two segments or two recordings; mechanism unknown); **[L]** likely; **[S]** speculation.
Pointers: K§n = `../code/findings_code.md`, KS§n = `../code/scripts_analysis.md` (T22, X-04). Every number names its recording. Uploads are re-encoded AAC and most are loudness-normalised, so only
differences inside one recording (LU, dB) are used; absolute game levels come from the files (F).

## R§0 Read this first: two recordings are brick-wall limited

* **[C rec] R-E1-a and R-E2-a pass through a brick-wall limiter at about −10 dBFS sample peak.** The 20 ms block peaks
  pile up in the −10 dB bin (pile-up ratio 5.9 in R-E1-a, 9.1 in R-E2-a; every other full recording ≤ 1.1)
  (`measure_ceiling.py`). With the known Ep 1 clips and the measured chain gain (R§1), every input that would
  exceed −10 dBFS comes out flattened to −9/−10 dBFS.
* **[C rec] The Ep 6 DVR clips (R-E6-a1..a5) are limited/clipped at 0 dBFS** (pile-up ratio 3.9-9.3, 2-5 % of all
  20 ms blocks at the ceiling).
* Consequences: every peak in R-E1-a, R-E2-a and R-E6 is a lower bound (`scares.csv`, column `limited`). In R-E1-a
  jumpScare1 is held about 18 dB under the chain prediction, the crouch-look eerie about 11 dB, the small
  jumpscare about 2 dB; menu hover/click are pulled down too. **The "per-class calibration offsets" of T16 are
  this limiter, not different source volumes**: every 2D stereo source that stays under the ceiling reads the
  same chain offset (R§1).
* R-E1-a whole-file values from T15, re-checked: TP −7.3 dBTP / peak −7.4 dBFS is limiter overshoot on attacks
  (sample peaks pile at −10). LRA 21 LU is real game dynamics (night quiet bed to scares spans > 30 LU in the file
  arithmetic, R§1). **The 14 kHz "cutoff" is not a codec cutoff**: it came from a quiet 60 s mid-file chunk; bright
  segments reach 18-20.4 kHz (glass shatter 20.3 kHz, bedroom 20.4 kHz, `measurements.csv` hf_cutoff_hz). The quiet
  night bed has no energy above 14 kHz.
* Speech: the T16 flag also fires on tonal music and bells. Speech was re-measured with a syllabic modulation
  index on the 300-3400 Hz envelope plus voicing and f0 movement (`measure_speech.py`, threshold 0.35: 3.7 % of
  R-E1-a seconds flagged, which has no commentary; 44 % of R-E5-a commentary). Segments with ≥ 10 % speech
  seconds are marked (`speech_share`) and left out of bed statistics and of every scare bed used below.

## R§1 Episode 1: recording vs files (F§11)

R-E1-a has no commentary; its game audio passes one fixed gain plus the limiter. With the decoded Ep 1 clips as
references (3 s windows, lag search, NCC ≥ 0.9 windows only) the gain of each clip in the recording is measured and
compared with the file volumes (`measure_ep1_check.py` → `ep1_file_check.csv`).

| Check (F§11 / K§4) | Files / code | R-E1-a | R-E1-b | Verdict |
|---|---|---|---|---|
| Evening bed step quiet → loud (INSOMNIA 0.05 → 0.2) | +12.04 dB | **+12.12 dB** (n 10 + 5 windows, SD 0.03 / 0.18) | under commentary | **[C] match** |
| Night bed step quiet → loud (darkScene 0.02 → 0.1) | +13.98 dB | **+14.08 dB** (n 6 + 5, SD 0.05 / 0.04) | | **[C] match** |
| Night steps − evening steps (scale 0.272 vs 0.9) | −10.39 dB | **−10.37 dB** (n 26 / 17, SD 0.13 / 0.22) | **−10.41 dB** (n 19 / 18) | **[C] match**, both recordings |
| Exit door: beds stop ≥ 3 s before jumpScare1 | ≥ 3 s | beds stopped at 514.55 s (digital silence to 516.45 s, then only the player's carpet steps with digital silence between them), sting onset 520.02 s: beds off for 5.5 s; `quiet_before_s` (below bed − 20 LU) **5.7 s** (trace re-read in T26, review A-22) | | **[C] match** |
| One chain gain for all 2D stereo sources | one mixer, no groups | beds +8.28 / +8.31 / +8.37 / +8.39, menu drone +8.18, horror builder +8.21, notif +8.17 / +8.21, book "hmm" +8.43 | notif −9.47 / −9.46 | **[C]** +8.3 dB (R-E1-a), −9.4 dB (R-E1-b) |
| Mono 2D (player steps) vs stereo 2D | mono source on a stereo output | steps offset +5.35 / +5.37 = **−2.95 dB** | −12.0 = **−2.6 dB** | **[C rec]** −2.95 / −2.6 dB measured; cause = pan law for a mono clip on a 2D source **[L]** (not visible in code or files). These are **per-channel amplitude gains** (clip onto the mono mean of the recording). In LUFS, which sums the channel powers, a mono 2D clip reads at its 1-channel file level: +5.35 + 3.01 = +8.36 ≈ the chain (T26, review B-01) |
| Ending music 0.7 | 0.7 | offset +6.45, SD 1.3 (fades) | | approx. (−1.9 dB) |
| Crouch-look eerie 0.7 over the bed present in R-E1-a | as-played file arithmetic 26.7 LU (design state F§11: +31.8) | 16.4 LU (limited) | | consistent once the limiter is removed |
| Small jumpscare 0.353 | as-played 15.6 LU (F§11: +21.6) | 13.3 LU (limited) | | consistent |
| Exit-door jumpScare1 1.0 over the night bed | as-played 36.5 LU (F§11: +45.3 over the loud bed it replaced) | 18.3 LU (limited, held 18 dB) | | consistent once the limiter is removed |
| Eerie over the loud night bed (R-E1-b, not limited) | design-state 31.8 LU (F§11) | | clip-domain 28.6 LU; plan ratio −0.9 LU because the bed window is commentary | consistent within 3.2 dB; plan ratio unusable there |
| Step pitch randomisation | none in code | 27 steps at NCC ≥ 0.9: all at pitch 1.00 | 6 at 1.00 | **[C] match** |
| Step volume randomisation | none in code | gain SD inside one state 0.13 / 0.22 dB | 0.14 / 0.24 dB | **[C] match** |
| Step interval walk 0.74 s / sprint 0.60-0.62 s | code | T16-matched step pairs: median 0.671 s, quartiles 0.619 / 0.747 (n 32): two clusters at 0.62 and 0.75-0.77 | | **[C] match** (walk and sprint both present) |

**Two file-derived ratios (naming fixed in T22, X-03).** *Design-state file arithmetic* = F§11: clip level × source volume against the bed state the design implies (eerie +31.8, small jumpscare +21.6, jumpScare1 +45.3 LU). *As-played file arithmetic* = `scares.csv` `file_ratio_lu`: the same clip levels against the bed that was actually sounding in R-E1-a's bed window (horror builder still running at 333 s; second-run events inside jumpScare1's window): 26.7 / 15.6 / 36.5 LU. Both are file-derived; the recreation targets use the design-state values.

**Bed step times in R-E1-a** (T22 gain tracking of the INSOMNIA clip, 3 s windows): quiet (−17.7 dB vs file) until ≈115 s, loud (−5.6 dB) from ≈116 s, back to quiet at ≈232-234 s (X-01/X-02; fig_10).

Night quiet bed at file scale (chain removed): −60.5 / −56.8 LUFS (two segments) against −58.6 in F§11 [C rec, ± 2 dB].

**Verdict: the Ep 1 file arithmetic of F§11 is confirmed by the recordings to within 0.1 dB for every level step
that can be measured (two bed steps, night/evening steps in two recordings); the exit-door pre-cut is ≥ 3 s
(5.7 s); steps have no pitch or volume randomisation.** All scare-to-bed differences between files and recording
are explained by the R-E1-a limiter. Open: R-E1-b's night bed reads +2.1 dB above its chain offset (−7.09 vs
−9.2..−9.5), unexplained (streamer-side music processing or another in-game volume setting are possible) [S].

## R§2 Per episode

Bed figures: integrated loudness of commentary-free, non-menu segments ≥ 8 s relative to the whole recording
(`lufs_i_rel_rec`); they describe the mix inside an episode, not across episodes. Bands are dB relative to the
segment's total power (`measurements.csv`, `ltas_by_location.csv`).

### Ep 1 (R-E1-a; R-E1-b with commentary)

* **Beds [C]**: evening bed (INSOMNIA) at two levels 12 dB apart, night bed (darkScene) at two levels 14 dB apart,
  menu drone. File scale: evening walking about −27 to −31 LUFS, night quiet −57 to −60, ending music −26.
  Character: low drones, segment centroids 100-550 Hz; brightness only from one-shots (glass 2.9 kHz).
* **Scares [C]**: three coded stings in R-E1-a, which holds one full run and a partial second run (eerie and small jumpscare in
  the first run; the eerie again and jumpScare1 in the second) = **3.3 per 10 min of recording** (T26, review A-31). Measured ratios 13.3-18.3 LU (all limited); as-played file arithmetic 15.6-36.5 LU (design state F§11: 21.6-45.3). Rise
  9-14 ms for the stings, 120 ms for jumpScare1 (glitch layer first).
* **Pre-dip [C]**: 5.7 s of quiet before jumpScare1 (beds stopped; digital silence broken only by the player's steps); the other stings land on the bed (pre-dip −0.9 / −1.2 LU).
* **Tails [C]**: unlimited one-shots decay like their dry clips: glass 1.83 s vs 1.64 s, doorbell 3.53 / 3.33 s vs
  3.14 / 2.84 s to −30 dB (ratio 1.12-1.17, inside the 20 % rule). **Reverb is baked into the clips; no room reverb
  is added.**
* **Stereo [C rec]**: night corridor beds wide (corr 0.13-0.6), evening rooms 0.75-0.95 (mono steps, narrow
  INSOMNIA); exit-door scare 0.98 (near-mono glitch).

### Ep 2 (R-E2-a; R-E2-b with commentary)

* **Beds [C rec]**: car drive −3 to −4 LU rel. (loudest), bridge/forest road −10, motel room +1 to +2, motel window
  at night −7. **Very bass-heavy**: median centroid 116 Hz over 34 clean segments; motel beds 68-86 Hz, sub and bass
  bands 18-24 dB above mid.
* **Stereo [C rec]**: car interior correlated (0.92-0.97, S/M −10.6 dB); **motel beds decorrelated (corr −0.11 to
  0.14, S/M 0 dB)** - a different bed design from the car (mechanism unknown).
* **Scares [C rec, limited]**: one coded sting found by level and video: **jumpScare1 at 2012.35 s**, 16.3 LU over the
  bed (lower bound; gain profile range 5.6 dB = limiter). ≈ 0.3 per 10 min; tension comes from stalker scenes, not
  stings. No quiet run before it (−1.4 LU, 0 s), unlike Ep 1, 3, 4.
* **Footsteps [L]**: onset-detected runs (unverified) median interval 0.48 s, SD 0.03 s; one Ep 1 carpet clip matched at
  NCC ≥ 0.9 (Carpet-01, 0.922 at 273.6 s, one segment); Carpet-03/04 reach 0.83-0.89 (`match_tables/match_R-E2-a.csv`; X-07).

### Ep 3 (R-E3-a; R-E3-b with commentary)

* **Beds [C rec]**: house beds −6 to −10 LU rel., **near mono (corr 0.97-0.99, S/M −18 to −22 dB)**; walking outside
  −6 to −9; text cards −21. Median centroid 188 Hz (110-340).
* **Scares [C rec]** (not limited: best scare ratios of the set): 2339.5 s 30.0 LU, 2372.65 jumpScare1 22.3, 2422.4
  28.2, 2537.5 20.7; plus 1732.2 a face video on a screen (18.4 LU, 0.9 s rise; maybe diegetic). **Median 25.2 LU
  (n 4), 0.9 per 10 min (1.2 with the screen event), all in the last 8 min.** Rises 11-150 ms.
* **Pre-dip [C rec]**: jumpScare1 after a cut: 3.9 s quiet, pre-dip −53.6 LU.
* **Tails**: jumpScare1 4.0 s to −30 dB vs 2.21 s for the clip; the extra is the overlaid glitch/static layer (as in
  Ep 1, 9.9 s). Other stings 3.0-4.7 s to −14..−22 dB (decaying music stings, not room tails).
* **Footsteps**: Ep 1 wood clips at pitch 1.00 in two segments (356.4 s NCC 0.920; 2365.3-2365.7 s NCC 1.000, −8.1 dB rel.) **[C rec]**;
  Grass and Concrete-01 (NCC 0.98-0.998) only inside one run at 2360-2365 s **[L]** (`match_tables/match_R-E3-a.csv`; X-09).

### Ep 4 (R-E4-a; R-E4-b with commentary)

* **Beds [C rec]**: drive −5 LU rel., forest walking −10, tower interior −6 to −9 (radio/computer scenes −0.4 to −2.4,
  speech). **Brighter than Ep 2/3**: median centroid 486 Hz; night-forest presence band −21 dB vs −35 to −44 dB in
  the Ep 2 forest beds (more insect/wind high content).
* **Stereo**: forest beds wide (corr 0.42-0.61, S/M −4 to −6 dB), interiors and car narrow (0.78-0.98).
* **Scares [C rec]**: man at window 2790.8 s (21.1 LU), creature glitch 3624.2 (25.3), jumpScare1 3688.8 (11.5; bed
  before it is loud chase audio), final creature 3723.0 (16.3) and 3755.5 (15.4). **Median 16.3 LU, 0.8 per 10 min,
  in the last 15 min.** Creature stings rise in 0-5 ms (hard cuts), jumpScare1 70 ms.
* **Pre-dip [C rec]**: jumpScare1 4.5 s quiet (−29.3 LU); creature stings 0.8-1.0 s quiet, pre-dip −14 to −31 LU:
  a short cut before the hit is used throughout Ep 4.
* **Tails [C rec]**: jumpScare1 2.17 s vs clip 2.21 s (ratio 0.98): baked, no added reverb. Stings 2.0-3.3 s to
  −25..−30 dB.
* **Footsteps**: Ep 1 carpet clips Carpet-01..04 at +6.1..+7.0 dB rel., NCC 0.93-0.98, 8 hits in 584-2770 s **[C rec]** (Carpet-05 max
  0.844); Concrete-05 once (0.939 at 2784.6 s) **[L]**; no wood clip above 0.70 (`match_tables/match_R-E4-a.csv`; X-08).

### Ep 5 (R-E5-a, R-E5-b: both with commentary)

* Only 4-5 segments are commentary-free: dark rooms with a flashlight, −16 LU rel., centroid about 190 Hz, corr 0.6.
* Ep 1 Concrete step clips matched at NCC ≥ 0.9, pitch 1.00 (n 3: Concrete-03 twice, Concrete-02; all inside 2793.9-2809.3 s, one
  stretch of a commentary recording) **[L]** (`match_tables/steps_R-E5-a.csv`; X-09).
* 52 level-jump candidates were not used as scares: in a commentary recording a jump is as likely the streamer.

### Ep 6 (R-E6-a1..a5: five DVR clips, 2.4-5 min)

* Limited/clipped at 0 dBFS (R§0); integrated −13 to −17 LUFS.
* **Beds [C rec]**: car interior at dusk/night, centroid 225-550 Hz, corr 0.4-0.8. Four of five clips have a real
  codec cutoff at 9.6-13 kHz: balance above 8 kHz unusable.
* **Transients**: thunder with lightning on screen (16.6-26.7 LU, limited), one title-card sting on black (39.1 LU over
  near-silence). No jumpscares in the clips.

## R§3 Scares across episodes

| Ep | Rec | Coded stings | Per 10 min | Ratio LU median [range] | Limited | Quiet before jumpScare1 |
|---|---|---|---|---|---|---|
| 1 | R-E1-a | 3 (+1 repeat) | 3.3 | measured 16.4 [13.3-18.3]; as-played file 26.7 [15.6-36.5]; design-state file 31.8 [21.6-45.3] (F§11) | yes | 5.7 s |
| 2 | R-E2-a | 1 | 0.3 | 16.3 (lower bound) | yes | 0 s |
| 3 | R-E3-a | 4 (+1 screen?) | 0.9 (1.2) | 25.2 [20.7-30.0] | no | 3.9 s |
| 4 | R-E4-a | 5 | 0.8 | 16.3 [11.5-25.3] | no | 4.5 s |

* [C rec] Stings cluster at the end of each episode (Ep 2 ending, Ep 3 last 8 min, Ep 4 last 15 min); Ep 1, the short
  episode, has the highest rate.
* [L] Scare-to-bed 15-30 LU where not limited (as a round summary; the measured range in Ep 3-4 is 11.5-30.0 LU, medians 25.2 / 16.3 [C rec]); the Ep 1 as-played file arithmetic gives 15.6-36.5 LU (design state 21.6-45.3, F§11).
* [C rec] A silent cut of 3.9-5.7 s before jumpScare1 in three of four episodes (Ep 1, 3, 4).
* [C rec] Tails are the clips' own decay (rec/clip 0.98-1.17 for Ep 1 glass/doorbell and Ep 4 jumpScare1). No added
  room reverb was found in any episode.
* Counts include only stings checked on video; ambient events (doorbell, glass, thunder, NPC steps) are not counted.
  One playthrough per episode: rates depend on the player.

## R§4 Footsteps

Method: onsets per 8 s chunk (`audiometrics.detect_onsets`) on walk/run/crouch segments and T16 auto runs, each
matched against the 19 Ep 1 step clips on a pitch grid 0.80-1.20; runs = steps < 1.6 s apart, ≥ 3 steps
(`measure_footsteps.py` → `footsteps.csv`). Matches at NCC 0.6-0.8 are unreliable (they scatter to the pitch-grid edges
0.80/1.20 and add ~5 dB gain spread); the statements below use NCC ≥ 0.9 matches or the T16 match tables.

* **[C] Ep 1 cadence**: walk ≈ 0.75 s, sprint ≈ 0.62 s (T16 step pairs: clusters at 0.619 and 0.747-0.768 s, n 32;
  clip-matched runs median 0.683 s, run SD 0.05 s). Code: 0.74 / 0.60-0.62 s.
* **[C] No pitch randomisation**: every NCC ≥ 0.9 step sits at pitch 1.00 (R-E1-a 27, R-E1-b 6). **the same
  holds in Ep 3 (4 steps, two segments) [C rec] and Ep 5 (3 steps, one stretch) [L]**; no recording shows a step at another pitch with NCC ≥ 0.9.
* **[C] No volume randomisation**: gain SD inside one Ep 1 state 0.13-0.24 dB (the pooled 5 dB SD in `footsteps.csv`
  is the 10.4 dB evening/night step plus weak matches).
* **Level and brightness spread per run** (all steps, clip-independent): Ep 1 level SD 2.0-4.6 dB, centroid SD 40-170 Hz;
  Ep 2 1.0 dB / 8 Hz; Ep 3 2.4 dB / 160 Hz; Ep 4 1.9 dB / 195 Hz; Ep 5 4.9 dB / 550 Hz (commentary). The spread comes
  from switching between a few fixed clips, not from randomised gain.
* **[L] Cadence Ep 2-6** (onset-auto runs, unverified: any periodic transient passes): Ep 2 0.48 s (SD 0.03), Ep 3
  0.93 s (11 runs; slow walking in the house), Ep 4 0.58 s (23 runs), Ep 5 0.63 s (17 runs), Ep 6 0.43-0.78 s (4 runs).
* **Unique-sample estimate**: calibrated on Ep 1 (R-E1-a wood, 26 steps, 5 true clips): MFCC average-linkage
  threshold 1.25 gives 7 clusters (ARI 0.87), 1.5 gives 6 (ARI 0.70); 1.4 is used. The estimator **over-counts by about
  1.2-1.4 x** on real data (codec and bed under the steps); on 6 steps under commentary (R-E1-b) it fails (ARI 0.08).
  Ep 2-6 per-run estimates (4-6 clusters per run) are therefore [S]; the better answer for Ep 2-5 is the clip match
  itself: parts of the Ep 1 library are reused (wood in Ep 3 and carpet 01-04 in Ep 4 [C rec]; grass/concrete in Ep 3, one
  concrete clip in Ep 4, concrete in Ep 5 and one carpet clip in Ep 2 [L]; R§5), and steps that match none of it
  exist in Ep 3/4 (many onsets, few matches), so later episodes add their own sets [L].

## R§5 Cross-episode reuse

| Ep 1 clip | Ep 2 | Ep 3 | Ep 4 | Verdict |
|---|---|---|---|---|
| jumpScare1 | 2012.35 s, NCC 0.967 (null p99 0.056), 1/3-oct r 0.81 | 2372.65 s, NCC 0.940 (null p99 0.058), 100 ms gain profile flat within 1.3 dB, r 0.82 | 3688.83 s, NCC 0.944 (null p99 0.068), r 0.88 | **[C rec] as a series-level statement: the same waveform in three further episodes** (one event in each of three independent recordings, NCC 10-17 × the null p99; per episode it is a single event, so plan §5's two-segment rule is met across recordings, not inside one; Ep 1 reference NCC 0.991; X-28) |
| notif (phone) | NCC 0.972, profile flat 0.9 dB | NCC 0.978 | NCC 0.807 (profile too short) | [C rec] Ep 2, 3; [L] Ep 4 |
| button hover | NCC 0.966 | 0.998 | 1.000 | **[C rec]** same menu UI |
| mm button click | 0.969 | 0.996 | 0.994 | **[C rec]** |
| step clips | Carpet-01 NCC 0.92 (one segment); Carpet-03/04 0.83-0.89 **[L]** | wood NCC 0.92-1.000 in two segments **[C rec]**; Grass/Concrete 0.98-0.998 in one run **[L]** | Carpet-01..04, 0.93-0.98 **[C rec]**; Concrete-05 once 0.94 **[L]**; wood not matched | wood (Ep 3) and carpet (Ep 4) **[C rec]**; Grass and Concrete, dead in Ep 1, appear in Ep 3 (one run), Ep 4 (one hit) and Ep 5 (one stretch) **[L]**. Evidence: `match_tables/` (X-07..X-09) |
| click 3 (generic) | many at 0.70-0.82 | many at 0.70-0.82 | 60+ at 0.85-0.89 | [L] |

Null distribution: the same NCC at 200 random times in the same recording (seeded); the reuse NCCs are 10-17 x the
99th percentile. The spectral correlation (0.81-0.88 under the 14 kHz codec cutoff) is lower than the NCC because the
bed adds energy where the clip is weak. All reuse plays at pitch 1.00. The gain profile range of 5.6 dB in R-E2-a and
7.6 dB in R-E4-a: in R-E2-a the limiter; in R-E4-a probably the loud bed under the quiet second half of the clip [L].

## R§6 What the recordings cannot tell

* Absolute levels: every upload is normalised or limited; only Ep 1 has a file reference (R§1).
* True peaks and transient shapes in R-E1-a, R-E2-a and R-E6 (limiters); content above ~14 kHz in quiet passages and
  above 9.6-13 kHz in R-E6.
* Mechanisms in Ep 2-6 (mixer groups, ducking, distance curves, randomisation, which script triggers a reused clip):
  only the result is heard. Example: the decorrelated Ep 2 motel bed could be two panned mono sources or one stereo file.
* 3D attenuation: listener distances are unknown, so 3D one-shot levels (doorbell, glass) bound the file volume only
  from below.
* Commentary recordings (R-E1-b, R-E2-b..R-E5-b) give menu/UI levels, coded level steps and steps in quiet stretches;
  their bed and scare statistics are contaminated.
* Player-dependent timing: scare rates and cadences come from one playthrough per episode.

## R§7 Not done / open

* R-E1-b night bed +2.1 dB against its chain offset (R§1).
* Ep 2 "figure at the door" (2040-2079 s) was not measured as a scare (gradual, no single onset).
* Ep 5 scares (commentary in both recordings).
* Unique-sample counts for Ep 2-6 stay [S] (R§4); a per-episode clip library would be needed.
* Step cadence in Ep 2-6 rests on unverified onset runs [L].
