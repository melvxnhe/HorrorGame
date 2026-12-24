// TransitCommon.cs  -  what the taxi and the bus director share (Design/Transit/RUNTIME_CONTRACT.md "Game side"): the §8.1 fade grammar
// (1 s out, 0.5 s hold, 1 s in; the core's CarRideDirector timing), the scripted state around a fade (phone down, GameRoot.CarTransition,
// mode Scripted), putting the seated player down on the pavement (ground ray, capsule check, the car core's exit order), the player's
// pose and the interact press for a ride prompt, and when a stuck-ride escape may start. Static, no allocation (preallocated hit buffers).
using System.Collections;
using Iwatsuki;
using UnityEngine;

namespace Game
{
    public static class TransitCommon
    {
        public const float FadeOut = 1f, Hold = 0.5f, FadeIn = 1f;

        public static IEnumerator FadeTo(FtfScreenFade fade, float target, float seconds)
        {
            if (fade == null) yield break;
            float a0 = fade.Alpha;
            for (float t = 0f; t < seconds; t += Mathf.Min(Time.unscaledDeltaTime, 0.1f)) { fade.Alpha = Mathf.Lerp(a0, target, t / seconds); yield return null; }
            fade.Alpha = target;
        }

        public static IEnumerator WaitUnscaled(float s) { for (float t = 0f; t < s; t += Mathf.Min(Time.unscaledDeltaTime, 0.1f)) yield return null; }

        /// <summary>Around a get-in / get-out / skip fade of the taxi, the bus and the car: phone down, CarTransition, mode Scripted. Gives back
        /// only the Scripted mode it took itself (review CR-R1 #1, FR-45): a death card, the save ritual or a story scene that was already
        /// running, or that a load put there, keeps its mode.</summary>
        public static void BeginScripted(bool on)
        {
            var root = GameRoot.I;
            if (root == null) return;
            root.CarTransition = on;
            if (on)
            {
                if (root.PhoneMode != PhoneState.Down) root.SetPhone(PhoneState.Down);
                if (root.Mode == GameMode.Playing) { root.SetMode(GameMode.Scripted); tookScripted = root; }
            }
            else
            {
                if (tookScripted == root && root.Mode == GameMode.Scripted) root.SetMode(GameMode.Playing);
                tookScripted = null;
            }
        }
        static GameRoot tookScripted;           // the root whose Playing became Scripted here (a root of an unloaded scene never matches)

        /// <summary>A save was applied while a fade ran (GameState.Reset): the mode now belongs to the load, nothing is given back.</summary>
        public static void ForgetScripted() { tookScripted = null; }

        /// <summary>One short line for the player (GameHud toast): why something cannot be done, what a ride cost.</summary>
        public static void Tell(string line) { LastLine = line; var h = GameHud.I; if (h != null) h.Toast(line); }
        /// <summary>The last line told (tests).</summary>
        public static string LastLine { get; private set; }

        /// <summary>A stuck-ride escape (a fade, or a silent jump) may start now (review R2 #2): free play (mode Playing: not paused, not in
        /// a menu, not loading, not scripted), no get-in / get-out fade (CarTransition), no modal UI or dev console, no frozen card, and the
        /// director's own fade fully clear.</summary>
        public static bool EscapeAllowed(FtfScreenFade own)
        {
            var r = GameRoot.I;
            if (r == null || r.Mode != GameMode.Playing || r.CarTransition || r.UiModal || r.Frozen || GameRoot.DevConsoleOpen) return false;
            return own == null || own.Alpha <= 0f;
        }

        public static CarPassenger Passenger()
        {
            var r = GameRoot.I;
            return r != null && r.Player != null ? r.Player.GetComponent<CarPassenger>() : null;
        }

        public static Transform PlayerTransform() { var r = GameRoot.I; return r != null && r.Player != null ? r.Player.transform : null; }

        /// <summary>The interact key was pressed for a ride prompt this frame: nothing targeted, interaction allowed, not the resume press.
        /// With the phone in the hand the press puts it away first (Interactor.UsePressed, FR-240).</summary>
        public static bool PromptPressed(Interactor ip)
        {
            return ip != null && ip.Current == null && Interactor.UsePressed();
        }

