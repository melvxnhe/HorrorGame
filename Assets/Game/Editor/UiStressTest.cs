// UiStressTest.cs  -  automated UI stress test of the game's code-built UI (Phase C, human request "buttons overlap": break the UI and fix it
// in a loop). Builds the real UI with the real builders (MenuBuilder, PhoneUiBuilder through GameAssembler.StepPhone, GameplayBuild) in a
// temporary scene (default) or opens the assembled evening scene (-uiSource scene), puts every page / state on screen through the real
// controllers (MenuController, PhoneController and its apps, GameHud, PocketsView, InspectView, SavePicker, the loading card and the
// notification banner), renders each one at every test resolution and checks it. Nothing is saved: the scene is never written, saves go to
// a scratch folder (SaveSystem.DirectoryOverride), GameSettings are changed in memory only and restored.
//   Tools/game/ui_stress.sh <round> [extra Unity args]   (runs this, then Tools/game/ui_contact_sheet.py for the contact sheets)
//   Tools/unity/run_method.sh Game.EditorTools.UiStressTest.RunBatch -uiRound r1 [-uiRes 1920x1080,800x600] [-uiPages main,opt_] [-uiSource scene]
// Rendering: overlay canvases are switched to Screen Space - Camera on one orthographic capture camera with a RenderTexture of the target
// size; every CanvasScaler is replaced by the scale factor it would compute for that pixel size (same formula, so the layout is identical
// to the overlay at that size). Flat dark background, no world.
// Checks per page and resolution (FTF-UI lines, summary "FTF-UI total: N issues"):
//   overlap    two visible interactive elements (Selectable, focusable MenuRow, list rows) or text elements (rendered glyph bounds) intersect
//              by more than 2 px; parent / child pairs (a label in its own button) are skipped, so is a pair whose overlap is hidden under an
//              opaque panel drawn above the lower one (a modal box over the page below); explicit allow-list below.
//   overflow   TMP text whose rendered bounds leave its RectTransform; truncated (ellipsis / masking) text on real content; font below
//              14 px at 1080p equivalent.
//   offscreen  a visible element (after clipping by RectMask2D and stencil Mask) partly outside the screen.
//   hittarget  a button smaller than 24 x 24 px at 1080p equivalent.
//   focus      the page's first selected element is missing or not visible; an open menu page has two highlighted rows (02-3).
//   vanished   a text that is set and visible but has no characters: TextMesh Pro drops the whole line when the box is lower than one line
//              of the font and the overflow is an ellipsis (03-15). "FTF-UI vanished: N different texts" lists them once at the end.
// Pages marked "stress" carry made-up long strings; there single-line labels may end in an ellipsis (truncation is the designed way to
// degrade), but nothing may overflow or overlap. The phone in hand is 60 % high with no cursor (DECISIONS TL-9): no hit-target minimum, text at least MinFontPx1080InHand.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Reflection;
using System.Text;
using TMPro;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

namespace Game.EditorTools
{
    public static class UiStressTest
    {
        // ================================================================================================================ config
        public sealed class Res { public string name; public int w, h; public Res(int w, int h) { this.w = w; this.h = h; name = w + "x" + h; } }
        public static readonly Res[] AllRes =
        {
            new Res(1920, 1080), new Res(1280, 720), new Res(1366, 768), new Res(2560, 1440), new Res(3440, 1440),
            new Res(1280, 1024), new Res(1024, 768), new Res(3840, 2160), new Res(800, 600),
        };
        public const string OutRoot = "Captures/ui_stress";
        public const float OverlapTolPx = 2f, OffscreenTolPx = 1f, MinFontPx1080 = 14f, MinHitPx1080 = 24f, MinFontPx1080InHand = 11f;

        /// <summary>Allowed on purpose (page regex, element A regex, element B regex, kind, reason). Paths are "Canvas/.../Object".</summary>
        static readonly string[,] Allow =
        {
            // { "page", "pathA", "pathB", "kind", "reason" }
            { ".*", "PadFocus", ".*", "overlap", "gamepad focus frame drawn around the selected button on purpose" },
            { "banner", "PhoneNotification/Banner/(Label|Time)$", "", "smallfont", "FtfLook banner header at its §8.2 size (9 units, a small-caps app line); FtfLook is not ours to change (rule 8 / brief)" },
            { "banner", "PhoneNotification/Banner/Shadow$", "", "offscreen", "the banner's soft shadow is 40 units wider than the banner by design (§8.2) and fades out past the screen corner" },
            { "banner", "PhoneNotification/Banner/Body$", "", "truncated", "a notification previews one line; the whole message is in the messenger (C-50)" },
            { "phone_.*", "Messenger/List/.*/Row\\d+/Preview$", "", "truncated", "a thread row previews the last message on one line, ending in an ellipsis like any messenger; the whole text is in the thread (TL-9)" },
            { "rail_.*", "RailSubtitle/(English|Japanese)$", "", "overflow", "a subtitle grows upwards from its last line, out of a rect that is one line high; the line above has to make room (that is the overlap check)" },
        };

        // ================================================================================================================ strings
        const string JpLong = "明日の朝までに店のシャッターを閉めて、鍵を事務所の一番上の棚に戻しておいてください。よろしくお願いします。";
        const string JpPlace = "岩槻駅東口の商店街の奥にある古い喫茶店の二階の休憩室";
        const string LongKey = "Right Shoulder";
        static string X3(string s) { return s + " " + s + " " + s; }

        // ================================================================================================================ state
        sealed class Env
        {
            public Scene scene; public GameObject root; public GameRoot game; public MenuController menus; public PhoneController phone;
            public GameHud hud; public InspectView inspect; public PocketsView pockets; public SavePicker picker; public SaveSystem saves;
            public FtfTitleCard card; public FtfNotificationBanner banner;
            public TransitMenu transit;
            public RailSubtitle rail; public bool railStyled, ownKeys;
            public Camera cam; public Transform eye; public RenderTexture rt;
            public readonly List<Canvas> canvases = new List<Canvas>();
            public string saveDir;
            public string settings0;
            public TextAsset realMessages;
        }

        sealed class Page
        {
            public string id;
            public Action<Env> setup;
            public Func<Env, Transform> focus;
            public bool stress;           // made-up long strings: ellipsis allowed
            public bool miniature;        // phone in hand (TL-9): no hit minimum, smaller font minimum
        }

        sealed class El
        {
            public string path; public Transform t; public RectTransform rt;
            public Rect rect, clip;       // screen px (y up), unclipped / clipped
            public bool isText, isInteractive, isImage, opaque;
            public long order; public TMP_Text text; public Graphic g; public float alpha;
        }

        sealed class Issue { public string res, page, kind, a, b, detail; public Rect r; }

        static readonly List<Issue> issues = new List<Issue>();
        static readonly Dictionary<string, int> perRes = new Dictionary<string, int>();
        static readonly Dictionary<TMP_Text, KeyValuePair<string, TMP_FontAsset>> textBackup = new Dictionary<TMP_Text, KeyValuePair<string, TMP_FontAsset>>();
        static string round = "r0", outDir;
        static int notes;
        static readonly List<El> dropped = new List<El>();                              // texts of the current page without characters
        static readonly Dictionary<int, string> vanished = new Dictionary<int, string>();   // instance id -> path, over the whole run

        // ================================================================================================================ entry
        public static void RunBatch()
        {
            int code = 1;
            try { code = Run() ? 0 : 1; }
            catch (Exception e) { Debug.LogError("FTF-UI exception: " + e); code = 1; }
            EditorApplication.Exit(code);
        }

        [MenuItem("Tools/Game/UI Stress Test")] static void Menu() { Run(); }

        static string Arg(string name, string fallback)
        {
            var a = Environment.GetCommandLineArgs();
            for (int i = 0; i < a.Length - 1; i++) if (a[i] == name) return a[i + 1];
            return fallback;
        }

        public static bool Run()
        {
            issues.Clear(); perRes.Clear(); textBackup.Clear(); vanished.Clear(); notes = 0;
            round = Arg("-uiRound", "r0");
            string resArg = Arg("-uiRes", ""), pageArg = Arg("-uiPages", ""), source = Arg("-uiSource", "temp");
            bool png = Arg("-uiPng", "1") != "0";
            outDir = Path.Combine(OutRoot, round);
            if (Directory.Exists(outDir)) Directory.Delete(outDir, true);
            Directory.CreateDirectory(outDir);

            var resList = new List<Res>();
            foreach (var r in AllRes) if (resArg.Length == 0 || ("," + resArg + ",").Contains("," + r.name + ",")) resList.Add(r);
            var env = source == "scene" ? OpenScene() : BuildTemp();
            if (env == null) return false;
            var pages = Pages();
            if (pageArg.Length > 0)
            {
                var keep = new List<Page>(); var pre = pageArg.Split(',');
                foreach (var p in pages) foreach (var x in pre) if (p.id.StartsWith(x, StringComparison.Ordinal)) { keep.Add(p); break; }
                pages = keep;
            }
            Debug.Log("FTF-UI round " + round + ": source " + source + ", " + resList.Count + " resolutions, " + pages.Count + " pages");
            var manifest = new StringBuilder();
            try
            {
                foreach (var r in resList)
                {
                    perRes[r.name] = 0;
                    Directory.CreateDirectory(Path.Combine(outDir, r.name));
                    SetResolution(env, r);
                    foreach (var p in pages)
                    {
                        try { RunPage(env, r, p, png); }
                        catch (Exception e) { Add(r, p, "error", p.id, "", e.GetType().Name + ": " + e.Message.Replace('\n', ' '), new Rect()); Debug.LogException(e); }
                        manifest.Append(r.name).Append('\t').Append(p.id).Append('\t').Append(p.stress ? "stress" : "real").Append('\n');
                    }
                    Debug.Log("FTF-UI res " + r.name + ": " + perRes[r.name] + " issues");
                }
            }
            finally { Teardown(env); }
            File.WriteAllText(Path.Combine(outDir, "pages.tsv"), manifest.ToString());
            WriteIssuesJson();
            WriteReport(resList, pages, source);
            foreach (var kv in perRes) Debug.Log("FTF-UI summary " + kv.Key + ": " + kv.Value + " issues");
            Debug.Log("FTF-UI notes (allowed truncation on stress pages): " + notes);
            Debug.Log("FTF-UI vanished: " + vanished.Count + " different texts" + (vanished.Count > 0 ? ": " + string.Join(", ", vanished.Values) : ""));
            Debug.Log("FTF-UI total: " + issues.Count + " issues");
            return issues.Count == 0;
        }

        // ================================================================================================================ reflection
        const BindingFlags Any = BindingFlags.Instance | BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic;
        static object Call(object o, string m, params object[] a)
        {
            var t = o as Type ?? o.GetType();
            var mi = FindMethod(t, m, a.Length);
            if (mi == null) throw new MissingMethodException(t.Name + "." + m);
            return mi.Invoke(o is Type ? null : o, a);
        }
        static MethodInfo FindMethod(Type t, string m, int n)
        {
            for (; t != null; t = t.BaseType)
                foreach (var mi in t.GetMethods(Any | BindingFlags.DeclaredOnly)) if (mi.Name == m && mi.GetParameters().Length == n) return mi;
            return null;
        }
        static void Set(object o, string f, object v)
        {
            for (var t = o.GetType(); t != null; t = t.BaseType)
            {
                var fi = t.GetField(f, Any | BindingFlags.DeclaredOnly); if (fi != null) { fi.SetValue(o, v); return; }
                var pi = t.GetProperty(f, Any | BindingFlags.DeclaredOnly); if (pi != null && pi.GetSetMethod(true) != null) { pi.GetSetMethod(true).Invoke(o, new[] { v }); return; }
            }
            throw new MissingFieldException(o.GetType().Name + "." + f);
        }
        static T Get<T>(object o, string f)
        {
            for (var t = o.GetType(); t != null; t = t.BaseType)
            {
                var fi = t.GetField(f, Any | BindingFlags.DeclaredOnly); if (fi != null) return (T)fi.GetValue(o);
            }
            throw new MissingFieldException(o.GetType().Name + "." + f);
        }
        static void Awake(Component c) { if (c != null) { var mi = FindMethod(c.GetType(), "Awake", 0); if (mi != null) mi.Invoke(c, null); } }

