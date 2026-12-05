"""Independent re-check of clips.csv / sources.csv: recount objects per class and compare 20 random rows (seeded) against fresh reads
(AudioClip via o.read() attributes + decoded WAV header; AudioSource via o.read() attributes).
Usage: python -I verify_catalogue.py <Data folder> <evidence/files dir> <clips dir>"""
import sys, os, csv, random, collections, wave, UnityPy
d, ev, cdir = sys.argv[1:4]
files = ['globalgamemanagers','level0','level1','level2','resources.assets','sharedassets0.assets','sharedassets1.assets','sharedassets2.assets']
cnt = collections.Counter(); clipobj = {}; srcobj = {}
for f in files:
    env = UnityPy.load(os.path.join(d, f))
    for o in env.objects:
        if o.type.name in ('AudioClip','AudioSource','AudioListener','AudioManager','AudioMixer','AudioReverbZone'): cnt[(o.type.name, f)] += 1
        if o.type.name == 'AudioClip': clipobj[(f, o.path_id)] = o
        if o.type.name == 'AudioSource': srcobj[(f, o.path_id)] = o
tot = collections.Counter()
for (k, f), v in cnt.items(): tot[k] += v
print('recount', dict(tot))
clips = list(csv.DictReader(open(os.path.join(ev, 'clips.csv')))); srcs = list(csv.DictReader(open(os.path.join(ev, 'sources.csv'))))
lis = list(csv.DictReader(open(os.path.join(ev, 'listeners.csv'))))
print('csv rows clips/sources/listeners', len(clips), len(srcs), len(lis))
assert (len(clips), len(srcs), len(lis)) == (tot['AudioClip'], tot['AudioSource'], tot['AudioListener'])
random.seed(1); bad = 0
for r in random.sample(clips, 20):
    o = clipobj[(r['container'].split(' -> ')[0], int(r['path_id']))].read()
    w = wave.open(os.path.join(cdir, [c for c in os.listdir(cdir) if c == (r['name'] + '.wav')][0] if os.path.exists(os.path.join(cdir, r['name'] + '.wav')) else r['name'] + '.wav'))
    ok = (o.m_Name == r['name'] and o.m_Channels == int(r['channels']) and o.m_Frequency == int(r['sample_rate_hz']) and w.getnchannels() == o.m_Channels
          and w.getframerate() == o.m_Frequency and abs(w.getnframes() / w.getframerate() - float(r['length_s'])) < 0.01)
    bad += not ok; print('clip', 'OK ' if ok else 'BAD', r['name'])
level = {'main menu': 'level0', 'Scene 1': 'level1', 'Scene 1 Dark': 'level2'}
for r in random.sample(srcs, 20):
    o = srcobj[(level[r['scene']], int(r['path_id']))].read()
    ok = (abs(o.m_Volume - float(r['volume'])) < 1e-3 and o.Loop == (r['loop'] == 'True') and o.m_PlayOnAwake == (r['play_on_awake'] == 'True')
          and abs(o.MinDistance - float(r['min_distance'])) < 1e-2 and o.Priority == int(r['priority']))
    bad += not ok; print('src', 'OK ' if ok else 'BAD', r['scene'], r['object_path'])
print('mismatches', bad)