        /// <summary>A ride prompt with a key may show now: a use is possible, also with the phone in the hand.</summary>
        public static bool PromptAllowed { get { var r = GameRoot.I; return r != null && (r.InteractAllowed || r.InteractFromPhone); } }

        /// <summary>Tests only: Interactor.UsePressed (so PromptPressed too) reports a press of E in this frame, after every guard of the real
        /// press. -1 = none.</summary>
        public static int SimulatedPressFrame = -1;

        static readonly Collider[] overlap = new Collider[16];
        static readonly RaycastHit[] downHits = new RaycastHit[8];

        /// <summary>A hit more than this far above the candidate's own height is a prop (a bench, a bin), not the ground (review R1 #12).</summary>
        public const float MaxStepUp = 0.4f;

        /// <summary>The ground under w (world), ignoring vehicles, Ignore Raycast and anything more than MaxStepUp above w (props: the player
        /// is never stood on a bench); w itself when nothing is hit within 4 m.</summary>
        public static Vector3 Ground(Vector3 w)
        {
            int veh = LayerMask.NameToLayer("Vehicle");
            int mask = ~((1 << 2) | (veh >= 0 ? 1 << veh : 0));
            int n = Physics.RaycastNonAlloc(w + Vector3.up * 1.5f, Vector3.down, downHits, 4f, mask, QueryTriggerInteraction.Ignore);
            float best = float.MaxValue; Vector3 at = w;
            for (int i = 0; i < n; i++)
            {
                if (downHits[i].point.y > w.y + MaxStepUp) continue;
                if (downHits[i].distance < best) { best = downHits[i].distance; at = downHits[i].point; }
            }
            return at;
        }

        /// <summary>Is there room for the player's capsule at feet (the vehicle and the player themselves do not count)?</summary>
        public static bool Free(Vector3 feet, Transform vehicle, Transform self)
        {
            const float r = 0.3f;
            int n = Physics.OverlapCapsuleNonAlloc(feet + Vector3.up * (r + 0.05f), feet + Vector3.up * (1.8f - r), r, overlap, ~(1 << 2), QueryTriggerInteraction.Ignore);
            for (int i = 0; i < n; i++)
            {
                var c = overlap[i];
                if (vehicle != null && c.transform.IsChildOf(vehicle)) continue;
                if (self != null && c.transform.IsChildOf(self)) continue;
                return false;
            }
            return true;
        }

        /// <summary>Clearance kept around a vehicle's body box (m): the capsule radius 0.3 plus 0.05 (review R2 #1).</summary>
        public const float BodyMargin = 0.35f;

        /// <summary>The vehicle's body box in its own axes: IwVehicleRig width x length around the root (as IwWorldBuilder builds the solid
        /// box collider), grown by BodyMargin. False when the vehicle has no IwVehicleRig.</summary>
        public static bool BodyHalf(Transform vehicle, out float hx, out float hz)
        {
            hx = hz = 0f;
            if (vehicle == null) return false;
            var vr = vehicle.GetComponent<IwVehicleRig>();
            if (vr == null) return false;
            hx = vr.width * 0.5f + BodyMargin; hz = vr.length * 0.5f + BodyMargin;
            return true;
        }

        /// <summary>Is the world point w inside the vehicle's body box (BodyHalf, the margin included)? Tested in the vehicle's axes, so it
        /// holds while the body collider is switched off for a seated passenger (review R2 #1).</summary>
        public static bool InsideBody(Vector3 w, Transform vehicle)
        {
            float hx, hz;
            return BodyHalf(vehicle, out hx, out hz) && InBox(w, vehicle, hx, hz);
        }

