"""T12: which colliders carry the PhysicMaterials that FirstPersonAIO maps to footstep sets (surface detection is a
downward raycast + collider.sharedMaterial lookup). Counts colliders per PhysicMaterial and scene and lists example paths.
Reads game data from argv; prints a summary; no game data is embedded here.
Usage: python -I dump_surfaces.py <..._Data folder>"""
import sys, os, collections
import UnityPy
from UnityPy.helpers.TypeTreeGenerator import TypeTreeGenerator

data = sys.argv[1]
SCENES = {'level0': 'main menu', 'level1': 'Scene 1', 'level2': 'Scene 1 Dark'}
COLL = ('BoxCollider', 'MeshCollider', 'CapsuleCollider', 'SphereCollider', 'TerrainCollider')
gen = TypeTreeGenerator('2018.4.14f1'); gen.load_local_game(os.path.dirname(data))
shared = {}
for f in ('sharedassets0.assets', 'sharedassets1.assets', 'sharedassets2.assets', 'resources.assets'):
    env = UnityPy.load(os.path.join(data, f))
    for o in env.objects:
        if o.type.name == 'PhysicMaterial':
            t = o.read_typetree(); shared[(f, o.path_id)] = t['m_Name']
for f, scene in SCENES.items():
    env = UnityPy.load(os.path.join(data, f)); env.typetree_generator = gen
    objs = list(env.objects); sf = objs[0].assets_file
    gos, father, go_of_tr = {}, {}, {}
    for o in objs:
        if o.type.name == 'GameObject': gos[o.path_id] = o.read_typetree()
        elif o.type.name in ('Transform', 'RectTransform'):
            t = o.read_typetree(); g = t['m_GameObject']['m_PathID']; go_of_tr[o.path_id] = g; father[g] = t['m_Father']['m_PathID']
    def gpath(g):
        parts, seen = [], set()
        while g and g in gos and g not in seen:
            seen.add(g); parts.append(gos[g]['m_Name']); g = go_of_tr.get(father.get(g, 0), 0)
        return '/'.join(reversed(parts))
    cnt, ex, trig = collections.Counter(), collections.defaultdict(list), 0
    for o in objs:
        if o.type.name not in COLL: continue
        t = o.read_typetree()
        if t.get('m_IsTrigger'): trig += 1; continue
        m = t.get('m_Material', {}); pid, fid = m.get('m_PathID', 0), m.get('m_FileID', 0)
        if pid == 0: name = '(none)'
        elif fid == 0: name = 'local:%d' % pid
        else:
            ext = os.path.basename(sf.externals[fid - 1].path).lower(); name = shared.get((ext, pid), '%s:%d' % (ext, pid))
        cnt[name] += 1
        if len(ex[name]) < 6: ex[name].append(gpath(t['m_GameObject']['m_PathID']))
    print('==', scene, 'solid colliders', sum(cnt.values()), 'triggers', trig)
    for k, v in cnt.most_common(): print('   %-16s %4d  e.g. %s' % (k, v, '; '.join(ex[k])))