        // ================================================================================================================ environment
        static Env BuildTemp()
        {
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var e = new Env { scene = SceneManager.GetActiveScene() };
            e.root = new GameObject(GameAssembler.RootName);
            e.game = e.root.AddComponent<GameRoot>();
            e.game.sceneKey = "evening"; e.game.hostsMainMenu = true;
            e.root.AddComponent<GameClock>();
            var ctx = new GameAssembler.Ctx { scene = e.scene, sceneKey = "evening", root = e.root, game = e.game };
            Call(typeof(GameAssembler), "StepPhone", ctx);
            var ui = GameplayBuild.GameplayRoot(e.root.transform);
            e.hud = GameplayBuild.BuildHud(ui);
            e.inspect = GameplayBuild.BuildInspect(ui);
            e.pockets = GameplayBuild.BuildPockets(ui, null);
            e.saves = GameplayBuild.AddSave(ui, null, e.game);
            var tgo = new GameObject("Transit"); tgo.transform.SetParent(e.root.transform, false);
            e.transit = GameAssembler.BuildTransitMenu(tgo.transform);                       // the taxi's destination list (GameAssembler.StepTransit)
            var assets = (MenuBuildAssets)Call(typeof(GameAssembler), "MenuAssets", ctx, null);
            e.menus = MenuBuilder.Build(e.root.transform, assets);
            e.game.Menus = e.menus;
            Debug.Log("FTF-UI built the UI in a temporary scene (MenuBuilder, StepPhone, GameplayBuild): " + e.menus.pages.Count + " menu pages, phone " + (e.phone != null));
            return Finish(e);
        }

        static Env OpenScene()
        {
            var s = EditorSceneManager.OpenScene(GameAssembler.ScenePaths[0], OpenSceneMode.Single);
            var e = new Env { scene = s };
            foreach (var go in s.GetRootGameObjects()) if (go.name == GameAssembler.RootName) e.root = go;
            if (e.root == null) { Debug.LogError("FTF-UI no GameRuntime in " + s.path); return null; }
            e.game = e.root.GetComponent<GameRoot>();
            e.menus = e.root.GetComponentInChildren<MenuController>(true);
            e.hud = e.root.GetComponentInChildren<GameHud>(true);
            e.inspect = e.root.GetComponentInChildren<InspectView>(true);
            e.pockets = e.root.GetComponentInChildren<PocketsView>(true);
            e.saves = e.root.GetComponentInChildren<SaveSystem>(true);
            e.transit = e.root.GetComponentInChildren<TransitMenu>(true);
            Debug.Log("FTF-UI opened the assembled scene " + s.path + " (not saved)");
            return Finish(e);
        }

        static Env Finish(Env e)
        {
            e.phone = e.root.GetComponentInChildren<PhoneController>(true);
            e.picker = e.saves != null ? e.saves.picker : e.root.GetComponentInChildren<SavePicker>(true);
            e.card = e.menus != null ? e.menus.loadingCard : null;
            e.banner = e.phone != null ? e.phone.banner : null;
            e.realMessages = e.phone != null ? e.phone.messagesJson : null;
            ItemDatabase.Load(StressItemsJson());
            e.saveDir = Path.GetFullPath("Temp/ui_stress_saves");
            if (Directory.Exists(e.saveDir)) Directory.Delete(e.saveDir, true);
            Directory.CreateDirectory(e.saveDir);
            SaveSystem.DirectoryOverride = e.saveDir;
            SaveSystem.InvalidateInfoCache();
            e.settings0 = JsonUtility.ToJson(GameSettings.Current);
            GameSettings.PathOverride = Path.Combine(e.saveDir, "settings.json");      // whatever a page saves never reaches the real file
            GameState.Adopt(new SaveData());

            // Japanese fallback (GameFonts boots it at run time; edit mode needs it by hand)
            var jp = GameFonts.Japanese; GameFonts.PatchLoaded();
            if (jp == null) Debug.LogWarning("FTF-UI no Japanese fallback font: Japanese strings will show boxes");

            // capture camera far from everything (the inspect copy and its dim quad stay out of view)
            var cgo = new GameObject("UiStressCamera");
            cgo.transform.position = new Vector3(0f, -5000f, 0f);
            e.cam = cgo.AddComponent<Camera>();
            e.cam.orthographic = true; e.cam.orthographicSize = 5f; e.cam.nearClipPlane = 0.01f; e.cam.farClipPlane = 50f;
            e.cam.clearFlags = CameraClearFlags.SolidColor; e.cam.backgroundColor = new Color(0.16f, 0.17f, 0.19f, 1f);
            e.cam.cullingMask = ~0; e.cam.enabled = false;
            // stand-in player camera for the map (MapApp.PlayerPose falls back to Camera.main): on the P7 junction, looking north-east
            var eye = new GameObject("UiStressEye"); eye.tag = "MainCamera";
            eye.transform.SetPositionAndRotation(new Vector3(229f, 1.6f, -43f), Quaternion.Euler(0f, 40f, 0f));
            var ec = eye.AddComponent<Camera>(); ec.enabled = true; ec.targetDisplay = 7; ec.cullingMask = 0;
            e.eye = eye.transform;

            // lifecycle the edit mode does not run
            Awake(e.game);
            Awake(e.phone);
            Awake(e.hud); Awake(e.inspect); Awake(e.pockets); Awake(e.picker);
            if (e.card != null) Awake(e.card);
            if (e.banner != null) Awake(e.banner);
            if (e.transit != null) Awake(e.transit);
            Awake(e.menus);
            MenuSettingsTable.MicNames.Clear(); MenuSettingsTable.MicDevices.Clear();
            MenuSettingsTable.MicNames.Add("System default"); MenuSettingsTable.MicDevices.Add("");
            MenuSettingsTable.MicNames.Add("Microphone (Realtek(R) High Definition Audio)"); MenuSettingsTable.MicDevices.Add("Microphone (Realtek(R) High Definition Audio)");
            MenuSettingsTable.ResolutionNames.Clear(); MenuSettingsTable.Resolutions.Clear();
            MenuSettingsTable.ResolutionNames.Add("Native"); MenuSettingsTable.Resolutions.Add(Vector2Int.zero);
            foreach (var r in AllRes) { MenuSettingsTable.ResolutionNames.Add(r.w + " x " + r.h); MenuSettingsTable.Resolutions.Add(new Vector2Int(r.w, r.h)); }

            // the two lines of a station announcement: built into the rail scenes only, here with the same builder
            if (e.root.GetComponentInChildren<RailSubtitle>(true) == null) RailWiring.Subtitle(e.root.transform, jp);
            e.rail = e.root.GetComponentInChildren<RailSubtitle>(true);
            Awake(e.rail); Awake(e.rail.english);

            // every canvas of the game UI: Screen Space - Camera on the capture camera, scaler computed by hand
            foreach (var c in e.root.GetComponentsInChildren<Canvas>(true))
            {
                if (!c.transform.parent || c.transform.parent.GetComponentInParent<Canvas>(true) == null)
                {
                    c.renderMode = RenderMode.ScreenSpaceCamera; c.worldCamera = e.cam; c.planeDistance = 1f;
                    e.canvases.Add(c);
                }
            }
            foreach (var b in e.root.GetComponentsInChildren<FtfMenuCanvasBinder>(true)) b.enabled = false;
            e.canvases.Sort((a, b) => a.sortingOrder.CompareTo(b.sortingOrder));
            var sb = new StringBuilder();
            foreach (var c in e.canvases) sb.Append(c.name).Append('(').Append(c.sortingOrder).Append(") ");
            Debug.Log("FTF-UI canvases: " + sb);
            return e;
        }

        static void Teardown(Env e)
        {
            if (e == null) return;
            JsonUtility.FromJsonOverwrite(e.settings0, GameSettings.Current);
            GameSettings.PathOverride = null;
            SaveSystem.DirectoryOverride = null; SaveSystem.InvalidateInfoCache();
            Time.timeScale = 1f; AudioListener.pause = false;
            if (e.rt != null) { e.cam.targetTexture = null; e.rt.Release(); UnityEngine.Object.DestroyImmediate(e.rt); }
            // the Japanese fallback lives in memory only (GameFonts): take it out of the FtfLook font assets again
            var om = typeof(GameFonts).GetMethod("OnPlayMode", Any);
            if (om != null) om.Invoke(null, new object[] { PlayModeStateChange.ExitingPlayMode });
        }

        // ================================================================================================================ resolution
        static float ScaleFor(CanvasScaler s, int w, int h)
        {
            if (s == null) return 1f;
            switch (s.uiScaleMode)
            {
                case CanvasScaler.ScaleMode.ConstantPixelSize: return s.scaleFactor;
                case CanvasScaler.ScaleMode.ScaleWithScreenSize:
                    var r = s.referenceResolution;
                    switch (s.screenMatchMode)
                    {
                        case CanvasScaler.ScreenMatchMode.Expand: return Mathf.Min(w / r.x, h / r.y);
                        case CanvasScaler.ScreenMatchMode.Shrink: return Mathf.Max(w / r.x, h / r.y);
                        default:
                            float lw = Mathf.Log(w / r.x, 2f), lh = Mathf.Log(h / r.y, 2f);
                            return Mathf.Pow(2f, Mathf.Lerp(lw, lh, s.matchWidthOrHeight));
                    }
                default: return 1f;
            }
        }

        static void SetResolution(Env e, Res r)
        {
            if (e.rt != null) { e.cam.targetTexture = null; e.rt.Release(); UnityEngine.Object.DestroyImmediate(e.rt); }
            e.rt = new RenderTexture(r.w, r.h, 24, RenderTextureFormat.ARGB32);
            e.rt.Create();
            e.cam.targetTexture = e.rt;
            e.cam.aspect = r.w / (float)r.h;
            foreach (var c in e.canvases)
            {
                var s = c.GetComponent<CanvasScaler>();
                float f = ScaleFor(s, r.w, r.h);
                if (s != null) s.enabled = false;
                c.scaleFactor = f;
            }
            e.cam.Render();
            Canvas.ForceUpdateCanvases();
            var sb = new StringBuilder();
            foreach (var c in e.canvases) { var rr = ((RectTransform)c.transform).rect; sb.Append(c.name).Append(' ').Append(rr.width.ToString("0")).Append('x').Append(rr.height.ToString("0")).Append(" s").Append(c.scaleFactor.ToString("0.###")).Append("; "); }
            Debug.Log("FTF-UI res " + r.name + " canvases: " + sb);
        }

        // ================================================================================================================ page run
        static void RunPage(Env e, Res r, Page p, bool png)
        {
            ResetAll(e);
            Settle(e);
            p.setup(e);                    // once: the canvases are sized by SetResolution, so layouts that read rect sizes see the final canvas
            Settle(e);
            e.cam.Render();
            if (png) SavePng(e, r, p);
            Check(e, r, p);
        }

        static void Settle(Env e)
        {
            // the game re-binds some camera canvases to the active rig (brightness calibration): keep every canvas on the capture camera
            foreach (var c in e.canvases) if (c != null && c.renderMode == RenderMode.ScreenSpaceCamera && c.worldCamera != e.cam) { c.worldCamera = e.cam; c.planeDistance = 1f; }
            Canvas.ForceUpdateCanvases();
            foreach (var c in e.canvases) if (c.gameObject.activeInHierarchy) LayoutRebuilder.ForceRebuildLayoutImmediate((RectTransform)c.transform);
            foreach (var t in e.root.GetComponentsInChildren<TMP_Text>(false)) t.ForceMeshUpdate(true, true);
            if (e.rail != null) Call(e.rail, "LateUpdate");
            foreach (var b in e.root.GetComponentsInChildren<MenuSubtitleBox>(false)) Call(b, "LateUpdate");
            if (e.hud != null) Call(e.hud, "Update");
            // the phone pose reads the canvas rect, which a freshly enabled canvas only has after the update above (the game redoes it every frame)
            if (e.phone != null && e.phone.canvas != null && e.phone.canvas.enabled) Call(e.phone, "ApplyPose", Get<float>(e.phone, "up"), Get<float>(e.phone, "use"));
            Canvas.ForceUpdateCanvases();
            foreach (var t in e.root.GetComponentsInChildren<TMP_Text>(false)) t.ForceMeshUpdate(true, false);
        }

