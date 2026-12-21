// PhoneUiBuilder.cs  -  builds the phone's uGUI hierarchy from code (PLAN C3). Called in edit mode by
// Game.EditorTools.GameAssembler.StepPhone (the result is saved in the scene) and, as a fallback, at run time when a scene
// has a PhoneController without its objects. Our own plain design (RP R2): a dark rounded body, no notch, no brand, a status
// bar (in-game time, invented carrier, signal bars, battery %), the app area and a dock with four lettermark icons (the 4th, の,
// is the のりば scooter-rental app, Design/Scooter/BUILD_PROMPT.md 7).
// Canvas: Screen Space - Overlay (crisp, CLAUDE.md UI table), CanvasScaler 1920 x 1080 matched on height, sorting order 30, above
// the HUD and the notification banner (order 20); the banner is only shown while the phone is down, so they never overlap.
// Nested canvases on the status bar and on each app, so a changing clock or a new bubble does not rebuild the whole phone.
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace Game
{
    /// <summary>Colours and sizes of the phone (our own palette; the messenger avoids the FTF bubble pair #0980FF / #F3F3F3).</summary>
    public static class PhoneStyle
    {
        public const float Width = 440f, Height = 880f, Bezel = 12f, StatusH = 34f, DockH = 74f;   // dock 74: key digits under the icons (UI stress test)
        /// <summary>Smallest text on the phone (canvas units; 1 unit = 0.99 px at 1080p when the phone is up, C-49).</summary>
        public const float MinText = 15f;
        public static readonly Color BodyColor = GameUi.Hex("#141518"), ScreenBg = GameUi.Hex("#0E0F11"), StatusText = Color.white;
        public static readonly Color DockBg = GameUi.Hex("#1B1D21");
        // ことづて
        public static readonly Color MsgAccent = GameUi.Hex("#2F4858"), MsgBg = GameUi.Hex("#F4F1EC"), MsgIn = Color.white, MsgInText = GameUi.Hex("#2A2A2A"),
            MsgOut = GameUi.Hex("#F2C79B"), MsgOutText = GameUi.Hex("#3A2717"), MsgBadge = GameUi.Hex("#E4572E"), MsgMeta = GameUi.Hex("#8A857C"),
            MsgRow = Color.white, MsgDivider = GameUi.Hex("#E4DED4");
        // スキマ
        public static readonly Color SkAccent = GameUi.Hex("#FFB000"), SkBg = Color.black, SkText = Color.white, SkSoft = GameUi.Hex("#C9C9C9");
        // みちしるべ
        public static readonly Color MapAccent = GameUi.Hex("#2D7FF9"), MapCard = Color.white, MapCardText = GameUi.Hex("#2B2B2B"), MapSoft = GameUi.Hex("#6B6B6B"), MapLabel = new Color(0.17f, 0.17f, 0.17f, 0.92f),
            MapLand = GameUi.Hex("#F1EEE8"), MapLandNight = GameUi.Hex("#222429");   // the land colours of the two pictures (build_map.py PALETTES)
        // のりば (accent = share.json "accent", violet; ShareContent.Current.Accent at build time)
        public static readonly Color ShareBg = GameUi.Hex("#F4F2F8"), ShareCard = Color.white, ShareText = GameUi.Hex("#26232E"),
            ShareSoft = GameUi.Hex("#6E6A78"), ShareWarn = GameUi.Hex("#B4441C");
        /// <summary>Dock icons: how many and the x of icon i (centre, UI units from the left of the screen area).</summary>
        public const int DockApps = 4;
        /// <summary>RectMask2D padding of a view that is as wide as the screen: it cuts this much outside the sides, where the screen's own
        /// mask cuts, so the lean of the phone in hand (1.5 degrees, 16 units at the sides) leaves no wedge.</summary>
        public static readonly Vector4 MaskSlop = new Vector4(-20f, 0f, -20f, 0f);
        public static float DockX(int i) { return (Width - 2f * Bezel) * (2f * i + 1f) / (2f * DockApps); }
    }

    public static class PhoneUiBuilder
    {
        public static void Build(PhoneController pc)
        {
            var skin = pc.skin ?? new PhoneSkin();
            var t = pc.transform;
            for (int i = t.childCount - 1; i >= 0; i--)
            {
                var ch = t.GetChild(i);
                if (ch.name == "PhoneCanvas") DestroyAny(ch.gameObject);
            }

            // ---- canvas
            var cgo = new GameObject("PhoneCanvas", typeof(RectTransform));
            cgo.layer = 5;
            cgo.transform.SetParent(t, false);
            var canvas = cgo.AddComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay; canvas.sortingOrder = 30; canvas.pixelPerfect = false;
            var cs = cgo.AddComponent<CanvasScaler>();
            cs.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize; cs.referenceResolution = new Vector2(1920f, 1080f);
            cs.screenMatchMode = CanvasScaler.ScreenMatchMode.MatchWidthOrHeight; cs.matchWidthOrHeight = 1f;
            var gr = cgo.AddComponent<GraphicRaycaster>();
            pc.canvas = canvas; pc.raycaster = gr; pc.canvasRect = (RectTransform)cgo.transform;

            // ---- 50 % black dim (flat, no blur: the look rules forbid it)
            var dim = GameUi.Image("Dim", cgo.transform, null, new Color(0f, 0f, 0f, 0f), false);
            GameUi.Stretch(dim.rectTransform);
            pc.dim = dim;

            // ---- phone body
            var rootRt = GameUi.Place(GameUi.Rect("Phone", cgo.transform), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero,
                                      new Vector2(PhoneStyle.Width, PhoneStyle.Height));
            pc.phoneRoot = rootRt;
            var body = GameUi.Image("Body", rootRt, skin.body, PhoneStyle.BodyColor, true);
            GameUi.Stretch(body.rectTransform);
            // a thin lighter rim so the body reads against a dark street
            var rim = GameUi.Image("Rim", rootRt, skin.body, new Color(1f, 1f, 1f, 0.08f));
            GameUi.Stretch(rim.rectTransform, -1.5f, -1.5f, -1.5f, -1.5f); rim.transform.SetAsFirstSibling();
            // side buttons (plain bumps, no model copy)
            var b1 = GameUi.Image("SideKey", rootRt, skin.round12, PhoneStyle.BodyColor);
            GameUi.Place(b1.rectTransform, new Vector2(1f, 1f), new Vector2(0f, 1f), new Vector2(-1f, -150f), new Vector2(5f, 70f));

            // the screen: rounded like the body (radius 44 = 56 less the bezel), and a stencil Mask on that shape, so it is cut along its
            // own edges also while the phone leans. A RectMask2D cuts along the canvas axes: wedges at the sides, square corners over the
            // body (DECISIONS FR-108). The lists inside keep their RectMask2D (MaskSlop).
            var scrIm = GameUi.Image("Screen", rootRt, skin.screen, PhoneStyle.ScreenBg);
            var scr = scrIm.rectTransform;
            GameUi.Stretch(scr, PhoneStyle.Bezel, PhoneStyle.Bezel, PhoneStyle.Bezel, PhoneStyle.Bezel);
            scr.gameObject.AddComponent<Mask>().showMaskGraphic = true;
            pc.screen = scr;

            // ---- apps area (between status bar and dock)
            var appsRt = GameUi.Rect("Apps", scr);
            GameUi.Stretch(appsRt, 0f, PhoneStyle.DockH, 0f, PhoneStyle.StatusH);
            var msg = BuildApp<MessengerApp>(appsRt, "Messenger", "messages", MessengerApp.AppTitle);
            var feed = BuildApp<FeedApp>(appsRt, "Feed", "feed", FeedApp.AppTitle);
            var map = BuildApp<MapApp>(appsRt, "Map", "map", "Michishirube");
            var share = BuildApp<ShareApp>(appsRt, "Share", ShareApp.AppId, ShareContent.Current.appLabel);
            MessengerApp.BuildUi(msg, skin);
            FeedApp.BuildUi(feed, skin);
            MapApp.BuildUi(map, skin);
            ShareApp.BuildUi(share, skin);
            pc.apps = new PhoneApp[] { msg, feed, map, share };              // index 3 = key 4 (GameInput.App4)

            // ---- status bar (own canvas: the clock changes every minute)
            var sb = GameUi.TopStrip(GameUi.Rect("StatusBar", scr), 0f, PhoneStyle.StatusH);
            sb.gameObject.AddComponent<Canvas>();
            var sbBg = GameUi.Image("Bg", sb, null, new Color(0f, 0f, 0f, 0.92f)); GameUi.Stretch(sbBg.rectTransform);
            var clock = GameUi.Text("Clock", sb, skin.fontBold, 17f, PhoneStyle.StatusText, TextAlignmentOptions.MidlineLeft, "18:40");
            GameUi.Stretch(clock.rectTransform, 20f, 0f, 200f, 0f);
            pc.clockText = clock;
            var bat = GameUi.Rect("Battery", sb);
            GameUi.Place(bat, new Vector2(1f, 0.5f), new Vector2(1f, 0.5f), new Vector2(-18f, 0f), new Vector2(26f, 12f));
            var batFrame = GameUi.Image("Frame", bat, skin.round12, new Color(1f, 1f, 1f, 0.45f)); GameUi.Stretch(batFrame.rectTransform);
            var batIn = GameUi.Rect("Inner", bat); GameUi.Stretch(batIn, 2f, 2f, 2f, 2f);
            var fill = GameUi.Image("Fill", batIn, null, Color.white);
            fill.rectTransform.anchorMin = Vector2.zero; fill.rectTransform.anchorMax = new Vector2(0.82f, 1f);
            fill.rectTransform.offsetMin = fill.rectTransform.offsetMax = Vector2.zero;
            pc.batteryFill = fill;
            var batText = GameUi.Text("BatteryText", sb, skin.fontMedium, PhoneStyle.MinText, PhoneStyle.StatusText, TextAlignmentOptions.MidlineRight, "82%");
            GameUi.Place(batText.rectTransform, new Vector2(1f, 0.5f), new Vector2(1f, 0.5f), new Vector2(-50f, 0f), new Vector2(50f, 24f));
            pc.batteryText = batText;
            var bars = new Image[4];
            for (int i = 0; i < 4; i++)
            {
                var b = GameUi.Image("Bar" + i, sb, null, Color.white);
                GameUi.Place(b.rectTransform, new Vector2(1f, 0.5f), new Vector2(0f, 0f), new Vector2(-138f + i * 6f, -7f), new Vector2(4f, 4f + i * 3.4f));
                bars[i] = b;
            }
            pc.signal = bars;
            var carrier = GameUi.Text("Carrier", sb, skin.fontMedium, PhoneStyle.MinText, new Color(1f, 1f, 1f, 0.85f), TextAlignmentOptions.MidlineRight, pc.carrierName);
            GameUi.Place(carrier.rectTransform, new Vector2(1f, 0.5f), new Vector2(1f, 0.5f), new Vector2(-144f, 0f), new Vector2(90f, 24f));
            pc.carrierText = carrier;

            // ---- dock with lettermark icons (our own marks: K / S / M / N; phone text is English, C-52), four evenly spaced
            var dock = GameUi.BottomStrip(GameUi.Rect("Dock", scr), 0f, PhoneStyle.DockH);
            var dockBg = GameUi.Image("Bg", dock, null, PhoneStyle.DockBg); GameUi.Stretch(dockBg.rectTransform);
            var sc = ShareContent.Current;
            string[] letters = { "K", "S", "M", string.IsNullOrEmpty(sc.appLetter) ? "N" : sc.appLetter };
            Color[] bg = { PhoneStyle.MsgAccent, Color.black, PhoneStyle.MapAccent, sc.Accent };
            Color[] fg = { Color.white, PhoneStyle.SkAccent, Color.white, Color.white };
            int n = PhoneStyle.DockApps;
            var buttons = new Button[n]; var icons = new Image[n];
            for (int i = 0; i < n; i++)
            {
                var btn = GameUi.Button("App" + (i + 1), dock, skin.round12, bg[i]);
                GameUi.Place((RectTransform)btn.transform, new Vector2(0f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(PhoneStyle.DockX(i), 6f), new Vector2(44f, 44f));
                if (i == 1) { var ring = GameUi.Image("Ring", btn.transform, skin.round12, new Color(1f, 0.69f, 0f, 0.6f)); GameUi.Stretch(ring.rectTransform, -2f, -2f, -2f, -2f); ring.transform.SetAsFirstSibling(); }
                var lt = GameUi.Text("Letter", btn.transform, skin.fontBold, 24f, fg[i], TextAlignmentOptions.Center, letters[i]);
                GameUi.Stretch(lt.rectTransform);
                var key = GameUi.Text("Key", dock, skin.font, PhoneStyle.MinText, new Color(1f, 1f, 1f, 0.45f), TextAlignmentOptions.Bottom, (i + 1).ToString());
                GameUi.Place(key.rectTransform, new Vector2(0f, 0f), new Vector2(0.5f, 0f), new Vector2(PhoneStyle.DockX(i), 0f), new Vector2(30f, 22f));   // 22: a box lower than one line (18.2) drops the text
                buttons[i] = btn; icons[i] = btn.GetComponent<Image>();
            }
            var badge = GameUi.Image("Badge", buttons[0].transform, skin.circle, PhoneStyle.MsgBadge);
            GameUi.Place(badge.rectTransform, new Vector2(1f, 1f), new Vector2(0.5f, 0.5f), new Vector2(-4f, -4f), new Vector2(24f, 24f));
            var bt = GameUi.Text("Count", badge.transform, skin.fontBold, PhoneStyle.MinText, Color.white, TextAlignmentOptions.Center, "1");
            GameUi.Stretch(bt.rectTransform);
            badge.gameObject.SetActive(false);
            pc.dockButtons = buttons; pc.dockIcons = icons; pc.messageBadge = badge; pc.messageBadgeText = bt;
        }

        static T BuildApp<T>(RectTransform parent, string name, string id, string display) where T : PhoneApp
        {
            var rt = GameUi.Rect(name, parent);
            GameUi.Stretch(rt);
            rt.gameObject.AddComponent<Canvas>();             // nested canvas: its rebuilds stay inside the app
            rt.gameObject.AddComponent<GraphicRaycaster>();
            var app = rt.gameObject.AddComponent<T>();
            app.appId = id; app.displayName = display;
            return app;
        }

        public static void DestroyAny(Object o)
        {
            if (o == null) return;
            if (Application.isPlaying) Object.Destroy(o); else Object.DestroyImmediate(o);
        }
    }
}
