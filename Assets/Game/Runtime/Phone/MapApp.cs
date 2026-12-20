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
        public const float OffRouteMetres = 8f, OffRouteSeconds = 2f, ArriveMetres = 12f, DiscoverMetres = 30f;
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
        public Button destButton, compassButton, clearButton;
        public Image compassIcon;
        public PhoneSkin skin;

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

        // ------------------------------------------------------------------ build
        public static void BuildUi(MapApp app, PhoneSkin skin)
        {
            app.skin = skin;
            var root = (RectTransform)app.transform;
            var bg = GameUi.Image("Bg", root, null, GameUi.Hex("#F1EEE8"), true); GameUi.Stretch(bg.rectTransform);
            app.viewport = GameUi.Stretch(GameUi.Rect("Viewport", root));
            app.viewport.gameObject.AddComponent<RectMask2D>();
            app.rotator = GameUi.Place(GameUi.Rect("Rotator", app.viewport), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0f, -70f), Vector2.zero);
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
            app.destPin = pin.rectTransform; app.destPin.anchorMin = app.destPin.anchorMax = new Vector2(0f, 1f); app.destPin.pivot = new Vector2(0.5f, 0.05f);
            app.destPin.sizeDelta = new Vector2(30f, 30f);
            pin.gameObject.SetActive(false);
            // player: cone + dot with a white ring, at the rotator origin
            app.playerMarker = GameUi.Place(GameUi.Rect("Player", app.viewport), new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0f, -70f), new Vector2(24f, 24f));
            var c = GameUi.Image("Cone", app.playerMarker, skin.cone, new Color(0.18f, 0.5f, 0.98f, 0.55f));
            app.cone = c.rectTransform; GameUi.Place(app.cone, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(120f, 120f));
            var ring = GameUi.Image("Ring", app.playerMarker, skin.circle, Color.white); GameUi.Stretch(ring.rectTransform, -4f, -4f, -4f, -4f);
            var dot = GameUi.Image("Dot", app.playerMarker, skin.circle, PhoneStyle.MapAccent); GameUi.Stretch(dot.rectTransform);
            // top card
            var card = GameUi.Image("Card", root, skin.round22, PhoneStyle.MapCard);
            var crt = card.rectTransform; crt.anchorMin = new Vector2(0f, 1f); crt.anchorMax = new Vector2(1f, 1f); crt.pivot = new Vector2(0.5f, 1f);
            crt.offsetMin = new Vector2(10f, -112f); crt.offsetMax = new Vector2(-10f, -10f);
            app.destName = GameUi.Text("Destination", card.transform, skin.fontBold, 18f, PhoneStyle.MapCardText, TextAlignmentOptions.TopLeft, "Choose a destination");
            GameUi.TopStrip(app.destName.rectTransform, 10f, 26f); app.destName.rectTransform.offsetMin += new Vector2(16f, 0f); app.destName.rectTransform.offsetMax -= new Vector2(16f, 0f);
            app.destName.enableWordWrapping = false;
            app.remaining = GameUi.Text("Remaining", card.transform, skin.fontMedium, 16f, PhoneStyle.MapSoft, TextAlignmentOptions.TopLeft, "");
            GameUi.TopStrip(app.remaining.rectTransform, 38f, 24f); app.remaining.rectTransform.offsetMin += new Vector2(16f, 0f);
            app.nextTurn = GameUi.Text("NextTurn", card.transform, skin.fontMedium, 16f, PhoneStyle.MapAccent, TextAlignmentOptions.TopLeft, "");
            GameUi.TopStrip(app.nextTurn.rectTransform, 64f, 24f); app.nextTurn.rectTransform.offsetMin += new Vector2(16f, 0f);
            app.nextTurn.enableWordWrapping = false;
            // buttons
            app.destButton = GameUi.Button("DestinationButton", root, skin.round22, PhoneStyle.MapAccent);
            GameUi.Place((RectTransform)app.destButton.transform, new Vector2(0f, 0f), new Vector2(0f, 0f), new Vector2(12f, 14f), new Vector2(170f, 44f));
            var dl = GameUi.Text("Label", app.destButton.transform, skin.fontBold, 16f, Color.white, TextAlignmentOptions.Center, "Destination");
            GameUi.Stretch(dl.rectTransform);
            app.compassButton = GameUi.Button("Compass", root, skin.circle, Color.white);
            GameUi.Place((RectTransform)app.compassButton.transform, new Vector2(1f, 0f), new Vector2(1f, 0f), new Vector2(-12f, 14f), new Vector2(44f, 44f));
            app.compassIcon = GameUi.Image("North", app.compassButton.transform, skin.north, GameUi.Hex("#E4572E"));
            GameUi.Place(app.compassIcon.rectTransform, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(24f, 24f));
            // destination picker
            var pk = GameUi.Image("Picker", root, skin.round22, Color.white, true);
            app.picker = pk.rectTransform; app.picker.anchorMin = new Vector2(0f, 0f); app.picker.anchorMax = new Vector2(1f, 0f); app.picker.pivot = new Vector2(0.5f, 0f);
            app.picker.offsetMin = new Vector2(8f, 66f); app.picker.offsetMax = new Vector2(-8f, 66f + 380f);
            var ph = GameUi.Text("Title", app.picker, skin.fontBold, 16f, PhoneStyle.MapSoft, TextAlignmentOptions.MidlineLeft, "Where to?");
            GameUi.TopStrip(ph.rectTransform, 6f, 30f); ph.rectTransform.offsetMin += new Vector2(16f, 0f);
            app.pickerContent = GameUi.Stretch(GameUi.Rect("Rows", app.picker), 0f, 50f, 0f, 40f);
            app.clearButton = GameUi.Button("Clear", app.picker, skin.round12, GameUi.Hex("#EFEBE4"));
            GameUi.Place((RectTransform)app.clearButton.transform, new Vector2(0.5f, 0f), new Vector2(0.5f, 0f), new Vector2(0f, 8f), new Vector2(160f, 36f));
            var cl = GameUi.Text("Label", app.clearButton.transform, skin.fontMedium, 15f, PhoneStyle.MapCardText, TextAlignmentOptions.Center, "Clear route");
            GameUi.Stretch(cl.rectTransform);
            app.picker.gameObject.SetActive(false);
        }

        // ------------------------------------------------------------------ run time
        public override void Init(PhoneController pc)
        {
            base.Init(pc);
            var g = pc.Graph;
            mt = g != null ? g.map : default(MapTransform);
            mapImage.texture = night && mapNight != null ? mapNight : mapDay;
            mapImage.rectTransform.sizeDelta = new Vector2(mt.width, mt.height);
            route.rectTransform.sizeDelta = new Vector2(mt.width, mt.height);
            destButton.onClick.AddListener(() => { if (useMode) TogglePicker(); });
            compassButton.onClick.AddListener(() => { if (useMode) HeadingUp = !HeadingUp; });
            clearButton.onClick.AddListener(() => { if (useMode) { SetDestination(null); picker.gameObject.SetActive(false); } });
            BuildPicker();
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

        protected override void OnShow() { shownZoom = -1f; RefreshCard(true); }

        public override void OnPhoneState(PhoneState s) { if (s != PhoneState.Use && picker != null) picker.gameObject.SetActive(false); }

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
        /// to it like a place (walk graph A*, pin, remaining distance, next turn). SetDestination(placeId) or null replaces / clears it.</summary>
        public void SetDestinationPoint(Vector2 xz, string label)
        {
            pointDest.id = ""; pointDest.name_ja = ""; pointDest.gloss = string.IsNullOrEmpty(label) ? "Pin" : label;
            pointDest.x = xz.x; pointDest.z = xz.y; pointDest.routeX = xz.x; pointDest.routeZ = xz.y; pointDest.routable = true;
            dest = pointDest;
            if (GameState.Data != null) GameState.Data.phone.destinationId = "";
            path.Clear(); kinds.Clear(); RouteLength = -1f; route.SetRoute(null);
            Recompute();
            RefreshCard(true);
        }

        void Recompute()
        {
            Vector2 me; float yaw;
            var lp = mt.ToLocal(dest.Pos);
            destPin.anchoredPosition = lp;
            destPin.gameObject.SetActive(true);
            path.Clear(); kinds.Clear(); RouteLength = -1f; route.SetRoute(null);
            if (!dest.routable || !PlayerPose(out me, out yaw) || phone == null || phone.Graph == null) return;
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

        /// <summary>Player position (x, z) and compass yaw (0 = north, clockwise) from the player and the active camera.</summary>
        public static bool PlayerPose(out Vector2 pos, out float yaw)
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
            useMode = use;
            if (use) PadZoom();
            Vector2 me; float yaw;
            if (!PlayerPose(out me, out yaw) || !mt.Valid) return;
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
                    if (shownMetres != 0) { shownMetres = 0; remaining.text = "Arrived"; nextTurn.text = "You have arrived"; }
                    return;
                }
                int m10 = Mathf.RoundToInt(rem / 10f);
                if (m10 != shownMetres) { shownMetres = m10; remaining.text = RouteGuide.RemainingText(rem); }
                string nt = RouteGuide.NextTurn(path, kinds, along, dest.Label);
                if (nt != nextTurn.text) nextTurn.text = nt;
            }
        }

        void RefreshCard(bool force)
        {
            shownMetres = -1;
            if (dest == null) { destName.text = "Choose a destination"; remaining.text = ""; nextTurn.text = ""; destPin.gameObject.SetActive(false); return; }
            destName.text = dest.Label;
            if (!dest.routable) { remaining.text = "No walking route"; nextTurn.text = "No walking route: road works"; }
            else if (RouteLength < 0f) { remaining.text = ""; nextTurn.text = "No route"; }
            else { remaining.text = RouteGuide.RemainingText(RouteLength); nextTurn.text = ""; }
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
                rt.offsetMin = new Vector2(8f, -y - 40f); rt.offsetMax = new Vector2(-8f, -y);
                var pin = GameUi.Image("Pin", rt, skin.pin, p.routable ? PhoneStyle.MapAccent : PhoneStyle.MapSoft);
                GameUi.Place(pin.rectTransform, new Vector2(0f, 0.5f), new Vector2(0f, 0.5f), new Vector2(8f, 0f), new Vector2(20f, 20f));
                var t = GameUi.Text("Name", rt, skin.fontMedium, 16f, PhoneStyle.MapCardText, TextAlignmentOptions.MidlineLeft, p.Label);
                GameUi.Stretch(t.rectTransform, 38f, 0f, 8f, 0f);
                var id = p.id;
                b.onClick.AddListener(() => { if (useMode) { SetDestination(id); picker.gameObject.SetActive(false); } });
                pickerRows.Add(b);
                y += 42f;
            }
        }
    }
}
