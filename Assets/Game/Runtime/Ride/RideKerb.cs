// RideKerb.cs  -  kerbs under the wheels, up and down (finding 04-8 / 04-16; Design/Bike/PLAN.md "Camera": a kerb climb drops the eye).
// Fed with the controller's own movement (height change, flat travel, dt), so it works the same at 30, 60 and 144 fps:
//   up    the capsule rolls over a kerb edge within a few frames: more than 6.2 cm of rise over 0.15 m of travel (or 0.30 of the
//         travel, when one frame covers more). A 0.15 m kerb gives 0.13 m, a 0.08 m kerb 0.073 m, a 22 deg ramp 0.061 m.
//   down  the wheel leaves the edge and lands: a drop of 5 cm or more, faster than 1.1 m/s, that began less than 0.3 s ago and stops at
//         once. A ramp sinks for longer than that (or slower), so it never counts.
// After a hit 0.3 m of travel must pass before the next one. No Unity objects, no allocation after the constructor.
using UnityEngine;

namespace Game
{
    public sealed class RideKerb
    {
        public const float Rise = 0.062f, RiseShare = 0.30f, Drop = 0.05f, Block = 0.3f;
        const float Grid = 0.015f; const int Points = 10;         // window = Grid * Points = 0.15 m
        readonly float[] h = new float[Points];                   // height at every 0.015 m of travel, h[next] = the oldest
        int next;
        float y, rest, block, fallFrom, fallT, fallPeak;

        public void Reset() { Fill(0f); y = 0f; rest = 0f; block = 0f; fallT = 0f; fallPeak = 0f; }

        void Fill(float v) { for (int i = 0; i < Points; i++) h[i] = v; }

        /// <summary>One controller move: dy = height change, ds = flat travel (m), dt (s). Returns +1 on climbing a kerb, -1 on landing
        /// below one, else 0.</summary>
        public int Step(float dy, float ds, float dt)
        {
            if (dt <= 0f) return 0;
            if (ds > 1f || Mathf.Abs(dy) > 1f) { Reset(); return 0; }                            // moved by something else
            float y1 = y + dy, vy = dy / dt;
            bool wait = block > 0f;
            if (wait) block -= ds;
            // ---- up
            bool up = ds >= Grid * Points && dy > RiseShare * ds;
            float pos = rest + ds;
            while (pos >= Grid)
            {
                pos -= Grid;
                float at = Mathf.Lerp(y, y1, 1f - pos / ds);
                if (at - h[next] > Rise) up = true;
                h[next] = at; next = (next + 1) % Points;
            }
            rest = pos;
            // ---- down
            bool down = false;
            if (vy < -0.5f)
            {
                if (fallT <= 0f) { fallFrom = y; fallPeak = 0f; }
                fallT += dt; fallPeak = Mathf.Max(fallPeak, -vy);
            }
            else if (fallT > 0f)
            {
                down = fallFrom - y1 >= Drop && fallPeak > 1.1f && (fallT < 0.3f || fallPeak > 2.4f);
                fallT = 0f;
            }
            y = y1;
            if (wait) { Fill(y1); return 0; }                                                    // the rest of the same kerb
            if (!up && !down) return 0;
            block = Block; Fill(y1);
            return up ? 1 : -1;
        }
    }
}
