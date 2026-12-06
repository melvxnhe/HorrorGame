"""T9 helper: numbers behind findings_assets.md (F§1-F§7). Reads the committed catalogues
(evidence/files/*.csv) and, for the signal measures, the locally decoded clips (WORK/clips, never committed) and
the two TV soundtracks extracted locally from the VideoClips (WORK/audio/video). Uses tools/audiometrics.py.
Prints tables to stdout; writes nothing to the repo and embeds no game data.

Usage (venv): python -I assets_interpret.py <evidence/files dir> <clips dir> [<video wav dir>]

Sections printed: rolloff, beds, events, voice, spread, assets, loops, mix.
"""
import sys, os, csv, math, statistics as st
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import audiometrics as am  # noqa: E402

ev, clipdir = sys.argv[1], sys.argv[2]
viddir = sys.argv[3] if len(sys.argv) > 3 else None
rd = lambda n: list(csv.DictReader(open(os.path.join(ev, n))))
clips, meas, built, srcs = rd('clips.csv'), rd('clip_measurements.csv'), rd('clip_as_built.csv'), rd('sources.csv')
M = {r['name']: r for r in meas}
C = {r['name']: r for r in clips}
f = lambda v: float(v) if v not in ('', None) else float('nan')
db = lambda g: 20 * math.log10(g) if g > 0 else float('-inf')


def wav(name):
    p = os.path.join(clipdir, M[name]['wav'])
    return am.load(p)


def section(t): print('\n## ' + t)


# ---------------------------------------------------------------- rolloff (Unity default log rolloff, LIKELY)
section('rolloff: distance gain dB of Logarithmic rolloff g = min/d (d > min), per minDistance in use')
mins = sorted({round(f(s['min_distance']), 2) for s in srcs if f(s['spatial_blend']) > 0 and s['rolloff_mode'] == 'Logarithmic'})
print('min_m  n_sources  1m  2m  4m  8m')
for m in mins:
    n = sum(1 for s in srcs if f(s['spatial_blend']) > 0 and s['rolloff_mode'] == 'Logarithmic' and round(f(s['min_distance']), 2) == m)
    print('%5.2f %3d ' % (m, n) + ' '.join('%6.1f' % (db(min(1.0, m / d))) for d in (1, 2, 4, 8)))
print('Linear (horror builder, min 11.97, max 500, blend 0.293): g at 8 m = 0.0 dB; at 30 m = %.2f dB'
      % db((1 - 0.293) + 0.293 * (500 - 30) / (500 - 11.97)))


# ---------------------------------------------------------------- bed profiles
def fades(x, fs):
    """lead/trail: seconds from file start until momentary first reaches (p50 - 10 LU), and from the last such
    moment to the end (fade-in / fade-out incl. silence)."""
    t, m = am.momentary(x, fs)
    s = am.series_stats(m); thr = s['p50'] - 10
    ok = np.where(np.isfinite(m) & (m >= thr))[0]
    if len(ok) == 0: return float('nan'), float('nan')
    return float(t[ok[0]] - 0.4), float(len(x) / fs - t[ok[-1]])


BEDS = ['y2mate.com - INSOMNIA - Dark Hallway (Horror AmbienceScary SoundscapeDroneWhite Noise)_bGQinoTqBkI',
        'darkScene horror ambience', 'kitchen_roomtone_with_refrigerator_002', 'horror builder', 'Drone Fluttering Madness',
        'eating lasagna', 'SW011_Alarms_Siren_High-Pitch_Constant-Tone_High-Rate_8', 'car-drive', 'radio 1', 'radio 2',
        'radio gloomy sunday rev', 'ending music placeholder', 'police-siren', 'oven']
section('beds: short-term (3 s) p10/p50/p95, momentary max, LRA, bands (dB rel. total), centroid, stereo, fade-in/out')
print('clip | ST p10 | ST p50 | ST p95 | M max | LRA | sub | bass | lowmid | mid | upmid | pres | air | centroid | corr | S/M dB | in_s | out_s')
bedstats = {}
items = [(n, None) for n in BEDS]
if viddir:
    items += [('TV ' + v, os.path.join(viddir, v + '.wav')) for v in ('tv_yash', 'tv_ass_production')]
