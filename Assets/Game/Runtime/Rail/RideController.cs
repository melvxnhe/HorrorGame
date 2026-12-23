// RideController.cs  -  the ride in three phases (Design/Train/BUILD_PROMPT.md R5, "The ride (three phases)").
//   station scene, pull-out   PlatformTrain.Departing with the player inside a car -> the player is parented to the car with walking
//                             paused (looking stays free), the train leaves; after RailLayout.PullOutSeconds the carriage scene loads.
//   carriage scene, cruise    a still car at the origin; scenery strips slide past at the speed of the run (RailLayout.CruiseSpeed on
//                             the clock: accelerate, run at the speed that covers the leg's km in the timetable's time, brake for the
//                             next stop), cabin sound follows the speed, LCD and subtitles show the next stop. Free walking.
//                             RailLayout.PullInSeconds before the timetabled arrival the destination station loads.
//   destination, pull-in      the run's PlatformTrain is shown already braking (ArriveWithPlayer), the player is put back at the
//                             same place in the same car, walking paused until the doors open.
// Stops that are not built (Nanasato west of Iwatsuki, Toyoharu east of Higashi-Iwatsuki): at the end of the cruise a card says the
// player got off and took the next train back; the clock moves to that train and the player pulls into the station they came from
// (DECISIONS R-10). The card fare counts both legs (IcCard rideKm, R-5).
// The ride state lives in the save (GameState.Data.rail: rideStage, rideFrom, rideTo, rideRun, rideDir, rideCar, rideLocal, rideYaw),
// so every scene switch is a RailTravel load and a load in the carriage without a ride falls back to the Iwatsuki platform.
// A save load or the way to the title ends the ride (OnMode, finding 01-1): the routines stop with the first frame of the menu's fade.
// Announcements are text only (Japanese + English subtitles; voices wait for Melvin, ElevenLabs rule); no story content.
using System.Collections;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace Game
{
    public sealed class RideController : MonoBehaviour
    {
        public enum Role { Station, Carriage }
        public Role role = Role.Station;
        public TextAsset timetableJson;
        [Header("Carriage (RideWiring)")]
        public Transform car;                       // the static car of the carriage scene (car axes = scene axes)
        public TMP_Text[] lcd = new TMP_Text[0];    // one per Lcd quad
        public Transform[] speakers = new Transform[0];
        public float lcdSwapSeconds = 4f;

        public static RideController I { get; private set; }
        public static bool Riding { get; private set; }    // walking paused on a moving train (pull-out / pull-in)

        RailTimetable tt;
        GamePlayer player;
        Interactor interactor;
        bool busy, dropped;                         // dropped: a menu load took over; the routines are stopped, the player still sits in the car
        AudioSource roll, motor;
        float clackDist, secondClackIn = -1f;
        readonly RailJoints joints = new RailJoints(416); RailJoints.Hit joint;
        Image card;                                 // the black behind a card's text (RideBack)
        SaveSystem hookedSave;
        GameRoot hookedRoot;

        void Awake() { I = this; }
        void OnDestroy()
        {
            if (I == this) I = null; Riding = false;
            if (hookedSave != null) hookedSave.Restored -= OnRestored;
            if (hookedRoot != null) hookedRoot.ModeChanged -= OnMode;
        }
        void OnEnable() { PlatformTrain.Departing += OnDeparting; }
        void OnDisable() { PlatformTrain.Departing -= OnDeparting; }

        /// <summary>The menu loads a save or the title: nothing of the ride may count on or ask for a scene any more. The player stays in
        /// the car until the scene is replaced or the save is applied (OnRestored), or he would drop out of a moving train during the fade.</summary>
        void OnMode(GameMode prev, GameMode next)
        {
            if (next == GameMode.Loading || next == GameMode.Menu) { if (busy) { StopAllCoroutines(); dropped = true; } }
            else if (next == GameMode.Playing && dropped)
            {   // back in play without a new scene or save (the load failed)
                if (role == Role.Carriage) Fallback("a load during the ride failed"); else EndRide("a load during the ride failed");
            }
        }

        /// <summary>A save loaded into this same scene while a ride runs (pause menu -> Load): drop the ride, free the player (review R1 code #5).</summary>
        void OnRestored(SaveData d)
        {
            if (arrival != null) { StopCoroutine(arrival); arrival = null; }       // another game: its trip is not this one
            if (!busy || Time.timeSinceLevelLoad < 1f) return;            // the travel save that started this scene
            EndRide("a save was loaded during the ride");
        }

        void EndRide(string why)
        {
            StopAllCoroutines();
            dropped = false;
            Card(0f);
            if (Riding) Unlock();
            SceneryStrip.SetSpeedAll(0f);
            busy = false;
            Debug.Log("RideController: " + why + " - ride dropped");
        }

        /// <summary>Black over the world and the HUD but under the subtitles (order 20) and the menus. The fade of the rig switcher cannot do
        /// this: it is IMGUI, drawn over every canvas, so the card's text was never seen.</summary>
        void Card(float alpha)
        {
            if (card == null)
            {
                if (alpha <= 0f) return;
                var go = new GameObject("RideCard"); go.transform.SetParent(transform, false);
                var cv = go.AddComponent<Canvas>(); cv.renderMode = RenderMode.ScreenSpaceOverlay; cv.sortingOrder = 15;
                card = go.AddComponent<Image>(); card.raycastTarget = false;      // on the canvas object itself: always the full screen
            }
            card.color = new Color(0f, 0f, 0f, alpha);
            card.enabled = alpha > 0f;
        }

        RailTimetable TT
        {
            get
            {
                if (tt == null) tt = RailStation.Current != null && RailStation.Current.Timetable != null ? RailStation.Current.Timetable : RailTimetable.From(timetableJson);
                return tt;
            }
        }

        GamePlayer Player { get { if (player == null) player = InteractionUtil.Player(); return player; } }

        IEnumerator Start()
        {
            hookedSave = SaveSystem.Instance;
            if (hookedSave != null) hookedSave.Restored += OnRestored;
            hookedRoot = GameRoot.I;
            if (hookedRoot != null) hookedRoot.ModeChanged += OnMode;
            yield return null;                                   // after SaveSystem.Start applied the travel save
            yield return null;
            while (hookedRoot != null && hookedRoot.Mode == GameMode.Loading) yield return null;   // the menu applies another save first: the state still is the old game's
            var r = IcCard.Rail;
            if (role == Role.Carriage)
            {
                if (r.rideStage != "cruise" || string.IsNullOrEmpty(r.rideFrom)) { Fallback("no ride in progress"); yield break; }
                StartCoroutine(Cruise());
            }
            else if (r.rideStage == "pullin" && RailStation.Current != null && r.rideTo == RailStation.Current.stationId)
                StartCoroutine(PullIn());
        }

        // ------------------------------------------------------------------ locking the player to a moving car

        void Lock(Transform carT, Vector3 local, float yaw)
        {
            var p = Player; if (p == null || carT == null || !carT.gameObject.activeInHierarchy) return;
            p.Controller.enabled = false;
            if (interactor == null) interactor = FindFirstObjectByType<Interactor>();
            if (interactor != null) interactor.enabled = false;
            p.transform.SetParent(carT, true);
            local.y = RailLayout.CarFloorY;
            p.Teleport(carT.TransformPoint(local), carT.eulerAngles.y + yaw, 0f);
            Riding = true;
        }

        void Unlock()
        {
            var p = Player;
            if (p != null)
            {
                var runtime = GameObject.Find("IwatsukiRuntime");
                p.transform.SetParent(runtime != null ? runtime.transform : null, true);
                p.transform.rotation = Quaternion.Euler(0f, p.transform.eulerAngles.y, 0f);
                p.Controller.enabled = true;
            }
            if (interactor != null) interactor.enabled = true;
            Riding = false;
        }

        // ------------------------------------------------------------------ pull-out (station)

        void OnDeparting(PlatformTrain pt)
        {
            if (role != Role.Station || busy || RailTravel.Busy) return;
            int carIdx; Vector3 lp; float ly;
            if (!pt.PlayerAboard(out carIdx, out lp, out ly)) return;
            StartCoroutine(PullOut(pt, carIdx, lp, ly));
        }

        IEnumerator PullOut(PlatformTrain pt, int carIdx, Vector3 lp, float ly)
        {
            busy = true;
            var st = RailStation.Current;
            string from = st != null ? st.stationId : RailNames.Iwatsuki;
            int run = pt.CurrentRun, dir = pt.Dir;
            var e = TT != null && run >= 0 && run < TT.Runs.Count ? TT.Runs[run] : null;
            string dest = e != null ? e.dest : (dir == 0 ? "kashiwa" : "omiya");
            string type = e != null ? e.type : "local";
            string to = RailNames.NextStop(from, dir, type);               // expresses pass Higashi-Iwatsuki (review R1 flow #6)
            if (string.IsNullOrEmpty(to)) { busy = false; yield break; }
            var carT = pt.Car(carIdx);
            Lock(carT, lp, ly);
            if (!Riding) { busy = false; yield break; }
            RailHooks.RaiseBoarded(from, run);
            Say("この電車は、" + RailNames.TypeAnnounceJa(type) + "、" + RailNames.DestJa(dest) + "行きです。次は、" + RailNames.Get(to).ja + "です。",
                AboardEn(type, dest, to), 7f);
            float t0 = 0f;
            while (t0 < RailLayout.PullOutSeconds) { if (RailTravel.InPlay) t0 += Time.deltaTime; yield return null; }     // game time: stops under the pause menu
            // load while still locked to the car: the scene is replaced anyway, and the player must not drop out of a moving train
            // during the fade (review R1 code #10)
            yield return Travel(() => RailTravel.Go(GameScenes.Train(RailTravel.TimeIn()), "", d =>
            {
                d.rail.rideStage = "cruise"; d.rail.rideFrom = from; d.rail.rideTo = to; d.rail.rideRun = run; d.rail.rideDir = dir;
                d.rail.rideCar = carIdx; d.rail.rideLocal = lp; d.rail.rideYaw = ly;
                Place(d, carT);
            }), () => Recover("the carriage could not be loaded"));
        }

        /// <summary>Asks for the next scene until it is taken. A refusal is normal in the frame the pause menu opens; after
        /// <see cref="RefusedSeconds"/> of play without a scene <paramref name="failed"/> runs, so that nobody stays in a train for good
        /// (finding 06-10). A load by the menu stops the caller (OnMode).</summary>
        public static IEnumerator Travel(System.Func<bool> go, System.Action failed)
        {
            float t = 0f;
            while (!go())
            {
                if (RailTravel.InPlay) t += Time.unscaledDeltaTime;
                if (t > RefusedSeconds || SaveSystem.Instance == null) { failed(); yield break; }
                yield return null;
            }
        }
        public const float RefusedSeconds = 5f;

        /// <summary>Where the player stands in the car, for the next scene. Someone who sits gets up into the aisle: the next car has no
        /// seat to sit on, and a standing capsule does not fit into a bench (finding 06-5; TrainSeat clears the crouch).</summary>
        void Place(SaveData d, Transform carT)
        {
            var p = Player; if (p == null || carT == null) return;
            var l = carT.InverseTransformPoint(p.transform.position);
            if (TrainSeat.AnySeated) l.z = Mathf.Clamp(l.z, -AisleHalf, AisleHalf);
            d.rail.rideLocal = l; d.rail.rideYaw = Mathf.DeltaAngle(carT.eulerAngles.y, p.Yaw);
        }
        const float AisleHalf = 0.40f;

        // ------------------------------------------------------------------ cruise (carriage)

        IEnumerator Cruise()
        {
            busy = true;
            var r = IcCard.Rail;
            var p = Player;
            if (p != null && car != null)
            {
                var local = r.rideLocal; local.y = RailLayout.CarFloorY;
                local.x = Mathf.Clamp(local.x, -RailLayout.CarBodyLength * 0.5f + 0.6f, RailLayout.CarBodyLength * 0.5f - 0.6f);
                local.z = Mathf.Clamp(local.z, -RailLayout.CarInnerWidth * 0.5f + 0.35f, RailLayout.CarInnerWidth * 0.5f - 0.35f);
                p.Teleport(car.TransformPoint(local), car.eulerAngles.y + r.rideYaw, 0f);
            }
            var tt0 = TT;
            if (tt0 == null || r.rideRun < 0 || r.rideRun >= tt0.Runs.Count) { Fallback("bad run"); yield break; }
            var dep = tt0.At(r.rideRun, r.rideFrom);
            var arr = tt0.At(r.rideRun, r.rideTo);
            double tDep = dep.dep, tArr = arr.arr;
            if (tArr <= tDep) tArr = tDep + 180.0;
            double cruiseEnd = tArr - RailLayout.PullInSeconds;
            float top = RailLayout.CruiseTop(RailNames.Km(r.rideFrom, r.rideTo) * 1000f, (float)(tArr - tDep));
            float sign = r.rideDir == 0 ? 1f : -1f;                       // the car's +x is east; westbound runs move -x
            var nextSt = RailNames.Get(r.rideTo);
            int side = RailStation.PlatformSideOf(r.rideTo, RailTimetable.TrackOf(r.rideTo, r.rideDir));
            bool doorsRight = (side < 0) == (r.rideDir == 0);              // platform on -z while moving +x = on the right
            Say("次は、" + nextSt.ja + "です。", "The next station is " + nextSt.en + ".", 5f);
            StartSounds();
            bool announced = false;
            float lcdT = 0f; int lcdPhase = -1;
            while (true)
            {
                double now = RailStation.Now;
                double left = tArr - now;
                float v = RailLayout.CruiseSpeed(now - tDep, left, top);
                SceneryStrip.SetSpeedAll(v * sign);
                CabinSound(v, v < top - 0.05f);
                lcdT -= Time.deltaTime;
                if (lcdT <= 0f) { lcdT = lcdSwapSeconds; lcdPhase = (lcdPhase + 1) % 3; Lcd(lcdPhase, nextSt, doorsRight, left < 60); }
                if (!announced && now >= cruiseEnd - 20.0)
                {
                    announced = true;
                    Say("まもなく、" + nextSt.ja + "です。お出口は" + (doorsRight ? "右側" : "左側") + "です。",
                        "We will soon arrive at " + nextSt.en + ". The doors on the " + (doorsRight ? "right" : "left") + " side will open.", 7f);
                    if (RailSounds.I != null && speakers.Length > 0) RailSounds.I.PlayAt("announce_chime", speakers[0].position, RailGroup.Positional, 0.6f, 3f);
                }
                if (now >= cruiseEnd || left < 2.0) break;
                yield return null;
            }
            r.rideKm += RailNames.Km(r.rideFrom, r.rideTo);
            if (RailNames.IsBuilt(r.rideTo))
            {
                string to = r.rideTo;
                yield return Travel(() => RailTravel.Go(GameScenes.Station(to, RailTravel.TimeIn()), "", d => { d.rail.rideStage = "pullin"; Place(d, car); }),
                                    () => Fallback("the station could not be loaded"));
                yield break;
            }
            yield return RideBack();
        }

        /// <summary>Unbuilt stop: a card, the clock moves to the next train back, the player pulls into the station they came from (R-10).</summary>
        IEnumerator RideBack()
        {
            var r = IcCard.Rail;
            var tt0 = TT;
            string at = r.rideTo, back = r.rideFrom;
            int dirBack = 1 - r.rideDir;
            double arrHere = tt0.At(r.rideRun, at).arr;
            int best = -1; double bestArr = double.MaxValue;
            for (int i = 0; i < tt0.Runs.Count; i++)
            {
                if (tt0.Runs[i].dir != dirBack) continue;
                var sAt = tt0.At(i, at); var sBack = tt0.At(i, back);
                if (!sAt.valid || !sBack.valid || sAt.dep < arrHere + 120.0) continue;
                if (sBack.arr < bestArr) { bestArr = sBack.arr; best = i; }
            }
            var name = RailNames.Get(at);
            while (!RailTravel.InPlay) yield return null;                    // the pause menu opened in this very frame
            if (hookedRoot != null) { hookedRoot.SetMode(GameMode.Scripted); hookedRoot.Blackout = true; }   // the card: no walking, no phone, no message, no pause menu for these seconds
            float roll0 = roll != null ? roll.volume : 0f, motor0 = motor != null ? motor.volume : 0f;       // he gets off: the train is not heard behind the card
            for (float t = 0f; t < 0.8f; )
            {
                t += Time.unscaledDeltaTime; float k = Mathf.Clamp01(t / 0.8f);
                Card(k);
                if (roll != null) roll.volume = roll0 * (1f - k);
                if (motor != null) motor.volume = motor0 * (1f - k);
                yield return null;
            }
            if (best < 0)
            {
                // no train back tonight: the card is settled for the km ridden and a taxi takes the player to Iwatsuki (review R1 #1/#12)
                int taxi = TaxiStand.FareFor(RailNames.Km(at, RailNames.Iwatsuki));
                yield return ShowCard(name.ja + "で降りましたが、戻りの電車はもうありません。タクシーで岩槻駅へ戻りました。",
                    "You got off at " + name.en + ". There are no more trains back tonight, so you took a taxi to Iwatsuki Station (" + IcCard.YenEn(taxi) + ").");
                IcCard.SettleWithoutGate();
                r.rideStage = ""; r.rideFrom = ""; r.rideTo = "";
                float drive = TaxiStand.MinutesFor(RailNames.Km(at, RailNames.Iwatsuki));
                yield return Travel(() => RailTravel.Go(GameScenes.Town(RailTravel.TimeIn(drive)), "fromstation", d => d.rail.cash = Mathf.Max(0, d.rail.cash - taxi), drive, true),
                                    () => Fallback("the town could not be loaded"));
                yield break;
            }
            yield return ShowCard(name.ja + "で降りて、戻りの電車に乗りました。", "You got off at " + name.en + " and took the next train back.");
            r.rideKm += RailNames.Km(at, back);
            float wait = Mathf.Max(0f, (float)((bestArr - RailLayout.PullInSeconds - RailStation.Now) / 60.0));   // the card stays black until the scene is replaced
            yield return Travel(() => RailTravel.Go(GameScenes.Station(back, RailTravel.TimeIn(wait)), "", d =>
            {
                d.rail.rideStage = "pullin"; d.rail.rideFrom = at; d.rail.rideTo = back; d.rail.rideRun = best; d.rail.rideDir = dirBack;
                Place(d, car);
            }, wait), () => Fallback("the station could not be loaded"));
        }

        /// <summary>One line on the black card, long enough to read it (about 15 characters a second).</summary>
        static IEnumerator ShowCard(string ja, string en)
        {
            float seconds = Mathf.Clamp(1f + en.Length / 15f, 3f, 10f);
            if (RailSubtitle.I != null) RailSubtitle.I.ShowMessage(ja, en, seconds + 1f);       // also with subtitles off; still there while the scene fades out
            for (float t = 0f; t < seconds; ) { if (RailTravel.InPlay) t += Time.unscaledDeltaTime; yield return null; }
        }

        // ------------------------------------------------------------------ pull-in (destination station)

        IEnumerator PullIn()
        {
            busy = true;
            var r = IcCard.Rail;
            var st = RailStation.Current;
            var tt0 = TT;
            if (st == null || tt0 == null || r.rideRun < 0 || r.rideRun >= tt0.Runs.Count) { Recover("bad run " + r.rideRun); yield break; }
            int track = st.TrackOfRun(tt0.Runs[r.rideRun]);                // the run's own track, as PlatformTrain collects it (R1 #7)
            PlatformTrain pt = null;
            foreach (var t in PlatformTrain.All) if (t != null && t.Track == track) pt = t;
            if (pt == null) { Recover("no train on track " + track); yield break; }
            var stop = tt0.At(r.rideRun, st.stationId);
            if (!stop.valid) { Recover("run " + r.rideRun + " does not stop here"); yield break; }
            float secs = Mathf.Max(6f, (float)(stop.arr - RailStation.Now));
            if (!pt.ArriveWithPlayer(r.rideRun, secs)) { Recover("the train could not be shown"); yield break; }
            yield return null;
            var carT = ActiveCar(pt, r.rideCar);                           // a 5-car set hides car index 4 (R1 code #1)
            if (carT == null) { Recover("no car to ride in"); yield break; }
            Lock(carT, r.rideLocal, r.rideYaw);
            if (!Riding) { Recover("could not lock to the car"); yield break; }
            // wait for the stop and the doors
            float guard = secs + 20f;
            while (guard > 0f && !(pt.State == PlatformTrain.Phase.Stopped && pt.DoorOpen > 0.6f)) { guard -= Time.deltaTime; yield return null; }
            bool ok = pt.State == PlatformTrain.Phase.Stopped;
            Unlock();
            r = IcCard.Rail;
            r.rideStage = ""; r.rideFrom = ""; r.rideTo = "";
            if (!ok) { Recover("the train did not stop"); yield break; }
            RailHooks.RaiseAlighted(st.stationId, r.rideRun);
            busy = false;
            arrival = StartCoroutine(SaveOnPlatform(pt));
        }

        Coroutine arrival;
        /// <summary>The autosave after a train trip (R2P-3), once the player has left the train: a save made inside would put him on the
        /// track bed after a load. Nothing when he stays aboard and rides on; the next arrival asks again.</summary>
        IEnumerator SaveOnPlatform(PlatformTrain pt)
        {
            int c; Vector3 lp; float ly;
            while (!busy && pt != null && pt.PlayerAboard(out c, out lp, out ly)) yield return null;
            arrival = null;
            if (!busy && SaveSystem.Instance != null) SaveSystem.Instance.RequestAutosave("");
        }

        static Transform ActiveCar(PlatformTrain pt, int want)
        {
            Transform best = null; int bd = int.MaxValue;
            for (int i = 0; i < 6; i++)
            {
                var c = pt.Car(i);
                if (c == null || !c.gameObject.activeInHierarchy) continue;
                int d = Mathf.Abs(i - want);
                if (d < bd) { bd = d; best = c; }
            }
            return best;
        }

        /// <summary>Something went wrong in a pull-in: clear the ride and put the player on the platform of this station.</summary>
        void Recover(string why)
        {
            Debug.LogWarning("RideController: " + why + " - player put on the platform");
            if (Riding) Unlock();
            var r = IcCard.Rail; r.rideStage = ""; r.rideFrom = ""; r.rideTo = "";
            busy = false;
            var st = RailStation.Current;
            var p = Player;
            // the nearest platform to where the player is (review R2 #7): at Iwatsuki P1 lies south of the track 1 / 2 midline
            bool p1 = st != null && st.stationId == RailNames.Iwatsuki && p != null && p.transform.position.z < (RailLayout.Track1Z + RailLayout.Track2Z) * 0.5f;
            var s = RailSpawn.Find(p1 ? "p1" : "island");
            if (s != null && p != null) p.Teleport(s.transform.position, s.transform.eulerAngles.y, 0f);
            else if (st == null) Fallback(why);
        }

        // ------------------------------------------------------------------ helpers

        void Fallback(string why)
        {
            Debug.LogWarning("RideController: " + why + " - back to the Iwatsuki platform");
            var r = IcCard.Rail; r.rideStage = "";
            Card(0f);
            SceneryStrip.SetSpeedAll(0f);
            if (hookedRoot != null && hookedRoot.Mode == GameMode.Scripted) hookedRoot.SetMode(GameMode.Playing);   // never leave the screen black (review R2 #2)
            dropped = false; busy = true;
            StartCoroutine(BackToPlatform());
        }

        IEnumerator BackToPlatform()
        {
            while (!RailTravel.Go(GameScenes.Station(RailNames.Iwatsuki, RailTravel.TimeIn()), "p1")) yield return new WaitForSecondsRealtime(0.5f);
        }

        /// <summary>The line on boarding; the type in small letters, as in the platform's announcement (PlatformTrain; R5U-4).</summary>
        public static string AboardEn(string type, string dest, string next)
        {
            return "This is the " + RailNames.TypeEn(type).ToLowerInvariant() + " train bound for " + RailNames.DestEn(dest) + ". The next station is " + RailNames.Get(next).en + ".";
        }
        static void Say(string ja, string en, float seconds) { if (RailSubtitle.I != null) RailSubtitle.I.Show(ja, en, seconds); }

        void Lcd(int phase, RailNames.Station next, bool right, bool soon)
        {
            string s = phase == 0 ? (soon ? "まもなく " : "次は ") + next.ja + "\n" + (right ? "右側のドアが開きます" : "左側のドアが開きます")
                     : phase == 1 ? next.kana + "\n" + next.number
                     : (soon ? "Arriving at " : "Next ") + next.en + "\n" + (right ? "Doors open on the right" : "Doors open on the left");
            foreach (var t in lcd) if (t != null) t.text = s;
        }

        void StartSounds()
        {
            if (RailSounds.I == null || car == null) return;
            // 2D beds around the player (SOUNDS.md "2D room bed"): as points in the middle of the car they stood 80 degrees to one side of a
            // bench, in one ear (finding 11-6)
            roll = RailSounds.I.Loop("cabin_roll", car, RailGroup.Positional, 6f, 0f);
            motor = RailSounds.I.Loop("cabin_motor", car, RailGroup.Positional, 6f, 0f);
        }

        // cabin_roll plays as a full stereo file now, without the loss of the point source: 0.63 (-4 dB) keeps it at about -24 LUFS, reached
        // at the usual running speed of the line and not above it. cabin_motor is mono: 0.7 takes the +3 dB of a mono file in 2D off again. The
        // motor works while the train speeds up or brakes and only hums between.
        const float RollGain = 0.63f, RollFullSpeed = 15f, MotorGain = 0.7f, MotorIdle = 0.35f;

        /// <summary>Volume of the rolling bed at a speed (before the clip gain).</summary>
        public static float RollVolume(float v) { return RollGain * Mathf.Lerp(0.05f, 1f, v / RollFullSpeed); }

        void CabinSound(float v, bool working)
        {
            float k = Mathf.Clamp01(v / RailLayout.VMax);
            if (roll != null) { roll.volume = RollVolume(v) * RailSounds.I.GainOf("cabin_roll"); roll.pitch = Mathf.Lerp(0.7f, 1.1f, k); }
            if (motor != null)
            {
                float want = v < 0.3f ? 0f : MotorGain * Mathf.Lerp(0.2f, 0.7f, k) * (working ? 1f : MotorIdle);
                motor.volume = Mathf.MoveTowards(motor.volume, want * RailSounds.I.GainOf("cabin_motor"), 1.5f * Time.deltaTime);
                motor.pitch = Mathf.Lerp(0.35f, 1.5f, k);
            }
            clackDist += v * Time.deltaTime;
            if (clackDist >= 25f && RailSounds.I != null && car != null)       // a rail joint every 25 m: two bogie hits
            {
                clackDist -= 25f; joint = joints.Next();
                Bogie(-6.5f * Mathf.Sign(v + 0.01f), 0.8f);
                secondClackIn = 2.1f / Mathf.Max(1f, v);                       // the other bogie (no coroutine per joint: R1 code #16)
            }
            if (secondClackIn >= 0f && (secondClackIn -= Time.deltaTime) < 0f && RailSounds.I != null && car != null)
                Bogie(6.5f, 0.7f);
        }
        void Bogie(float x, float level) { if (!joint.welded) RailSounds.I.PlayJoint(joint, car.TransformPoint(new Vector3(x, 0.4f, 0f)), level, 4f); }
    }
}
