// GameAssembler.Rail.cs  -  the train-ride step of the assembler (Design/Train/BUILD_PROMPT.md R2-R6). Generator code only.
//   town scenes     a StationEdge trigger on the station road at the core's west edge (bd_station crosses x = -60 at z = -64) that
//                   loads the Iwatsuki station; a RailSpawn "fromstation" just inside it for the way back (DECISIONS R-7)
//   station scenes  RailWiring.WireStation (gates, machines, boards, benches, platform trains, sounds, subtitles), RailSpawn on every
//                   Spawns/* anchor, StationEdge on TownEdge / WestEdge (Iwatsuki only: Higashi-Iwatsuki's exits lead nowhere, R6)
//   carriage        RideWiring (seats, LCD, scenery speed, cabin sound) - RideController
// Everything it adds lives under GameRuntime/Rail (rebuilt every run) or is re-created by name, so re-running is safe.
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEngine;

namespace Game.EditorTools
{
    public static partial class GameAssembler
    {
        public const string RailRootName = "Rail";
        /// <summary>Town edge (town coordinates): bd_station meets the core boundary x = -60 at z = -64; the road runs at bearing ~79.</summary>
        public static readonly Vector3 TownEdgeCentre = new Vector3(-58.4f, 0f, -64.0f);
        public static readonly Vector3 TownArrival = new Vector3(-51.6f, 0f, -62.4f);   // 7 m in from the edge (was 4 m; moved by R-24 so a bike parked by the no-ride zone never stands on it)
        public const float TownRoadYaw = 78.7f;          // towards the town (east-north-east); the edge faces the other way

        static partial void StepRail(Ctx c)
        {
            var railRoot = c.Child(RailRootName);
            if (!c.rail) { StepRailTown(c, railRoot); return; }
            if (GameScenes.IsTrain(c.sceneKey)) { StepRailTrain(c, railRoot); return; }

            string station = GameScenes.StationOf(c.sceneKey);
            GameObject stationRoot = null;
            foreach (var go in c.scene.GetRootGameObjects())
            {
                var t = go.transform.Find("Station");
                if (t != null) { stationRoot = t.gameObject; break; }
            }
            c.Check("rail: Station root present (" + station + ")", stationRoot != null, stationRoot != null ? stationRoot.transform.parent.name + "/Station" : "missing");
            if (stationRoot == null) return;

            var log = new List<string>();
            int missing = RailWiring.WireStation(stationRoot, station, c.night, log);
            foreach (var l in log) c.Log(l);
            c.Check("rail: station wired, no missing anchors", missing == 0, missing + " missing");
            RideWiring.WireStationRide(railRoot);

            // arrival points
            int spawns = 0;
            var sp = stationRoot.transform.Find(StationNames.Spawns);
            if (sp != null)
                foreach (Transform s in sp) { var rs = RailEditorUtil.Ensure<RailSpawn>(s.gameObject); rs.id = s.name.ToLowerInvariant(); spawns++; }
            c.Check("rail: RailSpawn on every Spawns/* anchor", spawns >= 2, spawns + " spawns");

            if (station == RailNames.Iwatsuki)
            {
                int edges = 0;
                foreach (var n in new[] { StationNames.TownEdge, StationNames.WestEdge })
                {
                    var e = stationRoot.transform.Find(n);
                    if (e == null) { c.Check("rail: " + n + " present", false, "missing"); continue; }
                    var bc = e.GetComponent<BoxCollider>();
                    if (bc == null) { bc = e.gameObject.AddComponent<BoxCollider>(); bc.size = new Vector3(4f, 3f, 1.5f); }
                    bc.isTrigger = true;
                    var se = RailEditorUtil.Ensure<StationEdge>(e.gameObject);
                    se.target = "town"; se.spawnId = "fromstation";
                    edges++;
                }
                c.Check("rail: town edges wired (TownEdge, WestEdge)", edges == 2, edges);
            }
            if (station == RailNames.Higashi) c.Check("rail: 東岩槻 taxi stand (way back after the last train, R-19)", WireTaxi(stationRoot), "TaxiPole");
            c.Log("rail: station " + station + " wired under " + stationRoot.transform.parent.name);
        }

