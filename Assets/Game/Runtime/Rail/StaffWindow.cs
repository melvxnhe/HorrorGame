// StaffWindow.cs  -  the staffed window next to the gates (有人改札) as one Interactable per side (R3, DECISIONS R-5).
// Same-station exit is not covered on the Tobu pages found; here the staff cancel the entry free and let the player out through the wide
// lane. A card with no entry record on the paid side is let out the same way. Otherwise the window has nothing to do (HUD line).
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
                IcCard.CancelEntry(IcCard.Rail.inStation);
                Hud("The staff clear the old entry on your card.");
                Raise("use");
                return;
            }
            Hud(paidSide ? "Use the gate to leave." : "Touch your card at the gate to go in.");
        }
    }
}
