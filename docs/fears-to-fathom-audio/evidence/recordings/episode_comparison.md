# Per-episode comparison of the audio, Episodes 1-6 (T18, key RX)

Written 2026-12-06 by T18 (OPUS). Episode numbering as in `evidence/public/episodes.md` (Steam release order):
1 Home Alone (2021), 2 Norwood Hitchhike (2022), 3 Carson House (2023), 4 Ironbark Lookout (2023), 5 Woodbury Getaway
(2024), 6 [Together]: Scratch Creek (2026, online co-op).

**Inputs.** Recordings: `findings_recordings.md` (R§0-R§7), `measurements.csv`, `scares.csv`, `footsteps.csv`,
`reuse.csv`, `ltas_by_location.csv`, `segments.csv`, `events.csv`, `segmentation_notes.md`, `sources.md`,
`recordings_log.csv`. Public: `findings_public.md` (P§), `credibility.md`, `claims.md` (P-C-nn), `dev_statements.md`
(D-nn), `episodes.md`. Ep 1 baseline: `../files/findings_assets.md` (F§), `../code/findings_code.md` (K§),
`../code/mic_system.md` (M§). K§n here always means the summary `findings_code.md`; `scripts_analysis.md` would be KS§n (T22, X-04). T22 revised the footstep-reuse labels (X-07..X-09), the Ep 3 median (X-45), the composer wording (X-31) and RX§6's dubbing cell (X-30).

**New in T18** (scripts in `tools/recordings/`, no game data inside; recordings and clips stay in `WORK`):
- `compare_episodes.py` → `episode_comparison.csv` (36 rows): bed segments grouped by environment
  (vehicle / indoor / outdoor / text card) per episode; speech-likeness of the dialogue spans vs the clean bed spans
  of the same recording (T17 per-second speech features); scare and footstep summaries.
- `compare_bed_reuse.py` → `episode_bed_reuse.csv`: are the Ep 1 menu drone, evening bed (INSOMNIA), night bed
  (darkScene) and ending music in Ep 2, 3, 4, 6? Sliding NCC over the whole recording, time-reversed excerpt as the
  null; plus a menu-span pass with 12 evenly spaced excerpts. R-E1-a is the positive control.
- `compare_ui_reuse.py` → `episode_ui_reuse.csv`: `notif`, `button hover`, `mm button click`, `jumpScare1` searched
  in Ep 5 (R-E5-a/b) and Ep 6 (R-E6-a1..a5), same null.
- Video frames read by T18 (contact sheets made locally from `video_lowres.mp4`, not committed): the in-game
  credits of Ep 2 (R-E2-a 1900-1990 s and the menu Credits page), Ep 3 (2200-2280 s) and Ep 4 (3540-3763 s); the
  mic-meter scenes of Ep 2 (1810-2010 s), Ep 3 (2080-2140 s), Ep 4 (3540-3763 s) and Ep 5 (3600-4160 s); Ep 6 R-E6-a2
  and R-E6-a5 (99-105 s); R-E5-b 8236-8242 s. Credits are cited by role; personal names are given only where a
  public claim already names them (P-C-30). No dialogue or subtitle text is transcribed.

**Labels** (plan §5): **[C]** confirmed in the Ep 1 files/code (v1.1.2) or first-party text; **[C rec]** measured
in at least two recording segments (or seen in the video and measured), mechanism unknown; **[L]** likely;
**[S]** speculation. Ep 1 file/code facts are never extended to Ep 2-6: a mechanism there is at most [L].
Levels from recordings are differences inside one recording (LU, dB), never game levels (R§0, R§6).
Nobody listened: every "voice", "music" or "silence" below is a measurement or a picture, not a hearing.

---

## RX§1 What could be compared

| Ep | Recording(s) used | Clean? | Limiter | File truth | What the comparison can rest on |
|---|---|---|---|---|---|
| 1 | R-E1-a (9 min, no commentary); R-E1-b (commentary) | yes | **yes**, −10 dBFS (R§0) | **yes** (files + code) | everything; peaks in R-E1-a are lower bounds |
| 2 | R-E2-a (35 min, no commentary); R-E2-b (commentary) | yes | **yes**, −10 dBFS (R§0) | no | beds, stereo, spectrum, reuse, one scare (lower bound) |
| 3 | R-E3-a (42 min, no commentary); R-E3-b (commentary) | yes | no | no | best scare data of the set; beds, reuse |
| 4 | R-E4-a (63 min, no commentary); R-E4-b (commentary) | yes | no | no | beds, scares, reuse, credits |
| 5 | R-E5-a (facecam commentary), R-E5-b (commentary) | **no** | n/k | no | 3 commentary-free bed segments (76 s), clip matches, video frames; **no scare or bed statistics** |
| 6 | R-E6-a1..a5 (5 DVR clips, 21 min, start of the episode only) | partly (co-op talk possible) | **yes**, clipped at 0 dBFS | no | car beds (79 s clean), transients, clip matches, frames; 4 of 5 clips cut off at 9.6-13 kHz |

One playthrough per episode: rates (scares per 10 min, cadence) depend on the player. No Ep 2-6 build was examined,
so no engine, mixer, clip list, threshold or 3D setting is known for Ep 2-6 (P§1, R§6).

---

## RX§2 Bed character

