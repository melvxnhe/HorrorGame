// BenchWait.cs  -  "sit and wait" on a platform bench (Design/Train/BUILD_PROMPT.md R4, default "real-time waits plus a bench skip").
// E on the bench: sit (the player moves to the nearer seat anchor, eye at the crouched height, walking off, looking free). While seated:
// E = wait for the next train: fade out, the game clock jumps to 60 s before the next arrival on the track the seat faces, fade in
// (DECISIONS R-13, FR-10: the skip goes through GameState.SkipMinutes, so phone calls, messages and the town clock move with it).
// Move = stand up. The prompt names the train E waits for; the phone, the pockets and the menus take the keys first, as everywhere.
// After the last train it skips to the first train of the next day (review R1: no dead end at 東岩槻 after 00:24).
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
        Interactor interactor;
        Transform seat;
        SaveSystem hooked;
        int[] tracks;                                    // of the seat, null = every track
        // what E does now, looked up once a second (Plan)
        double target = double.NaN; bool over; RailTimetable.Stop next;
        float planT; string line, handLine;                                       // handLine: with the phone in the hand (FR-240)

        public static bool AnySeated { get { return seated != null; } }
        /// <summary>The prompt line of the seated player ("" while nobody sits), for the smoke run.</summary>
        public static string SeatedLine { get { return seated != null && seated.line != null ? seated.line : ""; } }
        protected override string DefaultVerb { get { return "Sit and wait"; } }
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

        void Sit(GamePlayer p, Transform at)
        {
            seated = this; seat = at;
            var cc = p.Controller;
            Vector3 feet = seat.position; feet.y = RailLayout.PlatformTopY;      // seat anchors stand over the platform floor
            feet += seat.forward * 0.15f;                                         // knees in front of the seat edge
            p.Teleport(feet, seat.eulerAngles.y, 5f);
            cc.enabled = false;
            p.SetCrouched(true, true);                                            // crouched eye 1.05 m ~ seated eye height
            if (interactor != null) interactor.enabled = false;
            standCooldown = true;
            var st = RailStation.Current;
            tracks = st != null ? TracksFor(st.Timetable, st.stationId, seat.position.z, seat.forward.z, transform.position.z) : null;
            planT = 0f; line = null;
            GameState.Reset += OnReset;
            hooked = SaveSystem.Instance;
            if (hooked != null) hooked.Capturing += OnCapturing;
        }

        /// <summary>Another game was put into this scene (pause menu, Load): the save places the player, so nobody sits here any more
        /// (finding 01-9: he kept the switched-off controller and could not walk).</summary>
        void OnReset() { StopAllCoroutines(); busy = false; holdAlpha = 0f; Stand(); }

        /// <summary>A save made on the bench loads as a standing player, not as one who crouches in front of it.</summary>
        static void OnCapturing(SaveData d) { d.crouched = false; }

        void Stand()
        {
            GameState.Reset -= OnReset;
            if (hooked != null) hooked.Capturing -= OnCapturing;
            hooked = null;
            var p = InteractionUtil.Player();
            if (p != null)
            {
                p.Controller.enabled = true;
                p.ClearSpot();                                                    // out of the bench's own box first: inside it he stays crouched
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
            if (p == null) { Stand(); return; }
            if (!p.Crouched) p.SetCrouched(true, true);                          // the crouch toggle would stand the camera up: keep seated
            GameInput.Ensure();
            planT -= Time.deltaTime;
            if (planT <= 0f || line == null) { planT = 1f; Plan(); }
            bool act = r == null || r.InteractAllowed, hand = !act && r.InteractFromPhone;      // the phone in use, pockets, a note, a menu: E belongs to them
            if (GameHud.I != null) GameHud.I.SetTarget(false, act ? line : hand ? handLine : null);
            if (standCooldown) { standCooldown = false; return; }                 // the E press that sat down is not also a wait
            if ((r == null || r.MoveAllowed) && GameInput.Move != null && GameInput.Move.ReadValue<Vector2>().sqrMagnitude > 0.25f) { Stand(); return; }
            if ((act || hand && !ReferenceEquals(handLine, line)) && Interactor.UsePressed()) StartCoroutine(Wait());
        }

        /// <summary>Looks up the train E waits for and writes the prompt, once a second (the keys may be another device's by now).</summary>
        void Plan()
        {
            var st = RailStation.Current;
            next = default(RailTimetable.Stop); target = double.NaN; over = false;
            if (st != null) target = SkipTarget(st.Timetable, st.stationId, tracks, RailStation.Now, leadSeconds, minSkip, out over, out next);
            line = PromptLine(!double.IsNaN(target), over, next.valid ? RailNames.DestEn(next.dest) : null, GameInput.KeyLabel(GameInput.Interact), GameInput.KeyLabel(GameInput.Move));
            handLine = !next.valid || double.IsNaN(target) ? line : Interactor.HandLine(GameInput.Interact, false, over ? "Wait for the first train" : "Wait for the next train");
        }

        /// <summary>The seated prompt: E names the train it waits for (finding 06-17: the bench said "Sit" and the skip no direction).</summary>
        public static string PromptLine(bool canWait, bool serviceOver, string dest, string key, string move)
        {
            string stand = move + "  Stand up";
            if (dest == null) return stand;
            if (!canWait) return "The train to " + dest + " is due soon     " + stand;
            return key + "  Wait for the " + (serviceOver ? "first" : "next") + " train to " + dest + "     " + stand;
        }

        /// <summary>The tracks a seat waits for: the one it faces, when trains stop there; else those of its platform (a seat of the
        /// Iwatsuki island looks at track 2, which has none). Finding 06-8: back-to-back seats skipped to a train in the other direction.</summary>
        public static int[] TracksFor(RailTimetable tt, string station, float seatZ, float forwardZ, float benchZ)
        {
            var near = RailStation.PlatformTracksAt(station, benchZ);
            if (tt != null)
                foreach (int t in near)
                {
                    if ((RailStation.TrackZOf(station, t) - seatZ) * forwardZ <= 0f) continue;
                    for (int i = 0; i < tt.Runs.Count; i++)
                        if (RailStation.TrackOfRunAt(station, tt.Runs[i]) == t && tt.At(i, station).valid) return new[] { t };
                }
            return near.Length > 0 ? near : null;
        }

        void OnDisable() { if (seated == this) Stand(); }

        /// <summary>Service seconds of the clock to jump to, or NaN when the next train is too close. Only trains that stop on
        /// <paramref name="tracks"/> count (null = every track). After the last train of the service day it jumps to the first train of the
        /// next one (serviceOver = true): a dead end at 東岩槻 after 00:24 otherwise (review R1 code #2).</summary>
        public static double SkipTarget(RailTimetable tt, string station, int[] tracks, double now, double lead, double minSkip, out bool serviceOver, out RailTimetable.Stop next)
        {
            serviceOver = false; next = default(RailTimetable.Stop);
            if (tt == null) return double.NaN;
            double best = double.MaxValue, first = double.MaxValue; RailTimetable.Stop firstStop = default(RailTimetable.Stop);
            for (int i = 0; i < tt.Runs.Count; i++)
            {
                var s = tt.At(i, station);
                if (!s.valid) continue;
                if (tracks != null && System.Array.IndexOf(tracks, RailStation.TrackOfRunAt(station, tt.Runs[i])) < 0) continue;
                if (s.arr < first) { first = s.arr; firstStop = s; }
                if (s.arr < now) continue;
                if (s.arr < best) { best = s.arr; next = s; }
            }
            if (best == double.MaxValue)
            {
                if (first == double.MaxValue) { serviceOver = true; return double.NaN; }
                serviceOver = true;
                best = first + RailTimetable.Day; next = firstStop;            // tomorrow's first train (the clock keeps counting past 24:00)
            }
            double target = best - lead;
            if (target - now < minSkip) return double.NaN;
            return target;
        }

        /// <summary>Old form: every track.</summary>
        public static double SkipTarget(RailTimetable tt, string station, double now, double lead, double minSkip, out bool serviceOver)
        {
            RailTimetable.Stop n; return SkipTarget(tt, station, null, now, lead, minSkip, out serviceOver, out n);
        }

        float holdAlpha;
        void LateUpdate()
        {
            if (holdAlpha <= 0f) return;
            var g = GameRoot.I;
            var f = g != null && g.switcher != null ? g.switcher.fade : null;      // after FtfRigSwitcher pushed its own alpha (R1 code #8)
            if (f != null) f.Alpha = Mathf.Max(f.Alpha, holdAlpha);
        }

        IEnumerator Wait()
        {
            Plan();                                                               // for this very second
            var st = RailStation.Current; if (st == null) yield break;
            if (double.IsNaN(target))
            {
                if (GameHud.I != null) GameHud.I.Toast(next.valid ? "The next train is due soon." : "No train stops here.");
                yield break;
            }
            busy = true;
            var r = GameRoot.I;
            if (r != null) { r.SetMode(GameMode.Scripted); r.Blackout = true; }    // no phone, no save and no pause menu inside the skip; messages wait for the picture
            for (float t = 0f; t < fadeOut; ) { if (RailTravel.InPlay) t += Time.unscaledDeltaTime; holdAlpha = Mathf.Clamp01(t / fadeOut); yield return null; }
            holdAlpha = 1f;
            float minutes = Mathf.Max(0f, (float)((target - RailStation.Now) / 60.0));
            GameState.SkipMinutes(minutes);                                        // keeps the day count (minutes may exceed 1440)
            RailHooks.RaiseWaitedOnBench(st.stationId, minutes);
            for (float t = 0f; t < hold; ) { if (RailTravel.InPlay) t += Time.unscaledDeltaTime; yield return null; }
            for (float t = 0f; t < fadeIn; ) { if (RailTravel.InPlay) t += Mathf.Min(Time.unscaledDeltaTime, 0.1f); holdAlpha = 1f - t / fadeIn; yield return null; }
            holdAlpha = 0f;
            busy = false; planT = 0f;
            if (r != null && r.Mode == GameMode.Scripted) r.SetMode(GameMode.Playing);
            if (GameHud.I != null)
            {
                int track = RailStation.TrackOfRunAt(st.stationId, st.Timetable.Runs[next.run]);
                GameHud.I.Toast((over ? "The first train of the day: " : "Next: ") + RailTimetable.Hhmm(next.dep) + " " + RailNames.TypeEn(next.type)
                    + " for " + RailNames.DestEn(next.dest) + ", track " + track + ".");
            }
        }
    }
}
