// GateReader.cs  -  the IC pad of a gate lane as an Interactable ("E  Touch card"); forwards to its TicketGate (R3).
using UnityEngine;

namespace Game
{
    public sealed class GateReader : Interactable
    {
        public TicketGate gate;
        public bool entry = true;
        protected override string DefaultVerb { get { return "Touch card"; } }
        public override void Interact(Interactor who) { if (gate != null) gate.Tap(entry); Raise("use"); }
    }
}
