// GameplayBuild.cs  -  generator code of the gameplay packages (Phase C, PLAN C1 / C2 / C4), shared by the GameAssembler steps
// (GameAssembler.Player / .Interaction / .Save) and the scene-free tests (GameplayTests). Everything it makes ends up in the scene
// under GameRuntime/Gameplay; no hand edits (TEAM_BRIEF rules). UI: Screen Space - Overlay canvases (crisp, §10.6), 800 x 450
// Expand (GameUi.ScreenReference, C-46: the FtfLook HUD units at 16:9, height-limited on ultra-wide), Inter font assets of FtfLook.
// Canvas sorting orders (ours): HUD 12, inspect 35, pockets 36, save picker 50 (menus and phone pick theirs around these).
using System;
using System.Collections.Generic;
using System.IO;
using TMPro;
using UnityEditor;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

namespace Game.EditorTools
{
    public static class GameplayBuild
    {
        public const string FontDir = "Assets/FtfLook/UI/FontAssets/";
        public const string RingSpritePath = "Assets/FtfLook/UI/Sprites/FtfCrosshairRing.png";
        public const string DotSpritePath = "Assets/FtfLook/UI/Sprites/FtfCrosshairDot.png";
        public const string ItemsPath = "Assets/Game/Content/items.json";
        public const string DimShaderPath = "Assets/Game/Runtime/Interaction/Shaders/GameInspectDim.shader";
        public const string RootName = "Gameplay";
        public const int HudOrder = 12, InspectOrder = 35, PocketsOrder = 36, SavePickerOrder = 50;

        static TMP_FontAsset Font(string n) { return AssetDatabase.LoadAssetAtPath<TMP_FontAsset>(FontDir + n + " SDF.asset"); }
        public static TMP_FontAsset Regular { get { return Font("Inter-Regular"); } }
        public static TMP_FontAsset Medium { get { return Font("Inter-Medium"); } }
        public static TMP_FontAsset Bold { get { return Font("Inter-Bold"); } }
        static readonly Color Grey = new Color(0.78f, 0.78f, 0.76f, 1f);
        static readonly Color Panel = new Color(0f, 0f, 0f, 0.78f);

        // ================================================================== player (C1)

        /// <summary>Removes IwWalker (DestroyImmediate) and adds GamePlayer wired to head and walking rig; registers it on the root.</summary>
        public static GamePlayer AddPlayer(GameObject player, Transform head, FtfViewpointRig rig, GameRoot game)
        {
            float eye = 1.6f;
            foreach (var w in player.GetComponents<Iwatsuki.IwWalker>()) { eye = w.eyeHeight; UnityEngine.Object.DestroyImmediate(w); }
            var gp = player.GetComponent<GamePlayer>();
            if (gp == null) gp = player.AddComponent<GamePlayer>();
            gp.head = head; gp.walkingRig = rig; gp.eyeHeight = eye;
            var cc = player.GetComponent<CharacterController>();
            if (cc != null) { cc.height = gp.standHeight; cc.radius = gp.radius; cc.center = new Vector3(0f, gp.standHeight * 0.5f, 0f); cc.stepOffset = 0.3f; cc.slopeLimit = 45f; cc.minMoveDistance = 0f; }
            if (game != null) game.Player = gp;
            return gp;
        }

        // ================================================================== interaction (C2)

        public static Transform GameplayRoot(Transform runtimeRoot)
        {
            var t = runtimeRoot.Find(RootName);
            if (t == null) { t = new GameObject(RootName).transform; t.SetParent(runtimeRoot, false); }
            return t;
        }

