// TaxiStand.cs  -  the taxi rank at the 東岩槻 north plaza: a way back to Iwatsuki that does not need a train (review R1, flow #1 / code
// #2: after the last train back at 00:24 the station had no way out). E at the taxi pole: pay the fare in cash, the clock moves on by
// the drive, and the player arrives in the town at the station road ("fromstation", the same place as walking out of 岩槻 station).
// The fare is a 2025 Saitama estimate (FareFor; DECISIONS R-19).
// No driver, no dialogue (no story content).
using UnityEngine;

namespace Game
{
    public sealed class TaxiStand : Interactable
    {
        public const string Note = "taxi";
        /// <summary>Taxi fare for a rail distance (2025 Saitama: 500 yen for the first 1.027 km, then 100 yen per 213 m; the road is
        /// taken as 1.1 x the rail distance). 東岩槻 -> 岩槻 (2.4 km rail) = 1,300 yen. DECISIONS R-19.</summary>
        public static int FareFor(float railKm)
        {
            float road = Mathf.Max(0f, railKm) * 1.1f;
            int steps = road <= 1.027f ? 0 : Mathf.CeilToInt((road - 1.027f) / 0.213f);
            return 500 + steps * 100;
        }
        /// <summary>Minutes of the drive: 20 km/h in town plus 3 min to get going.</summary>
        public static float MinutesFor(float railKm) { return 3f + Mathf.Max(0f, railKm) * 1.1f / 20f * 60f; }

        public static readonly int Fare = FareFor(RailNames.Km(RailNames.Higashi, RailNames.Iwatsuki));
        public static readonly float DriveMinutes = MinutesFor(RailNames.Km(RailNames.Higashi, RailNames.Iwatsuki));
        static readonly string Verb_ = "Take a taxi to Iwatsuki Station (" + Fare.ToString("N0", System.Globalization.CultureInfo.InvariantCulture) + " yen)";
        public static readonly string ArrivalLine = "The taxi drops you at Iwatsuki Station, East Exit. (" + Fare.ToString("N0", System.Globalization.CultureInfo.InvariantCulture) + " yen)";

        protected override string DefaultVerb { get { return Verb_; } }
        public override bool CanInteract { get { return base.CanInteract && !RailTravel.Busy; } }

        public override void Interact(Interactor who)
        {
            if (RailTravel.Busy) return;
            if (IcCard.Cash < Fare) { if (GameHud.I != null) GameHud.I.Toast("Not enough cash for the taxi (" + Fare + " yen)."); return; }
            var rs = IcCard.Rail;
            string back = string.IsNullOrEmpty(rs.townTime) ? RailTravel.CurrentTime : rs.townTime;
            Raise("use");
            RailTravel.Go(GameScenes.Town(back), "fromstation", d =>
            {
                d.rail.cash -= Fare;
                d.clockMinutes += DriveMinutes;
                d.rail.townTime = "";
                d.rail.arriveNote = Note;
            });
        }
    }
}
