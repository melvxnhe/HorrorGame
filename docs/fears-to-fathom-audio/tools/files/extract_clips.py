"""Extract all AudioClips from a Unity 2018 build to WAV and write clips.csv.
Usage: python -I extract_clips.py <Data folder> <wav out dir> <csv out> [json out for (asset,pathid)->wavname]
No game data is embedded here."""
import sys, os, csv, json, hashlib, math
import numpy as np, soundfile as sf, pyloudnorm as pyln, UnityPy

COMP = {0:'PCM',1:'Vorbis',2:'ADPCM',3:'MP3',4:'VAG',5:'HEVAG',6:'XMA',7:'AAC',8:'GCADPCM',9:'ATRAC9'}
LOAD = {0:'DecompressOnLoad',1:'CompressedInMemory',2:'Streaming'}
ASSETS = ['resources.assets','sharedassets0.assets','sharedassets1.assets','sharedassets2.assets','globalgamemanagers.assets']

def db(x): return float('-inf') if x <= 0 else 20*math.log10(x)

def looped(x, sr):
    """Heuristic: loop seam is continuous if the jump last->first sample is small relative to local sample-to-sample
    variation, and the RMS of the last 20 ms is within 6 dB of the first 20 ms (or both below -70 dBFS)."""
    m = x.mean(axis=1) if x.ndim > 1 else x
    n = len(m)
    if n < int(0.2*sr): return 'no', float('nan')
    w = max(8, int(0.02*sr))
    head, tail = m[:w], m[-w:]
    loc = np.concatenate([np.abs(np.diff(head)), np.abs(np.diff(tail))])
    scale = max(np.mean(loc), 1e-6)
    ratio = abs(m[0]-m[-1]) / scale
    rh, rt = np.sqrt(np.mean(head**2)), np.sqrt(np.mean(tail**2))
    close = (abs(db(rh+1e-12)-db(rt+1e-12)) < 6) or (db(rh+1e-12) < -70 and db(rt+1e-12) < -70)
    return ('yes' if ratio <= 3 and close else 'no'), round(float(ratio), 2)

def main():
    data, outdir, csvp = sys.argv[1:4]
    mapp = sys.argv[4] if len(sys.argv) > 4 else None
    os.makedirs(outdir, exist_ok=True)
    rows, used_names, hashes, mapping, fails = [], {}, {}, {}, []
    for af in ASSETS:
        p = os.path.join(data, af)
        if not os.path.exists(p): continue
        env = UnityPy.load(p)
        for o in env.objects:
            if o.type.name != 'AudioClip': continue
            try:
                c = o.read()
                tt = o.read_typetree()
                res = tt.get('m_Resource', {})
                name = c.m_Name
                samples = c.samples
                if not samples: raise RuntimeError('no samples decoded')
                if len(samples) > 1: raise RuntimeError('multi-subsong %d' % len(samples))
                wav = list(samples.values())[0]
                sha = hashlib.sha1(wav).hexdigest()
                fname = name + '.wav'
                if fname in used_names:
                    fname = '%s__%s_%d.wav' % (name, af.replace('.assets', ''), o.path_id)
                used_names[fname] = 1
                with open(os.path.join(outdir, fname), 'wb') as fh: fh.write(wav)
                x, sr = sf.read(os.path.join(outdir, fname), always_2d=True)
                peak = float(np.max(np.abs(x))) if x.size else 0.0
                rms = float(np.sqrt(np.mean(x**2))) if x.size else 0.0
                length = len(x)/sr
                lufs = float('nan')
                if length >= 0.4:
                    try: lufs = pyln.Meter(sr).integrated_loudness(x)
                    except Exception as e: lufs = float('nan')
                lp, ratio = looped(x, sr)
                dup = hashes.get(sha, '')
                hashes.setdefault(sha, fname)
                mapping['%s:%d' % (af, o.path_id)] = {'name': name, 'wav': fname}
                rows.append(dict(name=name, asset_file=af, path_id=o.path_id, channels=tt['m_Channels'],
                    frequency_hz=tt['m_Frequency'], bits_per_sample=tt['m_BitsPerSample'], length_s=round(tt['m_Length'], 4),
                    compression_format=COMP.get(tt['m_CompressionFormat'], str(tt['m_CompressionFormat'])),
                    load_type=LOAD.get(tt['m_LoadType'], str(tt['m_LoadType'])),
                    preload_audio_data=tt['m_PreloadAudioData'], load_in_background=tt['m_LoadInBackground'],
                    ambisonic=tt['m_Ambisonic'], legacy_3d=tt['m_Legacy3D'], resource_size_bytes=res.get('m_Size', ''),
                    decoded_peak_dbfs=round(db(peak), 2), decoded_rms_dbfs=round(db(rms), 2),
                    integrated_lufs=(round(lufs, 2) if lufs == lufs else 'NaN'), looks_looped=lp, used_by='',
                    resource_file=res.get('m_Source', ''), resource_offset=res.get('m_Offset', ''), decoded_length_s=round(length, 4),
                    loop_seam_ratio=ratio, wav_file=fname, wav_sha1=sha, identical_to=dup))
            except Exception as e:
                fails.append((af, o.path_id, repr(e)))
                print('FAIL', af, o.path_id, repr(e), file=sys.stderr)
    cols = list(rows[0].keys())
    with open(csvp, 'w', newline='') as fh:
        w = csv.DictWriter(fh, cols); w.writeheader(); w.writerows(sorted(rows, key=lambda r: (r['asset_file'], r['name'])))
    if mapp: json.dump({'clips': mapping, 'failures': fails}, open(mapp, 'w'), indent=1)
    print('clips', len(rows), 'failures', len(fails))

main()
