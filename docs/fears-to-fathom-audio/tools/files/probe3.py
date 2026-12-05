import sys, os, UnityPy, collections
d=sys.argv[1]
env=UnityPy.load(os.path.join(d,'level1'))
print([ (e.path if hasattr(e,'path') else e) for e in env.files.values()][:3])
f=list(env.files.values())[0]
print(type(f), getattr(f,'externals',None) and [e.path for e in f.externals])
n=0
for o in env.objects:
    if o.type.name=='MonoBehaviour':
        try:
            t=o.read_typetree(); print('typetree ok', list(t)[:8]); 
        except Exception as e: print('ERR',repr(e)[:200])
        m=o.read(); print(m.m_Script, ); 
        n+=1
        if n>=2: break
import UnityPy.helpers
print([x for x in dir(UnityPy.helpers) ])