        /// <summary>Interactor on the player + HUD, inspect view and pockets under `ui`; registers the Interactor on the root.</summary>
        public static Interactor AddInteraction(GameObject player, GamePlayer gp, FtfViewpointRig rig, Transform ui, GameRoot game)
        {
            var it = player.GetComponent<Interactor>();
            if (it == null) it = player.AddComponent<Interactor>();
            it.player = gp; it.eye = rig != null ? rig.transform : (gp != null ? gp.head : player.transform);
            it.itemsJson = AssetDatabase.LoadAssetAtPath<TextAsset>(ItemsPath);
            it.hud = BuildHud(ui);
            it.inspect = BuildInspect(ui);
            it.pockets = BuildPockets(ui, it);
            if (game != null) game.Interactor = it;
            return it;
        }

        // ---- uGUI helpers (own copies; the FtfUiBuilder helpers are private to FtfLook)
        static RectTransform Rect(string name, Transform parent)
        {
            var go = new GameObject(name, typeof(RectTransform));
            go.transform.SetParent(parent, false);
            return (RectTransform)go.transform;
        }
        static void Anchor(RectTransform r, Vector2 anchor, Vector2 pivot, Vector2 pos, Vector2 size)
        {
            r.anchorMin = r.anchorMax = anchor; r.pivot = pivot; r.anchoredPosition = pos; r.sizeDelta = size;
        }
        static void Stretch(RectTransform r) { r.anchorMin = Vector2.zero; r.anchorMax = Vector2.one; r.offsetMin = r.offsetMax = Vector2.zero; }
        static Image Img(RectTransform r, Sprite s, Color c)
        {
            var i = r.gameObject.AddComponent<Image>(); i.sprite = s; i.color = c; i.raycastTarget = false; return i;
        }
        static TextMeshProUGUI Txt(RectTransform r, string text, TMP_FontAsset font, float size, Color color, TextAlignmentOptions align, bool wrap = false)
        {
            var t = r.gameObject.AddComponent<TextMeshProUGUI>();
            if (font != null) { t.font = font; t.fontSharedMaterial = font.material; }
            t.fontSize = size; t.enableAutoSizing = false; t.color = color; t.alignment = align;
            t.textWrappingMode = wrap ? TextWrappingModes.Normal : TextWrappingModes.NoWrap;
            t.overflowMode = wrap ? TextOverflowModes.Overflow : TextOverflowModes.Ellipsis;
            t.raycastTarget = false; t.richText = false; t.text = text;
            return t;
        }
        static Canvas MakeCanvas(GameObject go, int order, bool nested = false)
        {
            var c = go.AddComponent<Canvas>();
            if (!nested)
            {
                c.renderMode = RenderMode.ScreenSpaceOverlay; c.sortingOrder = order; c.pixelPerfect = false;
                GameUi.ConfigureScaler(go.AddComponent<CanvasScaler>());    // 800 x 450 Expand (C-46): FtfLook units at 16:9
            }
            return c;
        }
        static RectTransform CanvasRoot(string name, Transform parent, int order)
        {
            var r = Rect(name, parent);
            MakeCanvas(r.gameObject, order);
            return r;
        }
        static RectTransform Nested(string name, Transform parent)
        {
            var r = Rect(name, parent); Stretch(r);
            MakeCanvas(r.gameObject, 0, true);
            return r;
        }