        static void SavePng(Env e, Res r, Page p)
        {
            var prev = RenderTexture.active; RenderTexture.active = e.rt;
            var tex = new Texture2D(r.w, r.h, TextureFormat.RGB24, false);
            tex.ReadPixels(new Rect(0, 0, r.w, r.h), 0, 0); tex.Apply();
            RenderTexture.active = prev;
            File.WriteAllBytes(Path.Combine(outDir, r.name, p.id + ".png"), tex.EncodeToPNG());
            UnityEngine.Object.DestroyImmediate(tex);
        }

        static readonly Dictionary<MenuRow, Func<string>> valueTextBackup = new Dictionary<MenuRow, Func<string>>();

        static void SetValueText(MenuRow it, Func<string> f)
        {
            if (!valueTextBackup.ContainsKey(it)) valueTextBackup[it] = it.valueText;
            it.valueText = f;
        }

        static void SetText(TMP_Text t, string s)
        {
            if (t == null) return;
            if (!textBackup.ContainsKey(t)) textBackup[t] = new KeyValuePair<string, TMP_FontAsset>(t.text, t.font);
            GameplayFonts.Set(t, s, t.font);
        }

        static void ResetAll(Env e)
        {
            JsonUtility.FromJsonOverwrite(e.settings0, GameSettings.Current);
            foreach (var kv in textBackup) if (kv.Key != null) { if (kv.Value.Value != null && kv.Key.font != kv.Value.Value) { kv.Key.font = kv.Value.Value; kv.Key.fontSharedMaterial = kv.Value.Value.material; } kv.Key.text = kv.Value.Key; }
            textBackup.Clear();
            foreach (var kv in valueTextBackup) if (kv.Key != null) kv.Key.valueText = kv.Value;    // stress value columns (x3, long key names)
            valueTextBackup.Clear();
            Time.timeScale = 1f; AudioListener.pause = false;
            Pad(false);
            if (e.ownKeys) { e.ownKeys = false; GameplayTests.OwnKeys(); }
            if (e.rail != null) e.rail.english.Hide();
            if (e.railStyled) { e.railStyled = false; Call(e.menus.applier, "ApplySubtitles", GameSettings.Current, true); }
            ClearSaves(e);
            ItemDatabase.Load(StressItemsJson());
            // phone first (GameState.Adopt rebinds it)
            if (e.phone != null)
            {
                e.game.SetPhone(PhoneState.Down);
                if (e.phone.messagesJson != e.realMessages) { e.phone.messagesJson = e.realMessages; ReloadMessages(e); }
                var msg = e.phone.FindApp("messages") as MessengerApp; if (msg != null) msg.CloseThread();
                var map = e.phone.FindApp("map") as MapApp; if (map != null && map.picker != null) map.picker.gameObject.SetActive(false);
                var feed = e.phone.FindApp("feed") as FeedApp; if (feed != null && feed.commentSheet != null) feed.commentSheet.gameObject.SetActive(false);
                foreach (var a in e.phone.apps) if (a != null) a.Hide();
                Set(e.phone, "up", 0f); Set(e.phone, "use", 0f);
                if (e.phone.canvas != null) e.phone.canvas.enabled = false;
            }
            GameState.Adopt(new SaveData());
            if (e.banner != null) e.banner.Hide();
            if (e.card != null) e.card.Hide();
            if (e.hud != null)
            {
                e.hud.SetTarget(false, null); e.hud.Hint = null;
                if (e.hud.toastGroup != null) e.hud.toastGroup.alpha = 0f;
                if (e.hud.saveGroup != null) e.hud.saveGroup.alpha = 0f;
                Set(e.hud, "savingNow", false); Set(e.hud, "saveT", 0f); Set(e.hud, "toastT", 0f);
            }
            if (e.pockets != null) { e.pockets.ForceClose(); if (e.pockets.group != null) e.pockets.group.gameObject.SetActive(false); }
            if (e.inspect != null && e.inspect.IsOpen) { Call(e.inspect, "Cleanup"); Set(e.inspect, "phase", Enum.ToObject(typeof(InspectView).GetNestedType("Phase", Any), 0)); }
            if (e.inspect != null && e.inspect.group != null) e.inspect.group.gameObject.SetActive(false);
            if (e.picker != null) { e.picker.ForceClose(); if (e.picker.group != null) e.picker.group.gameObject.SetActive(false); }
            if (e.transit != null) { e.transit.Close(); if (e.transit.group != null) e.transit.group.gameObject.SetActive(false); }
            e.game.SetInspecting(false); e.game.SetPocketsOpen(false); e.game.SetUiModal(false);
            if (e.menus != null)
            {
                Set(e.menus, "firstLaunchActive", false); Set(e.menus, "revertAt", -1f); Set(e.menus, "busy", false);
                Set(e.menus, "confirmYes", null); Set(e.menus, "confirmNo", null);
                e.game.SetMode(GameMode.Menu);
                e.menus.ClearStack();
                Call(e.menus, "BindAll");
            }
            e.game.SetMode(GameMode.Playing);
            if (e.menus != null) e.menus.ClearStack();
            if (e.hud != null) Call(e.hud, "Update");
        }

        static void ReloadMessages(Env e)
        {
            var ph = e.phone;
            var model = new MessengerModel(PhoneContent.Parse<MessagesFile>(ph.messagesJson), GameState.Data.phone);
            Set(ph, "Messages", model);
            Set(ph, "unreadDirty", true);
        }

        // ================================================================================================================ saves
        static void ClearSaves(Env e)
        {
            foreach (var f in Directory.GetFiles(e.saveDir)) File.Delete(f);
            SaveSystem.InvalidateInfoCache();
        }

        static SaveData FakeSave(SaveKind kind, int slot, int ageMinutes, string place, string chapter)
        {
            var d = new SaveData { kind = kind, slot = slot, placeName = place, chapterId = chapter, playSeconds = 2520 + slot * 611, scene = "evening" };
            d.savedUtc = DateTime.UtcNow.AddMinutes(-ageMinutes).ToString("o", CultureInfo.InvariantCulture);
            d.clockMinutes = 21 * 60 + 40 - ageMinutes; d.dayIndex = 0;
            return d;
        }

        static void WriteSaves(Env e, int n, bool longText)
        {
            ClearSaves(e);
            string place = longText ? X3("Café staff room, upper floor") : "Café staff room";
            string jp = longText ? JpPlace : "よたか珈琲店";
            var list = new List<SaveData>
            {
                FakeSave(SaveKind.Auto, 0, 3, place, longText ? X3("Chapter 2: The closing shift") : ""),
                FakeSave(SaveKind.Manual, 1, 12, jp, longText ? "chapter_two_the_night_the_shutter_would_not_close" : ""),
                FakeSave(SaveKind.Auto, 1, 25, "Prefectural Road 2", ""),
                FakeSave(SaveKind.Manual, 2, 61, "Iwatsuki Station, east exit", ""),
                FakeSave(SaveKind.Manual, 3, 300, "", ""),
            };
            for (int i = 0; i < n && i < list.Count; i++)
            {
                string file = SaveSystem.PathOf(list[i].kind, list[i].slot);
                if (i < 4) list[i].thumbnailFile = FakePicture(i, Path.ChangeExtension(file, ".png"));     // the oldest has none
                File.WriteAllText(file, JsonUtility.ToJson(list[i], true));
            }
            SaveSystem.InvalidateInfoCache();
        }

        /// <summary>A 320 x 180 picture for a made-up save: a piece of one of the feed's pictures of the town.</summary>
        static string FakePicture(int i, string path)
        {
            var src = Directory.GetFiles("Assets/Game/Art/Phone/Feed", "*.jpg"); if (src.Length == 0) return "";
            Array.Sort(src, StringComparer.Ordinal);
            var t = new Texture2D(2, 2); var o = new Texture2D(320, 180, TextureFormat.RGB24, false);
            try
            {
                if (!t.LoadImage(File.ReadAllBytes(src[i * 3 % src.Length]))) return "";                       // git-lfs pointer: no picture
                for (int y = 0; y < 180; y++) for (int x = 0; x < 320; x++) o.SetPixel(x, y, t.GetPixelBilinear((x + 0.5f) / 320f, 0.42f + (y + 0.5f) / 320f * t.width / t.height));
                File.WriteAllBytes(path, o.EncodeToPNG()); return Path.GetFileName(path);
            }
            finally { UnityEngine.Object.DestroyImmediate(t); UnityEngine.Object.DestroyImmediate(o); }
        }

        // ================================================================================================================ content
        static string StressItemsJson()
        {
            var src = AssetDatabase.LoadAssetAtPath<TextAsset>(GameplayBuild.ItemsPath);
            var f = JsonUtility.FromJson<ItemsFileProbe>(src != null ? src.text : "{\"items\":[]}");
            var items = new List<ItemProbe>(f.items ?? new ItemProbe[0]);
            items.Add(new ItemProbe { id = "stress_long", name = X3("Laminated closing checklist"), nameJa = "閉店チェックリスト（ラミネート加工）",
                description = X3("A4 sheet in a plastic sleeve, corners worn soft by years of use."), transcript = X3(LongTranscript) });
            items.Add(new ItemProbe { id = "stress_short", name = "Lighter", nameJa = "ライター", description = "Plastic, almost empty.", transcript = "" });
            f.items = items.ToArray();
            return JsonUtility.ToJson(f);
        }
        [Serializable] class ItemsFileProbe { public string note; public ItemProbe[] items; }
        [Serializable] class ItemProbe { public string id, name, nameJa, description, transcript, inspectModel; public bool placeholder; }

        const string LongTranscript = "CLOSING (last one out): 1. Machine off, steam wand purged, drip tray emptied. 2. Grinder hopper sealed. " +
            "3. Register counted twice, envelope in the safe. 4. Back door: chain on, then the code. 5. Lights: kitchen, corridor, staff room, " +
            "front last. 6. Shutter down all the way - it sticks at knee height, lift and push again.";

        static List<string> PocketIds(bool longText, int max)
        {
            var ids = new List<string>();
            var src = AssetDatabase.LoadAssetAtPath<TextAsset>(GameplayBuild.ItemsPath);
            var f = JsonUtility.FromJson<ItemsFileProbe>(src.text);
            foreach (var it in f.items) ids.Add(it.id);
            ids.Add(longText ? "stress_long" : "stress_short");
            while (ids.Count > max) ids.RemoveAt(0);
            return ids;
        }

