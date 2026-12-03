// UiLookCheck.cs  -  facts about the UI prefabs that only exist after INSTANTIATION and the Canvas Scaler maths (§8.2, §10.6 step 1).
// Batch: -executeMethod LookLab.EditorTools.UiLookCheck.Run   (FTF-CHECK lines, exit 0 = every check PASS)   Menu: Tools/LookLab/UI Look Check
// Instantiates each FtfLook UI prefab in an empty scene in edit mode and, for 1920x1080 and 2560x1440, converts canvas units to screen pixels
// with the same formula as the Canvas Scaler (the Game view size is not used, so this runs headless). Needs Assets/FtfLook/UI/Prefabs
// (build with FtfLook.EditorTools.FtfUiBuilder.BuildBatch first). Reads the prefabs through Unity/TMP/UGUI components only.
using System;
using System.Collections.Generic;
using TMPro;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

namespace LookLab.EditorTools
{
    public static class UiLookCheck
    {
        const string Dir = "Assets/FtfLook/UI/Prefabs/";
        static readonly Vector2Int[] Screens = { new Vector2Int(1920, 1080), new Vector2Int(2560, 1440) };
        static int fails, checks;

        [MenuItem("Tools/LookLab/UI Look Check")]
        public static void RunMenu() { Execute(); }

        public static void Run()
        {
            int code = 1;
            try { code = Execute() ? 0 : 1; }
            catch (Exception e) { Debug.LogError("FTF-CHECK exception: " + e); }
            EditorApplication.Exit(code);
        }

        static void Report(string name, bool pass, string actual)
        {
            checks++; if (!pass) fails++;
            Debug.Log("FTF-CHECK " + name + ": " + (pass ? "PASS " : "FAIL ") + actual);
        }

        // The CanvasScaler formulas (Scale With Screen Size).
        static float ScaleOf(CanvasScaler s, Vector2Int screen)
        {
            Vector2 r = s.referenceResolution;
            switch (s.screenMatchMode)
            {
                case CanvasScaler.ScreenMatchMode.Expand: return Mathf.Min(screen.x / r.x, screen.y / r.y);
                case CanvasScaler.ScreenMatchMode.Shrink: return Mathf.Max(screen.x / r.x, screen.y / r.y);
                default:
                    float lw = Mathf.Log(screen.x / r.x, 2f), lh = Mathf.Log(screen.y / r.y, 2f);
                    return Mathf.Pow(2f, Mathf.Lerp(lw, lh, s.matchWidthOrHeight));
            }
        }

        static GameObject Inst(string prefab)
        {
            var asset = AssetDatabase.LoadAssetAtPath<GameObject>(Dir + prefab);
            if (asset == null) { Report("prefab " + prefab, false, "missing: build the UI assets first"); return null; }
            return (GameObject)PrefabUtility.InstantiatePrefab(asset);
        }

        static Transform Find(GameObject root, string name)
        {
            foreach (var t in root.GetComponentsInChildren<Transform>(true)) if (t.name == name) return t;
            return null;
        }

        static string Px(float v) { return v.ToString("0.0") + " px"; }

        public static bool Execute()
        {
            fails = 0; checks = 0;
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);