for n, path in items:
    x, fs = am.load(path) if path else wav(n)
    _, s3 = am.short_term(x, fs); _, m4 = am.momentary(x, fs)
    ss, ms = am.series_stats(s3), am.series_stats(m4)
    b = am.band_energies(x, fs); sm = am.stereo_metrics(x, fs); fi, fo = fades(x, fs)
    bedstats[n] = dict(st=ss, m=ms)
    print('%s | %.1f | %.1f | %.1f | %.1f | %.1f | %s | %.0f | %.2f | %.1f | %.1f | %.1f' % (
        n[:28], ss['p10'], ss['p50'], ss['p95'], ms['max'], am.loudness_range(x, fs),
        ' | '.join('%.1f' % b[k] for k in ('sub', 'bass', 'low_mid', 'mid', 'upper_mid', 'presence', 'air')),
        am.spectral_centroid(x, fs), sm['corr'], sm['side_mid_db'], fi, fo))


# ---------------------------------------------------------------- one-shot events: stings, foley, steps
def event(x, fs):
    pad = np.zeros((int(0.4 * fs), x.shape[1]))
    y = np.vstack([pad, x, pad])
    _, m4 = am.momentary(y, fs)
    te, env = am.rms_envelope(x, fs, 0.005, hop_s=0.001)
    ed = 20 * np.log10(np.maximum(env, 1e-9)); ip = int(np.argmax(env)); pk = env[ip]
    i10 = np.where(env[:ip + 1] >= 0.1 * pk)[0][0]; i90 = np.where(env[:ip + 1] >= 0.9 * pk)[0][0]
    te2, env2 = am.rms_envelope(x, fs, 0.02, hop_s=0.005); e2 = 20 * np.log10(np.maximum(env2, 1e-9))
    j = int(np.argmax(env2))
    def fall(depth):
        k = np.where(e2[j:] <= e2[j] - depth)[0]
        return float(te2[j + k[0]] - te2[j]) if len(k) else float('nan')
    return dict(mmax=float(np.nanmax(np.where(np.isfinite(m4), m4, np.nan))), t_peak=float(te[ip]),
                rise_ms=1000 * float(te[i90] - te[i10]), fall20=fall(20), fall40=fall(40))


EVENTS = ['jumpScare1', 'small jumpscare', 'eerie', 'eerie strings', 'glass shatter', 'glitchBeforeQuit', 'futureistic heartbeat',
          'doorbell', 'intruder footsteps creaks', 'floor creaks', 'little scared when see hello grandpa', 'notif',
          'door_open_004', 'door_close_003', 'refrigerator open', 'Refrigerator Close', 'Blind up', 'Blind down', 'alarm off',
          'oven ding', 'tv on', 'click 1', 'mm button click', 'button hover', 'Thud', 'Click', 'plastic drop', 'bottle drop 1',
          'hello grandpa jumpscare', 'HELLO DADA', '370937__inspectorj__horror-violin-tremolo-cluster-b']
EVENTS += [n for n in M if M[n]['category'].startswith('footsteps')]
EVENTS += ['hmm', 'hah', 'burp'] + ['hesitation%d' % i for i in range(1, 8)]
section('events: momentary max (clip padded with 0.4 s silence), rise 10-90 %% (5 ms RMS), time to peak, fall -20/-40 dB (20 ms RMS)')
print('clip | M max LUFS | t_peak s | rise ms | fall20 s | fall40 s | T20 s (T8) | clip runs | corr | centroid | hf_cut kHz')
evstats = {}
for n in EVENTS:
    x, fs = wav(n); e = event(x, fs); evstats[n] = e; r = M[n]
    print('%s | %.1f | %.3f | %.1f | %.2f | %.2f | %s | %s | %s | %.0f | %.1f' % (
        n[:30], e['mmax'], e['t_peak'], e['rise_ms'], e['fall20'], e['fall40'], r['tail_t20_s'] or '-', r['clip_runs'],
        r['stereo_corr'][:5], f(r['centroid_hz']), f(r['hf_cutoff_hz']) / 1000))