        /// <summary>TaxiStand on the north plaza's taxi pole collider (StationBuilder.Higashi.Plaza "TaxiPole"). Adds no renderer, so a
        /// baked scene keeps its lightmaps.</summary>
        static bool WireTaxi(GameObject stationRoot)
        {
            Transform pole = null;
            foreach (var t in stationRoot.GetComponentsInChildren<Transform>(true)) if (t.name == "TaxiPole") { pole = t; break; }
            if (pole == null || pole.GetComponent<Collider>() == null) return false;
            var ts = RailEditorUtil.Ensure<TaxiStand>(pole.gameObject);
            ts.verb = "Use";
            return true;
        }

        /// <summary>Runtime-only additions to the baked station scenes after review R1 (the 東岩槻 taxi stand), without a rebuild or re-bake.
        /// Batch: Tools/unity/run_method.sh Game.EditorTools.GameAssembler.PatchRailStationsBatch</summary>
        public static void PatchRailStationsBatch()
        {
            int code = 1;
            try
            {
                bool ok = true;
                foreach (var path in RailScenePaths)
                {
                    if (!File.Exists(path) || GameScenes.StationOf(KeyOf(path)) != RailNames.Higashi) continue;
                    var scene = UnityEditor.SceneManagement.EditorSceneManager.OpenScene(path, UnityEditor.SceneManagement.OpenSceneMode.Single);
                    GameObject stationRoot = null;
                    foreach (var go in scene.GetRootGameObjects()) { var t = go.transform.Find("Station"); if (t != null) { stationRoot = t.gameObject; break; } }
                    bool w = stationRoot != null && WireTaxi(stationRoot);
                    Debug.Log("FTF-CHECK rail patch " + scene.name + ": taxi stand wired: " + (w ? "PASS" : "FAIL"));
                    ok &= w;
                    UnityEditor.SceneManagement.EditorSceneManager.MarkSceneDirty(scene);
                    UnityEditor.SceneManagement.EditorSceneManager.SaveScene(scene);
                }
                code = ok ? 0 : 1;
            }
            catch (System.Exception e) { Debug.LogError("FTF-BUILD exception: " + e); }
            EditorApplication.Exit(code);
        }

        /// <summary>Adds only GameRuntime/Rail to the three town scenes (the station edge and the arrival point), without re-running the
        /// other steps: the café step rebuilds baked lights, so a full re-assembly would need a re-bake. Batch:
        /// Tools/unity/run_method.sh Game.EditorTools.GameAssembler.PatchTownRailBatch</summary>
        public static void PatchTownRailBatch()
        {
            int code = 1;
            try
            {
                bool ok = true;
                foreach (var path in ScenePaths)
                {
                    if (!File.Exists(path)) continue;
                    var scene = UnityEditor.SceneManagement.EditorSceneManager.OpenScene(path, UnityEditor.SceneManagement.OpenSceneMode.Single);
                    GameObject gr = null;
                    foreach (var go in scene.GetRootGameObjects()) if (go.name == RootName) gr = go;
                    var c = new Ctx { scene = scene, sceneKey = KeyOf(path) };
                    c.Check("rail patch " + c.sceneKey + ": GameRuntime present", gr != null, scene.name);
                    if (gr == null) { ok = false; continue; }
                    c.root = gr;
                    var old = gr.transform.Find(RailRootName);
                    if (old != null) Object.DestroyImmediate(old.gameObject);
                    StepRailTown(c, c.Child(RailRootName));
                    UnityEditor.SceneManagement.EditorSceneManager.MarkSceneDirty(scene);
                    UnityEditor.SceneManagement.EditorSceneManager.SaveScene(scene);
                    ok &= c.fails == 0;
                }
                code = ok ? 0 : 1;
            }
            catch (System.Exception e) { Debug.LogError("FTF-BUILD exception: " + e); }
            EditorApplication.Exit(code);
        }

