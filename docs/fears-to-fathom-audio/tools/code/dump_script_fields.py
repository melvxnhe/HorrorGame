"""T12: dump serialized fields of the audio-relevant MonoBehaviours in the Ep 1 scenes (Unity 2018.4 Mono build).
Reads game data from argv; writes a JSON dump to the given output path (keep it in WORK, it is not committed).
No game data is embedded here. String fields longer than 40 characters are cut (subtitle text must not be copied).

Usage: python -I dump_script_fields.py <..._Data folder> <out.json> [ClassName ...]
Without class names: a default list of the scripts analysed in scripts_analysis.md.
Also writes, per scene: a census of all MonoBehaviour classes (script name -> count, active count),
UnityEvent persistent calls that target AudioSource / audio methods, VideoPlayer audio settings, and VideoClip audio tracks."""
import sys, os, json, struct, collections
import UnityPy
from UnityPy.helpers.TypeTreeGenerator import TypeTreeGenerator

data, outp = sys.argv[1:3]
WANT = set(sys.argv[3:]) or {
    'FirstPersonAIO', 'FirstPersonController', 'soundManager', 'audioControl', 'alarmSoundFadeIn', 'bedSwitchDark',
    'horrorEventsHandler', 'jumpscareCube', 'parentsRoomGrandpa', 'invaderSeenFromParents', 'footstepsTrigger',
    'CameraShake', 'radio', 'tvScript', 'sleepCamRaycast', 'bookClickDetector', 'Oven', 'food', 'sink', 'waterBottle',
    'carSpawner', 'carScript', 'copCar', 'EnableSound', 'audioList', 'Door', 'DoorHelloGrandpa', 'DoorRef',
    'showThisSub', 'typewriterEffect', 'introSubChain', 'gameManager', 'mainMenuManager', 'notifCaller', 'LeanPulse',
    'LeanPlaySound', 'LeanAudioSourceVolume', 'LeanButton', 'Button', 'EventTrigger', 'fovZoom', 'openBlinds',
    'FlickeringLight', 'LightFlicker', 'postVHSPro', 'isPlayerHere'}
SCENES = {'level0': 'main menu', 'level1': 'Scene 1', 'level2': 'Scene 1 Dark'}
ASSETS = ['resources.assets', 'sharedassets0.assets', 'sharedassets1.assets', 'sharedassets2.assets', 'globalgamemanagers.assets']

gen = TypeTreeGenerator('2018.4.14f1'); gen.load_local_game(os.path.dirname(data))
envs, index, own_file = {}, {}, {}
for f in list(SCENES) + ASSETS:
    env = UnityPy.load(os.path.join(data, f)); env.typetree_generator = gen; envs[f] = env
    for sf in env.files.values(): own_file[id(sf)] = f
    for o in env.objects: index[(f, o.path_id)] = o

tcache = {}
def tt(o):
    k = (own_file.get(id(o.assets_file)), o.path_id)
    if k not in tcache:
        try: tcache[k] = o.read_typetree()
        except Exception: tcache[k] = None
    return tcache[k]
def resolve(o, ptr):
    fid, pid = ptr.get('m_FileID', 0), ptr.get('m_PathID', 0)
    own = own_file.get(id(o.assets_file))
    if pid == 0: return None
    if fid == 0: return (own, pid)
    n = os.path.basename(o.assets_file.externals[fid - 1].path)
    for k in envs:
        if k.lower() == n.lower(): return (k, pid)
    return (n, pid)
def raw_script_ptr(o):
    b = o.get_raw_data(); fid, pid = struct.unpack_from('<iq', b, 16)
    return {'m_FileID': fid, 'm_PathID': pid}
def script_name(o):
    r = resolve(o, raw_script_ptr(o)); so = index.get(r) if r else None
    s = tt(so) if so is not None else None
    return s.get('m_ClassName', '?') if s else '?'

# per-file GameObject paths
paths = {}
def build_paths(f):
    gos, father, go_of_tr = {}, {}, {}
    for o in envs[f].objects:
        if o.type.name == 'GameObject': gos[o.path_id] = tt(o)
    for o in envs[f].objects:
        if o.type.name in ('Transform', 'RectTransform'):
            t = tt(o); g = t['m_GameObject']['m_PathID']; go_of_tr[o.path_id] = g; father[g] = t['m_Father']['m_PathID']
    def gpath(g):
        parts, seen = [], set()
        while g and g in gos and g not in seen:
            seen.add(g); parts.append(gos[g]['m_Name']); g = go_of_tr.get(father.get(g, 0), 0)
        return '/'.join(reversed(parts))
    def active(g):
        seen = set()
        while g and g in gos and g not in seen:
            seen.add(g)
            if not gos[g]['m_IsActive']: return False
            g = go_of_tr.get(father.get(g, 0), 0)
        return True
    return gos, gpath, active