# ---------------------------------------------------------------- voice / non-verbal: noise floor, LF content
section('voice and non-verbal clips: peak, noise floor, peak-to-floor, energy < 80 Hz (dB rel. total), hf cutoff')
VOICE = ['hmm', 'hah', 'burp', 'little scared when see hello grandpa', 'eating lasagna', 'eating', 'HELLO DADA',
         'creepy hello placeholder'] + ['hesitation%d' % i for i in range(1, 8)]
print('clip | peak dBFS | floor dBFS | peak-floor dB | <80 Hz dB | 80-250 dB | hf_cut kHz | dual-mono')
for n in VOICE:
    x, fs = wav(n); fr, p = am.psd(x, fs)
    tot = p[fr >= 20].sum(); lo = p[(fr >= 20) & (fr < 80)].sum(); b2 = p[(fr >= 80) & (fr < 250)].sum()
    r = M[n]
    print('%s | %.1f | %.1f | %.1f | %.1f | %.1f | %.1f | %s' % (n[:30], f(r['peak_dbfs']), f(r['noise_floor_dbfs']),
          f(r['peak_dbfs']) - f(r['noise_floor_dbfs']), 10 * math.log10(lo / tot), 10 * math.log10(b2 / tot),
          f(r['hf_cutoff_hz']) / 1000, 'yes' if 'dual-mono' in r['flags'] else 'no'))


# ---------------------------------------------------------------- loudness spread
section('clip level spread (lufs_level: LUFS-I for clips >= 3 s, else K-weighted ungated), per category')
cats = {}
for r in meas:
    cats.setdefault(r['category'].rstrip('?'), []).append(f(r['lufs_level']))
allv = [v for vs in cats.values() for v in vs if math.isfinite(v)]
print('all: n %d, min %.1f, median %.1f, max %.1f, SD %.1f' % (len(allv), min(allv), st.median(allv), max(allv), st.pstdev(allv)))
for k, vs in sorted(cats.items()):
    vs = [v for v in vs if math.isfinite(v)]
    print('%-16s n %2d  min %6.1f  median %6.1f  max %6.1f  range %5.1f' % (k, len(vs), min(vs), st.median(vs), max(vs), max(vs) - min(vs)))
pk = [f(r['peak_dbfs']) for r in meas]
print('sample peaks: >= -0.1 dBFS %d, > -1 %d, -1..-6 %d, -6..-12 %d, < -12 %d; true peak > 0 dBTP: %d' % (
    sum(p >= -0.1 for p in pk), sum(p > -1 for p in pk), sum(-6 < p <= -1 for p in pk), sum(-12 < p <= -6 for p in pk),
    sum(p <= -12 for p in pk), sum(f(r['true_peak_dbtp']) > 0 for r in meas)))
print('clips with clipping runs: ' + ', '.join('%s (%s)' % (r['name'][:24], r['clip_runs']) for r in meas if int(r['clip_runs']) > 0))


# ---------------------------------------------------------------- asset stats
section('assets: decoded PCM in memory (16 bit), bitrate, dual-mono stereo files, sample-rate mix per category')
pcm = sum(int(float(c['samples'])) * int(c['channels']) * 2 for c in clips if c['load_type'] == 'DecompressOnLoad')
print('DecompressOnLoad clips decoded to 16-bit PCM at load: %.1f MB (sum samples x channels x 2 bytes)' % (pcm / 1e6))
for sc, files in (('Scene 1', 'sharedassets1'), ('Scene 1 Dark', 'sharedassets2'), ('menu', 'sharedassets0')):
    b = sum(int(float(c['samples'])) * int(c['channels']) * 2 for c in clips if c['asset_file'].startswith(files))
    print('  %s (%s): %.1f MB' % (sc, files, b / 1e6))
