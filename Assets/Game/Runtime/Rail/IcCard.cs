// IcCard.cs  -  the PASMO card and the wallet: entering and leaving the paid area, charging, fare adjustment
// (Design/Train/BUILD_PROMPT.md R1/R3; research tickets_and_boarding.md §1-2). Pure C# over GameState.Data.rail, so batch tests drive it.
// Real rules used (Kanto PASMO / Tobu pages in the research notes):
//   - entry needs at least the minimum IC fare on the card (157 yen here), otherwise the gate refuses (long beep);
//   - the fare is taken at the exit gate, in 1-yen IC fares;
//   - short at exit: the fare adjustment machine charges the shortfall in 10-yen steps (rounded up), then the card passes;
//   - charge at a ticket machine with cash, 1,000-yen steps here (real machines also offer other amounts; R-4), card max 20,000 yen;
//   - one card in and out; a card that did not enter cannot leave (staff window);
//   - no money left at all: the staff window lets the player in or out (FR 13-7, DECISIONS FR-22), so nobody is stuck at 東岩槻.
// Same-station exit: not covered on Tobu pages found; here the gate refuses and the staff window cancels the entry free (R-5).
using System;

namespace Game
{
    public enum GateResult
    {
        Ok,              // ピピッ: opened
        LowBalance,      // ピー + message: below the minimum fare (entry) or short (exit)
        NoCard,          // no PASMO in the pockets
        AlreadyInside,   // tapped an entry reader while the card is already in (another station's entry, or twice)
        NotEntered,      // tapped an exit reader with a card that never entered
        SameStation,     // exit at the station it entered: see the staff window
        NotRead,         // the gate did not read the card (a rushed second touch, TicketGate); card state unchanged
    }

    public static class IcCard
    {
        public const string ItemId = "pasmo";
        public const int MaxBalance = 20000, ChargeStep = 1000;

        public static RailSave Rail { get { var d = GameState.Data; if (d.rail == null) d.rail = new RailSave(); return d.rail; } }
        public static bool HasCard { get { return GameState.HasItem(ItemId); } }
        public static int Balance { get { return Rail.icBalance; } }
        public static int Cash { get { return Rail.cash; } }
        public static bool Inside { get { return !string.IsNullOrEmpty(Rail.inStation); } }

        public static event Action Changed;
        internal static void Raise() { var h = Changed; if (h != null) h(); }

        /// <summary>Lifts the rail section of a save (old files, New Game): version 0 -> 1 puts the card in the pockets (past the pocket
        /// limit if need be: it is the player's own card, not a found item).</summary>
        public static void Lift(SaveData d)
        {
            if (d == null) return;
            if (d.rail == null) d.rail = new RailSave();
            if (d.rail.version < 1)
            {
                if (d.pockets != null && !d.pockets.Contains(ItemId)) d.pockets.Add(ItemId);
                d.rail.version = 1;
            }
            if (d.rail.icBalance < 0) d.rail.icBalance = 0;
            if (d.rail.cash < 0) d.rail.cash = 0;
            if (d.rail.inStation == null) d.rail.inStation = "";
            if (d.rail.rideFrom == null) d.rail.rideFrom = "";
            if (d.rail.rideTo == null) d.rail.rideTo = "";
            if (d.rail.rideStage == null) d.rail.rideStage = "";
            if (d.rail.townTime == null) d.rail.townTime = "";
            if (d.rail.arriveAt == null) d.rail.arriveAt = "";
        }

        /// <summary>Tap on an entry reader (free side) at <paramref name="station"/>.</summary>
        public static GateResult Enter(string station, float clockMinutes)
        {
            if (!HasCard) return GateResult.NoCard;
            var r = Rail;
            if (Inside) return GateResult.AlreadyInside;
            if (r.icBalance < RailNames.MinIcFare) return GateResult.LowBalance;
            r.inStation = station; r.inAtMinutes = clockMinutes; r.rideKm = 0f;
            Raise();
            return GateResult.Ok;
        }

        /// <summary>No way in and no way to pay for one: outside at another station than home (岩槻, where the player can walk), less than the
        /// minimum fare on the card and less cash than the smallest charge (FR 13-7).</summary>
        public static bool Stranded(string station)
        {
            return HasCard && !Inside && station != RailNames.Iwatsuki && Balance < RailNames.MinIcFare && Cash < ChargeStep;
        }

