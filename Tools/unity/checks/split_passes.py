# Splits a Unity .shader into one HLSL file per pass: CGINCLUDE + pass CGPROGRAM (pragmas stripped).
import re, sys, os
src, outdir = sys.argv[1], sys.argv[2]
text = open(src).read()
inc = re.search(r'CGINCLUDE(.*?)ENDCG', text, re.S).group(1)
progs = re.findall(r'CGPROGRAM(.*?)ENDCG', text, re.S)
base = os.path.splitext(os.path.basename(src))[0]
os.makedirs(outdir, exist_ok=True)
for n, p in enumerate(progs):
    body = '\n'.join(l for l in p.splitlines() if not l.strip().startswith('#pragma'))
    open(os.path.join(outdir, f'{base}_pass{n}.hlsl'), 'w').write('#line 1 "CGINCLUDE"\n' + inc + '\n#line 1 "PASS"\n' + body + '\n')
print(len(progs), 'passes')
