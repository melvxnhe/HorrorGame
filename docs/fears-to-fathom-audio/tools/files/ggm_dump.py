import sys, os, json, UnityPy
d = sys.argv[1]
env = UnityPy.load(os.path.join(d,'globalgamemanagers'))
for o in env.objects:
    if o.type.name in ('AudioManager','BuildSettings'):
        print(o.type.name); print(json.dumps(o.read_typetree(), indent=1, default=str)[:3000])