        /// <summary>The first free place among `n` world candidates (the vehicle's own colliders do not count, but never inside its body
        /// box, and only where the line from the body's side is clear: Reachable); when none is free, a ring around each candidate in turn (8 directions at 0.7 m and 1.4 m, the one pointing away from the
        /// vehicle first, then alternating to either side; the vehicle's colliders counting and its body box always excluded, even while
        /// its collider is off for the seated player: review R1 #12, R2 #1); else candidate 0. Ground height by Ground. No allocation.</summary>
        public static Vector3 FreeSpot(Vector3[] candidates, int n, Transform vehicle, Transform self, out bool free)
        {
            free = false;
            if (candidates == null || n <= 0) return self != null ? self.position : Vector3.zero;
            float hx, hz;
            bool box = BodyHalf(vehicle, out hx, out hz);
            for (int i = 0; i < n; i++)
            {
                var g = Ground(candidates[i]);
                if (box && (InBox(g, vehicle, hx, hz) || !Reachable(g, vehicle, self, hx, hz))) continue;
                if (Free(g, vehicle, self)) { free = true; return g; }
            }
            for (int i = 0; i < n; i++)
            {
                // the first direction points from the vehicle's centre through the candidate (the kerb side for a kerb-side exit)
                Vector3 outward = vehicle != null ? candidates[i] - vehicle.position : Vector3.forward;
                outward.y = 0f;
                if (outward.sqrMagnitude < 1e-4f) outward = vehicle != null ? -vehicle.right : Vector3.forward;
                float a0 = Mathf.Atan2(outward.x, outward.z);
                for (int ring = 1; ring <= 2; ring++)
                    for (int k = 0; k < 8; k++)
                    {
                        int step = (k + 1) / 2 * ((k & 1) == 1 ? 1 : -1);                   // 0, +1, -1, +2, -2, +3, -3, +4 (x 45 deg)
                        float a = a0 + step * (Mathf.PI / 4f), r = 0.7f * ring;
                        var g = Ground(candidates[i] + new Vector3(Mathf.Sin(a) * r, 0f, Mathf.Cos(a) * r));
                        if (box && (InBox(g, vehicle, hx, hz) || !Reachable(g, vehicle, self, hx, hz))) continue;   // R2 #1: never inside the body, solid or not, nor behind a wall
                        if (Free(g, null, self)) { free = true; return g; }                 // here the vehicle's own colliders count
                    }
            }
            return Ground(candidates[0]);
        }

        static readonly RaycastHit[] reachHits = new RaycastHit[8];

        /// <summary>Can the player get from the vehicle's side to w: nothing solid (but the vehicle and the player) on the line at 1 m height
        /// from the nearest point of the body (BodyHalf without the margin) to w? A spot behind a wall or a fence, or inside a building, is
        /// not a place to be put down (review R2 #1: the 1.4 m ring could reach through a wall up to 0.8 m thick). No allocation.</summary>
        static bool Reachable(Vector3 w, Transform vehicle, Transform self, float hx, float hz)
        {
            var l = vehicle.InverseTransformPoint(w);
            float bx = hx - BodyMargin, bz = hz - BodyMargin;
            Vector3 from = vehicle.TransformPoint(new Vector3(Mathf.Clamp(l.x, -bx, bx), 0f, Mathf.Clamp(l.z, -bz, bz)));
            from.y = w.y + 1f;
            Vector3 to = w + Vector3.up, d = to - from;
            float len = d.magnitude;
            if (len < 0.01f) return true;
            int veh = LayerMask.NameToLayer("Vehicle");
            int mask = ~((1 << 2) | (veh >= 0 ? 1 << veh : 0));
            int n = Physics.RaycastNonAlloc(from, d / len, reachHits, len, mask, QueryTriggerInteraction.Ignore);
            for (int i = 0; i < n; i++)
            {
                var c = reachHits[i].collider;
                if (c == null || c.transform.IsChildOf(vehicle)) continue;
                if (self != null && c.transform.IsChildOf(self)) continue;
                return false;
            }
            return true;
        }

        static bool InBox(Vector3 w, Transform vehicle, float hx, float hz)
        {
            var l = vehicle.InverseTransformPoint(w);
            return Mathf.Abs(l.x) < hx && Mathf.Abs(l.z) < hz;
        }

        /// <summary>Stands the seated player at the first free of `n` world candidates (FreeSpot: then a ring around them, else the first),
        /// facing yaw. False when not seated.</summary>
        public static bool PutDown(CarPassenger p, Vector3[] candidates, int n, Transform vehicle, float yaw)
        {
            if (p == null || !p.Active) return false;
            bool free;
            Vector3 feet = n > 0 ? FreeSpot(candidates, n, vehicle, p.transform, out free) : p.player.transform.position;
            p.Alight(feet, yaw);
            return true;
        }

        /// <summary>Yaw (deg) of a horizontal direction.</summary>
        public static float YawOf(Vector3 d) { return Mathf.Atan2(d.x, d.z) * Mathf.Rad2Deg; }
    }
}
