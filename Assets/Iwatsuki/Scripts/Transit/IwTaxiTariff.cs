// IwTaxiTariff.cs  -  the taxi meter of the Iwatsuki taxis (Design/Transit/BUILD_PROMPT.md 7.2, DECISIONS TX-rows). Plain C#, no Unity objects,
// allocation-free, so tests run it without a scene.
//
// Tariff (Saitama area, revised 16 Mar 2026; the same table on the 岩槻タクシー, 日本交通埼玉 and ツルヤ交通 pages, plan doc "Taxis in Iwatsuki"):
//   start      500 yen for the first 1027 m
//   step       100 yen per 213 m after that (the meter jumps to 600 the moment the start distance is passed)
//   slow time  100 yen per 80 s of running at 10 km/h or less (時間距離併用): slow seconds count INSTEAD of distance, as one 213 m step per 80 s
//   night      +20 % from 22:00 to 05:00, applied the way meters do it: every distance and the time step shrink by 1/1.2 (inferred from
//              meter practice, DECISIONS TX row), i.e. 500 yen for 856 m, 100 yen per 177.5 m, per 66.7 s
//   pick-up    500 yen added once when the taxi was called (迎車料金); hailing on the street has no fee
// The meter accumulates "day metres": real metres x 1.2 at night, slow seconds x 213/80 (x 1.2 at night). The fare is read from the day table.
using System;

namespace Iwatsuki
{
    public struct IwTaxiTariffTable
    {
        public int startYen;          // 500
        public float startMetres;     // 1027
        public int stepYen;           // 100
        public float stepMetres;      // 213
        public float slowSeconds;     // 80 s per step
        public float slowSpeed;       // 10 km/h in m/s
        public float nightFactor;     // 1.2
        public int nightFromMinute;   // 22:00
        public int nightToMinute;     // 05:00
        public int pickupYen;         // 500

        /// <summary>Saitama area tariff in force since 16 Mar 2026 (used for every in-game year, TX row: the 2023 distances were not confirmed).</summary>
        public static IwTaxiTariffTable Saitama2026
        {
            get
            {
                return new IwTaxiTariffTable
                {
                    startYen = 500, startMetres = 1027f, stepYen = 100, stepMetres = 213f, slowSeconds = 80f, slowSpeed = 10f / 3.6f,
                    nightFactor = 1.2f, nightFromMinute = 22 * 60, nightToMinute = 5 * 60, pickupYen = 500
                };
            }
        }
    }

    /// <summary>One running taxi meter. A struct with no references: copy it to snapshot, reset with Start.</summary>
    public struct IwTaxiMeter
    {
        public IwTaxiTariffTable table;
        public double dayMetres;      // accumulated equivalent day metres
        public bool running;
        public bool called;           // pick-up fee charged
        public bool nightNow;         // last tick was in the night window (割増 sign)

        public static IwTaxiMeter Create(IwTaxiTariffTable table) { return new IwTaxiMeter { table = table }; }

        public void Start(bool calledTaxi) { dayMetres = 0; running = true; called = calledTaxi; }
        public void Stop() { running = false; }

        public static bool IsNight(IwTaxiTariffTable t, float minuteOfDay)
        {
            float m = minuteOfDay % 1440f; if (m < 0f) m += 1440f;
            return t.nightFromMinute > t.nightToMinute ? (m >= t.nightFromMinute || m < t.nightToMinute)
                                                       : (m >= t.nightFromMinute && m < t.nightToMinute);
        }

        /// <summary>Advance by one frame: metres driven, seconds passed, current speed (m/s), town clock minute of the day.</summary>
        public void Tick(float metres, float seconds, float speed, float minuteOfDay)
        {
            if (!running) return;
            nightNow = IsNight(table, minuteOfDay);
            double f = nightNow ? table.nightFactor : 1.0;
            if (speed <= table.slowSpeed) dayMetres += seconds * (table.stepMetres / table.slowSeconds) * f;
            else dayMetres += metres * f;
        }

        /// <summary>Fare shown on the meter, without the pick-up fee.</summary>
        public int MeterYen { get { return FareFor(table, dayMetres); } }
        /// <summary>What the passenger pays: meter plus the pick-up fee when the taxi was called.</summary>
        public int TotalYen { get { return MeterYen + (called ? table.pickupYen : 0); } }

        public static int FareFor(IwTaxiTariffTable t, double dayMetres)
        {
            if (dayMetres <= t.startMetres) return t.startYen;
            // the meter jumps the moment a distance is passed: 600 for (1027, 1240] m, 700 for (1240, 1453] m, ...
            int steps = (int)Math.Ceiling((dayMetres - t.startMetres) / t.stepMetres);
            return t.startYen + steps * t.stepYen;
        }
    }
}
