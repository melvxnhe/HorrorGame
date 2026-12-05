import sys, os, collections, UnityPy
d = sys.argv[1]
files = [f for f in sorted(os.listdir(d)) if f in ('globalgamemanagers','globalgamemanagers.assets','resources.assets') or f.startswith('level') and not '.' in f or f.startswith('sharedassets') and f.endswith('.assets')]
audio = {'AudioClip','AudioSource','AudioListener','AudioManager','AudioMixer','AudioMixerController','AudioMixerGroupController','AudioMixerSnapshotController','AudioReverbZone','AudioReverbFilter','AudioEchoFilter','AudioChorusFilter','AudioDistortionFilter','AudioHighPassFilter','AudioLowPassFilter','AudioMixerGroup','AudioMixerSnapshot','AudioBuildInfo','AudioListener'}
for f in files:
    env = UnityPy.load(os.path.join(d,f))
    c = collections.Counter()
    for o in env.objects:
        c[o.type.name]+=1
    print(f, sum(c.values()), {k:v for k,v in c.items() if 'Audio' in k or 'Mixer' in k or 'Reverb' in k}, 'unknown ids:', [k for k in c if k.isdigit()])
