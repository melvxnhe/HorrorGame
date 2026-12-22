// IwWorldBuilder.Runtime.cs  -  the run-time part of a world scene, under ONE root "IwatsukiRuntime" (rebuilt with the scene):
//   Player   IwWalker + CharacterController + FtfFootsteps (one step per FtfHeadBob.Stepped, CLAUDE.md audio rule 4), at the layout spawn
//            "start" (FR 07-1, on the pavement beside P0); Head (pitch, 1.6 m) -> FtfRig_Walking prefab (FOV 60, +5 sprint kick, head bob, WalkingLit / WalkingDark)
//   FtfPostVolume prefab (AO 0.47 + bloom 3.26, unchanged package asset), assigned to the rig's FtfLookCamera.postVolume
//   RigSwitcher (FtfRigSwitcher with the walking rig, FtfScreenFade)   TimeOfDay (IwTimeOfDay: night flag -> dark preset + night bob, emissives)
//   AudioListener: the ONE listener of the scene, never on a camera or rig, with FtfListenerFollower following the switcher (audio rule 3, S§10.2)
//   Audio    FtfAudioRoot (mixer), AudioPlayer, AmbienceController (Evening / Night profile, the five presets; car spawners only when
//            IwWorldConfig.VehicleSpawnersEnabled, OFF since 2026-12-09), no quiet zones (outdoors is loud everywhere);
//            Town: IwTownSoundscape (bell, evening chime, cicadas; phase T, built by IwWorldBuilder.Town.cs)
//   Spawns   one IwSpawnPoint per layout spawn
using System.Collections.Generic;
using System.Linq;
using FtfLook.EditorTools;
using UnityEditor;
using UnityEngine;
using UnityEngine.SceneManagement;
using AudioPresets = FtfAudio.EditorTools.FtfAudioPresetBuilder;

namespace Iwatsuki.EditorTools
{
    public static partial class IwWorldBuilder
    {
        static FtfAudioSourcePreset SrcPreset(Result res, string name)
        {
            var p = AssetDatabase.LoadAssetAtPath<FtfAudioSourcePreset>(AudioPresets.SourcePath(name));
            if (p == null) { res.fails++; Debug.LogError("FTF-CHECK audio source preset " + name + ": FAIL missing " + AudioPresets.SourcePath(name) + " (run FtfAudio.EditorTools.FtfAudioPresetBuilder.BuildBatch)"); }
            return p;
        }

        /// <summary>Iwatsuki footstep map: the FtfAudio surface entries (Wood, Carpet, Grass, Paving) with Paving as the default (outdoors).</summary>
        static FtfSurfaceMap BuildSurfaceMap(Result res)
        {
            var src = AssetDatabase.LoadAssetAtPath<FtfSurfaceMap>(AudioPresets.SurfaceMapPath);
            if (src == null) { res.fails++; Debug.LogError("FTF-CHECK surface map: FAIL missing " + AudioPresets.SurfaceMapPath + " (run FtfAudioPresetBuilder.BuildBatch)"); return null; }
            var map = AssetDatabase.LoadAssetAtPath<FtfSurfaceMap>(IwWorldConfig.SurfaceMapPath);
            bool isNew = map == null;
            if (isNew) map = ScriptableObject.CreateInstance<FtfSurfaceMap>();
            map.entries = (FtfSurfaceMap.Entry[])src.entries.Clone();
            map.defaultSet = AssetDatabase.LoadAssetAtPath<FtfFootstepSet>(AudioPresets.StepSetPath(IwWorldConfig.DefaultSurface)) ?? src.defaultSet;
            if (isNew) AssetDatabase.CreateAsset(map, IwWorldConfig.SurfaceMapPath); else EditorUtility.SetDirty(map);
            return map;
        }

        /// <summary>Highest walkable surface under (x, z) below `fromY` (default 3 m: under roofs, canopies and tree crowns, W§1 flat street level): chunk, kit or safety-floor colliders; boundary walls (thin, tall) are ignored.
        /// Null when nothing is below. `real` is false when only the safety floor was hit (a gap in the delivered chunks).</summary>
        public static float? GroundAt(Vector2 xz, out bool real, float fromY = 3f)
        {
            real = false; float? best = null;
            foreach (var h in Physics.RaycastAll(new Vector3(xz.x, fromY, xz.y), Vector3.down, fromY + 50f, ~0, QueryTriggerInteraction.Ignore))
            {
                if (IsBoundaryWall(h.collider)) continue;
                // first Unity run (2026-12-09): only world geometry counts as ground; the player's CharacterController (spawn 'origin') was hit
                // and read as ground at 1.65 m, and anything outside the World root (kit prefab roots while they are built) is not ground either
                if (h.collider is CharacterController || h.collider.transform.root.name != WorldRootName) continue;
                if (best == null || h.point.y > best.Value) { best = h.point.y; real = h.collider.name != "SafetyGround"; }
            }
            return best;
        }

