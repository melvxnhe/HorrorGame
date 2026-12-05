"""Catalogue AudioSources, AudioListeners and every AudioClip reference (AudioSource.m_audioClip and MonoBehaviour fields)
of a Unity 2018 Mono build. Reads game data from argv; writes only catalogues. No game data is embedded here.
Usage: python -I catalogue_sources.py <Data folder> <out dir> <clipmap.json from extract_clips.py>
Outputs: sources.csv, listeners.csv, clip_refs.csv, scene_dump.json"""
import sys, os, csv, json, collections
import UnityPy
from UnityPy.helpers.TypeTreeGenerator import TypeTreeGenerator

data, out, clipmap = sys.argv[1:4]
def _scenes():  # levelN = build index N; names come from BuildSettings in globalgamemanagers
    for o in UnityPy.load(os.path.join(data, 'globalgamemanagers')).objects:
        if o.type.name == 'BuildSettings':
            return {'level%d' % i: os.path.splitext(os.path.basename(p))[0] for i, p in enumerate(o.read_typetree()['scenes'])}
SCENES = _scenes()
ASSETS = ['resources.assets', 'sharedassets0.assets', 'sharedassets1.assets', 'sharedassets2.assets', 'globalgamemanagers.assets']
ROLLOFF = {0: 'Logarithmic', 1: 'Linear', 2: 'Custom'}

gen = TypeTreeGenerator('2018.4.14f1'); gen.load_local_game(os.path.dirname(data))
envs, index = {}, {}   # file -> env ; (file,pid) -> object reader
for f in list(SCENES) + ASSETS:
    env = UnityPy.load(os.path.join(data, f)); env.typetree_generator = gen
    envs[f] = env
    for o in env.objects: index[(f, o.path_id)] = o
clips = {tuple(k.split(':')): v for k, v in json.load(open(clipmap))['clips'].items()}
clips = {(k[0], int(k[1])): v['name'] for k, v in clips.items()}

def sf_of(o): return o.assets_file
def ext_name(o, fid):
    if fid == 0: return o.assets_file.name if hasattr(o.assets_file, 'name') else None
    return os.path.basename(o.assets_file.externals[fid-1].path).lower()
def resolve(o, ptr, own):
    fid, pid = ptr['m_FileID'], ptr['m_PathID']
    if pid == 0: return None
    if fid == 0: return (own, pid)
    n = os.path.basename(o.assets_file.externals[fid-1].path)
    for k in envs:
        if k.lower() == n.lower(): return (k, pid)
    return (n, pid)

tcache = {}
def tt(o):
    k = (own_file[id(o.assets_file)], o.path_id)
    if k not in tcache:
        try: tcache[k] = o.read_typetree()
        except Exception as e: tcache[k] = None
    return tcache[k]

import struct
def raw_script_ptr(o):
    # MonoBehaviour layout is fixed: PPtr m_GameObject (4+8), m_Enabled (1, padded to 4), PPtr m_Script (4+8).
    # The typetree generator misreads m_Script here (bogus file id), so it is read from raw bytes.
    b = o.get_raw_data()
    fid, pid = struct.unpack_from('<iq', b, 16)
    return {'m_FileID': fid, 'm_PathID': pid}
def script_name(o, t):
    r = resolve(o, raw_script_ptr(o), own_file[id(o.assets_file)])
    so = index.get(r) if r else None
    if so is None: return '?'
    s = tt(so)
    return s.get('m_ClassName', '?') if s else '?'
own_file = {}
for f, env in envs.items():
    for sf_ in env.files.values():
        own_file[id(sf_)] = f

def walk_ptrs(v, path=''):
    if isinstance(v, dict):
        if set(('m_FileID', 'm_PathID')) <= set(v): yield path, v; return
        for k, x in v.items(): yield from walk_ptrs(x, path + '.' + k if path else k)
    elif isinstance(v, list):
        for i, x in enumerate(v): yield from walk_ptrs(x, '%s[%d]' % (path, i))

def curve_summary(c):
    ks = c['m_Curve']
    return [round(k['value'], 4) for k in ks], len(ks)

