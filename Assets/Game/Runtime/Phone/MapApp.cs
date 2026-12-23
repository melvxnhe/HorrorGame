// MapApp.cs  -  みちしるべ (Michishirube), the phone's map with walking navigation (PLAN 1 #7 / #8, C3; RP R4).
//   * the map picture made offline by Tools/game/map/build_map.py (4 px/m, day palette in the evening and day scenes, night palette
//     at night), north-up by default (compass button: heading-up), three zoom levels on the mouse wheel;
//   * blue dot with a white ring and a 60-degree heading cone from the camera yaw; the map always follows the player
//     (phone in hand: walk with it, heading-up, Town life M1);
//   * a destination from places.json: A* on walkgraph.json (WalkGraph), drawn as a thick blue line with a white casing
//     (PhoneRouteLine, rebuilt only when the route or the zoom changes), "残り 240 m · 徒歩 3分" at 80 m/min, the next turn in
//     English; recomputed when the player is more than 8 m off the route for 2 s (game time);
//   * or a point destination that is not in places.json (SetDestinationPoint: a のりば share port, SC2), routed the same way; it is
//     not written to the save (PhoneSave.destinationId stays empty), so a load clears it.
//   * the rail scenes (DECISIONS FR-102, MapLocation): in Iwatsuki station the dot stands on the station of the picture, in the train it
//     runs along the railway while that is on the picture, in Higashi-Iwatsuki there is no dot; the card says where the player is. The
//     destination is kept (no route) and the route is back in the town;
//   * the places (DECISIONS FR-103, FR-374): a round mark in the colour of its kind and an upright English name under it, made in Init, in
//     screen units over the picture, which holds streets, houses and shop names only; the destination's label wins every overlap.
//   * community-bus stops (transit, Design/Transit/BUILD_PROMPT.md B1): a place with symbol "bus" shows a teal strip under the card
//     with the next departure of the direction that can be boarded there (iwatsuki_buses.json; "No buses today" on weekends and
//     holidays, "No more buses today" after the last one); the text is rebuilt only when the minute or the day changes.
//   * "Call a taxi" (transit, Design/Transit/BUILD_PROMPT.md 10.3, answer 5): a button under the card while a destination is set that is
//     not a bus stop, phone in Use only, hidden while the picker is open or the player sits in the taxi; a taxi on its way keeps the button
//     whatever the destination is (under the bus strip if that shows); TaxiDirector.Call(destination), offered only for places it drives to (TaxiDirector.Offers). Its label
//     follows the call: "Taxi in 2 min · Cancel", "Taxi coming · Cancel" (a press calls it off), "Your taxi is here"; a green pin and a green
//     walking route show where it stops (FR-41, FR-42).
// World -> map: Game.MapTransform (the formula of build_map.py), map content pivot = top-left corner, 1 unit = 1 map pixel.
using System.Collections.Generic;
using TMPro;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace Game
{
    public sealed class MapApp : PhoneApp, IScrollHandler
    {
        public const float OffRouteMetres = 8f, OffRouteSeconds = 2f, ArriveMetres = 12f, DiscoverMetres = 30f, RoutableMetres = 25f;
        /// <summary>Zoom levels in UI units per map pixel (the phone screen is about 416 units wide: about 380 m, 190 m, 95 m across).</summary>
        public static readonly float[] Zooms = { 0.275f, 0.55f, 1.1f };

        [Header("Map pictures (Assets/Game/Art/Map)")]
        public Texture2D mapDay, mapNight;
        [Tooltip("Night palette (set by the assembler in the night scene).")] public bool night;

        [Header("Built objects")]
        public RectTransform viewport, rotator, content, playerMarker, cone, destPin, picker, pickerContent;
        public RawImage mapImage;
        public PhoneRouteLine route;
        public TextMeshProUGUI destName, remaining, nextTurn;
        public Image cardMark, cardGlyph;
        public Button destButton, compassButton, clearButton;
        public Image compassIcon;
        public PhoneSkin skin;
        [Header("Transit (B1)")]
        [Tooltip("Assets/Iwatsuki/Layout/iwatsuki_buses.json (wired by the assembler).")] public TextAsset busTimetable;
        public RectTransform busStrip;
        public TextMeshProUGUI busText;
        [Header("Transit (X2): Call a taxi")]
        public Button taxiButton;
        public TextMeshProUGUI taxiText;

        public int ZoomLevel { get; private set; } = 1;
        public bool HeadingUp { get; private set; }
        public float RouteLength { get; private set; } = -1f;
        public List<Vector2> RoutePath { get { return path; } }
        /// <summary>A destination is set (a place or a point).</summary>
        public bool HasDestination { get { return dest != null; } }
        /// <summary>The destination is a point from SetDestinationPoint, not a places.json place.</summary>
        public bool HasPointDestination { get { return dest != null && ReferenceEquals(dest, pointDest); } }
        /// <summary>The card's name of the destination, or empty.</summary>
        public string DestinationLabel { get { return dest != null ? dest.Label : ""; } }
        /// <summary>The destination's world position (x, z), or zero.</summary>
        public Vector2 DestinationXZ { get { return dest != null ? dest.Pos : Vector2.zero; } }

        readonly List<Vector2> path = new List<Vector2>(64);
        readonly List<string> kinds = new List<string>(64);
        readonly List<Vector2> local = new List<Vector2>(64);
        readonly List<Button> pickerRows = new List<Button>(8);
        MapTransform mt;
        PlaceDef dest;
        [System.NonSerialized] readonly PlaceDef pointDest = new PlaceDef { id = "", routable = true };   // SetDestinationPoint reuses it
        float offTimer, textTimer, discoverTimer, shownZoom = -1f;
        int shownMetres = -1;
        bool useMode;
        MapSpot spot = MapSpot.Unknown;
        int railShown = -1;                                                // tenths of a km on the card in the rail scenes, -1 = write it again
        /// <summary>Where the player is, as the map shows it.</summary>
        public MapSpot Spot { get { return spot; } }

        // ------------------------------------------------------------------ build
        public static void BuildUi(MapApp app, PhoneSkin skin)
        {
            app.skin = skin;
            var root = (RectTransform)app.transform;
            var bg = GameUi.Image("Bg", root, null, PhoneStyle.MapLand, true); GameUi.Stretch(bg.rectTransform, 0f, 0f, 0f, -PhoneStyle.StatusH);
            app.viewport = GameUi.Stretch(GameUi.Rect("Viewport", root), 0f, 0f, 0f, -PhoneStyle.StatusH);   // the map reaches up under the status bar (FR-372)
            app.viewport.gameObject.AddComponent<RectMask2D>().padding = PhoneStyle.MaskSlop;
            app.rotator = GameUi.Place(GameUi.Rect("Rotator", app.viewport), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0f, -86f), Vector2.zero);
            app.content = GameUi.Rect("Content", app.rotator);
            app.content.anchorMin = app.content.anchorMax = new Vector2(0.5f, 0.5f); app.content.pivot = new Vector2(0f, 1f);
            app.mapImage = GameUi.Raw("MapPicture", app.content, null, Color.white);
            var mrt = app.mapImage.rectTransform; mrt.anchorMin = mrt.anchorMax = new Vector2(0f, 1f); mrt.pivot = new Vector2(0f, 1f); mrt.anchoredPosition = Vector2.zero;
            var rgo = GameUi.Rect("Route", app.content);
            rgo.anchorMin = rgo.anchorMax = new Vector2(0f, 1f); rgo.pivot = new Vector2(0f, 1f); rgo.anchoredPosition = Vector2.zero; rgo.sizeDelta = new Vector2(10f, 10f);
            rgo.gameObject.AddComponent<CanvasRenderer>();
            app.route = rgo.gameObject.AddComponent<PhoneRouteLine>();
            app.route.raycastTarget = false;
            var pin = GameUi.Image("Destination", app.content, skin.pin, GameUi.Hex("#E4572E"));
            app.destPin = pin.rectTransform; app.destPin.anchorMin = app.destPin.anchorMax = new Vector2(0f, 1f); app.destPin.pivot = new Vector2(0.5f, 0.03f);
            app.destPin.sizeDelta = new Vector2(40f, 40f);
            pin.gameObject.SetActive(false);
            // player: cone + dot with a white ring, at the rotator origin
            app.playerMarker = GameUi.Place(GameUi.Rect("Player", app.viewport), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0f, -86f), new Vector2(22f, 22f));
            var c = GameUi.Image("Cone", app.playerMarker, skin.cone, new Color(0.18f, 0.5f, 0.98f, 0.55f));
            app.cone = c.rectTransform; GameUi.Place(app.cone, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(120f, 120f));
            var ring = GameUi.Image("Ring", app.playerMarker, skin.circle, Color.white); GameUi.Stretch(ring.rectTransform, -4f, -4f, -4f, -4f);
            var dot = GameUi.Image("Dot", app.playerMarker, skin.circle, PhoneStyle.MapAccent); GameUi.Stretch(dot.rectTransform);
            // top card: a mark of where it goes, its name, how far, the next turn
            var card = GameUi.Image("Card", root, skin.round22, PhoneStyle.MapCard); PhoneUiBuilder.Drop(card, 2.5f, 0.2f);
            var crt = card.rectTransform; crt.anchorMin = new Vector2(0f, 1f); crt.anchorMax = new Vector2(1f, 1f); crt.pivot = new Vector2(0.5f, 1f);
            crt.offsetMin = new Vector2(10f, -(CardTop + CardHeight)); crt.offsetMax = new Vector2(-10f, -CardTop);
            app.cardMark = GameUi.Image("Mark", card.transform, skin.circle, PhoneStyle.MapSoft);
            GameUi.Place(app.cardMark.rectTransform, new Vector2(0f, 1f), new Vector2(0f, 1f), new Vector2(14f, -14f), new Vector2(42f, 42f));
            app.cardGlyph = GameUi.Image("Glyph", app.cardMark.transform, skin.pin, Color.white);
            GameUi.Place(app.cardGlyph.rectTransform, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(25f, 25f));
            app.destName = GameUi.Text("Destination", card.transform, skin.fontBold, 18f, PhoneStyle.MapCardText, TextAlignmentOptions.MidlineLeft, "Choose a destination");
            GameUi.TopStrip(app.destName.rectTransform, 9f, 27f); app.destName.rectTransform.offsetMin += new Vector2(68f, 0f); app.destName.rectTransform.offsetMax -= new Vector2(14f, 0f);
            app.destName.enableWordWrapping = false;
            app.remaining = GameUi.Text("Remaining", card.transform, skin.fontMedium, 16f, PhoneStyle.MapSoft, TextAlignmentOptions.MidlineLeft, "");
            GameUi.TopStrip(app.remaining.rectTransform, 36f, 24f); app.remaining.rectTransform.offsetMin += new Vector2(68f, 0f); app.remaining.rectTransform.offsetMax -= new Vector2(10f, 0f);
            app.remaining.enableWordWrapping = false;
            app.nextTurn = GameUi.Text("NextTurn", card.transform, skin.fontBold, 16f, PhoneStyle.MapAccent, TextAlignmentOptions.MidlineLeft, "");
            GameUi.TopStrip(app.nextTurn.rectTransform, 67f, 25f); app.nextTurn.rectTransform.offsetMin += new Vector2(16f, 0f); app.nextTurn.rectTransform.offsetMax -= new Vector2(10f, 0f);
            app.nextTurn.enableWordWrapping = false;
            // buttons
            app.destButton = GameUi.Button("DestinationButton", root, skin.round22, PhoneStyle.MapAccent); PhoneUiBuilder.Drop(app.destButton.targetGraphic, 2f, 0.22f);
            GameUi.Place((RectTransform)app.destButton.transform, new Vector2(0f, 0f), new Vector2(0f, 0f), new Vector2(12f, 14f), new Vector2(176f, 46f));
            var find = GameUi.Image("Icon", app.destButton.transform, skin.search, Color.white);
            GameUi.Place(find.rectTransform, new Vector2(0f, 0.5f), new Vector2(0f, 0.5f), new Vector2(20f, 0f), new Vector2(19f, 19f));
            var dl = GameUi.Text("Label", app.destButton.transform, skin.fontBold, 16f, Color.white, TextAlignmentOptions.MidlineLeft, "Destination");
            GameUi.Stretch(dl.rectTransform, 49f, 0f, 6f, 0f);
            app.compassButton = GameUi.Button("Compass", root, skin.circle, Color.white); PhoneUiBuilder.Drop(app.compassButton.targetGraphic, 2f, 0.2f);
            GameUi.Place((RectTransform)app.compassButton.transform, new Vector2(1f, 0f), new Vector2(1f, 0f), new Vector2(-12f, 14f), new Vector2(46f, 46f));
            app.compassIcon = GameUi.Image("North", app.compassButton.transform, skin.north, GameUi.Hex("#D9482B"));
            GameUi.Place(app.compassIcon.rectTransform, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(26f, 26f));
            // destination picker
            var pk = GameUi.Image("Picker", root, skin.round22, Color.white, true); PhoneUiBuilder.Drop(pk, 2.5f, 0.25f);
            app.picker = pk.rectTransform; app.picker.anchorMin = new Vector2(0f, 0f); app.picker.anchorMax = new Vector2(1f, 0f); app.picker.pivot = new Vector2(0.5f, 0f);
            app.picker.offsetMin = new Vector2(8f, 70f); app.picker.offsetMax = new Vector2(-8f, 70f + 380f);
            var ph = GameUi.Text("Title", app.picker, skin.fontBold, 18f, PhoneStyle.MapCardText, TextAlignmentOptions.MidlineLeft, "Where to?");
            GameUi.TopStrip(ph.rectTransform, 10f, 30f); ph.rectTransform.offsetMin += new Vector2(18f, 0f);
            app.pickerContent = GameUi.Stretch(GameUi.Rect("Rows", app.picker), 0f, 54f, 0f, 46f);
            app.clearButton = GameUi.Button("Clear", app.picker, skin.round12, GameUi.Hex("#EFEDE8"));
            GameUi.Place((RectTransform)app.clearButton.transform, new Vector2(0.5f, 0f), new Vector2(0.5f, 0f), new Vector2(0f, 10f), new Vector2(368f, 38f));
            var cl = GameUi.Text("Label", app.clearButton.transform, skin.fontMedium, 15f, PhoneStyle.MapCardText, TextAlignmentOptions.Center, "Clear route");
            GameUi.Stretch(cl.rectTransform);
            app.picker.gameObject.SetActive(false);
            // bus strip under the card (transit B1): hidden unless the destination is a bus stop
            var bs = GameUi.Image("BusStrip", root, skin.round12, new Color(0f, 116f / 255f, 108f / 255f, 0.94f));
            app.busStrip = bs.rectTransform; app.busStrip.anchorMin = new Vector2(0f, 1f); app.busStrip.anchorMax = new Vector2(1f, 1f); app.busStrip.pivot = new Vector2(0.5f, 1f);
            app.busStrip.offsetMin = new Vector2(10f, -(StripTop + 40f)); app.busStrip.offsetMax = new Vector2(-10f, -StripTop);
            app.busText = GameUi.Text("BusText", bs.transform, skin.fontMedium, BusTextSize, Color.white, TextAlignmentOptions.MidlineLeft, "");
            GameUi.Stretch(app.busText.rectTransform, 12f, 2f, 12f, 2f);
            app.busText.enableWordWrapping = false; app.busText.overflowMode = TextOverflowModes.Ellipsis;
            bs.raycastTarget = false; app.busText.raycastTarget = false;
            app.busStrip.gameObject.SetActive(false);
            // "Call a taxi" (transit X2): the same slot under the card, right-aligned; under the bus strip while a taxi is on its way (TickTaxi)
            app.taxiButton = GameUi.Button("CallTaxi", root, skin.round22, PhoneStyle.MapAccent);
            GameUi.Place((RectTransform)app.taxiButton.transform, new Vector2(1f, 1f), new Vector2(1f, 1f), new Vector2(-10f, -StripTop), new Vector2(176f, 40f)); PhoneUiBuilder.Drop(app.taxiButton.targetGraphic, 2f, 0.22f);
            app.taxiText = GameUi.Text("Label", app.taxiButton.transform, skin.fontBold, 15f, Color.white, TextAlignmentOptions.Center, TaxiCall);
            GameUi.Stretch(app.taxiText.rectTransform, 8f, 0f, 8f, 0f);
            app.taxiText.enableWordWrapping = false; app.taxiText.overflowMode = TextOverflowModes.Ellipsis;
            app.taxiButton.gameObject.SetActive(false);
        }

        // the card, and the strip slot under it
        const float CardTop = 6f, CardHeight = 104f, StripTop = CardTop + CardHeight + 6f;
        public override Color StatusBack { get { return night ? new Color(0.114f, 0.125f, 0.149f, 0.72f) : new Color(0.953f, 0.941f, 0.918f, 0.72f); } }
        public override Color StatusInk { get { return night ? Color.white : PhoneStyle.StatusDark; } }

        public const string TaxiCall = "Call a taxi", TaxiComing = "Taxi coming · Cancel", TaxiHere = "Your taxi is here";

        // ------------------------------------------------------------------ run time
        public override void Init(PhoneController pc)
        {
            base.Init(pc);
            var g = pc.Graph;
            mt = g != null ? g.map : default(MapTransform);
            var first = night ? mapNight : mapDay;                          // the scene holds only its own picture (GameAssembler.StepPhone)
            mapImage.texture = first != null ? first : night ? mapDay : mapNight;
            var bg = transform.Find("Bg"); var bgImage = bg != null ? bg.GetComponent<Image>() : null;
            if (bgImage != null) bgImage.color = night ? PhoneStyle.MapLandNight : PhoneStyle.MapLand;   // beyond the picture's edge
            mapImage.rectTransform.sizeDelta = new Vector2(mt.width, mt.height);
            route.rectTransform.sizeDelta = new Vector2(mt.width, mt.height);
            destButton.onClick.AddListener(() => { if (useMode) TogglePicker(); });
            compassButton.onClick.AddListener(() => { if (useMode) HeadingUp = !HeadingUp; });
            clearButton.onClick.AddListener(() => { if (useMode) { SetDestination(null); picker.gameObject.SetActive(false); } });
            if (taxiButton != null) taxiButton.onClick.AddListener(() => { if (useMode) CallTaxi(); });
            if (busText != null) busText.fontSize = BusTextSize;            // scenes built before FR-101 hold 14
            BuildPicker();
            BuildLabels();
            bus = IwBusTimetableRef();
            Rebind();
        }

        public override void Rebind()
        {
            var id = GameState.Data.phone.destinationId;
            dest = FindPlace(id);
            RouteLength = -1f; path.Clear(); route.SetRoute(null);
            if (dest != null) Recompute();
            RefreshCard(true);
        }

        void OnEnable() { GameInput.DeviceChanged += KeysChanged; GameSettings.Changed += KeysChanged; }
        void OnDisable() { GameInput.DeviceChanged -= KeysChanged; GameSettings.Changed -= KeysChanged; }
        void KeysChanged() { if (dest == null && !useMode) RefreshCard(true); }

        protected override void OnShow() { shownZoom = -1f; ClosePicker(); SetUse(GameRoot.I != null && GameRoot.I.PhoneMode == PhoneState.Use); RefreshCard(true); }
        protected override void OnHide() { ClosePicker(); }                 // another app or the phone lowered: the list is not left open
        void ClosePicker() { if (picker != null) picker.gameObject.SetActive(false); }

        public override void OnPhoneState(PhoneState s) { if (s != PhoneState.Use) ClosePicker(); SetUse(s == PhoneState.Use); }

        /// <summary>A destination is chosen close up only: in the hand its button is away (as the taxi's is) and the card names the key that
        /// brings the phone close (R2P-8).</summary>
        void SetUse(bool use)
        {
            useMode = use;
            if (destButton.gameObject.activeSelf != use) destButton.gameObject.SetActive(use);
            if (dest == null && cardUse != use) RefreshCard(true);
        }
        bool cardUse;                                                      // what the card was written for
        static string HoldLine(string end) { GameInput.Ensure(); return "Hold " + GameInput.KeyLabel(GameInput.PhoneFocus) + " to choose" + end; }

        PlaceDef FindPlace(string id)
        {
            if (string.IsNullOrEmpty(id) || phone == null || phone.Places == null) return null;
            foreach (var p in phone.Places.places) if (p != null && p.id == id) return p;
            return null;
        }

        /// <summary>Sets the destination (place id, or null to clear) and computes the route (RP R4).</summary>
        public void SetDestination(string placeId)
        {
            dest = FindPlace(placeId);
            GameState.Data.phone.destinationId = dest != null ? dest.id : "";
            path.Clear(); kinds.Clear(); RouteLength = -1f; route.SetRoute(null);
            if (dest != null) Recompute();
            RefreshCard(true);
        }

        /// <summary>Sets a destination at a world point (x, z) that is not in places.json, with the label shown on the card, and routes
        /// to it like a place (walk graph A*, pin, remaining distance, next turn). A point more than RoutableMetres from every street of
        /// the graph gets the pin but no route. SetDestination(placeId) or null replaces / clears it.</summary>
        public void SetDestinationPoint(Vector2 xz, string label)
        {
            pointDest.id = ""; pointDest.name_ja = ""; pointDest.gloss = string.IsNullOrEmpty(label) ? "Pin" : label;
            pointDest.x = xz.x; pointDest.z = xz.y; pointDest.routeX = xz.x; pointDest.routeZ = xz.y;
            pointDest.routable = phone != null && phone.Graph != null && phone.Graph.SnapTo(xz).distance <= RoutableMetres;
            dest = pointDest;
            if (GameState.Data != null) GameState.Data.phone.destinationId = "";
            path.Clear(); kinds.Clear(); RouteLength = -1f; route.SetRoute(null);
            Recompute();
            RefreshCard(true);
        }

        void Recompute()
        {
            Vector2 me; float yaw; bool dot;
            var lp = mt.ToLocal(dest.Pos);
            destPin.anchoredPosition = lp;
            destPin.gameObject.SetActive(true);
            path.Clear(); kinds.Clear(); RouteLength = -1f; route.SetRoute(null);
            if (!dest.routable || phone == null || phone.Graph == null || Locate(SceneKey, phone.Location, out me, out yaw, out dot) != MapSpot.Town) return;
            RouteLength = phone.Graph.FindRoute(me, dest.RouteTarget, path, kinds);
            local.Clear();
            for (int i = 0; i < path.Count; i++) local.Add(mt.ToLocal(path[i]));
            route.SetRoute(local);
            offTimer = 0f;
        }

        /// <summary>Marks every place within DiscoverMetres as discovered (PhoneSave.discoveredPlaces), once a second.</summary>
        void Discover(Vector2 me)
        {
            if (phone.Places == null) return;
            var list = GameState.Data.phone.discoveredPlaces;
            var ps = phone.Places.places;
            for (int i = 0; i < ps.Length; i++)
            {
                var p = ps[i];
                if (p == null || list.Contains(p.id)) continue;
                if ((p.Pos - me).sqrMagnitude < DiscoverMetres * DiscoverMetres) list.Add(p.id);
            }
        }

        static string SceneKey { get { return GameRoot.I != null ? GameRoot.I.sceneKey : ""; } }

        /// <summary>The player's position on the town map (x, z) and compass yaw (0 = north, clockwise); false where the map does not show
        /// the player (Higashi-Iwatsuki, a train beyond the picture).</summary>
        public static bool PlayerPose(out Vector2 pos, out float yaw)
        {
            bool dot; var pc = PhoneController.Current;
            Locate(SceneKey, pc != null ? pc.Location : null, out pos, out yaw, out dot);
            return dot;
        }

        /// <summary>Where the player is in the scene `key`. `dot` = the map shows the player at `pos`; without it `pos` is what the map
        /// stays on.</summary>
        public static MapSpot Locate(string key, MapLocation loc, out Vector2 pos, out float yaw, out bool dot)
        {
            dot = ScenePose(out pos, out yaw);
            if (GameScenes.IsTown(key)) return dot ? MapSpot.Town : MapSpot.Unknown;
            bool have = dot; dot = false;
            if (loc == null || !loc.Valid) return MapSpot.Unknown;
            yaw = loc.FromRailYaw(yaw);
            if (GameScenes.IsStation(key))
            {
                if (GameScenes.StationOf(key) != RailNames.Iwatsuki) { pos = loc.Station; return MapSpot.Away; }
                pos = loc.FromStationScene(pos); dot = have; return MapSpot.Station;
            }
            float t, total;
            if (!RideTime(out t, out total)) { pos = loc.Station; return MapSpot.Train; }
            var r = GameState.Data.rail;
            float m = MapLocation.MetresEast(r.rideFrom, r.rideTo, t, total);
            pos = loc.OnLine(m);
            if (loc.OnPicture(pos)) dot = have; else pos = loc.ClampToPicture(m);
            return MapSpot.Train;
        }

        /// <summary>Seconds since the departure and length of the ride of the carriage scene (as RideController.Cruise reads them).</summary>
        static bool RideTime(out float t, out float total)
        {
            t = 0f; total = 0f;
            var r = GameState.Data.rail; var rc = RideController.I;
            if (r == null || r.rideStage != "cruise" || string.IsNullOrEmpty(r.rideFrom) || string.IsNullOrEmpty(r.rideTo) || rc == null || rc.timetableJson == null) return false;
            var tt = RailTimetable.From(rc.timetableJson);
            if (r.rideRun < 0 || r.rideRun >= tt.Runs.Count) return false;
            double dep = tt.At(r.rideRun, r.rideFrom).dep, arr = tt.At(r.rideRun, r.rideTo).arr;
            if (arr <= dep) arr = dep + 180.0;
            total = (float)(arr - dep); t = Mathf.Clamp((float)(RailStation.Now - dep), 0f, total);
            return true;
        }

        /// <summary>The player's position and view direction in scene coordinates.</summary>
        static bool ScenePose(out Vector2 pos, out float yaw)
        {
            pos = Vector2.zero; yaw = 0f;
            var root = GameRoot.I;
            Transform body = root != null && root.Player != null ? root.Player.transform : null;
            Transform cam = root != null && root.switcher != null && root.switcher.Active != null ? root.switcher.Active.transform : null;
            if (cam == null && Camera.main != null) cam = Camera.main.transform;
            if (body == null) body = cam;
            if (body == null) return false;
            pos = new Vector2(body.position.x, body.position.z);
            var f = (cam != null ? cam : body).forward;
            yaw = Mathf.Atan2(f.x, f.z) * Mathf.Rad2Deg;
            return true;
        }

        // ---- gamepad (C1-A #3): RT / LT step the zoom (one level per pull), A on Destination / a place row
        int padZoom;
        public override GameObject PadDefault()
        {
            if (picker != null && picker.gameObject.activeSelf && pickerRows.Count > 0 && pickerRows[0] != null) return pickerRows[0].gameObject;
            return destButton != null ? destButton.gameObject : null;
        }

        void PadZoom()
        {
            float z = GameInput.FromPad(GameInput.Zoom) ? GameInput.Zoom.ReadValue<float>() : 0f;
            // review M5: the left trigger is also Focus (held). While it holds the phone up it must not zoom the map out as well: then the
            // d-pad left / right step the zoom instead (the d-pad's up / down scroll).
            var pad = UnityEngine.InputSystem.Gamepad.current;
            if (pad != null && pad.leftTrigger.isPressed && GameInput.PhoneFocus != null && GameInput.PhoneFocus.IsPressed())
                z = pad.rightTrigger.isPressed ? 1f : pad.dpad.right.isPressed ? 1f : pad.dpad.left.isPressed ? -1f : 0f;
            int s = z > 0.5f ? 1 : z < -0.5f ? -1 : 0;
            if (s != padZoom)
            {
                padZoom = s;
                if (s != 0 && (picker == null || !picker.gameObject.activeSelf)) ZoomLevel = Mathf.Clamp(ZoomLevel + s, 0, Zooms.Length - 1);
            }
        }

        /// <summary>Phone in hand (Town life M1): the wheel steps the zoom; destination search and panning stay in Focus.</summary>
        public override void WalkScroll(int steps) { if (steps != 0) ZoomLevel = Mathf.Clamp(ZoomLevel + (steps > 0 ? 1 : -1), 0, Zooms.Length - 1); }

        public void OnScroll(PointerEventData e)
        {
            if (!useMode || picker.gameObject.activeSelf) return;
            if (e.scrollDelta.y > 0.01f) ZoomLevel = Mathf.Min(Zooms.Length - 1, ZoomLevel + 1);
            else if (e.scrollDelta.y < -0.01f) ZoomLevel = Mathf.Max(0, ZoomLevel - 1);
        }

        public override void Tick(float dt, bool use)
        {
            SetUse(use);
            if (use) PadZoom();
            Vector2 me; float yaw; bool dot;
            if (!mt.Valid) return;
            var at = Locate(SceneKey, phone.Location, out me, out yaw, out dot);
            if (at != spot) { spot = at; if (dest != null) Recompute(); RefreshCard(true); }
            if (at == MapSpot.Unknown) return;
            if (playerMarker.gameObject.activeSelf != dot) playerMarker.gameObject.SetActive(dot);
            float z = Zooms[Mathf.Clamp(ZoomLevel, 0, Zooms.Length - 1)];
            if (!Mathf.Approximately(z, shownZoom))
            {
                shownZoom = z;
                content.localScale = new Vector3(z, z, 1f);
                route.SetWidth(7f / z, 2.5f / z);
                destPin.localScale = Vector3.one / z;
            }
            var lp = mt.ToLocal(me);
            content.anchoredPosition = -lp * z;
            bool hu = HeadingUp || !use;                                     // phone in hand: always heading-up (Town life M1, BUILD_PROMPT 5.3)
            rotator.localRotation = Quaternion.Euler(0f, 0f, hu ? yaw : 0f);
            cone.localRotation = Quaternion.Euler(0f, 0f, hu ? 0f : -yaw);
            destPin.localRotation = Quaternion.Euler(0f, 0f, hu ? -yaw : 0f);
            compassIcon.rectTransform.localRotation = Quaternion.Euler(0f, 0f, hu ? yaw : 0f);

            TickBus();
            TickTaxi();
            PlaceLabels(lp, z, hu ? yaw : 0f);
            if (at != MapSpot.Town) { RailCard(); return; }
            discoverTimer += dt;
            if (discoverTimer >= 1f) { discoverTimer = 0f; Discover(me); }
            if (dest == null || path.Count < 2) return;
            // off route: recompute after 2 s more than 8 m away (game time, RP R4)
            float along; int seg;
            float off = RouteGuide.Project(path, me, out along, out seg);
            if (off > OffRouteMetres) { offTimer += Time.deltaTime; if (offTimer >= OffRouteSeconds) { Recompute(); return; } }
            else offTimer = 0f;
            textTimer += dt;
            if (textTimer >= 0.25f)
            {
                textTimer = 0f;
                float rem = Mathf.Max(0f, RouteLength - along);
                if (rem < ArriveMetres && Vector2.Distance(me, dest.RouteTarget) < ArriveMetres * 2f)
                {
                    if (shownMetres != 0) { shownMetres = 0; remaining.text = "Arrived"; nextTurn.text = dest.id == "station" ? "Walk on to the station" : "You have arrived"; }
                    return;
                }
                int m10 = Mathf.RoundToInt(rem / 10f);
                if (m10 != shownMetres) { shownMetres = m10; remaining.text = RouteGuide.RemainingText(rem); }
                string nt = RouteGuide.NextTurn(path, kinds, along, dest.Label);
                if (nt != nextTurn.text) nextTurn.text = nt;
            }
        }

        // ------------------------------------------------------------------ bus strip (transit B1)
        const float BusTextSize = 16f;
        Iwatsuki.IwBusTimetable bus;
        int busShownMinute = -2, busShownDay = int.MinValue;
        string busShownStop;
        Iwatsuki.IwBusTimetable IwBusTimetableRef() { return busTimetable != null ? Iwatsuki.IwBusTimetable.FromAsset(busTimetable) : Iwatsuki.IwBusTimetable.Current; }
        static string BusStopId(PlaceDef p) { return IsBusStop(p) ? p.id.Substring(4) : null; }
        static bool IsBusStop(PlaceDef p) { return p != null && p.symbol == "bus" && p.id.StartsWith("bus_", System.StringComparison.Ordinal); }
        // the stop id of the destination, worked out once per destination (review R1 #11: no Substring per frame)
        PlaceDef sidFor; string sidCached; bool sidValid;
        string DestStopId() { if (!sidValid || !ReferenceEquals(sidFor, dest)) { sidFor = dest; sidCached = BusStopId(dest); sidValid = true; } return sidCached; }

        void TickBus()
        {
            if (busStrip == null) return;
            string sid = DestStopId();
            bool show = sid != null && bus != null;
            if (busStrip.gameObject.activeSelf != show) busStrip.gameObject.SetActive(show);
            if (!show) { busShownStop = null; return; }
            int minute = Mathf.FloorToInt(Iwatsuki.IwTownClock.MinuteOfDay), day = Iwatsuki.IwCalendar.DayIndex;
            if (minute == busShownMinute && day == busShownDay && sid == busShownStop) return;
            busShownMinute = minute; busShownDay = day; busShownStop = sid;
            busText.text = BusLine(bus, sid, minute, Iwatsuki.IwCalendar.BusRuns(bus, day));
        }

        /// <summary>"Next bus 18:17 to Funai 1-chome" / "No more buses today" / "No buses today (weekdays only)". Only directions that can be
        /// boarded at the stop (IwBusTimetable.Boardable), in English (C-52).</summary>
        public static string BusLine(Iwatsuki.IwBusTimetable tt, string stopId, float minuteOfDay, bool runs)
        {
            if (!runs) return "No buses today (weekdays only)";
            int a = tt.Boardable(stopId, 0) ? tt.Next(stopId, 0, minuteOfDay, true) : -1, b = tt.Boardable(stopId, 1) ? tt.Next(stopId, 1, minuteOfDay, true) : -1;
            if (a < 0 && b < 0) return "No more buses today";
            var sb = new System.Text.StringBuilder(64);
            sb.Append("Next bus ");
            if (a >= 0) sb.Append(Hm(a)).Append(" to ").Append(tt.TerminusEn(0));
            if (a >= 0 && b >= 0) sb.Append("  ·  ");
            if (b >= 0) sb.Append(Hm(b)).Append(" to ").Append(tt.TerminusEn(1));
            return sb.ToString();
        }

        // ------------------------------------------------------------------ call a taxi (transit X2)
        int taxiShown = -1;
        bool taxiLow;

        /// <summary>0 hidden, 1 "Call a taxi" (a place taxis drive to), 2 on its way, 3 here.</summary>
        int TaxiState()
        {
            if (!useMode || (picker != null && picker.gameObject.activeSelf)) return 0;
            var t = TaxiDirector.Current;
            if (t == null) return 0;                                                       // no taxis in this scene: no dead button (R1 #7)
            switch (t.Phase)
            {
                case TaxiPhase.Idle: return dest != null && !IsBusStop(dest) && t.Offers(dest.id) ? 1 : 0;     // not for a point, the bell, ... (FR-42), nor a bus stop (its strip)
                case TaxiPhase.Called: case TaxiPhase.Approaching: return 2;
                case TaxiPhase.AtPickup: return 3;
                default: return 0;                                                         // in the taxi
            }
        }

        void TickTaxi()
        {
            TickPickup();
            if (taxiButton == null) return;
            bool low = busStrip != null && busStrip.gameObject.activeSelf;                 // a bus stop chosen while the taxi comes: the button moves under the strip
            if (low != taxiLow) { taxiLow = low; ((RectTransform)taxiButton.transform).anchoredPosition = new Vector2(-10f, low ? -(StripTop + 46f) : -StripTop); }
            int st = TaxiState(), min = st == 2 ? Mathf.CeilToInt(TaxiDirector.Current.CallMinutesLeft) : 0, show = st + min * 10;
            if (show == taxiShown) return;
            taxiShown = show;
            taxiButton.gameObject.SetActive(st != 0);
            taxiButton.interactable = st == 1 || st == 2;
            ((RectTransform)taxiButton.transform).sizeDelta = new Vector2(st == 2 ? 212f : 176f, 40f);
            if (taxiText != null && st != 0) taxiText.text = st == 1 ? TaxiCall : st == 3 ? TaxiHere : min > 0 ? "Taxi in " + min + " min · Cancel" : TaxiComing;
        }

        /// <summary>The button press: "Call a taxi" with the destination, or calls the taxi on its way off (not within CancelGuard s of the
        /// call: a double press is one call). Null when done, else why not.</summary>
        public string CallTaxi()
        {
            int st = TaxiState();
            var t = TaxiDirector.Current;
            if (t == null || (st != 1 && st != 2)) return "not offered";
            taxiShown = -1;
            if (st == 1)
            {
                taxiCalledAt = Time.unscaledTime;
                return t.Call(dest.id);
            }
            if (Time.unscaledTime - taxiCalledAt < CancelGuard) return "just called";
            return t.CancelCall() ? null : "too late";
        }
        const float CancelGuard = 1f;
        float taxiCalledAt = -10f;

        // where the taxi stops for the player (05-4): a second pin and the walking route there, in green, from the moment it is on its way
        // until the player sits in it; also with the phone in hand. Both are made at the first taxi, copies of the destination's.
        RectTransform taxiPin; PhoneRouteLine taxiRoute;
        Vector3 taxiAt; bool taxiPinShown; float taxiOff;
        readonly List<Vector2> taxiPath = new List<Vector2>(64);
        static readonly Color TaxiGreen = new Color(0x1E / 255f, 0x8E / 255f, 0x4E / 255f, 1f);
        /// <summary>The green pin of the taxi's stop is on the map (tests).</summary>
        public bool TaxiPinShown { get { return taxiPinShown; } }
        /// <summary>The walking route to the taxi's stop, world x / z (tests).</summary>
        public List<Vector2> TaxiPath { get { return taxiPath; } }

        void TickPickup()
        {
            var t = TaxiDirector.Current;
            Vector3 at = Vector3.zero;
            bool show = t != null && t.PickupAt(out at);
            if (!show && !taxiPinShown) return;
            if (show && taxiPin == null)
            {
                taxiRoute = Instantiate(route, route.transform.parent); taxiRoute.name = "TaxiRoute"; taxiRoute.fill = TaxiGreen;
                taxiRoute.transform.SetSiblingIndex(route.transform.GetSiblingIndex() + 1);
                taxiPin = Instantiate(destPin, destPin.parent); taxiPin.name = "TaxiPin"; taxiPin.GetComponent<Image>().color = TaxiGreen;
                taxiPin.SetSiblingIndex(destPin.GetSiblingIndex() + 1);
            }
            bool fresh = show && (!taxiPinShown || at != taxiAt);
            if (show != taxiPinShown) { taxiPinShown = show; taxiPin.gameObject.SetActive(show); taxiRoute.gameObject.SetActive(show); }
            if (!show) return;
            taxiAt = at;
            taxiRoute.SetWidth(route.width, route.casingExtra);                            // both follow the zoom and the turning of the map
            taxiPin.localScale = destPin.localScale; taxiPin.localRotation = destPin.localRotation;
            Vector2 me; float yaw;
            if (!PlayerPose(out me, out yaw)) return;
            if (!fresh && taxiPath.Count > 1)
            {
                float along; int seg;                                                      // off the route: a new one, as for the destination (RP R4)
                taxiOff = RouteGuide.Project(taxiPath, me, out along, out seg) > OffRouteMetres ? taxiOff + Time.deltaTime : 0f;
                fresh = taxiOff >= OffRouteSeconds;
            }
            if (!fresh) return;
            taxiOff = 0f;
            var to = new Vector2(at.x, at.z);
            taxiPin.anchoredPosition = mt.ToLocal(to);
            taxiPath.Clear(); local.Clear();
            if (phone != null && phone.Graph != null) phone.Graph.FindRoute(me, to, taxiPath);
            for (int i = 0; i < taxiPath.Count; i++) local.Add(mt.ToLocal(taxiPath[i]));
            taxiRoute.SetRoute(local);
        }

        static string Hm(int m) { return (m / 60).ToString("00") + ":" + (m % 60).ToString("00"); }

        void RefreshCard(bool force)
        {
            shownMetres = -1; railShown = -1;
            busShownMinute = -2; cardUse = useMode;
            if (dest == null) destPin.gameObject.SetActive(false);
            if (cardMark != null)
            {
                string sym = dest != null && !HasPointDestination ? dest.symbol : "";
                cardMark.color = dest == null ? new Color(0.79f, 0.78f, 0.76f) : HasPointDestination ? GameUi.Hex("#E4572E") : PhoneStyle.PoiColor(sym);
                var g = skin != null ? skin.Poi(sym) : null; cardGlyph.sprite = g != null ? g : skin != null ? skin.pin : null;
            }
            if (spot == MapSpot.Station || spot == MapSpot.Away || spot == MapSpot.Train) { RailCard(); return; }
            if (dest == null) { destName.text = "Choose a destination"; remaining.text = useMode ? "" : HoldLine(""); nextTurn.text = ""; return; }
            destName.text = dest.Label;
            if (!dest.routable) { remaining.text = "No walking route"; nextTurn.text = HasPointDestination ? "" : "No walking route: road works"; }
            else if (RouteLength < 0f) { remaining.text = ""; nextTurn.text = "No route"; }
            else { remaining.text = RouteGuide.RemainingText(RouteLength); nextTurn.text = ""; }
        }

        /// <summary>The card in the rail scenes: where the player is, and how the way to the destination goes on. The strings are made only
        /// when the 100 m step changes.</summary>
        void RailCard()
        {
            float t = 0f, total = 0f; bool ride = spot == MapSpot.Train && RideTime(out t, out total);
            var r = GameState.Data.rail;
            int km = ride ? Mathf.RoundToInt(MapLocation.KmLeft(r.rideFrom, r.rideTo, t, total) * 10f) : 0;
            if (km == railShown) return;
            railShown = km;
            string here, line, next;
            if (spot == MapSpot.Station)
            {
                here = RailNames.Get(RailNames.Iwatsuki).en + " Station";
                bool arrived = dest != null && dest.id == "station";
                line = dest == null ? "You are here" : arrived ? "Arrived" : "You are at " + here;
                next = dest == null ? useMode ? "" : HoldLine(" a destination") : arrived ? "You have arrived" : "The route starts outside the station";
            }
            else if (spot == MapSpot.Away)
            {
                string id = GameScenes.StationOf(SceneKey);
                int stops = Mathf.Abs(RailNames.IndexOf(id) - RailNames.IndexOf(RailNames.Iwatsuki));
                here = RailNames.Get(id).en + " Station";
                line = dest == null ? "Not on this map" : "You are at " + here;
                next = "Train to Iwatsuki: " + stops + (stops == 1 ? " stop, " : " stops, ") + RailNames.Km(id, RailNames.Iwatsuki).ToString("0.0", System.Globalization.CultureInfo.InvariantCulture) + " km";
            }
            else
            {
                here = "On the train";
                line = !ride ? "" : (dest != null ? "On the train, next stop " : "Next stop ") + RailNames.Get(r.rideTo).en;
                next = !ride ? "" : km == 0 ? "Arriving" : (km / 10) + "." + (km % 10) + " km to go";
            }
            destName.text = dest != null ? dest.Label : here; remaining.text = line; nextTurn.text = next;
        }

        // ------------------------------------------------------------------ English labels (DECISIONS FR-103)
        // 26 high: a line of the fallback font at 16 units (C-51); 16 units = 11.6 px in hand at 1080p (TL-9: 11 or more)
        const float LabelHeight = 26f, LabelGap = 6f, MarkSize = 27f, LabelDrop = MarkSize * 0.5f + 3f;
        RectTransform markLayer;
        RectTransform[] marks = new RectTransform[0];
        RectTransform labelLayer;
        RectTransform[] labels = new RectTransform[0];
        TextMeshProUGUI[] labelText = new TextMeshProUGUI[0];
        bool labelsMeasured;
        PlaceDef[] labelPlace = new PlaceDef[0];
        float[] labelWidth = new float[0];
        Rect[] labelRect = new Rect[0];
        bool[] labelOn = new bool[0];

        /// <summary>One mark and one upright label per place on two layers over the picture, under the player's dot. The picture turns with
        /// the player, these do not.</summary>
        void BuildLabels()
        {
            if (phone == null || phone.Places == null || skin == null) return;
            markLayer = GameUi.Place(GameUi.Rect("Marks", viewport), rotator.anchorMin, rotator.pivot, rotator.anchoredPosition, Vector2.zero);
            markLayer.SetSiblingIndex(rotator.GetSiblingIndex() + 1);
            labelLayer = GameUi.Place(GameUi.Rect("Labels", viewport), rotator.anchorMin, rotator.pivot, rotator.anchoredPosition, Vector2.zero);
            labelLayer.SetSiblingIndex(rotator.GetSiblingIndex() + 2);
            var ps = phone.Places.places; int n = ps.Length;
            labels = new RectTransform[n]; marks = new RectTransform[n]; labelText = new TextMeshProUGUI[n]; labelPlace = ps; labelWidth = new float[n]; labelRect = new Rect[n]; labelOn = new bool[n];
            for (int i = 0; i < n; i++)
            {
                if (ps[i] == null) continue;
                var bg = GameUi.Image("Label_" + ps[i].id, labelLayer, skin.round12, night ? PhoneStyle.MapLabelNight : PhoneStyle.MapLabel);
                marks[i] = PhoneUiBuilder.Mark("Mark_" + ps[i].id, markLayer, skin, ps[i].symbol, MarkSize, true);
                var t = GameUi.Text("Name", bg.transform, skin.fontMedium, 16f, night ? PhoneStyle.MapLabelInkNight : PhoneStyle.MapLabelInk, TextAlignmentOptions.Center, !string.IsNullOrEmpty(ps[i].name_en) ? ps[i].name_en : ps[i].gloss);
                t.enableWordWrapping = false;
                GameUi.Stretch(t.rectTransform);
                labelText[i] = t;
                labels[i] = GameUi.Place(bg.rectTransform, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(200f, LabelHeight));
            }
        }

        /// <summary>Once, on the first frame the app shows (the texts are awake then).</summary>
        void MeasureLabels()
        {
            labelsMeasured = true;
            for (int i = 0; i < labels.Length; i++)
            {
                if (labels[i] == null) continue;
                labelWidth[i] = Mathf.Ceil(labelText[i].GetPreferredValues(labelText[i].text).x) + 18f;
                labels[i].sizeDelta = new Vector2(labelWidth[i], LabelHeight);
                labels[i].gameObject.SetActive(false);
            }
        }

        /// <summary>Puts the labels under their places: `centre` = the map point in the middle (content units), turned by `angle` like the
        /// picture. A label shows only whole, between the card and the buttons (or the open list), and not over one before it (the
        /// destination comes first); a hidden one needs LabelGap more room to come back, so none flickers.</summary>
        void PlaceLabels(Vector2 centre, float zoom, float angle)
        {
            if (labels.Length == 0) return;
            if (!labelsMeasured) MeasureLabels();
            var v = viewport.rect; var o = rotator.anchoredPosition;
            bool strip = busStrip != null && busStrip.gameObject.activeSelf, cab = taxiButton != null && taxiButton.gameObject.activeSelf;
            bool list = picker != null && picker.gameObject.activeSelf;
            float left = v.width * -0.5f - o.x + 4f, right = v.width * 0.5f - o.x - 4f;
            float low = v.height * -0.5f - o.y + (list ? picker.offsetMax.y + 4f : 66f), high = v.height * 0.5f - o.y - PhoneStyle.StatusH - (strip && cab ? StripTop + 90f : strip || cab ? StripTop + 44f : StripTop);
            float sin = Mathf.Sin(angle * Mathf.Deg2Rad), cos = Mathf.Cos(angle * Mathf.Deg2Rad);
            int first = -1;
            for (int i = 0; i < labels.Length; i++) if (labelPlace[i] != null && ReferenceEquals(labelPlace[i], dest)) first = i;
            for (int k = first >= 0 ? -1 : 0; k < labels.Length; k++)
            {
                int i = k < 0 ? first : k;
                if ((k >= 0 && k == first) || labels[i] == null) continue;
                var d = (mt.ToLocal(labelPlace[i].Pos) - centre) * zoom;
                var at = new Vector2(d.x * cos - d.y * sin, d.x * sin + d.y * cos);
                // the mark goes with the picture; the destination has its pin instead. The label stands under it
                bool mark = i != first && Mathf.Abs(at.x) < v.width && Mathf.Abs(at.y) < v.height;
                if (marks[i].gameObject.activeSelf != mark) marks[i].gameObject.SetActive(mark);
                if (mark) marks[i].anchoredPosition = at;
                var c = new Vector2(at.x, at.y - (i == first ? 6f : LabelDrop) - LabelHeight * 0.5f);
                float gap = labelOn[i] ? 0f : LabelGap;
                var q = new Rect(c.x - labelWidth[i] * 0.5f - gap, c.y - LabelHeight * 0.5f - gap, labelWidth[i] + 2f * gap, LabelHeight + 2f * gap);
                bool on = q.xMin >= left && q.xMax <= right && q.yMin >= low && q.yMax <= high;
                if (on && first >= 0 && i != first && labelOn[first] && q.Overlaps(labelRect[first])) on = false;
                for (int j = 0; on && j < k; j++) if (j != first && labelOn[j] && q.Overlaps(labelRect[j])) on = false;
                if (on) { labelRect[i] = new Rect(c.x - labelWidth[i] * 0.5f, c.y - LabelHeight * 0.5f, labelWidth[i], LabelHeight); labels[i].anchoredPosition = c; }
                if (on != labelOn[i]) { labelOn[i] = on; labels[i].gameObject.SetActive(on); }
            }
        }

        void TogglePicker() { picker.gameObject.SetActive(!picker.gameObject.activeSelf); }

        void BuildPicker()
        {
            if (phone == null || phone.Places == null) return;
            float y = 0f;
            foreach (var p in phone.Places.places)
            {
                if (p == null) continue;
                var b = GameUi.Button("Place_" + p.id, pickerContent, null, Color.white);
                var rt = (RectTransform)b.transform;
                rt.anchorMin = new Vector2(0f, 1f); rt.anchorMax = new Vector2(1f, 1f); rt.pivot = new Vector2(0.5f, 1f);
                rt.offsetMin = new Vector2(8f, -y - 42f); rt.offsetMax = new Vector2(-8f, -y);
                var pin = PhoneUiBuilder.Mark("Pin", rt, skin, p.symbol, 30f, false);
                GameUi.Place(pin, new Vector2(0f, 0.5f), new Vector2(0f, 0.5f), new Vector2(10f, 0f), new Vector2(30f, 30f));
                var t = GameUi.Text("Name", rt, skin.fontMedium, 16f, p.routable ? PhoneStyle.MapCardText : PhoneStyle.MapSoft, TextAlignmentOptions.MidlineLeft, p.Label);
                GameUi.Stretch(t.rectTransform, 52f, 0f, 8f, 0f);
                var line = GameUi.Image("Line", rt, null, new Color(0f, 0f, 0f, 0.07f));
                line.rectTransform.anchorMin = Vector2.zero; line.rectTransform.anchorMax = new Vector2(1f, 0f); line.rectTransform.offsetMin = new Vector2(52f, -1.5f); line.rectTransform.offsetMax = new Vector2(-8f, -0.5f);
                var id = p.id;
                b.onClick.AddListener(() => { if (useMode) { SetDestination(id); picker.gameObject.SetActive(false); } });
                pickerRows.Add(b);
                y += 44f;
            }
            // the picker grows with its rows (the bus stops of transit B1 made 9): 46 title + rows + 56 for the Clear button
            picker.offsetMax = new Vector2(picker.offsetMax.x, picker.offsetMin.y + Mathf.Max(380f, 102f + y));
        }
    }
}
