// GameAssembler.cs  -  adds the game to the Iwatsuki world scenes (Phase C, Design/PhaseC/PLAN.md 1 #2). Generator code only: it deletes
// and rebuilds the scene object "GameRuntime" on every run (no hand edits survive, the same rule as the Look Lab assembler, audio
// rule 2). Run it after IwWorldBuilder.Build (which rebuilds IwatsukiRuntime and the player) and before the bake (the café lights
// must exist when the scene is baked). A later run keeps the bake: LightingData.asset links baked lights, reflection probes and
// lightmapped props by their file ID, so TakeBaked saves those objects from the old GameRuntime and StepCafe uses them again (FR-80).
// Steps are partial methods, one file per owner (PLAN 2):
//   Core      GameRuntime root, GameRoot, GameClock, scene key                    (this file, lead)
//   Player    swap IwWalker -> GamePlayer, crouch, settings hooks                 (GameAssembler.Player.cs, gameplay)
//   Interact  interactor, prompt, inspect view, pockets UI                        (GameAssembler.Interaction.cs, gameplay)
//   Save      SaveSystem, save points                                             (GameAssembler.Save.cs, gameplay)
//   Phone     phone canvas, apps, content                                         (GameAssembler.Phone.cs, phone)
//   Menus     menu rig (evening), main / pause / options / first launch / loading (GameAssembler.Menus.cs, menus)
//   Cafe      café interactables, lights, probes, night dressing                  (GameAssembler.Cafe.cs, café)
//   Transit   taxi and bus directors, transit sounds, destination menu            (GameAssembler.Transit.cs, taxi and bus thread)
// Batch: Tools/unity/run_method.sh Game.EditorTools.GameAssembler.AssembleAllBatch   (evening, night, day; saves the scenes)
// Lines: FTF-BUILD (actions), FTF-CHECK (PASS / FAIL / WARN). Exit 0 = no FAIL.
using System;
using System.Collections.Generic;
using System.IO;
using Iwatsuki.EditorTools;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Game.EditorTools
{
    public static partial class GameAssembler
    {
        public const string RootName = "GameRuntime";
        public const string IwRuntimeName = "IwatsukiRuntime";

        public static readonly string[] ScenePaths =
        {
            "Assets/Iwatsuki/Scenes/Iwatsuki_Evening.unity",
            "Assets/Iwatsuki/Scenes/Iwatsuki_Night.unity",
            "Assets/Iwatsuki/Scenes/Iwatsuki_Day.unity",
        };

        /// <summary>Rail scenes (train ride, Design/Train/BUILD_PROMPT.md): built by RailScenes, then assembled here like the town (no café,
        /// no town soundscape; StepRail wires the station / carriage).</summary>
        public static readonly string[] RailScenePaths =
        {
            "Assets/Iwatsuki/Scenes/Station/Iwatsuki_Station_Evening.unity",
            "Assets/Iwatsuki/Scenes/Station/Iwatsuki_Station_Night.unity",
            "Assets/Iwatsuki/Scenes/Station/Higashi_Station_Evening.unity",
            "Assets/Iwatsuki/Scenes/Station/Higashi_Station_Night.unity",
            "Assets/Iwatsuki/Scenes/Station/Train_Interior_Evening.unity",
            "Assets/Iwatsuki/Scenes/Station/Train_Interior_Night.unity",
        };

        /// <summary>Everything a step needs. Steps add children under root and report through Check / Warn.</summary>
        public sealed class Ctx
        {
            public Scene scene;
            public string sceneKey;               // evening | night | day | st_<station>_<time> | train_<time> (GameScenes)
            public bool rail;                     // a rail scene (station or carriage), not the town
            public bool night;
            public GameObject root;               // GameRuntime
            public GameRoot game;
            public GameObject iwRuntime;          // IwatsukiRuntime (built by IwWorldBuilder)
            public GameObject player;             // IwatsukiRuntime/Player
            public Transform head;                // Player/Head
            public FtfViewpointRig walkingRig;
            public FtfRigSwitcher switcher;
            public IwLayout layout;
            public Transform kept;                // baked café objects of the last assembly, waiting for StepCafe (TakeBaked); null = none
            public int fails, warns;
            public readonly List<string> notes = new List<string>();

            public void Check(string name, bool pass, object actual)
            {
                if (!pass) fails++;
                Debug.Log("FTF-CHECK " + name + ": " + (pass ? "PASS" : "FAIL") + " " + actual);
            }
            public void Warn(string msg) { warns++; Debug.LogWarning("FTF-CHECK WARN " + msg); }
            public void Log(string msg) { Debug.Log("FTF-BUILD " + msg); }
            public Transform Child(string name)
            {
                var t = root.transform.Find(name);
                if (t == null) { t = new GameObject(name).transform; t.SetParent(root.transform, false); }
                return t;
            }
        }

        // ------------------------------------------------------------------ entries
        [MenuItem("Tools/Game/Assemble All Scenes")] static void MenuAll() { AssembleAll(); }
        public static void AssembleAllBatch() { int code = 1; try { code = AssembleAll() ? 0 : 1; } catch (Exception e) { Debug.LogError("FTF-BUILD exception: " + e); } EditorApplication.Exit(code); }
        public static void AssembleEveningBatch() { RunOne(ScenePaths[0]); }
        public static void AssembleNightBatch() { RunOne(ScenePaths[1]); }
        public static void AssembleDayBatch() { RunOne(ScenePaths[2]); }
        static void RunOne(string path) { int code = 1; try { code = Assemble(path) ? 0 : 1; } catch (Exception e) { Debug.LogError("FTF-BUILD exception: " + e); } EditorApplication.Exit(code); }

        public static bool AssembleAll()
        {
            bool ok = true;
            foreach (var p in ScenePaths) if (File.Exists(p)) ok &= Assemble(p); else Debug.LogWarning("FTF-CHECK WARN scene missing, skipped: " + p);
            // a WARN, not a FAIL: the first run of a rebuild comes before the station scenes exist; GameBuild refuses to build without them
            foreach (var p in RailScenePaths) if (File.Exists(p)) ok &= Assemble(p); else Debug.LogWarning("FTF-CHECK WARN rail scene missing, skipped: " + p + " (RailScenes.Build*Batch)");
            return ok;
        }

        public static string KeyOf(string path)
        {
            var k = GameScenes.KeyOf(path);
            if (k != null) return k;
            if (path.Contains("_Night")) return "night";
            if (path.Contains("_Day")) return "day";
            return "evening";
        }

        /// <summary>Opens the scene, rebuilds GameRuntime, saves. True when no FAIL line was written.</summary>
        public static bool Assemble(string path)
        {
            var scene = EditorSceneManager.OpenScene(path, OpenSceneMode.Single);
            var c = new Ctx { scene = scene, sceneKey = KeyOf(path) };
            c.night = GameScenes.TimeOf(c.sceneKey) == "night";
            c.rail = !GameScenes.IsTown(c.sceneKey);
            c.Log("Game assemble " + scene.name + " (" + c.sceneKey + "): start");
            try { c.layout = IwLayout.Load(); } catch (Exception e) { c.Check("layout readable", false, e.Message); }

            var bakedIds = BakedIds(scene);
            foreach (var go in scene.GetRootGameObjects()) if (go.name == RootName) { TakeBaked(c, go.transform); UnityEngine.Object.DestroyImmediate(go); }
            foreach (var go in scene.GetRootGameObjects()) if (go.name == IwRuntimeName) c.iwRuntime = go;
            c.Check("IwatsukiRuntime present", c.iwRuntime != null, scene.name);
            if (c.iwRuntime == null) return false;
            var pt = c.iwRuntime.transform.Find("Player");
            c.player = pt != null ? pt.gameObject : null;
            c.Check("player present", c.player != null, "IwatsukiRuntime/Player");
            if (c.player == null) return false;
            c.head = c.player.transform.Find("Head");
            c.walkingRig = c.player.GetComponentInChildren<FtfViewpointRig>(true);
            var swt = c.iwRuntime.transform.Find("RigSwitcher");
            c.switcher = swt != null ? swt.GetComponent<FtfRigSwitcher>() : null;
            c.Check("walking rig and switcher present", c.walkingRig != null && c.switcher != null, (c.walkingRig != null) + "/" + (c.switcher != null));

            // ---- Core
            c.root = new GameObject(RootName);
            SceneManager.MoveGameObjectToScene(c.root, scene);
            c.game = c.root.AddComponent<GameRoot>();
            c.game.switcher = c.switcher; c.game.walkingRig = c.walkingRig;
            c.game.sceneKey = c.sceneKey; c.game.hostsMainMenu = c.sceneKey == "evening";
            c.root.AddComponent<GameClock>();
            var stamp = c.root.AddComponent<AssemblyStamp>();                          // GameBuild refuses a scene made by older generator code (FR-81)
            stamp.source = SourceHash();

            // ---- owner steps (partial methods; a missing owner file means the step is skipped)
            StepPlayer(c);
            StepInteraction(c);
            StepSave(c);
            StepPhone(c);
            StepMenus(c);
            if (!c.rail) { StepCafe(c); StepBike(c); StepCar(c); StepShare(c); StepTransit(c); }   // town-only steps: the rail scenes have no café, bike, car rides, share scooters or town taxi / bus
            StepRail(c);
            CheckTown(c);

            if (c.kept != null)
            {
                bool used = c.kept.childCount == 0;
                c.Check("baked café parts used again", used, used ? "all" : c.kept.childCount + " left over: scene NOT saved, its bake would be lost (the café step stopped early, see above)");
                if (!used) return false;
                UnityEngine.Object.DestroyImmediate(c.kept.gameObject);
            }
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            CheckBakeLinks(c, bakedIds);
            c.Log("Game assemble " + scene.name + ": done, " + c.fails + " FAIL, " + c.warns + " WARN");
            return c.fails == 0;
        }

        // ------------------------------------------------------------------ the bake survives a re-assembly (FR-80)

        /// <summary>Moves the baked parts of the old GameRuntime/Cafe (the groups Lights and Probes, lightmapped props such as the night
        /// shutters) to a temporary root before the old GameRuntime is destroyed; StepCafe takes them back and sets every value again.
        /// New objects would get new file IDs: LightingData.asset would not know them, and Unity draws a Baked light without stored bake
        /// output as a realtime light on top of the lightmaps, without an error (that was the café from 2026-12-20 on).</summary>
        static void TakeBaked(Ctx c, Transform oldRoot)
        {
            var cafe = c.rail ? null : oldRoot.Find(CafeRootName);
            if (cafe == null) return;
            var keep = new List<Transform>();
            foreach (var n in new[] { CafeLightsName, CafeProbesName }) { var t = cafe.Find(n); if (t != null) keep.Add(t); }
            var props = cafe.Find(CafePropsName);
            if (props != null) foreach (Transform p in props) if (Lightmapped(p)) keep.Add(p);
            if (keep.Count == 0) return;
            c.kept = new GameObject("KeepBaked").transform;
            SceneManager.MoveGameObjectToScene(c.kept.gameObject, c.scene);
            foreach (var t in keep) t.SetParent(c.kept, true);
        }

        static bool Lightmapped(Transform t)
        {
            foreach (var r in t.GetComponentsInChildren<MeshRenderer>(true))
                if (r.receiveGI == ReceiveGI.Lightmaps && (GameObjectUtility.GetStaticEditorFlags(r.gameObject) & StaticEditorFlags.ContributeGI) != 0) return true;
            return false;
        }

        /// <summary>File IDs of everything under GameRuntime that LightingData.asset links by ID: path -> ID of the baked lights, baked
        /// reflection probes and lightmapped renderers.</summary>
        static Dictionary<string, string> BakedIds(Scene scene)
        {
            var ids = new Dictionary<string, string>(StringComparer.Ordinal);
            foreach (var go in scene.GetRootGameObjects())
            {
                if (go.name != RootName) continue;
                foreach (var l in go.GetComponentsInChildren<Light>(true)) if (l.lightmapBakeType != LightmapBakeType.Realtime) AddId(ids, l);
                foreach (var p in go.GetComponentsInChildren<ReflectionProbe>(true)) if (p.mode == UnityEngine.Rendering.ReflectionProbeMode.Baked) AddId(ids, p);
                foreach (var r in go.GetComponentsInChildren<MeshRenderer>(true)) if (Lightmapped(r.transform)) AddId(ids, r);
            }
            return ids;
        }

        static void AddId(Dictionary<string, string> ids, Component x)
        {
            var id = GlobalObjectId.GetGlobalObjectIdSlow(x);
            ids[IwEditorUtil.PathOf(x.transform) + ":" + x.GetType().Name] = id.targetObjectId + "/" + id.targetPrefabId;
        }

        /// <summary>After the save: every baked object that was there before still has its file ID (FAIL when not), and nothing baked is
        /// without bake output (WARN: a first assembly comes before its bake; IwWorldValidate and GameBuild FAIL on it).</summary>
        static void CheckBakeLinks(Ctx c, Dictionary<string, string> before)
        {
            var now = BakedIds(c.scene); var lost = new List<string>();
            foreach (var kv in now) { string id; if (before.TryGetValue(kv.Key, out id) && id != kv.Value) lost.Add(kv.Key); }
            c.Check("bake links kept (file IDs of baked lights, probes and lightmapped props)", lost.Count == 0,
                    lost.Count == 0 ? now.Count + " baked objects, " + before.Count + " before" : lost.Count + " got a new ID: " + string.Join(", ", lost.GetRange(0, Mathf.Min(5, lost.Count)).ToArray()));
            IwEditorUtil.BindLightingNow();                                            // bake output of the objects as they are saved now
            var un = IwWorldValidate.UnbakedLights();
            if (un.Count > 0) c.Warn(un.Count + " baked lights / probes without bake output: bake this scene before a build (" + string.Join(", ", un.GetRange(0, Mathf.Min(3, un.Count)).ToArray()) + ")");
        }

        // ------------------------------------------------------------------ which code made a scene (FR-81)

        /// <summary>Hash over everything that shapes GameRuntime (SourceFiles). Line endings do not count.</summary>
        public static string SourceHash() { return IwEditorUtil.HashFiles(SourceFiles()); }

        /// <summary>The assembler steps and their wiring helpers, the carriage builder (RailWiring builds the platform trains with it), the menu /
        /// phone / HUD builders with their tables, and the content and layout data they turn into objects. Messages, the walk graph and the
        /// timetables are read at run time only, so editing them needs no new assembly. The world under it: IwWorldStamp (FR-134).</summary>
        public static List<string> SourceFiles()
        {
            var files = new List<string>();
            foreach (var f in Directory.GetFiles("Assets/Game/Editor", "*.cs", SearchOption.AllDirectories))
            {
                string n = Path.GetFileName(f);
                if (n.StartsWith("GameAssembler", StringComparison.Ordinal) || n.StartsWith("CarriageBuilder", StringComparison.Ordinal) || n.EndsWith("Wiring.cs", StringComparison.Ordinal) ||
                    n == "GameplayBuild.cs" || n == "MenuPoseFinder.cs") files.Add(f);
            }
            files.Add("Assets/Game/Runtime/Rail/RailLayout.cs");                       // where trains, gates and seats stand
            files.Add("Assets/Game/Runtime/Share/ShareApp.cs"); files.Add("Assets/Game/Runtime/Share/ShareContent.cs");      // the fourth phone app
            foreach (var d in new[] { "Menu", "Phone", "UI" }) files.AddRange(Directory.GetFiles("Assets/Game/Runtime/" + d, "*.cs", SearchOption.AllDirectories));
            foreach (var f in Directory.GetFiles("Assets/Game/Content", "*.json")) { string n = Path.GetFileName(f); if (n != "messages.json" && n != "walkgraph.json") files.Add(f); }
            files.Add(IwWorldConfig.LayoutPath); files.Add(IwWorldBuilder.TransitLayoutPath);                                  // menu pose, café, the taxis' no-stop zones
            for (int i = 0; i < files.Count; i++) files[i] = files[i].Replace('\\', '/');
            return files;
        }

        /// <summary>Town sound layer (phase T): IwWorldBuilder built exactly one IwTownSoundscape under IwatsukiRuntime/Audio; the game adds
        /// no listener of its own (audio rule 3: the scene keeps exactly one). The clock hook is code (GameRoot.Awake installs
        /// IwTownClock.Source), nothing to wire here.</summary>
        static void CheckTown(Ctx c)
        {
            var towns = c.iwRuntime.GetComponentsInChildren<Iwatsuki.IwTownSoundscape>(true);
            if (!c.rail) c.Check("town soundscape present (IwatsukiRuntime/Audio/Town)", towns.Length == 1, towns.Length + (towns.Length == 0 ? " (rebuild the world: IwWorldBuilder.BuildAllBatch)" : ""));
            int listeners = 0;
            foreach (var go in c.scene.GetRootGameObjects()) listeners += go.GetComponentsInChildren<AudioListener>(true).Length;
            c.Check("exactly one AudioListener after assembly (audio rule 3)", listeners == 1, listeners);
            c.Check("GameRuntime adds no town soundscape", c.root.GetComponentsInChildren<Iwatsuki.IwTownSoundscape>(true).Length == 0, "ok");
        }

        static partial void StepPlayer(Ctx c);
        static partial void StepInteraction(Ctx c);
        static partial void StepSave(Ctx c);
        static partial void StepPhone(Ctx c);
        static partial void StepMenus(Ctx c);
        static partial void StepCafe(Ctx c);
        static partial void StepRail(Ctx c);
        static partial void StepBike(Ctx c);
        static partial void StepCar(Ctx c);
        static partial void StepShare(Ctx c);
        static partial void StepTransit(Ctx c);
    }
}