big = sorted(clips, key=lambda c: -int(float(c['samples'])) * int(c['channels']))[:5]
print('  largest: ' + ', '.join('%s %.1f MB' % (c['name'][:26], int(float(c['samples'])) * int(c['channels']) * 2 / 1e6) for c in big))
kb = [(int(c['stream_bytes']) * 8 / f(c['length_s']) / 1000, c) for c in clips if c['compression_format'] == 'Vorbis' and f(c['length_s']) > 3]
kbs = [k for k, _ in kb]
print('Vorbis bitrate (clips > 3 s): min %.0f, median %.0f, max %.0f kbps' % (min(kbs), st.median(kbs), max(kbs)))
dm = [r['name'] for r in meas if 'dual-mono' in r['flags']]
print('stereo files that are dual-mono (corr 1, S/M < -35 dB or flagged): %d: %s' % (len(dm), ', '.join(n[:18] for n in dm)))
st2 = [r for r in meas if r['channels'] == '2']
print('stereo files: %d; dual-mono %d; corr < 0.9 (real stereo) %d' % (len(st2), len(dm), sum(f(r['stereo_corr']) < 0.9 for r in st2)))
for k in sorted(cats):
    rates = sorted({c['sample_rate_hz'] for c in clips if c['category'].rstrip('?') == k})
    comp = sorted({c['compression_format'] for c in clips if c['category'].rstrip('?') == k})
    ch = sorted({c['channels'] for c in clips if c['category'].rstrip('?') == k})
    print('  %-16s rates %s  codecs %s  channels %s' % (k, ','.join(rates), ','.join(comp), ','.join(ch)))


# ---------------------------------------------------------------- loops
section('loops: looped beds, wrap gap and seam (from clip_measurements.csv) and level of the last/first 50 ms')
for n in [r['name'] for r in meas if r['played_looped'] == 'True']:
    x, fs = wav(n); r = M[n]
    e = lambda a: am.db_amp(float(np.sqrt(np.mean(a ** 2)))) if len(a) else float('-inf')
    w = int(0.05 * fs); first, last = x[:w], x[-w:]
    jump = float(np.max(np.abs(x[0] - x[-1])))
    print('%s | dur %.1f s | lead %.3f s | trail %.3f s | last50ms %.1f dBFS | first50ms %.1f dBFS | sample jump %.4f FS | seamless %s' % (
        n[:28], f(r['duration_s']), f(r['lead_silence_s']), f(r['trail_silence_s']), e(last), e(first), jump, r['loop_seam_seamless']))