        public static bool IsBoundaryWall(Collider c)
        {
            var p = c.transform.parent; if (p == null || c.name == "SafetyGround") return false;
            return p.parent != null && p.parent.name == "Boundaries";
        }

        static void BuildRuntime(Result res, Scene scene, IwTimeSet ts, IwLayout L, Iwatsuki.IwNightEmissives em)
        {
            Physics.SyncTransforms();
            var root = new GameObject(RuntimeRootName);
            SceneManager.MoveGameObjectToScene(root, scene);
            Stamp(root, SourceFiles());                                               // GameSceneChecks refuses a world built by older code (FR-134)

            // ---- player at the spawn "start" (FR 07-1: on the pavement; "origin", the W§3.1 view, lies on a driving line; without "start" the first spawn = "origin")
            var spawn = L.FindSpawn("start");
            if (spawn == null) { Warn(res, "layout has no spawns: player at the origin facing 49"); spawn = new IwLayout.Spawn { id = "origin", pos = Vector3.zero, facing = 49f }; }
            var player = new GameObject("Player"); player.transform.SetParent(root.transform, false);
            var cc = player.AddComponent<CharacterController>();
            // the values IwWalker.Awake sets at run time, also in the saved scene (edit-mode physics: validator, captures; first Unity run 2026-12-09)
            cc.height = 1.8f; cc.radius = 0.3f; cc.center = new Vector3(0f, 0.9f, 0f); cc.stepOffset = 0.3f; cc.slopeLimit = 45f;
            var walker = player.AddComponent<Iwatsuki.IwWalker>();
            walker.eyeHeight = spawn.eyeHeight;
            var head = new GameObject("Head").transform; head.SetParent(player.transform, false); head.localPosition = new Vector3(0f, walker.eyeHeight, 0f);
            walker.head = head;
            bool real; var g = GroundAt(new Vector2(spawn.pos.x, spawn.pos.z), out real, spawn.pos.y + 2f);
            var feet = new Vector3(spawn.pos.x, g ?? spawn.pos.y, spawn.pos.z);
            if (!real) Warn(res, "spawn '" + spawn.id + "' stands on the safety floor only (no chunk ground delivered there yet)");
            player.transform.SetPositionAndRotation(feet + Vector3.up * 0.05f, Quaternion.Euler(0f, spawn.facing, 0f));
            head.localRotation = Quaternion.Euler(-spawn.pitch, 0f, 0f);

            FtfViewpointRig rig = null;
            var rigPrefab = AssetDatabase.LoadAssetAtPath<GameObject>(FtfRigBuilder.RigPath("Walking"));
            if (rigPrefab == null) { res.fails++; Debug.LogError("FTF-CHECK walking rig prefab: FAIL missing " + FtfRigBuilder.RigPath("Walking") + " (run FtfLook.EditorTools.FtfRigBuilder.BuildBatch)"); }
            else
            {
                var rigGo = (GameObject)PrefabUtility.InstantiatePrefab(rigPrefab, head);
                rigGo.transform.localPosition = Vector3.zero; rigGo.transform.localRotation = Quaternion.identity;
                rig = rigGo.GetComponent<FtfViewpointRig>();
                walker.walkingRig = rig;
                // audio rule 3: the scene's one listener is IwatsukiRuntime/AudioListener (built below); any listener in the rig prefab is removed
                // (not disabled: the validator counts enabled and disabled listeners and expects exactly one). The prefab has none today.
                foreach (var al in rigGo.GetComponentsInChildren<AudioListener>(true))
                {
                    try { UnityEngine.Object.DestroyImmediate(al); }
                    catch (System.Exception)
                    {   // a prefab instance may refuse the removal: unpack this instance (scene-only) and remove it then
                        PrefabUtility.UnpackPrefabInstance(rigGo, PrefabUnpackMode.OutermostRoot, InteractionMode.AutomatedAction);
                        if (al != null) UnityEngine.Object.DestroyImmediate(al);
                    }
                }
            }

            // ---- post volume (package prefab, unchanged), wired to the rig's FtfLookCamera for its AO / bloom toggles
            var vp = AssetDatabase.LoadAssetAtPath<GameObject>(FtfLookAssetBuilder.VolumePrefabPath);
            if (vp == null) { res.fails++; Debug.LogError("FTF-CHECK FtfPostVolume prefab: FAIL missing " + FtfLookAssetBuilder.VolumePrefabPath); }
            else
            {
                var vgo = (GameObject)PrefabUtility.InstantiatePrefab(vp, root.transform);
                var vol = vgo.GetComponent("PostProcessVolume");
                var lc = rig != null ? rig.GetComponent<FtfLookCamera>() : null;
                if (lc != null && vol != null)
                {
                    var so = new SerializedObject(lc); var pv = so.FindProperty("postVolume");
                    if (pv != null) { pv.objectReferenceValue = vol; so.ApplyModifiedPropertiesWithoutUndo(); }
                }
            }

            // ---- switcher, time of day
            var swGo = new GameObject("RigSwitcher"); swGo.transform.SetParent(root.transform, false);
            var fade = swGo.AddComponent<FtfScreenFade>();
            var sw = swGo.AddComponent<FtfRigSwitcher>();
            sw.rigs = new List<FtfViewpointRig>(); if (rig != null) sw.rigs.Add(rig);
            sw.startIndex = 0; sw.fade = fade;
            var todGo = new GameObject("TimeOfDay"); todGo.transform.SetParent(root.transform, false);
            var tod = todGo.AddComponent<Iwatsuki.IwTimeOfDay>();
            tod.night = ts.night; tod.day = ts.day; tod.rigs = rig != null ? new[] { rig } : new FtfViewpointRig[0]; tod.emissives = em;
            if (rig != null && ts.night)
            {
                try { rig.SetDark(true); }                            // edit-mode preview; the run-time state comes from IwTimeOfDay.Awake
                catch (System.Exception e) { Warn(res, "SetDark failed in edit mode: " + e.Message); }
            }

            // ---- the ONE AudioListener (S§10.2): child of the runtime root (which never moves), not of a camera or rig
            var alGo = new GameObject("AudioListener"); alGo.transform.SetParent(root.transform, false);
            alGo.AddComponent<AudioListener>();
            var follower = alGo.AddComponent<FtfListenerFollower>(); follower.switcher = sw;

            // ---- audio (S§10.1 pattern of the Look Lab assembler, outdoors)
            var audioGo = new GameObject("Audio"); audioGo.transform.SetParent(root.transform, false);
            var audioRoot = audioGo.AddComponent<FtfAudioRoot>();
            audioRoot.mixer = AssetDatabase.LoadAssetAtPath<UnityEngine.Audio.AudioMixer>(FtfAudio.EditorTools.FtfAudioMixerBuilder.MixerPath);
            if (audioRoot.mixer == null) { res.fails++; Debug.LogError("FTF-CHECK mixer: FAIL missing " + FtfAudio.EditorTools.FtfAudioMixerBuilder.MixerPath + " (run FtfAudioMixerBuilder.BuildBatch)"); }
            var prof = AssetDatabase.LoadAssetAtPath<FtfAmbienceProfile>(ts.night ? AudioPresets.NightProfilePath : AudioPresets.EveningProfilePath);
            if (prof == null) { res.fails++; Debug.LogError("FTF-CHECK ambience profile: FAIL missing (run FtfAudioPresetBuilder.BuildBatch)"); }
            var apGo = new GameObject("AudioPlayer"); apGo.transform.SetParent(audioGo.transform, false);
            var ap = apGo.AddComponent<FtfAudioPlayer>(); ap.poolSize = 16; ap.seed = 12345;

            var spawners = new List<FtfVehicleSpawner>();
            var r122 = L.roads.FirstOrDefault(r => r.kind == "route122");
            // Car pass-bys are OFF in the world scenes (fix 2026-12-09, IwWorldConfig.VehicleSpawnersEnabled): FtfVehicleSpawner drives an
            // invisible sound source in a straight line between Route 122's end points, i.e. through a player standing on the road, and the
            // world has no visible moving cars yet. Re-enable together with visible cars on lane paths.
            if (IwWorldConfig.VehicleSpawnersEnabled && !ts.night && r122 != null)
            {
                var cars = new GameObject("Cars").transform; cars.SetParent(audioGo.transform, false);
                Vector2 a = r122.polyline[0], b = r122.polyline[r122.polyline.Count - 1];
                foreach (var n in new[] { "Spawner_A", "Spawner_B" })
                {
                    var sp = new GameObject(n).AddComponent<FtfVehicleSpawner>(); sp.transform.SetParent(cars, false);
                    sp.lineStart = new Vector3(a.x, 0.5f, a.y); sp.lineEnd = new Vector3(b.x, 0.5f, b.y);
                    spawners.Add(sp);
                }
            }
            var droneAnchor = new GameObject("DroneAnchor").transform; droneAnchor.SetParent(audioGo.transform, false);
            droneAnchor.position = feet + new Vector3(0f, 1.5f, 0f);

            var ctlGo = new GameObject("AmbienceController"); ctlGo.transform.SetParent(audioGo.transform, false);
            var ctl = ctlGo.AddComponent<FtfAmbienceController>();
            ctl.profile = prof;
            ctl.bedPreset = SrcPreset(res, "Bed2D"); ctl.underscorePreset = SrcPreset(res, "Underscore"); ctl.humPreset = SrcPreset(res, "RoomHum3D");
            ctl.propPreset = SrcPreset(res, "Prop3D"); ctl.vehiclePreset = SrcPreset(res, "Vehicle3D");
            ctl.humAnchor = null; ctl.alarmAnchor = null;                 // no room hum, no alarm clock outdoors
            ctl.droneAnchor = droneAnchor; ctl.spawners = spawners.ToArray(); ctl.player = ap;

            // ---- town sound layer: bell, evening chime, cicadas (phase T, IwWorldBuilder.Town.cs); no listener, voice cap 7
            BuildTown(res, audioGo.transform, ts, L, audioRoot, tod, alGo.transform);
            BuildBeats(res, audioGo.transform, ts, audioRoot, alGo.transform);       // Living Iwatsuki M2 place beats
            BuildTraffic(res, root.transform, ts, audioRoot, alGo.transform);        // Living Iwatsuki M3 traffic (needs the chunks: built before)
            BuildTrains(res, root.transform, ts, audioRoot, alGo.transform);         // Living Iwatsuki M4 trains + level crossing (needs chunks and kit)
            BuildTransit(res, root.transform, ts);                                    // transit B1 bus-stop poles (Design/Transit/BUILD_PROMPT.md)

            // ---- footsteps on the player, driven by the walking rig's bob
            var map = BuildSurfaceMap(res);
            var fs = player.AddComponent<FtfFootsteps>();
            fs.headBob = rig != null ? rig.GetComponent<FtfHeadBob>() : null; fs.feet = player.transform;
            fs.map = map; fs.preset = SrcPreset(res, "Body2D"); fs.profile = prof; fs.group = "Footsteps";
            if (fs.headBob == null) { res.fails++; Debug.LogError("FTF-CHECK footsteps wired to FtfHeadBob: FAIL (no walking rig)"); }

            // ---- spawn markers
            var spawns = new GameObject("Spawns").transform; spawns.SetParent(root.transform, false);
            foreach (var s in L.spawns)
            {
                var go = new GameObject("Spawn_" + s.id); go.transform.SetParent(spawns, false);
                bool sr; var sg = GroundAt(new Vector2(s.pos.x, s.pos.z), out sr, s.pos.y + 2f);
                go.transform.SetPositionAndRotation(new Vector3(s.pos.x, sg ?? s.pos.y, s.pos.z), Quaternion.Euler(0f, s.facing, 0f));
                var sp = go.AddComponent<Iwatsuki.IwSpawnPoint>();
                sp.id = s.id; sp.facing = s.facing; sp.pitch = s.pitch; sp.eyeHeight = s.eyeHeight; sp.note = s.note;
            }
            Debug.Log("FTF-BUILD runtime: player at spawn '" + spawn.id + "' " + V(feet) + " facing " + F(spawn.facing) + ", " + L.spawns.Count + " spawn markers, " + spawners.Count + " car spawners, profile " + (prof != null ? prof.name : "none"));
        }
    }
}