        static TextAsset StressMessages()
        {
            string longEn = "I checked the back door twice and the chain was on, but when I came back from the staff room it was open again and the " +
                            "corridor light was on even though nobody walked past the sensor. Are you sure nobody else has the code?";
            string json = "{\"threads\":[" +
                "{\"id\":\"s1\",\"contact\":\"" + X3("Sugiura Kazuhiko (店長)") + "\",\"avatarColor\":\"#7A5C3E\",\"avatarLetter\":\"杉\",\"readsReplies\":true,\"readDelay\":1," +
                "\"messages\":[" +
                "{\"id\":\"s1_01\",\"from\":\"them\",\"history\":true,\"text\":\"" + longEn + "\"}," +
                "{\"id\":\"s1_02\",\"from\":\"me\",\"history\":true,\"text\":\"" + JpLong + "\"}," +
                "{\"id\":\"s1_03\",\"from\":\"them\",\"history\":true,\"text\":\"Supercalifragilisticexpialidocious-closing-shift-checklist-version-three-final-final.pdf\"}," +
                "{\"id\":\"s1_04\",\"from\":\"them\",\"history\":true,\"text\":\"" + JpLong + JpLong + "\"}," +
                "{\"id\":\"s1_05\",\"from\":\"them\",\"history\":true,\"text\":\"Can you check the shutter before you go?\",\"choices\":[" +
                "{\"id\":\"a\",\"text\":\"" + X3("Yes, I will check the shutter and the back door again") + "\",\"replyText\":\"OK\"}," +
                "{\"id\":\"b\",\"text\":\"" + JpLong + "\",\"replyText\":\"OK\"}," +
                "{\"id\":\"c\",\"text\":\"No.\",\"replyText\":\"No.\"}]}]}," +
                "{\"id\":\"s2\",\"contact\":\"Haru\",\"avatarColor\":\"#3E6A7A\",\"avatarLetter\":\"H\",\"messages\":[{\"id\":\"s2_01\",\"from\":\"them\",\"history\":true,\"text\":\"" + JpLong + "\"}]}," +
                "{\"id\":\"s3\",\"contact\":\"(no name)\",\"avatarColor\":\"#444444\",\"avatarLetter\":\"?\",\"messages\":[{\"id\":\"s3_01\",\"from\":\"them\",\"history\":true,\"text\":\"" + longEn + "\"}]}," +
                "{\"id\":\"s4\",\"contact\":\"Mori\",\"avatarColor\":\"#6A3E7A\",\"avatarLetter\":\"M\",\"messages\":[{\"id\":\"s4_01\",\"from\":\"them\",\"history\":true,\"text\":\"ok\"}]}," +
                "{\"id\":\"s5\",\"contact\":\"Mum\",\"avatarColor\":\"#7A3E3E\",\"avatarLetter\":\"母\",\"messages\":[{\"id\":\"s5_01\",\"from\":\"them\",\"history\":true,\"text\":\"Eat something warm.\"}]}," +
                "{\"id\":\"s6\",\"contact\":\"Delivery\",\"avatarColor\":\"#3E7A4A\",\"avatarLetter\":\"D\",\"messages\":[{\"id\":\"s6_01\",\"from\":\"them\",\"history\":true,\"text\":\"Your parcel is waiting at the konbini.\"}]}," +
                "{\"id\":\"s7\",\"contact\":\"Unknown number\",\"avatarColor\":\"#222222\",\"avatarLetter\":\"?\",\"messages\":[{\"id\":\"s7_01\",\"from\":\"them\",\"history\":true,\"text\":\"...\"}]}" +
                "]}";
            var ta = new TextAsset(json); ta.name = "stress_messages";
            return ta;
        }

        // ================================================================================================================ helpers for pages
        static MenuPage P(Env e, string id) { return e.menus.Page(id); }
        static void Main(Env e) { e.game.SetMode(GameMode.Menu); Call(e.menus, "ShowMain"); }
        static void Push(Env e, string id) { e.menus.Push(P(e, id)); }
        static Transform MenuFocus(Env e) { var t = e.menus.Top; return t != null && t.Focused != null ? t.Focused.transform : null; }

        static void Paused(Env e)
        {
            e.game.SetMode(GameMode.Playing);
            e.menus.OpenPause();
            Time.timeScale = 1f; AudioListener.pause = false;
        }

        static void FirstLaunch(Env e, string id)
        {
            e.game.SetMode(GameMode.Menu);
            Set(e.menus, "firstLaunchActive", true);
            e.menus.ClearStack();
            Push(e, id);
            Set(e.menus, "noticeOpenedAt", -1000f);
            e.menus.Top.Relayout();
            if (id == "fl_notice") e.menus.Top.FocusId("continue");
            if (id == "fl_mic") e.menus.Top.FocusId("keepoff");
        }

        // ------------------------------------------------------------------ のりば helpers: a fresh rental service per page (the model keeps its own save)
        static GameObject shareGo;
        static ShareSystem shareSys;

        static ShareApp ShareFresh(Env e, bool signedUp)
        {
            if (shareGo != null) UnityEngine.Object.DestroyImmediate(shareGo);
            var ta = AssetDatabase.LoadAssetAtPath<TextAsset>(GameAssembler.ShareJsonPath);
            shareGo = new GameObject("UiStressShare");
            shareSys = shareGo.AddComponent<ShareSystem>();
            shareSys.Init(ShareContent.Load(ta != null ? ta.text : null));
            var app = (ShareApp)e.phone.FindApp(ShareApp.AppId);
            app.Bind(shareSys);
            if (signedUp) { shareSys.Model.SignUp(true); app.Refresh(); if (app.Page != ShareAppPage.Ports) app.Back(); }
            else { app.Refresh(); if (app.SignUpStep != ShareSignUpStep.Age) app.Back(); }
            return app;
        }

        static void ShareRent(ShareApp app)
        {
            var v = app.BestVehicle("port_a") ?? app.BestVehicle("port_b") ?? app.BestVehicle("port_c");
            if (v != null) shareSys.RentFromApp(v.id);
            shareSys.Model.Drive(1840f);
            app.Refresh();
        }

        static void ShareReturn()
        {
            var m = shareSys.Model;
            if (!m.HasRental) return;
            foreach (var d in shareSys.Content.ports)
                if (!d.listOnly)
                    for (int s = 0; s < d.slots; s++)
                        if (m.SlotFree(d.id, s)) { m.Return(d.id, s, (GameState.Data != null ? GameState.Data.playSeconds : 0.0) + 2700.0, "19:25", true); return; }
        }

        static void PhoneUp(Env e, PhoneState st, string app)
        {
            var ph = e.phone;
            if (e.banner != null) e.banner.Hide();         // a message delivered by the setup while the phone was down
            e.game.SetMode(GameMode.Playing);
            e.game.SetPhone(st);
            ph.OpenApp(app);
            if (ph.canvas != null) ph.canvas.enabled = true;
            Set(ph, "up", 1f); Set(ph, "use", st == PhoneState.Use ? 1f : 0f);
            if (ph.CurrentApp != null && !ph.CurrentApp.Visible) ph.CurrentApp.Show();
            Call(ph, "Animate", st, 0f, false);
            if (ph.CurrentApp != null) { ph.CurrentApp.OnPhoneState(st); ph.CurrentApp.Tick(0.02f, st == PhoneState.Use); ph.CurrentApp.Tick(0.02f, st == PhoneState.Use); }
            Call(ph, "RefreshStatus"); Call(ph, "RefreshDock");
        }

        static void DeliverAll(Env e, string thread)
        {
            var m = e.phone.Messages; var t = m.Thread(thread); if (t == null) return;
            foreach (var x in t.messages) { if (m.OpenChoice(thread) != null) break; m.Deliver(thread, x.id); }
        }

        static void UseStressMessages(Env e)
        {
            e.phone.messagesJson = StressMessages();
            GameState.Data.phone.threads.Clear(); GameState.Data.phone.pending.Clear();   // the real history was delivered on Adopt: start fresh
            ReloadMessages(e);
            e.phone.Messages.StartIfFresh();
            foreach (var a in e.phone.apps) if (a != null) a.Rebind();
        }

        static Transform PhoneFocus(Env e)
        {
            var a = e.phone.CurrentApp; var go = a != null ? a.PadDefault() : null;
            return go != null ? go.transform : null;
        }

        static void Hud(Env e, string prompt)
        {
            e.game.SetMode(GameMode.Playing);
            e.hud.SetTarget(true, prompt);
            Call(e.hud, "Update");
        }

        /// <summary>Hints as a player with a gamepad reads them.</summary>
        static void Pad(bool on) { GameInput.SetPadForTests(on); }

        /// <summary>The player's own keys, with the longest names an English keyboard has (R5U-1, R5U-3); ResetAll takes them back.</summary>
        static void LongKeys(Env e)
        {
            e.ownKeys = true;
            GameplayTests.BindKeys("Interact", "<Keyboard>/backspace", "Phone", "<Keyboard>/printScreen", "PhoneFocus", "<Keyboard>/rightShift", "Read", "<Keyboard>/scrollLock", "Back", "<Keyboard>/contextMenu",
                "App1", "<Keyboard>/pageDown", "App2", "<Keyboard>/rightCtrl", "App3", "<Keyboard>/contextMenu", "App4", "<Keyboard>/numpadEnter", "Sprint", "<Keyboard>/numpadEnter",
                "Pedal", "<Keyboard>/pageUp", "Brake", "<Keyboard>/pageDown", "PedalHard", "<Keyboard>/rightShift", "Mode", "<Keyboard>/rightCtrl", "Bell", "<Keyboard>/numpadEnter");
            GameplayTests.BindKeys(GameplayTests.ArrowKeys);
        }

        /// <summary>One of the first hours' key hints in the prompt line (FirstHints writes the text for the device in use).</summary>
        static void FirstHint(Env e, FirstHints.Hint h)
        {
            var go = new GameObject("UiStressHints");
            try { e.hud.Hint = (string)Call(go.AddComponent<FirstHints>(), "Text", h); } finally { UnityEngine.Object.DestroyImmediate(go); }
            Hud(e, null);
        }

        /// <summary>The phone map with a taxi in a phase: the button's line and width, the green pin and the green route are the app's own.
        /// `minutes` = the wait after a call (TaxiPhase.Called).</summary>
        static void MapTaxi(Env e, TaxiPhase phase, float minutes, PhoneState st)
        {
            var m = (MapApp)e.phone.FindApp("map"); var old = TaxiDirector.Current;
            var go = new GameObject("UiStressTaxi");
            try
            {
                var taxi = go.AddComponent<TaxiDirector>();
                taxi.SetPlacesForTests(e.phone.Places); taxi.EnsureInit();
                Set(taxi, "phase", phase); Set(taxi, "callWait", minutes); Set(taxi, "callElapsed", 0f);
                if (phase == TaxiPhase.Approaching || phase == TaxiPhase.AtPickup) { Set(taxi, "ride", new Iwatsuki.IwRide()); Set(taxi, "pickupPoint", new Vector3(262f, 0f, -18f)); }
                if (GameState.Data.phone.destinationId != "cafe") { PhoneUp(e, st, "map"); m.SetDestination("cafe"); }
                PhoneUp(e, st, "map");
                Set(taxi, "ride", null);
            }
            finally { UnityEngine.Object.DestroyImmediate(go); SetStaticCurrent(old); }
        }

        /// <summary>A station announcement at a subtitle size, with the background box (02-14).</summary>
        static void Announce(Env e, SubtitleSize size, string ja, string en)
        {
            e.game.SetMode(GameMode.Playing);
            var s = GameSettings.Current; s.subtitles = true; s.subtitleSize = size; s.subtitleBox = true;
            e.railStyled = true;
            e.menus.applier.RescanSubtitles();
            Call(e.menus.applier, "ApplySubtitles", s, true);
            e.rail.Show(ja, en, 5f);
        }

        /// <summary>The taxi's destination list as TaxiDirector.BuildOptions fills it at its longest: the map pin on the place with the longest
        /// name a pin row can show (or `pin`), the five places, Station, "Get out here" (8 rows). x3: every row three times as long.</summary>
        static void TransitList(Env e, bool x3, string pin)
        {
            if (e.transit == null) return;
            e.game.SetMode(GameMode.Playing);
            var go = new GameObject("UiStressTaxi"); go.hideFlags = HideFlags.HideAndDontSave;
            try
            {
                var dir = go.AddComponent<TaxiDirector>();
                dir.placesJson = AssetDatabase.LoadAssetAtPath<TextAsset>(GameAssembler.PlacesJsonPath);
                dir.EnsureInit();
                dir.stationEnabled = true;
                var places = dir.placesJson != null ? JsonUtility.FromJson<PlacesFile>(dir.placesJson.text) : null;
                if (pin == null && places != null && places.places != null)
                {
                    string best = null; int bestLen = -1;
                    string[] fixedIds = { "home", "cafe", "shrine", "museum", "konbini", "station" };
                    foreach (var pl in places.places)
                    {
                        if (pl == null || Array.IndexOf(fixedIds, pl.id) >= 0 || !(pl.routable || pl.symbol == "bus")) continue;
                        int len = TaxiDirector.NameOf(pl).Length;
                        if (len > bestLen) { bestLen = len; best = pl.id; }
                    }
                    pin = best;
                }
                GameState.Data.phone.destinationId = pin ?? "";
                var ids = new string[TransitMenu.MaxRows]; var texts = new string[TransitMenu.MaxRows];
                int n = dir.BuildOptions(ids, texts);
                if (x3) for (int i = 0; i < n; i++) texts[i] = X3(texts[i]);
                e.transit.Open(x3 ? X3("Where to?") : "Where to?", texts, n, null);
            }
            finally { UnityEngine.Object.DestroyImmediate(go); SetStaticCurrent(null); }
        }

