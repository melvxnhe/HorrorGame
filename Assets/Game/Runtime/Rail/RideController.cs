// RideController.cs  -  the ride in three phases (Design/Train/BUILD_PROMPT.md R5, "The ride (three phases)").
//   station scene, pull-out   PlatformTrain.Departing with the player inside a car -> the player is parented to the car with walking
//                             paused (looking stays free), the train leaves; after RailLayout.PullOutSeconds the carriage scene loads.
//   carriage scene, cruise    a still car at the origin; scenery strips slide past at the speed of the run (accelerate, run at VMax,
//                             brake for the next stop: v = min(Accel t, VMax, Brake t_left) on the clock), cabin sound follows
//                             the speed, LCD and subtitles show the next stop. Free walking. RailLayout.PullInSeconds before the
//                             timetabled arrival the destination station loads.
//   destination, pull-in      the run's PlatformTrain is shown already braking (ArriveWithPlayer), the player is put back at the
//                             same place in the same car, walking paused until the doors open.
// Stops that are not built (Shichiri west of Iwatsuki, Toyoharu east of Higashi-Iwatsuki): at the end of the cruise a card says the
// player got off and took the next train back; the clock moves to that train and the player pulls into the station they came from
// (DECISIONS R-10). The card fare counts both legs (IcCard rideKm, R-5).
// The ride state lives in the save (GameState.Data.rail: rideStage, rideFrom, rideTo, rideRun, rideDir, rideCar, rideLocal, rideYaw),
// so every scene switch is a RailTravel load and a load in the carriage without a ride falls back to the Iwatsuki platform.
// Announcements are text only (Japanese + English subtitles; voices wait for Melvin, ElevenLabs rule); no story content.
using System.Collections;
using TMPro;
using UnityEngine;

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
        bool busy;
        AudioSource roll, motor;
        float clackDist, secondClackIn = -1f;
        float holdAlpha;                            // black held over the scene fade while a card shows (LateUpdate, after FtfRigSwitcher)
        SaveSystem hookedSave;

        void Awake() { I = this; }
        void OnDestroy() { if (I == this) I = null; Riding = false; if (hookedSave != null) hookedSave.Restored -= OnRestored; }
        void OnEnable() { PlatformTrain.Departing += OnDeparting; }
        void OnDisable() { PlatformTrain.Departing -= OnDeparting; }

        static bool Paused { get { var g = GameRoot.I; return g != null && g.Mode == GameMode.Paused; } }

        void LateUpdate()
        {
            if (holdAlpha <= 0f) return;
            var g = GameRoot.I;
            var f = g != null && g.switcher != null ? g.switcher.fade : null;
            if (f != null) f.Alpha = Mathf.Max(f.Alpha, holdAlpha);
        }

        /// <summary>A save loaded into this same scene while a ride runs (pause menu -> Load): drop the ride, free the player (review R1 code #5).</summary>
        void OnRestored(SaveData d)
        {
            if (!busy || Time.timeSinceLevelLoad < 1f) return;            // the travel save that started this scene
            StopAllCoroutines();
            holdAlpha = 0f;
            if (Riding) Unlock();
            SceneryStrip.SetSpeedAll(0f);
            busy = false;
            Debug.Log("RideController: a save was loaded during the ride - ride dropped");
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
            yield return null;                                   // after SaveSystem.Start applied the travel save
            yield return null;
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
                "This is the " + RailNames.TypeEn(type) + " train bound for " + RailNames.DestEn(dest) + ". The next station is " + RailNames.Get(to).en + ".", 7f);
            float t0 = 0f;
            while (t0 < RailLayout.PullOutSeconds) { t0 += Time.deltaTime; yield return null; }     // game time: stops under the pause menu
            var p = Player;
            Vector3 local = p != null && carT != null ? carT.InverseTransformPoint(p.transform.position) : lp;
            float yaw = p != null && carT != null ? Mathf.DeltaAngle(carT.eulerAngles.y, p.Yaw) : ly;
            // load while still locked to the car: the scene is replaced anyway, and the player must not drop out of a moving train
            // during the fade (review R1 code #10)
            bool went = RailTravel.Go(GameScenes.Train(RailTravel.CurrentTime), "", d =>
            {
                d.rail.rideStage = "cruise"; d.rail.rideFrom = from; d.rail.rideTo = to; d.rail.rideRun = run; d.rail.rideDir = dir;
                d.rail.rideCar = carIdx; d.rail.rideLocal = local; d.rail.rideYaw = yaw;
            });
            if (!went) { Unlock(); Recover("the carriage could not be loaded"); }
        }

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
                double since = now - tDep, left = tArr - now;
                // speed on the clock: accelerate, run at VMax, brake at RailLayout.Brake into the stop
                float v = (float)System.Math.Max(0.0, System.Math.Min(System.Math.Min(RailLayout.Accel * since, RailLayout.VMax), RailLayout.Brake * left));
                SceneryStrip.SetSpeedAll(v * sign);
                CabinSound(v);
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
            var pl = Player;
            Vector3 lp = pl != null && car != null ? car.InverseTransformPoint(pl.transform.position) : r.rideLocal;
            float ly = pl != null && car != null ? Mathf.DeltaAngle(car.eulerAngles.y, pl.Yaw) : r.rideYaw;
            if (RailNames.IsBuilt(r.rideTo))
            {
                string to = r.rideTo;
                RailTravel.Go(GameScenes.Station(to, RailTravel.CurrentTime), "", d =>
                {
                    d.rail.rideStage = "pullin"; d.rail.rideLocal = lp; d.rail.rideYaw = ly;
                });
                yield break;
            }
            yield return StartCoroutine(RideBack(lp, ly));
        }

        /// <summary>Unbuilt stop: a card, the clock moves to the next train back, the player pulls into the station they came from (R-10).</summary>
        IEnumerator RideBack(Vector3 lp, float ly)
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
            for (float t = 0f; t < 0.8f; ) { if (!Paused) t += Time.unscaledDeltaTime; holdAlpha = Mathf.Clamp01(t / 0.8f); yield return null; }
            holdAlpha = 1f;
            if (best < 0)
            {
                // no train back tonight: the card is settled for the km ridden and a taxi takes the player to Iwatsuki (review R1 #1/#12)
                int taxi = TaxiStand.FareFor(RailNames.Km(at, RailNames.Iwatsuki));
                Say(name.ja + "で降りましたが、戻りの電車はもうありません。タクシーで岩槻駅へ戻りました。",
                    "You got off at " + name.en + ". There are no more trains back tonight, so you took a taxi to Iwatsuki Station (" + IcCard.Yen(taxi).Replace("円", " yen") + ").", 6f);
                yield return WaitUnpaused(4f);
                IcCard.SettleWithoutGate();
                r.rideStage = ""; r.rideFrom = ""; r.rideTo = "";
                var rs = r;
                string townBack = string.IsNullOrEmpty(rs.townTime) ? RailTravel.CurrentTime : rs.townTime;
                bool wentTaxi = RailTravel.Go(GameScenes.Town(townBack), "fromstation", d =>
                {
                    d.rail.rideStage = ""; d.rail.townTime = "";
                    d.rail.cash = Mathf.Max(0, d.rail.cash - taxi);
                    d.clockMinutes += TaxiStand.MinutesFor(RailNames.Km(at, RailNames.Iwatsuki));
                });
                if (!wentTaxi) { holdAlpha = 0f; busy = false; }                 // never leave the screen black (review R2 #2)
                yield break;
            }
            Say(name.ja + "で降りて、戻りの電車に乗りました。", "You got off at " + name.en + " and took the next train back.", 4f);
            yield return WaitUnpaused(3f);
            double now = RailStation.Now, target = bestArr - RailLayout.PullInSeconds;   // holdAlpha stays 1 until the scene is replaced
            if (target > now) GameState.Data.clockMinutes += (float)((target - now) / 60.0);
            r.rideKm += RailNames.Km(at, back);
            bool went = RailTravel.Go(GameScenes.Station(back, RailTravel.CurrentTime), "", d =>
            {
                d.rail.rideStage = "pullin"; d.rail.rideFrom = at; d.rail.rideTo = back; d.rail.rideRun = best; d.rail.rideDir = dirBack;
                d.rail.rideLocal = lp; d.rail.rideYaw = ly; d.rail.rideKm = r.rideKm;
            });
            if (!went) { holdAlpha = 0f; busy = false; }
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
            holdAlpha = 0f;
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

        IEnumerator WaitUnpaused(float seconds)
        {
            for (float t = 0f; t < seconds; ) { if (!Paused) t += Time.unscaledDeltaTime; yield return null; }
        }

        // ------------------------------------------------------------------ helpers

        void Fallback(string why)
        {
            Debug.LogWarning("RideController: " + why + " - back to the Iwatsuki platform");
            var r = IcCard.Rail; r.rideStage = "";
            RailTravel.Go(GameScenes.Station(RailNames.Iwatsuki, RailTravel.CurrentTime), "p1");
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
            roll = RailSounds.I.Loop("cabin_roll", car, RailGroup.Positional, 6f);
            motor = RailSounds.I.Loop("cabin_motor", car, RailGroup.Positional, 6f);
        }

        void CabinSound(float v)
        {
            float k = Mathf.Clamp01(v / RailLayout.VMax);
            if (roll != null) { roll.volume = Mathf.Lerp(0.05f, 1f, k) * RailSounds.I.GainOf("cabin_roll"); roll.pitch = Mathf.Lerp(0.7f, 1.1f, k); }
            if (motor != null) { motor.volume = (v < 0.3f ? 0f : Mathf.Lerp(0.2f, 0.7f, k)) * RailSounds.I.GainOf("cabin_motor"); motor.pitch = Mathf.Lerp(0.35f, 1.5f, k); }
            clackDist += v * Time.deltaTime;
            if (clackDist >= 25f && RailSounds.I != null && car != null)       // a rail joint every 25 m: two bogie hits
            {
                clackDist -= 25f;
                RailSounds.I.PlayAt("joint_clack", car.TransformPoint(new Vector3(-6.5f * Mathf.Sign(v + 0.01f), 0.4f, 0f)), RailGroup.Positional, 0.8f, 4f);
                secondClackIn = 2.1f / Mathf.Max(1f, v);                       // the other bogie (no coroutine per joint: R1 code #16)
            }
            if (secondClackIn >= 0f && (secondClackIn -= Time.deltaTime) < 0f && RailSounds.I != null && car != null)
                RailSounds.I.PlayAt("joint_clack", car.TransformPoint(new Vector3(6.5f, 0.4f, 0f)), RailGroup.Positional, 0.7f, 4f);
        }
    }
}
