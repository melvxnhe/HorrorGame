// StaffWindow.cs  -  the staffed window next to the gates (有人改札) as one Interactable per side (R3, DECISIONS R-5).
// Same-station exit is not covered on the Tobu pages found; here the staff cancel the entry free and let the player out through the wide
// lane. A card with no entry record on the paid side is let out the same way. The window is also the way out for a player with no money
// left (FR 13-7, DECISIONS FR-22): in at 東岩槻 without the minimum fare, out for what is on the card. Otherwise it has nothing to do (HUD line).
// No dialogue, no characters: English HUD text only (no story content).
using UnityEngine;

namespace Game
{
    public sealed class StaffWindow : Interactable
    {
        public TicketGate wideLane;
        [Tooltip("True on the paid side of the window.")] public bool paidSide;

        protected override string DefaultVerb { get { return "Ask the staff"; } }
        string StationId { get { return RailStation.Current != null ? RailStation.Current.stationId : RailNames.Iwatsuki; } }
        static void Hud(string t) { if (GameHud.I != null) GameHud.I.Toast(t); }

        public override void Interact(Interactor who)
        {
            string st = StationId;
            if (IcCard.Inside && paidSide && IcCard.AdjustCost(st) > IcCard.Cash)
            {
                // short on the card and too little cash for the fare adjustment machine
                IcCard.SettleWithoutGate();
                if (wideLane != null) wideLane.Open(0, 8f);
                Hud("The staff take what is on your card and open the wide gate.");
                Raise("use");
                return;
            }
            if (IcCard.Inside && paidSide && IcCard.Rail.rideKm > 0.01f)
            {
                // rode out and back: the fare is owed, the gate takes it (R-5; review R1 code #6)
                Hud("You rode a train, so the fare is " + IcCard.YenEn(IcCard.FareTo(st)) + ". Tap your card at the exit gate"
                    + (IcCard.Shortfall(st) > 0 ? " after paying the difference at the fare adjustment machine." : "."));
                return;
            }
            if (IcCard.Inside && IcCard.Rail.inStation == st && paidSide)
            {
                IcCard.CancelEntry(st);
                if (wideLane != null) wideLane.Open(0, 8f);
                Hud("The staff cancel the entry on your card and open the wide gate.");
                Raise("use");
                return;
            }
            if (!IcCard.Inside && paidSide)
            {
                if (wideLane != null) wideLane.Open(0, 8f);
                Hud("The staff open the wide gate for you.");
                Raise("use");
                return;
            }
            if (IcCard.Inside && !paidSide)
            {
                // a card still marked inside while the player is outside (an old save, a scene change): the staff clear it
                int taken = IcCard.SettleWithoutGate();
                Hud(taken > 0 ? "The staff settle the old entry on your card (" + IcCard.YenEn(taken) + ")." : "The staff clear the old entry on your card.");
                Raise("use");
                return;
            }
            if (!paidSide && IcCard.EnterOpen(st, GameState.Data.clockMinutes))
            {
                if (wideLane != null) wideLane.Open(0, 8f);
                Hud("The staff let you through. Pay at the other end.");
                Raise("use");
                return;
            }
            Hud(paidSide ? "Use the gate to leave." : "Tap your card at the gate to go in.");
        }
    }
}
