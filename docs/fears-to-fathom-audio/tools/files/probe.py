import sys, os, json, UnityPy
d = sys.argv[1]
env = UnityPy.load(os.path.join(d,'sharedassets1.assets'))
n=0
for o in env.objects:
    if o.type.name=='AudioClip':
        print(json.dumps(o.read_typetree(), indent=1, default=str)); break
env = UnityPy.load(os.path.join(d,'level1'))
for o in env.objects:
    if o.type.name=='AudioSource':
        print(json.dumps(o.read_typetree(), indent=1, default=str)); break