Bed = commentary-free, non-menu segments ≥ 8-20 s with a stable level (`measurements.csv`, `usable_for = bed`,
speech share < 0.1); grouped by `compare_episodes.py`. *rel* = integrated loudness relative to the whole recording;
*bass − mid* = band_db_bass (60-250 Hz) − band_db_mid (500-2000 Hz).
Grouping note (X-41): R§2 pools every commentary-free non-menu segment ≥ 8 s of an episode (e.g. Ep 2: 34 segments, median centroid
116 Hz; Ep 3: 188 Hz; Ep 4: 486 Hz). This table uses only `usable_for = bed` segments, split by environment, so its n and medians
differ (Ep 2: 22 segments; Ep 3: 139 / 133 Hz; Ep 4: 405 / 457 Hz). Both are right for their grouping.

| Ep | Beds measured (n, s) | Level rel. to own scenes | Centroid (median) | Stereo width | Bass − mid | Layering | Label, evidence |
|---|---|---|---|---|---|---|---|
| 1 | 10 segs, 155 s (R-E1-a) | evening walking −4 to +2 LU; night quiet −27.5 / −31.2 LU: **the widest in-episode bed range of the set (33 LU)**. Files: evening 0.05 ↔ 0.2 (+12 dB), night 0.02 ↔ 0.1 (+14 dB) as instant steps, both reproduced to 0.1 dB in R-E1-a | 206 Hz indoor (100-550); files: INSOMNIA 175 Hz, darkScene 198 Hz, 86-88 % of energy below 250 Hz | evening 0.75-0.95 (narrow INSOMNIA, corr 0.84 in the file); night 0.13-0.6 (darkScene corr 0.30 in the file) | +12.1 dB | 2D stereo drone bed + 3D fridge room tone + 3D props/cars; night adds a once-only near-2D drone for 82 s; at most 4-8 sources at once | [C] files/code (F§11-F§13, K§3); recording check [C] (R§1, R§2) |
| 2 | 22 segs, 784 s | car loudest (−3 to −4 LU in motion), motel room +1 to +2 LU, motel night −7 LU, forest road −10 to −14 LU | **74 Hz motel, 106 Hz car, 114 Hz outside**: the darkest beds of the series (median 116 Hz over 34 segments, R§2) | **motel decorrelated (corr 0.00, S/M 0 dB, n 8)**; car correlated (0.96, S/M −10.7 dB) | +11 to +16 dB | unknown; a player reports two looping beds on the long road walk (P-C-31) | [C rec] (R§2; `episode_comparison.csv`); layering [S] |
| 3 | 11 segs, 307 s | house −2 to −12 LU, outside −9 to +1 LU, black text cards −21 LU (the quietest card bed of the set) | 139 Hz indoor, 133 Hz outdoor | **near mono indoors and out (corr 0.98-0.99, S/M −19 to −21 dB)**; wide only in the final hide and its text cards (corr 0.21 / 0.33) | +14.5 to +19.8 dB | unknown | [C rec] (R§2, `episode_comparison.csv`) |
| 4 | 15 segs, 443 s | drive −5 LU, forest −10 to −17.5 LU, tower interior −7 to −19 LU (one dark-cabin hide bed +4.5 LU; radio/computer scenes −0.4 to −2.4 LU) | **405 Hz indoor, 457 Hz outdoor**, 205 Hz car: the brightest beds of the set; night-forest presence band −21 dB vs −35 to −44 dB in Ep 2 forest beds | forest/tower 0.58-0.63 (S/M −6 dB); car 0.96 | +4.7 to +7.9 dB (car +9.4) | unknown | [C rec] (R§2, `episode_comparison.csv`) |
| 5 | 3 segs, 76 s (R-E5-a, dark rooms with flashlight, the only commentary-free stretch) | −17 LU (relative to a commentary recording: not comparable) | 178 Hz | 0.64 (S/M −6.6 dB) | +10.6 dB | unknown | [S]: one recording, 76 s, commentary around it |
| 6 | 4 segs, 79 s (R-E6-a1, a2; car at dusk/night) | −0.6 to −1.8 LU (one −23.8 LU quiet stretch) | 286 Hz (225-410) | 0.28-0.83 (median 0.64) | +7.0 dB | car engine and road under the cabin; thunder one-shots | [C rec] (two clips), spectrum above 8 kHz unusable (codec cutoff) |

Reading across [C rec unless marked]:
- **Every episode keeps a low, steady bed under the scene**: median LRA per bed group 1.4-5.4 LU in all six
  (single segments 0.3-7.5 LU); centroids stay under 500 Hz in every bed group; bass exceeds mid by 5-20 dB everywhere.
- **Ep 1-3 are dark (centroid 66-206 Hz, bass − mid 11-20 dB); Ep 4 and Ep 6 are brighter (centroid 205-460 Hz,
  bass − mid 5-9 dB)** with more insect/wind content in the 4-8 kHz band (Ep 4 night forest) [C rec]. Ep 5 sits
  between (178 Hz) [S].
- **Stereo width is a per-episode choice, not a constant**: wide night beds (Ep 1), decorrelated motel (Ep 2), near
  mono house (Ep 3), medium (Ep 4, 6). The only constant is that **car interiors are near mono** (corr 0.96 in Ep 2
  and Ep 4) [C rec, two episodes].
- **The Ep 1 beds are not reused**: INSOMNIA and darkScene, found in R-E1-a at NCC 0.989 / 0.945, score at the
  null level in Ep 2, 3, 4 and 6 (best 0.12-0.39 vs reversed 0.10-0.41; `episode_bed_reuse.csv`) [C rec, negative
  with a working positive control]. Each later episode has its own beds; the Ep 3 and Ep 4 credits name an
  "ambience/sfx" contributor (frames, RX§7).

## RX§3 Indoor vs outdoor (and car) beds

