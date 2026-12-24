// FareMachine.cs  -  ticket machine (charge) and fare adjustment machine (Design/Train/BUILD_PROMPT.md R3; research tickets_and_boarding.md
// §1-2): Charge moves 1,000 yen of cash onto the card per use (real machines also offer 2,000-10,000 and 10-yen amounts; DECISIONS R-4);
// Adjust charges exactly the shortfall for leaving at this station, rounded up to 10 yen (IcCard.Adjust). Screen text in Japanese,
// HUD hints in English (the game's UI language). Selling paper tickets is not offered (R-13: the player has a PASMO).
using TMPro;
using UnityEngine;

namespace Game
{
    public sealed class FareMachine : Interactable
    {
        public enum Mode { Charge, Adjust }
        public Mode mode = Mode.Charge;
        public TMP_Text screen;
        public Transform soundAt;

        static readonly string ChargeVerb = "Charge " + IcCard.YenEn(IcCard.ChargeStep);
        float idleAt = -1f;

        protected override string DefaultVerb { get { return mode == Mode.Charge ? ChargeVerb : "Pay the fare difference"; } }
        string StationId { get { return RailStation.Current != null ? RailStation.Current.stationId : RailNames.Iwatsuki; } }

        void Start() { Idle(); }
        void Update() { if (idleAt > 0f && Time.time > idleAt) { idleAt = -1f; Idle(); } }

        /// <summary>What the screen says while nobody uses it (RailWiring writes it at build time, too: the editor's pictures show it).
        /// The machine's name stands on its own sign above; the screen says only what to do, large enough to be read (FR-675).</summary>
        public static string IdleText(Mode m) { return "<line-height=125%>ICカードを\n入れてください"; }

        void Idle()
        {
            if (screen == null) return;
            string s = IdleText(mode);
            if (screen.text != s) screen.text = s;
        }
        void Say(string ja) { if (screen != null) screen.text = ja; idleAt = Time.time + 5f; }
        void Beep(string id) { var s = RailSounds.I; if (s != null) s.PlayAt(id, soundAt != null ? soundAt.position : transform.position, RailGroup.Props, 0.7f, 1f); }
        static void Hud(string t) { if (GameHud.I != null) GameHud.I.Toast(t); }

        public override void Interact(Interactor who)
        {
            Beep("machine_beep");
            if (!IcCard.HasCard) { Say("ICカードがありません"); Hud("You have no IC card."); return; }
            if (mode == Mode.Charge)
            {
                if (IcCard.Cash < IcCard.ChargeStep) { Say("現金が不足しています"); Hud("Not enough cash (" + IcCard.YenEn(IcCard.Cash) + ")." + (IcCard.Stranded(StationId) ? " Ask at the staff window." : "")); return; }
                if (IcCard.Balance + IcCard.ChargeStep > IcCard.MaxBalance) { Say("チャージできません\n<size=70%>上限 20,000円</size>"); Hud("The card is full (" + IcCard.YenEn(IcCard.MaxBalance) + " limit)."); return; }
                IcCard.Charge(IcCard.ChargeStep);
                Beep("coin");
                Say("チャージ  1,000円\n残額  " + IcCard.Yen(IcCard.Balance));
                Hud("Charged " + IcCard.YenEn(IcCard.ChargeStep) + ". Card " + IcCard.YenEn(IcCard.Balance) + ", cash " + IcCard.YenEn(IcCard.Cash) + ".");
                Raise("use");
                return;
            }
            int short_ = IcCard.Shortfall(StationId);
            if (!IcCard.Inside || short_ <= 0) { Say("精算の必要はありません\n残額  " + IcCard.Yen(IcCard.Balance)); Hud("Nothing to pay."); return; }
            int paid;
            if (!IcCard.Adjust(StationId, out paid)) { Say("現金が不足しています"); Hud("Not enough cash for the fare difference. Ask at the staff window."); return; }
            Beep("coin");
            Say("精算  " + IcCard.Yen(paid) + "\n残額  " + IcCard.Yen(IcCard.Balance));
            Hud("Added " + IcCard.YenEn(paid) + " to the card. You can go through the gate now.");
            Raise("use");
        }
    }
}
