// TransitHotspot.cs  -  the things a player can use at and in a taxi or the community bus (Design/Transit/RUNTIME_CONTRACT.md "Game side"):
// the taxi's rear-left door ("Get in"), the taxi's seat-back pay screen ("Pay"), the bus's middle door ("Get on"), the IC reader ("Tap card"),
// the stop buttons ("Press") and the exit by the fare box ("Get off"). One component with a kind, like CarCabinControl. The bodies come from
// the Iwatsuki builder (Iwatsuki never references Game), so TaxiDirector / BusDirector add these to the hotspot colliders of the rigs
// (IwTaxiRig.doorHotspot / payHotspot, IwBusRig.boardHotspot / exitHotspot / icHotspot / buttonHotspots; by name Hotspot_* as a fallback)
// the first time they meet a body. The directors own the state; this only asks them. Prompts are constant English strings (story rule).
using UnityEngine;

namespace Game
{
    public enum TransitHotspotKind { TaxiDoor = 0, TaxiPay = 1, BusBoard = 2, BusIc = 3, BusButton = 4, BusExit = 5 }

    public sealed class TransitHotspot : Interactable
    {
        public TransitHotspotKind kind;
        [System.NonSerialized] public Iwatsuki.IwTaxiRig taxi;
        [System.NonSerialized] public Iwatsuki.IwBusRig bus;

        public static readonly string[] HotspotNames = { "Hotspot_TaxiDoor", "Hotspot_TaxiPay", "Hotspot_BusBoard", "Hotspot_BusIC", "Hotspot_BusButton_", "Hotspot_BusExit" };

        bool IsTaxi { get { return kind == TransitHotspotKind.TaxiDoor || kind == TransitHotspotKind.TaxiPay; } }

        public override bool CanInteract
        {
            get
            {
                if (!base.CanInteract) return false;
                if (IsTaxi) { var t = TaxiDirector.Current; return t != null && t.Allows(this); }
                var b = BusDirector.Current; return b != null && b.Allows(this);
            }
        }

        public override string Prompt
        {
            get
            {
                switch (kind)
                {
                    case TransitHotspotKind.TaxiDoor: return TaxiDirector.Current != null ? TaxiDirector.Current.DoorPrompt : "Get in";
                    case TransitHotspotKind.TaxiPay: return "Pay";
                    case TransitHotspotKind.BusBoard: return "Get on";
                    case TransitHotspotKind.BusIc: return "Tap card";
                    case TransitHotspotKind.BusButton: return BusDirector.PPress;                       // one string with the prompt fallback (R1 #15)
                    default: return "Get off";
                }
            }
        }

        public override void Interact(Interactor who)
        {
            if (IsTaxi) { var t = TaxiDirector.Current; if (t == null || !t.Allows(this)) return; t.Use(this); }
            else { var b = BusDirector.Current; if (b == null || !b.Allows(this)) return; b.Use(this); }
            Raise(kind.ToString());
        }

        /// <summary>Puts a TransitHotspot of `kind` on collider c (idempotent). Returns it, or null when c is null.</summary>
        public static TransitHotspot Ensure(Collider c, TransitHotspotKind kind, Iwatsuki.IwTaxiRig taxi, Iwatsuki.IwBusRig bus)
        {
            if (c == null) return null;
            var h = c.GetComponent<TransitHotspot>();
            if (h == null) { h = c.gameObject.AddComponent<TransitHotspot>(); Interactor.InvalidateLookups(); }
            h.kind = kind; h.taxi = taxi; h.bus = bus;
            return h;
        }

        /// <summary>Finds a child collider by name (exact, or prefix for the stop buttons) under root.</summary>
        public static Collider FindByName(Transform root, string name, bool prefix)
        {
            if (root == null) return null;
            var all = root.GetComponentsInChildren<Collider>(true);
            for (int i = 0; i < all.Length; i++)
            {
                string n = all[i].name;
                if (prefix ? n.StartsWith(name, System.StringComparison.Ordinal) : n == name) return all[i];
            }
            return null;
        }

        /// <summary>Puts the taxi hotspots on one taxi body (rig fields first, names second). Returns how many got one. Public for the tests.</summary>
        public static int AddTaxi(Iwatsuki.IwTaxiRig rig)
        {
            if (rig == null) return 0;
            int n = 0;
            var door = rig.doorHotspot != null ? rig.doorHotspot : FindByName(rig.transform, HotspotNames[0], false);
            var pay = rig.payHotspot != null ? rig.payHotspot : FindByName(rig.transform, HotspotNames[1], false);
            if (Ensure(door, TransitHotspotKind.TaxiDoor, rig, null) != null) n++;
            if (Ensure(pay, TransitHotspotKind.TaxiPay, rig, null) != null) n++;
            return n;
        }

        /// <summary>Puts the bus hotspots on one bus body. Returns how many got one. Public for the tests.</summary>
        public static int AddBus(Iwatsuki.IwBusRig rig)
        {
            if (rig == null) return 0;
            int n = 0;
            var board = rig.boardHotspot != null ? rig.boardHotspot : FindByName(rig.transform, HotspotNames[2], false);
            var ic = rig.icHotspot != null ? rig.icHotspot : FindByName(rig.transform, HotspotNames[3], false);
            var exit = rig.exitHotspot != null ? rig.exitHotspot : FindByName(rig.transform, HotspotNames[5], false);
            if (Ensure(board, TransitHotspotKind.BusBoard, null, rig) != null) n++;
            if (Ensure(ic, TransitHotspotKind.BusIc, null, rig) != null) n++;
            if (Ensure(exit, TransitHotspotKind.BusExit, null, rig) != null) n++;
            if (rig.buttonHotspots != null && rig.buttonHotspots.Length > 0)
            {
                for (int i = 0; i < rig.buttonHotspots.Length; i++) if (Ensure(rig.buttonHotspots[i], TransitHotspotKind.BusButton, null, rig) != null) n++;
            }
            else
            {
                var all = rig.GetComponentsInChildren<Collider>(true);
                for (int i = 0; i < all.Length; i++)
                    if (all[i].name.StartsWith(HotspotNames[4], System.StringComparison.Ordinal) && Ensure(all[i], TransitHotspotKind.BusButton, null, rig) != null) n++;
            }
            return n;
        }
    }
}
