// TransitCommon.cs  -  what the taxi and the bus director share (Design/Transit/RUNTIME_CONTRACT.md "Game side"): the §8.1 fade grammar
// (1 s out, 0.5 s hold, 1 s in; the core's CarRideDirector timing), the scripted state around a fade (phone down, GameRoot.CarTransition,
// mode Scripted), putting the seated player down on the pavement (ground ray, capsule check, the car core's exit order), the player's
// pose and the interact press for a ride prompt. Static, no allocation (preallocated hit buffers).
using System.Collections;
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

        /// <summary>Around a get-in / get-out fade (as CarRideDirector.BeginScripted): phone down, CarTransition, mode Scripted.</summary>
        public static void BeginScripted(bool on)
        {
            var root = GameRoot.I;
            if (root == null) return;
            root.CarTransition = on;
            if (on) { if (root.PhoneMode != PhoneState.Down) root.SetPhone(PhoneState.Down); if (root.Mode == GameMode.Playing) root.SetMode(GameMode.Scripted); }
            else if (root.Mode == GameMode.Scripted) root.SetMode(GameMode.Playing);
        }

        public static CarPassenger Passenger()
        {
            var r = GameRoot.I;
            return r != null && r.Player != null ? r.Player.GetComponent<CarPassenger>() : null;
        }

        public static Transform PlayerTransform() { var r = GameRoot.I; return r != null && r.Player != null ? r.Player.transform : null; }

        /// <summary>The interact key was pressed for a ride prompt this frame: nothing targeted, interaction allowed, not the resume press.</summary>
        public static bool PromptPressed(Interactor ip)
        {
            var r = GameRoot.I;
            if (ip == null || ip.Current != null || GameInput.Interact == null) return false;
            if (r != null && !r.InteractAllowed) return false;
            if (GameRoot.InputConsumedThisFrame) return false;
            return GameInput.Interact.WasPressedThisFrame();
        }

        static readonly Collider[] overlap = new Collider[16];
        static readonly RaycastHit[] downHits = new RaycastHit[8];

        /// <summary>The ground under w (world), ignoring vehicles and Ignore Raycast; w itself when nothing is hit within 4 m.</summary>
        public static Vector3 Ground(Vector3 w)
        {
            int veh = LayerMask.NameToLayer("Vehicle");
            int mask = ~((1 << 2) | (veh >= 0 ? 1 << veh : 0));
            int n = Physics.RaycastNonAlloc(w + Vector3.up * 1.5f, Vector3.down, downHits, 4f, mask, QueryTriggerInteraction.Ignore);
            float best = float.MaxValue; Vector3 at = w;
            for (int i = 0; i < n; i++) if (downHits[i].distance < best) { best = downHits[i].distance; at = downHits[i].point; }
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

        /// <summary>Stands the seated player at the first free of `n` world candidates (else the first), facing yaw. False when not seated.</summary>
        public static bool PutDown(CarPassenger p, Vector3[] candidates, int n, Transform vehicle, float yaw)
        {
            if (p == null || !p.Active) return false;
            Vector3 feet = n > 0 ? Ground(candidates[0]) : p.player.transform.position;
            for (int i = 0; i < n; i++)
            {
                var g = Ground(candidates[i]);
                if (Free(g, vehicle, p.transform)) { feet = g; break; }
            }
            p.Alight(feet, yaw);
            return true;
        }

        /// <summary>Yaw (deg) of a horizontal direction.</summary>
        public static float YawOf(Vector3 d) { return Mathf.Atan2(d.x, d.z) * Mathf.Rad2Deg; }
    }
}