        static void SetStaticCurrent(TaxiDirector taxi)
        {
            var p = typeof(TaxiDirector).GetProperty("Current", BindingFlags.Public | BindingFlags.Static);
            var set = p != null ? p.GetSetMethod(true) : null;
            if (set != null) set.Invoke(null, new object[] { taxi });
        }

        static void Pockets(Env e, bool longText, int n)
        {
            e.game.SetMode(GameMode.Playing);
            var ids = PocketIds(longText, Mathf.Max(n, GameState.PocketLimit));
            GameState.Data.pockets.Clear();
            for (int i = 0; i < n && i < ids.Count; i++) GameState.Data.pockets.Add(ids[i]);
            Set(e.pockets, "dirty", true);
            if (e.pockets.IsOpen) { e.pockets.Refresh(); return; }
            e.pockets.Open();
        }

        static void Inspect(Env e, string item, bool transcript)
        {
            e.game.SetMode(GameMode.Playing);
            if (!e.inspect.IsOpen) e.inspect.OpenItem(item, null, e.eye);
            if (transcript) e.inspect.ShowTranscript(true);
        }

        static void InspectKeep(Env e)
        {
            Inspect(e, "back_door_key", false);
            Set(e.inspect, "canKeep", true); Call(e.inspect, "WriteHint");
        }

        static void Picker(Env e, bool longText, bool confirm)
        {
            e.game.SetMode(GameMode.Playing);
            if (!e.picker.IsOpen)
            {
                WriteSaves(e, 5, longText);
                e.picker.Open(longText ? JpPlace : "Café staff room", e.saves);
                if (longText) for (int i = 0; i < e.picker.details.Length; i++) SetText(e.picker.details[i], X3(e.picker.details[i].text));
            }
            if (confirm && !e.picker.Confirming) e.picker.Choose(0);
        }

        static Transform PickerFocus(Env e)
        {
            var l = Get<GameUiList>(e.picker, e.picker.Confirming ? "confirm" : "list");
            var rows = e.picker.Confirming ? e.picker.confirmButtons : e.picker.rows;
            return l != null && l.selected >= 0 && l.selected < rows.Length ? rows[l.selected] : null;
        }

