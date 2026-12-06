Synthesised assets of Phase B (audio). Own work by this project, regenerable with ftf_synth.py
(python ftf_synth.py --out <dir>); deterministic seeds; no external material, no Fears to Fathom sound used.
Measured with docs/fears-to-fathom-audio/tools/audiometrics.py via measure_synth.py. 48 kHz; 24-bit WAV
(test sines 16-bit). Beds, drone, hum, car, menu music are normalised to LUFS-I -24 (TP cap -3 dBTP);
runtime level is set by AudioSource volume / mixer. Footsteps: each clip K-weighted ungated level -20 +-0.5 LU, TP <= -1.

alarm_loop [N10] 4.00 s, 1 ch
  parameters: 4 s mono loop; 4 cycles of 4 x 0.1 s beeps (0.15 s pitch) at 2.7 kHz + weak 3rd harmonic, 3 ms ramps; circular speaker hiss 300-8000 Hz 60 dB under the beeps (no digital silence, S§4.5); file boundary inside a beep; peak -6 dBFS
  measured: LUFS-I -8.6 (K ungated -9.0, as the 2 s version), TP -6.0 dBTP, centroid 2819 Hz, 0.0% <250 Hz, presence -42.7 dB, corr -, LRA 0.00, loop_seam True (step -0.0 dB, jump_z 1.8, slope_z 1.3)

alarm_off_click [N10] 0.15 s, 1 ch
  parameters: 0.15 s mono button click: 0.9-4.2 kHz noise tick + 780 Hz body; peak -4 dBFS
  measured: LUFS-I K-25.5, TP -4.0 dBTP, centroid 782 Hz, 0.0% <250 Hz, presence -37.7 dB, corr -, LRA -, loop_seam False (step 40.3 dB, jump_z 0.0, slope_z 0.7)

bed_evening [N01] 180.00 s, 2 ch
  parameters: 180 s stereo loop; circular noise body hp32/lp170 (order 3) + mid layer 200-750 Hz, rho 0.72, slow noise-envelope motion, 3 drone partials 55/82.5/110 Hz; LUFS-I -24, TP cap -3
  measured: LUFS-I -24.0, TP -11.1 dBTP, centroid 173 Hz, 85.2% <250 Hz, presence -51.0 dB, corr 0.68, LRA 2.05, loop_seam True (step -0.0 dB, jump_z 1.0, slope_z 2.5)

bed_night [N02] 180.00 s, 2 ch
  parameters: 180 s stereo loop; body lp150, sub rumble lp60, mid 180-800, rho 0.48, deeper independent per-channel motion, 4 sparse wrapped swell bumps, partials 41/61.5 Hz; LUFS-I -24, TP cap -3
  measured: LUFS-I -24.0, TP -9.9 dBTP, centroid 160 Hz, 89.1% <250 Hz, presence -35.7 dB, corr 0.41, LRA 2.81, loop_seam True (step 0.0 dB, jump_z 2.8, slope_z 0.3)

car_drive_loop [N09] 12.00 s, 1 ch
  parameters: 12 s mono loop; engine fundamental 34 Hz x 14 harmonics (lp 420) with periodic wobble + tyre noise 200-2000 Hz + wind <250 Hz; LUFS-I -24
  measured: LUFS-I -24.0, TP -10.1 dBTP, centroid 471 Hz, 54.2% <250 Hz, presence -25.1 dB, corr -, LRA 0.55, loop_seam True (step -0.0 dB, jump_z 0.5, slope_z 0.8)

doorbell [N20] 5.00 s, 1 ch
  parameters: 5 s mono; E5 (659.26) ding then C5 (523.25) dong 0.6 s later, 6 partials ratios 0.5/1/2/2.76/4.17/5.43 with decay 2.6-0.35 s, 0.4 s end fade; peak -1.5 dBFS
  measured: LUFS-I -15.1, TP -1.5 dBTP, centroid 658 Hz, 0.0% <250 Hz, presence -77.7 dB, corr -, LRA 5.05, loop_seam False (step 46.3 dB, jump_z 0.0, slope_z 0.0)

drone_night_open [N03] 82.00 s, 2 ch
  parameters: 82 s stereo, no loop; noise body lp125 + 5 detuned partials 49-146.5 Hz entering over a 64 s build (-13.5 dB -> 0), cos^2 18 s fade-out to digital zero, 50 ms fade-in; LUFS-I -24
  measured: LUFS-I -24.0, TP -7.7 dBTP, centroid 88 Hz, 99.1% <250 Hz, presence -55.9 dB, corr 0.54, LRA 12.16, loop_seam False (step inf dB, jump_z 0.0, slope_z 0.0)

glitch_swell [N15] 6.00 s, 1 ch
  parameters: 6 s mono; randomly gated noise / grain stutter / sample-hold / bit-crush segments, swell envelope peak at 3.7 s then 0.75 s decay, lp ~6.5 kHz (order 20 filtfilt); peak -1.5 dBFS
  measured: LUFS-I -18.8, TP -1.5 dBTP, centroid 2477 Hz, 5.1% <250 Hz, presence -6.4 dB, corr -, LRA 5.01, loop_seam False (step -inf dB, jump_z 0.0, slope_z 0.0)

