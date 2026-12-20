// BenchWait.cs  -  "sit and wait" on a platform bench (Design/Train/BUILD_PROMPT.md R4, default "real-time waits plus a bench skip").
// E on the bench: sit (the player moves to the nearer seat anchor, eye at the crouched height, walking off, looking free). While seated:
// E = wait for the next train: fade out, the game clock jumps to 60 s before the next arrival on any track of this station, fade in
// (DECISIONS R-15: the skip moves the shared game clock, so phone timers and the town clock move with it). Move or crouch = stand up.
// After the last train the bench says so and does not skip (real last trains, default "Last trains: real").
using System.Collections;
using UnityEngine;

namespace Game
{
    public sealed class BenchWait : Interactable
    {
        public Transform[] seats = new Transform[0];     // Seat (and Seat2 on back-to-back benches)
        public float fadeOut = 0.6f, hold = 0.4f, fadeIn = 1.0f;
        [Tooltip("Arrive this long before the train (s).")] public float leadSeconds = 60f;
        [Tooltip("No skip when the next train is closer than this (s).")] public float minSkip = 30f;

        static BenchWait seated;
        bool busy, standCooldown;
        bool ccWas;
        Interactor interactor;
        const string SeatedPrompt = "E  Wait for the next train     Move  Stand up";

        public static bool AnySeated { get { return seated != null; } }
        protected override string DefaultVerb { get { return "Sit"; } }
        public override bool CanInteract { get { return base.CanInteract && seated == null; } }

        public override void Interact(Interactor who)
        {
            var p = InteractionUtil.Player(who); if (p == null || seats.Length == 0) return;
            Transform best = null; float bd = float.MaxValue;
            foreach (var s in seats) { if (s == null) continue; float d = (s.position - p.transform.position).sqrMagnitude; if (d < bd) { bd = d; best = s; } }
            if (best == null) return;
            interactor = who;
            Sit(p, best);
            Raise("rest");
        }

        void Sit(GamePlayer p, Transform seat)
        {
            seated = this;
            var cc = p.Controller; ccWas = cc.enabled;
            Vector3 feet = seat.position; feet.y = RailLayout.PlatformTopY;      // seat anchors stand over the platform floor
            feet += seat.forward * 0.15f;                                         // knees in front of the seat edge
            p.Teleport(feet, seat.eulerAngles.y, 5f);
            cc.enabled = false;
            p.SetCrouched(true, true);                                            // crouched eye 1.05 m ~ seated eye height
            if (interactor != null) interactor.enabled = false;
            standCooldown = true;
        }

        void Stand()
        {
            var p = InteractionUtil.Player();
            if (p != null)
            {
                p.Controller.enabled = true;
                p.SetCrouched(false, false);
            }
            if (interactor != null) interactor.enabled = true;
            if (GameHud.I != null) GameHud.I.SetTarget(false, null);
            seated = null;
        }

        void Update()
        {
            if (seated != this || busy) return;
            var r = GameRoot.I;
            if (r != null && !r.Live) return;
            var p = InteractionUtil.Player();
            if (p == null) { seated = null; return; }
            if (!p.Crouched) p.SetCrouched(true, true);                          // the crouch toggle would stand the camera up: keep seated
            if (GameHud.I != null) GameHud.I.SetTarget(false, SeatedPrompt);
            GameInput.Ensure();
            if (standCooldown) { standCooldown = false; return; }                 // the E press that sat down is not also a wait
            if (GameInput.Move != null && GameInput.Move.ReadValue<Vector2>().sqrMagnitude > 0.25f) { Stand(); return; }
            if (GameInput.Interact != null && GameInput.Interact.WasPressedThisFrame()) StartCoroutine(Wait());
        }

        void OnDisable() { if (seated == this) Stand(); }

        /// <summary>Service seconds of the clock to jump to, or NaN when there is nothing to wait for (too soon / after the last train).</summary>
        public static double SkipTarget(RailTimetable tt, string station, double now, double lead, double minSkip, out bool serviceOver)
        {
            serviceOver = false;
            if (tt == null) return double.NaN;
            double best = double.MaxValue;
            for (int i = 0; i < tt.Runs.Count; i++)
            {
                var s = tt.At(i, station);
                if (!s.valid || s.arr < now) continue;
                if (s.arr < best) best = s.arr;
            }
            if (best == double.MaxValue) { serviceOver = true; return double.NaN; }
            double target = best - lead;
            if (target - now < minSkip) return double.NaN;
            return target;
        }

        IEnumerator Wait()
        {
            var st = RailStation.Current; if (st == null) yield break;
            double now = RailStation.Now; bool over;
            double target = SkipTarget(st.Timetable, st.stationId, now, leadSeconds, minSkip, out over);
            if (double.IsNaN(target))
            {
                if (GameHud.I != null) GameHud.I.Toast(over ? "There are no more trains today." : "The next train is due soon.");
                yield break;
            }
            busy = true;
            var fade = FindFirstObjectByType<FtfScreenFade>();
            for (float t = 0f; t < fadeOut; t += Time.unscaledDeltaTime) { if (fade != null) fade.Alpha = t / fadeOut; yield return null; }
            if (fade != null) fade.Alpha = 1f;
            float minutes = (float)((target - now) / 60.0);
            GameState.Data.clockMinutes += minutes;                                // keeps the day count (minutes may exceed 1440)
            RailHooks.RaiseWaitedOnBench(st.stationId, minutes);
            for (float t = 0f; t < hold; t += Time.unscaledDeltaTime) yield return null;
            for (float t = 0f; t < fadeIn; t += Mathf.Min(Time.unscaledDeltaTime, 0.1f)) { if (fade != null) fade.Alpha = 1f - t / fadeIn; yield return null; }
            if (fade != null) fade.Alpha = 0f;
            busy = false;
        }
    }
}