        /// <summary>Crosshair (FtfCrosshair, §8.2 sizes), prompt line, hold ring, toast and save indicator, each on a nested canvas.</summary>
        public static GameHud BuildHud(Transform parent)
        {
            var root = CanvasRoot("GameHud", parent, HudOrder);
            var hud = root.gameObject.AddComponent<GameHud>();
            hud.canvas = root.GetComponent<Canvas>();
            var ringSprite = AssetDatabase.LoadAssetAtPath<Sprite>(RingSpritePath);
            var dotSprite = AssetDatabase.LoadAssetAtPath<Sprite>(DotSpritePath);

            // crosshair: static nested canvas (ring + dot; FtfCrosshair toggles the dot only)
            var cc = Nested("CrosshairCanvas", root);
            var ch = Rect("Crosshair", cc);
            Anchor(ch, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(FtfUiStyle.CrosshairRingSize, FtfUiStyle.CrosshairRingSize));
            var ring = Rect("Ring", ch); Stretch(ring); var ringImg = Img(ring, ringSprite, FtfUiStyle.CrosshairRingColor);
            var dot = Rect("Dot", ch);
            Anchor(dot, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(FtfUiStyle.CrosshairDotSize, FtfUiStyle.CrosshairDotSize));
            var dotImg = Img(dot, dotSprite, FtfUiStyle.CrosshairDotColor); dotImg.enabled = false;
            var xh = ch.gameObject.AddComponent<FtfCrosshair>(); xh.ring = ringImg; xh.dot = dotImg;
            hud.crosshair = xh; hud.crosshairRoot = ch; hud.ring = ringImg;

            // hold ring (filled radial around the crosshair, RP R5.3)
            var hc = Nested("HoldCanvas", root);
            var hold = Rect("HoldFill", hc);
            Anchor(hold, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(FtfUiStyle.CrosshairRingSize * 1.7f, FtfUiStyle.CrosshairRingSize * 1.7f));
            var hi = Img(hold, ringSprite, new Color(1f, 1f, 1f, 0.9f));
            hi.type = Image.Type.Filled; hi.fillMethod = Image.FillMethod.Radial360; hi.fillOrigin = (int)Image.Origin360.Top; hi.fillClockwise = true; hi.fillAmount = 0f;
            hud.holdFill = hi;

            // prompt line "E  Open" (Inter Medium, white, under the crosshair, RP R5.2)
            var pc = Nested("PromptCanvas", root);
            var pr = Rect("Prompt", pc);
            Anchor(pr, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 1f), new Vector2(0f, -14f), new Vector2(GameHud.PromptWidth, GameHud.PromptHeight));
            hud.prompt = Txt(pr, "", Medium, 11f, FtfUiStyle.PromptColor, TextAlignmentOptions.Top, true);     // two rows with long key names (R5U-3)

            // toast "Took: ..." (lower centre, above the subtitle band)
            var tc = Nested("ToastCanvas", root);
            var tg = tc.gameObject.AddComponent<CanvasGroup>(); tg.alpha = 0f; tg.interactable = false; tg.blocksRaycasts = false;
            var to = Rect("Toast", tc);
            Anchor(to, new Vector2(0.5f, 0f), new Vector2(0.5f, 0f), new Vector2(0f, 110f), new Vector2(420f, GameHud.ToastHeight));
            hud.toast = Txt(to, "", Regular, 10.5f, Color.white, TextAlignmentOptions.Bottom, true);      // long notices wrap upwards (13-10)
            hud.toast.overflowMode = TextOverflowModes.Ellipsis;
            hud.toastGroup = tg;

            // save indicator (bottom right, RP R7 / RM C.4)
            var sc = Nested("SaveCanvas", root);
            var sg = sc.gameObject.AddComponent<CanvasGroup>(); sg.alpha = 0f; sg.interactable = false; sg.blocksRaycasts = false;
            var sl = Rect("SaveLabel", sc);
            Anchor(sl, new Vector2(1f, 0f), new Vector2(1f, 0f), new Vector2(-16f, 12f), new Vector2(160f, 16f));
            hud.saveLabel = Txt(sl, "", Medium, 9.5f, new Color(1f, 1f, 1f, 0.85f), TextAlignmentOptions.BottomRight);
            hud.saveGroup = sg;
            return hud;
        }

