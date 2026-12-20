// CarCabinControl.cs  -  the things a player can use in and at a ride car (Design/CarRides/BUILD_PROMPT.md 6.5): the outside door handle
// ("Get in"), the inside handle ("Get out", only while the car stands at a stop), the seat belt ("Buckle up"), the window switch, the
// radio knob, the glove box and the sun visor. One component with a kind, so every hotspot of a ride body is the same script. The ride
// bodies come from the Iwatsuki builder (Iwatsuki never references Game), so CarRideDirector adds these at scene start to the hotspot
// objects it finds by name (Hotspot_<Kind>, each with a trigger collider). The director owns the state; this only asks it.
using UnityEngine;

namespace Game
{
    public enum CarControlKind { DoorOutside = 0, DoorInside = 1, Belt = 2, Window = 3, Radio = 4, GloveBox = 5, Visor = 6 }

    public sealed class CarCabinControl : Interactable
    {
        public CarControlKind kind;
        [System.NonSerialized] public Iwatsuki.IwCabin cabin;

        public static readonly string[] HotspotNames = { "Hotspot_DoorOutside", "Hotspot_DoorInside", "Hotspot_Belt", "Hotspot_Window", "Hotspot_Radio", "Hotspot_GloveBox", "Hotspot_Visor" };

        public override bool CanInteract
        {
            get
            {
                if (!base.CanInteract) return false;
                var d = CarRideDirector.Current;
                return d != null && d.Allows(this);
            }
        }

        public override string Prompt
        {
            get
            {
                var d = CarRideDirector.Current;
                switch (kind)
                {
                    case CarControlKind.DoorOutside: return "Get in";
                    case CarControlKind.DoorInside: return "Get out";
                    case CarControlKind.Belt: return "Buckle up";
                    case CarControlKind.Window: return d != null && d.WindowOpen ? "Close window" : "Open window";
                    case CarControlKind.Radio: return "Radio";
                    case CarControlKind.GloveBox: return "Glove box";
                    default: return "Sun visor";
                }
            }
        }

        public override void Interact(Interactor who)
        {
            var d = CarRideDirector.Current;
            if (d == null || !d.Allows(this)) return;
            d.Use(this);
            Raise(kind.ToString());
        }
    }
}
