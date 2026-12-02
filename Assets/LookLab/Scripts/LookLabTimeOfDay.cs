// LookLabTimeOfDay.cs  -  demo only. Tells the rigs of a scene whether it is the night variant: FtfViewpointRig.SetDark(true) selects the
// dark preset (WalkingDark / SeatedDarkNoGain / DrowsyBedDark, gain x2.0 or x1.0 seated, §4.2, §10.5) and the night head-bob lateral
// amplitude (§8.1). FtfViewpointRig.dark is not serialized, so the assembler cannot store it in the scene: this component applies it
// when the scene starts (before FtfRigSwitcher.Start picks the first rig).
using UnityEngine;

namespace LookLab
{
    [DefaultExecutionOrder(-100)]
    public class LookLabTimeOfDay : MonoBehaviour
    {
        public bool night;
        public FtfViewpointRig[] rigs = new FtfViewpointRig[0];

        public string Name { get { return night ? "night" : "evening"; } }

        void Awake() { Apply(); }

        public void Apply()
        {
            if (rigs == null) return;
            foreach (var r in rigs) if (r != null) r.SetDark(night);
        }

        public void SetNight(bool value) { night = value; Apply(); }
    }
}
