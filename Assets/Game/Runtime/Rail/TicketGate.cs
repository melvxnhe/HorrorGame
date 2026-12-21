// TicketGate.cs  -  one automatic ticket gate lane (Design/Train/BUILD_PROMPT.md R3; research tickets_and_boarding.md §2).
// Real behaviour copied: Kanto gates are normally OPEN (paddles back); walking in without a valid touch closes the paddles with an
// alarm; a touch on the reader shows the balance (entry) or the fare and balance (exit) on the small display. Beeps: ピピッ OK
// (gate_ok), long ピー low balance / problem (gate_low), five fast beeps + red lamp when the card was not read (gate_error).
// Game rules (DECISIONS R-9..R-12):
//   - tap = interact (E) on the reader pad: ReaderIn on the free side (entry), ReaderOut on the paid side (exit);
//   - "not read" = a second touch within 0.6 s of the previous one on the same lane (a rushed double touch);
//   - a valid touch opens the lane (Blocker off) for 4 s, longer while the player is inside the lane, and closes once they are through:
//     out at the other end than they came in, a step back leaves it open (FR 06-9); another touch while it is open keeps it open;
//   - the station id comes from RailStation; IcCard does the money (Enter / Exit).
// Geometry from StationBuilder (Gates/Lane{i}: FlapIn/FlapOut with PaddleL/PaddleR, ReaderIn/Out, DisplayIn/Out, LampIn/Out, Blocker).
// Lane-local axes = scene axes (identity rotation); entry direction = RailStation.EnterSign along x.
using TMPro;
using UnityEngine;

namespace Game
{
    [DisallowMultipleComponent]
    public sealed class TicketGate : MonoBehaviour
    {
        public int lane;
        public Transform[] paddles = new Transform[0];      // FlapIn/PaddleL, PaddleR, FlapOut/PaddleL, PaddleR
        public float paddleTravel = 0.15f;                   // along each paddle's own local +z to close (StationNames.PaddleTravel)
        public Collider blocker;
        public TMP_Text displayIn, displayOut;
        public Renderer lampIn, lampOut;
        public Transform readerIn, readerOut;
        public float halfLength = 0.9f, halfWidth = 0.3f;
        public bool wide;

        public const float NotReadWindow = 0.6f, OpenSeconds = 4f, MessageSeconds = 4f, AlarmCooldown = 2.5f;
        static readonly Color LampIdle = new Color(0.05f, 0.05f, 0.06f), LampOk = new Color(0.1f, 0.55f, 1.0f), LampBad = new Color(1.0f, 0.08f, 0.05f);

        Vector3[] closedBase; bool inited;
        float flap;                 // 0 open (as built) .. 1 closed
        float openUntil = -1f; int openDir; bool openBoth;
        float passFrom;             // the lane-local x side (-1 / +1) on which the player entered the open lane, 0 = not in it
        float lastTap = -10f, alarmAt = -10f, msgUntilIn = -1f, msgUntilOut = -1f, lampUntil = -1f;
        Material lampInMat, lampOutMat;

        public bool IsOpen { get { return openDir != 0 || openBoth; } }
        public float FlapClosed { get { return flap; } }
        RailStation St { get { return RailStation.Current; } }
        string StationId { get { return St != null ? St.stationId : RailNames.Iwatsuki; } }
        int EnterSign { get { return St != null ? St.EnterSign : 1; } }

        void Awake() { Init(); }
        public void Init()
        {
            if (inited) return; inited = true;
            closedBase = new Vector3[paddles.Length];
            for (int i = 0; i < paddles.Length; i++) if (paddles[i] != null) closedBase[i] = paddles[i].localPosition;
            if (lampIn != null) lampInMat = lampIn.material;
            if (lampOut != null) lampOutMat = lampOut.material;
            SetLamp(LampIdle);
            Show(displayIn, ""); Show(displayOut, "");
            if (blocker != null) blocker.enabled = true;
        }

