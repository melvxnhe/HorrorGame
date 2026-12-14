// IwDopplerGuard.cs  -  the Doppler guard of the town's moving sources (S§10.2, the FtfVehicleSpawner pattern; review M5): a source that
// jumps (the listener teleported, a voice handed to another vehicle or train) plays at dopplerLevel 0 for 2 frames, then gets its own
// level back, so the jump is not heard as a pitch sweep. No allocation after construction.
using UnityEngine;

namespace Iwatsuki
{
    public sealed class IwDopplerGuard
    {
        public const int Frames = 2;
        readonly AudioSource[] src;
        readonly float[] level;
        readonly int[] off;

        public IwDopplerGuard(params AudioSource[] sources)
        {
            src = sources; level = new float[src.Length]; off = new int[src.Length];
            for (int i = 0; i < src.Length; i++) level[i] = src[i] != null ? src[i].dopplerLevel : 0f;
        }

        /// <summary>Times a source was zeroed (tests).</summary>
        public int Guarded { get; private set; }

        public void Jump(int i)
        {
            if (i < 0 || i >= src.Length || src[i] == null) return;
            src[i].dopplerLevel = 0f; off[i] = Frames; Guarded++;
        }

        public void JumpAll() { for (int i = 0; i < src.Length; i++) Jump(i); }

        /// <summary>Once per frame: counts the guarded frames down and restores the level.</summary>
        public void Tick()
        {
            for (int i = 0; i < src.Length; i++)
                if (off[i] > 0 && --off[i] == 0 && src[i] != null) src[i].dopplerLevel = level[i];
        }
    }
}