        // ================================================================================================================ pages
        static List<Page> Pages()
        {
            var l = new List<Page>();
            Func<Env, Transform> mf = MenuFocus;
            void M(string id, Action<Env> s, bool stress = false) { l.Add(new Page { id = id, setup = s, focus = mf, stress = stress }); }

            // ---- main menu and options (RM C.2, C.5)
            M("main_nosave", e => Main(e));
            M("main_saves", e => { WriteSaves(e, 5, false); Main(e); });
            M("main_long", e => { WriteSaves(e, 2, true); Main(e); }, true);
            M("options", e => { Main(e); Push(e, "options"); });
            foreach (var pid in MenuSettingsTable.Pages) { string id = pid; M(id, e => { Main(e); Push(e, "options"); Push(e, id); }); }
            M("opt_controls_end", e => { Main(e); Push(e, "options"); Push(e, MenuSettingsTable.Controls); var p = e.menus.Top; for (int i = 0; i < 60; i++) { if (p.Focused != null && p.Focused.id == "back") break; p.Move(1); } });
            // the list wheeled to its end: the focused row is out of sight on purpose (02-4)
            l.Add(new Page { id = "opt_controls_wheel", setup = e => { Main(e); Push(e, "options"); Push(e, MenuSettingsTable.Controls); for (int i = 0; i < 60; i++) e.menus.Top.Scroll(-1f); } });
            M("opt_controls_longkeys", e =>
            {
                Main(e); Push(e, "options"); Push(e, MenuSettingsTable.Controls);
                var p = e.menus.Top; string[] keys = { LongKey, "Left Stick Press", "Numpad Enter", "Right Trigger", "Left Shoulder" }; int k = 0;
                foreach (var it in p.items) if (it.kind == MenuRowKind.Rebind) { string s = keys[k++ % keys.Length]; SetValueText(it, () => s); }
                p.RefreshValues();
            });
            M("opt_display_mic_long", e =>
            {
                GameSettings.Current.micDevice = "Microphone (Realtek(R) High Definition Audio)";
                GameSettings.Current.resolutionWidth = 3440; GameSettings.Current.resolutionHeight = 1440; GameSettings.Current.windowMode = 1;
                Main(e); Push(e, "options"); Push(e, MenuSettingsTable.Mic);
            });
            M("opt_controls_phonekey", e => { GameSettings.Current.phoneTabAlwaysUse = false; GameSettings.Current.holdToPress = true; Main(e); Push(e, "options"); Push(e, MenuSettingsTable.Controls); e.menus.Top.FocusId("phoneTabAlwaysUse"); });
            M("opt_subtitles_xl", e => { GameSettings.Current.subtitleSize = SubtitleSize.ExtraLarge; GameSettings.Current.subtitleBox = true; GameSettings.Current.subtitleSans = true; Main(e); Push(e, "options"); Push(e, MenuSettingsTable.Subtitles); });
            M("opt_mic_status", e =>
            {
                Main(e); Push(e, "options"); Push(e, MenuSettingsTable.Mic);
                if (e.menus.micTest != null && e.menus.micTest.status != null) SetText(e.menus.micTest.status, "Microphone not available: no input device was found on this computer (check the system privacy settings)");
            });
            M("opt_camera_x3", e =>
            {
                Main(e); Push(e, "options"); Push(e, MenuSettingsTable.Camera);
                var p = e.menus.Top;
                foreach (var it in p.items) { if (it.label != null) SetText(it.label, X3(it.label.text)); if (it.kind == MenuRowKind.Choice) { var row = it; SetValueText(it, () => X3(row.Choices[Mathf.Clamp(Mathf.RoundToInt(row.Value), 0, row.Choices.Length - 1)])); } }
                p.RefreshValues();
            }, true);
            M("load_0", e => { Main(e); Call(e.menus, "OpenLoad", false); });
            M("load_1", e => { WriteSaves(e, 1, false); Main(e); Call(e.menus, "OpenLoad", false); });
            M("load_5", e => { WriteSaves(e, 5, false); Main(e); Call(e.menus, "OpenLoad", false); });
            M("load_5_long", e => { WriteSaves(e, 5, true); Main(e); Call(e.menus, "OpenLoad", false); }, true);
            M("load_damaged", e =>
            {
                WriteSaves(e, 5, false);
                File.WriteAllText(SaveSystem.PathOf(SaveKind.Manual, 2), "{"); File.WriteAllText(SaveSystem.PathOf(SaveKind.Manual, 3), "{\"saveVersion\":999,\"savedUtc\":\"2030-01-01T00:00:00Z\"}"); SaveSystem.InvalidateInfoCache();
                Main(e); Call(e.menus, "OpenLoad", false);
            });
            M("main_pad", e => { Pad(true); WriteSaves(e, 5, false); Main(e); });
            M("load_pad", e => { Pad(true); WriteSaves(e, 5, false); Main(e); Call(e.menus, "OpenLoad", false); });
            M("credits_pad", e => { Pad(true); Main(e); Push(e, "extras"); Push(e, "credits"); });
            M("load_delete", e => { WriteSaves(e, 5, true); Main(e); Call(e.menus, "OpenLoad", false); e.menus.Top.Step(1); }, true);
            M("extras", e => { Main(e); Push(e, "extras"); });
            M("credits", e => { Main(e); Push(e, "extras"); Push(e, "credits"); });
            M("credits_end", e => { Main(e); Push(e, "extras"); Push(e, "credits"); for (int i = 0; i < 200; i++) e.menus.Top.Move(1); });
            M("notices", e => { Main(e); Push(e, "extras"); Push(e, "notices"); });
            M("pause", e => { WriteSaves(e, 2, false); Paused(e); });
            M("pause_long", e => { WriteSaves(e, 2, true); GameState.Data.chapterId = X3("Chapter 2: The closing shift"); Paused(e); }, true);
            M("pause_options", e => { Paused(e); Push(e, "options"); });
            M("confirm_newgame", e => { WriteSaves(e, 2, false); Main(e); Call(e.menus, "NewGameChosen"); });
            M("confirm_quit", e => { WriteSaves(e, 2, false); Paused(e); var q = e.menus.Top.Find("quit"); if (q != null && q.onSubmit != null) q.onSubmit(); });
            M("confirm_delete", e => { WriteSaves(e, 5, false); Main(e); Call(e.menus, "OpenLoad", false); var lm = Get<int[]>(e.menus, "loadMode"); lm[0] = 1; Call(e.menus, "LoadRowChosen", 0); });
            M("confirm_x3", e => { Main(e); e.menus.Confirm(X3(MenuTexts.NewGameConfirm), X3("Start"), X3("Cancel"), true, null, null); }, true);
            M("keep_revert", e => { Main(e); Push(e, "options"); Push(e, MenuSettingsTable.Display); Call(e.menus, "AskKeepDisplay"); });
            M("death", e => { WriteSaves(e, 2, false); e.game.SetMode(GameMode.Playing); e.menus.ShowDeathCard(); });
            M("fl_notice", e => FirstLaunch(e, "fl_notice"));
            M("fl_brightness", e => FirstLaunch(e, "fl_brightness"));
            M("fl_subtitles", e => FirstLaunch(e, "fl_subtitles"));
            M("fl_subtitles_xl", e => { GameSettings.Current.subtitleSize = SubtitleSize.ExtraLarge; FirstLaunch(e, "fl_subtitles"); });
            M("fl_mic", e => FirstLaunch(e, "fl_mic"));                                  // not shown while MenuSettingsTable.MicInUse is false; still built
            foreach (var lp in new[] { "loading", "loading_long" })
            {
                bool lng = lp == "loading_long";
                l.Add(new Page { id = lp, focus = null, stress = lng, setup = e =>
                {
                    e.game.SetMode(GameMode.Loading);
                    var d = FakeSave(SaveKind.Auto, 0, 0, lng ? JpPlace : "Café staff room", "");
                    var f = e.card.title != null && e.card.title.text != null ? e.card.title.text.font : null;
                    if (!e.card.IsShowing) { e.card.Play(new[] { MenuTexts.LongDate(d, f), MenuTexts.CardPlace(d, f) }); e.card.Skip(); }
                } });
            }

            // ---- phone (C-28)
            Func<Env, Transform> pf = PhoneFocus;
            void Ph(string id, Action<Env> s, bool stress = false, bool mini = false, bool noFocus = false) { l.Add(new Page { id = id, setup = s, focus = mini || noFocus ? null : pf, stress = stress, miniature = mini }); }
            Ph("phone_list", e => { DeliverAll(e, "tencho"); DeliverAll(e, "haru"); PhoneUp(e, PhoneState.Use, "messages"); });
            Ph("phone_thread", e => { DeliverAll(e, "tencho"); var m = (MessengerApp)e.phone.FindApp("messages"); PhoneUp(e, PhoneState.Use, "messages"); if (m.OpenThreadId != "tencho") m.OpenThread("tencho"); PhoneUp(e, PhoneState.Use, "messages"); });
            Ph("phone_list_long", e => { if (e.phone.messagesJson == e.realMessages) UseStressMessages(e); PhoneUp(e, PhoneState.Use, "messages"); }, true);
            Ph("phone_thread_long", e => { if (e.phone.messagesJson == e.realMessages) UseStressMessages(e); var m = (MessengerApp)e.phone.FindApp("messages"); PhoneUp(e, PhoneState.Use, "messages"); if (m.OpenThreadId != "s1") m.OpenThread("s1"); PhoneUp(e, PhoneState.Use, "messages"); }, true);
            Ph("phone_feed", e => PhoneUp(e, PhoneState.Use, "feed"));
            Ph("phone_feed_comments", e => { PhoneUp(e, PhoneState.Use, "feed"); var f = (FeedApp)e.phone.FindApp("feed"); if (!f.commentSheet.gameObject.activeSelf) Call(f, "OpenComments"); });
            Ph("phone_map", e => { var m = (MapApp)e.phone.FindApp("map"); if (GameState.Data.phone.destinationId != "cafe") { PhoneUp(e, PhoneState.Use, "map"); m.SetDestination("cafe"); } PhoneUp(e, PhoneState.Use, "map"); });
            Ph("phone_map_picker", e => { var m = (MapApp)e.phone.FindApp("map"); PhoneUp(e, PhoneState.Use, "map"); m.picker.gameObject.SetActive(true); });
            Ph("phone_inhand", e => { DeliverAll(e, "tencho"); PhoneUp(e, PhoneState.InHand, "messages"); }, false, true);
            Ph("phone_longkeys", e => { LongKeys(e); PhoneUp(e, PhoneState.Use, "messages"); });                                  // R5U-1: key names under the app icons
            Ph("phone_inhand_longkeys", e => { LongKeys(e); PhoneUp(e, PhoneState.InHand, "map"); }, false, true);
            Ph("phone_inhand_map_none", e => { var m = (MapApp)e.phone.FindApp("map"); PhoneUp(e, PhoneState.InHand, "map"); m.SetDestination(null); PhoneUp(e, PhoneState.InHand, "map"); }, false, true);      // R2P-8
            Ph("phone_inhand_map", e => { var m = (MapApp)e.phone.FindApp("map"); if (GameState.Data.phone.destinationId != "cafe") { PhoneUp(e, PhoneState.InHand, "map"); m.SetDestination("cafe"); } PhoneUp(e, PhoneState.InHand, "map"); }, false, true);
            // のりば (Design/Scooter/BUILD_PROMPT 7.3): every page of the share app with the real share.json
            Ph("phone_share_unavailable", e => { var a = ShareFresh(e, false); a.Bind(null); PhoneUp(e, PhoneState.Use, ShareApp.AppId); a.Refresh(); }, false, false, true);   // a text-only page: nothing to select
            Ph("phone_share_signup", e => { ShareFresh(e, false); PhoneUp(e, PhoneState.Use, ShareApp.AppId); });
            Ph("phone_share_quiz", e => { var a = ShareFresh(e, false); a.ConfirmAge(); PhoneUp(e, PhoneState.Use, ShareApp.AppId); });
            Ph("phone_share_quiz_result", e => { var a = ShareFresh(e, false); a.ConfirmAge(); var c = shareSys.Content; for (int i = 0; i < c.quiz.Count; i++) a.Answer((c.quiz[i].correct + 1) % c.quiz[i].a.Length); PhoneUp(e, PhoneState.Use, ShareApp.AppId); });
            Ph("phone_share_ports", e => { ShareFresh(e, true); PhoneUp(e, PhoneState.Use, ShareApp.AppId); });
            Ph("phone_share_port", e => { var a = ShareFresh(e, true); a.SelectPort("port_a"); a.ReserveAt("port_a"); PhoneUp(e, PhoneState.Use, ShareApp.AppId); });
            Ph("phone_share_ride", e => { var a = ShareFresh(e, true); ShareRent(a); PhoneUp(e, PhoneState.Use, ShareApp.AppId); });
            Ph("phone_share_stranded", e => { var a = ShareFresh(e, true); ShareRent(a); shareSys.Model.SetBattery(shareSys.Model.Data.rentalVehicle, 0f); PhoneUp(e, PhoneState.Use, ShareApp.AppId); });      // R2G-2
            Ph("phone_share_stranded_photo", e => { var a = ShareFresh(e, true); ShareRent(a); shareSys.Model.SetBattery(shareSys.Model.Data.rentalVehicle, 0f); a.Refresh(); a.EndRide(); PhoneUp(e, PhoneState.Use, ShareApp.AppId); });
            Ph("phone_share_receipts", e => { var a = ShareFresh(e, true); for (int k = 0; k < 6; k++) { ShareRent(a); ShareReturn(); } a.OpenReceipts(); PhoneUp(e, PhoneState.Use, ShareApp.AppId); });
            Ph("phone_share_inhand_ride", e => { var a = ShareFresh(e, true); ShareRent(a); PhoneUp(e, PhoneState.InHand, ShareApp.AppId); }, false, true);
            l.Add(new Page { id = "banner", setup = e =>
            {
                e.game.SetMode(GameMode.Playing);
                if (e.banner == null) return;
                e.banner.Show("Sugiura (店長)", "Back door code is 2-0-8-6. The shutter key is in the staff room locker, top shelf.");
                Call(e.banner, "SetShown", 1f);
            } });

            // ---- HUD, pockets, inspect, save picker (C-22 .. C-24)
            Func<Env, Transform> none = null;
            void G(string id, Action<Env> s, Func<Env, Transform> f, bool stress = false) { l.Add(new Page { id = id, setup = s, focus = f, stress = stress }); }
            G("hud_prompt", e => Hud(e, "E  Switch off"), none);
            G("hud_prompt_long", e => Hud(e, LongKey + "  Put the receipt back in the drawer"), none);
            G("hud_prompt_x3", e => Hud(e, "E  " + X3("Put the receipt back in the drawer")), none, true);
            G("hud_prompt_pad", e => { Pad(true); Hud(e, GameInput.KeyLabel(GameInput.Interact) + "  Put the receipt back in the drawer"); }, none);
            G("hud_prompt_hand", e => { e.game.SetPhone(PhoneState.InHand); Hud(e, Interactor.HandLine(GameInput.Interact, false, "Put the receipt back in the drawer")); }, none);      // FR-240
            G("hud_prompt_hand_pad", e => { Pad(true); e.game.SetPhone(PhoneState.InHand); Hud(e, Interactor.HandLine(GameInput.Interact, false, "Put the receipt back in the drawer")); }, none);
            // R5U-3: the longest lines of the game with the longest key names: whole, on two rows
            G("hud_prompt_longkeys_taxi", e => { LongKeys(e); e.game.SetPhone(PhoneState.InHand); Hud(e, Interactor.HandLine(GameInput.Interact, false, "Taxi to Iwatsuki Station, 1,300 yen")); }, none);
            G("hud_prompt_longkeys_bench", e => { LongKeys(e); Hud(e, BenchWait.PromptLine(true, false, RailNames.DestEn("takayanagi"), GameInput.KeyLabel(GameInput.Interact), GameInput.KeyLabel(GameInput.Move))); }, none);
            G("hud_hint_longkeys_walk", e => { LongKeys(e); FirstHint(e, FirstHints.Hint.Walk); }, none);
            G("hud_hint_longkeys_scooter", e => { LongKeys(e); FirstHint(e, FirstHints.Hint.RideScooter); }, none);
            G("hud_hint", e => FirstHint(e, FirstHints.Hint.Walk), none);
            G("hud_hint_pad", e => { Pad(true); FirstHint(e, FirstHints.Hint.Walk); }, none);
            G("hud_hint_map_pad", e => { Pad(true); FirstHint(e, FirstHints.Hint.Map); }, none);
            G("hud_hint_ride", e => FirstHint(e, FirstHints.Hint.RideBike), none);
            G("hud_hint_ride_pad", e => { Pad(true); FirstHint(e, FirstHints.Hint.RideBike); }, none);
            G("hud_hint_scooter_pad", e => { Pad(true); FirstHint(e, FirstHints.Hint.RideScooter); }, none);
            G("hud_toast_save", e => { Hud(e, "E  Take"); e.hud.Toast("Took: Back-door key"); e.hud.SaveFinished(true); }, none);
            G("hud_toast_long", e => { Hud(e, null); e.hud.Toast("Took: " + X3("Laminated closing checklist")); e.hud.SaveFinished(false); }, none, true);
            foreach (SubtitleSize z in Enum.GetValues(typeof(SubtitleSize)))
            {
                var size = z; string n = size.ToString().ToLowerInvariant();
                G("rail_approach_" + n, e => Announce(e, size, "まもなく、2番線に、区間急行、高柳行きが参ります。危ないですから黄色い線の内側までお下がりください。",
                    "The section express train for Takayanagi will soon arrive at track 2. Please stand behind the yellow line."), none);
                G("rail_lasttrain_" + n, e => Announce(e, size, "本日の運転は終了しました。",
                    "You got off at Higashi-Iwatsuki. There are no more trains back tonight, so you took a taxi to Iwatsuki Station (1,300 yen)."), none);
            }
            Func<Env, Transform> pk = e => { var li = Get<GameUiList>(e.pockets, "list"); return li != null && li.count > 0 ? e.pockets.rows[li.selected] : null; };
            G("pockets_0", e => Pockets(e, false, 0), null);
            G("pockets_6", e => Pockets(e, false, 6), pk);
            G("pockets_8", e => Pockets(e, false, 8), pk);           // 6 found things and the two own papers (package G; 6 rows without it)
            G("pockets_8_pad", e => { Pad(true); Pockets(e, false, 8); }, pk);
            G("pockets_6_long", e => Pockets(e, true, 6), pk, true);
            G("inspect", e => Inspect(e, "back_door_key", false), none);
            G("inspect_transcript", e => Inspect(e, "back_door_key", true), none);
            G("inspect_keep", e => InspectKeep(e), none);                                 // the longest key line: Read, Keep and Put back
            G("inspect_longkeys", e => { LongKeys(e); InspectKeep(e); }, none);
            G("inspect_pad", e => { Pad(true); InspectKeep(e); }, none);
            G("inspect_long", e => Inspect(e, "stress_long", true), none, true);
            G("savepicker", e => Picker(e, false, false), PickerFocus);
            G("savepicker_confirm", e => Picker(e, false, true), PickerFocus);
            G("savepicker_long", e => Picker(e, true, false), PickerFocus, true);

            // ---- transit (Design/Transit, review R1 #14): the taxi's destination list and the map's taxi button
            Func<Env, Transform> tf = e => e.transit != null && e.transit.IsOpen && e.transit.rows.Length > 0 ? e.transit.rows[0] : null;
            G("transit_menu", e => TransitList(e, false, null), tf);
            G("transit_menu_fixedpin", e => TransitList(e, false, "museum"), tf);
            G("transit_menu_longkey", e => { TransitList(e, false, null); if (e.transit != null) SetText(e.transit.footer, LongKey + "  Close"); }, tf);
            G("transit_menu_pad", e => { Pad(true); TransitList(e, false, null); }, tf);
            G("transit_menu_x3", e => TransitList(e, true, null), tf, true);
            Ph("phone_map_taxi_call", e => MapTaxi(e, TaxiPhase.Idle, 0f, PhoneState.Use));
            Ph("phone_map_taxi_wait", e => MapTaxi(e, TaxiPhase.Called, 2f, PhoneState.Use));                // the longest wait
            Ph("phone_map_taxi_coming", e => MapTaxi(e, TaxiPhase.Approaching, 0f, PhoneState.Use));         // green pin and route
            Ph("phone_map_taxi_here", e => MapTaxi(e, TaxiPhase.AtPickup, 0f, PhoneState.Use));
            Ph("phone_inhand_map_taxi", e => MapTaxi(e, TaxiPhase.Approaching, 0f, PhoneState.InHand), false, true);
            PhoneMapPages((id, setup, mini) => Ph(id, setup, false, mini));   // FR J
            return l;
        }