        // ------------------------------------------------------------------ touch
        /// <summary>A card touch on the entry (free side) or exit (paid side) reader. Returns what the gate did.</summary>
        public GateResult Tap(bool entry)
        {
            Init();
            float now = Time.time;
            string st = StationId;
            if (now - lastTap < NotReadWindow)
            {
                lastTap = now;
                Sound("gate_error", entry);
                LampFor(LampBad, 1.5f);
                Message(entry, "もう一度タッチしてください");
                Hud("The card was not read. Tap it again, a bit slower.");
                RailHooks.RaiseGateTapped(st, lane, entry, GateResult.NotRead);
                return GateResult.NotRead;
            }
            lastTap = now;
            if (!IcCard.HasCard) { Hud("You have no IC card."); RailHooks.RaiseGateTapped(st, lane, entry, GateResult.NoCard); return GateResult.NoCard; }

            if (openDir != 0 && openDir == (entry ? EnterSign : -EnterSign))
            {   // already paid and still open: the same touch again only holds the lane (FR 06-9; it used to end at the staff window)
                openUntil = now + OpenSeconds;
                Sound("gate_ok", entry); LampFor(LampOk, 1.2f);
                Message(entry, "残額  " + IcCard.Yen(IcCard.Balance));
                return GateResult.Ok;
            }

            GateResult r; int fare = 0;
            if (entry) r = IcCard.Enter(st, GameState.Data.clockMinutes);
            else r = IcCard.Exit(st, out fare);
            switch (r)
            {
                case GateResult.Ok:
                    Sound("gate_ok", entry);
                    LampFor(LampOk, 1.2f);
                    Message(entry, entry ? "残額  " + IcCard.Yen(IcCard.Balance) : "運賃  " + IcCard.Yen(fare) + "\n残額  " + IcCard.Yen(IcCard.Balance));
                    Open(entry ? EnterSign : -EnterSign);
                    Hud(entry ? "Card balance " + IcCard.YenEn(IcCard.Balance) + "."
                              : "Fare " + IcCard.YenEn(fare) + ". Card balance " + IcCard.YenEn(IcCard.Balance) + ".");   // R1 flow #5
                    break;
                case GateResult.LowBalance:
                    Sound("gate_low", entry); LampFor(LampBad, 2f); Alarm();
                    if (entry) { Message(true, "残額が不足しています\nチャージしてください"); Hud("Your card balance is too low. Charge it at a ticket machine."); }
                    else { Message(false, "精算してください\n運賃  " + IcCard.Yen(fare)); Hud("Not enough on the card for the fare (" + IcCard.YenEn(fare) + "). Use the fare adjustment machine."); }
                    break;
                case GateResult.AlreadyInside:
                    Sound("gate_low", entry); LampFor(LampBad, 2f); Alarm();
                    Message(entry, "係員にお申し出ください"); Hud("This card already has an entry. Ask at the staff window.");
                    break;
                case GateResult.NotEntered:
                    Sound("gate_low", entry); LampFor(LampBad, 2f); Alarm();
                    Message(entry, "係員にお申し出ください"); Hud("This card has no entry record. Ask at the staff window.");
                    break;
                case GateResult.SameStation:
                    Sound("gate_low", entry); LampFor(LampBad, 2f); Alarm();
                    Message(entry, "係員にお申し出ください"); Hud("You entered at this station. The staff window can cancel the entry.");
                    break;
            }
            RailHooks.RaiseGateTapped(st, lane, entry, r);
            return r;
        }

        /// <summary>Opens the lane for one pass in a direction (+1 / -1 along x); 0 = both ways (staff).</summary>
        public void Open(int dir, float seconds = OpenSeconds)
        {
            Init();
            openBoth = dir == 0; openDir = dir == 0 ? 0 : dir; openUntil = Time.time + seconds; passFrom = 0f;
            if (blocker != null) blocker.enabled = false;
        }