        /// <summary>Inspect view: component + its overlay (title, hint line, transcript panel).</summary>
        public static InspectView BuildInspect(Transform parent)
        {
            var go = new GameObject("Inspect"); go.transform.SetParent(parent, false);
            var iv = go.AddComponent<InspectView>();
            iv.dimShader = AssetDatabase.LoadAssetAtPath<Shader>(DimShaderPath);
            var root = CanvasRoot("InspectCanvas", go.transform, InspectOrder);
            var g = root.gameObject.AddComponent<CanvasGroup>(); g.interactable = false; g.blocksRaycasts = false;
            iv.group = g;
            var title = Rect("Title", root);
            Anchor(title, new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), new Vector2(0f, -26f), new Vector2(640f, 22f));
            iv.titleText = Txt(title, "", Medium, 14f, Color.white, TextAlignmentOptions.Top);
            var hint = Rect("Hint", root);
            Anchor(hint, new Vector2(0.5f, 0f), new Vector2(0.5f, 0f), new Vector2(0f, 18f), new Vector2(760f, 16f));
            iv.hintText = Txt(hint, "", Regular, 9f, MenuBuilder.Grey, TextAlignmentOptions.Bottom);
            iv.hintText.richText = true;                                              // the key lighter than what it does, as in the menus
            var panel = Rect("Transcript", root);
            // as wide and as high as its text (InspectView.ShowTranscript); a hair of light around it lifts it off the paper behind
            Anchor(panel, new Vector2(0.5f, 0f), new Vector2(0.5f, 0f), new Vector2(0f, 46f), new Vector2(InspectView.TranscriptMaxWidth, 150f));
            Img(panel, null, new Color(0.2f, 0.2f, 0.21f, 0.95f));
            var inner = Rect("Inner", panel); Stretch(inner); inner.offsetMin = new Vector2(0.6f, 0.6f); inner.offsetMax = new Vector2(-0.6f, -0.6f);
            Img(inner, null, new Color(0.025f, 0.025f, 0.03f, 0.95f));
            var tt = Rect("Text", panel); Stretch(tt); tt.offsetMin = new Vector2(InspectView.TranscriptPadX, InspectView.TranscriptPadY); tt.offsetMax = new Vector2(-InspectView.TranscriptPadX, -InspectView.TranscriptPadY);
            iv.transcriptText = Txt(tt, "", Regular, 11.5f, MenuBuilder.OffWhite, TextAlignmentOptions.TopLeft, true);
            iv.transcriptText.lineSpacing = 12f;
            iv.transcriptPanel = panel.gameObject;
            panel.gameObject.SetActive(false);
            return iv;
        }

        /// <summary>Pockets list (RP R6): panel at the left, 6 rows for found items and one for each own paper (13-17; name + one line), empty
        /// text, footer. PocketsView makes the panel as high as the rows in use.</summary>
        public static PocketsView BuildPockets(Transform parent, Interactor it)
        {
            var go = new GameObject("Pockets"); go.transform.SetParent(parent, false);
            var pv = go.AddComponent<PocketsView>();
            pv.interactor = it;
            var root = CanvasRoot("PocketsCanvas", go.transform, PocketsOrder);
            var g = root.gameObject.AddComponent<CanvasGroup>(); g.interactable = false; g.blocksRaycasts = false;
            pv.group = g;
            const float rowH = PocketsView.RowPitch, w = 300f; int n = GameState.PocketLimit + GameState.OwnItems;      // two description lines per row (UI stress test)
            float h = PocketsView.HeadHeight + n * rowH + PocketsView.FootHeight;
            var panel = Rect("Panel", root);
            Anchor(panel, new Vector2(0f, 0.5f), new Vector2(0f, 0.5f), new Vector2(34f, 0f), new Vector2(w, h));
            Img(panel, null, Panel);
            var title = Rect("Title", panel);
            Anchor(title, new Vector2(0f, 1f), new Vector2(0f, 1f), new Vector2(18f, -7f), new Vector2(w - 36f, 20f));
            Txt(title, "Pockets", Bold, 14f, Color.white, TextAlignmentOptions.Left);
            Hairline(panel, 1f, -31.5f, 18f);
            pv.rows = new RectTransform[n]; pv.highlights = new Image[n]; pv.names = new TextMeshProUGUI[n]; pv.lines = new TextMeshProUGUI[n];
            for (int i = 0; i < n; i++)
            {
                var row = Rect("Row" + (i + 1), panel);
                Anchor(row, new Vector2(0f, 1f), new Vector2(0f, 1f), new Vector2(8f, -PocketsView.HeadHeight - i * rowH), new Vector2(w - 16f, rowH - 4f));
                pv.highlights[i] = Img(row, null, new Color(1f, 1f, 1f, 0f)); RowMark(row);
                var nm = Rect("Name", row);
                Anchor(nm, new Vector2(0f, 1f), new Vector2(0f, 1f), new Vector2(10f, -4f), new Vector2(w - 40f, 18f));
                pv.names[i] = Txt(nm, "", Medium, 11.5f, Color.white, TextAlignmentOptions.TopLeft);
                var ln = Rect("Line", row);
                Anchor(ln, new Vector2(0f, 1f), new Vector2(0f, 1f), new Vector2(10f, -21.5f), new Vector2(w - 40f, PocketsView.LineHeight));
                pv.lines[i] = Txt(ln, "", Regular, 8.5f, Grey, TextAlignmentOptions.TopLeft, true);
                pv.lines[i].overflowMode = TextOverflowModes.Ellipsis;                // wraps to two lines, longer text ends in "..."
                pv.rows[i] = row;
                row.gameObject.SetActive(false);
            }
            var empty = Rect("Empty", panel);
            Anchor(empty, new Vector2(0f, 1f), new Vector2(0f, 1f), new Vector2(18f, -40f), new Vector2(w - 36f, 16f));
            pv.emptyText = Txt(empty, "Nothing in your pockets.", Regular, 10f, Grey, TextAlignmentOptions.TopLeft);
            var foot = Rect("Footer", panel);
            Anchor(foot, new Vector2(0f, 0f), new Vector2(0f, 0f), new Vector2(16f, 9f), new Vector2(w - 32f, 14f));
            pv.footer = Txt(foot, "", Regular, 8.5f, Grey, TextAlignmentOptions.BottomLeft);
            return pv;
        }

        // ================================================================== save (C4)

        /// <summary>SaveSystem under `parent` + its slot picker; registers on the root.</summary>
        public static SaveSystem AddSave(Transform parent, GamePlayer gp, GameRoot game)
        {
            var go = new GameObject("Save"); go.transform.SetParent(parent, false);
            var s = go.AddComponent<SaveSystem>();
            s.player = gp;
            s.picker = BuildSavePicker(go.transform);
            if (game != null) game.Saves = s;
            return s;
        }

        /// <summary>Slot picker (RM C.4): flat 70 % black, a box with 3 slots + Cancel, and the "Overwrite this save?" box.</summary>
        public static SavePicker BuildSavePicker(Transform parent)
        {
            var go = new GameObject("SavePicker"); go.transform.SetParent(parent, false);
            var sp = go.AddComponent<SavePicker>();
            var root = CanvasRoot("SavePickerCanvas", go.transform, SavePickerOrder);
            var g = root.gameObject.AddComponent<CanvasGroup>(); g.interactable = false; g.blocksRaycasts = false;
            sp.group = g;
            var dim = Rect("Dim", root); Stretch(dim); Img(dim, null, new Color(0f, 0f, 0f, 0.7f));
            const float w = 470f, rowH = 54f, top = 60f, tx = 10f + MenuBuilder.SavePicW + 14f;
            int n = SaveSystem.ManualSlots;
            float h = top + n * rowH + 48f;
            var box = Rect("Box", root);
            Anchor(box, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(w, h));
            Img(box, null, Panel);
            var title = Rect("Title", box);
            Anchor(title, new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), new Vector2(0f, -18f), new Vector2(w - 48f, 22f));
            sp.titleText = Txt(title, "Rest a while and save?", Bold, 15f, Color.white, TextAlignmentOptions.Left);
            Hairline(box, 1f, -50f, 24f);
            sp.pictures = new RawImage[n];
            sp.rows = new RectTransform[n + 1]; sp.highlights = new Image[n + 1]; sp.labels = new TextMeshProUGUI[n + 1]; sp.details = new TextMeshProUGUI[n];
            for (int i = 0; i < n; i++)
            {
                var row = Rect("Slot" + (i + 1), box);
                Anchor(row, new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), new Vector2(0f, -top - i * rowH), new Vector2(w - 28f, rowH - 4f));
                sp.highlights[i] = Img(row, null, new Color(1f, 1f, 1f, 0f)); RowMark(row);
                sp.pictures[i] = MenuBuilder.SavePicture(row, new Vector2(10f, 0f));
                var l = Rect("Label", row);
                Anchor(l, new Vector2(0f, 1f), new Vector2(0f, 1f), new Vector2(tx, -8f), new Vector2(w - 28f - tx - 10f, 18f));
                sp.labels[i] = Txt(l, "Slot " + (i + 1), Bold, 11.5f, Color.white, TextAlignmentOptions.TopLeft);
                var d = Rect("Detail", row);
                Anchor(d, new Vector2(0f, 1f), new Vector2(0f, 1f), new Vector2(tx, -27f), new Vector2(w - 28f - tx - 10f, 16f));
                sp.details[i] = Txt(d, "Empty", Regular, 9.5f, MenuBuilder.ValueGrey, TextAlignmentOptions.TopLeft);
                sp.rows[i] = row;
            }
            var cancel = Rect("Cancel", box);
            Anchor(cancel, new Vector2(0.5f, 0f), new Vector2(0.5f, 0f), new Vector2(0f, 14f), new Vector2(160f, 26f));
            sp.highlights[n] = Img(cancel, null, new Color(1f, 1f, 1f, 0f));
            var cl = Rect("Label", cancel); Stretch(cl);
            sp.labels[n] = Txt(cl, "Cancel", Medium, 11.5f, Color.white, TextAlignmentOptions.Center);
            sp.rows[n] = cancel;

            // overwrite confirmation (No focused)
            var cp = Rect("Confirm", root);
            Anchor(cp, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(320f, 110f));
            Img(cp, null, new Color(0.06f, 0.06f, 0.06f, 0.97f));
            var q = Rect("Question", cp);
            Anchor(q, new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), new Vector2(0f, -20f), new Vector2(290f, 20f));
            Txt(q, "Overwrite this save?", Medium, 12.5f, Color.white, TextAlignmentOptions.Top);
            sp.confirmButtons = new RectTransform[2]; sp.confirmHighlights = new Image[2];
            string[] labels = { "No", "Yes" };
            for (int i = 0; i < 2; i++)
            {
                var b = Rect(labels[i], cp);
                Anchor(b, new Vector2(0.5f, 0f), new Vector2(0.5f, 0f), new Vector2(i == 0 ? -60f : 60f, 16f), new Vector2(100f, 28f));
                sp.confirmHighlights[i] = Img(b, null, new Color(1f, 1f, 1f, 0f));
                var bl = Rect("Label", b); Stretch(bl);
                Txt(bl, labels[i], Medium, 11.5f, Color.white, TextAlignmentOptions.Center);
                sp.confirmButtons[i] = b;
            }
            sp.confirmPanel = cp.gameObject;
            cp.gameObject.SetActive(false);
            return sp;
        }

        /// <summary>The thin bar at the left of the selected row (MenuBuilder.FocusMark); GameUiList shows and hides it.</summary>
        public static void RowMark(RectTransform row)
        {
            var m = Rect("Mark", row);
            m.anchorMin = new Vector2(0f, 0f); m.anchorMax = new Vector2(0f, 1f); m.pivot = new Vector2(0f, 0.5f);
            m.offsetMin = new Vector2(0f, 3f); m.offsetMax = new Vector2(2f, -3f);
            Img(m, null, MenuBuilder.WordmarkRed).enabled = false;
        }

        /// <summary>The thin line of the menu panels (MenuBuilder.Hairline): `from` 1 = measured from the top, 0 = from the bottom.</summary>
        public static void Hairline(RectTransform parent, float from, float y, float inset)
        {
            var r = Rect("Line", parent);
            r.anchorMin = new Vector2(0f, from); r.anchorMax = new Vector2(1f, from); r.pivot = new Vector2(0.5f, 0.5f);
            r.offsetMin = new Vector2(inset, y - 0.3f); r.offsetMax = new Vector2(-inset, y + 0.3f);
            Img(r, null, MenuBuilder.Hairline);
        }

        // ================================================================== content checks (for GameValidate, lead)

        /// <summary>Checks the gameplay content of an open scene: item ids resolve in items.json, every Interactable has a collider,
        /// every IGameStateful object has a GamePersistentId with a unique non-empty id. report(name, pass, detail).</summary>
        public static int CheckContent(Scene scene, Action<string, bool, object> report)
        {
            int fails = 0;
            Action<string, bool, object> r = (n, ok, d) => { if (!ok) fails++; report(n, ok, d); };
            var items = AssetDatabase.LoadAssetAtPath<TextAsset>(ItemsPath);
            int count = items != null ? ItemDatabase.Load(items.text) : 0;
            r("items.json readable", count > 0, count + " items");
            var ids = new Dictionary<string, string>();
            var missingIds = new List<string>(); var dupes = new List<string>(); var noCollider = new List<string>(); var badItems = new List<string>();
            foreach (var root in scene.GetRootGameObjects())
            {
                foreach (var it in root.GetComponentsInChildren<Interactable>(true))
                {
                    if (it.GetComponentInChildren<Collider>(true) == null) noCollider.Add(Path(it.transform));
                    var p = it as PickupItem; if (p != null && !ItemDatabase.Has(p.itemId)) badItems.Add(Path(it.transform) + " '" + p.itemId + "'");
                    var ins = it as Inspectable; if (ins != null && ins.canKeep && !ItemDatabase.Has(ins.itemId)) badItems.Add(Path(it.transform) + " '" + ins.itemId + "'");
                    var dh = it as DoorHinged; if (dh != null && !string.IsNullOrEmpty(dh.keyItemId) && !ItemDatabase.Has(dh.keyItemId)) badItems.Add(Path(it.transform) + " key '" + dh.keyItemId + "'");
                    var ds = it as DoorSliding; if (ds != null && !string.IsNullOrEmpty(ds.keyItemId) && !ItemDatabase.Has(ds.keyItemId)) badItems.Add(Path(it.transform) + " key '" + ds.keyItemId + "'");
                }
                foreach (var mb in root.GetComponentsInChildren<MonoBehaviour>(true))
                {
                    if (!(mb is IGameStateful)) continue;
                    var insp = mb as Inspectable; if (insp != null && !insp.canKeep) continue;      // read-only inspectables keep no state
                    var pid = mb.GetComponent<GamePersistentId>();
                    if (pid == null || string.IsNullOrEmpty(pid.id)) { missingIds.Add(Path(mb.transform)); continue; }
                    string other;
                    if (ids.TryGetValue(pid.id, out other) && other != Path(mb.transform)) dupes.Add(pid.id);
                    else ids[pid.id] = Path(mb.transform);
                }
            }
            r("gameplay: every Interactable has a collider", noCollider.Count == 0, Join(noCollider));
            r("gameplay: item ids resolve in items.json", badItems.Count == 0, Join(badItems));
            r("gameplay: every IGameStateful has a GamePersistentId", missingIds.Count == 0, Join(missingIds));
            r("gameplay: persistent ids unique", dupes.Count == 0, Join(dupes));
            return fails;
        }

        static string Join(List<string> l) { return l.Count == 0 ? "ok" : l.Count + ": " + string.Join(", ", l.GetRange(0, Math.Min(8, l.Count))); }
        static string Path(Transform t) { return t.parent == null ? t.name : Path(t.parent) + "/" + t.name; }
    }
}
