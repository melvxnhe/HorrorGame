// IwTownHush.cs  -  the crickets stop (full review round 3, R3A-9; DECISIONS FR-418). OFF: "hush": {"enabled": false} in town_sound.json;
// the owner of the game decides, the console command `hush` plays it once for listening. In a few dark places, on some visits, the crickets
// fall silent for some seconds and come back one by one, as they do when somebody walks past. Nothing else happens: no sound is added and
// nothing is timed (audio rule 8). One roll of the dice per visit, then a long rest; never while a car or a train is near.
// Part of IwTownSoundscape, which passes the listener and multiplies the cricket bed by Gain. No allocation.
using UnityEngine;

namespace Iwatsuki
{
    public sealed class IwTownHush
    {
        readonly IwTownSoundProfile p;
        int inside = -1;
        float rest, t = -1f, quiet;
        uint dice;

        public IwTownHush(IwTownSoundProfile profile, int seed) { p = profile; dice = (uint)seed * 2654435761u + 12345u; }

        /// <summary>Linear level of the crickets now (1 = singing).</summary>
        public float Gain { get; private set; } = 1f;
        public bool Running { get { return t >= 0f; } }

        float Next() { dice = dice * 1664525u + 1013904223u; return (dice >> 8) / 16777216f; }

        /// <summary>One frame. singing: the crickets can be heard now; busy: a car or a train is near.</summary>
        public void Step(Vector3 ear, bool singing, bool busy, float dt)
        {
            if (Running) { Advance(dt); return; }
            rest = Mathf.Max(0f, rest - dt);
            int at = -1;
            for (int i = 0; i < p.hushPlaces.Length && at < 0; i++)
            {
                float dx = ear.x - p.hushPlaces[i].x, dz = ear.z - p.hushPlaces[i].y, r = p.hushPlaces[i].z;
                if (dx * dx + dz * dz <= r * r) at = i;
            }
            if (at == inside) return;
            inside = at;
            if (at >= 0 && singing && !busy && rest <= 0f && Next() < p.hushChance) Begin();
        }

        public void Begin() { if (Running) return; t = 0f; quiet = Mathf.Lerp(p.hushQuietMin, p.hushQuietMax, Next()); rest = p.hushRestSeconds; }

        void Advance(float dt)
        {
            t += dt;
            float back = t - p.hushFadeOut - quiet;
            if (back >= p.hushFadeIn) { t = -1f; Gain = 1f; return; }
            float db = back >= 0f ? Mathf.Lerp(-40f, 0f, back / p.hushFadeIn) : t < p.hushFadeOut ? Mathf.Lerp(0f, -40f, t / p.hushFadeOut) : -80f;
            Gain = db <= -80f ? 0f : FtfAudioMath.DbToLin(db);
        }
    }
}