# ---------------------------------------------------------------- mix as built per state
section('mix as built (LUFS at the listener; bed = ST p50, events = M max; + 20 log10(volume x scale) + distance gain)')
BED = {'ins': BEDS[0], 'dark': BEDS[1], 'fridge': BEDS[2], 'hb': BEDS[3]}
bed = lambda n, g, d=0.0: bedstats[n]['st']['p50'] + db(g) + d
evl = lambda n, g, d=0.0: evstats[n]['mmax'] + db(g) + d
wood = [n for n in M if n.startswith('WOOD FLOOR')]
steps = lambda g: '%.1f..%.1f' % (min(evl(n, g) for n in wood), max(evl(n, g) for n in wood))
rows = [
    ('menu', 'Drone 0.35 (2D)', bed('Drone Fluttering Madness', 0.35), 'hover/click 1.0: %.1f / %.1f' % (evl('button hover', 1), evl('mm button click', 1))),
    ('evening start (bed cam)', 'INSOMNIA 0.05', bed(BED['ins'], 0.05), 'alarm 0.75 at 0.9 m (0 dB): ST p50 %.1f' % bed(BEDS[6], 0.75)),
    ('evening quiet room', 'INSOMNIA 0.05', bed(BED['ins'], 0.05), 'fridge 0.9 @13 m (-20.8): %.1f; wood steps 0.9: %s' % (bed(BED['fridge'], 0.9, -20.8), steps(0.9))),
    ('evening loud (hall/downstairs)', 'INSOMNIA 0.2', bed(BED['ins'], 0.2), 'fridge 0.9 @2 m (-4.5): %.1f, @4 m (-10.5): %.1f' % (bed(BED['fridge'], 0.9, -4.5), bed(BED['fridge'], 0.9, -10.5))),
    ('evening sofa', 'INSOMNIA 0.2 (last value)', bed(BED['ins'], 0.2), 'TV yash 0.667 @4.7 m (-8.9): %s; eating 0.12: %.1f' % (
        ('%.1f' % bed('TV tv_yash', 0.667, -8.9)) if 'TV tv_yash' in bedstats else 'n/a', bed('eating lasagna', 0.12))),
    ('evening sting (eerie strings 2D 1.0)', '-', float('nan'), 'M max %.1f' % evl('eerie strings', 1)),
    ('night start (t<82 s)', 'dark 0.02 + horror builder 0.058', bed(BED['dark'], 0.02), 'horror builder: %.1f' % bed(BED['hb'], 0.058)),
    ('night quiet (hide room)', 'dark 0.02', bed(BED['dark'], 0.02), 'fridge 0.5 @13 m (-22.3): %.1f; wood steps 0.272: %s' % (bed(BED['fridge'], 0.5, -22.3), steps(0.272))),
    ('night loud', 'dark 0.1', bed(BED['dark'], 0.1), 'fridge 0.5 @2 m (-6.0): %.1f' % bed(BED['fridge'], 0.5, -6.0)),
    ('night window (mic/crouch)', 'dark 0.1 (last value)', bed(BED['dark'], 0.1), 'small jumpscare 0.353: %.1f; eerie 0.7: %.1f; little scared 0.7: %.1f' % (
        evl('small jumpscare', 0.353), evl('eerie', 0.7), evl('little scared when see hello grandpa', 0.7))),
    ('night shatter (hide room)', 'dark 0.02', bed(BED['dark'], 0.02), 'glass 0.296 @10.9 m (-13.3): %.1f' % evl('glass shatter', 0.296, -13.3)),
    ('night doorbell', 'dark 0.02 / 0.1', bed(BED['dark'], 0.1), 'doorbell 1.0 @7 m (-9.0): %.1f; @4.7 m (-5.4): %.1f' % (evl('doorbell', 1, -9.0), evl('doorbell', 1, -5.4))),
    ('intruder footsteps', 'dark 0.1', bed(BED['dark'], 0.1), 'intruder 1.0 @7.3 m (-7.4): %.1f; floor creak @4.7 m (-13.5): %.1f' % (
        evl('intruder footsteps creaks', 1, -7.4), evl('floor creaks', 1, -13.5))),
    ('exit-door scare', 'cut (Stop) >= 3 s before', float('-inf'), 'jumpScare1 2D 1.0: %.1f; glitch 0.7: %.1f' % (evl('jumpScare1', 1), evl('glitchBeforeQuit', 0.7))),
    ('chase start', 'cut (Stop) at the sting', float('-inf'), 'jumpScare1 3D @3.6 m (-4.8): %.1f' % evl('jumpScare1', 1, -4.8)),
    ('caught', 'cut', float('-inf'), 'glitch 0.7: %.1f; heartbeat 0.7: %.1f' % (evl('glitchBeforeQuit', 0.7), evl('futureistic heartbeat', 0.7))),
    ('ending', 'cut', float('-inf'), 'ending music 0.7 ST p50: %.1f, M max %.1f' % (bed('ending music placeholder', 0.7), bedstats['ending music placeholder']['m']['max'] + db(0.7))),
]
for r in rows:
    print('%s | %s | %.1f | %s' % r)
print('wood steps M max at 1.0: ' + ', '.join('%s %.1f' % (n[-6:], evstats[n]['mmax']) for n in wood))
qe, le = bed(BED['ins'], 0.05), bed(BED['ins'], 0.2)
qn, ln = bed(BED['dark'], 0.02), bed(BED['dark'], 0.1)
print('ratios (event M max as built - bed ST p50 as built), LU:')
for lab, val in [('eerie strings vs evening quiet / loud', evl('eerie strings', 1)),
                 ('small jumpscare 0.353 vs night quiet / loud', evl('small jumpscare', 0.353)),
                 ('eerie 0.7 vs night', evl('eerie', 0.7)), ('glass @10.9 m vs night', evl('glass shatter', 0.296, -13.3)),
                 ('doorbell @7 m vs night', evl('doorbell', 1, -9.0)), ('jumpScare1 2D vs night (bed before the cut)', evl('jumpScare1', 1)),
                 ('jumpScare1 @3.6 m vs night', evl('jumpScare1', 1, -4.8)), ('notif 1.0 vs evening', evl('notif', 1))]:
    ref = (qe, le) if 'evening' in lab else (qn, ln)
    print('  %-46s %+.1f / %+.1f' % (lab, val - ref[0], val - ref[1]))