        /// <summary>One look at the player while the lane is open (lane-local position; <paramref name="inLane"/> = between the ends of the
        /// lane): closes it once they have left at the other end, or when the time is up and nobody is in it.</summary>
        public void Watch(bool inLane, float localX, float now)
        {
            if (!IsOpen) return;
            bool through = false;
            if (inLane) { if (passFrom == 0f) passFrom = localX < 0f ? -1f : 1f; }
            else if (passFrom != 0f) { through = localX * passFrom < 0f; passFrom = 0f; }
            if (!through && (inLane || now <= openUntil)) return;
            openDir = 0; openBoth = false; passFrom = 0f;
            if (blocker != null) blocker.enabled = true;
        }

        // ------------------------------------------------------------------ per frame
        void Update()
        {
            Init();
            float now = Time.time, dt = Time.deltaTime;
            var p = InteractionUtil.Player();
            bool inLane = false, nearEntry = false; float lx = 0f;
            if (p != null)
            {
                Vector3 l = transform.InverseTransformPoint(p.transform.position);
                lx = l.x;
                inLane = Mathf.Abs(l.z) < halfWidth + 0.15f && Mathf.Abs(l.x) < halfLength + 0.5f && Mathf.Abs(l.y) < 1.5f;
                // walked into the lane past the cabinet ends without a valid touch (the Blocker sits between the paddle pairs, so the
                // player can step about 0.5 m in, like a real gate's sensors before the paddles)
                nearEntry = inLane && Mathf.Abs(l.x) < halfLength - 0.15f;
            }
            float target = 0f;
            if (IsOpen) Watch(inLane, lx, now);
            else if (nearEntry)
            {
                target = 1f;                                       // walked in without a valid touch: paddles shut, alarm
                if (now - alarmAt > AlarmCooldown)
                {
                    alarmAt = now; Sound("gate_low", lx * EnterSign < 0f);
                    LampFor(LampBad, 1.5f);
                    Message(lx * EnterSign < 0f, "ICカードをタッチしてください");
                }
            }
            if (flapHoldUntil > now) target = 1f;
            float speed = target > flap ? 6f : 3f;                  // paddles slam shut, open a little slower
            float nf = Mathf.MoveTowards(flap, target, speed * dt);
            if (nf != flap) { flap = nf; ApplyFlaps(); }
            if (msgUntilIn > 0f && now > msgUntilIn) { msgUntilIn = -1f; Show(displayIn, ""); }
            if (msgUntilOut > 0f && now > msgUntilOut) { msgUntilOut = -1f; Show(displayOut, ""); }
            if (lampUntil > 0f && now > lampUntil) { lampUntil = -1f; SetLamp(LampIdle); }
        }

        float flapHoldUntil = -1f;
        void Alarm() { flapHoldUntil = Time.time + 1.2f; }

        void ApplyFlaps()
        {
            for (int i = 0; i < paddles.Length; i++)
            {
                var t = paddles[i]; if (t == null) continue;
                t.localPosition = closedBase[i] + t.localRotation * Vector3.forward * (paddleTravel * flap);
            }
        }

        // ------------------------------------------------------------------ feedback
        void Message(bool entry, string text)
        {
            float until = Time.time + MessageSeconds;
            if (entry) { Show(displayIn, text); msgUntilIn = until; } else { Show(displayOut, text); msgUntilOut = until; }
        }
        static void Show(TMP_Text t, string s) { if (t != null && t.text != s) t.text = s; }
        void LampFor(Color c, float seconds) { SetLamp(c); lampUntil = Time.time + seconds; }
        void SetLamp(Color c)
        {
            if (lampInMat != null) { lampInMat.SetColor("_EmissionColor", c * 2f); lampInMat.EnableKeyword("_EMISSION"); }
            if (lampOutMat != null) { lampOutMat.SetColor("_EmissionColor", c * 2f); lampOutMat.EnableKeyword("_EMISSION"); }
        }
        void Sound(string id, bool entry)
        {
            var s = RailSounds.I; if (s == null) return;
            var at = entry ? readerIn : readerOut;
            s.PlayAt(id, at != null ? at.position : transform.position, RailGroup.Props, 0.8f, 1.0f);
        }
        static void Hud(string text) { if (GameHud.I != null) GameHud.I.Toast(text); }
    }
}
