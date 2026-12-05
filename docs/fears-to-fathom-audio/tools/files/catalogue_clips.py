"""Merge extract_clips.py output (raw clips table) with clip_refs.csv (catalogue_sources.py) into the final clips.csv
(plan columns first, then measurement/extra columns). Category and location are name-based guesses; '?' marks a guess.
Usage: python -I catalogue_clips.py <raw clips csv> <clip_refs.csv> <out clips.csv>"""
import sys, csv, collections, re

CAT = [  # (regex on lower-case name, category, surface_or_location)
 (r'^(carpet)', 'footsteps', 'carpet'), (r'^concrete', 'footsteps', 'concrete'), (r'^grass', 'footsteps', 'grass'),
 (r'wood floor foot', 'footsteps', 'wood floor'), (r'intruder footsteps', 'scare?', 'intruder footsteps + creaks'),
 (r'floor creak', 'foley', 'floor'),
 (r'^radio gloomy|^radio \d', 'phone/TV/radio', 'radio'), (r'^tv (on|off)', 'phone/TV/radio', 'TV'),
 (r'^notif', 'ui', 'notification'), (r'^click$|^click \d|button|mm button', 'ui', 'ui click'),
 (r'^generic', 'ui', 'inventory/physics'),
 (r'jumpscare|jump ?scare|little scared|glass shatter|glitchbeforequit|eerie$|hello grandpa', 'scare', ''),
 (r'creepy hello|hello dada|^hah$|^hmm$|hesitation|^burp|eating lasagna|^eating$', 'voice', ''),
 (r'drone|horror builder|eerie strings|violin|ending music|heartbeat', 'music', ''),
 (r'roomtone|dark hallway|darkscene|car-drive|alarms_siren|police-siren|dog bark', 'ambience', ''),
 (r'door|blind|oven|refrigerator|bottle|drinking|plastic|thud|alarm off|foodheresound|doorbell', 'foley', ''),
]
LOC = {'oven': 'kitchen', 'refrigerator': 'kitchen', 'kitchen': 'kitchen', 'blind': 'window', 'bottle': 'water bottle', 'drinking': 'water bottle',
       'door': 'doors', 'eating': 'food', 'burp': 'food', 'plastic': 'food', 'radio': 'radio', 'tv': 'TV', 'car-drive': 'car (outside?)',
       'dog': 'outside?', 'alarm': 'alarm clock/bed?', 'police': 'outside?', 'doorbell': 'front door?'}
def guess(name):
    n = name.lower()
    for rx, cat, loc in CAT:
        if re.search(rx, n):
            if not loc:
                loc = next((v for k, v in LOC.items() if k in n), '')
            return (cat if cat.endswith('?') else cat + '?'), (loc + '?') if loc and not loc.endswith('?') else loc
    return 'unknown?', ''

raw = list(csv.DictReader(open(sys.argv[1])))
refs = list(csv.DictReader(open(sys.argv[2])))
by = collections.defaultdict(list)
for r in refs: by[r['clip']].append(r)
out = []
for r in raw:
    rs = by.get(r['name'], [])
    reg = [x for x in rs if x['script'] == 'ES3ReferenceMgr']
    real = [x for x in rs if x['script'] != 'ES3ReferenceMgr']
    agg = collections.OrderedDict()
    for x in real:
        key = (x['scene'], x['script'] or 'AudioSource', x['field'].split('[')[0], x['object_path'].split('/')[-1] if x['kind'].startswith('Audio') else '')
        agg[key] = agg.get(key, 0) + 1
    used = '; '.join('%s: %s%s%s%s' % (s, sc, '.' + f if f != 'm_audioClip' else '', (' on ' + o) if o else '', ' x%d' % n if n > 1 else '') for (s, sc, f, o), n in agg.items())
    cat, loc = guess(r['name'])
    note = []
    if not real: note.append('no reference from AudioSource/MonoBehaviour field (may be loaded by name or unused)' + ('; listed only in ES3ReferenceMgr' if reg else ''))
    if r['identical_to']: note.append('byte-identical decode to ' + r['identical_to'])
    if 'y2mate' in r['name'] or r['name'].startswith('370937__'): note.append('name shows third-party origin (download/Freesound id)')
    out.append(collections.OrderedDict(
        path_id=r['path_id'], name=r['name'], container=r['asset_file'] + ' -> ' + r['resource_file'] + '@' + str(r['resource_offset']),
        channels=r['channels'], sample_rate_hz=r['frequency_hz'], bits=r['bits_per_sample'], length_s=r['length_s'],
        samples=round(float(r['decoded_length_s']) * int(r['frequency_hz'])), compression_format=r['compression_format'], load_type=r['load_type'],
        preload=r['preload_audio_data'], load_in_background=r['load_in_background'], is_3d_legacy=r['legacy_3d'], stream_bytes=r['resource_size_bytes'],
        category=cat, surface_or_location=loc, referenced_by_n=len(real), note='; '.join(note),
        asset_file=r['asset_file'], ambisonic=r['ambisonic'], decoded_peak_dbfs=r['decoded_peak_dbfs'], decoded_rms_dbfs=r['decoded_rms_dbfs'],
        integrated_lufs=r['integrated_lufs'], looks_looped=r['looks_looped'], loop_seam_ratio=r['loop_seam_ratio'], used_by=used,
        in_es3_registry=('yes' if reg else 'no'), wav_file=r['wav_file'], wav_sha1=r['wav_sha1']))
out.sort(key=lambda x: (x['asset_file'], x['name']))
with open(sys.argv[3], 'w', newline='') as fh:
    w = csv.DictWriter(fh, list(out[0].keys())); w.writeheader(); w.writerows(out)
print(len(out), 'rows; unreferenced:', sum(1 for o in out if o['referenced_by_n'] == 0))
