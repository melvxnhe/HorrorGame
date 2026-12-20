// EdgeRideTests.cs  -  play-mode check of DECISIONS R-24 in the real town scene (Iwatsuki_Evening): riding the bike west along the
// station road into the station edge stops the rider and parks the bike outside the no-ride zone, before the walk-in portal, and the
// scene does not change; the "fromstation" arrival stands clear of the zone and of the portal (the player is not sent back).
//   Game.EditorTools.EdgeRideTests.RunPlayBatch   Exits itself (0 = pass).
// Run: Tools/unity/run_method.sh Game.EditorTools.EdgeRideTests.RunPlayBatch
using System;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Game.EditorTools
{
    [InitializeOnLoad]
    public static class EdgeRideTests
    {
        const string Key = "EdgeRideTests.play";
        const string ScenePath = "Assets/Iwatsuki/Scenes/Iwatsuki_Evening.unity";
        static int phase, lastFrame = -1;
        static float phaseT;
        static string sceneName;

        static EdgeRideTests() { if (SessionState.GetBool(Key, false)) { EditorApplication.update -= Driver; EditorApplication.update += Driver; } }

        public static void RunPlayBatch()
        {
            try
            {
                SaveSystem.DirectoryOverride = Path.GetFullPath(GameplayTests.SaveDir);
                if (Directory.Exists(SaveSystem.DirectoryOverride)) Directory.Delete(SaveSystem.DirectoryOverride, true);
                Directory.CreateDirectory(SaveSystem.DirectoryOverride);
                EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
                SessionState.SetBool(Key, true);
                SessionState.SetInt(Key + ".fails", 0);
                SessionState.SetFloat(Key + ".start", (float)EditorApplication.timeSinceStartup);
                EditorApplication.update -= Driver; EditorApplication.update += Driver;
                EditorApplication.EnterPlaymode();
            }
            catch (Exception e) { Debug.LogError("FTF-CHECK edge exception: FAIL " + e); EditorApplication.Exit(1); }
        }

        static void Check(string name, bool ok, object detail)
        {
            if (!ok) SessionState.SetInt(Key + ".fails", SessionState.GetInt(Key + ".fails", 0) + 1);
            Debug.Log("FTF-CHECK edge " + name + ": " + (ok ? "PASS" : "FAIL") + " " + detail);
        }

        static void Finish()
        {
            int f = SessionState.GetInt(Key + ".fails", 0);
            SessionState.EraseBool(Key);
            EditorApplication.update -= Driver;
            SaveSystem.DirectoryOverride = null;
            Debug.Log("FTF-CHECK edge total: " + f + " FAIL");
            if (EditorApplication.isPlaying) EditorApplication.ExitPlaymode();
            EditorApplication.Exit(f == 0 ? 0 : 1);
        }

        static Transform Find(string name)
        {
            foreach (var t in UnityEngine.Object.FindObjectsByType<Transform>(FindObjectsInactive.Include, FindObjectsSortMode.None)) if (t.name == name) return t;
            return null;
        }

        static void Driver()
        {
            float started = SessionState.GetFloat(Key + ".start", (float)EditorApplication.timeSinceStartup);
            if (!EditorApplication.isPlaying)
            {
                if (EditorApplication.timeSinceStartup - started > 180.0) { Check("play mode started within 180 s", false, "never entered"); Finish(); }
                return;
            }
            if (EditorApplication.timeSinceStartup - started > 400.0) { Check("finished within 400 s", false, "phase " + phase); Finish(); return; }
            if (Time.frameCount == lastFrame) return;
            lastFrame = Time.frameCount; phaseT += Time.deltaTime;
            var root = GameRoot.I; var p = root != null ? root.Player as GamePlayer : null;
            var r = p != null ? p.GetComponent<BikeRider>() : null; var bike = PlayerBike.Main;
            var edge = Find("StationEdge_Iwatsuki"); var zoneT = Find("NoRide_StationEdge"); var arr = Find("RailSpawn_fromstation");
            switch (phase)
            {
                case 0:   // wait for the scene services, then start a game
                    if (root == null || p == null || r == null || bike == null || edge == null || zoneT == null || arr == null)
                    {
                        if (phaseT > 20f) { Check("town scene services (root, player, rider, bike, edge, zone, arrival)", false, (root != null) + "/" + (p != null) + "/" + (r != null) + "/" + (bike != null) + "/" + (edge != null) + "/" + (zoneT != null) + "/" + (arr != null)); Finish(); }
                        return;
                    }
                    Check("town scene services (root, player, rider, bike, edge, zone, arrival)", true, "ok");
                    sceneName = SceneManager.GetActiveScene().name;
                    GameState.NewGame("evening", 18 * 60 + 40);
                    root.SetMode(GameMode.Playing);
                    phase = 1; phaseT = 0f; break;
                case 1:   // the bike 25 m into town on the station road, facing the edge; mount and ride at full pedal
                    {
                        if (phaseT < 1f) break;
                        var back = edge.forward; back.y = 0f; back.Normalize();          // the zone lies on the edge's +forward side: the town side
                        var at = RideVehicle.GroundAt(edge.position + back * 25f);
                        float yaw = Quaternion.LookRotation(-back).eulerAngles.y;
                        if (r.Active) r.ForceDismount(null, true);
                        bike.locked = false; bike.Park(at, yaw); Physics.SyncTransforms();
                        r.Mount(bike, true);
                        r.useScripted = true; r.scriptedPedal = 1f; r.scriptedBrake = 0f; r.scriptedSteer = 0f; r.scriptedHard = false;
                        Debug.Log("FTF-CHECK edge info: start " + at.ToString("0.00") + " yaw " + yaw.ToString("0.0") + ", edge " + edge.position.ToString("0.00"));
                        phase = 2; phaseT = 0f; break;
                    }
                case 2:   // ride for up to 14 s (25 m at 4.5 m/s is about 6 s)
                    {
                        if (phaseT < 14f && r.Active) break;
                        if (r.Active && phaseT < 18f) { r.scriptedPedal = 0f; break; }        // let a rider that never got stopped settle
                        r.useScripted = false;
                        var zone = zoneT.GetComponent<NoRideZone>();
                        var ec = edge.GetComponent<BoxCollider>();
                        bool inPortal = ec != null && ec.bounds.Contains(p.transform.position + Vector3.up * 0.9f);
                        Check("riding into the edge stops the rider (got off before the portal)", !r.Active, r.Active ? "still riding at " + r.Speed.ToString("0.00") + " m/s" : "off at " + p.transform.position.ToString("0.00"));
                        Check("the bike is parked outside the no-ride zone", zone != null && !zone.Contains(bike.transform.position + Vector3.up * 0.5f), bike.transform.position.ToString("0.00"));
                        Check("the player is not in the walk-in portal and the scene did not change", !inPortal && SceneManager.GetActiveScene().name == sceneName, SceneManager.GetActiveScene().name + (inPortal ? ", in the portal" : ""));
                        float along = Vector3.Dot(bike.transform.position - edge.position, edge.forward);
                        Check("the bike stands on the town side of the edge", along > 0.5f, "along " + along.ToString("0.00") + " m");
                        p.Teleport(arr.position, arr.eulerAngles.y);
                        phase = 3; phaseT = 0f; break;
                    }
                case 3:   // arrival from the station: clear of the zone and the portal, and the player stays in the town
                    {
                        if (phaseT < 3f) break;
                        var zone = zoneT.GetComponent<NoRideZone>();
                        Check("the fromstation arrival is clear of the no-ride zone (2.5 m)", zone != null && !zone.Contains(arr.position + Vector3.up * 0.5f, 2.5f), arr.position.ToString("0.00"));
                        Check("after arriving, the player stays in the town for 3 s", SceneManager.GetActiveScene().name == sceneName, SceneManager.GetActiveScene().name);
                        Finish();
                        break;
                    }
            }
        }
    }
}