        static void StepRailTown(Ctx c, Transform railRoot)
        {
            float y = GroundY(TownEdgeCentre);
            var edge = new GameObject("StationEdge_Iwatsuki");
            edge.transform.SetParent(railRoot, false);
            edge.transform.SetPositionAndRotation(new Vector3(TownEdgeCentre.x, y + 1.5f, TownEdgeCentre.z), Quaternion.Euler(0f, TownRoadYaw, 0f));
            var bc = edge.AddComponent<BoxCollider>(); bc.isTrigger = true; bc.size = new Vector3(9f, 3f, 2.4f);   // across the 6 m road, 2.4 m deep
            var se = edge.AddComponent<StationEdge>(); se.target = RailNames.Iwatsuki; se.spawnId = "fromtown";

            // No riding into the station (DECISIONS R-24, added when the travel PRs were combined): a bike or scooter that reaches the
            // edge is braked and parked just outside by BikeRider, so the player walks in on foot and the vehicle waits in the town.
            // The box covers the trigger plus 2.5 m on the town side; the rider is stopped about 1 m before it and the bike parks just
            // outside, so the "fromstation" arrival sits 7 m in, more than 2.5 m clear of the zone.
            var nz = new GameObject("NoRide_StationEdge");
            nz.transform.SetParent(railRoot, false);
            nz.transform.SetPositionAndRotation(new Vector3(TownEdgeCentre.x, y, TownEdgeCentre.z) + Quaternion.Euler(0f, TownRoadYaw, 0f) * new Vector3(0f, 0f, 1.25f),
                Quaternion.Euler(0f, TownRoadYaw, 0f));
            var zone = nz.AddComponent<NoRideZone>(); zone.kind = RideZoneKind.NoRide; zone.size = new Vector3(9f, 6f, 4.9f);

            float ya = GroundY(TownArrival);
            var arr = new GameObject("RailSpawn_fromstation");
            arr.transform.SetParent(railRoot, false);
            arr.transform.SetPositionAndRotation(new Vector3(TownArrival.x, ya, TownArrival.z), Quaternion.Euler(0f, TownRoadYaw, 0f));
            arr.AddComponent<RailSpawn>().id = "fromstation";
            c.Check("rail: town station edge on bd_station at the core edge (ground found)", !float.IsNaN(y) && !float.IsNaN(ya), "edge y " + y + ", arrival y " + ya);
            c.Check("rail: no riding into the station edge, arrival 2.5 m clear of the zone (R-24)",
                zone.Contains(edge.transform.position) && !zone.Contains(arr.transform.position + Vector3.up * 0.5f, 2.5f), "zone at " + nz.transform.position);
            c.Log("rail: town edge to Iwatsuki station at " + edge.transform.position + ", arrival " + arr.transform.position);
        }

        static float GroundY(Vector3 p)
        {
            Physics.SyncTransforms();
            var hits = Physics.RaycastAll(new Vector3(p.x, 6f, p.z), Vector3.down, 20f, ~0, QueryTriggerInteraction.Ignore);
            float best = float.NaN;
            foreach (var h in hits)
            {
                if (h.collider.GetComponentInParent<CharacterController>() != null) continue;
                if (float.IsNaN(best) || h.point.y > best) best = h.point.y;
            }
            return best;
        }

        static void StepRailTrain(Ctx c, Transform railRoot)
        {
            var log = new List<string>();
            bool ok = RideWiring.WireCarriage(c.scene, c.night, log);
            foreach (var l in log) c.Log(l);
            c.Check("rail: carriage wired (ride controller, seats, LCD, sound)", ok, ok ? "ok" : "see log");
        }
    }
}
