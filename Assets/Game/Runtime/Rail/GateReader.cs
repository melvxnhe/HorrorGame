// GateReader.cs  -  the IC pad of a gate lane as an Interactable ("E  Tap card", the word of the bus reader); forwards to its TicketGate (R3).
using UnityEngine;

namespace Game
{
    public sealed class GateReader : Interactable
    {
        public TicketGate gate;
        public bool entry = true;
        protected override string DefaultVerb { get { return "Tap card"; } }
        public override void Interact(Interactor who)
        {
            if (gate == null) return;
            // the side the player stands on decides entry or exit, not which pad the view ray hit (review R1 flow #13)
            bool e = entry;
            var st = RailStation.Current; var p = InteractionUtil.Player(who);
            if (st != null && p != null)
            {
                float mid = st.GateLineX + RailLayout.GateLength * 0.5f;
                e = (p.transform.position.x - mid) * st.EnterSign < 0f;
            }
            gate.Tap(e);
            Raise("use");
        }
    }
}