        // ================================================================================================================ checks
        static Rect ScreenRect(Camera cam, RectTransform rt)
        {
            var c = new Vector3[4]; rt.GetWorldCorners(c);
            return FromWorld(cam, c);
        }
        static Rect FromWorld(Camera cam, Vector3[] c)
        {
            float x0 = float.MaxValue, y0 = float.MaxValue, x1 = float.MinValue, y1 = float.MinValue;
            foreach (var w in c) { var s = cam.WorldToScreenPoint(w); x0 = Mathf.Min(x0, s.x); y0 = Mathf.Min(y0, s.y); x1 = Mathf.Max(x1, s.x); y1 = Mathf.Max(y1, s.y); }
            return Rect.MinMaxRect(x0, y0, x1, y1);
        }
        static Rect Intersect(Rect a, Rect b)
        {
            float x0 = Mathf.Max(a.xMin, b.xMin), y0 = Mathf.Max(a.yMin, b.yMin), x1 = Mathf.Min(a.xMax, b.xMax), y1 = Mathf.Min(a.yMax, b.yMax);
            return x1 > x0 && y1 > y0 ? Rect.MinMaxRect(x0, y0, x1, y1) : new Rect(x0, y0, 0f, 0f);
        }
        static bool Empty(Rect r) { return r.width <= 0.5f || r.height <= 0.5f; }
        static bool Contains(Rect outer, Rect inner, float slack) { return inner.xMin >= outer.xMin - slack && inner.yMin >= outer.yMin - slack && inner.xMax <= outer.xMax + slack && inner.yMax <= outer.yMax + slack; }
        static bool Related(Transform a, Transform b) { return a == b || a.IsChildOf(b) || b.IsChildOf(a); }

        static string PathOf(Transform t, Transform stop)
        {
            var sb = new StringBuilder(t.name);
            for (var p = t.parent; p != null && p != stop; p = p.parent) sb.Insert(0, p.name + "/");
            return sb.ToString();
        }

        /// <summary>Ink box of a text: the union of its visible glyph quads (round 2 on; round 1 used TMP textBounds, which also
        /// count line height and trailing letter spacing and so reported a few px of "overflow" that nobody can see).</summary>
        static Rect TextBounds(Camera cam, TMP_Text t)
        {
            var ti = t.textInfo; if (ti == null) return new Rect();
            float x0 = float.MaxValue, y0 = float.MaxValue, x1 = float.MinValue, y1 = float.MinValue;
            int n = Mathf.Min(ti.characterCount, t.maxVisibleCharacters);
            for (int i = 0; i < n; i++)
            {
                var c = ti.characterInfo[i];
                if (!c.isVisible) continue;
                x0 = Mathf.Min(x0, c.bottomLeft.x); y0 = Mathf.Min(y0, c.bottomLeft.y);
                x1 = Mathf.Max(x1, c.topRight.x); y1 = Mathf.Max(y1, c.topRight.y);
            }
            if (x1 <= x0 || y1 <= y0) return new Rect();
            var tr = t.rectTransform;
            var w = new Vector3[4];
            w[0] = tr.TransformPoint(new Vector3(x0, y0, 0f)); w[1] = tr.TransformPoint(new Vector3(x0, y1, 0f));
            w[2] = tr.TransformPoint(new Vector3(x1, y1, 0f)); w[3] = tr.TransformPoint(new Vector3(x1, y0, 0f));
            return FromWorld(cam, w);
        }

        static float PxPerUnit(Camera cam, Transform t)
        {
            var a = cam.WorldToScreenPoint(t.TransformPoint(Vector3.zero)); var b = cam.WorldToScreenPoint(t.TransformPoint(Vector3.up));
            return (b - a).magnitude;
        }

        static void Collect(Env e, Transform t, Canvas root, Rect clip, float alpha, ref long idx, List<El> into, HashSet<Transform> interactiveRows)
        {
            if (!t.gameObject.activeSelf) return;
            var cv = t.GetComponent<Canvas>(); if (cv != null && !cv.enabled) return;
            var cg = t.GetComponent<CanvasGroup>(); if (cg != null && cg.enabled) { alpha *= cg.alpha; if (cg.ignoreParentGroups) alpha = cg.alpha; }
            if (alpha <= 0.01f) return;
            var rt = t as RectTransform;
            if (rt != null)
            {
                var m = t.GetComponent<RectMask2D>();
                var sm = t.GetComponent<Mask>();                                            // the phone's rounded screen (FR-108)
                if ((m != null && m.enabled) || (sm != null && sm.enabled)) clip = Intersect(clip, ScreenRect(e.cam, rt));
                var g = t.GetComponent<Graphic>();
                bool hit = g is MenuHitArea;
                if (g != null && g.enabled && !hit)
                {
                    float a = g.color.a * alpha;
                    var tmp = g as TMP_Text;
                    if (tmp != null)
                    {
                        bool set = a > 0.01f && !string.IsNullOrEmpty(tmp.text) && tmp.text.Trim().Length > 0 && tmp.textInfo != null;
                        if (set && tmp.textInfo.characterCount == 0) tmp.ForceMeshUpdate(true, true);         // just enabled: not laid out yet
                        if (set && tmp.textInfo.characterCount == 0)
                        {
                            var r = ScreenRect(e.cam, rt);
                            dropped.Add(new El { path = PathOf(t, root.transform.parent), t = t, rt = rt, rect = r, clip = Intersect(r, clip), isText = true, order = idx++, text = tmp, g = g, alpha = a });
                        }
                        else if (set)
                        {
                            var r = TextBounds(e.cam, tmp);
                            if (tmp.overflowMode == TextOverflowModes.Masking) r = Intersect(r, ScreenRect(e.cam, rt));
                            into.Add(new El { path = PathOf(t, root.transform.parent), t = t, rt = rt, rect = r, clip = Intersect(r, clip), isText = true, order = idx++, text = tmp, g = g, alpha = a });
                        }
                    }
                    else if (a > 0.01f && (g is Image || g is RawImage))
                    {
                        var img = g as Image;
                        var r = ScreenRect(e.cam, rt);
                        bool opaque = a >= 0.85f && (img == null || img.sprite == null || img.type == Image.Type.Sliced || img.type == Image.Type.Simple) && (img == null || img.type != Image.Type.Filled);
                        into.Add(new El { path = PathOf(t, root.transform.parent), t = t, rt = rt, rect = r, clip = Intersect(r, clip), isImage = true, opaque = opaque, order = idx++, g = g, alpha = a });
                    }
                }
                bool inter = false;
                var sel = t.GetComponent<Selectable>();
                if (sel != null && sel.isActiveAndEnabled && sel.interactable)
                {
                    var gr = t.GetComponentInParent<GraphicRaycaster>();
                    inter = gr != null && gr.enabled;
                }
                var row = t.GetComponent<MenuRow>();
                if (row != null && row.Focusable) inter = true;
                if (interactiveRows.Contains(t)) inter = true;
                if (inter)
                {
                    var r = ScreenRect(e.cam, rt);
                    into.Add(new El { path = PathOf(t, root.transform.parent), t = t, rt = rt, rect = r, clip = Intersect(r, clip), isInteractive = true, order = idx++, alpha = alpha });
                }
            }
            for (int i = 0; i < t.childCount; i++) Collect(e, t.GetChild(i), root, clip, alpha, ref idx, into, interactiveRows);
        }

        static bool Allowed(string page, string a, string b, string kind)
        {
            for (int i = 0; i < Allow.GetLength(0); i++)
            {
                if (Allow[i, 3] != kind) continue;
                if (!System.Text.RegularExpressions.Regex.IsMatch(page, "^(" + Allow[i, 0] + ")$")) continue;
                bool ab = System.Text.RegularExpressions.Regex.IsMatch(a, Allow[i, 1]) && System.Text.RegularExpressions.Regex.IsMatch(b ?? "", Allow[i, 2]);
                bool ba = System.Text.RegularExpressions.Regex.IsMatch(b ?? "", Allow[i, 1]) && System.Text.RegularExpressions.Regex.IsMatch(a, Allow[i, 2]);
                if (ab || ba) return true;
            }
            return false;
        }

        static void Add(Res r, Page p, string kind, string a, string b, string detail, Rect where)
        {
            if (Allowed(p.id, a, b, kind)) return;
            issues.Add(new Issue { res = r.name, page = p.id, kind = kind, a = a, b = b, detail = detail, r = where });
            perRes[r.name] = perRes.ContainsKey(r.name) ? perRes[r.name] + 1 : 1;
            Debug.Log("FTF-UI " + round + " " + r.name + " " + p.id + " " + kind + ": " + a + (string.IsNullOrEmpty(b) ? "" : " x " + b) + " | " + detail);
        }