| Ep | Indoor | Outdoor | Car | Difference | Label |
|---|---|---|---|---|---|
| 1 | house only: evening 0.05/0.2, night 0.02/0.1, steps at the bedroom doors (files) | none walkable outside the house (porch only) | car sounds only as 3D pass-bys | the indoor contrast is **level** (12-14 dB steps), not location | [C] (K§3, F§11) |
| 2 | motel: 74 Hz, corr 0.00, −7 to +2 LU | forest road: 114 Hz, corr 0.65, −14 LU | 106 Hz, corr 0.96, −3 to −15 LU | outdoor is **quieter and narrower** than the motel; the motel is the widest bed of the series | [C rec] |
| 3 | house: 139 Hz, corr 0.98, −8 LU (median) | street: 133 Hz, corr 0.99, −2 LU (median) | — | outdoor is **louder** than indoor by ~6 LU; same narrow image both | [C rec] |
| 4 | tower/diner: 405 Hz, corr 0.63, −11 LU | forest: 457 Hz, corr 0.58, −12 LU | 205 Hz, corr 0.96, −5 LU | indoor ≈ outdoor in level and width; car darker and narrower | [C rec] |
| 5 | dark rooms 178 Hz (n 3) | not measurable (commentary) | not measurable | — | [S] |
| 6 | not in the clips (gas-station shop under talk) | not measurable (talk) | 286 Hz, corr 0.64 | — | [C rec] car only |

No rule holds across episodes for indoor vs outdoor (louder in Ep 3, quieter in Ep 2, equal in Ep 4) [C rec]. The
one repeated pattern is the **car as the loudest, most correlated bed** of its episode (Ep 2, Ep 4; Ep 6 car at
−0.6 to −1.8 LU rel.) [C rec].

## RX§4 Footsteps

| Ep | Surfaces heard (clip match) | Cadence | Reuse of the Ep 1 library | Randomisation | Label, evidence |
|---|---|---|---|---|---|
| 1 | wood (5 clips) and carpet (5); grass and concrete sets present but dead (no collider uses them) | walk 0.74 s, sprint 0.60-0.62 s, crouch 1.24 s (code); recording clusters 0.62 / 0.75 s | — | none: pitch 1.00, gain SD 0.13-0.24 dB inside a state | [C] (K§2, R§1, R§4) |
| 2 | one carpet clip (Carpet-01, NCC 0.92, one segment at 273.6 s); Carpet-03/04 0.83-0.89; wood weak | onset runs 0.48 s median (n 9, SD 0.03): faster than any Ep 1 gait | [L] one carpet clip; the onset runs do not match the Ep 1 clips | not measurable | [L] reuse, [S] cadence (unverified onset runs) |
| 3 | wood (NCC 0.92-1.000, two segments); grass, concrete (0.98-0.998, one run at 2360-2365 s) | onset runs 0.93 s median (n 11; slow walking in the house) | **[C rec]** wood; **[L]** grass + concrete | pitch 1.00 at NCC ≥ 0.9 (n 4) | [C rec] wood, [L] grass/concrete (R§4, R§5, `match_tables/`) |
| 4 | carpet (Carpet-01..04, NCC 0.93-0.98, 8 hits); concrete (Concrete-05 once, 0.94); wood not matched (max 0.69) | onset runs 0.58 s median (n 23, IQR 0.48-0.70) | **[C rec]** carpet 01-04; **[L]** concrete | pitch 1.00 at NCC ≥ 0.9 | [C rec] carpet, [L] concrete (R§4, R§5, `match_tables/`) |
| 5 | concrete (NCC ≥ 0.9, n 3, one stretch at 2794-2809 s), wood (weak) | onset runs 0.63 s median (n 17) | [L] concrete (one stretch, commentary recording) | pitch 1.00 (n 3) | [L] concrete; rest [S] |
| 6 | wood (3 weak matches, pitch scattered 0.93-1.20: unreliable) | 0.43-0.78 s (n 4) | not shown | not measurable | [S] |

- **Parts of the Ep 1 step library are reused at pitch 1.00**: wood in Ep 3 and carpet 01-04 in Ep 4 [C rec]; the grass and
  concrete sets that are dead in Ep 1 show up in Ep 3 (one run), Ep 4 (one hit) and Ep 5 (one stretch) [L].
- No recording shows a step at another pitch with NCC ≥ 0.9 (R§4): **no pitch randomisation in Ep 1, 3, 5** ([C] Ep 1,
  [C rec] Ep 3, [L] Ep 5). Whether Ep 2-6 randomise volume is not measurable.
- Later episodes add steps that match no Ep 1 clip (many onsets, few matches in Ep 3/4) [L]; their sample counts
  stay [S] (R§4: the MFCC estimator over-counts 1.2-1.4×).
- Cadence comparisons for Ep 2-6 rest on unverified onset runs [L at best]; the Ep 1 two-steps-per-bob rule is not
  extended.

## RX§5 Scares

Coded stings checked on video only (thunder, doorbell, glass, NPC steps not counted). Ratio = max momentary in
[t0, t0 + 3 s] − median short-term bed in [t0 − 30, t0 − 2 s] (plan §4). Lower bounds where limited.