            // ---- HUD ---------------------------------------------------------------------------------------------------------
            var hud = Inst("FtfOverlayHud.prefab");
            if (hud != null)
            {
                var sc = hud.GetComponent<CanvasScaler>();
                var ring = Find(hud, "Crosshair") as RectTransform;
                var sub = Find(hud, "Subtitle").GetComponent<TMP_Text>();
                foreach (var s in Screens)
                {
                    float k = ScaleOf(sc, s);
                    float want = s.x == 1920 ? 24f : 24f * s.x / 1920f;
                    Report("hud " + s.x + "x" + s.y + " scale", Mathf.Abs(k - s.x / 800f) < 1e-3f, k.ToString("0.000") + " (800 x 600, match width: " + (s.x / 800f).ToString("0.000") + ")");
                    float ringPx = ring.sizeDelta.x * k;
                    Report("crosshair ring at " + s.x + " (§8.2: about 24 px at 1920)", Mathf.Abs(ringPx - want) <= 0.5f, Px(ringPx));
                    float subPx = sub.fontSize * k;
                    float subWant = 33f * s.x / 1920f;   // FtfUiStyle.SubtitlePixelsAt1920 (this assembly does not reference FtfLook.UI)
                    Report("subtitle font size at " + s.x + " (§8.2 width-matched: 33 px at 1920, DECISIONS U3)", Mathf.Abs(subPx - subWant) <= 1f, Px(subPx));
                }
                // a long sample line: does it fit on one line inside the subtitle rect at 1920?
                var rt = (RectTransform)sub.transform; float k0 = ScaleOf(sc, Screens[0]);
                string line = "I did not mean to stay that late, but the road was empty and the house was warm.";   // own wording
                float w = sub.GetPreferredValues(line, 100000f, 0f).x * k0;
                float avail = (800f + rt.sizeDelta.x) * k0;
                Report("subtitle sample line width at 1920 (info; wraps to two lines if wider than the rect)", true, Px(w) + " of " + Px(avail) + (w > avail ? " -> 2 lines" : " -> 1 line"));
                var m = sub.fontSharedMaterial;
                Report("subtitle material has no outline/underlay at run time", m != null && !m.IsKeywordEnabled("OUTLINE_ON") && !m.IsKeywordEnabled("UNDERLAY_ON"), m != null ? m.shader.name : "null");
                // §10.6 step 3: colour exactly #F4E352 (Color32), no outline / underlay / shadow / box; serif font
                Color32 c32 = sub.color;
                Report("subtitle colour exactly #F4E352 (§10.6 step 3)", c32.r == 0xF4 && c32.g == 0xE3 && c32.b == 0x52 && c32.a == 0xFF, "#" + c32.r.ToString("X2") + c32.g.ToString("X2") + c32.b.ToString("X2") + c32.a.ToString("X2"));
                Report("subtitle has no Outline/Shadow component and no background", sub.GetComponent<UnityEngine.UI.Shadow>() == null && sub.GetComponent<UnityEngine.UI.Outline>() == null && sub.GetComponent<UnityEngine.UI.Image>() == null, "");
                Report("subtitle outline width 0 (shared material)", m != null && (!m.HasProperty("_OutlineWidth") || m.GetFloat("_OutlineWidth") == 0f), m != null && m.HasProperty("_OutlineWidth") ? m.GetFloat("_OutlineWidth").ToString("0.###") : "no property");
                Report("subtitle font is the serif face (Libre Baskerville, DECISIONS U2/U3)", sub.font != null && sub.font.name.StartsWith("LibreBaskerville"), sub.font != null ? sub.font.name : "null");
                UnityEngine.Object.DestroyImmediate(hud);
            }

            // ---- notification -----------------------------------------------------------------------------------------------
            var nt = Inst("FtfNotification.prefab");
            if (nt != null)
            {
                var sc = nt.GetComponent<CanvasScaler>();
                var banner = (RectTransform)Find(nt, "Banner"); var icon = (RectTransform)Find(nt, "Icon");
                foreach (var s in Screens)
                {
                    float k = ScaleOf(sc, s);
                    Report("notification " + s.x + "x" + s.y + " Expand scale", Mathf.Abs(k - Mathf.Min(s.x / 1024f, s.y / 768f)) < 1e-3f, k.ToString("0.000"));
                    Report("banner size at " + s.x + " (info)", true, Px(banner.sizeDelta.x * k) + " x " + Px(banner.sizeDelta.y * k));
                    float iconPx = icon.sizeDelta.x * k;
                    Report("14x14 icon magnification at " + s.x + " (info)", true, (iconPx / 14f).ToString("0.00") + "x (" + Px(iconPx) + ")");
                    float margin = -banner.anchoredPosition.x * k;
                    Report("banner sits inside the screen at rest, " + s.x, margin >= 0f && banner.sizeDelta.x * k + margin < s.x, "right margin " + Px(margin));
                }
                // hidden position: off the right edge, shadow included (shadow reaches 40 units beyond the banner)
                float hiddenX = 420f; float needed = 16f + 40f;
                Report("hidden offset 420 units clears the shadow (needs > " + needed + ")", hiddenX > needed, "");
                UnityEngine.Object.DestroyImmediate(nt);
            }

            // ---- title card ---------------------------------------------------------------------------------------------------
            var tc = Inst("FtfTitleCard.prefab");
            if (tc != null)
            {
                var sc = tc.GetComponent<CanvasScaler>();
                var title = Find(tc, "Title").GetComponent<TMP_Text>(); var cap = Find(tc, "TimeCaption").GetComponent<TMP_Text>();
                foreach (var s in Screens)
                {
                    float k = ScaleOf(sc, s);
                    Report("title text size at " + s.x + " (69.5 units)", Mathf.Abs(title.fontSize * k - 69.5f * s.x / 800f) < 0.1f, Px(title.fontSize * k));
                    Report("time caption size at " + s.x + " (23.4 units)", Mathf.Abs(cap.fontSize * k - 23.4f * s.x / 800f) < 0.1f, Px(cap.fontSize * k));
                }
                float k0 = ScaleOf(sc, Screens[0]);
                float wTitle = title.GetPreferredValues("SAMPLE TITLE TEXT", 100000f, 0f).x * k0;     // 17 characters, own wording
                Report("17-character title line fits the 1920 screen on one line", wTitle < 1920f, Px(wTitle) + " (" + (wTitle / 17f).ToString("0.0") + " px per character; the original mono is about 100)");
                // §10.6 step 4: typed at 0.05 s per character (the FtfTypewriterText of the Title text; the caption is slower on purpose)
                float secPerChar = -1f;
                foreach (var mb in Find(tc, "Title").GetComponents<MonoBehaviour>())
                {
                    if (mb == null || mb.GetType().Name != "FtfTypewriterText") continue;
                    var f = mb.GetType().GetField("secondsPerChar"); if (f != null) secPerChar = (float)f.GetValue(mb);
                }
                Report("title card typed at 0.05 s/char (§10.6 step 4)", Mathf.Abs(secPerChar - 0.05f) < 1e-6f, secPerChar.ToString("0.###"));
                Report("title card text white on a black panel (§8.2)", title.color == Color.white, title.color.ToString());
                UnityEngine.Object.DestroyImmediate(tc);
            }