heartbeat [N18] 6.00 s, 1 ch
  parameters: 6 s mono; 5 beats at 55 bpm, lub 64->44 Hz sweep + dub 70->50 Hz (0.30 s later, 0.62 gain), lp 110 Hz; peak -1.5 dBFS
  measured: LUFS-I -19.3, TP -1.5 dBTP, centroid 52 Hz, 100.0% <250 Hz, presence -140.4 dB, corr -, LRA 1.66, loop_seam False (step -inf dB, jump_z 0.0, slope_z 0.0)

menu_drone [N21] 120.00 s, 2 ch
  parameters: 120 s stereo loop; 9 swelling pad voices (Bb1-E4), 5 harmonics each, per-channel detuned copies (corr tuned by common/independent weights 0.78/0.63) + 60-700 Hz noise; LUFS-I -24
  measured: LUFS-I -24.0, TP -11.3 dBTP, centroid 173 Hz, 80.4% <250 Hz, presence -53.2 dB, corr 0.61, LRA 4.15, loop_seam True (step 0.0 dB, jump_z 1.0, slope_z 0.8)

room_hum [N04] 60.00 s, 1 ch
  parameters: 60 s mono loop; 50 Hz harmonics 50-800 Hz, 4 inharmonic motor partials (137.35/211.7/323.4/443.2 Hz), light broadband 90-1400 Hz, +-0.1 dB breathing; LUFS-I -24
  measured: LUFS-I -24.0, TP -14.5 dBTP, centroid 277 Hz, 43.9% <250 Hz, presence -44.0 dB, corr -, LRA 0.18, loop_seam True (step 0.0 dB, jump_z 0.6, slope_z 1.3)

test_pink_mono [S11.1] 3.00 s, 1 ch
  parameters: 3 s mono pink noise (1/sqrt f above 20 Hz), RMS -20 dBFS, 24-bit
  measured: LUFS-I -19.1, TP -6.3 dBTP, centroid 3485 Hz, 34.4% <250 Hz, presence -10.0 dB, corr -, LRA -, loop_seam True (step 0.0 dB, jump_z 0.5, slope_z 1.1)

test_sine_1k_mono_m20 [S11.1] 10.00 s, 1 ch
  parameters: 10 s 1 kHz mono, 16-bit PCM, sample peak -20.00 dBFS
  measured: LUFS-I -23.0, TP -20.0 dBTP, centroid 1000 Hz, 0.0% <250 Hz, presence -95.9 dB, corr -, LRA 0.00, loop_seam True (step 0.0 dB, jump_z 1.4, slope_z 0.2)

test_sine_1k_stereo_m20 [S11.1] 10.00 s, 2 ch
  parameters: 10 s 1 kHz dual-mono, 16-bit PCM, sample peak 3277/32768 = -20.00 dBFS
  measured: LUFS-I -20.0, TP -20.0 dBTP, centroid 1000 Hz, 0.0% <250 Hz, presence -95.9 dB, corr 1.00, LRA 0.00, loop_seam True (step 0.0 dB, jump_z 1.4, slope_z 0.2)

ui_click [N13] 0.30 s, 1 ch
  parameters: 0.3 s soft low click (105-165 Hz thump + 0.2-1.8 kHz noise tick); peak -6 dBFS
  measured: LUFS-I K-20.9, TP -6.0 dBTP, centroid 108 Hz, 100.0% <250 Hz, presence -74.4 dB, corr -, LRA -, loop_seam False (step 35.5 dB, jump_z 0.0, slope_z 0.9)

ui_hover [N13] 0.07 s, 1 ch
  parameters: 0.07 s soft tick (1.5-5 kHz noise + 1750 Hz ping); peak -6 dBFS
  measured: LUFS-I K-21.6, TP -6.0 dBTP, centroid 1783 Hz, 0.0% <250 Hz, presence -22.3 dB, corr -, LRA -, loop_seam None (step nan dB, jump_z nan, slope_z nan)

step_wood_01..08 [N05-N08] mono, 0.25-0.30 s
  parameters: modal body 125-300 Hz (4 random modes, tau 30-70 ms), heel + toe transient 40-70 ms apart, 70-120 Hz board knock, light 150-700 Hz noise; per-clip randomised modes, timing, noise colour
  measured: K-level median -20.2, spread 2.61 LU, centroid median 276 Hz, max TP -1.0 dBTP

step_carpet_01..08 [N05-N08] mono, 0.15-0.24 s
  parameters: softer: modes 90-200 Hz, tau 20-40 ms, 5 ms attack, 100-360 Hz noise; per-clip randomised modes, timing, noise colour
  measured: K-level median -19.9, spread 0.68 LU, centroid median 151 Hz, max TP -2.4 dBTP

step_grass_01..05 [N05-N08] mono, 0.15-0.17 s
  parameters: 2 modes 150-420 Hz + 0.9-5 kHz noise with random crackle micro-bursts, lp 7 kHz; per-clip randomised modes, timing, noise colour
  measured: K-level median -20.0, spread 2.16 LU, centroid median 3509 Hz, max TP -1.0 dBTP

step_paving_01..05 [N05-N08] mono, 0.15-0.15 s
  parameters: modes 300-900 Hz + 0.6-3 kHz noise, 1.5 ms attack; per-clip randomised modes, timing, noise colour
  measured: K-level median -20.2, spread 1.19 LU, centroid median 2425 Hz, max TP -1.1 dBTP
