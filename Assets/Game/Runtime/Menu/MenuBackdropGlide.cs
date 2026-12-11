// MenuBackdropGlide.cs  -  the slow two-pose glide of the main-menu camera (RESEARCH_MENUS C.2; lead decision for Phase C): pose A to
// pose B over 40 s with smoothstep easing, hold 5 s, back over 40 s, hold 5 s, repeat. Translation under 1.5 m, yaw under 8 degrees, no
// roll, no head bob. Unscaled time (the menu also runs while the game is paused elsewhere). Moves the transform it sits on (the Menu
// rig: FtfViewpointRig with mouse look off never writes the rotation, so the glide owns it). Poses are chosen by the editor step
// (GameAssembler.Menus: Route 122 west of P7, looking east at the café) and checked there (FTF-CHECK).
using UnityEngine;

namespace Game
{
    [DisallowMultipleComponent]
    public sealed class MenuBackdropGlide : MonoBehaviour
    {
        public Vector3 positionA, positionB;
        [Tooltip("Euler angles (pitch, yaw, 0) of the two poses.")]
        public Vector3 eulerA, eulerB;
        public float travelSeconds = 40f, holdSeconds = 5f;

        float t;

        /// <summary>0..1 position on the A->B path for a time in the 90 s cycle (40 s A->B, 5 s hold, 40 s B->A, 5 s hold), smoothstep eased.</summary>
        public static float PathAt(float time, float travel, float hold)
        {
            float cycle = 2f * (travel + hold); if (cycle <= 0f) return 0f;
            float x = time % cycle; if (x < 0f) x += cycle;
            float u;
            if (x < travel) u = x / travel;
            else if (x < travel + hold) u = 1f;
            else if (x < 2f * travel + hold) u = 1f - (x - travel - hold) / travel;
            else u = 0f;
            return u * u * (3f - 2f * u);
        }

        public void Restart() { t = 0f; Apply(0f); }

        void OnEnable() { Apply(PathAt(t, travelSeconds, holdSeconds)); }

        void Update()
        {
            t += Mathf.Min(Time.unscaledDeltaTime, 0.1f);
            Apply(PathAt(t, travelSeconds, holdSeconds));
        }

        public void Apply(float s)
        {
            transform.SetPositionAndRotation(Vector3.Lerp(positionA, positionB, s),
                Quaternion.Euler(Mathf.LerpAngle(eulerA.x, eulerB.x, s), Mathf.LerpAngle(eulerA.y, eulerB.y, s), 0f));
        }
    }
}