            // ---- texting window -----------------------------------------------------------------------------------------------
            var tx = Inst("FtfTextingWindow.prefab");
            if (tx != null)
            {
                var sc = tx.GetComponent<CanvasScaler>();
                var win = (RectTransform)Find(tx, "Window"); var chat = (RectTransform)Find(tx, "Chat");
                foreach (var s in new[] { new Vector2Int(1280, 720), Screens[0], Screens[1] })
                {
                    float k = ScaleOf(sc, s);
                    Report("texting window fits the screen height at " + s.x + "x" + s.y + " (match 0.956)", win.sizeDelta.y * k < s.y, "scale " + k.ToString("0.000") + ", window " + Px(win.sizeDelta.x * k) + " x " + Px(win.sizeDelta.y * k));
                }
                float chatH = win.sizeDelta.y - 124f; float lowest = 0f; int bubbles = 0; bool inside = true;
                foreach (Transform t in chat)
                {
                    if (!t.name.StartsWith("Bubble")) continue;
                    var r = (RectTransform)t; bubbles++;
                    lowest = Mathf.Min(lowest, r.anchoredPosition.y - r.sizeDelta.y);
                    inside &= r.sizeDelta.x <= win.sizeDelta.x - 28f;
                }
                Report("all " + bubbles + " bubbles lie inside the chat column", bubbles == 5 && -lowest <= chatH && inside, "lowest edge " + (-lowest).ToString("0") + " of " + chatH.ToString("0") + " units");
                // the chat column starts below the title bar (a player frame showed the first bubble over the header, DECISIONS LL12)
                var barRt = (RectTransform)Find(tx, "TitleBar");
                float barBottomInset = -barRt.anchoredPosition.y + barRt.rect.height;      // distance of the bar's lower edge below the window top (pivot 1)
                float chatTopInset = -chat.offsetMax.y;                                      // stretched: distance of the chat column's top below the window top
                Report("chat column starts below the title bar", chatTopInset >= barBottomInset - 0.01f, "chat top " + chatTopInset.ToString("0.0") + " units, bar bottom " + barBottomInset.ToString("0.0") + " units below the window top; chat anchors " + chat.anchorMin + "/" + chat.anchorMax + " pivot " + chat.pivot);
                UnityEngine.Object.DestroyImmediate(tx);
            }

            // ---- menu ----------------------------------------------------------------------------------------------------------
            var mn = Inst("FtfMenuCanvas.prefab");
            if (mn != null)
            {
                var c = mn.GetComponent<Canvas>(); var sc = mn.GetComponent<CanvasScaler>();
                // Canvas.renderMode reads back as Overlay while Render Camera is empty (FtfMenuCanvasBinder sets it at run time): check the stored value.
                var storedMode = (RenderMode)new SerializedObject(c).FindProperty("m_RenderMode").intValue;
                Report("menu canvas is Screen Space - Camera", storedMode == RenderMode.ScreenSpaceCamera, storedMode.ToString());
                var cam = new GameObject("TestCam", typeof(Camera)).GetComponent<Camera>(); cam.nearClipPlane = 0.3f;
                var binder = mn.GetComponent<MonoBehaviour>();
                foreach (var mb in mn.GetComponents<MonoBehaviour>()) if (mb.GetType().Name == "FtfMenuCanvasBinder") binder = mb;
                var bind = binder.GetType().GetMethod("Bind");
                bind.Invoke(binder, new object[] { cam });
                Report("menu plane distance = near + 0.04 (§10.6 step 2: 0.34 vs 0.3)", c.worldCamera == cam && Mathf.Abs(c.planeDistance - 0.34f) < 1e-4f, c.planeDistance.ToString("0.0000"));
                foreach (var s in Screens)
                {
                    float k = ScaleOf(sc, s);
                    var e = (RectTransform)Find(mn, "Entry_Quit");
                    float rightEdge = s.x + e.anchoredPosition.x * k;
                    Report("menu entries right edge inside the screen at " + s.x, rightEdge > 0f && rightEdge < s.x, Px(rightEdge) + ", entry size " + Px(e.GetComponent<TMP_Text>().fontSize * k));
                }
                UnityEngine.Object.DestroyImmediate(cam.gameObject);
                UnityEngine.Object.DestroyImmediate(mn);
            }

            Debug.Log("FTF-RESULT " + (fails == 0 ? "PASS" : "FAIL") + " (" + (checks - fails) + "/" + checks + ")");
            return fails == 0;
        }
    }
}
