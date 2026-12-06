"""Distances between the AudioListener cameras (viewpoint rigs) and the AudioSources of each gameplay scene, and
the distance gain Unity's default rolloff gives at those distances. Also prints the world boxes of the audioControl
trigger volumes. T9 helper (findings_assets.md F§1, F§3). Reads game data from argv; writes nothing to the repo
and embeds no game data.

Usage: python -I source_geometry.py "<..._Data folder>" [--csv out.csv]

Rolloff model (Unity 2018.4 / FMOD, LIKELY per Unity documentation, not observed in this build):
  Logarithmic: g = 1 for d <= min, else min / d  (inverse distance, -6.02 dB per doubling, rolloff scale 1)
  Linear:      g = 1 for d <= min, else (max - d) / (max - min), 0 beyond max
  spatialBlend b mixes the 2D path (g = 1) and the 3D path: g_eff = (1 - b) + b * g
Occlusion is not modelled (Unity has none without a plugin; walls do not attenuate).
"""
import sys, os, math, csv
import numpy as np
import UnityPy

data = sys.argv[1]
out_csv = sys.argv[sys.argv.index('--csv') + 1] if '--csv' in sys.argv else None
SCENES = {'level1': 'Scene 1', 'level2': 'Scene 1 Dark'}
ROLL = {0: 'Logarithmic', 1: 'Linear', 2: 'Custom'}
SELECT = ('refg sound', 'Glass Shatter', 'Door Bell', 'Intruder', 'floor creaks', 'Parents Room Grandpa', 'D_AlarmClock', 'cop car', 'MAIN TV/VIDEO', 'D_Radio')


def qmat(q):
    x, y, z, w = q['x'], q['y'], q['z'], q['w']
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def gain(d, mn, mx, mode, blend):
    if mode == 1:
        g = 1.0 if d <= mn else max(0.0, (mx - d) / (mx - mn))
    else:
        g = 1.0 if d <= mn else mn / d
    return (1 - blend) + blend * g


def db(g):
    return 20 * math.log10(g) if g > 0 else float('-inf')


