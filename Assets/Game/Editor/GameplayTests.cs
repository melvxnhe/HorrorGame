// GameplayTests.cs  -  scene-free checks of the gameplay packages (Phase C, PLAN C1 / C2 / C4; PLAN 3 acceptance 3).
//   Game.EditorTools.GameplayTests.RunBatch      edit mode: builds a temporary scene (ground, the player built like the world
//                                                builder does, a hinged door, a locked door, a drawer, a switch, pickups, a
//                                                readable, a save point, an automatic door), calls the components' logic directly
//                                                and prints FTF-CHECK lines; exit code 0 = no FAIL. Nothing is saved; saves go to
//                                                a scratch folder (Temp/gameplay_tests_saves), never to the player's saves.
//   Game.EditorTools.GameplayTests.RunPlayBatch  play mode in batch (no -quit; Tools/unity/run_method.sh does not pass it): the
//                                                same scene, entered into play mode; real Update loops drive a scripted walk with
//                                                head bob Off (steps must still fire), a door, a pickup and a save round trip.
//                                                Exits itself; a 120 s watchdog fails the run if play mode never starts.
// Run: Tools/unity/run_method.sh Game.EditorTools.GameplayTests.RunBatch   (and ...RunPlayBatch)
using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using FtfLook.EditorTools;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Game.EditorTools
{
    [InitializeOnLoad]
    public static class GameplayTests
    {
        public const string SaveDir = "Temp/gameplay_tests_saves";
        static int fails, passes;

        static void Check(string name, bool ok, object detail)
        {
            if (ok) passes++; else fails++;
            Debug.Log("FTF-CHECK gameplay " + name + ": " + (ok ? "PASS" : "FAIL") + " " + detail);
        }
        static void Warn(string msg) { Debug.LogWarning("FTF-CHECK WARN gameplay " + msg); }

        static void SetStatic(Type t, string prop, object v)
        {
            var p = t.GetProperty(prop, BindingFlags.Public | BindingFlags.Static);
            var s = p != null ? p.GetSetMethod(true) : null;
            if (s != null) s.Invoke(null, new[] { v });
        }

        // ================================================================== test scene

        public sealed class Rig
        {
            public GameRoot game; public GamePlayer player; public Interactor it; public FtfViewpointRig cam; public SaveSystem save;
            public DoorHinged door, lockedDoor; public Drawer drawer; public LightSwitch sw; public Light lamp;
            public PickupItem apron, receipt; public Inspectable notice; public SavePoint bench; public AutoDoor auto;
        }

        static GameObject Box(string name, Transform parent, Vector3 localPos, Vector3 size)
        {
            var go = GameObject.CreatePrimitive(PrimitiveType.Cube);
            go.name = name; go.transform.SetParent(parent, false);
            go.transform.localPosition = localPos; go.transform.localScale = size;
            return go;
        }

        static T Stateful<T>(GameObject go, string id) where T : Component
        {
            go.AddComponent<GamePersistentId>().id = id;
            return go.AddComponent<T>();
        }

        /// <summary>Builds the temporary scene (not saved). Public for the play-mode variant and for manual use from a menu.</summary>
        public static Rig BuildScene()
        {
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var r = new Rig();
            var ground = GameObject.CreatePrimitive(PrimitiveType.Plane); ground.name = "Ground"; ground.transform.localScale = new Vector3(8f, 1f, 8f);
            var sun = new GameObject("Sun").AddComponent<Light>(); sun.type = LightType.Directional; sun.transform.rotation = Quaternion.Euler(50f, 30f, 0f);

            // ---- runtime root and player, as IwWorldBuilder.BuildRuntime + GameAssembler build them
            var runtime = new GameObject(GameAssembler.RootName);
            r.game = runtime.AddComponent<GameRoot>(); r.game.sceneKey = "evening";
            runtime.AddComponent<GameClock>();
            var iw = new GameObject(GameAssembler.IwRuntimeName);
            var player = new GameObject("Player"); player.transform.SetParent(iw.transform, false);
            var cc = player.AddComponent<CharacterController>(); cc.height = 1.8f; cc.radius = 0.3f; cc.center = new Vector3(0f, 0.9f, 0f);
            player.AddComponent<Iwatsuki.IwWalker>();                               // swapped out by AddPlayer like in the game scenes
            var head = new GameObject("Head").transform; head.SetParent(player.transform, false); head.localPosition = new Vector3(0f, 1.6f, 0f);
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(FtfRigBuilder.RigPath("Walking"));
            GameObject rigGo;
            if (prefab != null) rigGo = (GameObject)PrefabUtility.InstantiatePrefab(prefab, head);
            else
            {
                Warn("walking rig prefab missing (" + FtfRigBuilder.RigPath("Walking") + "): plain camera rig used");
                rigGo = new GameObject("FtfRig_Walking", typeof(Camera)); rigGo.transform.SetParent(head, false);
                rigGo.AddComponent<FtfViewpointRig>(); rigGo.AddComponent<FtfHeadBob>(); rigGo.AddComponent<FtfFovKick>();
            }
            rigGo.transform.localPosition = Vector3.zero; rigGo.transform.localRotation = Quaternion.identity;
            foreach (var al in rigGo.GetComponentsInChildren<AudioListener>(true)) UnityEngine.Object.DestroyImmediate(al);
            r.cam = rigGo.GetComponent<FtfViewpointRig>();
            var swGo = new GameObject("RigSwitcher"); swGo.transform.SetParent(iw.transform, false);
            var fade = swGo.AddComponent<FtfScreenFade>();
            var sw = swGo.AddComponent<FtfRigSwitcher>(); sw.rigs = new List<FtfViewpointRig> { r.cam }; sw.fade = fade;
            r.game.switcher = sw; r.game.walkingRig = r.cam;

            r.player = GameplayBuild.AddPlayer(player, head, r.cam, r.game);
            var ui = GameplayBuild.GameplayRoot(runtime.transform);
            r.it = GameplayBuild.AddInteraction(player, r.player, r.cam, ui, r.game);
            r.save = GameplayBuild.AddSave(ui, r.player, r.game);

            // ---- props (one per x lane; the player is teleported in front of each)
            var props = new GameObject("Props").transform;
            // hinged door at x 0: Door (DoorHinged) -> Hinge (leaf, pivot at the hinge) -> Panel (0.9 x 2.0 x 0.04)
            var door = new GameObject("Door"); door.transform.SetParent(props, false); door.transform.position = new Vector3(0f, 0f, 1.2f);
            var hinge = new GameObject("Hinge").transform; hinge.SetParent(door.transform, false); hinge.localPosition = new Vector3(-0.45f, 0f, 0f);
            Box("Panel", hinge, new Vector3(0.45f, 1f, 0f), new Vector3(0.9f, 2f, 0.04f));
            r.door = Stateful<DoorHinged>(door, "test_door"); r.door.leaf = hinge; r.door.swingBothWays = true;
            // locked door at x 24, key "back_door_key"
            var ld = new GameObject("LockedDoor"); ld.transform.SetParent(props, false); ld.transform.position = new Vector3(24f, 0f, 1.2f);
            var lh = new GameObject("Hinge").transform; lh.SetParent(ld.transform, false); lh.localPosition = new Vector3(-0.45f, 0f, 0f);
            Box("Panel", lh, new Vector3(0.45f, 1f, 0f), new Vector3(0.9f, 2f, 0.04f));
            r.lockedDoor = Stateful<DoorHinged>(ld, "test_locked_door"); r.lockedDoor.leaf = lh; r.lockedDoor.locked = true; r.lockedDoor.keyItemId = "back_door_key";
            // drawer at x 3
            var cab = Box("Cabinet", props, new Vector3(3f, 0.4f, 1.2f), new Vector3(0.6f, 0.8f, 0.5f));
            var drw = Box("DrawerBody", props, new Vector3(3f, 0.9f, 1.0f), new Vector3(0.5f, 0.15f, 0.4f));
            r.drawer = Stateful<Drawer>(drw, "test_drawer"); r.drawer.openOffset = new Vector3(0f, 0f, -0.3f);
            UnityEngine.Object.DestroyImmediate(cab.GetComponent<Collider>());
            // switch at x 6 with one realtime light
            var swb = Box("Switch", props, new Vector3(6f, 1.3f, 1.2f), new Vector3(0.08f, 0.12f, 0.03f));
            r.lamp = new GameObject("Lamp").AddComponent<Light>(); r.lamp.type = LightType.Point; r.lamp.transform.position = new Vector3(6f, 2.5f, 2f);
            r.sw = Stateful<LightSwitch>(swb, "test_switch"); r.sw.lights = new[] { r.lamp };
            // pickups at x 9 (straight to the pockets) and x 9.6 (inspect first)
            var ap = Box("Apron", props, new Vector3(9f, 1.0f, 1.0f), new Vector3(0.3f, 0.05f, 0.3f));
            r.apron = Stateful<PickupItem>(ap, "test_apron"); r.apron.itemId = "apron"; r.apron.inspectFirst = false;
            var rc = Box("Receipt", props, new Vector3(9.6f, 1.0f, 1.0f), new Vector3(0.08f, 0.005f, 0.2f));
            r.receipt = Stateful<PickupItem>(rc, "test_receipt"); r.receipt.itemId = "receipt"; r.receipt.inspectFirst = true;
            // readable at x 12
            var nb = Box("NoticeBoard", props, new Vector3(12f, 1.5f, 1.2f), new Vector3(0.6f, 0.4f, 0.02f));
            r.notice = nb.AddComponent<Inspectable>(); r.notice.title = "お知らせ  Notice"; r.notice.transcript = "Placeholder notice text.";
            // save point at x 15
            var bench = Box("Bench", props, new Vector3(15f, 0.21f, 1.0f), new Vector3(1.2f, 0.42f, 0.35f));
            r.bench = bench.AddComponent<SavePoint>(); r.bench.placeName = "Test bench";
            // automatic door at x 20: two leaves sliding apart
            var ad = new GameObject("AutoDoor"); ad.transform.SetParent(props, false); ad.transform.position = new Vector3(20f, 0f, 1.2f);
            var l1 = Box("LeafL", ad.transform, new Vector3(-0.45f, 1f, 0f), new Vector3(0.9f, 2f, 0.03f));
            var l2 = Box("LeafR", ad.transform, new Vector3(0.45f, 1f, 0f), new Vector3(0.9f, 2f, 0.03f));
            ad.AddComponent<GamePersistentId>().id = "test_autodoor";
            r.auto = ad.AddComponent<AutoDoor>(); r.auto.leaves = new[] { l1.transform, l2.transform };
            r.auto.openOffsets = new[] { new Vector3(-0.85f, 0f, 0f), new Vector3(0.85f, 0f, 0f) }; r.auto.player = r.player;

            r.player.Init(); r.player.Teleport(new Vector3(0f, 0f, 0f), 0f, 0f);
            Physics.SyncTransforms();
            return r;
        }

        /// <summary>Makes the edit-mode singletons point at the test scene (Awake does it in play mode).</summary>
        static void Wire(Rig r)
        {
            SetStatic(typeof(GameRoot), "I", r.game);
            SetStatic(typeof(GameHud), "I", r.it.hud);
            SetStatic(typeof(InspectView), "I", r.it.inspect);
            SetStatic(typeof(PocketsView), "I", r.it.pockets);
            SetStatic(typeof(SaveSystem), "Instance", r.save);
        }

        static void Unwire()
        {
            SetStatic(typeof(GameRoot), "I", null); SetStatic(typeof(GameHud), "I", null); SetStatic(typeof(InspectView), "I", null);
            SetStatic(typeof(PocketsView), "I", null); SetStatic(typeof(SaveSystem), "Instance", null);
        }

        static void Steps(Action<float> step, float seconds, float dt = 0.02f) { for (float t = 0f; t < seconds; t += dt) step(dt); }
        static void Face(Rig r, float x, float z = 0f, float pitch = 0f) { r.player.Teleport(new Vector3(x, 0f, z), 0f, pitch); }

        // ================================================================== edit-mode batch

        [MenuItem("Tools/Game/Gameplay Tests (edit mode)")] static void Menu() { Run(); }

        public static void RunBatch()
        {
            int code = 1;
            try { code = Run() ? 0 : 1; }
            catch (Exception e) { Debug.LogError("FTF-CHECK gameplay exception: FAIL " + e); }
            EditorApplication.Exit(code);
        }

        static string ScratchDir()
        {
            string d = Path.GetFullPath(SaveDir);
            if (Directory.Exists(d)) Directory.Delete(d, true);
            Directory.CreateDirectory(d);
            return d;
        }

        public static bool Run()
        {
            fails = passes = 0;
            var s = GameSettings.Current;
            float fov0 = s.fov; var bob0 = s.headBob; bool hold0 = s.holdToPress, sfov0 = s.sprintFov;
            SaveSystem.DirectoryOverride = ScratchDir();
            Rig r = null;
            try
            {
                r = BuildScene();
                Wire(r);
                GameState.NewGame("evening", 18 * 60 + 40);
                r.game.SetMode(GameMode.Playing);
                TestContent();
                TestPlayer(r);
                TestInteractor(r);
                TestDoors(r);
                TestOthers(r);
                TestInspectAndPockets(r);
                TestSave(r);
                TestPicker(r);
                TestReviewFixes(r);
                TestReviewFixesC2(r);
                TestClockRate();
                TestStartAndPapers();
                Check("content checker on the test scene", GameplayBuild.CheckContent(SceneManager.GetActiveScene(), (n, ok, d) => Debug.Log("FTF-BUILD   " + n + ": " + (ok ? "ok" : "problem") + " " + d)) == 0, "see FTF-BUILD lines");
            }
            finally
            {
                s.fov = fov0; s.headBob = bob0; s.holdToPress = hold0; s.sprintFov = sfov0;
                SaveSystem.DirectoryOverride = null;
                Unwire();
                GameState.NewGame("evening", 18 * 60 + 40);
            }
            Debug.Log("FTF-CHECK gameplay total: " + passes + " PASS, " + fails + " FAIL");
            return fails == 0;
        }

        // review M5 (Living Iwatsuki): the game clock keeps real time at any frame rate (it used to run 12 % slow at 60 fps: float steps)
        static void TestClockRate()
        {
            foreach (float fps in new[] { 30f, 60f, 144f })
            {
                GameState.NewGame("evening", 18 * 60 + 40);
                int frames = Mathf.RoundToInt(fps * 600f);              // 10 real minutes
                for (int i = 0; i < frames; i++) GameState.Tick(1f / fps, 1f / 60f);
                float got = GameState.Data.clockMinutes - (18 * 60 + 40);
                Check("game clock: 10 real minutes at " + fps + " fps are 10 game minutes (within 0.01)", Mathf.Abs(got - 10f) < 0.01f, got.ToString("0.0000") + " min");
            }
            GameState.NewGame("evening", 18 * 60 + 40);
        }

        static void TestContent()
        {
            var ta = AssetDatabase.LoadAssetAtPath<TextAsset>(GameplayBuild.ItemsPath);
            int n = ta != null ? ItemDatabase.Load(ta.text) : 0;
            Check("items.json loads", n >= 5, n + " items");
            foreach (var id in new[] { "apron", "back_door_key", "order_slip", "staff_notice", "receipt" })
                Check("item '" + id + "' defined", ItemDatabase.Has(id), ItemDatabase.NameOf(id));
        }

        static void TestPlayer(Rig r)
        {
            var p = r.player; var s = GameSettings.Current;
            Check("player: IwWalker swapped for GamePlayer", p.GetComponent<Iwatsuki.IwWalker>() == null && r.game.Player == p, p.name);
            s.fov = 72f; s.headBob = HeadBobSetting.Off; p.ApplySettings();
            var bob = r.cam.GetComponent<FtfHeadBob>();
            Check("player: FOV setting -> rig base FOV", Mathf.Approximately(r.cam.fieldOfView, 72f), r.cam.fieldOfView);
            Check("player: head bob Off -> amplitudeScale 0", bob != null && bob.amplitudeScale == 0f, bob != null ? bob.amplitudeScale.ToString() : "no bob");
            // steps keep firing with the bob Off (DECISIONS C-3, audio rule 4)
            if (bob != null)
            {
                int stepsSeen = 0; Action<FtfStepEvent> h = e => stepsSeen++;
                bob.Stepped += h; bob.CaptureRest();
                Vector3 rest = r.cam.transform.localPosition;
                bob.SetMoveState(1.5f, false);
                Steps(bob.Advance, 3f);
                bob.Stepped -= h;
                Check("player: steps fire at bob Off (3 s walk)", stepsSeen >= 3, stepsSeen + " steps");
                Check("player: no camera offset at bob Off", (r.cam.transform.localPosition - rest).magnitude < 1e-4f, (r.cam.transform.localPosition - rest).magnitude);
                bob.SetMoveState(0f, false); bob.ResetBob();
            }
            s.fov = 60f; s.headBob = HeadBobSetting.Full; p.ApplySettings();

            // teleport + capture / restore incl. crouch
            p.Teleport(new Vector3(2f, 0f, -3f), 33f, 10f);
            p.SetCrouched(true, true);
            var d = new SaveData(); p.CaptureInto(d);
            Check("player: capture (pos, yaw, pitch, crouched)", (d.playerPos - new Vector3(2f, 0f, -3f)).magnitude < 1e-3f && Mathf.Approximately(d.playerYaw, 33f) && Mathf.Approximately(d.playerPitch, 10f) && d.crouched, d.playerPos + " " + d.playerYaw + " " + d.crouched);
            p.SetCrouched(false, true); p.Teleport(Vector3.zero, 0f, 0f);
            p.RestoreFrom(d);
            Check("player: restore crouched (eye 1.05 m, controller 1.2 m)", p.Crouched && Mathf.Abs(p.EyeHeightNow - 1.05f) < 1e-3f && Mathf.Abs(p.Controller.height - 1.2f) < 1e-3f, p.EyeHeightNow + " / " + p.Controller.height);
            // cannot stand up under a ceiling
            var ceiling = Box("Ceiling", null, new Vector3(2f, 1.5f, -3f), new Vector3(1.5f, 0.1f, 1.5f));
            Physics.SyncTransforms();
            bool stood = p.SetCrouched(false);
            Check("player: cannot stand under a 1.45 m ceiling", !stood && p.Crouched, "stood=" + stood);
            UnityEngine.Object.DestroyImmediate(ceiling); Physics.SyncTransforms();
            Check("player: stands up without the ceiling", p.SetCrouched(false, true) && !p.Crouched && Mathf.Abs(p.Controller.height - 1.8f) < 1e-3f, p.Controller.height);

            // scripted walk through CharacterController.Move (may not move in edit mode: WARN only)
            p.Teleport(new Vector3(-6f, 0.02f, -6f), 0f, 0f);
            p.useScriptedMove = true; p.scriptedMove = new Vector2(0f, 1f);
            Vector3 before = p.transform.position;
            Steps(p.Tick, 1f);
            p.useScriptedMove = false;
            float moved = (p.transform.position - before).magnitude;
            if (moved > 1.2f && moved < 1.8f) Check("player: walks 1.5 m in 1 s (edit-mode CharacterController)", true, moved.ToString("0.00") + " m");
            else Warn("player walk in edit mode moved " + moved.ToString("0.00") + " m (CharacterController.Move may not run outside play mode; see RunPlayBatch)");
        }

        static void TestInteractor(Rig r)
        {
            Face(r, 0f);
            var hit = r.it.Probe();
            Check("interactor: door 1.2 m ahead is picked", hit == r.door, hit != null ? hit.name : "none");
            Face(r, 0f, -1.5f);
            hit = r.it.Probe();
            Check("interactor: nothing beyond 2.0 m", hit == null, hit != null ? hit.name : "none");
            Face(r, 0f);
            var wall = Box("Wall", null, new Vector3(0f, 1.5f, 0.7f), new Vector3(1.5f, 1.5f, 0.1f)); Physics.SyncTransforms();
            hit = r.it.Probe();
            Check("interactor: a wall in front blocks", hit == null, hit != null ? hit.name : "none");
            UnityEngine.Object.DestroyImmediate(wall); Physics.SyncTransforms();
            r.game.SetPhone(PhoneState.InHand);
            Check("interactor: gate closed while the phone is up", !r.game.InteractAllowed, "InteractAllowed=" + r.game.InteractAllowed);
            r.game.SetPhone(PhoneState.Down);
            // prompt line
            r.it.hud.SetTarget(true, "E  Open");
            Check("hud: prompt line text", r.it.hud.prompt != null && r.it.hud.prompt.text == "E  Open", r.it.hud.prompt != null ? r.it.hud.prompt.text : "none");
            Check("hud: crosshair dot over interactable", r.it.hud.crosshair != null && r.it.hud.crosshair.overInteractable, "dot");
        }

        static float FreeEdgeZ(DoorHinged d) { var rend = d.leaf.GetComponentInChildren<Renderer>(); return rend.bounds.center.z; }

        static void TestDoors(Rig r)
        {
            // swing away from the player (player at z 0, door plane at z 1.2)
            Face(r, 0f);
            r.it.Use(r.door);
            Steps(r.door.Step, 1f);
            Check("door: opens 90 degrees in 0.6 s", r.door.IsOpen && Mathf.Abs(Mathf.Abs(r.door.Angle) - 90f) < 0.5f, r.door.Angle);
            Check("door: swings away from the player", FreeEdgeZ(r.door) > 1.4f, "leaf centre z " + FreeEdgeZ(r.door).ToString("0.00"));
            string st = r.door.CaptureState();
            r.it.Use(r.door); Steps(r.door.Step, 1f);
            Check("door: closes again", !r.door.IsOpen && Mathf.Abs(r.door.Angle) < 0.5f, r.door.Angle);
            r.door.RestoreState(st);
            Check("door: state restore snaps open", r.door.IsOpen && Mathf.Abs(Mathf.Abs(r.door.Angle) - 90f) < 0.5f, st);
            r.door.RestoreState("o=0;l=0;s=1");
            // never pushes the player: one-way door swinging toward a player standing in its arc
            r.door.swingBothWays = false; r.door.openAngle = 90f;
            r.player.Teleport(new Vector3(-0.1f, 0f, 0.8f), 0f, 0f);
            r.it.Use(r.door); Steps(r.door.Step, 1f);
            Vector3 a, b; float rad; r.player.GetCapsule(out a, out b, out rad);
            bool overlap = InteractionUtil.OverlapsPlayer(r.player, InteractionUtil.SolidColliders(r.door.leaf));
            Check("door: stops at the player instead of pushing", Mathf.Abs(r.door.Angle) < 85f && Mathf.Abs(r.door.Angle) > 1f && !overlap, "angle " + r.door.Angle.ToString("0.0") + ", overlap " + overlap);
            r.door.RestoreState("o=0;l=0;s=1"); r.door.swingBothWays = true;
            // locked door + key
            Face(r, 24f);
            Check("locked door: prompt 'Locked'", r.lockedDoor.Prompt == "Locked", r.lockedDoor.Prompt);
            r.it.Use(r.lockedDoor); Steps(r.lockedDoor.Step, 1f);
            Check("locked door: stays shut without the key", !r.lockedDoor.IsOpen && r.lockedDoor.locked, r.lockedDoor.CaptureState());
            GameState.AddItem("back_door_key");
            Check("locked door: prompt 'Unlock' with the key", r.lockedDoor.Prompt == "Unlock", r.lockedDoor.Prompt);
            r.it.Use(r.lockedDoor); Steps(r.lockedDoor.Step, 1f);
            Check("locked door: key unlocks and opens", r.lockedDoor.IsOpen && !r.lockedDoor.locked && GameState.HasItem("back_door_key"), r.lockedDoor.CaptureState());
            GameState.RemoveItem("back_door_key");
            // automatic door
            r.player.Teleport(new Vector3(20f, 0f, 0f), 0f, 0f);
            Steps(r.auto.Step, 1.2f);
            Check("auto door: opens when the player is within 1.6 m", r.auto.OpenAmount > 0.99f, r.auto.OpenAmount);
            r.auto.locked = true; Steps(r.auto.Step, 1.2f);
            Check("auto door: locked closes and stays shut", r.auto.OpenAmount < 0.01f, r.auto.OpenAmount);
            r.auto.locked = false;
            r.player.Teleport(new Vector3(20f, 0f, -4f), 0f, 0f); Steps(r.auto.Step, 1.2f);
            Check("auto door: closed when the player is away", r.auto.OpenAmount < 0.01f, r.auto.OpenAmount);
        }

        static void TestOthers(Rig r)
        {
            Face(r, 3f);
            r.it.Use(r.drawer); Steps(r.drawer.Step, 0.6f);
            Check("drawer: slides open 0.3 m", r.drawer.IsOpen && Mathf.Abs(r.drawer.transform.localPosition.z - 0.7f) < 1e-3f, r.drawer.transform.localPosition.z);
            Check("drawer: state", r.drawer.CaptureState() == "o=1", r.drawer.CaptureState());
            Face(r, 6f);
            r.it.Use(r.sw);
            Check("switch: light off", !r.lamp.enabled && !r.sw.IsOn && r.sw.CaptureState() == "on=0", r.sw.CaptureState());
            r.sw.RestoreState("on=1");
            Check("switch: restore on", r.lamp.enabled && r.sw.IsOn, r.sw.CaptureState());
            Face(r, 9f);
            r.it.Use(r.apron);
            Check("pickup: straight to the pockets", GameState.HasItem("apron") && r.apron.Taken && !r.apron.GetComponent<Renderer>().enabled, string.Join(",", GameState.Data.pockets));
            Check("pickup: state 'taken', no longer interactable", r.apron.CaptureState() == "taken" && !r.apron.CanInteract, r.apron.CaptureState());
            // pocket limit 6
            var saved = new List<string>(GameState.Data.pockets);
            for (int i = 0; GameState.Data.pockets.Count < GameState.PocketLimit; i++) GameState.AddItem("dummy_" + i);
            r.it.Use(r.receipt);
            bool opened = r.it.inspect.IsOpen;
            if (opened) r.it.inspect.Keep();
            Check("pickup: refused when 6 items are in the pockets", !GameState.HasItem("receipt") && GameState.Data.pockets.Count == GameState.PocketLimit, GameState.Data.pockets.Count);
            if (r.it.inspect.IsOpen) r.it.inspect.ForceClose();
            r.it.inspect.FlushGate();
            Check("pickup: refused item stays visible", r.receipt.GetComponent<Renderer>().enabled, "renderer");
            GameState.Data.pockets.Clear(); GameState.Data.pockets.AddRange(saved);
        }

        static void TestInspectAndPockets(Rig r)
        {
            var iv = r.it.inspect;
            Face(r, 12f, 0.4f);
            r.it.Use(r.notice);
            Check("inspect: opens, gate set", iv.IsOpen && r.game.Inspecting && !r.game.LookAllowed, "inspecting=" + r.game.Inspecting);
            Check("inspect: original hidden while the copy is out", !r.notice.GetComponent<Renderer>().enabled, "renderer");
            Steps(iv.Tick, 0.3f);
            Check("inspect: copy 0.35 m in front of the camera after 0.25 s", iv.Copy != null && iv.Copy.parent == r.cam.transform && Mathf.Abs(iv.Copy.localPosition.z - 0.35f) < 1e-3f && iv.Copy.GetComponent<Collider>() == null,
                iv.Copy != null ? iv.Copy.localPosition.ToString("F3") : "none");
            Check("inspect: copy has no scripts or colliders", iv.Copy != null && iv.Copy.GetComponentsInChildren<MonoBehaviour>(true).Length == 0 && iv.Copy.GetComponentsInChildren<Collider>(true).Length == 0, "copy");
            Check("inspect: transcript text set", iv.transcriptText != null && iv.transcriptText.text == r.notice.transcript, iv.transcriptText != null ? iv.transcriptText.text : "none");
            iv.PutBack(); Steps(iv.Tick, 0.3f); iv.FlushGate();
            Check("inspect: put back closes and releases the gate", !iv.IsOpen && !r.game.Inspecting && r.notice.GetComponent<Renderer>().enabled, "inspecting=" + r.game.Inspecting);
            Check("inspect: recorded as inspected", GameState.Data.inspectedItems.Count > 0, string.Join(",", GameState.Data.inspectedItems));
            // inspect-first pickup: keep
            Face(r, 9.6f);
            r.it.Use(r.receipt);
            bool open = iv.IsOpen;
            bool kept = open && iv.Keep();
            iv.FlushGate();
            Check("pickup (inspect first): E keeps it", open && kept && GameState.HasItem("receipt") && r.receipt.Taken && !iv.IsOpen && !r.game.Inspecting, string.Join(",", GameState.Data.pockets));
            // pockets list
            var pv = r.it.pockets;
            pv.Open();
            Check("pockets: open sets the gate", pv.IsOpen && r.game.PocketsOpen && !r.game.InteractAllowed, "pocketsOpen=" + r.game.PocketsOpen);
            int shown = 0; foreach (var row in pv.rows) if (row.gameObject.activeSelf) shown++;
            Check("pockets: one row per item", shown == GameState.Data.pockets.Count && pv.names[0].text == ItemDatabase.NameOf(GameState.Data.pockets[0]), shown + " rows, first '" + pv.names[0].text + "'");
            pv.Select(0);
            Check("pockets: selecting opens the inspect view", iv.IsOpen && !pv.IsOpen, "inspect=" + iv.IsOpen);
            iv.ForceClose(); iv.FlushGate();
            pv.Close();
            Check("pockets: closed, gates free", !r.game.PocketsOpen && !r.game.Inspecting && r.game.InteractAllowed, "pocketsOpen=" + r.game.PocketsOpen);
        }

        static void TestSave(Rig r)
        {
            var s = r.save; string dir = SaveSystem.Dir;
            // state A
            GameState.SetFlag("test_flag", 3);
            if (!GameState.HasItem("apron")) GameState.AddItem("apron");
            r.door.SetOpen(true, false); r.drawer.SetOpen(false, false); r.sw.Set(false);
            r.player.Teleport(new Vector3(4f, 0f, -2f), 120f, -5f); r.player.SetCrouched(true, true);
            bool ok = s.WriteManual(1, "Test place", false);
            Check("save: slot 1 written", ok && File.Exists(SaveSystem.PathOf(SaveKind.Manual, 1)), SaveSystem.PathOf(SaveKind.Manual, 1));
            // state B
            GameState.SetFlag("test_flag", 0); GameState.RemoveItem("apron");
            r.door.SetOpen(false, false); r.drawer.SetOpen(true, false); r.sw.Set(true);
            r.player.SetCrouched(false, true); r.player.Teleport(new Vector3(-5f, 0f, 5f), 0f, 0f);
            // read back and apply
            var d = SaveSystem.Read(SaveKind.Manual, 1);
            Check("save: slot 1 reads back", d != null && d.placeName == "Test place" && d.kind == SaveKind.Manual && d.slot == 1 && d.scene == "evening", d != null ? d.placeName : "null");
            s.ApplyInPlace(d);
            Check("load: flag restored", GameState.Flag("test_flag") == 3, GameState.Flag("test_flag"));
            Check("load: pockets restored", GameState.HasItem("apron") && GameState.HasItem("receipt"), string.Join(",", GameState.Data.pockets));
            Check("load: door / drawer / switch restored", r.door.IsOpen && !r.drawer.IsOpen && !r.sw.IsOn, r.door.CaptureState() + " " + r.drawer.CaptureState() + " " + r.sw.CaptureState());
            Check("load: player position, yaw, crouch restored", (r.player.transform.position - new Vector3(4f, 0f, -2f)).magnitude < 1e-3f && Mathf.Abs(Mathf.DeltaAngle(r.player.Yaw, 120f)) < 1e-3f && r.player.Crouched,
                r.player.transform.position + " yaw " + r.player.Yaw + " crouched " + r.player.Crouched);
            Check("load: mode Playing", r.game.Mode == GameMode.Playing, r.game.Mode);
            Check("save: object keys carry the scene key", d.GetObject("evening:test_door") != null, d.objects.Count + " objects");
            r.player.SetCrouched(false, true);

            // autosave rotation keeps 2
            s.WriteAutosaveNow("A"); s.WriteAutosaveNow("B"); s.WriteAutosaveNow("C");
            var a0 = SaveSystem.Read(SaveKind.Auto, 0); var a1 = SaveSystem.Read(SaveKind.Auto, 1);
            int autoFiles = Directory.GetFiles(dir, "auto_*.json").Length;
            Check("autosave: rotation keeps 2 (newest C, previous B)", a0 != null && a1 != null && a0.placeName == "C" && a1.placeName == "B" && a1.slot == 1 && autoFiles == 2, (a0 != null ? a0.placeName : "-") + "/" + (a1 != null ? a1.placeName : "-") + ", " + autoFiles + " files");
            // gated autosave
            r.game.SetInspecting(true);
            bool now = s.RequestAutosave("gated");
            Check("autosave: refused while inspecting, kept pending", !now && s.AutosavePending, "pending=" + s.AutosavePending);
            r.game.SetInspecting(false);
            s.FlushPendingAutosave();
            Check("autosave: pending one written when allowed", !s.AutosavePending && SaveSystem.Read(SaveKind.Auto, 0).placeName == "gated", SaveSystem.Read(SaveKind.Auto, 0).placeName);

            // corrupt file falls back to .bak
            s.WriteManual(2, "first", false); s.WriteManual(2, "second", false);
            string p2 = SaveSystem.PathOf(SaveKind.Manual, 2);
            File.WriteAllText(p2, "{ this is not json");
            var c2 = SaveSystem.Read(SaveKind.Manual, 2);
            Check("save: corrupt file falls back to .bak", c2 != null && c2.placeName == "first", c2 != null ? c2.placeName : "null");
            // list / newest / delete / version guard
            var list = SaveSystem.List();
            Check("save: list has 5 entries (2 auto + 3 manual)", list.Count == 5 && list[0].exists && list[2].exists && !list[4].exists, list.Count + " entries");
            Check("save: Continue = newest", SaveSystem.Newest() != null, SaveSystem.Newest() != null ? SaveSystem.Newest().Title : "none");
            SaveSystem.Delete(SaveKind.Manual, 2);
            Check("save: delete slot 2", !SaveSystem.Info(SaveKind.Manual, 2).exists && !File.Exists(p2 + ".bak"), "deleted");
            var future = SaveSystem.Read(SaveKind.Manual, 1); future.saveVersion = SaveData.CurrentVersion + 1;
            File.WriteAllText(SaveSystem.PathOf(SaveKind.Manual, 3), JsonUtility.ToJson(future));
            Check("save: newer saveVersion refused", SaveSystem.Read(SaveKind.Manual, 3) == null, "v" + future.saveVersion);
            SaveSystem.Delete(SaveKind.Manual, 3);
            Check("save: thumbnail skipped in batch mode", !Application.isBatchMode || s.CaptureThumbnail() == null, "batch=" + Application.isBatchMode);
            // extension hooks
            bool cap = false, res = false; Action<SaveData> hc = x => { cap = true; x.phone.battery = 41; }; Action<SaveData> hr = x => res = x.phone.battery == 41;
            s.Capturing += hc; s.Restored += hr;
            s.WriteManual(3, "hooks", false); s.ApplyInPlace(SaveSystem.Read(SaveKind.Manual, 3));
            s.Capturing -= hc; s.Restored -= hr;
            Check("save: Capturing / Restored hooks carry a section", cap && res, cap + "/" + res);
        }

        static void TestPicker(Rig r)
        {
            var pk = r.save.picker;
            pk.Open("Test bench", r.save);
            Check("picker: opens modal", pk.IsOpen && r.game.UiModal && !r.game.MoveAllowed, "modal=" + r.game.UiModal);
            Check("picker: slot 1 shows its header", pk.details[0].text.Contains("Test place") || pk.details[0].text.Contains("hooks") || pk.details[0].text.Contains("·"), pk.details[0].text);
            pk.Choose(0);
            Check("picker: filled slot asks to overwrite", pk.Confirming && pk.confirmPanel.activeSelf, "confirming=" + pk.Confirming);
            pk.Confirm(false);
            Check("picker: No returns to the list", pk.IsOpen && !pk.Confirming, "open=" + pk.IsOpen);
            pk.Choose(SaveSystem.ManualSlots);
            pk.FlushGate();
            Check("picker: Cancel closes and frees the input", !pk.IsOpen && !r.game.UiModal, "modal=" + r.game.UiModal);
            Face(r, 15f, 0.2f, 20f);
            Check("save point: verb Rest", r.bench.Prompt == "Rest" && r.bench.CanInteract, r.bench.Prompt);
            r.game.SetMode(GameMode.Scripted);
            Check("save point: not usable during a scripted sequence", !r.bench.CanInteract, "scripted");
            r.game.SetMode(GameMode.Playing);
        }

        // ================================================================== review C1-A fixes (Design/PhaseC/reports/fixes_C1_A.md)

        static void SetConsoleOpen(bool open)
        {
            var p = typeof(Iwatsuki.IwDevConsole).GetProperty("IsOpen", BindingFlags.Public | BindingFlags.Static);
            var s = p != null ? p.GetSetMethod(true) : null;
            if (s != null) s.Invoke(null, new object[] { open });
        }

        static void TestReviewFixes(Rig r)
        {
            var s = r.save; var g = r.game; var set = GameSettings.Current;
            int autoMin0 = set.autosaveMinutes;
            try
            {
                // #1: a load run by the menu (mode Loading, loading card up) does not hand over control; a direct load still does
                s.WriteManual(1, "C1A", false);
                g.SetMode(GameMode.Loading);
                s.ApplyInPlace(SaveSystem.Read(SaveKind.Manual, 1));
                Check("C1-A #1: load under the loading card stays Loading (no input behind the card)", g.Mode == GameMode.Loading && !g.MoveAllowed && !g.InteractAllowed, g.Mode);
                g.SetMode(GameMode.Playing);

                // #2: the dev console is a UI modal for the game; the world's scene switch is off in the game
                SetConsoleOpen(true);
                bool closed = !g.MoveAllowed && !g.LookAllowed && !g.InteractAllowed && !g.PhoneAllowed && g.WantsCursor;
                SetConsoleOpen(false);
                Check("C1-A #2: dev console open closes every gameplay gate and frees the cursor", closed && g.MoveAllowed && g.InteractAllowed, "closed=" + closed);
                bool sup0 = Iwatsuki.IwSceneKeys.Suppressed; Iwatsuki.IwSceneKeys.Suppressed = true;
                bool loaded = Iwatsuki.IwSceneKeys.Load("night");
                Iwatsuki.IwSceneKeys.Suppressed = sup0;
                Check("C1-A #2: IwSceneKeys.Load refused while the game owns the scenes", !loaded, "loaded=" + loaded);

                // #7: a picker open before a pause + load is closed by the load and frees the modal gate
                r.save.picker.Open("Test bench", s);
                s.ApplyInPlace(SaveSystem.Read(SaveKind.Manual, 1));
                Check("C1-A #7: ApplyInPlace closes the save picker and frees the modal gate", !r.save.picker.IsOpen && !g.UiModal, "open=" + r.save.picker.IsOpen + " modal=" + g.UiModal);
                // #7: pockets / inspect force-close
                r.it.pockets.Open(); r.it.pockets.ForceClose();
                Check("C1-A #7: pockets ForceClose frees the gate at once", !r.it.pockets.IsOpen && !g.PocketsOpen, "pocketsOpen=" + g.PocketsOpen);

                // #12: a story lock does not survive a load or a new game
                g.PhoneLocked = true; s.ApplyInPlace(SaveSystem.Read(SaveKind.Manual, 1));
                bool afterLoad = g.PhoneLocked;
                g.PhoneLocked = true; s.NewGame();
                Check("C1-A #12: PhoneLocked reset by a load and by New Game", !afterLoad && !g.PhoneLocked, afterLoad + "/" + g.PhoneLocked);

                // #9: New Game -> "not saved yet"; the timed autosave writes after N minutes of free play only
                Check("C1-A #9: after New Game the pause line says not saved yet", s.LastSavedLabel() == "", "'" + s.LastSavedLabel() + "'");
                set.autosaveMinutes = 5;
                SaveSystem.Delete(SaveKind.Auto, 0); SaveSystem.Delete(SaveKind.Auto, 1);
                g.SetPhone(PhoneState.Use); s.TickAutosaveTimer(400f); g.SetPhone(PhoneState.Down);
                bool noneWhileBusy = !SaveSystem.Info(SaveKind.Auto, 0).exists && s.AutosaveTimer == 0f;
                s.TickAutosaveTimer(299f);
                bool notYet = !SaveSystem.Info(SaveKind.Auto, 0).exists;
                s.TickAutosaveTimer(2f);
                bool written = SaveSystem.Info(SaveKind.Auto, 0).exists;
                Check("C1-A #9: timed autosave (5 min) counts free play only and writes on time", noneWhileBusy && notYet && written, noneWhileBusy + "/" + notYet + "/" + written);
                Check("C1-A #9: pause line follows this run's save", s.LastSavedLabel().Contains("Autosave"), s.LastSavedLabel());
                var newest = SaveSystem.Newest();
                Check("C1-A #9: Continue = newest save of any kind (the autosave just written)", newest != null && newest.kind == SaveKind.Auto && newest.slot == 0, newest != null ? newest.Title : "none");
                set.autosaveMinutes = 0; s.TickAutosaveTimer(10000f);
                Check("C1-A #9: autosave timer off at 0", s.AutosaveTimer == 0f, s.AutosaveTimer);

                // #15: header cache: unchanged files are not parsed again; a write is seen at once
                var i1 = SaveSystem.Info(SaveKind.Manual, 1); var i2 = SaveSystem.Info(SaveKind.Manual, 1);
                s.WriteManual(1, "C1A-2", false);
                var i3 = SaveSystem.Info(SaveKind.Manual, 1);
                Check("C1-A #15: save header cache (same object until the file changes)", ReferenceEquals(i1, i2) && !ReferenceEquals(i2, i3) && i3.header.placeName == "C1A-2", i3.header.placeName);
            }
            finally
            {
                set.autosaveMinutes = autoMin0;
                SetConsoleOpen(false);
                if (g.Mode != GameMode.Playing) g.SetMode(GameMode.Playing);
                g.SetPhone(PhoneState.Down); g.SetUiModal(false);
            }
        }

        // ================================================================== review C2-A fixes (Design/PhaseC/reports/fixes_C2_A.md)

        static void CallHook(object target, string method)
        {
            var m = target.GetType().GetMethod(method, BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public);
            if (m != null) m.Invoke(target, null);
        }

        static bool Shown(PickupItem p) { return !p.Taken && p.CanInteract && p.GetComponent<Renderer>().enabled && p.GetComponent<Collider>().enabled; }

        static void TestReviewFixesC2(Rig r)
        {
            var s = r.save; var g = r.game; var set = GameSettings.Current;
            float fov0 = set.fov;
            // edit mode runs no OnEnable: hook the pickups' GameState.Reset subscription by hand (unhooked in finally, the event is static)
            CallHook(r.apron, "OnEnable"); CallHook(r.receipt, "OnEnable");
            try
            {
                // #1: take -> New Game -> the pickup is visible and usable again (the back-door key could not be taken twice before)
                if (g.Mode != GameMode.Playing) g.SetMode(GameMode.Playing);
                Face(r, 9f);
                if (r.apron.Taken && !GameState.HasItem("apron")) s.NewGame();          // an earlier test left it taken without the pockets
                if (!r.apron.Taken) r.it.Use(r.apron);
                bool took = r.apron.Taken && GameState.HasItem("apron") && !r.apron.GetComponent<Renderer>().enabled;
                string why = "taken " + r.apron.Taken + ", inPockets " + GameState.HasItem("apron") + ", rendererOn " + r.apron.GetComponent<Renderer>().enabled + ", pockets " + GameState.Data.pockets.Count + ", mode " + g.Mode;
                s.NewGame();
                Check("C2-A #1: take -> New Game -> the pickup shows again and can be taken", took && Shown(r.apron) && !GameState.HasItem("apron"), "took=" + took + " (" + why + ") taken=" + r.apron.Taken);
                r.it.Use(r.apron);
                bool took2 = r.apron.Taken;
                GameState.Adopt(new SaveData());                                       // what MenuController.Awake does on the way to the title
                Check("C2-A #1: take -> state cleared for the title -> the pickup shows again", took2 && Shown(r.apron), "took=" + took2 + " taken=" + r.apron.Taken);
                // a load after a reset still restores a taken item as taken (RestoreState runs after the reset); #7 rides along
                r.it.Use(r.apron);
                s.WriteManual(2, "C2A", true);
                Check("C2-A #7: after a slot save (with its autosave mirror) the pause line names the slot", s.LastSavedLabel().Contains("Slot 2"), s.LastSavedLabel());
                s.NewGame();
                bool shownAfterReset = Shown(r.apron);
                s.ApplyInPlace(SaveSystem.Read(SaveKind.Manual, 2));
                Check("C2-A #1: reset, then a load: the saved 'taken' item is hidden again", shownAfterReset && r.apron.Taken && GameState.HasItem("apron") && !r.apron.GetComponent<Renderer>().enabled, "shown=" + shownAfterReset + " taken=" + r.apron.Taken);
                s.NewGame();

                // #9: the motion light tests its box in local space (a turned box's world AABB is larger)
                var mgo = new GameObject("SensorTest");
                try
                {
                    mgo.transform.SetPositionAndRotation(new Vector3(40f, 0.18f, 0f), Quaternion.Euler(0f, 145f, 0f));
                    var box = mgo.AddComponent<BoxCollider>(); box.size = new Vector3(1.1f, 1.8f, 3.14f); box.center = new Vector3(0f, 0.9f, 0f);
                    bool inCorr = MotionLight.Contains(box, mgo.transform.TransformPoint(new Vector3(0.4f, 0.1f, 1.3f)));
                    bool beside = MotionLight.Contains(box, mgo.transform.TransformPoint(new Vector3(1.0f, 0.1f, 0f)));
                    bool aabb = box.bounds.Contains(mgo.transform.TransformPoint(new Vector3(1.0f, 0.1f, 0f)));
                    Check("C2-A #9: motion light: inside the turned box yes, 0.45 m beside it no", inCorr && !beside, inCorr + "/" + beside + " (world AABB said " + aabb + ")");
                }
                finally { UnityEngine.Object.DestroyImmediate(mgo); }

                // #10: the FOV slider in the pause menu shows at once (the rig's Lerp does not run at timeScale 0)
                g.SetMode(GameMode.Paused);
                set.fov = 75f; r.player.ApplySettings();
                Check("C2-A #10: FOV change under the pause snaps the walking rig", Mathf.Abs(r.cam.CurrentFov - 75f) < 0.01f, r.cam.CurrentFov);
                g.SetMode(GameMode.Playing);
            }
            finally
            {
                set.fov = fov0; r.player.ApplySettings();
                CallHook(r.apron, "OnDisable"); CallHook(r.receipt, "OnDisable");
                if (g.Mode != GameMode.Playing) g.SetMode(GameMode.Playing);
            }
        }

        // ================================================================== play mode in batch

        const string PlayKey = "Game.GameplayTests.Play";
        static double playStart; static int phase; static int lastFrame = -1; static float phaseT; static int steps;
        static Vector3 walkFrom, savedPos;
        static DoorHinged playDoor;

        static GameplayTests()
        {
            if (SessionState.GetBool(PlayKey, false)) EditorApplication.update += PlayDriver;
        }

        public static void RunPlayBatch()
        {
            try
            {
                SaveSystem.DirectoryOverride = ScratchDir();
                BuildScene();
                SessionState.SetBool(PlayKey, true);
                SessionState.SetInt(PlayKey + ".fails", 0);
                SessionState.SetFloat(PlayKey + ".start", (float)EditorApplication.timeSinceStartup);
                EditorApplication.update -= PlayDriver; EditorApplication.update += PlayDriver;
                EditorApplication.EnterPlaymode();
            }
            catch (Exception e) { Debug.LogError("FTF-CHECK gameplay play exception: FAIL " + e); EditorApplication.Exit(1); }
        }

        static void PlayCheck(string name, bool ok, object detail)
        {
            if (!ok) SessionState.SetInt(PlayKey + ".fails", SessionState.GetInt(PlayKey + ".fails", 0) + 1);
            Debug.Log("FTF-CHECK gameplay play " + name + ": " + (ok ? "PASS" : "FAIL") + " " + detail);
        }

        static void FinishPlay()
        {
            int f = SessionState.GetInt(PlayKey + ".fails", 0);
            SessionState.EraseBool(PlayKey);
            EditorApplication.update -= PlayDriver;
            SaveSystem.DirectoryOverride = null;
            Debug.Log("FTF-CHECK gameplay play total: " + f + " FAIL");
            if (EditorApplication.isPlaying) EditorApplication.ExitPlaymode();
            EditorApplication.Exit(f == 0 ? 0 : 1);
        }

        static void PlayDriver()
        {
            float started = SessionState.GetFloat(PlayKey + ".start", (float)EditorApplication.timeSinceStartup);
            if (!EditorApplication.isPlaying)
            {
                if (EditorApplication.timeSinceStartup - started > 120.0) { PlayCheck("play mode started within 120 s", false, "never entered"); FinishPlay(); }
                return;
            }
            if (SaveSystem.DirectoryOverride == null) SaveSystem.DirectoryOverride = Path.GetFullPath(SaveDir);   // statics reset by the domain reload
            var root = GameRoot.I; var p = root != null ? root.Player as GamePlayer : null; var it = root != null ? root.Interactor as Interactor : null;
            if (root == null || p == null || it == null) { if (phase == 0 && phaseT > 5f) { PlayCheck("scene services registered", false, (root != null) + "/" + (p != null) + "/" + (it != null)); FinishPlay(); } phaseT += Time.unscaledDeltaTime; return; }
            // EditorApplication.update can run several times per player frame in batch mode: count each frame's dt once.
            if (Time.frameCount != lastFrame) { lastFrame = Time.frameCount; phaseT += Time.deltaTime; }
            var bob = p.walkingRig != null ? p.walkingRig.GetComponent<FtfHeadBob>() : null;
            switch (phase)
            {
                case 0:   // start a 3 s scripted walk with the head bob Off
                    bool wasPlaying = root.Mode == GameMode.Playing;
                    root.SetMode(GameMode.Playing);
                    PlayCheck("C2-A #2: entering Playing marks the frame (Interact / phone submit ignored in it)", wasPlaying || (GameRoot.ResumedFrame == Time.frameCount && GameRoot.InputConsumedThisFrame), "frame " + GameRoot.ResumedFrame + " / " + Time.frameCount);
                    GameSettings.Current.headBob = HeadBobSetting.Off; p.ApplySettings();
                    p.Teleport(new Vector3(-6f, 0.05f, -6f), 0f, 0f);
                    walkFrom = p.transform.position; steps = 0;
                    if (bob != null) bob.Stepped += OnStep;
                    p.useScriptedMove = true; p.scriptedMove = new Vector2(0f, 1f);
                    phase = 1; phaseT = 0f; break;
                case 1:
                    if (phaseT < 3f) break;
                    p.useScriptedMove = false;
                    if (bob != null) bob.Stepped -= OnStep;
                    float moved = (p.transform.position - walkFrom).magnitude;
                    PlayCheck("controller walks (3 s at 1.5 m/s)", moved > 3.5f && moved < 5f, moved.ToString("0.00") + " m (mode " + root.Mode + ", move " + root.MoveAllowed + ", cc " + p.GetComponent<CharacterController>().enabled + ", dt " + Time.deltaTime.ToString("0.0000") + ", phone " + root.PhoneMode + ")");
                    PlayCheck("steps fire at head bob Off", steps >= 3, steps + " steps");
                    GameSettings.Current.headBob = HeadBobSetting.Full; p.ApplySettings();
                    // Town life M1 (TL-8): phone in hand, sprint held: the player still walks at 1.5 m/s
                    p.Teleport(new Vector3(-6f, 0.05f, -6f), 0f, 0f);
                    root.SetPhone(PhoneState.InHand);
                    walkFrom = p.transform.position;
                    p.useScriptedMove = true; p.scriptedMove = new Vector2(0f, 1f); p.scriptedSprint = true;
                    phase = 10; phaseT = 0f; break;
                case 10:
                    if (phaseT < 3f) break;
                    p.useScriptedMove = false; p.scriptedSprint = false;
                    float movedHand = (p.transform.position - walkFrom).magnitude;
                    PlayCheck("TL-8: phone in hand walks at 1.5 m/s, sprint ignored (3 s)", movedHand > 3.8f && movedHand < 5.2f, movedHand.ToString("0.00") + " m (phone " + root.PhoneMode + ", move " + root.MoveAllowed + ")");
                    PlayCheck("TL-8: look and move allowed, interact not, no cursor (phone in hand)", root.LookAllowed && root.MoveAllowed && !root.InteractAllowed && !root.WantsCursor, root.LookAllowed + "/" + root.MoveAllowed + "/" + root.InteractAllowed + "/" + root.WantsCursor);
                    root.SetPhone(PhoneState.Down);
                    p.Teleport(new Vector3(0f, 0.05f, 0f), 0f, 0f);
                    phase = 2; phaseT = 0f; break;
                case 2:   // the interactor sees the door, use opens it
                    if (phaseT < 0.3f) break;
                    var door = it.Current as DoorHinged;
                    PlayCheck("interactor picks the door in play mode", door != null, it.Current != null ? it.Current.name : "none");
                    PlayCheck("prompt line 'E  Open'", it.PromptLine != null && it.PromptLine.EndsWith("Open"), it.PromptLine);
                    playDoor = door;
                    if (door != null) it.Use(door);
                    phase = 3; phaseT = 0f; break;
                case 3:
                    if (phaseT < 1f) break;
                    var d2 = playDoor;
                    PlayCheck("door opened by interact", d2 != null && d2.IsOpen && !d2.IsMoving, d2 != null ? d2.Angle.ToString("0.0") : "none");
                    p.Teleport(new Vector3(9f, 0.05f, 0f), 0f, 33f);          // the apron lies 1 m ahead at table height
                    phase = 4; phaseT = 0f; break;
                case 4:   // pickup
                    if (phaseT < 0.3f) break;
                    var pick = it.Current as PickupItem;
                    if (pick != null) it.Use(pick);
                    PlayCheck("pickup adds to the pockets", GameState.HasItem("apron"), string.Join(",", GameState.Data.pockets));
                    phase = 5; phaseT = 0f; break;
                case 5:   // save round trip
                    var s = SaveSystem.Instance;
                    savedPos = p.transform.position;
                    bool ok = s != null && s.WriteManual(1, "Play test", false);
                    GameState.RemoveItem("apron"); p.Teleport(new Vector3(-3f, 0.05f, -3f), 90f, 0f);
                    if (s != null) s.LoadSlot(SaveKind.Manual, 1);
                    PlayCheck("save slot 1 and load restore pockets + position", ok && GameState.HasItem("apron") && (p.transform.position - savedPos).magnitude < 0.01f, p.transform.position + " vs " + savedPos);
                    phase = 6; FinishPlay(); break;
            }
        }

        static void OnStep(FtfStepEvent e) { steps++; }

        // ---- FR I
        // 07-1: a new game starts on the pavement, not on a driving line; 14-3: the café's papers follow the game's calendar
        static void TestStartAndPapers()
        {
            var layout = Iwatsuki.EditorTools.IwLayout.Load();
            var start = layout != null ? layout.spawns.Find(x => x.id == "start") : null;
            var graph = AssetDatabase.LoadAssetAtPath<Iwatsuki.IwLaneGraph>(Iwatsuki.EditorTools.IwWorldBuilder.LaneGraphPath);
            Check("FR 07-1: layout spawn 'start' and the lane graph", start != null && graph != null, (start != null) + " / " + (graph != null));
            if (start != null && graph != null)
            {
                float best = float.MaxValue; string at = "";
                var p = new Vector2(start.pos.x, start.pos.z);
                foreach (var seg in graph.segs)
                    for (int i = seg.ptStart + 1; i < seg.ptStart + seg.ptCount; i++)
                    {
                        var a = new Vector2(graph.pts[i - 1].x, graph.pts[i - 1].z); var ab = new Vector2(graph.pts[i].x, graph.pts[i].z) - a;
                        float t = ab.sqrMagnitude > 1e-9f ? Mathf.Clamp01(Vector2.Dot(p - a, ab) / ab.sqrMagnitude) : 0f;
                        float d = (p - (a + ab * t)).magnitude;
                        if (d < best) { best = d; at = seg.id; }
                    }
                // half a car (0.9 m), its mirror and the player's radius (0.3 m) fit into 1.5 m
                Check("FR 07-1: the player starts at least 1.5 m from every driving line", best >= 1.5f, best.ToString("0.00") + " m from " + at);
            }
            var cafe = AssetDatabase.LoadAssetAtPath<TextAsset>("Assets/Game/Content/cafe.json");
            int dates = 0; string wrong = "";
            if (cafe != null)
                foreach (System.Text.RegularExpressions.Match m in System.Text.RegularExpressions.Regex.Matches(cafe.text, @"\b((?:Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day) (\d{1,2}) August\b"))
                {
                    dates++;
                    var day = new DateTime(Iwatsuki.IwCalendar.StartYear, 8, int.Parse(m.Groups[2].Value)).DayOfWeek;
                    if (day.ToString() != m.Groups[1].Value) wrong += m.Value + " is a " + day + "; ";
                }
            Check("FR 14-3: weekdays in the café's papers match the calendar of " + Iwatsuki.IwCalendar.StartYear, dates > 0 && wrong == "", dates + " dates " + wrong);
        }
    }
}