src_rows, lis_rows, ref_rows, dump = [], [], [], {}
failed_mb = []
for f in list(SCENES) + ASSETS:
    env = envs[f]; scene = SCENES.get(f, '(asset) ' + f)
    gos, trs, comps_of = {}, {}, collections.defaultdict(list)
    objs = list(env.objects)
    for o in objs:
        n = o.type.name
        if n == 'GameObject':
            t = tt(o); gos[o.path_id] = t
            for c in t['m_Component']:
                comps_of[o.path_id].append(c['component']['m_PathID'])
    tr_of_go, father, go_of_tr = {}, {}, {}
    for o in objs:
        if o.type.name in ('Transform', 'RectTransform'):
            t = tt(o); g = t['m_GameObject']['m_PathID']; tr_of_go[g] = o.path_id; go_of_tr[o.path_id] = g
            father[g] = t['m_Father']['m_PathID']
    def gpath(g):
        parts, seen = [], set()
        while g and g in gos and g not in seen:
            seen.add(g); parts.append(gos[g]['m_Name'])
            ft = father.get(g, 0); g = go_of_tr.get(ft, 0)
        return '/'.join(reversed(parts))
    def active_chain(g):
        seen = set()
        while g and g in gos and g not in seen:
            seen.add(g)
            if not gos[g]['m_IsActive']: return False
            g = go_of_tr.get(father.get(g, 0), 0)
        return True
    def scripts_on(g):
        out_ = []
        for pid in comps_of[g]:
            o = index.get((f, pid))
            if o is not None and o.type.name == 'MonoBehaviour':
                t = tt(o); out_.append(script_name(o, t) if t else '?(unreadable)')
        return out_
    def comp_names(g):
        return [index[(f, p)].type.name for p in comps_of[g] if (f, p) in index]
    for o in objs:
        n = o.type.name
        if n == 'AudioSource':
            t = tt(o); g = t['m_GameObject']['m_PathID']
            r = resolve(o, t['m_audioClip'], f)
            cn = clips.get(r, '') if r else ''
            if r and not cn: cn = '?%s:%s' % r
            pan = curve_summary(t['panLevelCustomCurve']); rm = t['rolloffMode']
            sp = curve_summary(t['spreadCustomCurve']); rv = curve_summary(t['reverbZoneMixCustomCurve'])
            src_rows.append(dict(scene=scene, object_path=gpath(g), path_id=o.path_id, clip_name=cn, enabled=bool(t['m_Enabled']),
                play_on_awake=t['m_PlayOnAwake'], loop=t['Loop'], volume=round(t['m_Volume'], 4), pitch=round(t['m_Pitch'], 4),
                spatial_blend=pan[0][0] if pan[1] == 1 else 'curve:' + str(pan[0]), priority=t['Priority'], mute=t['Mute'],
                min_distance=round(t['MinDistance'], 3), max_distance=round(t['MaxDistance'], 3), rolloff_mode=ROLLOFF.get(rm, rm),
                **{'custom_curve(y/n)': 'y' if rm == 2 else 'n'}, doppler=round(t['DopplerLevel'], 3),
                spread=sp[0][0] if sp[1] == 1 else 'curve:' + str(sp[0]), reverb_zone_mix=rv[0][0] if rv[1] == 1 else 'curve:' + str(rv[0]),
                bypass_effects=t['BypassEffects'], bypass_listener_effects=t['BypassListenerEffects'], bypass_reverb_zones=t['BypassReverbZones'],
                output_mixer_group='none' if t['OutputAudioMixerGroup']['m_PathID'] == 0 else str(t['OutputAudioMixerGroup']),
                go_active=bool(gos[g]['m_IsActive']), active_in_hierarchy=active_chain(g), go_layer=gos[g]['m_Layer'], go_tag=gos[g]['m_Tag'],
                spatialize=t['Spatialize'], pan2d=t['Pan2D'], scripts_on_object=';'.join(scripts_on(g)), components=';'.join(comp_names(g)),
                clip_ref=('none' if not r else 'ok')))
            if r and r in clips:
                ref_rows.append(dict(clip=cn, scene=scene, object_path=gpath(g), kind='AudioSource.m_audioClip', script='', field='m_audioClip'))
        elif n == 'AudioListener':
            t = tt(o); g = t['m_GameObject']['m_PathID']
            cam = [index[(f, p)] for p in comps_of[g] if (f, p) in index and index[(f, p)].type.name == 'Camera']
            cs = 'no camera on object'
            if cam:
                ct = tt(cam[0]); cs = 'camera enabled=%s depth=%s targetDisplay=%s' % (bool(ct['m_Enabled']), ct.get('m_Depth'), ct.get('m_TargetDisplay'))
            lis_rows.append(dict(scene=scene, object_path=gpath(g), enabled=bool(t['m_Enabled']), camera_state=cs,
                go_active=bool(gos[g]['m_IsActive']), active_in_hierarchy=active_chain(g), go_tag=gos[g]['m_Tag'], scripts_on_object=';'.join(scripts_on(g))))
        elif n == 'MonoBehaviour':
            t = tt(o)
            if t is None: failed_mb.append((f, o.path_id)); continue
            for fp, p in walk_ptrs({k: v for k, v in t.items() if k not in ('m_GameObject', 'm_Script')}):
                r = resolve(o, p, f)
                if r in clips:
                    g = t['m_GameObject']['m_PathID']
                    ref_rows.append(dict(clip=clips[r], scene=scene, object_path=gpath(g) if g in gos else '(no GameObject)', kind='MonoBehaviour field',
                        script=script_name(o, t), field=fp))
    # also dump GameObject count per scene
    dump[scene] = dict(file=f, gameobjects=len(gos))

def wcsv(name, rows):
    with open(os.path.join(out, name), 'w', newline='') as fh:
        w = csv.DictWriter(fh, list(rows[0].keys())); w.writeheader(); w.writerows(rows)
wcsv('sources.csv', src_rows); wcsv('listeners.csv', lis_rows); wcsv('clip_refs.csv', ref_rows)
json.dump(dict(scenes=dump, unreadable_monobehaviours=failed_mb), open(os.path.join(out, 'scene_dump.json'), 'w'), indent=1)
print('sources', len(src_rows), 'listeners', len(lis_rows), 'clip refs', len(ref_rows), 'unreadable MB', len(failed_mb))
