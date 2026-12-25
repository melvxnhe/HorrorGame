// IwHeadLamps.cs  -  tells the film of traffic signs (Iwatsuki/Asset with IW_RETRO) where the lit vehicles nearest to the viewer are, so that a sign lights up when a car comes from
// behind. Two places and directions as shader globals; no Light, no allocation. IwTrafficSystem offers its lit vehicles once a frame, only in scenes where a material asks for it
// (IwTrafficSystem.headLamps, set by the world builder), so without such a sign it costs nothing.
using UnityEngine;

namespace Iwatsuki
{
    public static class IwHeadLamps
    {
        const int Used = 2;                                  // as in the shader; one more is kept to fade the last one out before another takes its place
        const float Strength = 0.5f, Height = 0.65f, FadeOver = 6f;
        static readonly int At = Shader.PropertyToID("_IwHeadLamp"), Aim = Shader.PropertyToID("_IwHeadAim");
        static readonly Vector4[] at = new Vector4[Used], aim = new Vector4[Used];
        static readonly Vector3[] pos = new Vector3[Used + 1], dir = new Vector3[Used + 1];
        static readonly float[] far = new float[Used + 1];

        public static void Begin(float range) { for (int i = 0; i <= Used; i++) far[i] = range; }

        /// <summary>A vehicle with its lamps on: middle of its front on the ground, heading, metres from the viewer.</summary>
        public static void Offer(Vector3 front, Vector3 forward, float distance)
        {
            for (int i = 0; i <= Used; i++)
            {
                if (distance >= far[i]) continue;
                for (int j = Used; j > i; j--) { far[j] = far[j - 1]; pos[j] = pos[j - 1]; dir[j] = dir[j - 1]; }
                far[i] = distance; pos[i] = front; dir[i] = forward; return;
            }
        }

        public static void End()
        {
            for (int i = 0; i < Used; i++)
            {
                float w = Strength * Mathf.Clamp01((far[Used] - far[i]) / FadeOver);
                at[i] = new Vector4(pos[i].x, pos[i].y + Height, pos[i].z, w); aim[i] = new Vector4(dir[i].x, dir[i].y - 0.02f, dir[i].z, 0f);
            }
            Shader.SetGlobalVectorArray(At, at); Shader.SetGlobalVectorArray(Aim, aim);
        }

        public static void Clear() { Begin(0f); End(); }
    }
}
