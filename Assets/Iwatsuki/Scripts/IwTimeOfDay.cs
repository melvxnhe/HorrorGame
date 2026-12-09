// IwTimeOfDay.cs  -  tells the world scene whether it is the night variant (WORLD.md: evening = dusk 18:40, night = same world, lamps on).
// At Awake (before FtfRigSwitcher.Start picks the rig) it calls FtfViewpointRig.SetDark(night) on the rigs: WalkingDark preset with the
// x2.0 gain instead of WalkingLit x1.3 (§4.2, §10.5) and the night head-bob lateral amplitude 3 cm instead of 5 cm (§8.1). The dark flag of
// a rig is not serialized, so the builder cannot store it in the scene; this component applies it at run time (same reason as the Look Lab
// LookLabTimeOfDay, which the game must not reference). It also applies IwNightEmissives (night-only emissive materials).
using UnityEngine;

namespace Iwatsuki
{
    [DefaultExecutionOrder(-100)]
    [DisallowMultipleComponent]
    public class IwTimeOfDay : MonoBehaviour
    {
        public bool night;
        [Tooltip("Daytime scene (W33): the builder assigned day materials; IwNightEmissives is not applied.")] public bool day;
        public FtfViewpointRig[] rigs = new FtfViewpointRig[0];
        public IwNightEmissives emissives;

        public string Name { get { return night ? "night" : day ? "day" : "evening"; } }

        void Awake() { Apply(); }

        public void Apply()
        {
            if (rigs != null) foreach (var r in rigs) if (r != null) r.SetDark(night);
            if (emissives != null && !day) emissives.Apply(night);
        }

        public void SetNight(bool value) { night = value; Apply(); }
    }
}