| Ep | Stings (rec) | Per 10 min | Position | Ratio LU, median [range] | Rise | Quiet/cut before | Tails | jumpScare1 | Label |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 3 (+1 repeat), R-E1-a | **3.3** | from 61 % of the run | measured 16.4 [13.3-18.3] (limited); **as-played file arithmetic 26.7 [15.6-36.5]** (bed as present in R-E1-a); design-state file arithmetic F§11: +31.8 / +21.6 / +45.3, i.e. exit door +45 LU over the bed it cut | stings 9-14 ms; jumpScare1 120 ms (glitch layer first) | **5.7 s digital silence** before jumpScare1 (beds stopped by code ≥ 3 s before); others land on the bed (−0.9 / −1.2 LU) | clip's own decay (rec/clip 1.12-1.17); no added reverb | exit-door sting, 2D, with glitch, then quit | [C] (F§11, K§4, R§1, R§3) |
| 2 | 1, R-E2-a | 0.3 | at 97 % (ending) | 16.3 (lower bound) | 106 ms | **none** (pre-dip −1.4 LU, 0 s) | jumpScare1 2.3 s to −8 dB (limited) | ending figure close-up, NCC 0.967 | [C rec] reuse; ratio [L] (limited) |
| 3 | 4 (+1 screen video), R-E3-a | 0.9 (1.2) | all in the last 8 min (from 92 %) | **25.2 [20.7-30.0]** (not limited: best data of the set) | 11-150 ms (median 51) | jumpScare1 after a **3.9 s quiet cut** (−53.6 LU); other stings 0 s | jumpScare1 4.0 s (clip 2.21 s + overlaid glitch/static, as in Ep 1); stings 3.0-4.7 s to −14..−22 dB | NCC 0.940 | [C rec] |
| 4 | 5, R-E4-a | 0.8 | from 74 %, last 15 min | 16.3 [11.5-25.3] | **creature stings 0-5 ms (hard cuts)**; jumpScare1 70 ms | **4 of 5 after a quiet cut**: jumpScare1 4.5 s (−29.3 LU), creature stings 0.8-1.0 s (−14 to −31 LU) | jumpScare1 2.17 s vs clip 2.21 s (0.98): baked, no added reverb | NCC 0.944 | [C rec] |
| 5 | not measured (commentary) | — | — | — | — | — | — | not found in R-E5-a/b (best 0.12-0.14, null level; a miss under commentary is weak evidence) | not comparable |
| 6 | none in the clips (start of the episode) | 0 in 21 min of clips | — | thunder 16.6-26.7 LU (limited); one title-card sting on black 39.1 LU over near-silence | thunder 26-940 ms | title-card sting after 1.6 s near-silence (−37.7 LU) | — | not found in the five clips | [C rec] for the clips only |

Across the series [C rec unless marked]:
- **Stings are scarce and back-loaded**: 0.3-0.9 per 10 min in Ep 2-4 (3.3 in the 9-min Ep 1), and in Ep 2-4 they sit in
  the last 3-26 % of the run. Tension in the long middle stretches is carried by beds, stalker scenes and the mic
  hides, not by stings.
- **Scare-to-bed 11-30 LU where not limited** (Ep 3, Ep 4: 11.5-30.0 LU, medians 25.2 / 16.3; the round "15-30 LU" is [L], review A-02); Ep 1 as-played file arithmetic
  15.6-36.5 LU, design state 21.6-45.3 LU (45 LU at the exit door after the cut; F§11) [C Ep 1, C rec Ep 3-4].
- **A silent cut before the big hit is the house style from Ep 1 on**: 3.9-5.7 s before jumpScare1 in Ep 1, 3, 4; Ep 4
  adds sub-second cuts before every creature sting. Ep 2 is the exception (no cut) [C rec].
- **Tails are the clips' own decay**: rec/clip 0.98-1.17 (Ep 1 glass/doorbell, Ep 4 jumpScare1); no room reverb
  added in any episode [C Ep 1 (no reverb zones/filters), C rec Ep 4].
- **The same jumpScare1 waveform closes or nearly closes Ep 1, 2, 3 and 4** at pitch 1.00 (NCC 0.94-0.99, null p99
  ≤ 0.07; `reuse.csv`) [C rec as a series-level statement: one event per episode in three independent recordings, X-28]. It was not found in Ep 5 (commentary) or the Ep 6 clips (no scare in them).
- Attacks get harder over time: Ep 1 stings 9-14 ms, Ep 4 creature stings 0-5 ms [C rec, two episodes].

## RX§6 Voice

| Ep | What is there | Measured speech-likeness (dialogue spans vs clean beds; `episode_comparison.csv`) | Credits (video) | Steam "Full Audio" | Label |
|---|---|---|---|---|---|
| 1 | **no speech audio**: story as on-screen text; only non-verbal player vocalisations (hmm/hah, burp, scared breath, chewing); TV video tracks and 8 kHz radio clips unchecked for speech | no dialogue spans; beds 0.0 % | (menu credits not read) | English (1 language) | [C] (K§5, F§12) |
| 2 | NPC dialogue in **pixel-font text boxes with reply choices** (clerk, hitchhiker, stranger at the door) | **0.0-0.5 % of seconds speech-flagged in the clerk, hitchhiker and stranger spans** (555 s; false-positive rate on R-E1-a 3.7 %); voiced+moving 2-5 % | end credits list radio music, ending music, special thanks; **no voice role**; menu Credits page lists radio tracks, music/SFX and 3D attributions, no voice section | 6 languages | **[C rec] NPC dialogue is unvoiced** (3 spans + credits); the dubbing claim is not checkable (no voice track exists to dub in the measured spans; RX§15 conflict 1) |
| 3 | text-box NPC dialogue (laundromat, store, door) and on-screen TV/computer videos | laundromat 13.8 %, store 4.1 %, door 2.5 %; total 4.6 % vs 0.7 % in beds; TV spans 0-4 % | **one voice role, for an in-game TV cooking show**; plus "ambience/sfx assist", "TV animations", "narrative assist" | 6 languages | [L] one voiced video; NPC dialogue voicing [S] (low, mixed signal) |
| 4 | text-box NPC dialogue, **radio contact scenes**, in-game training videos and an interview video | **training-video span 35 %** (commentary reference 44 %); tower radio spans 1-5 % except one 120 s span at 21.7 %; diner/hiker 3 %; most radio spans have a **mid-band centroid 1.08-1.36 kHz** vs 200-460 Hz beds | **three voice roles**: one character, an interview video, an employee-training video | 9 languages | **[C rec] voiced videos** (credits + 35 % span); radio voice [L] (credit for a character + mid-band content + one 22 % span); NPC text boxes [S] |
| 5 | not measurable: facecam commentary over all of R-E5-a except about 85 s (speech flag 46 % of dialogue-span seconds) | — | not read | 8 languages | [S]: a blocked press snippet names streamers as cast (P-C-40) |
| 6 | **subtitled dialogue lines with a speaker-name prefix**; a red mic icon on the HUD (co-op voice) | dialogue spans 13-14 % speech-flagged (R-E6-a2, a5; 372 s) vs 0 % in clean car beds | not in the clips | 8 languages | [C rec] speech present in two clips; **whether it is NPC voice-over or the co-op partner's proximity chat cannot be separated** [S] |