        /// <summary>Staff window: marks the entry of a stranded player without asking for the minimum fare; the fare is settled at the other end.</summary>
        public static bool EnterOpen(string station, float clockMinutes)
        {
            if (!Stranded(station)) return false;
            var r = Rail;
            r.inStation = station; r.inAtMinutes = clockMinutes; r.rideKm = 0f;
            Raise();
            return true;
        }

        /// <summary>What leaving at <paramref name="station"/> would cost now (0 when not inside).</summary>
        public static int FareTo(string station)
        {
            if (!Inside) return 0;
            var r = Rail;
            if (r.inStation == station) return r.rideKm > 0.01f ? RailNames.IcFareKm(r.rideKm) : 0;      // rode out and back (R-5)
            return RailNames.IcFare(r.inStation, station);
        }

        /// <summary>Shortfall in yen to leave at the station (0 = enough).</summary>
        public static int Shortfall(string station) { int f = FareTo(station); return Math.Max(0, f - Rail.icBalance); }

        /// <summary>Cash the fare adjustment machine wants for leaving at the station: the shortfall rounded up to 10 yen.</summary>
        public static int AdjustCost(string station) { return (Shortfall(station) + 9) / 10 * 10; }

        /// <summary>Tap on an exit reader (paid side). fare: the yen taken (Ok) or the fare that would be taken.</summary>
        public static GateResult Exit(string station, out int fare)
        {
            fare = 0;
            if (!HasCard) return GateResult.NoCard;
            var r = Rail;
            if (!Inside) return GateResult.NotEntered;
            if (r.inStation == station && r.rideKm <= 0.01f) return GateResult.SameStation;
            fare = FareTo(station);
            if (r.icBalance < fare) return GateResult.LowBalance;
            r.icBalance -= fare; r.inStation = ""; r.rideKm = 0f;
            Raise();
            return GateResult.Ok;
        }

        /// <summary>Ticket machine: moves 1,000 yen from cash to the card. False when cash is short or the card would pass 20,000.</summary>
        public static bool Charge(int amount = ChargeStep)
        {
            var r = Rail;
            if (!HasCard || amount <= 0 || r.cash < amount || r.icBalance + amount > MaxBalance) return false;
            r.cash -= amount; r.icBalance += amount;
            Raise();
            return true;
        }

        /// <summary>Fare adjustment machine: charges the shortfall to leave at <paramref name="station"/>, rounded up to 10 yen.
        /// paid = yen taken from cash (0 when nothing was short). False when cash is short.</summary>
        public static bool Adjust(string station, out int paid)
        {
            paid = 0;
            int p = AdjustCost(station);
            if (p <= 0) return true;
            var r = Rail;
            if (r.cash < p) return false;
            r.cash -= p; r.icBalance += p; paid = p;
            Raise();
            return true;
        }

        /// <summary>Staff window: cancels the entry of a card that entered at this station and did not ride (free, R-5).</summary>
        public static bool CancelEntry(string station)
        {
            var r = Rail;
            if (!Inside || r.inStation != station) return false;
            r.inStation = ""; r.rideKm = 0f;
            Raise();
            return true;
        }

        /// <summary>Leaving the paid area without a gate (no train back, a taxi; the staff window, FR 13-7): takes the fare for
        /// the km ridden (nothing when the card did not ride), as much as the card holds, and clears the entry (review R1 #6/#12). Yen taken.</summary>
        public static int SettleWithoutGate()
        {
            var r = Rail;
            if (!Inside) return 0;
            int fare = r.rideKm > 0.01f ? RailNames.IcFareKm(r.rideKm) : 0;
            int taken = Math.Min(fare, Math.Max(0, r.icBalance));
            r.icBalance -= taken; r.inStation = ""; r.rideKm = 0f;
            Raise();
            return taken;
        }

        /// <summary>Yen as the gate display writes it: "1,240円".</summary>
        public static string Yen(int v) { return v.ToString("N0", System.Globalization.CultureInfo.InvariantCulture) + "円"; }

        /// <summary>Yen in the English HUD lines and prompts: "1,240 yen" (FR 13-9; the one place that writes it).</summary>
        public static string YenEn(int v) { return v.ToString("N0", System.Globalization.CultureInfo.InvariantCulture) + " yen"; }
    }
}
