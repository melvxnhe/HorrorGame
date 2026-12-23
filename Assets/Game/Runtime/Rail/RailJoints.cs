// RailJoints.cs  -  which rail joint comes next (full review round 3, R3A-7; DECISIONS FR-416). One clip at one pitch and level sounded about
// 190 times in a ride of three minutes. Now four clips (Tools/world/station/rail_audio.py), a pitch of 0.96 to 1.04 and +-1.5 dB per joint,
// never the same clip twice running, the worn joint (a double hit) one in twelve, and one joint in fifteen is welded: nothing to hear.
// Seeded: the same ride sounds the same in every run (renders, tests). One instance per train; no allocation per joint.
namespace Game
{
    public sealed class RailJoints
    {
        /// <summary>sounds.json ids; the last one is the worn joint.</summary>
        public static readonly string[] Ids = { "joint_clack", "joint_clack_2", "joint_clack_3", "joint_clack_4" };
        public const float PitchSpread = 0.04f, LevelSpreadDb = 1.5f, WornChance = 1f / 12f, WeldedChance = 1f / 15f;

        public struct Hit
        {
            public int variant;
            public float pitch, gain;
            public bool welded;
            public string Id { get { return Ids[variant]; } }
        }

        readonly System.Random rnd;
        int last = -1;

        public RailJoints(int seed) { rnd = new System.Random(seed); }

        /// <summary>The next joint of the line. Both bogies of a car run over the same one: ask once, play the answer twice.</summary>
        public Hit Next()
        {
            int plain = Ids.Length - 1, v = rnd.Next(plain);
            if (v == last) v = (v + 1 + rnd.Next(plain - 1)) % plain;
            if (last != plain && rnd.NextDouble() < WornChance) v = plain;
            last = v;
            return new Hit
            {
                variant = v, welded = rnd.NextDouble() < WeldedChance,
                pitch = 1f + PitchSpread * (2f * (float)rnd.NextDouble() - 1f),
                gain = UnityEngine.Mathf.Pow(10f, LevelSpreadDb * (2f * (float)rnd.NextDouble() - 1f) / 20f),
            };
        }
    }
}