rows = []
for lv, scene in SCENES.items():
    env = UnityPy.load(os.path.join(data, lv))
    objs = {o.path_id: o for o in env.objects}
    gos, trs, tr_of_go = {}, {}, {}
    for pid, o in objs.items():
        if o.type.name == 'GameObject':
            gos[pid] = o.read_typetree()
        elif o.type.name in ('Transform', 'RectTransform'):
            t = o.read_typetree(); trs[pid] = t; tr_of_go[t['m_GameObject']['m_PathID']] = pid
    cache = {}

    def world(tp):  # 4x4 local-to-world of a Transform path id
        if tp in cache: return cache[tp]
        t = trs[tp]
        M = np.eye(4)
        R = qmat(t['m_LocalRotation']); s = t['m_LocalScale']
        M[:3, :3] = R @ np.diag([s['x'], s['y'], s['z']])
        p = t['m_LocalPosition']; M[:3, 3] = [p['x'], p['y'], p['z']]
        f = t['m_Father']['m_PathID']
        if f and f in trs: M = world(f) @ M
        cache[tp] = M
        return M

    def gpath(g):
        parts = []
        while g in gos:
            parts.append(gos[g]['m_Name'])
            f = trs[tr_of_go[g]]['m_Father']['m_PathID']
            g = trs[f]['m_GameObject']['m_PathID'] if f in trs else None
        return '/'.join(reversed(parts))

    def pos(g): return world(tr_of_go[g])[:3, 3]

    listeners, sources = [], []
    for pid, o in objs.items():
        n = o.type.name
        if n == 'AudioListener':
            g = o.read_typetree()['m_GameObject']['m_PathID']; listeners.append((gpath(g).split('/')[0], pos(g)))
        elif n == 'AudioSource':
            t = o.read_typetree(); g = t['m_GameObject']['m_PathID']
            blend = t['panLevelCustomCurve']['m_Curve'][0]['value']
            sources.append(dict(pid=pid, path=gpath(g), p=pos(g), mn=t['MinDistance'], mx=t['MaxDistance'],
                                mode=t['rolloffMode'], blend=blend, vol=t['m_Volume']))
    print('\n== %s: listener positions (m)' % scene)
    for name, p in listeners: print('  %-22s %s' % (name, np.round(p, 2)))
    print('== %s: 3D sources, distance d (m) and distance gain (dB) per listener' % scene)
    hdr = ''.join('%16s' % n[:15] for n, _ in listeners)
    print('  %-52s %5s %5s %s' % ('source (path_id)', 'min', 'blend', hdr))
    for s in sorted(sources, key=lambda s: s['path']):
        if s['blend'] <= 0: continue
        cells = ''
        for name, p in listeners:
            d = float(np.linalg.norm(s['p'] - p)); g = gain(d, s['mn'], s['mx'], s['mode'], s['blend'])
            cells += '%7.1f m %5.1f ' % (d, db(g))
            rows.append(dict(scene=scene, path_id=s['pid'], object_path=s['path'], listener=name, distance_m=round(d, 2),
                             min_distance=round(s['mn'], 3), rolloff=ROLL.get(s['mode']), spatial_blend=round(s['blend'], 3),
                             source_volume=round(s['vol'], 3), distance_gain_db=round(db(g), 1)))
        print('  %-52s %5.2f %5.2f %s' % (('%s (%d)' % (s['path'], s['pid']))[-52:], s['mn'], s['blend'], cells))
    # trigger volumes (BoxCollider bounds in world space) under TRIGGERS/: where the player stands when a scripted
    # sound fires. A virtual ear is put 1.41 m above the box centre (the strips sit ~0.45 m above the 2nd floor and
    # the FirstPersonAIO camera is ~1.86 m above the floor), and the distance to every 3D source is printed.
    print('== %s: trigger boxes under TRIGGERS/ (world centre, world size)' % scene)
    ears = []
    for pid, o in objs.items():
        if o.type.name != 'BoxCollider': continue
        t = o.read_typetree(); g = t['m_GameObject']['m_PathID']; path = gpath(g)
        if not path.startswith('TRIGGERS/'): continue
        M = world(tr_of_go[g]); c = t['m_Center']; sz = t['m_Size']
        wc = (M @ np.array([c['x'], c['y'], c['z'], 1.0]))[:3]
        ws = np.abs(M[:3, :3]) @ np.array([sz['x'], sz['y'], sz['z']])
        print('  %-50s centre %s size %s' % (path, np.round(wc, 2), np.round(ws, 2)))
        ears.append((path.split('/', 1)[1], wc + np.array([0, 1.41, 0])))
    print('== %s: distance (m) / distance gain (dB) from trigger ears to selected 3D sources' % scene)
    for s in sorted(sources, key=lambda s: s['path']):
        if s['blend'] <= 0: continue
        if not any(k in s['path'] for k in SELECT): continue
        cells = []
        for name, p in ears:
            d = float(np.linalg.norm(s['p'] - p)); g = gain(d, s['mn'], s['mx'], s['mode'], s['blend'])
            cells.append('%s %.1f/%.1f' % (name[:24], d, db(g)))
            rows.append(dict(scene=scene, path_id=s['pid'], object_path=s['path'], listener='trigger:' + name, distance_m=round(d, 2),
                             min_distance=round(s['mn'], 3), rolloff=ROLL.get(s['mode']), spatial_blend=round(s['blend'], 3),
                             source_volume=round(s['vol'], 3), distance_gain_db=round(db(g), 1)))
        print('  %s (%d):\n     %s' % (s['path'], s['pid'], ' | '.join(cells)))
    # door positions linked to audioControl (bedroom / parents)
    for pid, o in objs.items():
        if o.type.name == 'GameObject' and gos[pid]['m_Name'] in ('Door_Inside',) and pid in tr_of_go:
            print('  door %-60s at %s' % (gpath(pid), np.round(pos(pid), 2)))

if out_csv:
    with open(out_csv, 'w', newline='') as fh:
        w = csv.DictWriter(fh, list(rows[0].keys())); w.writeheader(); w.writerows(rows)
