// PhoneUiBuilder.cs  -  builds the phone's uGUI hierarchy from code (PLAN C3). Called in edit mode by
// Game.EditorTools.GameAssembler.StepPhone (the result is saved in the scene) and, as a fallback, at run time when a scene
// has a PhoneController without its objects. Our own design (RP R2; the shape of a phone of 2025, DECISIONS FR-372): a metal band, a
// black glass front with a round camera hole, no notch, no brand; the lit screen with a status bar in the colours of the app under it
// (in-game time, invented carrier, signal bars, battery %), the app area and a dock with four app icons (the 4th is the のりば
// scooter-rental app, Design/Scooter/BUILD_PROMPT.md 7). Over the screen lies the glass: how bright the screen is set (lower at night)
// and a faint reflection of the sky that moves with the lean of the phone.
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
        public const float Width = 440f, Height = 944f, Bezel = 12f, StatusH = 42f, DockH = 92f;   // dock: icon 46, key digit, home bar (FR-372)
        /// <summary>Smallest text on the phone (canvas units; 1 unit = 0.99 px at 1080p when the phone is up, C-49).</summary>
        public const float MinText = 16f;
        public static readonly Color BodyColor = GameUi.Hex("#050506"), ScreenBg = GameUi.Hex("#0B0C0D"), StatusText = Color.white, StatusDark = GameUi.Hex("#24262A");
        public static readonly Color DockBg = GameUi.Hex("#121316"), DockLine = new Color(1f, 1f, 1f, 0.07f);
        /// <summary>The light of the street on the metal band and in the glass: low sun in the evening, the sky and a few lamps at night.</summary>
        public static readonly Color LightEvening = new Color(1f, 0.93f, 0.85f), LightNight = new Color(0.55f, 0.62f, 0.74f);
        /// <summary>How much darker than white the screen is set (0-1 black over the apps): phones dim themselves in the dark.</summary>
        public const float DimEvening = 0.05f, DimNight = 0.20f, GlareEvening = 0.075f, GlareNight = 0.045f;
        // ことづて
        public static readonly Color MsgAccent = GameUi.Hex("#2F4858"), MsgBg = GameUi.Hex("#F4F1EC"), MsgIn = Color.white, MsgInText = GameUi.Hex("#2A2A2A"),
            MsgOut = GameUi.Hex("#F2C79B"), MsgOutText = GameUi.Hex("#3A2717"), MsgBadge = GameUi.Hex("#E4572E"), MsgMeta = GameUi.Hex("#8A857C"),
            MsgRow = Color.white, MsgDivider = GameUi.Hex("#E4DED4");
        // スキマ
        public static readonly Color SkAccent = GameUi.Hex("#FFB000"), SkBg = Color.black, SkText = Color.white, SkSoft = GameUi.Hex("#C9C9C9");
        // みちしるべ
        public static readonly Color MapAccent = GameUi.Hex("#2D7FF9"), MapCard = Color.white, MapCardText = GameUi.Hex("#2B2B2B"), MapSoft = GameUi.Hex("#6B6B6B"), MapLabel = new Color(1f, 1f, 1f, 0.94f), MapLabelNight = new Color(0.13f, 0.145f, 0.17f, 0.94f),
            MapLabelInk = GameUi.Hex("#2B2B2B"), MapLabelInkNight = GameUi.Hex("#E9EBEF"),
            MapLand = GameUi.Hex("#F3F0EA"), MapLandNight = GameUi.Hex("#1D2026");   // the land colours of the two pictures (build_map.py PALETTES)
        /// <summary>The colour of a place's mark on the map and in its lists (symbol of places.json).</summary>
        public static Color PoiColor(string symbol)
        {
            switch (symbol)
            {
                case "cafe": return new Color32(0xC9, 0x7A, 0x1E, 255);
                case "home": return new Color32(0x2D, 0x7F, 0xF9, 255);
                case "station": return new Color32(0x4C, 0x59, 0x6B, 255);
                case "shrine": return new Color32(0xC2, 0x4A, 0x36, 255);
                case "museum": return new Color32(0x9A, 0x4F, 0x5C, 255);
                case "bell": return new Color32(0x7D, 0x66, 0x3F, 255);
                case "store": return new Color32(0x2F, 0x86, 0x57, 255);
                case "bus": return new Color32(0x00, 0x74, 0x6C, 255);
                default: return new Color32(0x6B, 0x6B, 0x6B, 255);
            }
        }
        // のりば (accent = share.json "accent", violet; ShareContent.Current.Accent at build time)
        public static readonly Color ShareBg = GameUi.Hex("#F4F2F8"), ShareCard = Color.white, ShareText = GameUi.Hex("#26232E"),
            ShareSoft = GameUi.Hex("#6E6A78"), ShareWarn = GameUi.Hex("#B4441C");
        /// <summary>Dock icons: how many and the x of icon i (centre, UI units from the left of the screen area).</summary>
        public const int DockApps = 4;
        /// <summary>RectMask2D padding of a view that is as wide as the screen: it cuts this much outside the sides, where the screen's own
        /// mask cuts, so the lean of the phone in hand (1.5 degrees, 16 units at the sides) leaves no wedge.</summary>
        public static readonly Vector4 MaskSlop = new Vector4(-20f, 0f, -20f, 0f);
        /// <summary>Box of the key name under an icon: the icons are 104 units apart; under the two outer ones the round corner of the screen (ScreenRadius)
        /// takes 11 units at the foot of the letters. A name too long is set smaller, down to DockKeyMin, still readable with the phone in the hand, then
        /// written short ("Num Enter", FR-601); an even longer one ends in "...".</summary>
        public const float DockKeyW = 94f, DockKeyOuterW = 80f, DockKeyMin = 14.5f, ScreenRadius = 50f;
        public static float DockKeyWidth(int i) { return i == 0 || i == DockApps - 1 ? DockKeyOuterW : DockKeyW; }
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

            // ---- phone body: shadow, side keys, the black glass front and the metal band around it
            var rootRt = GameUi.Place(GameUi.Rect("Phone", cgo.transform), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero,
                                      new Vector2(PhoneStyle.Width, PhoneStyle.Height));
            pc.phoneRoot = rootRt;
            Color light = pc.night ? PhoneStyle.LightNight : PhoneStyle.LightEvening;
            var shadow = GameUi.Image("Shadow", rootRt, skin.shadow, new Color(0f, 0f, 0f, skin.shadow != null ? 0.6f : 0f));
            GameUi.Stretch(shadow.rectTransform, -26f, -36f, -26f, -16f);
            Key(rootRt, skin, "PowerKey", 1f, -218f, 74f, light);
            Key(rootRt, skin, "VolumeUp", 0f, -186f, 48f, light);
            Key(rootRt, skin, "VolumeDown", 0f, -244f, 48f, light);
            var body = GameUi.Image("Body", rootRt, skin.body, PhoneStyle.BodyColor, true);
            GameUi.Stretch(body.rectTransform);
            var band = GameUi.Image("Band", rootRt, skin.frame, light);
            GameUi.Stretch(band.rectTransform); band.enabled = skin.frame != null;

            // the screen: rounded like the body (radius 50 = 62 less the edge), and a stencil Mask on that shape, so it is cut along its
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

            // ---- status bar (own canvas: the clock changes every minute); its colours are the app's (PhoneController.StatusStyle)
            var sb = GameUi.TopStrip(GameUi.Rect("StatusBar", scr), 0f, PhoneStyle.StatusH);
            sb.gameObject.AddComponent<Canvas>();
            var sbBg = GameUi.Image("Bg", sb, null, new Color(0f, 0f, 0f, 0.92f)); GameUi.Stretch(sbBg.rectTransform);
            pc.statusBack = sbBg;
            var clock = GameUi.Text("Clock", sb, skin.fontBold, 17f, PhoneStyle.StatusText, TextAlignmentOptions.MidlineLeft, "18:40");
            GameUi.Stretch(clock.rectTransform, 30f, 0f, 236f, 0f);
            pc.clockText = clock;
            // the camera: a hole in the screen with a lens behind it
            var cam = GameUi.Image("Camera", sb, skin.circle, Color.black);
            GameUi.Place(cam.rectTransform, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(17f, 17f));
            var lens = GameUi.Image("Lens", cam.transform, skin.circle, GameUi.Hex("#12161F"));
            GameUi.Place(lens.rectTransform, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(9f, 9f));
            var glint = GameUi.Image("Glint", cam.transform, skin.circle, new Color(0.55f, 0.62f, 0.8f, 0.5f));
            GameUi.Place(glint.rectTransform, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(-1.6f, 1.6f), new Vector2(2.4f, 2.4f));
            // battery: a frame with its cap, the charge inside
            var bat = GameUi.Rect("Battery", sb);
            GameUi.Place(bat, new Vector2(1f, 0.5f), new Vector2(1f, 0.5f), new Vector2(-30f, 0f), new Vector2(25f, 12f));
            var batFrame = GameUi.Image("Frame", bat, skin.round12, new Color(1f, 1f, 1f, 0.4f)); GameUi.Stretch(batFrame.rectTransform); Fine(batFrame, 3.4f);
            var batCap = GameUi.Image("Cap", bat, null, new Color(1f, 1f, 1f, 0.4f));
            GameUi.Place(batCap.rectTransform, new Vector2(1f, 0.5f), new Vector2(0f, 0.5f), new Vector2(1f, 0f), new Vector2(2f, 5f));
            var batIn = GameUi.Rect("Inner", bat); GameUi.Stretch(batIn, 2f, 2f, 2f, 2f);
            var fill = GameUi.Image("Fill", batIn, null, Color.white);
            fill.rectTransform.anchorMin = Vector2.zero; fill.rectTransform.anchorMax = new Vector2(0.82f, 1f);
            fill.rectTransform.offsetMin = fill.rectTransform.offsetMax = Vector2.zero;
            pc.batteryFill = fill; pc.batteryFrame = new[] { batFrame, batCap };
            var batText = GameUi.Text("BatteryText", sb, skin.fontMedium, PhoneStyle.MinText, PhoneStyle.StatusText, TextAlignmentOptions.MidlineRight, "82%");
            GameUi.Place(batText.rectTransform, new Vector2(1f, 0.5f), new Vector2(1f, 0.5f), new Vector2(-60f, 0f), new Vector2(48f, 24f));
            pc.batteryText = batText;
            var bars = new Image[4];
            for (int i = 0; i < 4; i++)
            {
                var b = GameUi.Image("Bar" + i, sb, null, Color.white);
                GameUi.Place(b.rectTransform, new Vector2(1f, 0.5f), new Vector2(0f, 0f), new Vector2(-130f + i * 5f, -6f), new Vector2(3.4f, 4f + i * 2.8f));
                bars[i] = b;
            }
            pc.signal = bars;
            var carrier = GameUi.Text("Carrier", sb, skin.fontMedium, PhoneStyle.MinText, new Color(1f, 1f, 1f, 0.8f), TextAlignmentOptions.MidlineLeft, pc.carrierName);
            GameUi.Place(carrier.rectTransform, new Vector2(0f, 0.5f), new Vector2(0f, 0.5f), new Vector2(84f, 0f), new Vector2(90f, 24f));
            pc.carrierText = carrier;

            // ---- dock: four app icons of our own (make_icons.py), evenly spaced, under each the key that opens it (PhoneController.WriteDockKeys), the home bar
            var dock = GameUi.BottomStrip(GameUi.Rect("Dock", scr), 0f, PhoneStyle.DockH);
            var dockBg = GameUi.Image("Bg", dock, null, PhoneStyle.DockBg, true); GameUi.Stretch(dockBg.rectTransform);
            var edge = GameUi.Image("Edge", dock, null, PhoneStyle.DockLine); GameUi.TopStrip(edge.rectTransform, 0f, 1f);
            var sel = GameUi.Image("Selected", dock, skin.round12, new Color(1f, 1f, 1f, 0.13f));
            GameUi.Place(sel.rectTransform, new Vector2(0f, 0f), new Vector2(0.5f, 0f), new Vector2(PhoneStyle.DockX(0), 13f), new Vector2(66f, 74f));
            pc.dockSelected = sel.rectTransform;
            var sc = ShareContent.Current;
            string[] letters = { "K", "S", "M", string.IsNullOrEmpty(sc.appLetter) ? "N" : sc.appLetter };
            Color[] bg = { PhoneStyle.MsgAccent, Color.black, PhoneStyle.MapAccent, sc.Accent };
            Color[] fg = { Color.white, PhoneStyle.SkAccent, Color.white, Color.white };
            Sprite[] art = { skin.appMessages, skin.appFeed, skin.appMap, skin.appShare };
            int n = PhoneStyle.DockApps;
            var buttons = new Button[n]; var icons = new Image[n]; var keys = new TextMeshProUGUI[n];
            for (int i = 0; i < n; i++)
            {
                var btn = GameUi.Button("App" + (i + 1), dock, art[i] != null ? art[i] : skin.round12, art[i] != null ? Color.white : bg[i]);
                GameUi.Place((RectTransform)btn.transform, new Vector2(0f, 0f), new Vector2(0.5f, 0f), new Vector2(PhoneStyle.DockX(i), 36f), new Vector2(46f, 46f));
                if (art[i] == null)                                          // a build without the icon files (tests): a letter
                {
                    var lt = GameUi.Text("Letter", btn.transform, skin.fontBold, 24f, fg[i], TextAlignmentOptions.Center, letters[i]);
                    GameUi.Stretch(lt.rectTransform);
                }
                var key = GameUi.Text("Key", dock, skin.fontMedium, PhoneStyle.MinText, new Color(1f, 1f, 1f, 0.5f), TextAlignmentOptions.Center);
                GameUi.Place(key.rectTransform, new Vector2(0f, 0f), new Vector2(0.5f, 0f), new Vector2(PhoneStyle.DockX(i), 13f), new Vector2(PhoneStyle.DockKeyWidth(i), 22f));   // 22: a box lower than one line (18.2) drops the text
                buttons[i] = btn; icons[i] = btn.GetComponent<Image>(); keys[i] = key;
            }
            pc.dockKeys = keys;
            var home = GameUi.Image("HomeBar", dock, skin.round12, new Color(1f, 1f, 1f, 0.55f));
            GameUi.Place(home.rectTransform, new Vector2(0.5f, 0f), new Vector2(0.5f, 0f), new Vector2(0f, 6f), new Vector2(132f, 4f)); Fine(home, 2f);
            var badge = GameUi.Image("Badge", buttons[0].transform, skin.circle, PhoneStyle.MsgBadge);
            GameUi.Place(badge.rectTransform, new Vector2(1f, 1f), new Vector2(0.5f, 0.5f), new Vector2(-2f, -3f), new Vector2(23f, 23f));
            var bt = GameUi.Text("Count", badge.transform, skin.fontBold, PhoneStyle.MinText, Color.white, TextAlignmentOptions.Center, "1");
            GameUi.Stretch(bt.rectTransform);
            badge.gameObject.SetActive(false);
            pc.dockButtons = buttons; pc.dockIcons = icons; pc.messageBadge = badge; pc.messageBadgeText = bt;

            // ---- the glass over it all: the screen's brightness and the sky in it (own canvas: it moves with the lean)
            var glass = GameUi.Stretch(GameUi.Rect("Glass", scr));
            glass.gameObject.AddComponent<Canvas>();
            var low = GameUi.Image("Brightness", glass, null, new Color(0f, 0f, 0f, pc.night ? PhoneStyle.DimNight : PhoneStyle.DimEvening));
            GameUi.Stretch(low.rectTransform);
            var glare = GameUi.Image("Glare", glass, skin.glare, new Color(light.r, light.g, light.b, skin.glare == null ? 0f : pc.night ? PhoneStyle.GlareNight : PhoneStyle.GlareEvening));
            GameUi.Stretch(glare.rectTransform, -40f, 0f, -40f, 0f);
            pc.glare = glare.rectTransform;
        }

        /// <summary>A key on the side of the band: `side` 0 left, 1 right, `y` its top edge below the top of the phone.</summary>
        static void Key(RectTransform root, PhoneSkin skin, string name, float side, float y, float h, Color light)
        {
            var k = GameUi.Image(name, root, skin.round12, new Color(0.36f * light.r, 0.36f * light.g, 0.37f * light.b));
            GameUi.Place(k.rectTransform, new Vector2(side, 1f), new Vector2(0.5f, 1f), new Vector2(0f, y), new Vector2(6f, h)); Fine(k, 2f);
        }

        /// <summary>A place's mark: a round plate in its colour with its glyph (white), `size` across, with a white rim if `rim`.</summary>
        public static RectTransform Mark(string name, Transform parent, PhoneSkin skin, string symbol, float size, bool rim)
        {
            var plate = GameUi.Image(name, parent, skin.circle, rim ? Color.white : PhoneStyle.PoiColor(symbol));
            var rt = GameUi.Place(plate.rectTransform, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(size, size));
            if (rim) { var inner = GameUi.Image("Plate", rt, skin.circle, PhoneStyle.PoiColor(symbol)); GameUi.Stretch(inner.rectTransform, 2f, 2f, 2f, 2f); }
            var g = skin.Poi(symbol);
            var im = GameUi.Image("Glyph", rt, g != null ? g : skin.pin, Color.white);
            GameUi.Place(im.rectTransform, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(size * 0.62f, size * 0.62f));
            return rt;
        }

        /// <summary>A soft drop shadow for cards and round buttons over a picture (uGUI's own; one more copy of the mesh).</summary>
        public static void Drop(Graphic g, float down = 2f, float alpha = 0.16f)
        {
            var s = g.gameObject.AddComponent<Shadow>(); s.effectColor = new Color(0f, 0f, 0f, alpha); s.effectDistance = new Vector2(0f, -down); s.useGraphicAlpha = true;
        }

        /// <summary>A small rounded shape: the 9-slice corners of round12 drawn with radius `r`.</summary>
        public static void Fine(Image im, float r) { im.pixelsPerUnitMultiplier = 12f / r; }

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