def describe_ptr(o, p, gpath):
    r = resolve(o, p)
    if r is None: return None
    t = index.get(r)
    if t is None: return 'ext:%s:%s' % r
    n = t.type.name
    if n == 'AudioClip':
        d = tt(t); return 'AudioClip:' + (d.get('m_Name', '?') if d else '?')
    if n == 'GameObject':
        return 'GameObject:' + (gpath(r[1]) if r[0] == own_file.get(id(o.assets_file)) else '?')
    if n in ('MonoScript',): return 'MonoScript'
    d = tt(t)
    if d and 'm_GameObject' in d:
        g = d['m_GameObject']['m_PathID']
        extra = (':' + script_name(t)) if n == 'MonoBehaviour' else ''
        return '%s%s@%s' % (n, extra, gpath(g) if r[0] == own_file.get(id(o.assets_file)) else '?')
    if d and 'm_Name' in d: return '%s:%s' % (n, d['m_Name'])
    return n

def clean(v, o, gpath, depth=0):
    if isinstance(v, dict):
        if set(('m_FileID', 'm_PathID')) <= set(v) and len(v) == 2: return describe_ptr(o, v, gpath)
        return {k: clean(x, o, gpath, depth + 1) for k, x in v.items() if k not in ('m_GameObject', 'm_Script')}
    if isinstance(v, list):
        if len(v) > 64: return ['<%d items>' % len(v)] + [clean(x, o, gpath, depth + 1) for x in v[:8]]
        return [clean(x, o, gpath, depth + 1) for x in v]
    if isinstance(v, str) and len(v) > 40: return v[:12] + '...<%d chars cut>' % len(v)
    if isinstance(v, float): return round(v, 5)
    return v

AUDIO_METHODS = {'Play', 'Stop', 'PlayOneShot', 'Pause', 'set_volume', 'set_enabled', 'PlayDelayed', 'set_mute'}
out = {'census': {}, 'scripts': [], 'audio_events': [], 'video_players': [], 'video_clips': []}
for f, scene in SCENES.items():
    gos, gpath, active = build_paths(f)
    census = collections.Counter(); census_act = collections.Counter()
    for o in envs[f].objects:
        if o.type.name == 'VideoPlayer':
            d = tt(o)
            if d:
                g = d['m_GameObject']['m_PathID']
                out['video_players'].append(dict(scene=scene, path=gpath(g), **{k: clean(d[k], o, gpath) for k in d if k not in ('m_GameObject',)}))
            continue
        if o.type.name != 'MonoBehaviour': continue
        d = tt(o)
        if d is None: census['?(unreadable)'] += 1; continue
        sn = script_name(o); g = d['m_GameObject']['m_PathID']
        census[sn] += 1
        if g in gos and active(g) and d.get('m_Enabled', 1): census_act[sn] += 1
        # UnityEvent persistent calls anywhere in the object
        def walk(v, fp=''):
            if isinstance(v, dict):
                if 'm_PersistentCalls' in v:
                    for c in v['m_PersistentCalls'].get('m_Calls', []):
                        tgt = describe_ptr(o, c.get('m_Target', {}), gpath) or ''
                        mn = c.get('m_MethodName', '')
                        if 'AudioSource' in tgt or mn in AUDIO_METHODS or 'Sound' in mn or 'Audio' in mn:
                            args = c.get('m_Arguments', {})
                            out['audio_events'].append(dict(scene=scene, owner=gpath(g), script=sn, field=fp, target=tgt, method=mn,
                                                             float_arg=args.get('m_FloatArgument'), bool_arg=args.get('m_BoolArgument'),
                                                             obj_arg=describe_ptr(o, args.get('m_ObjectArgument', {}), gpath)))
                for k, x in v.items(): walk(x, fp + '.' + k if fp else k)
            elif isinstance(v, list):
                for i, x in enumerate(v): walk(x, '%s[%d]' % (fp, i))
        walk(d)
        if sn in WANT:
            out['scripts'].append(dict(scene=scene, path=gpath(g), script=sn, path_id=o.path_id,
                                       go_active_in_hierarchy=bool(g in gos and active(g)), enabled=bool(d.get('m_Enabled', 1)),
                                       fields=clean(d, o, gpath)))
    out['census'][scene] = {k: [census[k], census_act[k]] for k in sorted(census)}
for f in ASSETS:
    for o in envs[f].objects:
        if o.type.name == 'VideoClip':
            d = tt(o)
            if d: out['video_clips'].append({k: clean(d[k], o, lambda g: '?') for k in d if k in (
                'm_Name', 'm_OriginalPath', 'm_FrameRate', 'm_FrameCount', 'm_AudioChannelCount', 'm_AudioSampleRate', 'm_AudioLanguage', 'm_Format')})
json.dump(out, open(outp, 'w'), indent=1, default=str)
print('scripts', len(out['scripts']), 'audio_events', len(out['audio_events']), 'video_players', len(out['video_players']), 'video_clips', len(out['video_clips']))
