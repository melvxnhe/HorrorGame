import sys, os, UnityPy
d = sys.argv[1]
env = UnityPy.load(os.path.join(d,'sharedassets1.assets'))
for o in env.objects:
    if o.type.name=='AudioClip':
        c=o.read(); print(c.m_Name)
        s=c.samples; print(type(s), len(s)); 
        for k,v in list(s.items())[:1]: print(k,len(v), v[:4])
        break
