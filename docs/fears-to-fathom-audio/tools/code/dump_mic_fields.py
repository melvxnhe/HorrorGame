"""Dump the scene-serialized fields of the microphone mechanic (T11) from a Unity 2018.4 Mono build.

Reads game data from argv and prints JSON to stdout; embeds no game data. Run outside the data folder with -I:
  . WORK/venv/bin/activate
  python -I dump_mic_fields.py "<...>/Fears To Fathom_Data" > WORK/mic_fields.json

For every scene (level0..2) it lists each MonoBehaviour whose script is one of SCRIPTS with: object path,
GameObject active flag, active-in-hierarchy, component enabled flag, and all serialized fields (PPtrs resolved
to "<type> <object path>" inside the same scene). For micProcess it also dumps the referenced UI Slider
(min/max/value/wholeNumbers/direction) and the render mode of the Canvas above it.
"""
import sys, os, json, struct, collections
import UnityPy
from UnityPy.helpers.TypeTreeGenerator import TypeTreeGenerator

SCRIPTS = {'micInput', 'micProcess', 'openBlinds', 'CameraShake', 'helloGrandpaMesh', 'DoorHelloGrandpa',
           'callMumNotificationAleart', 'jumpscareCube'}
SCENES = {'level0': 'main menu', 'level1': 'Scene 1', 'level2': 'Scene 1 Dark'}
SHARED = ['globalgamemanagers.assets', 'sharedassets0.assets', 'sharedassets1.assets', 'sharedassets2.assets', 'resources.assets']
RENDER_MODE = {0: 'ScreenSpaceOverlay', 1: 'ScreenSpaceCamera', 2: 'WorldSpace'}
SLIDER_DIR = {0: 'LeftToRight', 1: 'RightToLeft', 2: 'BottomToTop', 3: 'TopToBottom'}

data = sys.argv[1]
gen = TypeTreeGenerator('2018.4.14f1'); gen.load_local_game(os.path.dirname(data))
envs, index = {}, {}
for f in list(SCENES) + SHARED:
    env = UnityPy.load(os.path.join(data, f)); env.typetree_generator = gen; envs[f] = env
    for o in env.objects: index[(f, o.path_id)] = o
own = {}
for f, env in envs.items():
    for sf in env.files.values(): own[id(sf)] = f

def tt(o):
    try: return o.read_typetree()
    except Exception as e: return {'_error': repr(e)}

def script_ptr(o):
    # MonoBehaviour header: PPtr m_GameObject (4+8), m_Enabled (1, padded to 4), PPtr m_Script (4+8).
    fid, pid = struct.unpack_from('<iq', o.get_raw_data(), 16)
    return fid, pid

def resolve(o, fid, pid):
    if pid == 0: return None
    f = own[id(o.assets_file)]
    if fid == 0: return (f, pid)
    n = os.path.basename(o.assets_file.externals[fid - 1].path).lower()
    for k in envs:
        if k.lower() == n: return (k, pid)
    return (n, pid)

def script_name(o):
    r = resolve(o, *script_ptr(o)); so = index.get(r) if r else None
    return tt(so).get('m_ClassName', '?') if so else '?'

out = {}
for f, scene in SCENES.items():
    objs = list(envs[f].objects)
    gos, father, go_of_tr = {}, {}, {}
    for o in objs:
        if o.type.name == 'GameObject': gos[o.path_id] = tt(o)
    for o in objs:
        if o.type.name in ('Transform', 'RectTransform'):
            t = tt(o); g = t['m_GameObject']['m_PathID']; go_of_tr[o.path_id] = g; father[g] = t['m_Father']['m_PathID']
    def gpath(g):
        parts = []
        while g in gos and len(parts) < 64:
            parts.append(gos[g]['m_Name']); g = go_of_tr.get(father.get(g, 0), 0)
        return '/'.join(reversed(parts))
    def active_chain(g):
        while g in gos:
            if not gos[g]['m_IsActive']: return False
            g = go_of_tr.get(father.get(g, 0), 0)
        return True
    def describe(o, ptr):
        r = resolve(o, ptr['m_FileID'], ptr['m_PathID'])
        if r is None: return None
        x = index.get(r)
        if x is None: return 'external %s:%s' % r
        t = tt(x)
        g = t.get('m_GameObject', {}).get('m_PathID') if x.type.name != 'GameObject' else x.path_id
        nm = script_name(x) if x.type.name == 'MonoBehaviour' else x.type.name
        return '%s @ %s' % (nm, gpath(g) if g in gos else t.get('m_Name', r))
    def clean(o, v):
        if isinstance(v, dict):
            if set(v) >= {'m_FileID', 'm_PathID'}: return describe(o, v)
            return {k: clean(o, x) for k, x in v.items()}
        if isinstance(v, list): return [clean(o, x) for x in v]
        return v
    rows = []
    for o in objs:
        if o.type.name != 'MonoBehaviour': continue
        sn = script_name(o)
        if sn not in SCRIPTS: continue
        t = tt(o); g = t['m_GameObject']['m_PathID']
        row = dict(script=sn, path_id=o.path_id, object=gpath(g), go_active=bool(gos[g]['m_IsActive']),
                   active_in_hierarchy=active_chain(g), enabled=bool(t['m_Enabled']),
                   fields=clean(o, {k: v for k, v in t.items() if k not in ('m_GameObject', 'm_Script', 'm_Enabled', 'm_EditorHideFlags', 'm_Name', 'm_EditorClassIdentifier')}))
        if sn == 'micProcess':
            r = resolve(o, t['soundSlider']['m_FileID'], t['soundSlider']['m_PathID'])
            s = index.get(r) if r else None
            if s is not None:
                st = tt(s); sg = st['m_GameObject']['m_PathID']
                row['slider'] = dict(object=gpath(sg), active_in_hierarchy=active_chain(sg), enabled=bool(st['m_Enabled']),
                                     minValue=st.get('m_MinValue'), maxValue=st.get('m_MaxValue'), value=st.get('m_Value'),
                                     wholeNumbers=st.get('m_WholeNumbers'), direction=SLIDER_DIR.get(st.get('m_Direction'), st.get('m_Direction')),
                                     interactable=st.get('m_Interactable'), fillRect=describe(s, st['m_FillRect']) if 'm_FillRect' in st else None)
                # nearest Canvas up the hierarchy
                cg = sg
                while cg in gos:
                    for c in gos[cg]['m_Component']:
                        x = index.get((f, c['component']['m_PathID']))
                        if x is not None and x.type.name == 'Canvas':
                            ct = tt(x)
                            row['slider']['canvas'] = dict(object=gpath(cg), render_mode=RENDER_MODE.get(ct['m_RenderMode'], ct['m_RenderMode']),
                                                           plane_distance=ct.get('m_PlaneDistance'), sorting_order=ct.get('m_SortingOrder'))
                            break
                    if 'canvas' in row['slider']: break
                    cg = go_of_tr.get(father.get(cg, 0), 0)
        rows.append(row)
    out[scene] = rows
json.dump(out, sys.stdout, indent=1, default=str)