- Voice grows from none (Ep 1) to text-only NPCs (Ep 2) to voiced **screens** (TV show Ep 3, training and interview
  videos Ep 4) and probably voiced radio (Ep 4) [C rec/L]. In-person NPC dialogue in Ep 2-4 stays in text boxes in
  the measured spans [C rec Ep 2, S Ep 3-4].
- The player character never speaks aloud in any measured recording; story narration stays on-screen serif text in
  every episode seen (Ep 1-4 frames, Ep 6 frames) [C Ep 1, C rec Ep 2-4, 6].
- Dubbing ("Full Audio" in 6-9 languages, Ep 2-6) cannot be checked: every recording is in English, and Ep 2 shows no
  voiced NPC lines to dub. The ticks may cover only the voiced videos/radio, or be a store-form artefact [S].
- Voice processing: the Ep 4 radio spans' 1.1-1.4 kHz centroid fits a band-limited radio voice or radio static, as the
  Ep 1 radio files carry a baked 8 kHz telephone band (F§12) [S for Ep 4].

## RX§7 Music

| Ep | Menu | In-world (radio, TV, dream) | Endings/credits | Sources credited | Label |
|---|---|---|---|---|---|
| 1 | `Drone Fluttering Madness`, 2D 0.35, cut at scene load; menu at 0 LU rel. | radio: 2 band-limited 8 kHz clips then the song "Gloomy Sunday" (3D, looped); TV video tracks | `ending music placeholder` 0.7, ending at +2.9 LU rel.; ends with `Application.Quit()` | clip names: YouTube rip, Freesound, library, a public song, "placeholder" (F§15) | [C] (K§6-K§7, F§15) |
| 2 | **the Ep 1 menu drone** (3 consecutive excerpts NCC 0.90-0.91 at lags that advance with the clip; reversed null 0.38) at −3.1 LU rel. | radio songs: credits list **"music on radio", three tracks by two artists, one of them "Neb"** | "ending credits music" (one credited artist); credits at +3.8 LU rel. | menu Credits page: "In-Game Radio Tracks", "Music / SFX Attributions" (freesound.org users, an instrumental version, Sonniss GDC Game Audio Bundle), "3D Assets Attributions" | menu reuse **[C rec]** (`episode_bed_reuse.csv`); credits [C rec] (frames) |
| 3 | **the Ep 1 menu drone again** (NCC 0.987 at 2271 s in the menu after the credits; 0.77 in the opening menu) at −12.9 LU rel. | "dream sequence music": one Neb track | "ending credits music": **the same credited artist as Ep 2**; credits at +1.7 LU rel. | "ambience/sfx assist" credit; Music/SFX attributions: Freesound users + Sonniss GDC bundle | [C rec] |
| 4 | **a different menu track** (Ep 1 drone best 0.32, null 0.19) at −11.6 LU rel. | "RV radio music": three Neb tracks; "tower radio music": another artist; players: lyrical radio that a click switches off (P-C-29) | "ending credits music": **the same artist as Ep 2 and 3**; credits at +4.6 LU rel. | "ambience/sfx" credit (the same contributor as Ep 3's "ambience/sfx assist") | [C rec] menu change; credits [C rec] (frames) |
| 5 | not measured | not measured | credits music praised by players (P-C-33) | not read | [S] |
| 6 | not in the clips | car scenes: no song found in the measured clips | not in the clips | not read | not comparable |

- **Credits/ending music is louder than every bed in every clean longplay** (+1.7 to +4.6 LU above the
  recording's integrated level; beds sit at −2 to −31 LU) [C rec, Ep 1-4]. It is not the loudest stretch of a run: in each run a
  scare segment is louder (`measurements.csv` `lufs_i_rel_rec`: R-E1-a +6.6 / +6.2, R-E2-a +7.0, R-E3-a +11.8 / +9.8; in R-E4-a a
  tower interior at +6.0). Corrected in T26 (review A-06; the earlier wording said "the loudest stretch").
- **No score system in Ep 1** [C]; in Ep 2-4 the credits name only radio, dream-sequence and ending tracks, never a
  composer or a gameplay score [C rec, frames]. The Wikipedia composer claim (P-C-36) is **not supported** by any in-game
  credit read here (RX§15 conflict 3). It is not contradicted either: the credited ending-music artist appears under a one-word
  handle, whether that is the same person is unknown, and the Ep 1 credits were not read. P-C-36 stays [S].
- Diegetic radio songs are a constant from Ep 1 (radio song) through Ep 2 and Ep 4 (credited radio tracks) [C Ep 1,
  C rec Ep 2, 4]. The player "neb" attribution for Ep 2 (P-C-30) is supported by the in-game credit [C rec, frame]; the
  second artist named by another player is not checked.
- The ending-music clip of Ep 1 could not be found in R-E1-a by `compare_bed_reuse.py` (positive control failed,
  best 0.33): the test is **inconclusive** for later episodes; the credits show a named ending-credits artist from
  Ep 2 on [C rec].

## RX§8 Microphone mechanic and meter

| Ep | Where the mic is used | Meter | Achievement | Threshold | Label, evidence |
|---|---|---|---|---|---|
| 1 | one event: crouched at the big ground-floor window 3 m from the front door, figure on screen, one frame with a peak > −10 dBFS → stare, sting, `ach_02` | **none shown** (a Slider exists in code but is never activated) | "Loud" / "Alert NPCs", 12.1 % | peak > −10 dBFS in a 2.9 ms window, once per frame (M§3, M§5) | [C] (M§3, P092) |
| 2 | **closet hide** at the motel while the intruder searches (frames 1830-1870 s); door scene with reply choices before it | **vertical bar at the right screen edge with a mic icon at its foot** (frames) | none named | unknown | [C rec] frames (two scenes, T16 "mic UI/mic bar" 1800-2040 s) + P-C-15/16 [L] |
| 3 | door hide and the final hide (2080-2140 s, 2440-2545 s) | the same vertical right-edge bar with mic icon (frames) | none named | unknown; a player says it can read maxed without mic input (P-C-18) [S] | [C rec] frames (two hide scenes) |
| 4 | dark-tower hides (2070 s, 3270 s) and the final chase/caught sequences (frames 3600-3760 s) | the same bar; **fills yellow near the top** (frames) | none named | unknown | [C rec] frames (three scenes) + P-C-20 |
| 5 | basement and dark-room hides (T16 "mic bar" 2700 s, 3600-4166 s); window event "Alert the hiker" | right-side meter (players, visual report; not visible in the T18 frame sample) | **"Loud" / "Alert the hiker"** | unknown | [L] meter (P-C-22 + T16 labels); [C] achievement (P093) |
| 6 | **proximity voice chat** between the two players; **red mic icon at the bottom-left** of the HUD in the R-E6-a2/a5 frames | voice-chat icon, not a level bar (in the clips) | — | unknown | [C] feature (D-03); [C rec] icon (frames); single-player mic hides unknown |

- **The mic is a hiding-and-noticing input in every episode**; from Ep 2 it gets a visible **vertical level bar on
  the right edge** that keeps one design through Ep 4 (frames) and probably Ep 5 [C rec Ep 2-4, L Ep 5]. Ep 1's meter
  exists in code; its Slider is inactive and no code activates it [C], so it is never shown [L] (M§1; T26, review A-11).
- **The "be heard at a window" event repeats**: Ep 1 "Loud" / "Alert NPCs" and Ep 5 "Loud" / "Alert the hiker" [C
  as achievement names (P092, P093); L as one design].
- Ep 6 turns the mic into **voice chat between players** (D-03, P-C-44); whether the mic still gates NPC reactions
  is not shown in the clips [S].
- Only Ep 1 has a number (−10 dBFS peak). The Ep 2-6 thresholds, smoothing and device choice are unknown; Ep 1 code
  is not extended (P§8).

## RX§9 UI and phone sounds

| Clip (Ep 1) | Ep 2 | Ep 3 | Ep 4 | Ep 5 | Ep 6 | Evidence |
|---|---|---|---|---|---|---|
| `notif` (phone message, 3.25 s) | NCC 0.972 [C rec] | 0.978 [C rec] | 0.807 [L] | **0.991 in R-E5-b at 8239.6 s, on screen: an in-game phone notification** (null 0.51); R-E5-a 0.77 | **0.861 in R-E6-a5 at 101.4 s, on screen: a phone message pop-up** (null 0.37) | `reuse.csv`, `episode_ui_reuse.csv`, frames |
| `button hover` | 0.966 | 0.998 | 1.000 | inconclusive | inconclusive | `reuse.csv`; T18 search: the clip is 0.06 s, its reversed copy scores 0.79-0.95 even in R-E1-a, so the whole-file search cannot decide |
| `mm button click` | 0.969 | 0.996 | 0.994 | inconclusive | inconclusive | as above |
| menu drone | reused | reused | not reused | — | — | RX§7 |

- **The same phone notification tone runs from Ep 1 to Ep 6** (Ep 2-3 [C rec]; Ep 4, 5, 6 [L]: one strong match each,
  Ep 5 and 6 aligned with an on-screen notification) and the same menu hover/click sounds from Ep 1 to Ep 4 [C rec].
  The phone is a fixed part of the series' sound, alongside the phone UI on screen (frames, all episodes).
- Ep 6's notification match is the only Ep 1 clip found in the Ep 6 clips; the code-base refactor (D-10) did not
  replace it [L].

## RX§10 Technical

| Ep | Engine / audio stack | Settings | Recording limits | Label |
|---|---|---|---|---|
| 1 | Unity 2018.4.14f1, built-in audio, no mixer, no filters, no reverb zones, no spatializer, 2D/3D by spatialBlend, Logarithmic rolloff, 32 real voices; one listener per rig camera | no settings menu, no volume control; ESC/phone do not pause audio | R-E1-a limited at −10 dBFS | [C] (F§9, F§2, K§8) |
| 2 | "Made with Unity" (itch); version, mixer, middleware unknown | main menu: Episodes, Discord, **Graphics Settings**, Credits, Exit (frame): no audio entry | R-E2-a limited at −10 dBFS | engine [C] (D-08); no audio menu entry [C rec] (frame, one recording) + P-C-25 [L] |
| 3 | as Ep 2 | main menu has an **Options** entry (frame); contents not seen; players: no audio adjustment (P-C-55) | clean | [L] no audio settings |
| 4 | as Ep 2; gamma calibration screen (visual report §9) | players: no separate music/ambience/effects control (P-C-26) | clean | [L] |
| 5 | as Ep 2 | unknown | commentary | [S] |
| 6 | not stated; **code base refactored after release** (D-10); online co-op with proximity voice chat | lobby chat patched (D-09) | limited/clipped at 0 dBFS; codec cutoff 9.6-13 kHz | [C] text; rest unknown |

What the recordings say about the stack of Ep 2-6, labelled [L] at best: the reused clips play at pitch 1.00 with flat
100 ms gain profiles (Ep 3 jumpScare1 within 1.3 dB, Ep 2/3 notif within 0.9 dB; `reuse.csv`), i.e. as fixed
one-shots without run-time pitch, filter or dynamic processing; tails equal the clip's (no added reverb in Ep 4).
Whether that is still Unity's built-in path, a mixer without effects, or middleware cannot be told from the output.
Absolute levels and true peaks cannot be compared across episodes (R§0, R§6).

## RX§11 Ep 6 co-op and proximity voice chat

- First-party: "Proximity Voice Chat" and "Player voice activity", 2-player online co-op only; lobby chat fixed in the
  2026-06-14 patch; singleplayer planned (D-03, D-09, D-11) [C].
- Clips: a red mic icon at the bottom-left of the HUD (frames R-E6-a2, a5); subtitled dialogue lines with a
  speaker-name prefix; speech-like audio in 13-14 % of the dialogue seconds and none in the clean car beds (R-E6-a2,
  a5) [C rec]. **Whether any of it is the partner's chat** (proximity-attenuated voice in the game mix) or NPC
  voice-over **cannot be decided** from a DVR capture: there is no clean reference of either, and distance to the
  partner is unknown [S].
- Not measurable: proximity attenuation curve, chat codec/band-limit, whether chat is spatialised or 2D, whether chat
  ducks the game. Visual report §9 notes "to Speak" hints and speech icons over heads (frames, not audio).

---

## RX§12 Evolution across the series

Ep 1 is a small, static house mix: two dark 2D drone beds that switch level in hard 12-14 dB steps at the bedroom doors,
mono points for props, dry body sounds in the head, no voiced narration or dialogue, no score, three coded stings, and a coded silence before
the final jumpscare that ends the game [C]. Ep 2 opens the world (car, forest road, motel) and adds the things that stay:
the car bed, text-box NPCs, the mic hide with a visible right-edge meter, credited radio songs and a credited ending
song, while still reusing the Ep 1 menu drone, phone tone, menu clicks and jumpScare1 [C rec]. Ep 3 returns to a house
with near-mono beds, reuses Ep 1 wood steps (and, in one outdoor run, the grass and concrete sets [L]), keeps the menu drone, gets its first voiced
screen content (a TV show) and the clearest scare data of the set: four late stings at 20.7-30.0 LU, one after a 3.9 s
cut [C rec]. Ep 4 is the largest change in sound: brighter, wider forest and tower beds (centroid ~400-460 Hz vs
70-210 Hz before), a new menu track, credited ambience/SFX work, voiced videos and probably voiced radio, and harder
creature stings (0-5 ms attacks) each preceded by a short cut [C rec]. Ep 5 cannot be measured beyond a few dark-room
seconds, three matched concrete steps and one phone-tone match [L], and a second "Loud" window achievement [C]. Ep 6, after a
code-base refactor, keeps the phone tone but turns the player mic into proximity voice chat between two players; its
opening clips have car beds near the Ep 4 brightness and no stings [C rec, clips only]. Over five years the series adds
space, voice and credited music around an unchanged core of reused one-shots and the quiet-bed / scarce-sting balance.

## RX§13 What stays constant: the series' audio signature

Each line holds in at least three episodes with the label shown; this list feeds the "sound in 5 lines" box.

1. **A quiet, low, steady bed carries every scene**: centroid < 500 Hz in every bed group of Ep 1-6, bass 5-20 dB over
   mid, median 1.4-5.4 LU of movement inside a bed group; dark in Ep 1-3 (66-206 Hz), brighter from Ep 4 (≈ 400 Hz) [C Ep 1; C rec Ep 2-4, 6].
2. **Scares are scarce, late and far above the bed**: 0.3-0.9 stings per 10 min in Ep 2-4 (3.3 in the short Ep 1),
   clustered in the last part of each episode, 11-30 LU over the bed where measurable and not limited (design-state file arithmetic up to 45 LU in
   Ep 1) [C Ep 1; C rec Ep 2-4].
3. **Silence before the big hit**: the beds cut out 3.9-5.7 s before jumpScare1 in Ep 1, 3, 4 (coded in Ep 1), and
   Ep 4 cuts briefly before every creature sting [C Ep 1; C rec Ep 3, 4; Ep 2 is the exception].
4. **Dry, fixed, reused one-shots**: the same jumpScare1 (Ep 1-4), phone notification (Ep 1-6), menu hover/click (Ep 1-4),
   menu drone (Ep 1-3) and step clips (Ep 1; wood in Ep 3, carpet in Ep 4; single hits in Ep 2 and Ep 5) play at pitch 1.00 with their own baked tails; no added reverb,
   no pitch randomisation on steps [C Ep 1; C rec Ep 2-4; L Ep 5-6].
5. **The player is heard through the mic, not seen speaking**: no voiced player character and no narrator in any
   recording (story as on-screen text); the microphone is a stealth/noticing input from Ep 1, with a right-edge level
   bar from Ep 2, and becomes co-op voice chat in Ep 6 [C Ep 1; C rec Ep 2-4, 6; L Ep 5].
6. **Music lives in the world and at the end, not under gameplay**: radio songs (Ep 1, 2, 4), a dream track (Ep 3) and a
   credits song that is louder than every bed but below the loudest scare segments (+1.7 to +4.6 LU over the run level, Ep 1-4; corrected in T26, review A-06); no gameplay score is credited
   [C Ep 1; C rec Ep 2-4].
7. **No user audio controls**: none in Ep 1 (code); no audio entry seen in the Ep 2 menu; players report none in Ep 3-4
   [C Ep 1; C rec Ep 2 (one frame); L Ep 3-4].

## RX§14 What could not be compared

- **Ep 5**: both recordings have commentary (R-E5-a facecam over the whole run except about 85 s); only 76 s of dark-room bed, three
  concrete steps, one phone-tone match and video frames. No scare count, ratio, pre-dip, tail, cadence, voice amount or
  music statement for Ep 5.
- **Ep 6**: five DVR clips (21 min) from the start of the episode only, clipped at 0 dBFS, codec cutoff 9.6-13 kHz in
  four; no scare, no menu, no credits, no ending. NPC voice vs partner chat cannot be separated.
- **No files for Ep 2-6**: no clip list, source volumes, 2D/3D settings, rolloff, mixer, loop quality, step logic,
  mic code or thresholds; every mechanism there is [L] at best, every level a within-recording difference.
- **Absolute loudness and true peaks across episodes**: uploads normalised or limited (R-E1-a, R-E2-a at −10 dBFS;
  R-E6 at 0 dBFS). Whole-file LRA 17.5-21.1 LU in the four clean longplays (`recordings_log.csv`) is not compared,
  because two of them are limited.
- **One playthrough per episode**: rates depend on the player's route and pace; Ep 2-4 second takes (`-b`) carry
  commentary and were not segmented by scene.
- **Dubbed languages**: all recordings are English.
- **Layering counts** for Ep 2-6 (how many bed sources play at once) are not separable in a stereo mix.
- **Ending music of Ep 1 vs later credits songs**: the clip search failed its positive control (RX§7).

## RX§15 Conflicts between sources (for the report's table)

| # | Topic | Source A | Source B | Call (rule plan §5) |
|---|---|---|---|---|
| 1 | Ep 2 voice | Steam: Full Audio in 6 languages (D-06, P-C-42) | Recording: NPC dialogue spans 0.0-0.5 % speech; credits list no voice role (frames) | Public recording > developer statement. Ep 2 NPC dialogue is unvoiced [C rec]; what the tick covers is open [S] |
| 2 | Ep 2 radio artist | One player: "neb" (P052); another player: a different song | In-game credits: radio tracks by two artists, one of them Neb (frame) | Credits support the first post [C rec]; the second artist not checked |
| 3 | Composer | Wikipedia: Nathan Hall, chill-hop/downtempo score (P-C-36) | Ep 2-4 in-game credits: radio, dream and ending tracks credited to named artists, an ambience/SFX contributor, no composer role; Ep 1 clip names show third-party sources (F§15) | In-game credits > wiki. No composer credit seen [C rec as a negative in three credits rolls, Ep 2-4]: the claim is "not supported", not "contradicted" (the ending-music artist is credited under a handle that could be an alias; Ep 1 credits not read). P-C-36 stays [S] |
| 4 | Ep 3 "copyright-free music" splash (P-C-32) | second-hand quote | not seen in R-E3-a (recording starts at the menu); credits list Freesound and Sonniss GDC sources | Unresolved; the splash may precede the recorded part [S] |
| 5 | Ep 4 video voice "AI / replaced" (P-C-39) | community | credits list voice roles for an interview video and an employee-training video | A credited human voice role exists for both videos [C rec]; whether an earlier version was synthetic is not shown [S] |
| 6 | T16 "radio VO" label (Ep 4) | segment notes: voiced radio expected from VA credits | speech flag only 1-5 % in most radio spans (one 22 %) | Kept as [L]; the label was an expectation, not a measurement |

## Not done / open

- Ep 4 menu Credits page (Music/SFX attributions) and the Ep 5/6 credits were not read (not in the recordings or
  not sampled).
- Ep 3 startup splash (P-C-32): check the first seconds of a recording that starts before the menu.
- Ep 2-4 second takes (`-b`) not segmented by scene: the 2 LU LRA cross-take rule (plan §6) was not applied to beds.
- Ep 6 voice source (NPC voice-over vs proximity chat) needs a capture with chat off, or a human playtest (HUMAN_TODO
  candidate for the orchestrator).
- Ep 5 needs a commentary-free capture (as in `sources.md`); until then every Ep 5 number stays [S] except the matched
  clips.
- The ending-music search (Ep 1 `ending music placeholder` vs later credits songs) failed its control; a matched-filter
  search on the 30 s actually played in R-E1-a would settle whether later episodes reuse it.
- Short UI clips (`button hover`, `mm button click`) cannot be decided by a whole-file NCC search (reversed null too
  high); a windowed search on the Ep 5/6 menus would be needed (no menu in the Ep 6 clips).
