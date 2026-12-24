// RideWiring.cs  -  wires the carriage scene (Design/Train/BUILD_PROMPT.md R5) and the ride controller of the station scenes.
// Carriage: RideController (role Carriage, the static car, LCD texts on Lcd/L{i} R{i}, speakers), TrainSeat on every seat anchor
// (a small box collider at the seat), RailSounds + RailSubtitle (RailWiring helpers). Generator code only; re-runnable.
using System.Collections.Generic;
using TMPro;
using UnityEditor;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Game.EditorTools
{
    public static class RideWiring
    {
        public const string HolderName = "RideRuntime";
        static readonly Vector2 RailLayoutLcd = new Vector2(0.62f, 0.24f);        // CONTRACT: quad above each door

        public static bool WireCarriage(Scene scene, bool night, List<string> log)
        {
            Transform set = null;
            foreach (var go in scene.GetRootGameObjects())
            {
                var t = go.name == CarNames.CruiseRoot ? go.transform : go.transform.Find(CarNames.CruiseRoot);
                if (t != null) { set = t; break; }
            }
            if (set == null) { log.Add("ride wiring: MISSING " + CarNames.CruiseRoot); return false; }
            var car = set.Find(CarNames.CruiseCar);
            if (car == null) { log.Add("ride wiring: MISSING " + CarNames.CruiseRoot + "/" + CarNames.CruiseCar); return false; }

            var parent = set.parent;
            var old = parent != null ? parent.Find(HolderName) : null;
            if (old != null) Object.DestroyImmediate(old.gameObject);
            var holder = new GameObject(HolderName).transform; holder.SetParent(parent, false);
            GameObjectUtility.SetStaticEditorFlags(holder.gameObject, 0);

            var font = RailWiring.EnsureJpFont();
            RailWiring.Sounds(holder);
            RailWiring.Subtitle(holder, font);

            var rc = new GameObject("RideController").AddComponent<RideController>();
            rc.transform.SetParent(holder, false);
            rc.role = RideController.Role.Carriage;
            rc.timetableJson = AssetDatabase.LoadAssetAtPath<TextAsset>(RailWiring.TimetablePath);
            rc.car = car;
            var lcds = new List<TMP_Text>();
            var lcdRoot = car.Find(CarNames.Lcd);
            if (lcdRoot != null)
                foreach (Transform q in lcdRoot)
                {
                    var r = q.GetComponent<Renderer>();
                    if (r != null) GameObjectUtility.SetStaticEditorFlags(q.gameObject, 0);
                    var t = RailWiring.ScreenText(q, font, "Text", TextAlignmentOptions.Center, new Color(0.05f, 0.10f, 0.20f), 0.92f);
                    if (t == null) continue;
                    // dark words on the pale field of the screen (lcd_run in station_art.py: between the blue head and the line)
                    var rt = (RectTransform)t.transform; rt.sizeDelta = new Vector2(RailLayoutLcd.x * 0.92f, RailLayoutLcd.y * 0.54f); rt.localPosition += Vector3.up * (RailLayoutLcd.y * 0.035f);
                    t.fontStyle = FontStyles.Bold; t.text = "ご乗車\nありがとうございます"; lcds.Add(t);
                }
            rc.lcd = lcds.ToArray();
            var sp = new List<Transform>();
            var spRoot = car.Find(CarNames.Speakers);
            if (spRoot != null) foreach (Transform s in spRoot) sp.Add(s);
            rc.speakers = sp.ToArray();
            log.Add("ride wiring: RideController on " + car.name + ", " + lcds.Count + " LCD texts, " + sp.Count + " speakers");

            int seats = 0;
            var seatRoot = car.Find(CarNames.Seats);
            if (seatRoot != null)
                foreach (Transform s in seatRoot)
                {
                    var useGo = new GameObject("Use_" + s.name);
                    useGo.transform.SetParent(holder, false);
                    // the seat cushion: below the eye anchor, 0.45 m wide, behind the anchor's forward
                    useGo.transform.SetPositionAndRotation(s.position - Vector3.up * (1.15f - RailLayout.SeatHeight - 0.05f) - s.forward * 0.1f, s.rotation);
                    var bc = useGo.AddComponent<BoxCollider>(); bc.isTrigger = true; bc.size = new Vector3(0.44f, 0.25f, 0.42f);
                    var ts = useGo.AddComponent<TrainSeat>(); ts.seat = s;
                    seats++;
                }
            log.Add("ride wiring: " + seats + " seats");
            return lcds.Count > 0 && seats > 0;
        }

        /// <summary>The station half: one RideController (role Station) beside the station runtime.</summary>
        public static RideController WireStationRide(Transform parent)
        {
            var old = parent.Find("RideController");
            if (old != null) Object.DestroyImmediate(old.gameObject);
            var rc = new GameObject("RideController").AddComponent<RideController>();
            rc.transform.SetParent(parent, false);
            rc.role = RideController.Role.Station;
            rc.timetableJson = AssetDatabase.LoadAssetAtPath<TextAsset>(RailWiring.TimetablePath);
            return rc;
        }
    }
}

namespace Game.EditorTools
{
    /// <summary>Unity's fake-null objects defeat `??` (GetComponent returns a non-null "missing" object in the Editor): use this.</summary>
    public static class RailEditorUtil
    {
        public static T Ensure<T>(GameObject go) where T : Component
        {
            var c = go.GetComponent<T>();
            return c != null ? c : go.AddComponent<T>();
        }
    }
}