        static void Check(Env e, Res r, Page p)
        {
            var els = new List<El>(); dropped.Clear();
            var rows = new HashSet<Transform>();
            if (e.pockets != null) foreach (var x in e.pockets.rows) if (x != null) rows.Add(x);
            if (e.picker != null) { foreach (var x in e.picker.rows) if (x != null) rows.Add(x); foreach (var x in e.picker.confirmButtons) if (x != null) rows.Add(x); }
            if (e.transit != null) foreach (var x in e.transit.rows) if (x != null) rows.Add(x);
            long idx = 0;
            var canvases = new List<Canvas>(e.canvases);
            canvases.Sort((a, b) => a.sortingOrder.CompareTo(b.sortingOrder));
            var screen = new Rect(0, 0, r.w, r.h);
            foreach (var c in canvases)
            {
                if (!c.isActiveAndEnabled) continue;
                long start = (c.sortingOrder + 1000L) * 1000000L; idx = Math.Max(idx, start);
                Collect(e, c.transform, c, new Rect(-1e6f, -1e6f, 2e6f, 2e6f), 1f, ref idx, els, rows);
            }
            if (els.Count == 0) { Add(r, p, "empty", p.id, "", "nothing visible: page setup failed", new Rect()); return; }
            float k1080 = 1080f / r.h;

            // occluders: opaque images (modal boxes, panels, opaque sheets)
            var occ = els.FindAll(x => x.isImage && x.opaque && !Empty(x.clip));
            Func<El, El, Rect, bool> hidden = (lo, hi, area) =>
            {
                foreach (var o in occ)
                {
                    if (o.order <= lo.order || o.t == hi.t || Related(o.t, lo.t)) continue;
                    if (Contains(o.clip, area, 1f)) return true;
                }
                return false;
            };
            Func<El, bool> fullyHidden = x =>
            {
                foreach (var o in occ) { if (o.order <= x.order || Related(o.t, x.t)) continue; if (Contains(o.clip, x.clip, 1f)) return true; }
                return false;
            };

            // (a) overlap
            var cand = els.FindAll(x => (x.isText || x.isInteractive) && !Empty(x.clip));
            for (int i = 0; i < cand.Count; i++)
                for (int j = i + 1; j < cand.Count; j++)
                {
                    var a = cand[i]; var b = cand[j];
                    if (a.t == b.t) continue;
                    if (a.isInteractive && b.isInteractive && Related(a.t, b.t)) continue;
                    if (a.isText && b.isText && Related(a.t, b.t)) continue;
                    if (a.isText && b.isInteractive && a.t.IsChildOf(b.t)) continue;
                    if (b.isText && a.isInteractive && b.t.IsChildOf(a.t)) continue;
                    if (a.isInteractive && b.isText && a.t.IsChildOf(b.t)) continue;
                    if (b.isInteractive && a.isText && b.t.IsChildOf(a.t)) continue;
                    var I = Intersect(a.clip, b.clip);
                    if (I.width <= OverlapTolPx || I.height <= OverlapTolPx) continue;
                    var lo = a.order < b.order ? a : b; var hi = lo == a ? b : a;
                    if (hidden(lo, hi, I)) continue;
                    Add(r, p, "overlap", a.path, b.path, (a.isText ? "text" : "button") + " x " + (b.isText ? "text" : "button") + " " + I.width.ToString("0") + "x" + I.height.ToString("0") + " px", I);
                }

            // (b) overflow / truncation / font size
            foreach (var x in els)
            {
                if (!x.isText || Empty(x.clip) || fullyHidden(x)) continue;
                var t = x.text;
                var own = ScreenRect(e.cam, x.rt);
                float ppu = PxPerUnit(e.cam, t.transform);
                float tol = Mathf.Max(2f, ppu * 1f);
                var vis = x.clip;
                float over = Mathf.Max(Mathf.Max(own.xMin - vis.xMin, vis.xMax - own.xMax), Mathf.Max(own.yMin - vis.yMin, vis.yMax - own.yMax));
                if (over > tol) Add(r, p, "overflow", x.path, "", "text leaves its rect by " + over.ToString("0") + " px: '" + Short(t.text) + "'", vis);
                bool trunc = false;
                if (t.overflowMode == TextOverflowModes.Ellipsis || t.overflowMode == TextOverflowModes.Truncate)
                {
                    var ti = t.textInfo;
                    for (int c = 0; c < ti.characterCount; c++) if (ti.characterInfo[c].character == '…' && t.text.IndexOf('…') < 0) { trunc = true; break; }
                    if (!trunc && ti.characterCount > 0 && t.overflowMode == TextOverflowModes.Truncate && t.isTextOverflowing) trunc = true;
                }
                if (t.overflowMode == TextOverflowModes.Masking)
                {
                    var full = TextBounds(e.cam, t);
                    if (full.width > own.width + tol) trunc = true;
                }
                if (trunc)
                {
                    if (p.stress) notes++;
                    else Add(r, p, "truncated", x.path, "", "real text cut: '" + Short(t.text) + "'", vis);
                }
                {
                    float px = t.fontSize * ppu * k1080, min = p.miniature ? MinFontPx1080InHand : MinFontPx1080;
                    if (px < min - 0.05f) Add(r, p, "smallfont", x.path, "", px.ToString("0.0") + " px at 1080p (" + t.fontSize.ToString("0.#") + " units): '" + Short(t.text) + "'", vis);
                }
            }

            // (b2) texts that were dropped whole
            foreach (var x in dropped)
            {
                if (fullyHidden(x)) continue;
                vanished[x.t.GetInstanceID()] = x.path;
                Add(r, p, "vanished", x.path, "", "no character drawn: box " + x.rt.rect.width.ToString("0.#") + " x " + x.rt.rect.height.ToString("0.#") + ", font size " + x.text.fontSize.ToString("0.#") + ", " + x.text.overflowMode + ": '" + Short(x.text.text) + "'", x.rect);
            }

            // (c) off-screen
            foreach (var x in els)
            {
                if (Empty(x.clip) || x.isInteractive) continue;
                if (Contains(screen, x.clip, OffscreenTolPx)) continue;
                if (fullyHidden(x)) continue;
                if (x.isImage && x.rect.width >= r.w - 1 && x.rect.height >= r.h - 1) continue;            // full-screen backdrop
                var outside = Intersect(x.clip, screen);
                Add(r, p, "offscreen", x.path, "", "visible part " + Fmt(x.clip) + " leaves the " + r.w + "x" + r.h + " screen", x.clip);
            }

            // (d) hit targets
            if (!p.miniature)
                foreach (var x in els)
                {
                    if (!x.isInteractive || Empty(x.clip)) continue;
                    float w = x.rect.width * k1080, h = x.rect.height * k1080;
                    if (w < MinHitPx1080 - 0.05f || h < MinHitPx1080 - 0.05f) Add(r, p, "hittarget", x.path, "", w.ToString("0") + "x" + h.ToString("0") + " px at 1080p", x.rect);
                    if (!Contains(screen, x.clip, OffscreenTolPx)) Add(r, p, "offscreen", x.path, "", "button " + Fmt(x.clip) + " leaves the screen", x.clip);
                }

            // (e) focus
            if (e.menus != null)
                foreach (var mp in e.menus.pages)
                {
                    if (mp == null || !mp.gameObject.activeInHierarchy) continue;
                    int lit = 0; foreach (var it in mp.items) if (it != null && it.gameObject.activeSelf && it.IsFocused) lit++;
                    if (lit > 1 || (lit == 0 && mp == e.menus.Top)) Add(r, p, "focus", mp.pageId, "", lit + " highlighted rows on one page", new Rect());
                }
            if (p.focus != null)
            {
                var f = p.focus(e);
                if (f == null || !f.gameObject.activeInHierarchy) Add(r, p, "focus", p.id, "", "no first selected element", new Rect());
                else
                {
                    var fe = els.Find(x => x.t == f && x.isInteractive) ?? els.Find(x => x.t == f);
                    var fr = f as RectTransform;
                    Rect full = fr != null ? ScreenRect(e.cam, fr) : new Rect();
                    if (fe == null || Empty(fe.clip)) Add(r, p, "focus", PathOf(f, null), "", "focused element not visible", full);
                    else if (fe.clip.width * fe.clip.height < 0.5f * full.width * full.height || !Contains(screen, fe.clip, OffscreenTolPx))
                        Add(r, p, "focus", fe.path, "", "focused element only partly visible " + Fmt(fe.clip), fe.clip);
                }
            }
        }

        static string Short(string s) { s = (s ?? "").Replace("\n", " "); return s.Length > 48 ? s.Substring(0, 45) + "..." : s; }
        static string Fmt(Rect r) { return "(" + r.xMin.ToString("0") + "," + r.yMin.ToString("0") + ")-(" + r.xMax.ToString("0") + "," + r.yMax.ToString("0") + ")"; }

        // ================================================================================================================ output
        static string Esc(string s) { return (s ?? "").Replace("\\", "\\\\").Replace("\"", "\\\""); }

        static void WriteIssuesJson()
        {
            var sb = new StringBuilder("[\n");
            for (int i = 0; i < issues.Count; i++)
            {
                var x = issues[i];
                sb.Append("  {\"res\":\"").Append(x.res).Append("\",\"page\":\"").Append(x.page).Append("\",\"kind\":\"").Append(x.kind)
                  .Append("\",\"a\":\"").Append(Esc(x.a)).Append("\",\"b\":\"").Append(Esc(x.b)).Append("\",\"detail\":\"").Append(Esc(x.detail))
                  .Append("\",\"rect\":[").Append(x.r.xMin.ToString("0", CultureInfo.InvariantCulture)).Append(',').Append(x.r.yMin.ToString("0", CultureInfo.InvariantCulture)).Append(',')
                  .Append(x.r.xMax.ToString("0", CultureInfo.InvariantCulture)).Append(',').Append(x.r.yMax.ToString("0", CultureInfo.InvariantCulture)).Append("]}")
                  .Append(i < issues.Count - 1 ? ",\n" : "\n");
            }
            sb.Append("]\n");
            File.WriteAllText(Path.Combine(outDir, "issues.json"), sb.ToString());
        }

        static void WriteReport(List<Res> resList, List<Page> pages, string source)
        {
            var sb = new StringBuilder();
            sb.Append("# UI stress test, round ").Append(round).Append("\n\n");
            sb.Append("Generated by `Game.EditorTools.UiStressTest` (").Append(DateTime.Now.ToString("yyyy-MM-dd HH:mm", CultureInfo.InvariantCulture)).Append(", source: ").Append(source)
              .Append("). ").Append(pages.Count).Append(" pages x ").Append(resList.Count).Append(" resolutions. Pictures: `<res>/<page>.png`; contact sheets `contact_<res>.png` (Tools/game/ui_contact_sheet.py, red boxes = issues).\n\n");
            sb.Append("**Total: ").Append(issues.Count).Append(" issues** (allowed ellipsis on stress pages: ").Append(notes).Append(")\n\n");
            sb.Append("| Resolution | Issues | Contact sheet |\n|---|---|---|\n");
            foreach (var r in resList) sb.Append("| ").Append(r.name).Append(" | ").Append(perRes.ContainsKey(r.name) ? perRes[r.name] : 0).Append(" | [contact_").Append(r.name).Append(".png](contact_").Append(r.name).Append(".png) |\n");
            var kinds = new SortedDictionary<string, int>();
            foreach (var x in issues) kinds[x.kind] = kinds.ContainsKey(x.kind) ? kinds[x.kind] + 1 : 1;
            sb.Append("\n| Kind | Count |\n|---|---|\n");
            foreach (var kv in kinds) sb.Append("| ").Append(kv.Key).Append(" | ").Append(kv.Value).Append(" |\n");
            sb.Append("\n## Issues\n\n| Res | Page | Kind | Element | Other | Detail |\n|---|---|---|---|---|---|\n");
            foreach (var x in issues)
                sb.Append("| ").Append(x.res).Append(" | ").Append(x.page).Append(" | ").Append(x.kind).Append(" | `").Append(x.a).Append("` | ")
                  .Append(string.IsNullOrEmpty(x.b) ? "" : "`" + x.b + "`").Append(" | ").Append((x.detail ?? "").Replace("|", "/")).Append(" |\n");
            sb.Append("\n## Pages\n\n");
            foreach (var p in pages) sb.Append("- `").Append(p.id).Append("`").Append(p.stress ? " (stress strings)" : "").Append(p.miniature ? " (phone in hand: no hit minimum, text >= " + MinFontPx1080InHand + " px)" : "").Append('\n');
            sb.Append("\n## Allow-list\n\n");
            for (int i = 0; i < Allow.GetLength(0); i++) sb.Append("- ").Append(Allow[i, 3]).Append(" `").Append(Allow[i, 1]).Append("` x `").Append(Allow[i, 2]).Append("` on `").Append(Allow[i, 0]).Append("`: ").Append(Allow[i, 4]).Append('\n');
            File.WriteAllText(Path.Combine(outDir, "REPORT.md"), sb.ToString());
        }

        // ---- FR J: the map with a bus stop, turned, tilted in the hand and in the rail scenes (DECISIONS FR-101 .. FR-103, FR-108)
        static void PhoneMapPages(Action<string, Action<Env>, bool> page)
        {
            page("phone_map_bus", e => MapAt(e, "evening", 280f, -10f, 200f, "bus_museum", PhoneState.Use, 0f), false);
            page("phone_map_station", e => MapAt(e, "st_iwatsuki_evening", 6f, 0f, 90f, "cafe", PhoneState.Use, 0f), false);
            page("phone_map_higashi", e => MapAt(e, "st_higashi_iwatsuki_evening", 28f, 1.5f, 0f, "cafe", PhoneState.Use, 0f), false);
            page("phone_map_train", e => MapAt(e, "train_evening", 0f, 0f, 90f, "cafe", PhoneState.Use, 0f), false);
            page("phone_inhand_lean_l", e => MapAt(e, "evening", 229f, -43f, 40f, "cafe", PhoneState.InHand, 1.5f), true);
            page("phone_inhand_lean_r", e => MapAt(e, "evening", 229f, -43f, 40f, "cafe", PhoneState.InHand, -1.5f), true);
            page("phone_inhand_map_south", e => MapAt(e, "evening", 229f, -43f, 180f, "cafe", PhoneState.InHand, 0f), true);   // last: puts the lean back to 0
        }

        /// <summary>The map app with the player at (x, z) of a scene, at 15:00 on a weekday; the root and the stand-in camera are put back.</summary>
        static void MapAt(Env e, string scene, float x, float z, float yaw, string dest, PhoneState st, float lean)
        {
            var g = e.game; string key = g.sceneKey; var player = g.Player; var sw = g.switcher; var pos = e.eye.position; var rot = e.eye.rotation;
            try
            {
                g.sceneKey = scene; g.Player = null; g.switcher = null;                    // in an assembled scene, too, the map reads the stand-in camera
                e.eye.SetPositionAndRotation(new Vector3(x, 1.6f, z), Quaternion.Euler(0f, yaw, 0f));
                GameState.Data.clockMinutes = 900f;
                var m = (MapApp)e.phone.FindApp("map");
                PhoneUp(e, st, "map"); m.SetDestination(dest); PhoneUp(e, st, "map");
                Set(e.phone, "lean", lean); Call(e.phone, "ApplyPose", Get<float>(e.phone, "up"), Get<float>(e.phone, "use"));
            }
            finally { g.sceneKey = key; g.Player = player; g.switcher = sw; e.eye.SetPositionAndRotation(pos, rot); }
        }
    }
}
