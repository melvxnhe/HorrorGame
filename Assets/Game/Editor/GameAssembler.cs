// GameAssembler.cs  -  adds the game to the Iwatsuki world scenes (Phase C, Design/PhaseC/PLAN.md 1 #2). Generator code only: it deletes
// and rebuilds the scene object "GameRuntime" on every run (no hand edits survive, the same rule as the Look Lab assembler, audio
// rule 2). Run it after IwWorldBuilder.Build (which rebuilds IwatsukiRuntime and the player) and before the bake (the café lights
// must exist when the scene is baked). Steps are partial methods, one file per owner (PLAN 2):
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
            foreach (var p in RailScenePaths) if (File.Exists(p)) ok &= Assemble(p);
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

            foreach (var go in scene.GetRootGameObjects()) if (go.name == RootName) UnityEngine.Object.DestroyImmediate(go);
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

            // ---- owner steps (partial methods; a missing owner file means the step is skipped)
            StepPlayer(c);
            StepInteraction(c);
            StepSave(c);
            StepPhone(c);
            StepMenus(c);
            if (!c.rail) { StepCafe(c); StepBike(c); StepCar(c); StepShare(c); StepTransit(c); }   // town-only steps: the rail scenes have no café, bike, car rides, share scooters or town taxi / bus
            StepRail(c);
            CheckTown(c);

            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            c.Log("Game assemble " + scene.name + ": done, " + c.fails + " FAIL, " + c.warns + " WARN");
            return c.fails == 0;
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
