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
//   Game.EditorTools.GameplayTests.RunLoadBatch  play mode with the real evening and night town (built scenes): the menu's Continue with
//                                                a save made at 19:30 in the evening town opens the night town.
// Run: Tools/unity/run_method.sh Game.EditorTools.GameplayTests.RunBatch   (and ...RunPlayBatch, ...RunLoadBatch)
using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using FtfLook.EditorTools;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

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
                TestStrictRows(r);                                               // FR H
                TestReviewFixes(r);
                TestReviewFixesC2(r);
                TestClockRate();
                TestFr(r);
                TestStartAndPapers();
                TestBuildSeams(r);                                               // FR X
                TestCafeHours(r);                                                // FR CN
                TestCafeClocks();                                                // C5D-6
                TestKeys(r);                                                     // review round 3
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
            // papers with a time on them lie only where that time can have passed: slip 20:12, receipt 20:47 (R2P-6; the assembler reads this list)
            string cafe = File.ReadAllText(GameAssembler.CafeContentPath);
            foreach (var id in new[] { "cafe_order_slip", "cafe_receipt" })
            {
                int at = cafe.IndexOf("\"id\": \"" + id + "\"", StringComparison.Ordinal), from = at < 0 ? -1 : cafe.IndexOf("\"scenes\"", at, StringComparison.Ordinal), to = from < 0 ? -1 : cafe.IndexOf(']', from);
                string scenes = to < 0 ? "" : cafe.Substring(from, to - from);
                Check("café: '" + id + "' lies in the night scene only (R2P-6)", scenes.Contains("\"night\"") && !scenes.Contains("\"evening\"") && !scenes.Contains("\"day\""), scenes.Replace("\n", ""));
            }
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
            bool handGate = !r.game.InteractAllowed && r.game.InteractFromPhone;
            r.game.SetPhone(PhoneState.Use);
            Check("interactor: the phone in the hand has the gate of its own, the phone in use none", handGate && !r.game.InteractAllowed && !r.game.InteractFromPhone, "hand " + handGate);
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
            // pocket limit 6 (found things; the player's own papers do not count, 13-17)
            var saved = new List<string>(GameState.Data.pockets);
            for (int i = 0; !GameState.PocketsFull; i++) GameState.AddItem("dummy_" + i);
            r.it.Use(r.receipt);
            bool opened = r.it.inspect.IsOpen;
            if (opened) r.it.inspect.Keep();
            Check("pickup: refused when 6 items are in the pockets", !GameState.HasItem("receipt") && GameState.FoundCount == GameState.PocketLimit, GameState.FoundCount + " found, " + GameState.Data.pockets.Count + " in all");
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
            // FR-214 (IN-15): every pocket item has its own close-up model, shown with its printed side to the reader and its top edge up
            var ids = new List<string>(); foreach (System.Text.RegularExpressions.Match m in System.Text.RegularExpressions.Regex.Matches(AssetDatabase.LoadAssetAtPath<TextAsset>(GameplayBuild.ItemsPath).text, "\"id\": \"(\\w+)\"")) ids.Add(m.Groups[1].Value);
            foreach (var id in ids)
            {
                var prefab = Resources.Load<GameObject>(ItemDatabase.Get(id).inspectModel); var mf = prefab != null ? prefab.GetComponentInChildren<MeshFilter>() : null;
                int tris = mf != null && mf.sharedMesh != null ? mf.sharedMesh.triangles.Length / 3 : 0;
                iv.OpenItem(id, null, r.cam.transform); Steps(iv.Tick, 0.3f);
                var cf = iv.Copy != null ? iv.Copy.GetComponentInChildren<MeshFilter>() : null; var q = cf != null ? Quaternion.Inverse(r.cam.transform.rotation) * iv.Copy.rotation : Quaternion.identity;
                float up = 0f;                                                             // the print itself: does it climb the picture on the faces turned to the reader?
                if (cf != null && mf != null)
                {
                    var v = cf.sharedMesh.vertices; var uv = cf.sharedMesh.uv; var tr = cf.sharedMesh.triangles; var cam = r.cam.transform;
                    for (int i = 0; i < tr.Length; i += 3)
                    {
                        Vector3 a = cam.InverseTransformPoint(cf.transform.TransformPoint(v[tr[i]])), b = cam.InverseTransformPoint(cf.transform.TransformPoint(v[tr[i + 1]])), c = cam.InverseTransformPoint(cf.transform.TransformPoint(v[tr[i + 2]]));
                        if (Vector3.Cross(b - a, c - a).normalized.z > -0.8f) continue;
                        up += (b.y - a.y) * (uv[tr[i + 1]].y - uv[tr[i]].y) + (c.y - a.y) * (uv[tr[i + 2]].y - uv[tr[i]].y);
                    }
                }
                Check("FR-214: '" + id + "' has a small model, shown upright and facing the reader", up > 0f && tris >= 100 && tris <= 1100 && prefab.GetComponentsInChildren<Collider>(true).Length == 0 && cf != null && cf.sharedMesh == mf.sharedMesh
                    && Vector3.Dot(q * Vector3.up, Vector3.back) > 0.99f && Vector3.Dot(q * Vector3.forward, Vector3.up) > 0.99f, tris + " triangles, print " + up.ToString("F3") + ", up " + (q * Vector3.up).ToString("F2") + " top " + (q * Vector3.forward).ToString("F2"));
                iv.ForceClose(); iv.FlushGate();
            }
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
            foreach (var name in new[] { "A", "B", "C" }) { s.WriteAutosaveNow(name); GameState.Data.playSeconds += SaveSystem.KeepPreviousSeconds; }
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
            // a picture that cannot be written (Windows: held open by a scanner; here: a folder in its place) does not cost the save (FR-663)
            string pic = Path.ChangeExtension(p2, ".png"); Directory.CreateDirectory(Path.Combine(pic, "x"));
            bool kept = s.WriteManual(2, "no picture", false, new byte[] { 1, 2, 3 }); var np = SaveSystem.Read(SaveKind.Manual, 2);
            Directory.Delete(pic, true); if (File.Exists(pic + ".tmp")) File.Delete(pic + ".tmp");
            Check("save: written also when its picture cannot be (FR-663)", kept && np != null && np.placeName == "no picture" && string.IsNullOrEmpty(np.thumbnailFile), np != null ? np.placeName + " '" + np.thumbnailFile + "'" : "null");
            // the wheel in whole notches: a mouse gives 1 at once, a touchpad many small parts (FR-664)
            var wheel = new GameInput.Wheel(); int whole = 0, parts = 0;
            for (int i = 0; i < 3; i++) whole += wheel.Step(1f, i);
            for (int i = 0; i < 24; i++) parts += wheel.Step(-0.125f, 10f + i * 0.01f);
            int late = wheel.Step(-0.6f, 20f) + wheel.Step(-0.6f, 21f), turned = wheel.Step(-0.6f, 21.1f) + wheel.Step(0.6f, 21.2f);
            Check("input: three notches give three steps, 24 eighths of a notch give three back, a rest is forgotten (FR-664)", whole == 3 && parts == -3 && late == 0 && turned == -1, whole + " / " + parts + " / " + late + " / " + turned);
            GameInput.SetPadForTests(true); bool gone = GameInput.PadLost(), again = GameInput.PadLost();
            Check("input: a gamepad that is unplugged while in use pauses once, the hints go back to the keyboard (FR-665)", gone && !again && !GameInput.PadActive, gone + " / " + again);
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
            pk.Choose(0);
            Check("picker: filled slot asks to overwrite", pk.Confirming && pk.confirmPanel.activeSelf, "confirming=" + pk.Confirming);
            pk.Confirm(false);
            Check("picker: No returns to the list", pk.IsOpen && !pk.Confirming, "open=" + pk.IsOpen);
            pk.Choose(SaveSystem.ManualSlots);
            pk.FlushGate();
            Check("picker: Cancel closes and frees the input", !pk.IsOpen && !r.game.UiModal, "modal=" + r.game.UiModal);
            Face(r, 15f, 0.2f, 20f);
            Check("save point: verb says that it saves (13-6)", r.bench.Prompt == "Rest and save" && r.bench.CanInteract, r.bench.Prompt);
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

        // ================================================================== full pass, package G (Design/FullReview/packages/G.md)

        static void TestFr(Rig r)
        {
            var g = r.game; var set = GameSettings.Current; var hud = r.it.hud;
            bool hold0 = set.holdToPress, prompts0 = set.interactionPrompts, always0 = set.phoneTabAlwaysUse;
            set.holdToPress = false; set.interactionPrompts = true; set.phoneTabAlwaysUse = false;
            if (g.Mode != GameMode.Playing) g.SetMode(GameMode.Playing);
            GameState.NewGame("evening", 18 * 60 + 40);
            CallHook(r.it, "OnEnable");                                            // edit mode: settings and device events
            r.door.RestoreState("o=0;l=0;s=1"); r.lockedDoor.RestoreState("o=0;l=1;s=1"); r.drawer.RestoreState("o=0"); r.auto.RestoreState("l=0"); r.sw.RestoreState("on=1");
            r.apron.RestoreState("here"); r.receipt.RestoreState("here"); r.player.SetCrouched(false, true);
            try
            {
                FrLabels(); FrLook(); FrDates(); FrTown(r); FrPrompts(r); FrLongKeys(r); FrDoors(r); FrLobby(r); FrAudio(r); FrPockets(r); FrInspect(r); FrHints(r); FrSaves(r); FrErrors(r); FrClearSpot(r); FrStamps(); FrLeave(r); FrStartStates(r);
            }
            finally
            {
                CallHook(r.it, "OnDisable");
                GameInput.SetPadForTests(false);
                set.holdToPress = hold0; set.interactionPrompts = prompts0; set.phoneTabAlwaysUse = always0;
                hud.Hint = null; r.it.RideHold = 0f; r.it.SetRidePrompt(null, false);
                g.sceneKey = "evening"; g.SetInspecting(false); g.SetPhone(PhoneState.Down);
                if (g.Mode != GameMode.Playing) g.SetMode(GameMode.Playing);
            }
        }

        // 01-10: key names for the device in use
        static void FrLabels()
        {
            GameInput.Ensure();
            Check("FR 01-10: keyboard label", GameInput.KeyLabel(GameInput.Interact, false) == "E" && GameInput.KeyLabel(GameInput.Phone, false) == "Tab", GameInput.KeyLabel(GameInput.Interact, false) + " " + GameInput.KeyLabel(GameInput.Phone, false) + " " + GameInput.KeyLabel(GameInput.Move, false) + " " + GameInput.KeyLabel(GameInput.PhoneFocus, false));
            var pad = new[] { GameInput.Interact, GameInput.Phone, GameInput.Read, GameInput.Back, GameInput.Pockets, GameInput.Pause, GameInput.PhoneFocus, GameInput.Sprint, GameInput.Move, GameInput.AppPrev, GameInput.RideDismount };
            var want = new[] { "A", "Y", "X", "B", "View", "Menu", "LT", "L3", "Left stick", "LB", "A" };
            var got = new List<string>(); bool all = true;
            for (int i = 0; i < pad.Length; i++) { got.Add(GameInput.KeyLabel(pad[i], true)); all &= got[i] == want[i]; }
            Check("FR 01-10: gamepad labels", all, string.Join(", ", got));
            Check("FR 01-10: an action without a pad button keeps its key", GameInput.KeyLabel(GameInput.App1, true) == "1", GameInput.KeyLabel(GameInput.App1, true));
            int b = -1; for (int i = 0; i < GameInput.Interact.bindings.Count; i++) if (GameInput.Interact.bindings[i].groups.Contains("Gamepad")) b = i;
            UnityEngine.InputSystem.InputActionRebindingExtensions.ApplyBindingOverride(GameInput.Interact, b, "<Gamepad>/rightShoulder");
            string re = GameInput.KeyLabel(GameInput.Interact, true);
            UnityEngine.InputSystem.InputActionRebindingExtensions.RemoveBindingOverride(GameInput.Interact, b);
            Check("FR 01-10: a rebound pad button", re == "RB", re);
            int n = 0; Action h = () => n++;
            GameInput.SetPadForTests(false); GameInput.DeviceChanged += h;
            GameInput.SetPadForTests(true); GameInput.SetPadForTests(true); GameInput.SetPadForTests(false);
            GameInput.DeviceChanged -= h;
            Check("FR 01-10: DeviceChanged once per change", n == 2, n);
        }

        // 02-15: one smoothing for walking, cars and the bike; the total rotation stays the same
        static void FrLook()
        {
            foreach (int level in new[] { 0, 1, 2 })
                foreach (float fps in new[] { 30f, 144f })
                {
                    Vector2 pending = Vector2.zero, sum = Vector2.zero; float first = 0f;
                    for (int i = 0; i < (int)(fps * 1.5f); i++)
                    {
                        var d = GameInput.SmoothLook(ref pending, i == 0 ? new Vector2(30f, -8f) : Vector2.zero, level, 1f / fps);
                        if (i == 0) first = d.x; sum += d;
                    }
                    Check("FR 02-15: look smoothing " + level + " at " + fps + " fps turns the full angle", (sum - new Vector2(30f, -8f)).magnitude < 0.01f && (level == 0 ? first == 30f : first < 29f), "first " + first.ToString("0.0") + ", sum " + sum);
                }
        }

        // 01-7, 14-5, 05-9: the date of the clock, past midnight and past the end of the month
        static void FrDates()
        {
            var d = new SaveData { clockMinutes = 24 * 60 + 30 };
            Check("FR 01-7: 00:30 after the first evening is Saturday 16 August", d.ClockLabel() == "8月16日 (土) 00:30" && MenuTexts.ShortDate(d, null) == "Sat 16 Aug, 00:30" && MenuTexts.LongDate(d, null) == "Saturday 16 August, 00:30", d.ClockLabel() + " / " + MenuTexts.ShortDate(d, null) + " / " + MenuTexts.LongDate(d, null));
            d.clockMinutes = 2 * 24 * 60 + 30;
            Check("FR 01-7: two nights on it is Sunday 17 August", MenuTexts.LongDate(d, null) == "Sunday 17 August, 00:30", MenuTexts.LongDate(d, null));
            d = new SaveData { dayIndex = 17, clockMinutes = 600f };
            Check("FR 01-7: after 31 August comes 1 September", d.ClockLabel() == "9月1日 (月) 10:00" && MenuTexts.ShortDate(d, null) == "Mon 1 Sep, 10:00", d.ClockLabel() + " / " + MenuTexts.ShortDate(d, null));
        }

        // 13-2, FR-2: the scene of a save follows its clock
        static void FrTown(Rig r)
        {
            Check("FR 13-2: scene keys at a clock", GameScenes.AtClock("evening", 19 * 60 + 30) == "night" && GameScenes.AtClock("night", 24 * 60 + 300) == "day" && GameScenes.AtClock("day", 17 * 60) == "evening" && GameScenes.AtClock("", 23 * 60) == "night"
                  && GameScenes.AtClock("st_higashi_iwatsuki_evening", 23 * 60) == "st_higashi_iwatsuki_night" && GameScenes.AtClock("st_iwatsuki_night", 9 * 60) == "st_iwatsuki_evening" && GameScenes.AtClock("train_evening", 22 * 60) == "train_night", "");
            var s = r.save; bool ok = true; string why = "";
            foreach (var k in new[] { "evening", "night", "day" })
            {
                r.game.sceneKey = k; s.NewGame();
                string t = GameScenes.TimeForClock(GameState.Data.clockMinutes);
                ok &= t == k; why += k + " starts " + GameState.ClockText() + " ";
            }
            r.game.sceneKey = "evening"; s.NewGame(); ok &= GameState.ClockText() == "17:58";
            GameState.Data.clockMinutes = 19 * 60 + 30;
            s.WriteManual(1, "Dusk", false);
            var i = SaveSystem.Info(SaveKind.Manual, 1);
            Check("FR 13-2: New Game starts in the town of its clock, 17:58 in the evening; a save made there at 19:30 is offered as the night town", ok && i.exists && i.header.scene == "night" && SaveSystem.Read(SaveKind.Manual, 1).scene == "evening",
                why + (i.header != null ? i.header.scene : "none"));
            GameState.Data.clockMinutes = 18 * 60; s.WriteManual(1, "Evening", false);
            Check("FR 13-2: ... at 18:00 it stays the evening town and loads in place", SaveSystem.Info(SaveKind.Manual, 1).header.scene == "evening" && s.LoadSlot(SaveKind.Manual, 1) && r.game.Mode == GameMode.Playing, r.game.Mode);
        }

        // R2P-1: the phone in the hand hides nothing that can be used, and E puts it away and uses it
        static void FrPhoneInHand(Rig r)
        {
            const string Away = "   (puts the phone away)";
            var it = r.it; var g = r.game;
            bool own = !GameInput.PressedBesidePhone(GameInput.Interact) && GameInput.KeyBesidePhone(GameInput.Interact, false) == "E" && GameInput.KeyBesidePhone(GameInput.RideDismount, false) == "E"
                && GameInput.KeyBesidePhone(GameInput.Interact, true) == null && GameInput.KeyBesidePhone(GameInput.RideDismount, true) == null
                && GameInput.KeyBesidePhone(GameInput.PhoneSelect, false) == null && GameInput.KeyBesidePhone(GameInput.Read, true) == "X";
            Check("R2P-1: E is free while the phone is in the hand; the left mouse button and the pad's A stay the phone's", own, GameInput.KeyBesidePhone(GameInput.Interact, false) + " / " + (GameInput.KeyBesidePhone(GameInput.Interact, true) ?? "none"));
            Face(r, 0f); bool wasOpen = r.door.IsOpen; g.SetPhone(PhoneState.InHand); CallHook(it, "Update");
            string key = it.PromptLine;
            r.door.holdToUse = true; CallHook(it, "Update"); string hold = it.PromptLine; r.door.holdToUse = false;
            GameInput.SetPadForTests(true); CallHook(it, "Update"); string pad = it.PromptLine; GameInput.SetPadForTests(false);
            g.SetPhone(PhoneState.Use); CallHook(it, "Update"); string use = it.PromptLine; g.SetPhone(PhoneState.InHand);
            Check("R2P-1: with the phone in the hand the line names the target and says what happens to the phone; on the pad it names the phone's key; in use there is none",
                  key == "E  Open" + Away && hold == "Hold E  Open" + Away && pad == "Y  Put the phone away   (Open)" && use == null, key + " | " + hold + " | " + pad + " | " + use);
            CallHook(it, "Update");
            TransitCommon.SimulatedPressFrame = Time.frameCount; CallHook(it, "Update"); TransitCommon.SimulatedPressFrame = -1;
            Check("R2P-1: one press of E puts the phone away and opens the door", g.PhoneMode == PhoneState.Down && r.door.IsOpen != wasOpen, g.PhoneMode + ", open " + wasOpen + " -> " + r.door.IsOpen);
            r.it.Use(r.door); Steps(r.door.Step, 1f);
            // a locked door names no key: a press does not put the phone away for it
            Face(r, 24f); g.SetPhone(PhoneState.InHand); CallHook(it, "Update"); string locked = it.PromptLine;
            TransitCommon.SimulatedPressFrame = Time.frameCount; CallHook(it, "Update"); TransitCommon.SimulatedPressFrame = -1;
            Check("R2P-1: nothing to use (\"Locked\"): no line, and the phone stays in the hand", locked == null && g.PhoneMode == PhoneState.InHand, (locked ?? "none") + ", " + g.PhoneMode);
            // ride prompts
            r.player.Teleport(new Vector3(-20f, 0f, -10f), 180f, 0f);
            it.SetRidePrompt("Get in", true); CallHook(it, "Update"); string ride = it.PromptLine;
            g.SetPhone(PhoneState.Down); CallHook(it, "Update"); string free = it.PromptLine;
            Check("R2P-1: a ride prompt too, and it follows the phone", ride == "E  Get in" + Away && free == "E  Get in", ride + " | " + free);
            it.SetRidePrompt(null, false);
        }

        // 02-6, 13-11, 04-14, 13-10, 02-15: the prompt line
        static void FrPrompts(Rig r)
        {
            var it = r.it; var hud = it.hud; var set = GameSettings.Current;
            Face(r, 0f); r.door.holdToUse = true;
            CallHook(it, "Update");
            Check("FR 04-14: a hold says so", it.PromptLine == "Hold E  Open", it.PromptLine);
            set.holdToPress = true; GameSettings.NotifyChanged(); CallHook(it, "Update");
            Check("FR 04-14: ... not when long actions are single presses", it.PromptLine == "E  Open", it.PromptLine);
            set.holdToPress = false; GameSettings.NotifyChanged(); r.door.holdToUse = false; CallHook(it, "Update");
            GameInput.SetPadForTests(true); CallHook(it, "Update");
            string pad = it.PromptLine;
            GameInput.SetPadForTests(false); CallHook(it, "Update");
            Check("FR 01-10: the open prompt follows the device", pad == "A  Open" && it.PromptLine == "E  Open", pad + " / " + it.PromptLine);
            // a locked door: no key without its key, "Unlock" with a key
            r.lockedDoor.RestoreState("o=0;l=1;s=1"); Face(r, 24f); CallHook(it, "Update");
            string locked = it.PromptLine; GameState.AddItem("back_door_key"); CallHook(it, "Update");
            Check("FR 04-14: 'Locked' has no key, 'Unlock' has one", locked == "Locked" && it.PromptLine == "E  Unlock", locked + " / " + it.PromptLine);
            GameState.RemoveItem("back_door_key");
            // the ride prompt only while its key works
            r.player.Teleport(new Vector3(-20f, 0f, -10f), 180f, 0f);
            it.SetRidePrompt("Stop here", true); CallHook(it, "Update"); string free = it.PromptLine;
            r.game.SetInspecting(true); CallHook(it, "Update"); string busy = it.PromptLine; r.game.SetInspecting(false);
            r.game.SetPhone(PhoneState.InHand); it.SetRidePrompt("The bike stays outside", false); CallHook(it, "Update"); string line = it.PromptLine; r.game.SetPhone(PhoneState.Down);
            Check("FR 02-6 / 13-11: a ride prompt shows while its key works, a statement always", free == "E  Stop here" && busy == null && line == "The bike stays outside", free + " / " + busy + " / " + line);
            it.SetRidePrompt(null, false);
            FrPhoneInHand(r);
            it.RideHold = 0.5f; CallHook(it, "Update"); float fill = hud.holdFill != null ? hud.holdFill.fillAmount : -1f;
            it.RideHold = 0f; CallHook(it, "Update");
            Check("FR 02-15: a ride's hold fills the ring", Mathf.Abs(fill - 0.5f) < 0.01f && hud.holdFill.fillAmount == 0f, fill);
            // toasts long enough to read
            var ft = typeof(GameHud).GetField("toastT", BindingFlags.Instance | BindingFlags.NonPublic);
            var secs = new List<float>();
            foreach (int n in new[] { 10, 60, 140 }) { hud.Toast(new string('x', n)); secs.Add((float)ft.GetValue(hud)); }
            // the longest notice of the game, also in a scene built with a one-line toast
            const string Fare = "You rode a train, so the fare is 157 yen. Touch your card at the exit gate after paying the difference at the fare adjustment machine.";
            hud.toast.textWrappingMode = TMPro.TextWrappingModes.NoWrap; hud.toast.rectTransform.sizeDelta = new Vector2(420f, 18f); CallHook(hud, "WrapToast");
            hud.Toast(Fare); hud.toast.ForceMeshUpdate(true);
            Check("FR 13-10: the longest notice wraps and is not cut", !hud.toast.isTextTruncated && hud.toast.textInfo.lineCount == 2 && hud.toast.textInfo.characterInfo[hud.toast.textInfo.characterCount - 1].character == '.' && hud.toast.textInfo.characterInfo[hud.toast.textInfo.characterCount - 1].isVisible,
                hud.toast.textInfo.lineCount + " lines, " + hud.toast.textInfo.characterCount + " of " + Fare.Length + " characters");
            ft.SetValue(hud, 0f); if (hud.toastGroup != null) hud.toastGroup.alpha = 0f;
            Check("FR 13-10: toast time grows with the text (10, 60, 140 characters)", Mathf.Abs(secs[0] - 2.2f) < 0.01f && Mathf.Abs(secs[1] - 5f) < 0.01f && Mathf.Abs(secs[2] - 9f) < 0.01f, string.Join(" ", secs));
        }

        /// <summary>The player's own keys for a test: pairs of an action ("Interact", or "Move/up" for a part) and a path, as the Controls page binds them
        /// (the primary binding). OwnKeys takes them back. Also for the other test classes.</summary>
        public static void BindKeys(params string[] pairs)
        {
            for (int i = 0; i + 1 < pairs.Length; i += 2)
            {
                var n = pairs[i].Split('/'); var a = GameInput.FindAction(n[0]);
                a.ApplyBindingOverride(MenuRebinder.PrimaryIndex(a, n.Length > 1 ? n[1] : null), pairs[i + 1]);
            }
            GameSettings.NotifyChanged();
        }
        public static void OwnKeys()
        {
            GameInput.Asset.RemoveAllBindingOverrides();
            string own = GameSettings.Current.bindingOverrides; if (!string.IsNullOrEmpty(own)) GameInput.Asset.LoadBindingOverridesFromJson(own);
            GameSettings.NotifyChanged();
        }
        public static readonly string[] ArrowKeys = { "Move/up", "<Keyboard>/upArrow", "Move/left", "<Keyboard>/leftArrow", "Move/down", "<Keyboard>/downArrow", "Move/right", "<Keyboard>/rightArrow" };

        // R5U-3: no line on the prompt keeps its end to itself, whatever the player's keys are called: the longest lines of the game with short and long key names
        static void FrLongKeys(Rig r)
        {
            var hud = r.it.hud; var g = r.game; var cut = new List<string>(); int n = 0, folded = 0; float widest = 0f;
            void Show(string s)
            {
                hud.SetTarget(true, s); var t = hud.prompt; t.ForceMeshUpdate(true, true); n++;
                var ti = t.textInfo; var room = t.rectTransform.rect.size; float w = t.textBounds.size.x; widest = Mathf.Max(widest, w);
                if (ti.lineCount > 1) folded++;
                bool whole = !t.isTextTruncated && ti.lineCount <= 2 && ti.characterCount > 0 && ti.characterInfo[ti.characterCount - 1].character == s[s.Length - 1] && w <= room.x + 0.5f && t.textBounds.size.y <= room.y + 0.5f;
                if (!whole) cut.Add(s);
            }
            var stand = new GameObject("TaxiStandTest"); var hgo = new GameObject("LongKeyHints"); var fh = hgo.AddComponent<FirstHints>();
            var text = typeof(FirstHints).GetMethod("Text", BindingFlags.Instance | BindingFlags.NonPublic);
            var verbs = new[] { stand.AddComponent<TaxiStand>().Prompt, BusDirector.PPress, "Pay the fare difference", BikeContent.Current.promptChainOff, "Wait for the first train" };
            void All()
            {
                string use = GameInput.KeyLabel(GameInput.Interact), move = GameInput.KeyLabel(GameInput.Move);
                g.SetPhone(PhoneState.Down);
                foreach (var d in new[] { "omiya", "kashiwa", "kasukabe", "nanakodai", "nodashi", "takayanagi" })
                { Show(BenchWait.PromptLine(true, false, RailNames.DestEn(d), use, move)); Show(BenchWait.PromptLine(true, true, RailNames.DestEn(d), use, move)); Show(BenchWait.PromptLine(false, false, RailNames.DestEn(d), use, move)); }
                foreach (var v in verbs) Show("Hold " + use + "  " + v);
                foreach (var h in new[] { FirstHints.Hint.Walk, FirstHints.Hint.RideBike, FirstHints.Hint.RideScooter }) Show((string)text.Invoke(fh, new object[] { h }));
                g.SetPhone(PhoneState.InHand);
                foreach (var v in verbs) Show(Interactor.HandLine(GameInput.Interact, false, v));
                Show(Interactor.HandLine(GameInput.Interact, true, "Rent")); Show(BenchWait.PromptLine(false, false, "Takayanagi", use, move));
                foreach (var h in new[] { FirstHints.Hint.PhoneUse, FirstHints.Hint.Map }) Show((string)text.Invoke(fh, new object[] { h }));
            }
            try
            {
                GameInput.SetPadForTests(false); All();
                Check("R5U-3: with the default keys every prompt stays in one row", cut.Count == 0 && folded == 0, n + " lines, " + folded + " in two rows, widest " + widest.ToString("0"));
                GameInput.SetPadForTests(true); All(); GameInput.SetPadForTests(false);
                foreach (var k in new[] { "space", "enter", "backspace", "pageDown", "rightCtrl", "contextMenu", "numpadEnter" })
                {
                    string p = "<Keyboard>/" + k;
                    BindKeys("Interact", p, "Phone", "<Keyboard>/printScreen", "Sprint", "<Keyboard>/numpadEnter", "PhoneFocus", "<Keyboard>/rightShift", "App3", "<Keyboard>/scrollLock",
                             "Pedal", "<Keyboard>/pageUp", "Brake", "<Keyboard>/pageDown", "PedalHard", "<Keyboard>/rightShift", "Mode", "<Keyboard>/rightCtrl", "Bell", "<Keyboard>/numpadEnter");
                    All(); BindKeys(ArrowKeys); All(); OwnKeys();
                }
                Check("R5U-3: no prompt loses its end with long key names (at most two rows)", cut.Count == 0 && folded > 0, n + " lines, " + folded + " in two rows, widest " + widest.ToString("0") + (cut.Count > 0 ? ", cut: " + cut.Count + ", first \"" + cut[0] + "\"" : ""));
                g.SetPhone(PhoneState.InHand); BindKeys("Interact", "<Keyboard>/backspace"); Show(Interactor.HandLine(GameInput.Interact, false, verbs[0]));
                string two = hud.prompt.text; g.SetPhone(PhoneState.Down); hud.SetTarget(true, Interactor.HandLine(GameInput.Interact, false, verbs[0])); string one = hud.prompt.text;
                Check("R5U-3: a line too wide beside the phone breaks at its gap, and goes back to one row when the phone is away", two.EndsWith("\n(puts the phone away)", StringComparison.Ordinal) && !one.Contains("\n"), two.Replace("\n", " // ") + " | " + one);
            }
            finally { OwnKeys(); GameInput.SetPadForTests(false); g.SetPhone(PhoneState.Down); hud.SetTarget(false, null); UnityEngine.Object.DestroyImmediate(stand); UnityEngine.Object.DestroyImmediate(hgo); }
        }

        // 01-3: a leaf that meets the player waits and goes on
        static void FrDoors(Rig r)
        {
            int blocked = 0; Action<Interactable, string> h = (x, what) => { if (what == "blocked") blocked++; };
            var sgo = new GameObject("SlidingDoor"); sgo.transform.position = new Vector3(28f, 0f, 1.2f);
            var leaf = Box("Leaf", sgo.transform, new Vector3(0f, 1f, 0f), new Vector3(0.8f, 2f, 0.04f));
            var slide = sgo.AddComponent<DoorSliding>(); slide.leaf = leaf.transform; slide.openOffset = new Vector3(0.8f, 0f, 0f); slide.Init();
            Interactable.Feedback += h;
            try
            {
                var d = r.door; d.RestoreState("o=0;l=0;s=1"); d.swingBothWays = false; d.openAngle = 90f;
                r.player.Teleport(new Vector3(-0.1f, 0f, 0.8f), 0f, 0f);
                r.it.Use(d); Steps(d.Step, 1f);
                float at = Mathf.Abs(d.Angle); int first = blocked; bool waits = d.IsMoving;
                r.player.Teleport(new Vector3(-0.1f, 0f, -0.7f), 0f, 0f); Steps(d.Step, 1.5f);
                Check("FR 01-3: a door that met the player opens fully once they step back", at > 1f && at < 85f && first == 1 && waits && Mathf.Abs(Mathf.Abs(d.Angle) - 90f) < 0.5f && !d.IsMoving && blocked == 1, at.ToString("0.0") + " -> " + d.Angle.ToString("0.0") + ", blocked " + blocked);
                d.RestoreState("o=0;l=0;s=1"); r.player.Teleport(new Vector3(-0.1f, 0f, 0.8f), 0f, 0f);
                r.it.Use(d); Steps(d.Step, 1f); r.it.Use(d); Steps(d.Step, 1f);
                Check("FR 01-3: a second press while it waits closes it", !d.IsOpen && Mathf.Abs(d.Angle) < 0.5f, d.Angle);
                d.RestoreState("o=0;l=0;s=1"); d.swingBothWays = true;

                blocked = 0; r.player.Teleport(new Vector3(28.9f, 0f, 1.2f), 0f, 0f);
                r.it.Use(slide); Steps(slide.Step, 1f); float t0 = slide.OpenAmount;
                r.player.Teleport(new Vector3(28.9f, 0f, -0.5f), 0f, 0f); Steps(slide.Step, 1f);
                Check("FR 01-3: a sliding door goes on too", t0 < 0.9f && slide.OpenAmount > 0.999f && blocked == 1, t0.ToString("0.00") + " -> " + slide.OpenAmount.ToString("0.00") + ", blocked " + blocked);

                blocked = 0; r.drawer.RestoreState("o=0"); r.player.Teleport(new Vector3(3f, 0f, 0.35f), 0f, 0f);
                r.it.Use(r.drawer); Steps(r.drawer.Step, 1f); float q0 = r.drawer.OpenAmount;
                r.player.Teleport(new Vector3(3f, 0f, -0.6f), 0f, 0f); Steps(r.drawer.Step, 1f);
                Check("FR 01-3: a drawer goes on too", q0 < 0.9f && r.drawer.OpenAmount > 0.999f && blocked == 1, q0.ToString("0.00") + " -> " + r.drawer.OpenAmount.ToString("0.00") + ", blocked " + blocked);
                r.drawer.RestoreState("o=0");
            }
            finally { Interactable.Feedback -= h; UnityEngine.Object.DestroyImmediate(sgo); Physics.SyncTransforms(); }
        }

        static AutoDoor LobbyDoor(string name, Vector3 at, GamePlayer p)
        {
            var go = new GameObject(name); go.transform.position = at;
            var leaf = Box("Leaf", go.transform, new Vector3(0f, 1f, 0f), new Vector3(1f, 2f, 0.03f));
            var d = go.AddComponent<AutoDoor>(); d.leaves = new[] { leaf.transform }; d.openOffsets = new[] { new Vector3(1f, 0f, 0f) };
            d.radius = 1.4f; d.locked = true; d.player = p; d.Init(); CallHook(d, "OnEnable");
            return d;
        }

        // FR-2: an evening save made in the café's wind lobby loads between two locked doors
        static void FrLobby(Rig r)
        {
            var outer = LobbyDoor("LobbyOuter", new Vector3(32f, 0f, 0f), r.player); var inner = LobbyDoor("LobbyInner", new Vector3(32f, 0f, 1.76f), r.player);
            var zone = new GameObject("Zone").AddComponent<Iwatsuki.IwIndoorZone>(); zone.transform.position = new Vector3(32f, 0f, 6.9f); zone.size = new Vector3(12f, 3.6f, 14f); CallHook(zone, "OnEnable");
            try
            {
                Action<float> both = dt => { outer.Step(dt); inner.Step(dt); };
                r.player.Teleport(new Vector3(32f, 0f, 0.9f), 0f, 0f); Steps(both, 1.5f);
                Check("FR-2: shut in between two locked automatic doors: the outer one lets the player out, the inner one stays shut", outer.OpenAmount > 0.99f && inner.OpenAmount < 0.01f, outer.OpenAmount + " / " + inner.OpenAmount);
                r.player.Teleport(new Vector3(32f, 0f, -1f), 180f, 0f); Steps(both, 1.5f);
                Check("FR-2: outside it closes and stays locked", outer.OpenAmount < 0.01f, outer.OpenAmount);
                r.player.Teleport(new Vector3(32f, 0f, 2.6f), 0f, 0f); Steps(both, 1.5f);
                Check("FR-2: from the closed room neither opens", outer.OpenAmount < 0.01f && inner.OpenAmount < 0.01f, outer.OpenAmount + " / " + inner.OpenAmount);
            }
            finally
            {
                foreach (var d in new[] { outer, inner }) { CallHook(d, "OnDisable"); UnityEngine.Object.DestroyImmediate(d.gameObject); }
                CallHook(zone, "OnDisable"); UnityEngine.Object.DestroyImmediate(zone.gameObject); Physics.SyncTransforms();
            }
        }

        // 01-2, 11-4: one sound per use, none on a load
        static void FrAudio(Rig r)
        {
            var missing = new List<string>();
            foreach (var n in InteractionAudio.ClipNames) if (Resources.Load<AudioClip>(InteractionAudio.Folder + n) == null) missing.Add(n);
            Check("FR 01-2: the 12 interaction clips are in Resources (package K)", missing.Count == 0, missing.Count == 0 ? "all" : "missing " + string.Join(", ", missing));
            var go = new GameObject("InteractionAudioTest"); var ia = go.AddComponent<InteractionAudio>();
            CallHook(ia, "OnEnable");
            try
            {
                r.door.RestoreState("o=0;l=0;s=1"); r.lockedDoor.RestoreState("o=0;l=1;s=1"); r.drawer.RestoreState("o=0"); r.apron.RestoreState("here");
                Check("FR 01-2: a restore is silent", ia.Started == 0, ia.Started);
                var log = new List<string>(); bool one = true; int before = 0;
                Action<string> note = want => { one &= ia.Started == before + 1 && ia.LastName == want; log.Add(ia.LastName + (ia.Started == before + 1 ? "" : " x" + (ia.Started - before))); before = ia.Started; };
                Face(r, 0f); r.it.Use(r.door); note("hinge_open"); Steps(r.door.Step, 1f); r.it.Use(r.door); note("hinge_close"); Steps(r.door.Step, 1f);
                Face(r, 24f); r.it.Use(r.lockedDoor); note("locked_rattle");
                GameState.AddItem("back_door_key"); r.it.Use(r.lockedDoor); note("hinge_open"); GameState.RemoveItem("back_door_key");
                Face(r, 3f); r.it.Use(r.drawer); note("drawer_open"); Steps(r.drawer.Step, 1f); r.it.Use(r.drawer); note("drawer_close"); Steps(r.drawer.Step, 1f);
                r.it.Use(r.sw); note("light_switch"); r.it.Use(r.sw); note("light_switch");
                Face(r, 9f); r.it.Use(r.apron); note("pick_up");
                Face(r, 9.6f); r.receipt.RestoreState("here"); r.it.Use(r.receipt); note("pick_up");
                r.it.inspect.PutBack(); Steps(r.it.inspect.Tick, 0.4f); r.it.inspect.FlushGate(); note("put_back");
                r.player.Teleport(new Vector3(20f, 0f, 0f), 0f, 0f); Steps(r.auto.Step, 1.2f); note("auto_open");
                r.player.Teleport(new Vector3(20f, 0f, -4f), 0f, 0f); Steps(r.auto.Step, 1.2f); note("auto_close");
                Check("FR 01-2: every use starts one sound, the right one", one, string.Join(", ", log));
                r.it.Use(r.notice); r.it.inspect.ForceClose(); r.it.inspect.FlushGate();
                bool board = ia.Started == before;
                r.game.SetMode(GameMode.Loading); r.door.SetOpen(true, false); r.game.SetMode(GameMode.Playing);
                Check("FR 01-2: a board on the wall and anything outside free play are silent", board && ia.Started == before, ia.Started - before);
                var src = go.GetComponentsInChildren<AudioSource>(true);
                Check("FR 01-2: 3D sources, no Doppler", src.Length == 4 && src[0].spatialBlend == 1f && src[0].dopplerLevel == 0f && src[0].minDistance == 1f, src.Length);
            }
            finally
            {
                CallHook(ia, "OnDisable"); UnityEngine.Object.DestroyImmediate(go);
                r.door.RestoreState("o=0;l=0;s=1"); r.lockedDoor.RestoreState("o=0;l=1;s=1"); GameState.RemoveItem("apron"); r.apron.RestoreState("here"); r.receipt.RestoreState("here");
            }
        }

        // 13-17, 01-8: own papers take no place
        static void FrPockets(Rig r)
        {
            GameState.NewGame("evening", 18 * 60 + 40);
            var pv = r.it.pockets;
            for (int i = 0; i < 6; i++) GameState.AddItem("dummy_" + i);
            bool full = GameState.PocketsFull && !GameState.AddItem("dummy_6");
            bool paper = GameState.AddItem(TransitMath.ReceiptItem);
            Check("FR 13-17: six found things fit beside the PASMO, the taxi receipt still goes in", GameState.HasItem(IcCard.ItemId) && full && paper && GameState.FoundCount == 6 && GameState.Data.pockets.Count == 8 && TransitMath.ReceiptItem == GameState.TaxiReceiptId, GameState.FoundCount + " found, " + GameState.Data.pockets.Count + " in all");
            CallHook(pv, "MarkDirty"); pv.Open();
            int shown = 0; foreach (var row in pv.rows) if (row.gameObject.activeSelf) shown++;
            var panel = (RectTransform)pv.rows[0].parent; float low = pv.rows[7].anchoredPosition.y - pv.rows[7].sizeDelta.y;
            Check("FR 13-17: the list shows all eight inside its panel and counts the found ones", shown == 8 && pv.footer.text.StartsWith("6 / 6") && panel.sizeDelta.y <= 450f && -low <= panel.sizeDelta.y - PocketsView.FootHeight, shown + " rows, " + pv.footer.text + ", panel " + panel.sizeDelta.y);
            pv.ForceClose();
            // a scene built with six rows
            for (int i = 6; i < 8; i++) UnityEngine.Object.DestroyImmediate(pv.rows[i].gameObject);
            Array.Resize(ref pv.rows, 6); Array.Resize(ref pv.highlights, 6); Array.Resize(ref pv.names, 6); Array.Resize(ref pv.lines, 6);
            CallHook(pv, "FitRows"); CallHook(pv, "MarkDirty"); pv.Open();
            shown = 0; foreach (var row in pv.rows) if (row != null && row.gameObject.activeSelf) shown++;
            Check("FR 13-17: a scene built with six rows gets the other two at run time", pv.rows.Length == 8 && shown == 8 && pv.names[7].text == ItemDatabase.NameOf(TransitMath.ReceiptItem) && pv.names[7] != pv.names[5] && pv.lines[7] != null && pv.highlights[7] != null, shown + " rows, last " + pv.names[7].text);
            pv.ForceClose();
            GameState.NewGame("evening", 18 * 60 + 40); CallHook(pv, "MarkDirty");
        }

        // 14-4: the writers' mark; a kept paper follows the pockets
        static void FrInspect(Rig r)
        {
            Check("FR 14-4: the placeholder mark is cut, the text stays", InspectView.StripMark("Paid in cash. (placeholder: who orders thirteen?)") == "Paid in cash." && InspectView.StripMark("A [placeholder]") == "A" && InspectView.StripMark("Placeholder notice text.") == "Placeholder notice text." && InspectView.StripMark(null) == "", "");
            var ta = AssetDatabase.LoadAssetAtPath<TextAsset>(GameplayBuild.ItemsPath); int left = 0, n = 0;
            foreach (System.Text.RegularExpressions.Match m in System.Text.RegularExpressions.Regex.Matches(ta.text + File.ReadAllText("Assets/Game/Content/cafe.json"), "\"transcript\"\\s*:\\s*\"((?:[^\"\\\\]|\\\\.)*)\""))
            { n++; if (InspectView.StripMark(m.Groups[1].Value).IndexOf("placeholder", StringComparison.OrdinalIgnoreCase) >= 0) left++; }
            Check("FR 14-4: no transcript of the game shows the mark", n >= 10 && left == 0, n + " transcripts, " + left + " left");
            var plain = System.Text.RegularExpressions.Regex.Matches(ta.text + File.ReadAllText("Assets/Game/Content/cafe.json"), "\"(?:transcript|description)\"\\s*:\\s*\"[^\"]*\\bcafe\\b[^\"]*\"", System.Text.RegularExpressions.RegexOptions.IgnoreCase);
            Check("R5U-4: the papers of the game write \"café\"", plain.Count == 0, plain.Count > 0 ? plain[0].Value : "none without the accent");
            r.it.inspect.OpenItem("staff_notice", null, r.cam.transform);
            Check("FR 14-4: ... nor does the open view", r.it.inspect.transcriptText.text.Length > 20 && !r.it.inspect.transcriptText.text.Contains("placeholder"), r.it.inspect.transcriptText.text);
            CallHook(r.it.inspect, "OnEnable");
            GameInput.SetPadForTests(true); string pad = r.it.inspect.hintText.text; GameInput.SetPadForTests(false); string key = r.it.inspect.hintText.text;
            pad = System.Text.RegularExpressions.Regex.Replace(pad, "<[^>]+>", ""); key = System.Text.RegularExpressions.Regex.Replace(key, "<[^>]+>", "");      // without the colour of the keys (FR-375)
            BindKeys("Read", "<Keyboard>/t", "Back", "<Keyboard>/backspace"); string bound = System.Text.RegularExpressions.Regex.Replace(r.it.inspect.hintText.text, "<[^>]+>", ""); OwnKeys();
            CallHook(r.it.inspect, "OnDisable");
            Check("R5U-2: ... and the keys bound in the pause menu over the open view", bound.Contains("T  Read") && bound.Contains("Backspace  Put back"), bound);
            Check("FR 01-10: the inspect hints follow the device", pad.Contains("X  Read") && pad.Contains("B  Put back") && key.Contains("R  Read"), pad + " / " + key);
            r.it.inspect.ForceClose(); r.it.inspect.FlushGate();
            var paper = r.notice; bool ck = paper.canKeep; string id = paper.itemId;
            paper.canKeep = true; paper.itemId = "staff_notice"; CallHook(paper, "OnEnable");
            try
            {
                GameState.AddItem("staff_notice"); GameState.Adopt(JsonUtility.FromJson<SaveData>(JsonUtility.ToJson(GameState.Data)));
                bool gone = paper.Kept && !paper.GetComponent<Renderer>().enabled;
                GameState.NewGame("evening", 18 * 60 + 40);
                Check("FR 01-8: a paper kept in another town variant does not hang here too, after New Game it does", gone && !paper.Kept && paper.GetComponent<Renderer>().enabled, gone + "/" + paper.Kept);
            }
            finally { CallHook(paper, "OnDisable"); paper.canKeep = ck; paper.itemId = id; }
        }

        // 13-6: each hint once per save, never over a prompt, never with the option off
        static void FrHints(Rig r)
        {
            var g = r.game; var hud = r.it.hud; var set = GameSettings.Current; bool sup = FirstHints.Suppressed, sw = SaveSystem.SuppressWrites;
            FirstHints.Suppressed = false; SaveSystem.SuppressWrites = false;
            GameState.NewGame("evening", 18 * 60 + 40); GameState.Data.phone.threads.Clear();
            var go = new GameObject("HintsTest"); var fh = go.AddComponent<FirstHints>(); CallHook(fh, "OnEnable");
            var speed = typeof(GamePlayer).GetProperty("HorizontalSpeed").GetSetMethod(true);
            Action<float> tick = dt => { fh.Tick(g, hud, dt); hud.SetTarget(false, null); };
            try
            {
                speed.Invoke(r.player, new object[] { 0f });                       // an earlier scripted walk may have left its speed
                Steps(tick, 1f);
                bool walk = fh.Showing == (int)FirstHints.Hint.Walk && hud.prompt.text.Contains("Walk") && hud.HintVisible;
                string text = hud.prompt.text;
                hud.SetTarget(true, "E  Open"); bool under = hud.prompt.text == "E  Open" && !hud.HintVisible;
                set.interactionPrompts = false; Steps(tick, 0.1f); bool off = hud.prompt.text == ""; set.interactionPrompts = true;
                Check("FR 13-6: the walk hint shows at the start, under no other prompt, off with the option", walk && under && off, text + " / " + under + " / " + off);
                Steps(tick, 6f); bool stays = fh.Showing == (int)FirstHints.Hint.Walk;
                speed.Invoke(r.player, new object[] { 1.5f }); Steps(tick, 2.5f); speed.Invoke(r.player, new object[] { 0f });
                Check("FR 13-6: it stays until 3 m are walked", stays && GameState.Flag("hint_walk") == 1 && fh.Showing < 0, fh.Showing);
                GameState.Data.phone.threads.Add(new ThreadSave { threadId = "t", delivered = new List<string> { "m1" } }); Steps(tick, 1.2f);
                bool phone = fh.Showing == (int)FirstHints.Hint.Phone; text = hud.prompt.text;
                g.SetPhone(PhoneState.InHand); Steps(tick, 0.1f); bool use = fh.Showing == (int)FirstHints.Hint.PhoneUse; text += " / " + hud.prompt.text;
                g.SetPhone(PhoneState.Use); Steps(tick, 0.1f); bool none = fh.Showing < 0;
                g.SetPhone(PhoneState.InHand); Steps(tick, 0.1f); bool map = fh.Showing == (int)FirstHints.Hint.Map; text += " / " + hud.prompt.text; Steps(tick, 13f);
                Check("FR 13-6: phone with the first message, then how to use it, then the map", phone && use && none && map && GameState.Flag("hint_phone") == 1 && GameState.Flag("hint_phone_use") == 1 && GameState.Flag("hint_map") == 1 && fh.Showing < 0, text);
                g.SetPhone(PhoneState.Down); Steps(tick, 0.5f); bool quiet = fh.Showing < 0;
                GameState.AddItem("order_slip"); Steps(tick, 0.1f); bool pockets = fh.Showing == (int)FirstHints.Hint.Pockets; text = hud.prompt.text;
                g.SetPocketsOpen(true); Steps(tick, 0.1f); g.SetPocketsOpen(false); Steps(tick, 0.1f);
                Check("FR 13-6: pockets after the first thing taken, until they were open", quiet && pockets && fh.Showing < 0 && GameState.Flag("hint_pockets") == 1, text);
                GameState.Adopt(JsonUtility.FromJson<SaveData>(JsonUtility.ToJson(GameState.Data))); Steps(tick, 2f);
                bool never = fh.Showing < 0;
                GameState.NewGame("evening", 18 * 60 + 40); Steps(tick, 0.1f); bool again = fh.Showing == (int)FirstHints.Hint.Walk;
                FirstHints.Suppressed = true; Steps(tick, 0.1f); bool sup1 = fh.Showing < 0 && hud.prompt.text == "";
                Check("FR 13-6: never again after a load, again in a new game, none in captures", never && again && sup1, never + "/" + again + "/" + sup1);
                FirstHints.Suppressed = false; GameState.Data.playSeconds = 3000; GameState.Adopt(GameState.Data); Steps(tick, 0.1f);
                Check("FR 13-6: a save from before the hints does not explain walking", fh.Showing != (int)FirstHints.Hint.Walk, fh.Showing);
                // the save hint: in the building of a save point
                GameState.NewGame("evening", 18 * 60 + 40); GameState.SetFlag("hint_walk");
                var zone = new GameObject("Zone").AddComponent<Iwatsuki.IwIndoorZone>(); zone.transform.position = new Vector3(15f, 0f, 0f); zone.size = new Vector3(6f, 3f, 6f); CallHook(zone, "OnEnable");
                CallHook(fh, "Start"); Face(r, 15f, -1f); Steps(tick, 0.1f); bool save = fh.Showing == (int)FirstHints.Hint.Save; text = hud.prompt.text;
                Face(r, 9f, -1f); Steps(tick, 0.1f); bool outside = fh.Showing < 0;
                CallHook(zone, "OnDisable"); UnityEngine.Object.DestroyImmediate(zone.gameObject);
                Check("FR 13-6: the save point is named in its building only", save && outside && text.Contains("Test bench"), text);
            }
            finally { CallHook(fh, "OnDisable"); UnityEngine.Object.DestroyImmediate(go); FirstHints.Suppressed = sup; SaveSystem.SuppressWrites = sw; set.interactionPrompts = true; g.SetPhone(PhoneState.Down); hud.Hint = null; hud.SetTarget(false, null); }
        }

        // 01-12, 01-14, 13-15: files
        static void FrSaves(Rig r)
        {
            var s = r.save; GameState.NewGame("evening", 18 * 60 + 40);
            string p3 = SaveSystem.PathOf(SaveKind.Manual, 3);
            SaveSystem.Delete(SaveKind.Manual, 3);
            Check("FR 01-12: no file is 'Empty'", SaveSystem.Info(SaveKind.Manual, 3).Detail == "Empty" && !SaveSystem.Info(SaveKind.Manual, 3).unreadable, SaveSystem.Info(SaveKind.Manual, 3).Detail);
            File.WriteAllText(p3, "{ broken"); var bad = SaveSystem.Info(SaveKind.Manual, 3);
            r.save.picker.Open("Test bench", s); r.save.picker.Choose(2); bool asked = r.save.picker.Confirming; string row = r.save.picker.details[2].text; r.save.picker.ForceClose();
            Check("FR 01-12: a damaged file is not 'Empty' and is asked about before it is overwritten", !bad.exists && bad.unreadable && bad.Detail == "Cannot be read" && row == bad.Detail && asked, bad.Detail + ", asked " + asked);
            s.WriteManual(1, "X", false); var f = SaveSystem.Read(SaveKind.Manual, 1); f.saveVersion = SaveData.CurrentVersion + 1; File.WriteAllText(p3, JsonUtility.ToJson(f, true));
            Check("FR 01-12: a save of a newer version says so", SaveSystem.Info(SaveKind.Manual, 3).newer && SaveSystem.Info(SaveKind.Manual, 3).Detail.StartsWith("From a newer"), SaveSystem.Info(SaveKind.Manual, 3).Detail);
            SaveSystem.Delete(SaveKind.Manual, 3);
            // rotation, on a worker thread as in play (nothing in it may need the main thread): picture and header of the previous one; a damaged
            // newest does not push out the older one
            string a0 = SaveSystem.PathOf(SaveKind.Auto, 0), a1 = SaveSystem.PathOf(SaveKind.Auto, 1);
            SaveSystem.Delete(SaveKind.Auto, 0); SaveSystem.Delete(SaveKind.Auto, 1);
            bool worker = AutoOnWorker(s, "P1", new byte[] { 1, 2, 3 }) && AutoOnWorker(s, "P2", new byte[] { 4, 5 });
            var i1 = SaveSystem.Info(SaveKind.Auto, 1);
            Check("FR 01-14: written on a worker thread, the previous autosave keeps its own picture and header", worker && i1.exists && i1.header.placeName == "P1" && i1.header.slot == 1 && i1.thumbnailPath.EndsWith("auto_1.png") && File.ReadAllBytes(i1.thumbnailPath).Length == 3 && File.ReadAllBytes(SaveSystem.Info(SaveKind.Auto, 0).thumbnailPath).Length == 2, worker + " " + i1.thumbnailPath);
            File.WriteAllText(a0, "x"); File.WriteAllText(a0 + ".bak", "x"); worker = AutoOnWorker(s, "P3", null);
            var kept = SaveSystem.Read(SaveKind.Auto, 1); var fresh = SaveSystem.Read(SaveKind.Auto, 0);
            Check("FR 01-14: ... and a damaged newest one does not replace the one before", worker && kept != null && kept.placeName == "P1" && fresh != null && fresh.placeName == "P3", worker + " " + (kept != null ? kept.placeName : "none"));
            // autosaves of a newer version of the game: this one saves on, and both are still there
            foreach (var old in Directory.GetFiles(SaveSystem.Dir, "auto_?.newer.*")) File.Delete(old);
            for (int k = 0; k < 2; k++)
            {
                f = SaveSystem.Read(SaveKind.Auto, k); f.saveVersion = SaveData.CurrentVersion + 1; f.placeName = "N" + k;
                File.WriteAllText(SaveSystem.PathOf(SaveKind.Auto, k), JsonUtility.ToJson(f, true)); File.WriteAllBytes(Path.ChangeExtension(SaveSystem.PathOf(SaveKind.Auto, k), ".png"), new byte[k + 1]);
            }
            SaveSystem.InvalidateInfoCache();
            foreach (var name in new[] { "P4", "P5", "P6" }) { s.WriteAutosaveNow(name); GameState.Data.playSeconds += SaveSystem.KeepPreviousSeconds; }
            string aside = "";
            for (int k = 0; k < 2; k++)
            {
                string n = Path.ChangeExtension(k == 0 ? a0 : a1, ".newer.json"), pic = Path.ChangeExtension(n, ".png");
                var d = File.Exists(n) ? JsonUtility.FromJson<SaveData>(File.ReadAllText(n)) : null;
                aside += (d != null ? d.placeName + " v" + d.saveVersion : "gone") + (File.Exists(pic) ? " + " + File.ReadAllBytes(pic).Length : "") + "; ";
            }
            int v = SaveData.CurrentVersion + 1; kept = SaveSystem.Read(SaveKind.Auto, 1); fresh = SaveSystem.Read(SaveKind.Auto, 0);
            Check("FR 01-12: the autosaves of a newer version are kept aside", aside == "N0 v" + v + " + 1; N1 v" + v + " + 2; " && kept != null && kept.placeName == "P5" && fresh != null && fresh.placeName == "P6", aside);
            // place names
            var names = new List<string>();
            foreach (var k in new[] { "evening", "st_higashi_iwatsuki_night", "train_night" }) { r.game.sceneKey = k; s.WriteAutosaveNow(""); names.Add(SaveSystem.Read(SaveKind.Auto, 0).placeName); }
            r.game.sceneKey = "evening";
            Check("FR 13-15: an autosave without a name gets the place", names[0].Length > 0 && names[1] == "Higashi-Iwatsuki Station" && names[2] == "On the train", string.Join(" / ", names));
        }

        /// <summary>One autosave as the coroutine of play writes it: captured here, the files on a worker thread.</summary>
        static bool AutoOnWorker(SaveSystem s, string place, byte[] png)
        {
            var write = typeof(SaveSystem).GetMethod("WriteAutoFiles", BindingFlags.Static | BindingFlags.NonPublic);
            if (write == null) return false;
            var d = s.Capture(SaveKind.Auto, 0, place); string dir = SaveSystem.Dir;
            bool ok = System.Threading.Tasks.Task.Run(() => (bool)write.Invoke(null, new object[] { d, dir, png, false })).Result;
            SaveSystem.InvalidateInfoCache();
            return ok;
        }

        // R2P-2, R2P-3, R2P-13: when the game saves by itself
        static void FrLeave(Rig r)
        {
            var s = r.save; var g = r.game; var set = GameSettings.Current; int min0 = set.autosaveMinutes;
            Func<int, string> auto = k => { var d = SaveSystem.Read(SaveKind.Auto, k); return d != null ? d.placeName : "none"; };
            try
            {
                s.NewGame(); SaveSystem.Delete(SaveKind.Auto, 0); SaveSystem.Delete(SaveKind.Auto, 1);
                set.autosaveMinutes = 10; g.SetPhone(PhoneState.InHand); s.TickAutosaveTimer(599f); bool early = SaveSystem.Info(SaveKind.Auto, 0).exists;
                s.TickAutosaveTimer(2f); bool hand = SaveSystem.Info(SaveKind.Auto, 0).exists; g.SetPhone(PhoneState.Down); set.autosaveMinutes = 0;
                Check("R2P-2: ten minutes with the phone in the hand give a timed autosave", !early && hand, early + "/" + hand);

                // an old game, a new one, "Quit" 20 s after its first autosave
                s.NewGame(); s.WriteAutosaveNow("Old game"); s.NewGame(); s.WriteAutosaveNow("Start"); GameState.Data.playSeconds = 20;
                g.SetPhone(PhoneState.InHand); g.SetMode(GameMode.Paused);
                string why = s.LeaveBlocked; bool saved = s.SaveOnLeave(); g.SetMode(GameMode.Playing); g.SetPhone(PhoneState.Down);
                var now = SaveSystem.Read(SaveKind.Auto, 0);
                Check("R2P-3: leaving from the pause menu saves the moment, and the game before the new one is still there", why == null && saved && now != null && Math.Abs(now.playSeconds - 20) < 0.01 && now.placeName != "Start" && auto(1) == "Old game",
                    (why ?? "free") + ", " + saved + ", " + auto(0) + " / " + auto(1));
                Check("R2P-13: the picker writes the play time like the load page", SaveSystem.Info(SaveKind.Auto, 0).Detail.EndsWith(MenuTexts.PlayTime(20) + " played"), SaveSystem.Info(SaveKind.Auto, 0).Detail);
                GameState.Data.playSeconds = 90; s.WriteAutosaveNow("Later");
                var before = SaveSystem.Read(SaveKind.Auto, 1);
                Check("R2P-3: a minute of play later the two autosaves roll on", auto(0) == "Later" && before != null && Math.Abs(before.playSeconds - 20) < 0.01, auto(0) + " / " + auto(1));
                s.WriteManual(1, "Slot", false); s.ApplyInPlace(SaveSystem.Read(SaveKind.Manual, 1)); s.WriteAutosaveNow("Branch"); string branch = auto(0) + " / " + auto(1);
                s.ApplyInPlace(SaveSystem.Read(SaveKind.Auto, 0)); s.WriteAutosaveNow("On"); string on = auto(0) + " / " + auto(1);
                Check("R2P-3: after a load of a slot the newest autosave of the game that was left is kept, after a load of the autosave itself it is replaced", branch == "Branch / Later" && on == "On / Later", branch + "; " + on);

                // where no save is possible
                g.InCar = true; string car = s.LeaveBlocked; bool wrote = s.SaveOnLeave(); g.InCar = false;
                GameState.Data.rail.rideStage = "cruise"; string train = s.LeaveBlocked; GameState.Data.rail.rideStage = "";
                g.SetMode(GameMode.Scripted); string scripted = s.LeaveBlocked; g.SetMode(GameMode.Playing);
                Check("R2P-3: not in a car, on a train or in a scripted scene, and it says why", car != null && car.Contains("ride") && !wrote && train == car && scripted != null && scripted != car && auto(0) == "On", car + " / " + scripted + ", " + auto(0));

                // the end of a trip: the scene change carries the wish for a save
                var trip = s.Capture(SaveKind.Auto, 0, RailTravel.TravelPlace);
                SaveSystem.CarryForTravel(); s.ApplyInPlace(trip); bool none = s.AutosavePending;
                SaveSystem.CarryForTravel(true); s.ApplyInPlace(trip); bool asked = s.AutosavePending;
                GameState.Data.playSeconds += 100; s.FlushPendingAutosave();
                Check("R2P-3: a taxi from the station saves on arrival, a plain change of scene does not", !none && asked && !s.AutosavePending && auto(1) == "On", none + "/" + asked + ", " + auto(0) + " / " + auto(1));
            }
            finally { set.autosaveMinutes = min0; g.InCar = false; g.SetPhone(PhoneState.Down); g.SetMode(GameMode.Playing); s.NewGame(); }
        }

        // R2G-1: a save that knows nothing of this scene's objects
        static void FrStartStates(Rig r)
        {
            var s = r.save; s.NewGame();
            r.lockedDoor.RestoreState("o=0;l=1;s=1"); r.door.RestoreState("o=0;l=0;s=1"); r.drawer.RestoreState("o=0"); r.sw.RestoreState("on=1");
            s.NoteStartStates();
            var d = s.Capture(SaveKind.Manual, 1, "Evening"); d.objects.RemoveAll(o => o.id.StartsWith("evening:", StringComparison.Ordinal));
            r.lockedDoor.RestoreState("o=1;l=0;s=1"); r.door.RestoreState("o=1;l=0;s=1"); r.drawer.RestoreState("o=1"); r.sw.RestoreState("on=0");
            s.ApplyInPlace(d);
            Check("R2G-1: loaded in place, doors, locks, drawers and lights without a state in the save start afresh", !r.lockedDoor.IsOpen && r.lockedDoor.locked && !r.door.IsOpen && !r.drawer.IsOpen && r.sw.IsOn,
                r.lockedDoor.CaptureState() + " " + r.door.CaptureState() + " " + r.drawer.CaptureState() + " " + r.sw.CaptureState());
            r.door.RestoreState("o=1;l=0;s=1"); var with = s.Capture(SaveKind.Manual, 1, "Evening"); r.door.RestoreState("o=0;l=0;s=1");
            s.ApplyInPlace(with);
            Check("R2G-1: ... and a state in the save still wins", r.door.IsOpen, r.door.CaptureState());
            r.door.RestoreState("o=0;l=0;s=1"); r.lockedDoor.RestoreState("o=0;l=1;s=1");
        }

        // 01-15: an error in one listener or object
        static void FrErrors(Rig r)
        {
            var s = r.save; GameState.NewGame("evening", 18 * 60 + 40);
            bool cap = false, res = false;
            Action<SaveData> bang = x => { throw new InvalidOperationException("test"); }; Action<SaveData> c2 = x => cap = true, r2 = x => res = true;
            s.Capturing += bang; s.Capturing += c2; s.Restored += bang; s.Restored += r2;
            bool ok; GameMode mode;
            var log = Debug.unityLogger; bool on = log.logEnabled; log.logEnabled = false;
            try
            {
                r.door.RestoreState("o=1;l=0;s=1"); ok = s.WriteManual(3, "Errors", false); r.door.RestoreState("o=0;l=0;s=1");
                s.ApplyInPlace(SaveSystem.Read(SaveKind.Manual, 3)); mode = r.game.Mode;
            }
            finally { log.logEnabled = on; s.Capturing -= bang; s.Capturing -= c2; s.Restored -= bang; s.Restored -= r2; }
            Check("FR 01-15: a throwing listener costs neither the save nor the load", ok && cap && res && r.door.IsOpen && mode == GameMode.Playing, ok + "/" + cap + "/" + res + "/" + mode);
            r.door.RestoreState("o=0;l=0;s=1"); SaveSystem.Delete(SaveKind.Manual, 3);
            var m = typeof(SaveSystem).GetMethod("Ritual", BindingFlags.Instance | BindingFlags.NonPublic);
            var run = (System.Collections.IEnumerator)m.Invoke(s, new object[] { 3, "Test bench" });
            run.MoveNext(); bool started = s.RitualRunning && r.game.Mode == GameMode.Scripted;
            ((IDisposable)run).Dispose();                                                  // what an exception inside it does
            Check("FR 01-15: a broken save ritual gives the picture and the controls back", started && !s.RitualRunning && r.game.Mode == GameMode.Playing, started + "/" + s.RitualRunning + "/" + r.game.Mode);
        }

        // FR-2: something stands where the player saved
        static void FrClearSpot(Rig r)
        {
            var s = r.save; var at = new Vector3(-12f, 0f, 6f);
            r.player.Teleport(at, 90f, 0f); s.WriteManual(3, "Spot", false);
            s.ApplyInPlace(SaveSystem.Read(SaveKind.Manual, 3));
            bool stays = (r.player.transform.position - at).magnitude < 1e-3f;
            var cart = Box("Cart", null, at + Vector3.up, new Vector3(0.6f, 2f, 0.6f)); var wall = Box("Wall", null, at + new Vector3(0f, 1f, 0.45f), new Vector3(12f, 2f, 0.1f));
            Physics.SyncTransforms();
            s.ApplyInPlace(SaveSystem.Read(SaveKind.Manual, 3));
            Vector3 p = r.player.transform.position; bool free = r.player.ClearSpot() && (r.player.transform.position - p).magnitude < 1e-3f;
            Check("FR-2: a free place is kept; a taken one is left on the same side of the wall", stays && (p - at).magnitude > 0.3f && (p - at).magnitude < 2.2f && p.z < at.z + 0.4f && free, p.ToString("F2"));
            UnityEngine.Object.DestroyImmediate(cart); UnityEngine.Object.DestroyImmediate(wall); Physics.SyncTransforms();
            SaveSystem.Delete(SaveKind.Manual, 3); Face(r, 0f);
        }

        // 02-2, FR-134: which files make a scene stale
        static void FrStamps()
        {
            var game = GameAssembler.SourceFiles(); var town = GameSceneChecks.WorldSources(GameAssembler.ScenePaths[1]);
            var station = GameSceneChecks.WorldSources(RailScenes.PathOf(RailScenes.Kind.Higashi, true)); var train = GameSceneChecks.WorldSources(RailScenes.PathOf(RailScenes.Kind.Train, false));
            const string rail = "Assets/Game/Editor/Rail/", iw = "Assets/Iwatsuki/";
            var miss = new List<string>();
            Action<List<string>, string, string> want = (l, who, f) => { if (!l.Contains(f)) miss.Add(who + ": " + f); };
            foreach (var f in new[] { "CarriageBuilder.cs", "CarriageBuilder.Mesh.cs", "RailWiring.cs", "RideWiring.cs" }) want(game, "assembly", rail + f);
            want(game, "assembly", iw + "Layout/iwatsuki_transit.json");
            foreach (var f in new[] { "Editor/IwWorldBuilder.cs", "Editor/IwWorldBuilder.Transit.cs", "Editor/IwWorldConfig.cs", "Editor/IwMaterialBuilder.cs", "Layout/iwatsuki_layout.json", "Layout/iwatsuki_lanes.json" }) want(town, "town", iw + f);
            foreach (var f in new[] { "RailScenes.cs", "StationBuilder.cs", "StationBuilder.Higashi.Plaza.cs" }) want(station, "station", rail + f);
            foreach (var f in new[] { "RailScenes.cs", "CarriageBuilder.Cruise.cs" }) want(train, "train", rail + f);
            foreach (var l in new[] { game, town, station, train }) foreach (var f in l) if (!File.Exists(f) || f.EndsWith("Tests.cs", StringComparison.Ordinal)) miss.Add("not a source: " + f);
            Check("FR 02-2: a change of the train, station or world generator makes the scene stale", miss.Count == 0, miss.Count == 0 ? game.Count + " + " + town.Count + " / " + station.Count + " / " + train.Count + " files" : string.Join(", ", miss));
            string a = Path.Combine(SaveSystem.Dir, "stamp_a.txt"), b = Path.Combine(SaveSystem.Dir, "stamp_b.txt"); var two = new[] { b, a };
            File.WriteAllText(a, "one\ntwo"); File.WriteAllText(b, "x"); string h = Iwatsuki.EditorTools.IwEditorUtil.HashFiles(two);
            File.WriteAllText(a, "one\r\ntwo"); bool same = Iwatsuki.EditorTools.IwEditorUtil.HashFiles(new[] { a, b }) == h;
            File.WriteAllText(a, "one\nthree"); bool other = Iwatsuki.EditorTools.IwEditorUtil.HashFiles(two) != h;
            File.Delete(a); File.Delete(b);
            Check("FR 02-2: the hash follows the text of the files, not their order or line endings", same && other, same + "/" + other);
            string path = GameAssembler.ScenePaths[0], now = Iwatsuki.EditorTools.IwEditorUtil.HashFiles(town);
            Check("FR 02-2: a world without a stamp or with another one is refused", GameSceneChecks.WorldProblem(path, now) == null && GameSceneChecks.WorldProblem(path, null) != null && GameSceneChecks.WorldProblem(path, "0123456789abcdef") != null, now);

            // R4L-3: the light of a quick bake or with tried lamps is never built into a player, and a full bake of tried lamps is still a trial
            var scene = UnityEditor.SceneManagement.EditorSceneManager.NewPreviewScene(); var root = new GameObject(GameAssembler.IwRuntimeName); var ls = new LightingSettings(); var said = new List<string>();
            try
            {
                UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(root, scene); var s = root.AddComponent<Iwatsuki.IwWorldStamp>(); bool unknown;
                Action<bool> ask = isTown => { string p = GameSceneChecks.BakeProblem(s, isTown, ls, out unknown); said.Add(unknown ? "?" : p == null ? "ok" : p.Substring(0, 5)); };
                ls.indirectSampleCount = Iwatsuki.EditorTools.IwWorldConfig.IndirectSamples; ask(true); ask(false);
                Iwatsuki.EditorTools.IwWorldBuilder.StampBake(scene, false, false); ask(true);
                Iwatsuki.EditorTools.IwWorldBuilder.StampBake(scene, true, false); ask(true);
                Iwatsuki.EditorTools.IwWorldBuilder.StampBake(scene, false, true); ask(true);
                Iwatsuki.EditorTools.IwWorldBuilder.StampBake(scene, false, false); Iwatsuki.EditorTools.IwWorldBuilder.StampTried(scene, true); ask(true);
                Iwatsuki.EditorTools.IwWorldBuilder.StampBake(scene, false, false); ask(true); string word = s.bake;
                Iwatsuki.EditorTools.IwWorldBuilder.StampTried(scene, false); Iwatsuki.EditorTools.IwWorldBuilder.StampBake(scene, false, false); ask(true);
                s.bake = ""; ls.indirectSampleCount = 96; ask(false);
                string all = string.Join(" ", said);
                Check("R4L-3: a quick bake, a bake with one state or tried lamps is refused, a scene that does not say is let through", all == "? ok ok quick trial trial trial ok quick" && word == "trial", all);
            }
            finally { UnityEngine.Object.DestroyImmediate(root); UnityEngine.Object.DestroyImmediate(ls); UnityEditor.SceneManagement.EditorSceneManager.ClosePreviewScene(scene); }
        }

        // ================================================================== play mode in batch

        const string PlayKey = "Game.GameplayTests.Play";
        static double playStart; static int phase; static int lastFrame = -1; static float phaseT; static int steps;
        static Vector3 walkFrom, savedPos;
        static DoorHinged playDoor;
        static int playSounds, asyncFrame, rampFrames, rampGood, rampSeen;

        static GameplayTests()
        {
            if (!SessionState.GetBool(PlayKey, false)) return;
            if (!SessionState.GetBool(PlayKey + ".load", false)) { EditorApplication.update += PlayDriver; return; }
            SaveSystem.DirectoryOverride = Path.GetFullPath(SaveDir);                       // before the scene wakes up: never the player's files
            GameSettings.PathOverride = LoadSettingsPath;
            EditorApplication.update += LoadDriver;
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
            SessionState.EraseBool(PlayKey); SessionState.EraseBool(PlayKey + ".load");
            EditorApplication.update -= PlayDriver; EditorApplication.update -= LoadDriver;
            SaveSystem.DirectoryOverride = null; GameSettings.PathOverride = null;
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
                    var ia = root.GetComponent<InteractionAudio>();
                    PlayCheck("FR 01-2 / 13-6: the root brings the interaction sounds and the first hints", ia != null && root.GetComponent<FirstHints>() != null, ia != null);
                    playSounds = ia != null ? ia.Started : 0;
                    if (door != null) it.Use(door);
                    phase = 3; phaseT = 0f; break;
                case 3:
                    if (phaseT < 1f) break;
                    var d2 = playDoor;
                    PlayCheck("door opened by interact", d2 != null && d2.IsOpen && !d2.IsMoving, d2 != null ? d2.Angle.ToString("0.0") : "none");
                    var ia2 = root.GetComponent<InteractionAudio>();
                    PlayCheck("FR 01-2: one sound for the door", ia2 != null && ia2.Started == playSounds + 1 && ia2.LastName == "hinge_open", ia2 != null ? ia2.LastName : "none");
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
                    // FR 01-14: the autosave is spread out; a second one waits for the first
                    bool taken = s != null && s.RequestAutosave("Async"), running = SaveSystem.AutosaveRunning;
                    bool second = s != null && s.RequestAutosave("Async 2"); GameState.Data.playSeconds += SaveSystem.KeepPreviousSeconds;      // a minute apart (R2P-3)
                    PlayCheck("FR 01-14: an autosave runs in steps, a second one waits", taken && running && !second && s.AutosavePending, taken + "/" + running + "/" + second);
                    phase = 6; phaseT = 0f; asyncFrame = Time.frameCount; break;
                case 6:
                    if ((SaveSystem.AutosaveRunning || SaveSystem.Instance.AutosavePending) && phaseT < 10f) break;
                    var first = SaveSystem.Read(SaveKind.Auto, 1); var last = SaveSystem.Read(SaveKind.Auto, 0);
                    PlayCheck("FR 01-14: both are written, newest first", first != null && last != null && first.placeName == "Async" && last.placeName == "Async 2" && last.pockets.Contains("apron") && SaveSystem.RunSave != null && SaveSystem.RunSave.placeName == "Async 2",
                        (first != null ? first.placeName : "-") + " / " + (last != null ? last.placeName : "-") + " after " + (Time.frameCount - asyncFrame) + " frames");
                    // FR 01-14: whoever reads the files first gets the finished save
                    SaveSystem.Instance.RequestAutosave("Async 3");
                    var now3 = SaveSystem.Info(SaveKind.Auto, 0);
                    PlayCheck("FR 01-14: reading the saves finishes one on its way", now3.exists && now3.header.placeName == "Async 3" && !SaveSystem.AutosaveRunning, now3.exists ? now3.header.placeName : "none");
                    // FR 01-6: sprint down a 29.5 degree ramp (the steepest stairs of the town)
                    var ramp = GameObject.CreatePrimitive(PrimitiveType.Cube); ramp.name = "Ramp";
                    ramp.transform.SetPositionAndRotation(new Vector3(-20f, 3.4f, 0f), Quaternion.Euler(29.5f, 0f, 0f)); ramp.transform.localScale = new Vector3(3f, 0.2f, 12f);
                    Physics.SyncTransforms();
                    p.Teleport(ramp.transform.TransformPoint(new Vector3(0f, 0.5f, -0.45f)) + Vector3.up * 0.05f, 0f, 0f);
                    p.useScriptedMove = true; p.scriptedMove = new Vector2(0f, 1f); p.scriptedSprint = true; rampFrames = rampGood = 0; rampSeen = Time.frameCount;
                    phase = 7; phaseT = 0f; break;
                case 7:
                    if (phaseT > 0.4f && Time.frameCount != rampSeen) { rampSeen = Time.frameCount; rampFrames++; if (p.HorizontalSpeed > 1.5f) rampGood++; }
                    if (phaseT < 2.6f) break;
                    p.useScriptedMove = false; p.scriptedSprint = false;
                    PlayCheck("FR 01-6: sprinting down a 29.5 degree ramp keeps the ground", rampFrames > 10 && rampGood >= rampFrames * 0.95f, rampGood + " of " + rampFrames + " frames, at " + p.transform.position);
                    phase = 20; phaseT = 0f; break;
                case 20: SoundRig(); phase = 21; phaseT = 0f; break;
                case 21:   // R3F-2: headphones plugged in = a new audio system; everything that played goes on, a sting that is due still comes
                    if (phaseT < 1.5f) break;
                    foreach (var q in goesOn) wasAt.Add(q.isPlaying ? q.time : -1f);
                    AudioSettings.Reset(AudioSettings.GetConfiguration());
                    phase = 22; phaseT = 0f; break;
                case 22:
                    if (phaseT < 0.5f) break;
                    string quiet = ""; for (int i = 0; i < goesOn.Count; i++) if (wasAt[i] < 0.5f || !goesOn[i].isPlaying || goesOn[i].time < wasAt[i]) quiet += goesOn[i].name + " " + wasAt[i].ToString("0.0") + " -> " + (goesOn[i].isPlaying ? goesOn[i].time.ToString("0.0") : "off") + "; ";
                    PlayCheck("R3F-2: after a change of the output device the bed, the room hum, the menu drone and a station loop go on where they were", goesOn.Count == 4 && quiet == "", goesOn.Count + " sources " + quiet + (GameObject.Find("Nobody").GetComponent<AudioSource>().isPlaying ? "(Unity starts sources again by itself)" : "(a source nobody keeps is off)"));
                    bool early = due != null && due.time > 0f;
                    PlayCheck("R3F-2: ... a scheduled sound waits for its moment", due != null && due.isPlaying && !early, due != null ? due.isPlaying + " at " + due.time.ToString("0.00") : "none");
                    phase = 23; phaseT = 0f; break;
                case 23:
                    if (phaseT < 2.5f) break;
                    PlayCheck("R3F-2: ... and then comes", due != null && due.isPlaying && due.time > 0.2f && due.time < 1.6f, due != null ? due.isPlaying + " at " + due.time.ToString("0.00") : "none");
                    AudioListener.pause = true; phase = 24; phaseT = 0f; break;
                case 24:   // R4_sound: the device changes while the pause menu is open
                    if (phaseT < 0.5f) break;
                    wasAt.Clear(); foreach (var q in goesOn) wasAt.Add(q.time);
                    AudioSettings.Reset(AudioSettings.GetConfiguration());
                    phase = 25; phaseT = 0f; break;
                case 25:
                    if (phaseT < 0.7f) break;
                    string ran = ""; for (int i = 0; i < goesOn.Count; i++) if (Mathf.Abs(goesOn[i].time - wasAt[i]) > 0.1f) ran += goesOn[i].name + " " + wasAt[i].ToString("0.0") + " -> " + goesOn[i].time.ToString("0.0") + "; ";
                    PlayCheck("R4 sound: the output device changes in the pause menu: the pause holds and nothing sounds behind it", AudioListener.pause && ran == "", "pause " + AudioListener.pause + " " + ran);
                    AudioListener.pause = false; phase = 26; phaseT = 0f; break;
                case 26:
                    if (phaseT < 0.7f) break;
                    string dead = ""; for (int i = 0; i < goesOn.Count; i++) if (!goesOn[i].isPlaying || Mathf.Abs(Mathf.Repeat(goesOn[i].time - wasAt[i], goesOn[i].clip.length) - 1f) > 0.8f) dead += goesOn[i].name + " " + wasAt[i].ToString("0.0") + " -> " + (goesOn[i].isPlaying ? goesOn[i].time.ToString("0.0") : "off") + "; ";
                    PlayCheck("R4 sound: ... and after the pause everything goes on where it was", goesOn.Count == 4 && dead == "", dead == "" ? "4 sources" : dead);
                    var melody = RailSounds.I.PlayAt("hall", Vector3.zero); for (int i = 0; i < 12; i++) RailSounds.I.PlayAt("clack", Vector3.zero);
                    PlayCheck("R4A-2: twelve rail joints do not cut the departure melody", melody != null && melody.isPlaying && melody.clip == RailSounds.I.clips[0], melody != null ? melody.isPlaying + " " + melody.clip.name : "none");
                    phase = 8; FinishPlay(); break;
            }
        }

        static readonly List<AudioSource> goesOn = new List<AudioSource>(); static readonly List<float> wasAt = new List<float>(); static AudioSource due;

        /// <summary>The project's mixer, bed, room hum and menu drone, a loop as the station has them, and a sound that is due in 3.5 seconds.</summary>
        static void SoundRig()
        {
            Func<string, AudioClip> clip = n => AssetDatabase.LoadAssetAtPath<AudioClip>(AssetDatabase.GUIDToAssetPath(AssetDatabase.FindAssets(n + " t:AudioClip", new[] { "Assets/FtfAudio/Audio" })[0]));
            var go = new GameObject("Sound"); go.SetActive(false); var hum = new GameObject("Hum").transform; hum.SetParent(go.transform, false);
            go.AddComponent<FtfAudioRoot>().mixer = AssetDatabase.LoadAssetAtPath<UnityEngine.Audio.AudioMixer>("Assets/FtfAudio/Mixer/FtfAudioMixer.mixer");
            var play = go.AddComponent<FtfAudioPlayer>(); var drone = go.AddComponent<FtfUiAudio>(); drone.menuDrone = clip("FtfMenu_Drone");
            var bed = go.AddComponent<FtfAmbienceController>(); bed.profile = AssetDatabase.LoadAssetAtPath<FtfAmbienceProfile>("Assets/FtfAudio/Presets/FtfAmbience_Evening.asset"); bed.humAnchor = hum;
            var station = go.AddComponent<RailSounds>(); station.ids = new[] { "hall", "clack" }; station.clips = new[] { bed.profile.bed, AudioClip.Create("clack", 14400, 1, 48000, false) };
            go.SetActive(true); CallHook(bed, "Start"); CallHook(drone, "EnterMenu"); bed.enabled = false;
            goesOn.Clear(); wasAt.Clear(); goesOn.Add(bed.BedSource); goesOn.Add(hum.GetComponent<AudioSource>()); goesOn.Add(station.Loop("hall", go.transform));
            foreach (var s in go.GetComponentsInChildren<AudioSource>()) if (s.name == "MenuDrone") goesOn.Add(s);
            var nobody = new GameObject("Nobody").AddComponent<AudioSource>(); nobody.clip = bed.profile.bed; nobody.loop = true; nobody.volume = 0f; nobody.Play();
            var cue = ScriptableObject.CreateInstance<FtfAudioCue>(); cue.clips = new[] { bed.profile.bed }; cue.pitchRange = Vector2.one;
            play.PlayCueScheduled(cue, AudioSettings.dspTime + 3.5); due = null;
            foreach (var s in play.GetComponentsInChildren<AudioSource>()) if (s.name.StartsWith("Pooled_", StringComparison.Ordinal) && s.isPlaying) due = s;
        }

        static void OnStep(FtfStepEvent e) { steps++; }

        // ================================================================== a load into another scene (13-2, G-C1)

        const double LoadSeconds = 600;
        static string LoadSettingsPath { get { return Path.GetFullPath(SaveDir + "/settings.json"); } }
        static double menuSince; static Vector3 loadAt;

        /// <summary>Play mode with the real town scenes: the main menu's Continue with a save made in the evening town at 19:30 ends in the night
        /// town, at its place, with its clock and pockets. Needs the two scenes built and in the build settings.</summary>
        public static void RunLoadBatch()
        {
            try
            {
                foreach (var k in new[] { "evening", "night" })
                    if (!File.Exists(GameScenes.PathOf(k)) || GameSceneChecks.IsPointer(GameScenes.PathOf(k))) { Debug.LogError("FTF-CHECK gameplay play load: FAIL no scene file " + GameScenes.PathOf(k)); EditorApplication.Exit(1); return; }
                ScratchDir();
                File.WriteAllText(LoadSettingsPath, JsonUtility.ToJson(new GameSettings { firstLaunchDone = true, pauseOnFocusLoss = false }, true));      // a batch window never has the focus
                EditorSceneManager.OpenScene(GameScenes.PathOf("evening"), OpenSceneMode.Single);
                SessionState.SetBool(PlayKey, true); SessionState.SetBool(PlayKey + ".load", true);
                SessionState.SetInt(PlayKey + ".fails", 0);
                SessionState.SetFloat(PlayKey + ".start", (float)EditorApplication.timeSinceStartup);
                EditorApplication.update -= LoadDriver; EditorApplication.update += LoadDriver;
                EditorApplication.EnterPlaymode();
            }
            catch (Exception e) { Debug.LogError("FTF-CHECK gameplay play load exception: FAIL " + e); EditorApplication.Exit(1); }
        }

        static void LoadDriver()
        {
            try { LoadSteps(); }
            catch (Exception e) { PlayCheck("FR 13-2: load across scenes", false, e); FinishPlay(); }
        }

        static void LoadSteps()
        {
            var root = GameRoot.I; double now = EditorApplication.timeSinceStartup;
            if (now - SessionState.GetFloat(PlayKey + ".start", 0f) > LoadSeconds)
            { PlayCheck("FR 13-2: load across scenes", false, "step " + phase + " not done after " + LoadSeconds + " s, " + SceneManager.GetActiveScene().path + ", " + (root != null ? root.Mode.ToString() : "no game root")); FinishPlay(); return; }
            if (!EditorApplication.isPlaying || root == null) return;
            var p = root.Player as GamePlayer; var menu = MenuController.Current; var s = SaveSystem.Instance;
            if (p == null || menu == null || s == null) return;
            if (phase == 0)                                                                 // the main menu over the evening town, faded in
            {
                if (root.Mode != GameMode.Menu) return;
                if (menuSince == 0) menuSince = now;
                if (now - menuSince < 5) return;
                Iwatsuki.IwSpawnPoint at = null;
                foreach (var x in UnityEngine.Object.FindObjectsByType<Iwatsuki.IwSpawnPoint>(FindObjectsInactive.Include, FindObjectsSortMode.None)) if (x.id == "plaza") at = x;
                PlayCheck("FR 13-2: the evening town is up, with a place to save at", root.sceneKey == "evening" && at != null, root.sceneKey);
                if (at == null) { FinishPlay(); return; }
                Vector3 home = p.transform.position; loadAt = at.Feet;
                GameState.NewGame("evening", 19 * 60 + 30); GameState.AddItem("apron");
                p.Teleport(loadAt, 90f, 0f); bool wrote = s.WriteManual(1, "Dusk", false);
                p.Teleport(home, 0f, 0f); GameState.NewGame("evening", SaveData.StartClock);
                PlayCheck("FR 13-2: a save at 19:30 in the evening town", wrote && (loadAt - home).magnitude > 10f, (loadAt - home).magnitude.ToString("0") + " m from the start");
                CallHook(menu, "ContinueNewest");
                phase = 1; return;
            }
            if (root.Mode != GameMode.Playing) return;                                      // the card, the load and the fade are over
            if (phase >= 100) { CafeSteps(root, p, s, now); return; }
            var tod = UnityEngine.Object.FindFirstObjectByType<Iwatsuki.IwTimeOfDay>(); Vector3 off = p.transform.position - loadAt; off.y = 0f;
            PlayCheck("FR 13-2: Continue opens the night town for it", root.sceneKey == "night" && SceneManager.GetActiveScene().path == GameScenes.PathOf("night") && tod != null && tod.night, root.sceneKey + ", " + SceneManager.GetActiveScene().path);
            float clock = GameState.Data.clockMinutes;
            // ClearSpot may step aside by 2.1 m when something stands there at night
            PlayCheck("FR 13-2: ... at the saved place and view, with its clock and pockets", off.magnitude < 2.2f && Mathf.Abs(Mathf.DeltaAngle(p.Yaw, 90f)) < 1f && clock >= 19 * 60 + 30 && clock < 19 * 60 + 33 && GameState.HasItem("apron"),
                off.magnitude.ToString("0.0") + " m off, yaw " + p.Yaw.ToString("0") + ", " + GameState.ClockText() + ", apron " + GameState.HasItem("apron"));
            phase = 100;                                                                    // the café of this night town (FR CN)
        }

        // ---- FR H
        /// <summary>15-12: the picker's slot line to the letter, and a second of walking in edit mode.</summary>
        static void TestStrictRows(Rig r)
        {
            var state = GameState.Data; var p = r.player; Vector3 at = p.transform.position; float yaw = p.transform.eulerAngles.y;   // the next tests go on from here
            GameState.NewGame("evening", 18 * 60 + 40);
            r.save.WriteManual(2, "Header test", false);
            r.save.picker.Open("Test bench", r.save);
            string line = r.save.picker.details[1].text;
            Check("picker: the slot line is date, clock, place and time played", line == "Fri 15 Aug, 18:40  ·  Header test  ·  0 min played", line);
            r.save.picker.Choose(SaveSystem.ManualSlots); r.save.picker.FlushGate();
            SaveSystem.Delete(SaveKind.Manual, 2);
            GameState.Adopt(state);

            p.Teleport(new Vector3(-6f, 0.02f, -6f), 0f, 0f);
            p.useScriptedMove = true; p.scriptedMove = new Vector2(0f, 1f);
            Vector3 from = p.transform.position;
            Steps(p.Tick, 1f);
            p.useScriptedMove = false;
            float moved = (p.transform.position - from).magnitude;
            Check("player: one second of walking is 1.2 to 1.8 m", moved > 1.2f && moved < 1.8f, moved.ToString("0.00") + " m");
            p.Teleport(at, yaw, 0f);
        }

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
                // the layout's half; the Player object of each town scene is measured by IwWorldValidate.CheckStart
                const float clear = Iwatsuki.EditorTools.IwWorldValidate.StartClear; string at;
                float best = Iwatsuki.EditorTools.IwWorldValidate.DrivingLineDistance(graph, start.pos, out at);
                Check("FR 07-1: spawn 'start' lies at least " + clear + " m from every driving line", best >= clear, best.ToString("0.00") + " m from " + at);
                var origin = layout.spawns.Find(x => x.id == "origin");                 // the old place: the measure must refuse it
                float old = origin != null ? Iwatsuki.EditorTools.IwWorldValidate.DrivingLineDistance(graph, origin.pos, out at) : float.MaxValue;
                Check("FR 07-1: a Player on spawn 'origin' would be refused", old < clear, old.ToString("0.00") + " m");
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

        // ---- FR X
        /// <summary>A save names the build it was made with, and every scene load of the game writes its FTF-LOAD time (12-10, 14-12).</summary>
        static void TestBuildSeams(Rig r)
        {
            string id = r.save.Capture(SaveKind.Manual, 1, "Build").buildId;
            Check("FR X: a save holds the build label", id == BuildInfo.Label, id);
            int loads = 0; string bare = "";
            foreach (var f in new[] { "Menu/MenuController", "Save/GameSession", "Rail/RailTravel" })
            {
                var lines = File.ReadAllLines("Assets/Game/Runtime/" + f + ".cs");
                for (int i = 0; i < lines.Length; i++)
                {
                    if (!lines[i].Contains(".LoadSceneAsync(") || lines[i].TrimStart().StartsWith("//")) continue;
                    loads++;
                    if (!lines[i].Contains("SceneLoadLog.Begin()") && (i == 0 || !lines[i - 1].Contains("SceneLoadLog.Begin()"))) bare += f + ":" + (i + 1) + " ";
                }
            }
            Check("FR X: SceneLoadLog.Begin() right before every scene load", loads >= 2 && bare == "", loads + " loads " + bare);
        }

        // ---- FR CN
        /// <summary>The café of the night town is open until 22:00 (CafeHours): which hours, when it may change, what a save keeps. A small café at x 60.</summary>
        static void TestCafeHours(Rig r)
        {
            // the clock: open from the first minute of the night town, closed from 22:00, on every day
            string wrong = "";
            foreach (var t in new[] { "19:20 1", "19:30 1", "21:59 1", "22:00 0", "23:30 0", "0:30 0", "4:49 0" })
            {
                var hm = t.Split(' ')[0].Split(':'); float m = int.Parse(hm[0]) * 60 + int.Parse(hm[1]); bool open = t.EndsWith("1", StringComparison.Ordinal);
                if (CafeHours.OpenAt(m) != open || CafeHours.OpenAt(m + 1440f) != open || GameScenes.TimeForClock(m) != "night") wrong += t + " ";
            }
            Check("FR CN: open 19:20 to 21:59, closed 22:00 to 4:49", wrong == "" && CafeHours.ClosesAt == 22 * 60, wrong);

            var set = new GameObject("Cafe").transform; set.position = new Vector3(60f, 0f, 60f); set.rotation = Quaternion.Euler(0f, 145f, 0f);
            var made = new List<UnityEngine.Object> { set.gameObject };
            var zone = new GameObject("IndoorZone").AddComponent<Iwatsuki.IwIndoorZone>(); zone.transform.SetParent(set, false); zone.size = new Vector3(12f, 3.6f, 14f);
            var body = Box("House", set, new Vector3(0f, 3f, 0f), new Vector3(12f, 6f, 14f)); body.layer = 0;
            Func<string, Vector3, GameObject> thing = (n, at) => { var g = new GameObject(n); g.transform.SetParent(set, false); g.transform.localPosition = at; return g; };
            var door = Stateful<DoorHinged>(thing("staff", new Vector3(3f, 0f, 0f)), "cafe_staff");
            var front = Stateful<AutoDoor>(thing("front", new Vector3(0f, 0f, 7f)), "cafe_front"); front.locked = true;
            var till = Stateful<Drawer>(thing("till", new Vector3(1f, 1f, 0f)), "cafe_till"); till.openOffset = Vector3.forward * 0.3f;
            var fix = Box("fixture", set, new Vector3(2f, 2.9f, 0f), Vector3.one * 0.2f); var lamp = thing("lamp", new Vector3(2f, 2.8f, 0f)).AddComponent<Light>(); lamp.intensity = 0.8f;
            var dark = new Material(Shader.Find("Standard")); var lit = new Material(Shader.Find("Standard")); lit.SetColor("_EmissionColor", new Color(0.5f, 0.4f, 0.3f)); made.Add(dark); made.Add(lit);
            fix.GetComponent<Renderer>().sharedMaterial = dark;
            var sw = Stateful<LightSwitch>(thing("switch", new Vector3(-3f, 1f, 0f)), "cafe_switch"); sw.lights = new[] { lamp }; sw.emissiveRenderers = new[] { fix.GetComponent<Renderer>() }; sw.on = false;
            var shutter = thing("shutter", new Vector3(0f, 0f, 7.1f)); var chair = thing("chair", new Vector3(1f, 0f, 3f)); chair.SetActive(false);
            // R4L-1: the corridor's sensor lamp: its light and its body (off in the closed café until somebody stands there)
            var opal = Box("opal", set, new Vector3(-2f, 2.9f, 3f), Vector3.one * 0.2f).GetComponent<Renderer>(); opal.sharedMaterials = new[] { lit, dark }; var night = thing("sensor lamp", new Vector3(-2f, 2.8f, 3f)).AddComponent<Light>();
            var eye = thing("SensorZone", new Vector3(-2f, 1f, 3f)); eye.AddComponent<BoxCollider>().isTrigger = true; var ml = eye.AddComponent<MotionLight>(); ml.target = night; ml.body = opal; ml.bodySlot = 1; ml.bodyLit = lit; ml.bodyDark = dark;
            var h = Stateful<CafeHours>(thing("Hours", Vector3.zero), CafeHours.Id);
            Func<Component, string, string, CafeHours.Thing> both = (c, closed, open) => new CafeHours.Thing { id = c.GetComponent<GamePersistentId>(), closed = closed, open = open };
            h.zone = zone; h.closedOnly = new[] { shutter }; h.openOnly = new[] { chair }; h.switches = new[] { sw };
            h.slots = new[] { new CafeHours.Slot { renderer = fix.GetComponent<Renderer>(), index = 0, closed = dark, open = lit }, new CafeHours.Slot { renderer = opal, index = 1, closed = dark, open = lit } };
            h.lamps = new[] { new CafeHours.Lamp { light = lamp, closed = 0.8f, open = 0.5f, closedOn = true, openOn = true }, new CafeHours.Lamp { light = night, closed = 0.7f, open = 0.5f, closedOn = false, openOn = true } };
            h.sensors = new[] { ml };
            h.things = new[] { both(door, "", ""), both(front, "l=1", "l=0"), both(till, "o=1", "o=0"), both(sw, "on=0", "on=1") };
            // FR-350: the lamps mirrored in stone and brass: one with a switch, one of the open café, one that is left on after closing
            var img = thing("LampImages", Vector3.zero).AddComponent<Iwatsuki.IwRoomLamps>(); h.lampImages = img; img.open = false; img.openLook = 0.65f;
            img.lamps = new[] { new Iwatsuki.IwRoomLamps.Lamp { name = "switched", follow = lamp, open = true, closed = true, color = Color.white }, new Iwatsuki.IwRoomLamps.Lamp { name = "shop", open = true, color = Color.white }, new Iwatsuki.IwRoomLamps.Lamp { name = "left on", closed = true, color = Color.white } };
            var before = typeof(Iwatsuki.IwRoomLamps).GetMethod("Look", BindingFlags.Instance | BindingFlags.NonPublic);
            Func<int> mirrored = () => { before.Invoke(img, new object[] { null }); return img.Shown == (int)Shader.GetGlobalFloat("_IwLampCount") ? img.Shown : -1; };      // as before every picture
            var s = r.save; string key0 = r.game.sceneKey; var glow = new MaterialPropertyBlock();
            Func<string> look = () => (h.IsOpen ? "open" : "closed") + " shutter " + shutter.activeSelf + " chair " + chair.activeSelf + " front " + front.CaptureState() + " till " + till.CaptureState() + " switch " + sw.CaptureState() + " staff " + door.CaptureState().Substring(0, 3) + " lamp " + lamp.enabled + " " + lamp.intensity.ToString("0.0");
            const string Closed = "closed shutter True chair False front l=1 till o=1 switch on=0 staff o=0 lamp False 0.8", Open = "open shutter False chair True front l=0 till o=0 switch on=1 staff o=0 lamp True 0.5";
            Action<float> clock = m => GameState.Data.clockMinutes = m;
            Func<Vector3, Vector3, int, bool> stand = (at, lookAt, ticks) =>                 // still open after so many looks?
            {
                Vector3 to = lookAt - at; r.player.Teleport(at, Mathf.Atan2(to.x, to.z) * Mathf.Rad2Deg, 0f); r.cam.transform.rotation = Quaternion.LookRotation(new Vector3(to.x, 0f, to.z)); Physics.SyncTransforms();
                for (int i = 0; i < ticks; i++) h.Tick();
                return h.IsOpen;
            };
            try
            {
                r.game.sceneKey = "night"; r.game.switcher.SwitchImmediate(r.cam); r.game.SetMode(GameMode.Playing); s.NewGame(); GameState.NewGame("night", 19 * 60 + 30); h.Bind(s);
                Vector3 room = set.TransformPoint(new Vector3(1f, 0.1f, 1f)), street = set.TransformPoint(new Vector3(0f, 0f, 17f)), far = set.TransformPoint(new Vector3(0f, 0f, 60f)), away = set.TransformPoint(new Vector3(0f, 0f, 100f));
                h.Show(CafeHours.OpenAt(GameState.Data.clockMinutes), true); s.NoteStartStates();
                fix.GetComponent<Renderer>().GetPropertyBlock(glow);
                Check("FR CN: the open café: no shutters, chairs down, doors unlocked, till shut, lights on", look() == Open && fix.GetComponent<Renderer>().sharedMaterial == lit && glow.GetColor("_EmissionColor").r > 0.4f, look() + ", glow " + glow.GetColor("_EmissionColor"));
                int litNow = mirrored(); sw.RestoreState("on=0"); int offNow = mirrored(); sw.RestoreState("on=1");
                Check("FR-350: open café: the mirrored lamps follow the wall switch", litNow == 2 && offNow == 1 && mirrored() == 2, "on " + litNow + ", off " + offNow);

                door.RestoreState("o=1;l=0;s=1"); clock(21 * 60 + 50); r.player.Teleport(room, 0f, 0f);
                var at2150 = s.Capture(SaveKind.Manual, 1, "Café");
                clock(21 * 60 + 59.5f); Check("FR CN: 21:59, still open", stand(away, away + (away - set.position), 10), look());
                clock(22 * 60);
                Check("FR CN: 22:00 with the player inside, nothing changes round him", stand(room, street, 40) && door.IsOpen && !front.locked, look());
                clock(22 * 60 + 5); var inside = s.Capture(SaveKind.Manual, 2, "Café"); clock(22 * 60);
                Check("FR CN: ... nor for one across the street, also when he looks away", stand(street, set.position, 20) && stand(street, street + (street - set.position), 20), look());
                Check("FR CN: ... nor from far away while he looks at it", stand(far, set.position, 20), look());
                Check("FR CN: ... and not in the first moment he looks away", stand(far, away, 3), look());
                r.game.SetMode(GameMode.Paused); bool paused = stand(far, away, 20); r.game.SetMode(GameMode.Playing);
                Check("FR CN: ... nor behind the pause menu", paused, look());
                Check("FR CN: far away and nobody looks: closed, dark and locked, doors as the closed café has them", !stand(far, away, 6) && look() == Closed && fix.GetComponent<Renderer>().sharedMaterial == dark, look());
                litNow = mirrored(); sw.RestoreState("on=1"); offNow = mirrored(); var tint = Shader.GetGlobalVectorArray("_IwLampColor"); sw.RestoreState("on=0");
                Check("R5C-2: a lamp turned on in the closed café is mirrored as weakly as in the open one, what burns on its own as it is set", Mathf.Abs(tint[0].x - 0.65f) < 0.001f && Mathf.Abs(tint[1].x - 1f) < 0.001f, tint[0].x.ToString("0.00") + " / " + tint[1].x.ToString("0.00"));
                Check("FR-350: after closing time only the lamps that are left on are mirrored, and the switch brings its own back", litNow == 1 && offNow == 2 && mirrored() == 1, "dark " + litNow + ", switch on " + offNow);
                Func<string> bulb = () => (night.enabled ? "light" : "no light") + (opal.sharedMaterials[1] == lit ? " lit" : " dark") + (opal.sharedMaterials[0] == lit ? "" : " WRONG SLOT");
                string b0 = bulb(); ml.Tick(true, 1.0f); string b1 = bulb(); ml.Tick(true, 0.3f); string b2 = bulb(); ml.Tick(false, 19f); string b3 = bulb(); ml.Tick(false, 1.5f); string b4 = bulb();
                Check("R4L-1: the sensor lamp of the closed café: its body goes on and off with its light", b0 == "no light dark" && b1 == b0 && b2 == "light lit" && b3 == b2 && b4 == b0, b0 + ", 1.0 s " + b1 + ", 1.3 s " + b2 + ", 19 s gone " + b3 + ", 20.5 s " + b4);
                ml.Tick(true, 2f); h.Show(true, false); string b5 = bulb(); ml.Tick(false, 100f); b5 += "/" + bulb(); h.Show(false, false);
                Check("R4L-1: ... open café: always lit; closed again: dark", b5 == "light lit/light lit" && bulb() == b0, b5 + ", then " + bulb());
                door.RestoreState("o=1;l=0;s=-1"); var shut = s.Capture(SaveKind.Manual, 3, "Street"); door.RestoreState("o=0;l=0;s=1");

                s.ApplyInPlace(at2150);
                Check("FR CN: a save of 21:50 is the open café again, its staff door open as saved", h.IsOpen && look() == Open.Replace("staff o=0", "staff o=1") && zone.Contains(r.player.transform.position), look());
                h.Tick(); s.ApplyInPlace(inside);
                Check("FR CN: a save of 22:05 by a player inside keeps it open", h.IsOpen && !front.locked && stand(room, street, 20), look() + " at " + GameState.ClockText());
                Check("FR CN: ... until he has gone", !stand(far, away, 6), look());
                s.ApplyInPlace(shut);
                Check("FR CN: a save made after closing is closed, with its own doors", look() == Closed.Replace("staff o=0", "staff o=1"), look());
                door.RestoreState("o=0;l=0;s=1");
                var old = s.Capture(SaveKind.Manual, 1, "Old"); old.clockMinutes = 20 * 60; old.objects.RemoveAll(o => o.id.Contains(CafeHours.Id) || o.id.StartsWith(CafeHours.OpenScope, StringComparison.Ordinal));
                s.ApplyInPlace(old);
                Check("FR CN: a save of 20:00 from before this (locked and dark then) opens the café", look() == Open, look());

                clock(22 * 60 + 1); r.game.Blackout = true;                                 // a trip has begun: the picture goes to black
                var fade = r.game.switcher.fade; var wait = typeof(CafeHours).GetField("wait", BindingFlags.Instance | BindingFlags.NonPublic); float dark1 = -1f;
                stand(street, set.position, 0);
                foreach (float a in new[] { 0f, 0.3f, 0.7f, 0.98f, 1f })
                {
                    fade.Alpha = a; wait.SetValue(h, 0f); CallHook(h, "Update"); CallHook(h, "Update");
                    if (!h.IsOpen && dark1 < 0f) dark1 = a;
                }
                Check("CL-1: it stays as it is in plain view while a trip fades, and closes once the picture is fully black", dark1 == 1f, "closed at alpha " + dark1);
                fade.Alpha = 0f; h.Show(true, true); fade.Alpha = 1f; wait.SetValue(h, 1000f); CallHook(h, "Update"); fade.Alpha = 0f; r.game.Blackout = false;
                Check("CL-1: ... in the first black frame, however short it is", !h.IsOpen, look());
                SetStatic(typeof(CafeHours), "I", h);
                string say = CafeHours.Run("cafe", "open")[0]; bool forced = h.IsOpen; h.Tick(); forced &= h.IsOpen; string auto = CafeHours.Run("cafe", "auto")[0]; SetStatic(typeof(CafeHours), "I", null);
                Check("FR CN: dev console: cafe open / auto", forced && !h.IsOpen && say.Contains("open (forced)") && CafeHours.Run("cafe", "") != null && CafeHours.Run("tp", "cafe") == null, say + " / " + auto);
                var data = JsonUtility.ToJson(GameState.Data);
                Check("FR CN: both cafés keep their states apart in a save", data.Contains("night_open:cafe_front") && data.Contains("night:cafe_front"), "keys");

                // a save from before the café had hours (FR-609)
                Func<string, string> lifted = scene => SaveSystem.Migrate(new SaveData { saveVersion = SaveData.CurrentVersion, scene = scene, clockMinutes = 22 * 60 + 30 }).GetObject("night:cafe_hours");
                Check("R7-4: an old save of the evening town stays in the open café after 22:00, one of the night town or a station does not", lifted("evening") == "open" && lifted("day") == "open" && string.IsNullOrEmpty(lifted("night")) && string.IsNullOrEmpty(lifted("st_iwatsuki_evening")), lifted("evening") + " / " + lifted("night"));

                // what hides the café: a wall, not the invisible box at the edge of the town
                h.Show(true, true); clock(22 * 60 + 5);
                var edge = thing("edge of the town", new Vector3(0f, 3f, 50f)); edge.AddComponent<BoxCollider>().size = new Vector3(120f, 60f, 0.5f);
                Check("CL-2: nothing changes in view behind an invisible box", stand(far, set.position, 20), look());
                UnityEngine.Object.DestroyImmediate(edge); var wall = Box("wall", set, new Vector3(0f, 3f, 50f), new Vector3(120f, 60f, 0.5f));
                Check("CL-2: ... and it closes behind a wall", !stand(far, set.position, 20), look());
                UnityEngine.Object.DestroyImmediate(wall); Physics.SyncTransforms();

                // a save of 22:05 from the evening or the day town loads into the night town
                foreach (var town in new[] { "evening", "day" })
                {
                    r.game.sceneKey = town; r.player.Teleport(room, 0f, 0f); var sat = s.Capture(SaveKind.Manual, 1, "Café"); r.player.Teleport(street, 0f, 0f); var stood = s.Capture(SaveKind.Manual, 2, "Street"); r.game.sceneKey = "night";
                    s.ApplyInPlace(sat); bool light = h.IsOpen && !front.locked && zone.Contains(r.player.transform.position) && stand(room, street, 20); s.ApplyInPlace(stood);
                    Check("CL-3: saved in the open café of the " + town + " town at 22:05: loads into the open one; in the street into the closed one", light && !h.IsOpen, light + ", " + look());
                }

                // in the front door, 0.4 m outside the walls: that is inside for the clock, so for a save too
                h.Show(true, true); Vector3 step = set.TransformPoint(new Vector3(0f, 0.1f, 7.4f));
                bool held = stand(step, street, 20) && !zone.Contains(step); var onStep = s.Capture(SaveKind.Manual, 1, "Café"); s.ApplyInPlace(shut); bool closed = !h.IsOpen; s.ApplyInPlace(onStep);
                Check("CL-4: a save made in its door at 22:05 loads into the open café", held && closed && h.IsOpen, held + "/" + closed + ", " + look());
            }
            finally
            {
                h.Bind(null); r.game.sceneKey = key0; r.game.Blackout = false; r.game.switcher.fade.Alpha = 0f; r.game.SetMode(GameMode.Playing);
                foreach (var o in made) UnityEngine.Object.DestroyImmediate(o);
                r.player.Teleport(Vector3.zero, 0f, 0f); s.NewGame();
            }

            // content: what cafe.json says of the open café is the evening's room, and what lies there after closing stays out of it
            var doc = Iwatsuki.EditorTools.IwJson.O(Iwatsuki.EditorTools.IwJson.Parse(File.ReadAllText(GameAssembler.CafeContentPath))); string bad = ""; int same = 0;
            foreach (var list in new[] { "props", "interactables", "lights" })
                foreach (var o in Iwatsuki.EditorTools.IwJson.A(doc, list))
                {
                    var d = Iwatsuki.EditorTools.IwJson.O(o); var sc = (Iwatsuki.EditorTools.IwJson.A(d, "scenes") ?? new List<object>()).ConvertAll(x => x as string);
                    if (sc.Count > 0 && sc.Contains("evening") != sc.Contains(CafeHours.OpenScope)) bad += Iwatsuki.EditorTools.IwJson.S(d, "id") + " "; else same++;
                }
            Check("FR CN: cafe.json: the open café of the night has exactly the evening's things", bad == "" && same > 100, same + " entries, wrong: " + bad);
        }

        // ---- C5D-6
        /// <summary>The wall clocks of the café (cafe.json "clocks"): what a guest reads off the hands is the game's time, whatever the café's state; the hands move
        /// when the minute changes and only then. It was 3:58 on every clock, painted.</summary>
        static void TestCafeClocks()
        {
            var doc = Iwatsuki.EditorTools.IwJson.O(Iwatsuki.EditorTools.IwJson.Parse(File.ReadAllText(GameAssembler.CafeContentPath)));
            var list = Iwatsuki.EditorTools.IwJson.A(doc, "clocks") ?? new List<object>(); var holder = new GameObject("Clocks");
            try
            {
                var clock = GameAssembler.CafeClockHands(holder.transform, list, null); string wrong = ""; int same = 0;
                Func<string> read = () => { var m = GameAssembler.CafeClocksRead(clock); foreach (var x in m) if (x != m[0]) return "the clocks disagree"; return m.Length == 0 ? "no clocks" : m[0] < 0 ? "hands disagree" : (m[0] / 60).ToString("00") + ":" + (m[0] % 60).ToString("00"); };
                foreach (var t in new[] { "10:00 10:00", "17:58 05:58", "18:40 06:40", "19:20 07:20", "21:59 09:59", "22:00 10:00", "22:30 10:30", "23:59 11:59", "24:00 00:00", "25:07 01:07", "36:45 00:45" })
                {
                    var p = t.Split(' '); var hm = p[0].Split(':'); GameState.Data.clockMinutes = int.Parse(hm[0]) * 60 + int.Parse(hm[1]) + 0.4f; CallHook(clock, "Update");
                    if (read() == p[1]) same++; else wrong += p[0] + " reads " + read() + "; ";
                }
                Check("C5D-6: the café's " + clock.hour.Length + " wall clocks show the game's time, evening, night, after midnight and by day", clock.hour.Length == 4 && wrong == "", same + " times right" + (wrong != "" ? ", wrong: " + wrong : ""));
                GameState.Data.clockMinutes = 18 * 60 + 40.1f; CallHook(clock, "Update"); var at = clock.minute[0].localRotation; clock.minute[0].localRotation = Quaternion.identity;
                GameState.Data.clockMinutes = 18 * 60 + 40.95f; CallHook(clock, "Update"); bool still = clock.minute[0].localRotation == Quaternion.identity;
                GameState.Data.clockMinutes = 18 * 60 + 41.0f; CallHook(clock, "Update");
                Check("C5D-6: ... and the hands are turned once a minute", still && read() == "06:41" && Mathf.Abs(Quaternion.Angle(at, clock.minute[0].localRotation) - 6f) < 0.1f, still + ", " + read());
                float before = -1f; foreach (var h in clock.hour) before = Mathf.Max(before, Vector3.Dot(h.GetChild(0).position - h.position, h.parent.forward));
                Check("C5D-6: ... they stand before the face, not in it", clock.hour.Length > 0 && before < -0.004f, before.ToString("0.0000"));
            }
            finally { UnityEngine.Object.DestroyImmediate(holder); GameState.NewGame("evening", 18 * 60 + 40); }
        }

        // ---- review round 3
        /// <summary>Real key presses in the close-up view and in the small lists: an action with several keys, a direction that is held already, Alt.</summary>
        static void TestKeys(Rig r)
        {
            var iv = r.it.inspect; var use = GameInput.Asset != null ? GameInput.Interact : null; string why = "";
            int e = -1; for (int i = 0; use != null && i < use.bindings.Count; i++) if (use.bindings[i].path == "<Keyboard>/e") e = i;
            using (var hands = new TestInput())
            {
                Func<Action, bool> keeps = press =>                                        // the receipt in the hand, then these keys: is it in the pockets?
                {
                    GameState.NewGame("evening", 18 * 60 + 40); r.receipt.RestoreState("here"); r.game.SetMode(GameMode.Playing); Face(r, 9.6f);
                    GameRoot.UiConsumedFrame = GameRoot.ResumedFrame = MenuController.PauseConsumedFrame = -1;      // edit mode: every test is the same frame
                    r.it.Use(r.receipt); Steps(iv.Tick, 0.3f); bool open = iv.IsOpen;
                    press();
                    bool kept = GameState.HasItem("receipt") && !iv.IsOpen; why = open + "/" + kept + " " + (use != null ? use.bindings[e].effectivePath : "");
                    if (iv.IsOpen) iv.ForceClose(); iv.FlushGate(); hands.Keys(); hands.Mouse();
                    return open && kept;
                };
                Check("R3F-1: E keeps the item", keeps(() => { hands.Keys(Key.E); iv.Tick(0.02f); }), why);
                Check("R3F-1: the left button alone turns it", !keeps(() => { hands.Mouse(MouseButton.Left); iv.Tick(0.02f); hands.Frame(); iv.Tick(0.02f); }), why);
                Check("R3F-1: E keeps it while the left button turns it", keeps(() => { hands.Mouse(MouseButton.Left); iv.Tick(0.02f); hands.Keys(Key.E); iv.Tick(0.02f); }), why);
                use.ApplyBindingOverride(e, "<Mouse>/backButton");
                try
                {
                    Check("R3F-1: Interact on a side button of the mouse keeps it", keeps(() => { hands.Mouse(MouseButton.Back); iv.Tick(0.02f); }), why);
                    Check("R3F-1: ... also while the left button turns it", keeps(() => { hands.Mouse(MouseButton.Left); iv.Tick(0.02f); hands.Mouse(MouseButton.Left, MouseButton.Back); iv.Tick(0.02f); }), why);
                    var pick = new GameUiList(new RectTransform[4], new Graphic[4]); pick.Reset(2); hands.Mouse(MouseButton.Back);
                    Check("R3F-1: ... and chooses the row of a list", pick.Tick() == 2, pick.selected);
                }
                finally { use.RemoveBindingOverride(e); hands.Mouse(); }

                var list = new GameUiList(new RectTransform[4], new Graphic[4]);
                hands.Keys(Key.S); list.Reset(0); list.Tick(); hands.Frame(); list.Tick(); int held = list.selected;
                hands.Keys(); list.Tick(); hands.Keys(Key.S); list.Tick();
                Check("R3F-4: a list that opens while S is held stays on its first row, the next press moves", held == 0 && list.selected == 1, held + " then " + list.selected);
                hands.Keys(); hands.Keys(Key.LeftAlt); hands.Keys(Key.LeftAlt, Key.Enter); int alt = list.Tick(); hands.Keys(); hands.Keys(Key.Enter); int enter = list.Tick(); hands.Keys();
                Check("R3F-8: Alt+Enter chooses nothing, Enter does", alt == -1 && enter == 1, alt + " / " + enter);

                var phone = new GameObject("phone").AddComponent<PhoneController>(); var read = typeof(PhoneController).GetMethod("HandleInput", BindingFlags.Instance | BindingFlags.NonPublic); bool always = GameSettings.Current.phoneTabAlwaysUse;
                try
                {
                    GameSettings.Current.phoneTabAlwaysUse = false; r.game.SetMode(GameMode.Playing); GameRoot.ResumedFrame = -1; r.game.SetPhone(PhoneState.Down); bool may = r.game.PhoneAllowed;
                    hands.Keys(Key.LeftAlt); hands.Keys(Key.LeftAlt, Key.Tab); read.Invoke(phone, new object[] { r.game }); var away = r.game.PhoneMode;
                    hands.Keys(); hands.Keys(Key.Tab); read.Invoke(phone, new object[] { r.game });
                    Check("R3F-8: Alt+Tab leaves the phone in the pocket, Tab raises it", may && away == PhoneState.Down && r.game.PhoneMode == PhoneState.InHand, may + ", " + away + " / " + r.game.PhoneMode);
                }
                finally { GameSettings.Current.phoneTabAlwaysUse = always; r.game.SetPhone(PhoneState.Down); UnityEngine.Object.DestroyImmediate(phone.gameObject); hands.Keys(); }
            }
            r.receipt.RestoreState("here"); GameState.NewGame("evening", 18 * 60 + 40); Face(r, 0f);
        }

        // ---- the café in the real night town, after the load test (19:30, at the plaza)
        static double cafeSince; static CafeHours cafe; static SaveData cafeInside, cafeShut;
        static bool CafeWait(double now, double seconds) { return now - cafeSince >= seconds; }
        static void CafeNext(int to, double now) { phase = to; cafeSince = now; }

        /// <summary>What the scene shows, not what the component says: shutters, chairs, lamps, front door, the pages and light probes in use.</summary>
        static string CafeView()
        {
            int shutters = 0, up = 0, down = 0; string doors = ""; float lamps = 0f;
            foreach (var g in UnityEngine.Object.FindObjectsByType<Transform>(FindObjectsInactive.Exclude, FindObjectsSortMode.None))
            {
                if (g.name.StartsWith("shutter_", StringComparison.Ordinal)) shutters++;
                if (g.name.StartsWith("chair_", StringComparison.Ordinal)) { if (g.name.EndsWith("_night", StringComparison.Ordinal)) up++; else down++; }
            }
            foreach (var d in UnityEngine.Object.FindObjectsByType<AutoDoor>(FindObjectsSortMode.None)) if (d.name.StartsWith("cafe_", StringComparison.Ordinal)) doors += d.locked ? "locked " : "free ";
            foreach (var w in cafe.switches) foreach (var l in w.lights) if (l.enabled) lamps += l.intensity;
            var maps = LightmapSettings.lightmaps; bool own = cafe.openLight != null && maps.Length == cafe.openLight.pages.Length, differs = false;
            for (int i = 0; own && i < maps.Length; i++) { own = maps[i].lightmapColor == cafe.openLight.pages[i].color; }
            bool probes = cafe.openLight != null && LightmapSettings.lightProbes == cafe.openLight.probes, picture = cafe.openLight != null && cafe.probes.Length > 0 && cafe.probes[0].bakedTexture == cafe.openLight.reflections[0];
            differs = own != probes || own != picture;
            return (shutters > 0 ? "shutters " : "no shutters ") + up + " chairs up " + down + " down, doors " + doors + "lamps " + (lamps > 0f ? "on" : "off") + ", light " + (differs ? "MIXED " + own + probes + picture : own ? "open" : "closed");
        }
        /// <summary>The café's own clocks in the real scene against the game's clock (C5D-6).</summary>
        static bool CafeClocksRight(out string read)
        {
            var c = cafe.transform.parent.GetComponentInChildren<StationClock>(); int now = Mathf.FloorToInt(GameState.Data.clockMinutes) % 720, right = 0; read = "no clocks";
            if (c == null) return false;
            var m = GameAssembler.CafeClocksRead(c); foreach (int x in m) if ((now - x + 720) % 720 <= 1) right++;      // a minute may have begun since the last frame
            read = right + " of " + m.Length + " at " + GameState.ClockText(); return m.Length == 4 && right == 4;
        }
        const string CafeOpenView = "no shutters 0 chairs up 15 down, doors free free lamps on, light open", CafeClosedView = "shutters 15 chairs up 0 down, doors locked locked lamps off, light closed";

        static void CafeSteps(GameRoot root, GamePlayer p, SaveSystem s, double now)
        {
            if (cafe == null)
            {
                cafe = CafeHours.I;
                if (cafe == null) { PlayCheck("FR CN: the night town has the café's hours", false, "no CafeHours in the scene"); FinishPlay(); return; }
            }
            var z = cafe.zone.transform; Vector3 room = z.TransformPoint(new Vector3(-3.5f, 0.1f, 2f)), street = z.TransformPoint(new Vector3(-2f, 0.2f, 13f));
            switch (phase)
            {
                case 100:
                    PlayCheck("FR CN: 19:30 in the night town: the café is open and lit", cafe.IsOpen && CafeView() == CafeOpenView, CafeView());
                    GameState.Data.clockMinutes = 21 * 60 + 59.2f; CafeNext(101, now); return;
                case 101:
                    if (!CafeWait(now, 5)) return;
                    PlayCheck("FR CN: 21:59, far away: still open", cafe.IsOpen, GameState.ClockText());
                    p.Teleport(room, z.eulerAngles.y + 180f, 0f); GameState.Data.clockMinutes = 22 * 60 + 1; CafeNext(102, now); return;
                case 102:
                    if (!CafeWait(now, 6)) return;
                    PlayCheck("FR CN: 22:01 with the player at the counter: open and lit round him", cafe.IsOpen && CafeView() == CafeOpenView && cafe.Inside(p.transform.position), GameState.ClockText() + ", " + CafeView());
                    string read; PlayCheck("C5D-6: its wall clocks show 22:01 too", CafeClocksRight(out read), read);
                    cafeInside = s.Capture(SaveKind.Manual, 1, "Café"); p.Teleport(street, z.eulerAngles.y + 180f, 0f); CafeNext(103, now); return;
                case 103:
                    if (!CafeWait(now, 6)) return;
                    PlayCheck("FR CN: 22:01 across the street: still open", cafe.IsOpen, (p.transform.position - z.position).magnitude.ToString("0") + " m");
                    p.Teleport(loadAt, 90f, 0f); CafeNext(104, now); return;
                case 104:
                    if (cafe.IsOpen && !CafeWait(now, 20)) return;
                    PlayCheck("FR CN: 22:01 far away: closed, dark and locked", !cafe.IsOpen && CafeView() == CafeClosedView, "after " + (now - cafeSince).ToString("0.0") + " s, " + (p.transform.position - z.position).magnitude.ToString("0") + " m, " + CafeView());
                    cafeShut = s.Capture(SaveKind.Manual, 2, "Street"); s.ApplyInPlace(cafeInside);
                    PlayCheck("FR CN: the save made inside at 22:01 loads into the open café", cafe.IsOpen && CafeView() == CafeOpenView && cafe.Inside(p.transform.position), GameState.ClockText() + ", " + CafeView());
                    CafeNext(105, now); return;
                case 105:
                    if (!CafeWait(now, 3)) return;
                    PlayCheck("FR CN: ... and stays open", cafe.IsOpen && cafe.Inside(p.transform.position), p.transform.position);
                    s.ApplyInPlace(cafeShut); GameState.Data.clockMinutes = 23 * 60 + 47; var hands = cafe.transform.parent.GetComponentInChildren<StationClock>(); if (hands != null) CallHook(hands, "Update");
                    bool goOn = CafeClocksRight(out read); PlayCheck("C5D-6: the clocks go on in the closed café", !cafe.IsOpen && goOn, read);
                    PlayCheck("FR CN: the save made after closing loads into the closed café", !cafe.IsOpen && CafeView() == CafeClosedView, CafeView());
                    GameState.Data.clockMinutes = 23 * 60 + 30; var late = s.Capture(SaveKind.Manual, 3, "Late"); late.clockMinutes = 20 * 60;
                    s.ApplyInPlace(late); PlayCheck("FR CN: a save of 20:00 opens it again", cafe.IsOpen && CafeView() == CafeOpenView, CafeView());
                    FinishPlay(); return;
            }
        }
    }
}
