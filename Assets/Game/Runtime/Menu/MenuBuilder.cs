// MenuBuilder.cs  -  builds every menu object from code (Phase C menus, PLAN C5; TEAM_BRIEF: UI built from code, no hand edits).
// Called by the generator step GameAssembler.Menus (edit mode, saved in the scene) and by the batch test MenuTests (temp scene).
// Uses only runtime APIs, so it lives in the Game assembly; editor-only parts (prefab instances, asset loading) are passed in.
// Canvases: 800 x 450 Expand (GameUi.ScreenReference, DECISIONS C-46) = the FtfLook HUD units (§8.2 "Canvas setup") at 16:9, the same
// 800-wide canvas at 4:3 / 5:4, and height-limited on ultra-wide screens; the subtitle preview keeps the FtfLook HUD scaler (800 x 600
// match width) so it sits exactly where the HUD subtitle will be:
//   MainMenuCanvas     Screen Space - Camera on the Menu rig, plane near + 0.04 (FtfMenuCanvasBinder): smeared with the picture
//                      (§10.6 step 2, U9). Wordmark top right in the U9 red, entries right-aligned Inter Bold 26 off-white 0.86.
//   MenuOverlay        Screen Space - Overlay, sort 200: flat black panel at 70 % on the right 45 % with the option pages, load,
//                      extras and pause pages, crisp (proposed DECISIONS row "options as overlay", RM C.5).
//   MenuCards          Overlay, sort 210: black first-launch cards (VT323 headings, Inter body, RM C.1) and the death card.
//   MenuSubtitlePreview Overlay, sort 215: one line in the real subtitle style at the subtitle's place.
//   MenuDialog         Overlay, sort 220: confirmation box.
//   MenuCalibration    Screen Space - Camera on the ACTIVE rig: black + three dark marks, drawn through the look (RM C.1 step 3).
// Our own wording (MenuTexts); no FtF text, logo or font (rule 5).
using System.Collections.Generic;
using TMPro;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace Game
{
    public sealed class MenuBuildAssets
    {
        public TMP_FontAsset interBold, interMedium, interRegular, serif, mono;
        public GameRoot game;
        public FtfRigSwitcher switcher;
        public FtfViewpointRig menuRig, walkingRig;
        public FtfTitleCard loadingCard;              // FtfLook title-card prefab instance (made by the editor step)
        public bool createEventSystem = true;
        public bool createMic = true;
    }

    public static class MenuBuilder
    {
        public const string RootName = "Menus";
        public static readonly Color OffWhite = new Color(0.86f, 0.86f, 0.86f, 1f);   // RM C.2
        public static readonly Color Grey = new Color(0.55f, 0.55f, 0.55f, 1f);
        public static readonly Color WordmarkRed = new Color(0.86f, 0.27f, 0.36f, 1f); // U9 (FtfUiBuilder menu title red)
        public const float PanelAlpha = 0.7f, PanelLeft = 0.55f;                      // flat 70 % black on the right 45 % (RM C.5)
        public const float MainEntrySize = 26f, MainSubSize = 13f, WordmarkSize = 54f, VersionSize = 10f;   // canvas units (RM C.2)
        public const float RowSize = 11f, RowHeight = 20f, PauseSize = 20f;
        // FR-375: one set of greys, one line weight and one left edge for every panel page
        public static readonly Color ValueGrey = new Color(0.68f, 0.68f, 0.68f, 1f), HeadingGrey = new Color(0.62f, 0.62f, 0.62f, 1f);
        public static readonly Color Hairline = new Color(1f, 1f, 1f, 0.16f), Band = new Color(1f, 1f, 1f, 0.075f);
        public const float LoadingCardSize = 52f;                                      // FtfLook's title cards keep 69.5 (§8.2)
        public const float PageTitleSize = 19f, SaveRowHeight = 50f, SavePicW = 71f, SavePicH = 40f;
        /// <summary>A resting entry of the main menu. The menu's gain of 1.36 (§4.1) turns RM C.2's 0.86 into full white, the same as the focused
        /// entry: 0.6 x 1.36 = 0.82 is what the 0.86 was meant to look like (FR-375).</summary>
        public static readonly Color MainRest = new Color(0.6f, 0.6f, 0.6f, 1f);
        /// <summary>A big entry that is not focused, on the overlay panel (crisp, no gain): the focused one is white.</summary>
        public static readonly Color PauseRest = new Color(0.64f, 0.64f, 0.64f, 1f);
        /// <summary>Dark marks of the brightness card (sRGB 8-bit values; x1.36 menu / x1.3 walking gain and the user multiplier act on them).</summary>
        public static readonly int[] CalibrationMarks = { 2, 5, 10 };

        static MenuBuildAssets A;

        // ================================================================================================================ helpers
        static RectTransform Rect(string name, Transform parent)
        {
            var go = new GameObject(name, typeof(RectTransform));
            go.transform.SetParent(parent, false);
            return (RectTransform)go.transform;
        }

        static void Stretch(RectTransform r, float l = 0, float b = 0, float rt = 0, float t = 0)
        {
            r.anchorMin = Vector2.zero; r.anchorMax = Vector2.one; r.pivot = new Vector2(0.5f, 0.5f);
            r.offsetMin = new Vector2(l, b); r.offsetMax = new Vector2(-rt, -t);
        }

        static void Anchor(RectTransform r, Vector2 anchor, Vector2 pivot, Vector2 pos, Vector2 size)
        {
            r.anchorMin = r.anchorMax = anchor; r.pivot = pivot; r.anchoredPosition = pos; r.sizeDelta = size;
        }

        /// <summary>Row anchored to the top of its content, full width.</summary>
        static void TopRow(RectTransform r, float height)
        {
            r.anchorMin = new Vector2(0f, 1f); r.anchorMax = new Vector2(1f, 1f); r.pivot = new Vector2(0.5f, 1f);
            r.anchoredPosition = Vector2.zero; r.sizeDelta = new Vector2(0f, height);
        }

        static Image Img(RectTransform r, Color c)
        {
            r.gameObject.AddComponent<CanvasRenderer>();
            var i = r.gameObject.AddComponent<Image>(); i.color = c; i.raycastTarget = false;
            return i;
        }

        static TextMeshProUGUI Txt(RectTransform r, string text, TMP_FontAsset font, float size, Color color, TextAlignmentOptions align, bool wrap = false)
        {
            var t = r.gameObject.AddComponent<TextMeshProUGUI>();
            if (font != null) { t.font = font; t.fontSharedMaterial = font.material; }
            t.fontSize = size; t.enableAutoSizing = false;
            t.color = color; t.alignment = align;
            t.textWrappingMode = wrap ? TextWrappingModes.Normal : TextWrappingModes.NoWrap;
            t.overflowMode = TextOverflowModes.Overflow;
            t.raycastTarget = false; t.richText = false;
            t.text = text;
            return t;
        }

        /// <summary>One thin line across `parent`, `y` units from its top (from = 1) or bottom (from = 0).</summary>
        static void Line(Transform parent, float from, float y, float left, float right)
        {
            var r = Rect("Line", parent);
            r.anchorMin = new Vector2(0f, from); r.anchorMax = new Vector2(1f, from); r.pivot = new Vector2(0.5f, 0.5f);
            r.offsetMin = new Vector2(left, y - 0.3f); r.offsetMax = new Vector2(-right, y + 0.3f);
            Img(r, Hairline);
        }

        static Canvas MakeCanvas(Transform parent, string name, RenderMode mode, int sortingOrder, out GameObject go, bool hudUnits = false)
        {
            go = new GameObject(name, typeof(RectTransform));
            go.transform.SetParent(parent, false);
            var c = go.AddComponent<Canvas>();
            c.renderMode = mode; c.sortingOrder = sortingOrder; c.pixelPerfect = false;
            var s = go.AddComponent<CanvasScaler>();
            if (hudUnits)
            {
                s.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
                s.referenceResolution = FtfUiStyle.HudReference;                   // 800 x 600, match width (§8.2): the FtfLook HUD's own scaler
                s.screenMatchMode = CanvasScaler.ScreenMatchMode.MatchWidthOrHeight;
                s.matchWidthOrHeight = FtfUiStyle.HudMatch;
            }
            else GameUi.ConfigureScaler(s);                                        // 800 x 450 Expand (C-46)
            go.AddComponent<GraphicRaycaster>();
            return c;
        }

        static MenuPage MakePage(Transform parent, string id, int layer, List<MenuPage> pages)
        {
            var r = Rect("Page_" + id, parent); Stretch(r);
            var p = r.gameObject.AddComponent<MenuPage>();
            p.pageId = id; p.layer = layer; p.content = r;
            pages.Add(p);
            r.gameObject.SetActive(false);
            return p;
        }

        /// <summary>Panel page: title + clipped viewport + content (scrolls to the focused row).</summary>
        static MenuPage PanelPage(Transform panel, string id, string title, List<MenuPage> pages)
        {
            var p = MakePage(panel, id, 1, pages);
            var tr = Rect("Title", p.transform);
            tr.anchorMin = new Vector2(0f, 1f); tr.anchorMax = new Vector2(1f, 1f); tr.pivot = new Vector2(0f, 1f);
            tr.anchoredPosition = new Vector2(24f, -20f); tr.sizeDelta = new Vector2(-48f, 26f);
            p.title = Txt(tr, title, A.interBold, PageTitleSize, Color.white, TextAlignmentOptions.Left);
            Line(p.transform, 1f, -54f, 24f, 24f);
            var vp = Rect("Viewport", p.transform); Stretch(vp, 14f, 36f, 14f, 62f);
            vp.gameObject.AddComponent<RectMask2D>();
            var content = Rect("Content", vp); TopRow(content, 0f);
            p.viewport = vp; p.content = content; p.firstRowY = 0f; p.spacing = 1f;
            return p;
        }

        static MenuRow NewItem(MenuPage page, string id, MenuRowKind kind, float height)
        {
            var r = Rect("Row_" + id, page.content); TopRow(r, height);
            var hit = r.gameObject.AddComponent<MenuHitArea>(); hit.raycastTarget = kind != MenuRowKind.Text;
            var it = r.gameObject.AddComponent<MenuRow>();
            it.id = id; it.kind = kind; it.height = height; it.normalColor = OffWhite; it.focusColor = Color.white;
            page.items.Add(it);
            return it;
        }

        /// <summary>A save's picture (320 x 180 file) on a dark plate with a hair of light around it, left in its row. The plate alone stands
        /// for a save without a picture.</summary>
        public static RawImage SavePicture(Transform row, Vector2 at)
        {
            var plate = Rect("PicturePlate", row);
            Anchor(plate, new Vector2(0f, 0.5f), new Vector2(0f, 0.5f), at, new Vector2(SavePicW, SavePicH));
            Img(plate, new Color(1f, 1f, 1f, 0.13f));
            var back = Rect("Back", plate); Stretch(back, 0.5f, 0.5f, 0.5f, 0.5f); Img(back, new Color(0.055f, 0.06f, 0.07f, 1f));
            var pic = Rect("Picture", plate); Stretch(pic, 0.5f, 0.5f, 0.5f, 0.5f);
            pic.gameObject.AddComponent<CanvasRenderer>();
            var raw = pic.gameObject.AddComponent<RawImage>(); raw.raycastTarget = false; raw.enabled = false;
            return raw;
        }

        static void FocusMark(MenuRow it)
        {
            var b = Rect("Band", it.transform); Stretch(b);
            var bi = Img(b, Band); bi.enabled = false;
            it.focusBand = bi;
            var m = Rect("Focus", it.transform);
            m.anchorMin = new Vector2(0f, 0.5f); m.anchorMax = new Vector2(0f, 0.5f); m.pivot = new Vector2(0f, 0.5f);
            m.anchoredPosition = new Vector2(0f, 0f); m.sizeDelta = new Vector2(2f, it.height - 6f);
            var img = Img(m, WordmarkRed); img.enabled = false;
            it.focusMark = img;
        }

        /// <summary>Option row: label left, value right; sliders get a thin bar left of the number.</summary>
        static MenuRow OptionRow(MenuPage page, string id, string label, MenuRowKind kind, float min = 0f, float max = 1f, float step = 1f, string[] choices = null)
        {
            var it = NewItem(page, id, kind, RowHeight);
            it.min = min; it.max = max; it.step = step; if (choices != null) it.choices = choices;
            FocusMark(it);
            var lr = Rect("Label", it.transform); Stretch(lr, 10f, 0f, 152f, 0f);
            it.label = Txt(lr, label, A.interRegular, RowSize, OffWhite, TextAlignmentOptions.Left);
            it.fitText = true; it.minHeight = RowHeight;                               // wraps and grows instead of overlapping (C-47)
            it.labelRightInset = kind == MenuRowKind.Slider ? 152f : 8f;
            it.valueColor = ValueGrey;
            if (kind == MenuRowKind.Button) return it;
            var vr = Rect("Value", it.transform);
            if (kind == MenuRowKind.Slider)
            {
                vr.anchorMin = new Vector2(1f, 0f); vr.anchorMax = new Vector2(1f, 1f); vr.pivot = new Vector2(1f, 0.5f);
                vr.anchoredPosition = new Vector2(-MenuRow.ChevronRoom, 0f); vr.sizeDelta = new Vector2(48f, 0f);
                var bar = Rect("Bar", it.transform);
                bar.anchorMin = bar.anchorMax = new Vector2(1f, 0.5f); bar.pivot = new Vector2(1f, 0.5f);
                bar.anchoredPosition = new Vector2(-68f, 0f); bar.sizeDelta = new Vector2(76f, 2f);
                Img(bar, new Color(1f, 1f, 1f, 0.24f));
                var fill = Rect("Fill", bar);
                fill.anchorMin = Vector2.zero; fill.anchorMax = new Vector2(0.5f, 1f); fill.pivot = new Vector2(0f, 0.5f); fill.offsetMin = fill.offsetMax = Vector2.zero;
                Img(fill, new Color(1f, 1f, 1f, 0.85f));
                var knob = Rect("Knob", fill);                                          // where the value stands: a dark set-off, then the knob
                knob.anchorMin = knob.anchorMax = new Vector2(1f, 0.5f); knob.pivot = new Vector2(0.5f, 0.5f); knob.anchoredPosition = Vector2.zero; knob.sizeDelta = new Vector2(5.5f, 11f);
                Img(knob, new Color(0.06f, 0.06f, 0.06f, 1f));
                var kn = Rect("Face", knob); Stretch(kn, 1.25f, 1.25f, 1.25f, 1.25f); Img(kn, Color.white);
                it.bar = bar; it.barFill = fill;
            }
            else
            {
                vr.anchorMin = new Vector2(1f, 0f); vr.anchorMax = new Vector2(1f, 1f); vr.pivot = new Vector2(1f, 0.5f);
                vr.anchoredPosition = new Vector2(-MenuRow.ChevronRoom, 0f); vr.sizeDelta = new Vector2(116f, 0f);
                if (kind == MenuRowKind.Choice) { it.chevronLeft = Chevron(vr, 0f, "<"); it.chevronRight = Chevron(vr, 1f, ">"); }
            }
            it.value = Txt(vr, "", A.interRegular, RowSize, ValueGrey, TextAlignmentOptions.Right);
            return it;
        }

        /// <summary>"&lt;" / "&gt;" just outside the value's rect, which is as wide as its text (MenuRow.Fit). Shown on the focused row only.</summary>
        static Graphic Chevron(RectTransform value, float side, string s)
        {
            var r = Rect(side < 0.5f ? "Previous" : "Next", value);
            Anchor(r, new Vector2(side, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(side < 0.5f ? -7f : 7f, 0f), new Vector2(10f, 15f));
            var t = Txt(r, s, A.interMedium, RowSize, Color.white, TextAlignmentOptions.Center);
            t.enabled = false;
            return t;
        }

        static MenuRow SettingRow(MenuPage page, MenuSettingDef d)
        {
            return OptionRow(page, d.id, d.label, d.kind, d.min, d.max, d.step, d.choices);
        }

        static MenuRow ButtonRow(MenuPage page, string id, string label) { return OptionRow(page, id, label, MenuRowKind.Button); }

        static MenuRow TextRow(MenuPage page, string id, string text, float height, float size, Color color, TMP_FontAsset font = null, float minHeight = -1f,
                               TextAlignmentOptions align = TextAlignmentOptions.TopLeft)
        {
            var it = NewItem(page, id, MenuRowKind.Text, height);
            var lr = Rect("Label", it.transform); Stretch(lr, 10f, 0f, 8f, 0f);
            it.label = Txt(lr, text, font ?? A.interRegular, size, color, align, true);
            it.normalColor = it.focusColor = color;
            it.fitText = true; it.minHeight = minHeight >= 0f ? minHeight : height;          // grows with its text (C-47)
            return it;
        }

        /// <summary>Centred button (cards, dialog, death card).</summary>
        static MenuRow CentreButton(MenuPage page, string id, string label, float size = 14f)
        {
            var it = NewItem(page, id, MenuRowKind.Button, size + 10f);
            var lr = Rect("Label", it.transform); Stretch(lr);
            it.normalColor = PauseRest;                                             // the focused one is the white one
            it.label = Txt(lr, label, A.interBold, size, PauseRest, TextAlignmentOptions.Center);
            return it;
        }

        // ================================================================================================================ build
        public static MenuController Build(Transform parent, MenuBuildAssets assets)
        {
            A = assets;
            var pages = new List<MenuPage>();
            var root = new GameObject(RootName);
            root.transform.SetParent(parent, false);
            var fade = root.AddComponent<FtfScreenFade>();
            var applier = root.AddComponent<MenuSettingsApplier>();
            applier.subtitleSerif = A.serif; applier.subtitleSans = A.interMedium;
            var mc = root.AddComponent<MenuController>();
            mc.game = A.game; mc.switcher = A.switcher; mc.menuRig = A.menuRig; mc.walkingRig = A.walkingRig;
            mc.fade = fade; mc.applier = applier; mc.subtitleSerif = A.serif; mc.subtitleSans = A.interMedium;
            mc.loadingCard = A.loadingCard;
            if (A.loadingCard != null)
            {
                A.loadingCard.transform.SetParent(root.transform, false);
                // date and place stay on one line each: a long one makes the whole card smaller instead of breaking "21:40" off (FR-375)
                var ct = A.loadingCard.title != null ? A.loadingCard.title.text : null;
                if (ct != null)
                {
                    ct.textWrappingMode = TextWrappingModes.NoWrap; ct.richText = true;
                    ct.enableAutoSizing = true; ct.fontSizeMax = LoadingCardSize; ct.fontSizeMin = 14f;
                    ct.lineSpacing = 12f;
                }
            }

            BuildMain(root.transform, mc, pages);
            BuildOverlay(root.transform, mc, pages);
            BuildCards(root.transform, mc, pages);
            BuildPreview(root.transform, mc);
            BuildDialog(root.transform, mc, pages);
            BuildCalibration(root.transform, mc);
            BuildMic(root.transform, mc, applier, pages);
            if (A.createEventSystem && Object.FindFirstObjectByType<EventSystem>(FindObjectsInactive.Include) == null)
            {
                var es = new GameObject("EventSystem");
                es.transform.SetParent(root.transform, false);
                es.AddComponent<EventSystem>();
                es.AddComponent<UnityEngine.InputSystem.UI.InputSystemUIInputModule>();   // actions re-pointed to GameInput at run time (MenuController.Awake)
            }
            mc.pages = pages;
            A = null;
            return mc;
        }

        // ---- main menu: camera canvas on the Menu rig (RM C.2) ---------------------------------------------------------------------
        static void BuildMain(Transform root, MenuController mc, List<MenuPage> pages)
        {
            GameObject go;
            var canvas = MakeCanvas(root, "MainMenuCanvas", RenderMode.ScreenSpaceCamera, 0, out go);
            var binder = go.AddComponent<FtfMenuCanvasBinder>();
            binder.bindMainCameraOnStart = false;
            var cam = A.menuRig != null ? A.menuRig.GetComponent<Camera>() : null;
            if (cam != null) binder.Bind(cam);
            var group = go.AddComponent<CanvasGroup>();
            mc.mainCanvas = canvas; mc.mainGroup = group;

            var wm = Rect("Wordmark", go.transform);
            Anchor(wm, new Vector2(1f, 1f), new Vector2(1f, 1f), new Vector2(-56f, -34f), new Vector2(520f, 70f));
            var wt = Txt(wm, MenuTexts.WorkingTitle, A.interBold, WordmarkSize, WordmarkRed, TextAlignmentOptions.Right);
            wt.characterSpacing = 8f;
            mc.wordmark = wt;

            var ver = Rect("Version", go.transform);
            Anchor(ver, Vector2.zero, Vector2.zero, new Vector2(14f, 10f), new Vector2(200f, 14f));
            mc.versionLabel = Txt(ver, "v", A.interRegular, VersionSize, Grey, TextAlignmentOptions.BottomLeft);

            var p = MakePage(go.transform, "main", 0, pages);
            var pr = (RectTransform)p.transform;
            Anchor(pr, new Vector2(1f, 0.5f), new Vector2(1f, 1f), new Vector2(-60f, 52f), new Vector2(320f, 280f));
            p.content = pr; p.firstRowY = 0f; p.spacing = 2f;
            string[,] entries = { { "continue", "Continue" }, { "newgame", "New Game" }, { "load", "Load" }, { "options", "Options" }, { "extras", "Extras" }, { "quit", "Quit" } };
            for (int i = 0; i < entries.GetLength(0); i++)
            {
                string id = entries[i, 0];
                bool sub = id == "continue";
                var it = NewItem(p, id, MenuRowKind.Button, sub ? 58f : 34f);
                it.nudge = new Vector2(-4f, 0f);                                   // focused: white and 4 units left (RM C.2)
                it.normalColor = MainRest;
                var lr = Rect("Label", it.transform);
                lr.anchorMin = new Vector2(0f, 1f); lr.anchorMax = new Vector2(1f, 1f); lr.pivot = new Vector2(1f, 1f);
                lr.anchoredPosition = Vector2.zero; lr.sizeDelta = new Vector2(0f, 34f);
                it.label = Txt(lr, entries[i, 1], A.interBold, MainEntrySize, MainRest, TextAlignmentOptions.Right);
                if (sub)
                {
                    var sr = Rect("SubLine", it.transform);
                    sr.anchorMin = new Vector2(0f, 1f); sr.anchorMax = new Vector2(1f, 1f); sr.pivot = new Vector2(1f, 1f);
                    sr.anchoredPosition = new Vector2(0f, -35f); sr.sizeDelta = new Vector2(0f, 22f);   // fits the Japanese fallback line ("·", place names)
                    it.subLine = Txt(sr, "", A.interMedium, MainSubSize, Grey, TextAlignmentOptions.Right);
                    it.subLine.overflowMode = TextOverflowModes.Ellipsis;                  // a long place name ends in "..." (UI stress test)
                }
            }
        }

        // ---- options / load / extras / pause: overlay panel (RM C.5, C.6) ----------------------------------------------------------
        static void BuildOverlay(Transform root, MenuController mc, List<MenuPage> pages)
        {
            GameObject go;
            var canvas = MakeCanvas(root, "MenuOverlay", RenderMode.ScreenSpaceOverlay, 200, out go);
            mc.overlayCanvas = canvas;
            var panel = Rect("Panel", go.transform);
            panel.anchorMin = new Vector2(PanelLeft, 0f); panel.anchorMax = Vector2.one; panel.offsetMin = panel.offsetMax = Vector2.zero;
            Img(panel, new Color(0f, 0f, 0f, PanelAlpha));                            // flat, uniform: no gradient, no blur (RM C.7)
            mc.panel = panel.gameObject;
            var hint = Rect("Hint", panel);
            hint.anchorMin = new Vector2(0f, 0f); hint.anchorMax = new Vector2(1f, 0f); hint.pivot = new Vector2(0f, 0f);
            hint.anchoredPosition = new Vector2(24f, 11f); hint.sizeDelta = new Vector2(-36f, 14f);
            mc.hintText = Txt(hint, MenuTexts.NavHint(false), A.interRegular, 9f, Grey, TextAlignmentOptions.Left);
            mc.hintText.richText = true;                                               // the key in a lighter grey than what it does
            Line(panel, 0f, 31f, 24f, 24f);

            // options root
            var opt = PanelPage(panel, "options", "Options", pages);
            for (int i = 0; i < MenuSettingsTable.Pages.Length; i++) ButtonRow(opt, MenuSettingsTable.Pages[i], MenuSettingsTable.PageTitles[i]);
            ButtonRow(opt, "back", "Back");

            // the six option pages
            for (int i = 0; i < MenuSettingsTable.Pages.Length; i++)
            {
                string pid = MenuSettingsTable.Pages[i];
                var p = PanelPage(panel, pid, MenuSettingsTable.PageTitles[i], pages);
                foreach (var d in MenuSettingsTable.ForPage(pid)) SettingRow(p, d);
                if (pid == MenuSettingsTable.Display) ButtonRow(p, "calibrate", "Calibrate brightness...");
                if (pid == MenuSettingsTable.Controls)
                {
                    // section heading: 8 units of air above, sitting on the rows it heads (it read as part of the group above)
                    TextRow(p, "keys_heading", "Keys", RowHeight + 10f, RowSize, HeadingGrey, A.interBold, -1f, TextAlignmentOptions.BottomLeft);
                    foreach (var rd in MenuSettingsTable.Rebinds) OptionRow(p, rd.id, rd.label, MenuRowKind.Rebind);
                    ButtonRow(p, "reset_bindings", "Reset all keys");
                }
                ButtonRow(p, "reset_page", "Reset to defaults");
                ButtonRow(p, "back", "Back");
            }

            // load page: autosave, previous autosave, slots 1-3 in one list, newest first (RM C.4)
            var load = PanelPage(panel, "load", "Load", pages);
            for (int i = 0; i < 5; i++)
            {
                var it = NewItem(load, "save_" + i, MenuRowKind.Choice, SaveRowHeight);
                it.choices = new[] { "Load", "Delete" };
                FocusMark(it);
                it.picture = SavePicture(it.transform, new Vector2(10f, 0f));               // what the player saw when it was saved (FR-376)
                const float tx = 10f + SavePicW + 12f;
                var lr = Rect("Label", it.transform);
                lr.anchorMin = new Vector2(0f, 1f); lr.anchorMax = new Vector2(1f, 1f); lr.pivot = new Vector2(0f, 1f);
                lr.anchoredPosition = new Vector2(tx, -3f); lr.sizeDelta = new Vector2(-tx - 86f, 17f);
                it.label = Txt(lr, "", A.interMedium, 11.5f, OffWhite, TextAlignmentOptions.Left);
                it.label.overflowMode = TextOverflowModes.Ellipsis;
                var sr = Rect("SubLine", it.transform);
                sr.anchorMin = new Vector2(0f, 1f); sr.anchorMax = new Vector2(1f, 1f); sr.pivot = new Vector2(0f, 1f);
                sr.anchoredPosition = new Vector2(tx, -19f); sr.sizeDelta = new Vector2(-tx - 8f, 14f);   // the Japanese fallback's line height (1.45 em) fits
                it.subLine = Txt(sr, "", A.interRegular, 9f, ValueGrey, TextAlignmentOptions.Left);
                it.subLine.overflowMode = TextOverflowModes.Ellipsis;
                var xr = Rect("ExtraLine", it.transform);
                xr.anchorMin = new Vector2(0f, 1f); xr.anchorMax = new Vector2(1f, 1f); xr.pivot = new Vector2(0f, 1f);
                xr.anchoredPosition = new Vector2(tx, -33f); xr.sizeDelta = new Vector2(-tx - 8f, 14f);
                it.extraLine = Txt(xr, "", A.interRegular, 8.5f, Grey, TextAlignmentOptions.Left);
                it.extraLine.overflowMode = TextOverflowModes.Ellipsis;
                var vr = Rect("Value", it.transform);
                vr.anchorMin = new Vector2(1f, 1f); vr.anchorMax = new Vector2(1f, 1f); vr.pivot = new Vector2(1f, 1f);
                vr.anchoredPosition = new Vector2(-8f, -3f); vr.sizeDelta = new Vector2(74f, 17f);
                it.value = Txt(vr, "Load", A.interRegular, RowSize, ValueGrey, TextAlignmentOptions.Right);
                it.valueColor = ValueGrey;
            }
            ButtonRow(load, "back", "Back");

            var extras = PanelPage(panel, "extras", "Extras", pages);
            ButtonRow(extras, "credits", "Credits");
            ButtonRow(extras, "notices", "Notices");
            ButtonRow(extras, "back", "Back");

            var credits = PanelPage(panel, "credits", MenuTexts.CreditsHeading, pages);
            TextRow(credits, "body", MenuTexts.CreditsFallback, 300f, 10f, OffWhite, null, RowHeight).label.lineSpacing = 8f;
            ButtonRow(credits, "back", "Back");

            var notices = PanelPage(panel, "notices", MenuTexts.NoticesHeading, pages);
            TextRow(notices, "body", MenuTexts.NoticeBody, 300f, 10f, OffWhite, null, RowHeight).label.lineSpacing = 8f;
            ButtonRow(notices, "back", "Back");

            // pause (RM C.6): Inter Bold 20, left-aligned in the panel; "Last saved" line under the items
            var pause = PanelPage(panel, "pause", "Paused", pages);
            string[,] pi = { { "resume", "Resume" }, { "options", "Options" }, { "controls", "Controls" }, { "load", "Load" }, { "title", "Return to title" }, { "quit", "Quit game" } };
            for (int i = 0; i < pi.GetLength(0); i++)
            {
                var it = NewItem(pause, pi[i, 0], MenuRowKind.Button, 30f);
                it.nudge = new Vector2(4f, 0f);
                it.normalColor = PauseRest;
                var lr = Rect("Label", it.transform); Stretch(lr, 10f, 0f, 8f, 0f);
                it.label = Txt(lr, pi[i, 1], A.interBold, PauseSize, PauseRest, TextAlignmentOptions.Left);
            }
            // a little air between the entries and the line under them (the text sits at the bottom of its row)
            var ls = TextRow(pause, "lastsaved", "", 44f, 10f, Grey, null, -1f, TextAlignmentOptions.BottomLeft);
            mc.lastSavedText = ls.label;
        }

        // ---- first-launch cards and the death card (RM C.1, C.3) -------------------------------------------------------------------
        /// <summary>`column`: a card one reads (the notice): heading, text, row and button share one left edge, and the text is one column.</summary>
        static MenuPage CardPage(Transform parent, string id, string heading, string body, float bodyHeight, List<MenuPage> pages, bool lowerThird = false, bool column = false)
        {
            float w = column ? 440f : 520f;
            var p = MakePage(parent, id, 2, pages);
            var pr = (RectTransform)p.transform;
            float total = 46f + bodyHeight + 120f;
            if (lowerThird) Anchor(pr, new Vector2(0.5f, 0f), new Vector2(0.5f, 0f), new Vector2(0f, 24f), new Vector2(w, total));
            else Anchor(pr, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(w, total));
            var h = Rect("Heading", pr);
            h.anchorMin = new Vector2(0f, 1f); h.anchorMax = new Vector2(1f, 1f); h.pivot = new Vector2(0.5f, 1f);
            h.anchoredPosition = Vector2.zero; h.sizeDelta = new Vector2(0f, 40f);
            var ht = Txt(h, heading, A.mono, 34f, Color.white, column ? TextAlignmentOptions.Left : TextAlignmentOptions.Center);
            ht.characterSpacing = FtfUiStyle.TitleCharacterSpacing;
            p.title = ht;
            var b = Rect("Body", pr);
            b.anchorMin = new Vector2(0f, 1f); b.anchorMax = new Vector2(1f, 1f); b.pivot = new Vector2(0.5f, 1f);
            b.anchoredPosition = new Vector2(0f, -46f); b.sizeDelta = new Vector2(0f, bodyHeight);
            var bt = Txt(b, body, A.interRegular, 11.5f, OffWhite, column ? TextAlignmentOptions.TopLeft : TextAlignmentOptions.Top, true);
            bt.lineSpacing = column ? 14f : 8f; bt.paragraphSpacing = 0f;
            var c = Rect("Rows", pr);
            c.anchorMin = new Vector2(0.5f, 1f); c.anchorMax = new Vector2(0.5f, 1f); c.pivot = new Vector2(0.5f, 1f);
            c.anchoredPosition = new Vector2(0f, -(46f + bodyHeight + 10f)); c.sizeDelta = new Vector2(column ? w + 20f : 360f, 110f);          // a row's text starts 10 inside its band
            p.content = c; p.firstRowY = 0f; p.spacing = 6f;
            // body at its real height, rows below it, card around both (C-48): the built heights are only the first guess
            p.fitBody = bt; p.fitFrame = pr; p.fitBodyTop = 50f; p.fitGap = 16f; p.fitBottom = 0f;
            return p;
        }

        static void BuildCards(Transform root, MenuController mc, List<MenuPage> pages)
        {
            GameObject go;
            var canvas = MakeCanvas(root, "MenuCards", RenderMode.ScreenSpaceOverlay, 210, out go);
            mc.cardCanvas = canvas;
            var black = Rect("Black", go.transform); Stretch(black);
            var bi = Img(black, Color.black); bi.raycastTarget = true;            // blocks clicks to the world behind
            mc.cardBlack = bi;

            var n = CardPage(go.transform, "fl_notice", MenuTexts.NoticeHeading, MenuTexts.NoticeCard, 236f, pages, false, true);
            SettingRow(n, MenuSettingsTable.Find("reduceScreenEffects"));         // before the menu picture that flickers is on the screen (R2P-9)
            var go_ = CentreButton(n, "continue", "Continue"); go_.label.alignment = TextAlignmentOptions.Left; go_.label.rectTransform.offsetMin = new Vector2(10f, 0f);

            var b = CardPage(go.transform, "fl_brightness", MenuTexts.BrightnessHeading, MenuTexts.BrightnessBody, 20f, pages, true);
            SettingRow(b, MenuSettingsTable.Find("brightness"));
            CentreButton(b, "continue", "Continue");

            var s = CardPage(go.transform, "fl_subtitles", MenuTexts.SubtitlesHeading, MenuTexts.SubtitlesBody, 20f, pages);
            SettingRow(s, MenuSettingsTable.Find("subtitles"));
            SettingRow(s, MenuSettingsTable.Find("subtitleSize"));
            CentreButton(s, "continue", "Continue");

            var m = CardPage(go.transform, "fl_mic", MenuTexts.MicHeading, MenuTexts.MicBody, 74f, pages);
            CentreButton(m, "keepoff", "Keep off");
            CentreButton(m, "turnon", "Turn on");

            var d = CardPage(go.transform, "death", "", "", 0f, pages);
            CentreButton(d, "continue_last", "Continue from last save", 16f);
            CentreButton(d, "title", "Return to title", 16f);
        }

        // ---- subtitle preview (RM C.1 step 4, C.5): the HUD subtitle's place and style --------------------------------------------
        static void BuildPreview(Transform root, MenuController mc)
        {
            GameObject go;
            var canvas = MakeCanvas(root, "MenuSubtitlePreview", RenderMode.ScreenSpaceOverlay, 215, out go, true);
            Object.DestroyImmediate(go.GetComponent<GraphicRaycaster>());
            mc.previewCanvas = canvas;
            var boxR = Rect("MenuSubtitleBox", go.transform);
            boxR.anchorMin = boxR.anchorMax = boxR.pivot = new Vector2(0.5f, 0.5f);
            Img(boxR, new Color(0f, 0f, 0f, 0f));
            var box = boxR.gameObject.AddComponent<MenuSubtitleBox>();
            var sub = Rect("Preview", go.transform);
            sub.anchorMin = new Vector2(0f, 0f); sub.anchorMax = new Vector2(1f, 0f); sub.pivot = new Vector2(0.5f, 0f);
            // FtfOverlayHud's subtitle rect (FtfUiBuilder: bottom 26, 56 high), 40 units taller: bottom-aligned text sits at the same
            // place, and two Extra large lines stay inside the rect (UI stress test)
            sub.anchoredPosition = new Vector2(0f, 26f); sub.sizeDelta = new Vector2(-80f, 96f);
            var t = Txt(sub, MenuTexts.SubtitlePreview, A.serif, FtfUiStyle.SubtitleSize, FtfUiStyle.SubtitleColor, TextAlignmentOptions.Bottom, true);
            box.target = t;
            mc.subtitlePreview = t; mc.previewBox = box;
        }

        // ---- confirmation dialog (RM C.4, C.6) -----------------------------------------------------------------------------------
        static void BuildDialog(Transform root, MenuController mc, List<MenuPage> pages)
        {
            GameObject go;
            var canvas = MakeCanvas(root, "MenuDialog", RenderMode.ScreenSpaceOverlay, 220, out go);
            mc.dialogCanvas = canvas;
            // full-screen, invisible click catcher under the box: a click beside the box never reaches the page below (review C1-A #8)
            var blocker = Rect("Blocker", go.transform); Stretch(blocker);
            blocker.gameObject.AddComponent<MenuHitArea>().raycastTarget = true;
            var box = Rect("Box", go.transform);
            Anchor(box, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(380f, 150f));
            // over a crisp page the box needs an edge of its own: a hair of light around it, nearly opaque black inside
            var bi = Img(box, new Color(0.17f, 0.17f, 0.18f, 1f)); bi.raycastTarget = true;
            var inner = Rect("Inner", box); Stretch(inner, 0.6f, 0.6f, 0.6f, 0.6f); Img(inner, new Color(0.02f, 0.02f, 0.025f, 1f));
            var msg = Rect("Message", box);
            msg.anchorMin = new Vector2(0f, 1f); msg.anchorMax = new Vector2(1f, 1f); msg.pivot = new Vector2(0.5f, 1f);
            msg.anchoredPosition = new Vector2(0f, -22f); msg.sizeDelta = new Vector2(-56f, 70f);
            mc.confirmText = Txt(msg, "", A.interRegular, 11.5f, OffWhite, TextAlignmentOptions.Top, true);
            mc.confirmText.lineSpacing = 10f;
            var p = MakePage(box, "confirm", 3, pages);                             // stretched over the box (MakePage)
            var rows = Rect("Rows", p.transform);
            rows.anchorMin = new Vector2(0.5f, 1f); rows.anchorMax = new Vector2(0.5f, 1f); rows.pivot = new Vector2(0.5f, 1f);
            rows.anchoredPosition = new Vector2(0f, -96f); rows.sizeDelta = new Vector2(240f, 52f);
            p.content = rows; p.leftRightMoves = true; p.spacing = 2f;
            // the box grows with its message (C-48): a long question no longer runs under Yes / No
            p.fitBody = mc.confirmText; p.fitFrame = box; p.fitBodyTop = 22f; p.fitGap = 16f; p.fitBottom = 16f;
            CentreButton(p, "yes", "Yes", 13f);
            CentreButton(p, "no", "No", 13f);
            canvas.enabled = false;
        }

        // ---- brightness calibration through the look (RM C.1 step 3) ---------------------------------------------------------------
        static void BuildCalibration(Transform root, MenuController mc)
        {
            GameObject go;
            MakeCanvas(root, "MenuCalibration", RenderMode.ScreenSpaceCamera, 0, out go);
            Object.DestroyImmediate(go.GetComponent<GraphicRaycaster>());
            var binder = go.AddComponent<FtfMenuCanvasBinder>(); binder.bindMainCameraOnStart = false;
            var black = Rect("Black", go.transform); Stretch(black); Img(black, Color.black);
            for (int i = 0; i < CalibrationMarks.Length; i++)
            {
                var m = Rect("Mark_" + CalibrationMarks[i], go.transform);
                Anchor(m, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2((i - 1) * 120f, 40f), new Vector2(64f, 64f));
                float v = CalibrationMarks[i] / 255f;
                Img(m, new Color(v, v, v, 1f));
            }
            mc.calibration = go; mc.calibrationBinder = binder;
            go.SetActive(false);
        }

        // ---- microphone: the game's recorder (closed by default) and the test meter of the options page (S§8, RM C.5) -------------
        static void BuildMic(Transform root, MenuController mc, MenuSettingsApplier applier, List<MenuPage> pages)
        {
            FtfMicInput game = null;
            if (A.createMic)
            {
                game = Object.FindFirstObjectByType<FtfMicInput>(FindObjectsInactive.Include);
                if (game == null)
                {
                    var g = new GameObject("Mic"); g.transform.SetParent(root, false);
                    game = g.AddComponent<FtfMicInput>();
                    game.openOnEnable = false; game.sensitivityDb = 0f; game.minBlocks = 1;
                    game.switcher = A.switcher; game.menuRig = A.menuRig;              // suspended on the Menu rig (S§8.2 #5)
                }
            }
            applier.gameMic = game;
            var tg = new GameObject("MicTestRecorder"); tg.transform.SetParent(root, false);
            var test = tg.AddComponent<FtfMicInput>(); test.openOnEnable = false; test.minBlocks = 1;
            tg.SetActive(false);

            MenuPage micPage = null;
            foreach (var p in pages) if (p.pageId == MenuSettingsTable.Mic) micPage = p;
            if (micPage == null) return;
            var area = Rect("MicTest", micPage.transform);
            area.anchorMin = new Vector2(0f, 0f); area.anchorMax = new Vector2(1f, 0f); area.pivot = new Vector2(0.5f, 0f);
            area.anchoredPosition = new Vector2(0f, 28f); area.sizeDelta = new Vector2(-36f, 78f);
            var hint = Rect("Hint", area);
            hint.anchorMin = new Vector2(0f, 1f); hint.anchorMax = new Vector2(1f, 1f); hint.pivot = new Vector2(0f, 1f);
            hint.anchoredPosition = Vector2.zero; hint.sizeDelta = new Vector2(0f, 26f);
            Txt(hint, MenuTexts.MicPageHint, A.interRegular, 9.5f, OffWhite, TextAlignmentOptions.TopLeft, true);
            var track = Rect("Track", area);
            track.anchorMin = new Vector2(0f, 0f); track.anchorMax = new Vector2(1f, 0f); track.pivot = new Vector2(0f, 0f);
            track.anchoredPosition = new Vector2(0f, 32f); track.sizeDelta = new Vector2(-60f, 6f);
            Img(track, new Color(1f, 1f, 1f, 0.2f));
            var fill = Rect("Fill", track);
            fill.anchorMin = Vector2.zero; fill.anchorMax = new Vector2(0f, 1f); fill.pivot = new Vector2(0f, 0.5f); fill.offsetMin = fill.offsetMax = Vector2.zero;
            Img(fill, new Color(1f, 1f, 1f, FtfUiStyle.MeterFillAlpha));
            var mark = Rect("Threshold", track);
            mark.anchorMin = new Vector2(FtfUiStyle.MeterTickLevel, -0.5f); mark.anchorMax = new Vector2(FtfUiStyle.MeterTickLevel, 1.5f);
            mark.pivot = new Vector2(0.5f, 0.5f); mark.anchoredPosition = Vector2.zero; mark.sizeDelta = new Vector2(2f, 0f);
            Img(mark, Color.white);
            var flash = Rect("Hit", area);
            flash.anchorMin = flash.anchorMax = new Vector2(1f, 0f); flash.pivot = new Vector2(1f, 0f);
            flash.anchoredPosition = new Vector2(0f, 30f); flash.sizeDelta = new Vector2(10f, 10f);
            var fi = Img(flash, WordmarkRed); fi.enabled = false;
            var st = Rect("Status", area);
            st.anchorMin = new Vector2(0f, 0f); st.anchorMax = new Vector2(1f, 0f); st.pivot = new Vector2(0f, 0f);
            st.anchoredPosition = Vector2.zero; st.sizeDelta = new Vector2(0f, 24f);
            var status = Txt(st, "", A.interRegular, 9f, Grey, TextAlignmentOptions.TopLeft, true);   // two lines (long device errors)
            status.overflowMode = TextOverflowModes.Ellipsis;
            var mt = area.gameObject.AddComponent<MenuMicTest>();
            mt.testMic = test; mt.gameMic = game; mt.meterFill = fill; mt.thresholdMark = mark; mt.hitFlash = fi; mt.status = status;
            mc.micTest = mt;
            area.gameObject.SetActive(false);
            // the mic rows must not run under the test area
            var vp = micPage.viewport; if (vp != null) vp.offsetMin = new Vector2(vp.offsetMin.x, 114f);
        }
    }
}
