// ShareApp.cs  -  のりば (Noriba), the phone app of the rental e-scooters (Design/Scooter/BUILD_PROMPT.md 7, stage SC2; answers 3, 6, 7
// in section 2). The 4th phone app (key 4, dock icon の, violet accent from share.json). It shows ShareSystem / ShareModel and drives
// them only through their public API; it owns no rental state (a save holds the model, the app rebuilds from it).
//   Sign-up   first use: an age tap ("I am 16 or older"), then the 6-question rules quiz from share.json, one question per screen,
//             3 answers; every answer must be right, a wrong set shows which questions were wrong and allows a retry. With the quiz
//             option off (GameSettings.shareQuiz -> ShareModel.QuizRequired) the age tap signs up at once. Model.SignUp(quizPassed).
//   Ports     every share.json port (the core ports and the list-only station port, always full / 0 scooters): name, distance from
//             the player, free scooters, free slots and a battery bar text per docked scooter (■■■□). A port page: Route (a point
//             destination for みちしるべ, MapApp.SetDestinationPoint, then the map), Reserve (the best-battery free scooter for
//             reserveMinutes; the minutes left are shown) and Rent (ShareSystem.RentFromApp) only within portRadius of the port,
//             else the button reads "Go to the port".
//   Ride      while a rental runs: minutes on the meter, fare so far (Model.Fare), battery %, pavement / road mode, the nearest port
//             with a free slot and its distance, Temporary stop / Resume (only while not riding), End ride (only when
//             ShareSystem.CanReturnNow; else the hint "Park in a free slot at a port").
//   Return    after End ride: "Take photo" renders ONE frame of the walking camera into a 256 x 144 RenderTexture (allocated once,
//             reused), shows it, calls ShareSystem.Return(true) and shows the receipt (receipt only: nothing is paid, no payment line).
//   Receipts  the last 5 from Model.Data.receipts.
// Works without a ShareSystem in the scene ("Service not available here"). Binds to ShareSystem.I lazily (the phone wakes first).
// Text only on change: Model.Changed / SlotChanged mark the page dirty (refreshed in the next visible Tick), and a 0.5 s timer re-texts
// distances, the meter minutes, the fare, the battery and the reservation minutes only when their rounded value changes. No LINQ,
// no Find, no per-frame allocation (the timer path builds a string only when a shown value changed).
using System;
using System.Globalization;
using System.Text;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace Game
{
    public enum ShareAppPage { Unavailable = 0, SignUp = 1, Ports = 2, Port = 3, Ride = 4, Return = 5, Receipts = 6 }
    public enum ShareSignUpStep { Age = 0, Quiz = 1, Result = 2 }

    public sealed class ShareApp : PhoneApp
    {
        public const string AppId = "share";
        public const int MaxPortRows = 6, MaxAnswers = 3, MaxReceiptRows = 5, PhotoWidth = 256, PhotoHeight = 144;
        public const float LiveSeconds = 0.5f;                    // distances / meter / battery: at most 2 re-texts per second
        public static readonly string[] BarText = { "□□□□", "■□□□", "■■□□", "■■■□", "■■■■" };

        [Header("Built objects (PhoneUiBuilder / BuildUi)")]
        public PhoneSkin skin;
        public TextMeshProUGUI title;
        public Button backButton;
        public RectTransform pageUnavailable, pageSignUp, pagePorts, pagePort, pageRide, pageReturn, pageReceipts;
        // sign-up
        public RectTransform ageGroup, quizGroup, resultGroup;
        public TextMeshProUGUI ageTitle, ageBody, ageNote, quizProgress, quizQuestion, resultTitle, resultBody;
        public Button ageButton, retryButton;
        public Button[] answerButtons = new Button[0];
        public TextMeshProUGUI[] answerTexts = new TextMeshProUGUI[0];
        // ports list
        public TextMeshProUGUI portsTitle, reservationText;
        public Button[] portRows = new Button[0];
        public TextMeshProUGUI[] portRowLetter = new TextMeshProUGUI[0], portRowName = new TextMeshProUGUI[0], portRowInfo = new TextMeshProUGUI[0], portRowBars = new TextMeshProUGUI[0];
        public Button receiptsButton;
        // one port
        public TextMeshProUGUI portName, portDistance, portScooters, portSlots, portStatus;
        public Button routeButton, reserveButton, rentButton;
        public TextMeshProUGUI reserveLabel, rentLabel;
        // ride
        public TextMeshProUGUI rideVehicle, rideMinutes, rideFare, rideBattery, rideMode, rideNearest, rideState, rideHint;
        public Button stopButton, endButton;
        public TextMeshProUGUI stopLabel;
        // return
        public RawImage photo;
        public TextMeshProUGUI photoHint, receiptText, returnStatus;
        public RectTransform receiptPaper;
        public Button photoButton, doneButton;
        // receipts
        public TextMeshProUGUI receiptsEmpty;
        public RectTransform[] receiptCards = new RectTransform[0];
        public TextMeshProUGUI[] receiptRows = new TextMeshProUGUI[0];
        public TextMeshProUGUI unavailableText;

        // ---- state (run time)
        public ShareAppPage Page { get; private set; } = ShareAppPage.Unavailable;
        public ShareSignUpStep SignUpStep { get; private set; } = ShareSignUpStep.Age;
        public int QuizIndex { get; private set; }
        public int WrongCount { get; private set; }
        /// <summary>The port shown on the Port page (share.json id), or empty.</summary>
        public string SelectedPort { get; private set; } = "";
        /// <summary>The last line an action left on the page (a rent failure, "Reserved"), or empty.</summary>
        public string Status { get; private set; } = "";
        /// <summary>The receipt of the ride just returned (Return page), or null.</summary>
        public ShareReceipt LastReceipt { get; private set; }
        public RenderTexture PhotoTexture { get { return photoRt; } }
        public ShareSystem System { get { return system; } }
        public bool EndRideEnabled { get { return endButton != null && endButton.interactable; } }
        public bool RentEnabled { get { return rentButton != null && rentButton.interactable; } }

        ShareSystem system; ShareModel model; bool pinned;
        Action onChanged; Action<string, int> onSlot;
        bool dirty = true;
        ShareAppPage view = ShareAppPage.Ports;                   // where the user is when no rental / sign-up takes the screen
        int returnStage;                                          // 0 none, 1 End ride pressed (photo button), 2 receipt shown
        int[] answers = new int[0];
        float liveT;
        RenderTexture photoRt;
        readonly StringBuilder sb = new StringBuilder(128);
        // shown values (re-text only on change)
        readonly int[] shownDist = new int[MaxPortRows], shownFree = new int[MaxPortRows], shownSlots = new int[MaxPortRows];
        int shownPortDist = -2, shownResMin = -2, shownMin = -1, shownFare = -1, shownPct = -1, shownNearPort = -2, shownNearDist = -2;
        int shownWithin = -1, shownMode = -1, shownCanReturn = -1, shownRidden = -1, shownStop = -1;
        readonly Button[] walk = new Button[12];
        int walkCount, walkIndex;

        ShareContent C { get { return system != null ? system.Content : ShareContent.Current; } }
        static double Now { get { return GameState.Data != null ? GameState.Data.playSeconds : 0.0; } }

        // ================================================================== build (edit mode, PhoneUiBuilder)
        public static void BuildUi(ShareApp app, PhoneSkin skin)
        {
            app.skin = skin;
            var c = ShareContent.Current;
            var accent = c.Accent;
            var root = (RectTransform)app.transform;
            var bg = GameUi.Image("Bg", root, null, PhoneStyle.ShareBg, true); GameUi.Stretch(bg.rectTransform);
            var header = GameUi.TopStrip(GameUi.Rect("Header", root), 0f, 54f);
            var hb = GameUi.Image("Bg", header, null, accent); GameUi.Stretch(hb.rectTransform);
            app.backButton = GameUi.Button("Back", header, skin.back, Color.white);
            GameUi.Place((RectTransform)app.backButton.transform, new Vector2(0f, 0.5f), new Vector2(0f, 0.5f), new Vector2(10f, 0f), new Vector2(28f, 28f));
            app.title = GameUi.Text("Title", header, skin.fontBold, 20f, Color.white, TextAlignmentOptions.MidlineLeft, c.appLabel);
            GameUi.Stretch(app.title.rectTransform, 48f, 0f, 16f, 0f);

            RectTransform MakePage(string n) { var p = GameUi.Stretch(GameUi.Rect(n, root), 0f, 0f, 0f, 54f); p.gameObject.SetActive(false); return p; }

            // ---- unavailable
            app.pageUnavailable = MakePage("Unavailable");
            app.unavailableText = Txt("Text", app.pageUnavailable, skin.fontMedium, 17f, PhoneStyle.ShareSoft, TextAlignmentOptions.Center, "Service not available here");
            GameUi.Stretch(app.unavailableText.rectTransform, 24f, 0f, 24f, 0f);

            // ---- sign-up: age, quiz, result
            app.pageSignUp = MakePage("SignUp");
            app.ageGroup = GameUi.Stretch(GameUi.Rect("Age", app.pageSignUp));
            var badgeArt = GameUi.Image("Art", app.ageGroup, skin.appShare != null ? skin.appShare : skin.round22, skin.appShare != null ? Color.white : accent);
            GameUi.Place(badgeArt.rectTransform, new Vector2(0f, 1f), new Vector2(0f, 1f), new Vector2(24f, -34f), new Vector2(84f, 84f));
            app.ageTitle = Top(Txt("Title", app.ageGroup, skin.fontBold, 24f, PhoneStyle.ShareText, TextAlignmentOptions.TopLeft, "Rent an e-scooter"), 142f, 36f, 24f);
            app.ageBody = Top(Txt("Body", app.ageGroup, skin.font, 16f, PhoneStyle.ShareText, TextAlignmentOptions.TopLeft,
                "Pick one up at a port, ride, then park it in a free slot to end the ride."), 186f, 72f, 24f);
            app.ageButton = Bottom(BtnLabel("Confirm", app.ageGroup, skin, accent, Color.white, "I am 16 or older", out _), 24f, 52f);
            app.ageNote = Top(Txt("Note", app.ageGroup, skin.font, PhoneStyle.MinText, PhoneStyle.ShareSoft, TextAlignmentOptions.TopLeft, ""), 268f, 66f, 24f);
            app.quizGroup = GameUi.Stretch(GameUi.Rect("Quiz", app.pageSignUp));
            app.quizProgress = Top(Txt("Progress", app.quizGroup, skin.fontMedium, PhoneStyle.MinText, accent, TextAlignmentOptions.TopLeft, "Question 1 of 6"), 22f, 22f);
            app.quizQuestion = Top(Txt("Question", app.quizGroup, skin.fontBold, 19f, PhoneStyle.ShareText, TextAlignmentOptions.TopLeft, ""), 52f, 112f);
            app.answerButtons = new Button[MaxAnswers]; app.answerTexts = new TextMeshProUGUI[MaxAnswers];
            for (int i = 0; i < MaxAnswers; i++)
            {
                var b = BtnLabel("Answer" + i, app.quizGroup, skin, PhoneStyle.ShareCard, PhoneStyle.ShareText, "", out app.answerTexts[i]);
                app.answerTexts[i].alignment = TextAlignmentOptions.MidlineLeft; GameUi.Stretch(app.answerTexts[i].rectTransform, 16f, 0f, 12f, 0f);
                var brt = (RectTransform)b.transform;
                brt.anchorMin = new Vector2(0f, 1f); brt.anchorMax = new Vector2(1f, 1f); brt.pivot = new Vector2(0.5f, 1f);
                brt.offsetMin = new Vector2(16f, -186f - i * 62f - 54f); brt.offsetMax = new Vector2(-16f, -186f - i * 62f);
                app.answerButtons[i] = b;
            }
            app.resultGroup = GameUi.Stretch(GameUi.Rect("Result", app.pageSignUp));
            app.resultTitle = Top(Txt("Title", app.resultGroup, skin.fontBold, 22f, PhoneStyle.ShareText, TextAlignmentOptions.TopLeft, "Not quite"), 30f, 36f, 24f);
            app.resultBody = Top(Txt("Body", app.resultGroup, skin.font, 16f, PhoneStyle.ShareText, TextAlignmentOptions.TopLeft, ""), 74f, 96f, 24f);
            app.retryButton = Bottom(BtnLabel("Retry", app.resultGroup, skin, accent, Color.white, "Try again", out _), 24f, 52f);

            // ---- ports list
            app.pagePorts = MakePage("Ports");
            app.portsTitle = Top(Txt("Title", app.pagePorts, skin.fontMedium, 16f, PhoneStyle.ShareSoft, TextAlignmentOptions.MidlineLeft, "Ports"), 8f, 24f);
            app.portRows = new Button[MaxPortRows];
            app.portRowLetter = new TextMeshProUGUI[MaxPortRows]; app.portRowName = new TextMeshProUGUI[MaxPortRows];
            app.portRowInfo = new TextMeshProUGUI[MaxPortRows]; app.portRowBars = new TextMeshProUGUI[MaxPortRows];
            for (int i = 0; i < MaxPortRows; i++)
            {
                var b = GameUi.Button("Row" + i, app.pagePorts, skin.round12, PhoneStyle.ShareCard);
                var rt = (RectTransform)b.transform;
                rt.anchorMin = new Vector2(0f, 1f); rt.anchorMax = new Vector2(1f, 1f); rt.pivot = new Vector2(0.5f, 1f);
                rt.offsetMin = new Vector2(12f, -38f - i * 92f - 84f); rt.offsetMax = new Vector2(-12f, -38f - i * 92f);
                PhoneUiBuilder.Drop(b.targetGraphic, 1.2f, 0.07f);
                var badge = GameUi.Image("Badge", rt, skin.circle, accent);
                GameUi.Place(badge.rectTransform, new Vector2(0f, 1f), new Vector2(0f, 1f), new Vector2(12f, -10f), new Vector2(30f, 30f));
                app.portRowLetter[i] = Txt("Letter", badge.transform, skin.fontBold, 16f, Color.white, TextAlignmentOptions.Center, "");
                GameUi.Stretch(app.portRowLetter[i].rectTransform);
                app.portRowName[i] = Row(Txt("Name", rt, skin.fontBold, 16f, PhoneStyle.ShareText, TextAlignmentOptions.MidlineLeft, ""), 8f, 24f, 50f);
                app.portRowName[i].textWrappingMode = TextWrappingModes.NoWrap;
                app.portRowInfo[i] = Row(Txt("Info", rt, skin.fontMedium, 16f, PhoneStyle.ShareSoft, TextAlignmentOptions.MidlineLeft, ""), 32f, 24f, 50f);   // 24 high: the fallback glyph (·) line must fit (ui_stress sc1)
                app.portRowInfo[i].textWrappingMode = TextWrappingModes.NoWrap;
                app.portRowBars[i] = Row(Txt("Bars", rt, skin.fontMedium, 16f, accent, TextAlignmentOptions.MidlineLeft, ""), 56f, 24f, 50f);
                app.portRowBars[i].textWrappingMode = TextWrappingModes.NoWrap;
                app.portRows[i] = b;
                rt.gameObject.SetActive(false);
            }
            app.reservationText = Txt("Reservation", app.pagePorts, skin.fontMedium, PhoneStyle.MinText, accent, TextAlignmentOptions.MidlineLeft, "");
            GameUi.BottomStrip(app.reservationText.rectTransform, 62f, 24f); Inset(app.reservationText.rectTransform, 16f);
            app.receiptsButton = Bottom(BtnLabel("Receipts", app.pagePorts, skin, PhoneStyle.ShareCard, accent, "Receipts", out _), 10f, 44f);

            // ---- one port
            app.pagePort = MakePage("Port");
            Card(app.pagePort, skin, 98f, 182f);
            app.portName = Top(Txt("Name", app.pagePort, skin.fontBold, 20f, PhoneStyle.ShareText, TextAlignmentOptions.TopLeft, ""), 14f, 54f);
            app.portDistance = Top(Txt("Distance", app.pagePort, skin.fontMedium, 16f, PhoneStyle.ShareSoft, TextAlignmentOptions.TopLeft, ""), 70f, 22f);
            app.portScooters = Top(Txt("Scooters", app.pagePort, skin.fontMedium, 16f, PhoneStyle.ShareText, TextAlignmentOptions.TopLeft, ""), 110f, 134f, 26f);
            app.portSlots = Top(Txt("Slots", app.pagePort, skin.fontMedium, 16f, PhoneStyle.ShareSoft, TextAlignmentOptions.TopLeft, ""), 248f, 24f, 26f);
            app.portStatus = Top(Txt("Status", app.pagePort, skin.fontMedium, PhoneStyle.MinText, accent, TextAlignmentOptions.TopLeft, ""), 292f, 44f);
            app.rentButton = Bottom(BtnLabel("Rent", app.pagePort, skin, accent, Color.white, "Rent", out app.rentLabel), 122f, 48f);
            app.reserveButton = Bottom(BtnLabel("Reserve", app.pagePort, skin, PhoneStyle.ShareCard, accent, "Reserve", out app.reserveLabel), 66f, 48f);
            app.routeButton = Bottom(BtnLabel("Route", app.pagePort, skin, PhoneStyle.ShareCard, accent, "Route", out _), 10f, 48f);

            // ---- ride
            app.pageRide = MakePage("Ride");
            Card(app.pageRide, skin, 12f, 128f); Card(app.pageRide, skin, 150f, 146f);
            app.rideVehicle = Top(Txt("Vehicle", app.pageRide, skin.fontMedium, 16f, PhoneStyle.ShareSoft, TextAlignmentOptions.TopLeft, ""), 22f, 25f, 26f);
            app.rideMinutes = Top(Txt("Minutes", app.pageRide, skin.fontBold, 42f, accent, TextAlignmentOptions.TopLeft, "0 min"), 45f, 56f, 26f);
            app.rideFare = Top(Txt("Fare", app.pageRide, skin.fontMedium, 18f, PhoneStyle.ShareText, TextAlignmentOptions.TopLeft, ""), 102f, 28f, 26f);
            app.rideBattery = Top(Txt("Battery", app.pageRide, skin.fontMedium, 16f, PhoneStyle.ShareText, TextAlignmentOptions.TopLeft, ""), 160f, 25f, 26f);   // 1.45 em: "·" comes from the fallback font (C-51)
            app.rideMode = Top(Txt("Mode", app.pageRide, skin.fontMedium, 16f, PhoneStyle.ShareText, TextAlignmentOptions.TopLeft, ""), 187f, 25f, 26f);
            app.rideState = Top(Txt("State", app.pageRide, skin.fontMedium, 16f, PhoneStyle.ShareSoft, TextAlignmentOptions.TopLeft, ""), 214f, 25f, 26f);
            app.rideNearest = Top(Txt("Nearest", app.pageRide, skin.fontMedium, PhoneStyle.MinText, PhoneStyle.ShareSoft, TextAlignmentOptions.TopLeft, ""), 242f, 46f, 26f);
            app.rideHint = Txt("Hint", app.pageRide, skin.fontMedium, PhoneStyle.MinText, PhoneStyle.ShareWarn, TextAlignmentOptions.BottomLeft, "Park in a free slot at a port");
            GameUi.BottomStrip(app.rideHint.rectTransform, 126f, 40f); Inset(app.rideHint.rectTransform, 16f);
            app.stopButton = Bottom(BtnLabel("TemporaryStop", app.pageRide, skin, PhoneStyle.ShareCard, accent, "Temporary stop", out app.stopLabel), 66f, 48f);
            app.endButton = Bottom(BtnLabel("EndRide", app.pageRide, skin, accent, Color.white, "End ride", out _), 10f, 48f);

            // ---- return: photo, then the receipt
            app.pageReturn = MakePage("Return");
            Top(Txt("Title", app.pageReturn, skin.fontBold, 20f, PhoneStyle.ShareText, TextAlignmentOptions.TopLeft, "End ride"), 14f, 28f);
            var frame = GameUi.Image("PhotoFrame", app.pageReturn, null, GameUi.Hex("#2A2733"));
            GameUi.Place(frame.rectTransform, new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), new Vector2(0f, -50f), new Vector2(384f, 216f));
            app.photo = GameUi.Raw("Photo", frame.transform, null, Color.white); GameUi.Stretch(app.photo.rectTransform);
            app.photoHint = Txt("Hint", frame.transform, skin.fontMedium, 16f, new Color(1f, 1f, 1f, 0.8f), TextAlignmentOptions.Center, "Take a photo of the scooter in its slot");
            GameUi.Stretch(app.photoHint.rectTransform, 24f, 0f, 24f, 0f);
            app.receiptPaper = Card(app.pageReturn, skin, 280f, 214f);
            app.receiptText = Top(Txt("Receipt", app.pageReturn, skin.fontMedium, PhoneStyle.MinText, PhoneStyle.ShareText, TextAlignmentOptions.TopLeft, ""), 292f, 194f, 28f);
            app.returnStatus = Txt("Status", app.pageReturn, skin.fontMedium, PhoneStyle.MinText, PhoneStyle.ShareWarn, TextAlignmentOptions.BottomLeft, "");
            GameUi.BottomStrip(app.returnStatus.rectTransform, 66f, 40f); Inset(app.returnStatus.rectTransform, 16f);
            app.photoButton = Bottom(BtnLabel("TakePhoto", app.pageReturn, skin, accent, Color.white, "Take photo", out _), 10f, 48f);
            app.doneButton = Bottom(BtnLabel("Done", app.pageReturn, skin, accent, Color.white, "Done", out _), 10f, 48f);

            // ---- receipts
            app.pageReceipts = MakePage("Receipts");
            Top(Txt("Title", app.pageReceipts, skin.fontMedium, 16f, PhoneStyle.ShareSoft, TextAlignmentOptions.MidlineLeft, "Receipts"), 8f, 24f);
            app.receiptsEmpty = Top(Txt("Empty", app.pageReceipts, skin.fontMedium, 16f, PhoneStyle.ShareSoft, TextAlignmentOptions.TopLeft, "No rides yet"), 44f, 24f);
            app.receiptCards = new RectTransform[MaxReceiptRows]; app.receiptRows = new TextMeshProUGUI[MaxReceiptRows];
            for (int i = 0; i < MaxReceiptRows; i++)
            {
                var card = GameUi.Image("Card" + i, app.pageReceipts, skin.round12, PhoneStyle.ShareCard);
                var rt = card.rectTransform;
                rt.anchorMin = new Vector2(0f, 1f); rt.anchorMax = new Vector2(1f, 1f); rt.pivot = new Vector2(0.5f, 1f);
                rt.offsetMin = new Vector2(12f, -38f - i * 100f - 92f); rt.offsetMax = new Vector2(-12f, -38f - i * 100f);
                app.receiptRows[i] = Txt("Text", rt, skin.fontMedium, 16f, PhoneStyle.ShareText, TextAlignmentOptions.TopLeft, "");
                GameUi.Stretch(app.receiptRows[i].rectTransform, 14f, 8f, 14f, 10f);
                app.receiptCards[i] = rt;
                rt.gameObject.SetActive(false);
            }
        }

        static TextMeshProUGUI Txt(string n, Transform p, TMP_FontAsset f, float size, Color col, TextAlignmentOptions a, string s)
        {
            return GameUi.Text(n, p, f, size, col, a, s);
        }

        static void Inset(RectTransform rt, float x) { rt.offsetMin += new Vector2(x, 0f); rt.offsetMax -= new Vector2(x, 0f); }
        static TextMeshProUGUI Top(TextMeshProUGUI t, float y, float h, float inset = 16f) { GameUi.TopStrip(t.rectTransform, y, h); Inset(t.rectTransform, inset); return t; }
        /// <summary>A white card behind a group of lines.</summary>
        static RectTransform Card(RectTransform page, PhoneSkin skin, float y, float h)
        {
            var im = GameUi.Image("Card", page, skin.round12, PhoneStyle.ShareCard); GameUi.TopStrip(im.rectTransform, y, h); Inset(im.rectTransform, 12f);
            PhoneUiBuilder.Drop(im, 1.2f, 0.07f);
            return im.rectTransform;
        }
        static TextMeshProUGUI Row(TextMeshProUGUI t, float y, float h, float left)
        {
            GameUi.TopStrip(t.rectTransform, y, h);
            t.rectTransform.offsetMin += new Vector2(left, 0f); t.rectTransform.offsetMax -= new Vector2(12f, 0f);
            return t;
        }
        static Button Bottom(Button b, float y, float h) { var rt = (RectTransform)b.transform; GameUi.BottomStrip(rt, y, h); Inset(rt, 16f); return b; }

        static Button BtnLabel(string n, Transform p, PhoneSkin skin, Color bg, Color fg, string label, out TextMeshProUGUI text)
        {
            var b = GameUi.Button(n, p, skin.round22, bg);
            text = GameUi.Text("Label", b.transform, skin.fontBold, 16f, fg, TextAlignmentOptions.Center, label);
            GameUi.Stretch(text.rectTransform, 12f, 0f, 12f, 0f);
            text.textWrappingMode = TextWrappingModes.NoWrap;
            return b;
        }

        public override Color StatusBack { get { return ShareContent.Current.Accent; } }

        // ================================================================== run time
        public override void Init(PhoneController pc)
        {
            base.Init(pc);
            if (onChanged == null) onChanged = MarkDirty;
            if (onSlot == null) onSlot = OnSlotChanged;
            Listen(backButton, Back);
            Listen(ageButton, ConfirmAge);
            Listen(retryButton, RetryQuiz);
            for (int i = 0; i < answerButtons.Length; i++) { int k = i; if (answerButtons[i] != null) answerButtons[i].onClick.AddListener(() => Answer(k)); }
            for (int i = 0; i < portRows.Length; i++) { int k = i; if (portRows[i] != null) portRows[i].onClick.AddListener(() => SelectPortRow(k)); }
            Listen(receiptsButton, OpenReceipts);
            Listen(routeButton, () => RouteTo(SelectedPort));
            Listen(reserveButton, () => ReserveAt(SelectedPort));
            Listen(rentButton, () => RentAt(SelectedPort));
            Listen(stopButton, ToggleTemporaryStop);
            Listen(endButton, EndRide);
            Listen(photoButton, TakePhoto);
            Listen(doneButton, CloseReceipt);
            EnsureBound();
            Refresh();
        }

        static void Listen(Button b, UnityEngine.Events.UnityAction a) { if (b != null) b.onClick.AddListener(a); }

        /// <summary>Binds to a given rental service (tests, or a scene that wants a specific one); null = follow ShareSystem.I again.</summary>
        public void Bind(ShareSystem s)
        {
            pinned = s != null;
            Attach(s != null ? s : ShareSystem.I);
            Refresh();
        }

        void EnsureBound()
        {
            if (pinned && system == null) pinned = false;                     // the pinned service was destroyed
            if (!pinned && !ReferenceEquals(system, ShareSystem.I)) Attach(ShareSystem.I);
            else if (system != null && !ReferenceEquals(model, system.Model)) Attach(system);
        }

        void Attach(ShareSystem s)
        {
            if (model != null && onChanged != null) model.Changed -= onChanged;
            if (!ReferenceEquals(system, null) && system != null && onSlot != null) system.SlotChanged -= onSlot;
            system = s;
            model = s != null ? s.Model : null;
            if (onChanged == null) onChanged = MarkDirty;
            if (onSlot == null) onSlot = OnSlotChanged;
            if (model != null) model.Changed += onChanged;
            if (system != null) system.SlotChanged += onSlot;
            if (title != null) { string l = C.appLabel; if (title.text != l) title.text = l; }
            dirty = true;
        }

        void MarkDirty() { dirty = true; }
        void OnSlotChanged(string port, int slot) { dirty = true; }

        void OnDestroy()
        {
            if (model != null && onChanged != null) model.Changed -= onChanged;
            if (system != null && onSlot != null) system.SlotChanged -= onSlot;
            if (photoRt != null) { if (photo != null && photo.texture == photoRt) photo.texture = null; photoRt.Release(); Destroy(photoRt); photoRt = null; }
        }

        protected override void OnShow() { EnsureBound(); Refresh(); }

        public override void Rebind()
        {
            view = ShareAppPage.Ports; returnStage = 0; SelectedPort = ""; Status = ""; LastReceipt = null;
            SignUpStep = ShareSignUpStep.Age; QuizIndex = 0; WrongCount = 0;
            dirty = true;
            if (Visible) Refresh();
        }

        public override void Tick(float unscaledDt, bool use)
        {
            EnsureBound();
            if (dirty) Refresh();
            liveT += unscaledDt;
            if (liveT >= LiveSeconds) { liveT = 0f; UpdateLive(false); }
        }

        // ================================================================== page choice
        ShareAppPage Decide()
        {
            if (system == null || model == null) return ShareAppPage.Unavailable;
            if (returnStage == 2) return ShareAppPage.Return;                  // the receipt stays until Done
            if (model.HasRental)                                               // a rental always shows the ride (review R1 #9)
            {
                if (returnStage == 1 && system.CanReturnNow) return ShareAppPage.Return;
                returnStage = 0;
                return ShareAppPage.Ride;
            }
            if (!model.SignedUp) return ShareAppPage.SignUp;
            returnStage = 0;
            return view;
        }

        /// <summary>Rebuilds the shown page from the model (on Changed, on show, after an action). Builds strings: not per frame.</summary>
        public void Refresh()
        {
            dirty = false;
            var p = Decide();
            if (p != Page) { Page = p; walkIndex = 0; }
            SetActive(pageUnavailable, p == ShareAppPage.Unavailable);
            SetActive(pageSignUp, p == ShareAppPage.SignUp);
            SetActive(pagePorts, p == ShareAppPage.Ports);
            SetActive(pagePort, p == ShareAppPage.Port);
            SetActive(pageRide, p == ShareAppPage.Ride);
            SetActive(pageReturn, p == ShareAppPage.Return);
            SetActive(pageReceipts, p == ShareAppPage.Receipts);
            bool back = p == ShareAppPage.Port || p == ShareAppPage.Receipts || (p == ShareAppPage.SignUp && SignUpStep != ShareSignUpStep.Age);
            SetActive(backButton, back);
            if (title != null) { var o = title.rectTransform.offsetMin; title.rectTransform.offsetMin = new Vector2(back ? 50f : 20f, o.y); }      // beside the arrow, else on the page's own edge
            switch (p)
            {
                case ShareAppPage.SignUp: FillSignUp(); break;
                case ShareAppPage.Ports: FillPorts(); break;
                case ShareAppPage.Port: FillPort(); break;
                case ShareAppPage.Ride: FillRide(); break;
                case ShareAppPage.Return: FillReturn(); break;
                case ShareAppPage.Receipts: FillReceipts(); break;
            }
            UpdateLive(true);
            CollectWalk();
        }

        static void SetActive(Component c, bool on) { if (c != null && c.gameObject.activeSelf != on) c.gameObject.SetActive(on); }
        static void SetText(TextMeshProUGUI t, string s) { if (t != null && t.text != s) t.text = s; }
        static void SetInteractable(Button b, bool on) { if (b != null && b.interactable != on) b.interactable = on; }

        // ================================================================== sign-up
        void FillSignUp()
        {
            var c = C;
            int n = c.quiz != null ? c.quiz.Count : 0;
            bool quiz = ShareModel.QuizRequired && n > 0;
            SetActive(ageGroup, SignUpStep == ShareSignUpStep.Age);
            SetActive(quizGroup, SignUpStep == ShareSignUpStep.Quiz);
            SetActive(resultGroup, SignUpStep == ShareSignUpStep.Result);
            if (SignUpStep == ShareSignUpStep.Age)
            {
                SetText(ageBody, "Pick one up at a port, ride, then park it in a free slot to end the ride. " + IcCard.YenEn(c.fareYen) + " per started " + c.fareBlockMinutes + " minutes.");
                SetText(ageNote, quiz ? "Next: a short rules quiz (" + n + " questions). Every answer must be right." : "");
            }
            else if (SignUpStep == ShareSignUpStep.Quiz)
            {
                int qi = Mathf.Clamp(QuizIndex, 0, Mathf.Max(0, n - 1));
                var q = n > 0 ? c.quiz[qi] : null;
                SetText(quizProgress, "Question " + (qi + 1) + " of " + n);
                SetText(quizQuestion, q != null ? q.q : "");
                for (int i = 0; i < answerButtons.Length; i++)
                {
                    bool has = q != null && q.a != null && i < q.a.Length;
                    SetActive(answerButtons[i], has);
                    if (has && i < answerTexts.Length) SetText(answerTexts[i], q.a[i]);
                }
            }
            else
            {
                SetText(resultTitle, "Not quite");
                sb.Length = 0;
                sb.Append(n - WrongCount).Append(" of ").Append(n).Append(" right. Wrong: question");
                if (WrongCount != 1) sb.Append('s');
                int k = 0;
                for (int i = 0; i < n && i < answers.Length; i++)
                {
                    if (answers[i] == c.quiz[i].correct) continue;
                    sb.Append(k == 0 ? " " : ", ").Append(i + 1); k++;
                }
                sb.Append(". Try again.");
                SetText(resultBody, sb.ToString());
            }
        }

        /// <summary>The age tap: signs up at once when the quiz is off (or empty), else starts the quiz.</summary>
        public void ConfirmAge()
        {
            if (model == null) return;
            var c = C;
            int n = c.quiz != null ? c.quiz.Count : 0;
            if (!ShareModel.QuizRequired) { model.SignUp(false); SignUpStep = ShareSignUpStep.Age; Refresh(); return; }
            if (n == 0) { model.SignUp(model.CheckQuiz(new int[0])); Refresh(); return; }
            if (answers.Length != n) answers = new int[n];
            for (int i = 0; i < n; i++) answers[i] = -1;
            QuizIndex = 0; WrongCount = 0; SignUpStep = ShareSignUpStep.Quiz;
            Refresh();
        }

        /// <summary>Answers the current quiz question (answer index). After the last one: all right = signed up, else the result page.</summary>
        public void Answer(int choice)
        {
            if (model == null || SignUpStep != ShareSignUpStep.Quiz) return;
            int n = answers.Length;
            if (QuizIndex < 0 || QuizIndex >= n) return;
            answers[QuizIndex] = choice;
            QuizIndex++;
            if (QuizIndex >= n)
            {
                var c = C;
                WrongCount = 0;
                for (int i = 0; i < n; i++) if (answers[i] != c.quiz[i].correct) WrongCount++;
                if (model.CheckQuiz(answers)) { SignUpStep = ShareSignUpStep.Age; model.SignUp(true); }
                else SignUpStep = ShareSignUpStep.Result;
            }
            Refresh();
        }

        public void RetryQuiz()
        {
            if (SignUpStep != ShareSignUpStep.Result) return;
            for (int i = 0; i < answers.Length; i++) answers[i] = -1;
            QuizIndex = 0; WrongCount = 0; SignUpStep = ShareSignUpStep.Quiz;
            Refresh();
        }

        // ================================================================== ports
        void FillPorts()
        {
            var c = C;
            for (int i = 0; i < portRows.Length; i++)
            {
                bool has = i < c.ports.Count;
                SetActive(portRows[i], has);
                if (!has) continue;
                var d = c.ports[i];
                SetText(portRowLetter[i], d.@short);
                SetText(portRowName[i], d.label);
                shownDist[i] = -3;                                               // UpdateLive(true) re-texts the info line
                if (d.listOnly) { SetText(portRowBars[i], ""); continue; }
                sb.Length = 0;
                for (int s = 0; s < d.slots; s++)
                {
                    var v = model.Docked(d.id, s);
                    if (v == null || v.id == model.Data.rentalVehicle) continue;
                    if (sb.Length > 0) sb.Append("  ");
                    sb.Append(BarText[ShareModel.Bars(v.battery)]);
                }
                SetText(portRowBars[i], sb.Length > 0 ? sb.ToString() : "No scooters");
            }
        }

        void SelectPortRow(int row)
        {
            var c = C;
            if (row < 0 || row >= c.ports.Count) return;
            SelectPort(c.ports[row].id);
        }

        /// <summary>Opens the Port page of a share.json port.</summary>
        public void SelectPort(string portId)
        {
            if (C.Port(portId) == null) return;
            SelectedPort = portId; Status = ""; view = ShareAppPage.Port;
            Refresh();
        }

        public void OpenReceipts() { view = ShareAppPage.Receipts; Status = ""; Refresh(); }

        /// <summary>Header back: Port / Receipts -> Ports; quiz or result -> the age screen.</summary>
        public void Back()
        {
            if (Page == ShareAppPage.SignUp) { SignUpStep = ShareSignUpStep.Age; QuizIndex = 0; }
            else { view = ShareAppPage.Ports; Status = ""; }
            Refresh();
        }

        /// <summary>The best free scooter at a port for renting / reserving: the player's reservation there, else the highest battery
        /// (at least minRentBattery). Null when none.</summary>
        public ShareVehicleSave BestVehicle(string portId)
        {
            if (model == null) return null;
            var d = C.Port(portId); if (d == null || d.listOnly) return null;
            var res = model.Vehicle(model.Data.reservedVehicle);
            if (res != null && !res.offline && res.port == portId && res.slot >= 0) return res;
            ShareVehicleSave best = null;
            for (int s = 0; s < d.slots; s++)
            {
                var v = model.Docked(portId, s);
                if (v == null || v.id == model.Data.rentalVehicle || v.battery < C.minRentBattery) continue;
                if (best == null || v.battery > best.battery) best = v;
            }
            return best;
        }

        void FillPort()
        {
            var c = C;
            var d = c.Port(SelectedPort);
            if (d == null) { view = ShareAppPage.Ports; Refresh(); return; }
            SetText(portName, d.@short + "  " + d.label);
            sb.Length = 0;
            if (!d.listOnly)
                for (int s = 0; s < d.slots; s++)
                {
                    var v = model.Docked(d.id, s);
                    if (v == null || v.id == model.Data.rentalVehicle) continue;
                    if (sb.Length > 0) sb.Append('\n');
                    sb.Append(v.id).Append("   ").Append(BarText[ShareModel.Bars(v.battery)]).Append("   ").Append(Mathf.RoundToInt(v.battery * 100f)).Append(" %");
                    if (v.battery < c.minRentBattery) sb.Append("  low");
                    if (v.id == model.Data.reservedVehicle) sb.Append("  reserved");
                }
            SetText(portScooters, sb.Length > 0 ? sb.ToString() : "No scooters here");
            int slots = d.listOnly ? 0 : model.FreeSlots(d.id);
            SetText(portSlots, d.listOnly || slots == 0 ? "Full: no free slot" : slots == 1 ? "1 free slot" : slots + " free slots");
            var best = BestVehicle(d.id);
            var resV = model.Vehicle(model.Data.reservedVehicle);
            bool reservedHere = resV != null && resV.port == d.id && resV.slot >= 0;
            SetText(reserveLabel, reservedHere ? "Cancel reservation" : "Reserve");
            SetInteractable(reserveButton, reservedHere || (best != null && !model.HasRental));
            SetInteractable(routeButton, true);
            shownWithin = -1; shownResMin = -2;                                // UpdateLive(true) does the rent button, distance, minutes
        }

        /// <summary>Route: a point destination for みちしるべ at the port, then the map app. A port outside the walkable town routes to the
        /// map's own place (the station: its walking route ends at the ticket side, 03-6).</summary>
        public void RouteTo(string portId)
        {
            var d = C.Port(portId); if (d == null || phone == null) return;
            var map = phone.FindApp("map") as MapApp;
            if (map == null) return;
            if (!string.IsNullOrEmpty(d.place)) map.SetDestination(d.place);
            else map.SetDestinationPoint(new Vector2(d.x, d.z), d.@short + "  " + d.label);
            phone.OpenApp("map");
        }

        /// <summary>Reserve: holds the best free scooter at the port (Model.Reserve); pressed on a port with the player's reservation, cancels it.</summary>
        public bool ReserveAt(string portId)
        {
            if (model == null) return false;
            var resV = model.Vehicle(model.Data.reservedVehicle);
            if (resV != null && resV.port == portId && resV.slot >= 0) { model.CancelReservation(); Status = "Reservation cancelled"; Refresh(); return false; }
            var best = BestVehicle(portId);
            bool ok = best != null && model.Reserve(best.id, Now);
            Status = ok ? "" : "Couldn't reserve";                               // ok: the live line shows "Reserved 0412 · 30 min left"
            Refresh();
            return ok;
        }

        /// <summary>True when the player stands within portRadius of the port (the only place the app rents).</summary>
        public bool AtPort(string portId)
        {
            var d = C.Port(portId); if (d == null || d.listOnly) return false;
            Vector2 me; float yaw;
            if (!MapApp.PlayerPose(out me, out yaw)) return false;
            float dx = me.x - d.x, dz = me.y - d.z, r = C.portRadius;
            return dx * dx + dz * dz <= r * r;
        }

        /// <summary>Rent at the port (ShareSystem.RentFromApp on the best scooter), only within portRadius. The result is returned and
        /// shown on a failure; on Ok the Ride page takes over.</summary>
        public ShareRentResult RentAt(string portId)
        {
            if (system == null || model == null) return ShareRentResult.Unknown;
            if (!AtPort(portId)) { Status = "Go to the port to rent"; Refresh(); return ShareRentResult.NotFree; }
            var best = BestVehicle(portId);
            if (best == null) { Status = "No scooter to rent here"; Refresh(); return ShareRentResult.NotFree; }
            var r = system.RentFromApp(best.id);
            Status = r == ShareRentResult.Ok ? "" : system.LineFor(r);
            Refresh();
            return r;
        }

        // ================================================================== ride
        void FillRide()
        {
            var v = model.Rental;
            SetText(rideVehicle, v != null ? "Scooter " + v.id : "Scooter");
            shownMin = -1; shownFare = -1; shownPct = -1; shownMode = -1; shownNearPort = -2; shownNearDist = -2;
            shownCanReturn = -1; shownRidden = -1; shownStop = -1;
        }

        public void ToggleTemporaryStop()
        {
            if (system == null || model == null || !model.HasRental || system.RentalRidden) return;
            system.SetTemporaryStop(!model.Data.temporaryStop);
            Refresh();
        }

        /// <summary>End ride: only while the rental stands in a free slot, or with an empty battery (ShareSystem.CanReturnNow); goes to the photo step.</summary>
        public void EndRide()
        {
            if (system == null || !system.CanReturnNow) { Refresh(); return; }
            returnStage = 1; LastReceipt = null; Status = "";
            if (photo != null) photo.texture = null;
            Refresh();
        }

        // ================================================================== return
        void FillReturn()
        {
            bool done = returnStage == 2 && LastReceipt != null;
            SetActive(photoButton, !done);
            SetActive(doneButton, done);
            SetActive(photoHint, photo == null || photo.texture == null);
            SetText(photoHint, system == null || system.InFreeSlot ? "Take a photo of the scooter in its slot" : "Take a photo of the scooter");      // empty battery: it stands in the street (R2G-2)
            SetActive(receiptText, done); SetActive(receiptPaper, done);
            SetText(returnStatus, Status);
            if (!done) return;
            var r = LastReceipt; var c = C;
            sb.Length = 0;
            sb.Append("Receipt No. ").Append(r.number).Append('\n');
            sb.Append("Scooter ").Append(r.vehicle).Append('\n');
            sb.Append("From  ").Append(PortText(r.fromPort)).Append('\n');
            sb.Append("To  ").Append(PortText(r.toPort)).Append('\n');
            sb.Append(r.startClock).Append(" - ").Append(r.endClock).Append("  ·  ").Append(Mathf.FloorToInt(r.minutes)).Append(" min\n");
            AppendDistance(sb, r.meters); sb.Append('\n');
            sb.Append(IcCard.YenEn(r.yen));
            SetText(receiptText, sb.ToString());
        }

        string PortText(string id)
        {
            var d = C.Port(id);
            if (d != null) return d.@short + "  " + d.label;
            return id == ShareModel.Pickup ? "Street (we collect it)" : string.IsNullOrEmpty(id) ? "-" : id;
        }

        /// <summary>Take photo: one render of the walking camera into the 256 x 144 texture (made once), then the return and the receipt.</summary>
        public void TakePhoto()
        {
            if (system == null || returnStage != 1) return;
            RenderPhoto();
            var rc = system.Return(true);
            if (rc == null) { returnStage = 0; Status = ""; Refresh(); return; }   // moved out of the slot: back to the ride page
            LastReceipt = rc; returnStage = 2; Status = "";
            Refresh();
        }

        /// <summary>Renders one frame of the walking camera (GameRoot.I.walkingRig, else Camera.main) into the photo texture.</summary>
        public void RenderPhoto()
        {
            if (photoRt == null)
            {
                photoRt = new RenderTexture(PhotoWidth, PhotoHeight, 24, RenderTextureFormat.ARGB32) { name = "NoribaReturnPhoto", antiAliasing = 1, useMipMap = false, wrapMode = TextureWrapMode.Clamp };
                photoRt.Create();
            }
            Camera cam = null;
            var root = GameRoot.I;
            if (root != null && root.walkingRig != null) cam = root.walkingRig.Cam;
            if (cam == null) cam = Camera.main;
            if (cam != null)
            {
                var prev = cam.targetTexture;
                cam.targetTexture = photoRt;
                cam.Render();
                cam.targetTexture = prev;
            }
            if (photo != null) photo.texture = photoRt;
        }

        public void CloseReceipt()
        {
            returnStage = 0; LastReceipt = null; view = ShareAppPage.Ports; Status = "";
            Refresh();
        }

        // ================================================================== receipts
        void FillReceipts()
        {
            var list = model.Data.receipts;
            int n = list != null ? Mathf.Min(list.Count, receiptRows.Length) : 0;
            SetActive(receiptsEmpty, n == 0);
            for (int i = 0; i < receiptRows.Length; i++)
            {
                bool has = i < n;
                if (i < receiptCards.Length) SetActive(receiptCards[i], has);
                if (!has) continue;
                var r = list[i]; var a = C.Port(r.fromPort); var b = C.Port(r.toPort);
                sb.Length = 0;
                sb.Append("No. ").Append(r.number).Append("  ·  ").Append(r.vehicle).Append("  ·  ").Append(IcCard.YenEn(r.yen)).Append('\n');
                sb.Append(a != null ? a.@short : "-").Append(" → ").Append(b != null ? b.@short : r.toPort == ShareModel.Pickup ? "street" : "-").Append("  ·  ").Append(Mathf.FloorToInt(r.minutes)).Append(" min  ·  ");
                AppendDistance(sb, r.meters); sb.Append('\n');
                sb.Append(r.startClock).Append(" - ").Append(r.endClock);
                SetText(receiptRows[i], sb.ToString());
            }
        }

        // ================================================================== live values (0.5 s timer; text only when a rounded value changes)
        void UpdateLive(bool force)
        {
            if (model == null) return;
            if (force) { shownPortDist = -2; shownResMin = -2; }
            Vector2 me; float yaw;
            bool havePos = MapApp.PlayerPose(out me, out yaw);
            var c = C;
            switch (Page)
            {
                case ShareAppPage.Ports:
                    for (int i = 0; i < portRows.Length && i < c.ports.Count; i++)
                    {
                        var d = c.ports[i];
                        int dist = havePos ? Round10(Vector2.Distance(me, new Vector2(d.x, d.z))) : -1;
                        int free = d.listOnly ? 0 : model.FreeVehicles(d.id);
                        int slots = d.listOnly ? 0 : model.FreeSlots(d.id);
                        if (force || dist != shownDist[i] || free != shownFree[i] || slots != shownSlots[i])
                        {
                            shownDist[i] = dist; shownFree[i] = free; shownSlots[i] = slots;
                            sb.Length = 0;
                            if (dist >= 0) { AppendMetres(sb, dist); sb.Append(" · "); }       // single spaces: the row is one line (ui_stress sc1)
                            if (d.listOnly) sb.Append("Full · 0 scooters");
                            else
                            {
                                sb.Append(free).Append(" free · ");
                                if (slots == 0) sb.Append("no free slot"); else sb.Append(slots).Append(slots == 1 ? " free slot" : " free slots");
                            }
                            SetText(portRowInfo[i], sb.ToString());
                        }
                    }
                    LiveReservation(reservationText, true);
                    break;
                case ShareAppPage.Port:
                {
                    var d = c.Port(SelectedPort); if (d == null) break;
                    int dist = havePos ? Round10(Vector2.Distance(me, new Vector2(d.x, d.z))) : -1;
                    if (dist != shownPortDist)
                    {
                        shownPortDist = dist;
                        sb.Length = 0;
                        if (dist >= 0) { AppendMetres(sb, dist); sb.Append(" away"); }
                        SetText(portDistance, sb.ToString());
                    }
                    int within = AtPort(d.id) ? 1 : 0;
                    if (force || within != shownWithin)
                    {
                        shownWithin = within;
                        var best = BestVehicle(d.id);
                        if (d.listOnly) SetText(rentLabel, "Full");
                        else SetText(rentLabel, within == 1 ? (best != null ? "Rent " + best.id : "No scooter to rent") : "Go to the port");
                        SetInteractable(rentButton, within == 1 && best != null && !model.HasRental);
                        CollectWalk();
                    }
                    if (!string.IsNullOrEmpty(Status)) { if (force) SetText(portStatus, Status); }
                    else LiveReservation(portStatus, false);
                    break;
                }
                case ShareAppPage.Ride:
                {
                    var v = model.Rental; if (v == null) break;
                    double now = Now;
                    int min = Mathf.FloorToInt(model.Minutes(now));
                    if (min != shownMin) { shownMin = min; SetText(rideMinutes, min + " min"); }
                    int fare = model.Fare(model.Minutes(now));
                    if (fare != shownFare) { shownFare = fare; SetText(rideFare, IcCard.YenEn(fare) + " so far"); }
                    int pct = Mathf.RoundToInt(v.battery * 100f);
                    if (pct != shownPct) { shownPct = pct; SetText(rideBattery, "Battery " + pct + " %" + (v.battery < c.lowBattery ? "  ·  low" : "")); }
                    var sc = system != null ? system.RentalScooter : null;
                    int mode = sc != null && sc.Pavement ? 1 : 0;
                    if (mode != shownMode) { shownMode = mode; SetText(rideMode, mode == 1 ? c.promptPavementOn : c.promptPavementOff); }
                    // the nearest port with a free slot (from the player, or the parked scooter when no player)
                    Vector2 from = havePos ? me : new Vector2(v.pos.x, v.pos.z);
                    int nearIdx = -1; float nearD = float.MaxValue;
                    for (int i = 0; i < c.ports.Count; i++)
                    {
                        var d = c.ports[i];
                        if (d.listOnly || model.FreeSlots(d.id) == 0) continue;
                        float dd = Vector2.Distance(from, new Vector2(d.x, d.z));
                        if (dd < nearD) { nearD = dd; nearIdx = i; }
                    }
                    int nd = nearIdx >= 0 ? Round10(nearD) : -1;
                    if (nearIdx != shownNearPort || nd != shownNearDist)
                    {
                        shownNearPort = nearIdx; shownNearDist = nd;
                        sb.Length = 0;
                        if (nearIdx < 0) sb.Append("No port has a free slot");
                        else { var d = c.ports[nearIdx]; sb.Append("Nearest free slot: ").Append(d.@short).Append(" · "); AppendMetres(sb, nd); sb.Append('\n').Append(d.label); }   // distance on the first line, the name below (ui_stress sc1)
                        SetText(rideNearest, sb.ToString());
                    }
                    int can = system == null || !system.CanReturnNow ? 0 : system.InFreeSlot ? 1 : 2, ridden = system != null && system.RentalRidden ? 1 : 0, stop = model.Data.temporaryStop ? 1 : 0;
                    if (can != shownCanReturn || ridden != shownRidden || stop != shownStop)
                    {
                        shownCanReturn = can; shownRidden = ridden; shownStop = stop;
                        SetInteractable(endButton, can != 0);
                        SetActive(rideHint, can != 1);
                        SetText(rideHint, can == 2 ? "We collect the scooter. The meter runs until you end the ride." : ridden == 1 ? "Stop and get off to end the ride" : "Park in a free slot at a port");
                        SetText(stopLabel, stop == 1 ? "Resume" : "Temporary stop");
                        SetInteractable(stopButton, ridden == 0);
                        SetText(rideState, ridden == 1 ? "Riding" : can == 1 ? "In a free slot at " + PortShort(system.ReturnPort) : can == 2 ? "Battery empty: you can end the ride here" : stop == 1 ? c.promptStopped + "  ·  the meter runs" : "Parked");
                        CollectWalk();
                    }
                    break;
                }
            }
        }

        string PortShort(string id) { var d = C.Port(id); return d != null ? d.@short : ""; }

        void LiveReservation(TextMeshProUGUI target, bool withPort)
        {
            int mins = -1; ShareVehicleSave v = null;
            if (!string.IsNullOrEmpty(model.Data.reservedVehicle))
            {
                v = model.Vehicle(model.Data.reservedVehicle);
                mins = Mathf.Max(0, Mathf.CeilToInt((float)((model.Data.reservedUntil - Now) / 60.0)));
            }
            if (mins == shownResMin) return;
            shownResMin = mins;
            if (mins < 0 || v == null) { SetText(target, ""); return; }
            sb.Length = 0;
            sb.Append("Reserved ").Append(v.id);
            if (withPort) sb.Append(" at ").Append(PortShort(v.port));
            sb.Append("  ·  ").Append(mins).Append(" min left");
            SetText(target, sb.ToString());
        }

        static int Round10(float m) { return Mathf.RoundToInt(m / 10f) * 10; }

        static void AppendMetres(StringBuilder s, int m)
        {
            if (m < 1000) s.Append(m).Append(" m");
            else s.Append((m / 1000f).ToString("0.0", CultureInfo.InvariantCulture)).Append(" km");
        }

        static void AppendDistance(StringBuilder s, float meters) { AppendMetres(s, Mathf.RoundToInt(meters)); }

        // ================================================================== phone in hand / gamepad
        void CollectWalk()
        {
            walkCount = 0;
            switch (Page)
            {
                case ShareAppPage.SignUp:
                    if (SignUpStep == ShareSignUpStep.Age) AddWalk(ageButton);
                    else if (SignUpStep == ShareSignUpStep.Quiz) for (int i = 0; i < answerButtons.Length; i++) AddWalk(answerButtons[i]);
                    else AddWalk(retryButton);
                    break;
                case ShareAppPage.Ports: for (int i = 0; i < portRows.Length; i++) AddWalk(portRows[i]); AddWalk(receiptsButton); break;
                case ShareAppPage.Port: AddWalk(rentButton); AddWalk(reserveButton); AddWalk(routeButton); AddWalk(backButton); break;
                case ShareAppPage.Ride: AddWalk(endButton); AddWalk(stopButton); break;
                case ShareAppPage.Return: AddWalk(photoButton); AddWalk(doneButton); break;
                case ShareAppPage.Receipts: AddWalk(backButton); break;
            }
            if (walkIndex >= walkCount) walkIndex = Mathf.Max(0, walkCount - 1);
        }

        void AddWalk(Button b)
        {
            if (b == null || walkCount >= walk.Length || !b.gameObject.activeSelf || !b.interactable) return;
            walk[walkCount++] = b;
        }

        public override void WalkScroll(int steps)
        {
            if (steps == 0 || walkCount == 0) return;
            walkIndex = Mathf.Clamp(walkIndex - steps, 0, walkCount - 1);       // wheel down = next button
        }

        public override void WalkSelect()
        {
            if (walkIndex < 0 || walkIndex >= walkCount) return;
            var b = walk[walkIndex];
            if (b != null && b.interactable && b.gameObject.activeInHierarchy) b.onClick.Invoke();
        }

        public override GameObject WalkFocus()
        {
            if (walkIndex < 0 || walkIndex >= walkCount || walk[walkIndex] == null) return null;
            return walk[walkIndex].gameObject;
        }

        public override GameObject PadDefault() { return walkCount > 0 && walk[0] != null ? walk[0].gameObject : null; }
    }
}
