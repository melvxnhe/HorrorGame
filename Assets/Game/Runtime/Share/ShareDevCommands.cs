// ShareDevCommands.cs  -  "share" commands for the developer console (Design/Scooter/BUILD_PROMPT.md 9.1). Debug tooling only, like
// BikeDevCommands: the console exists in the Editor, development and GAME_DEV builds (IwDevConsole); the release build never shows it.
//   share                         state: signed up, rental (vehicle, minutes, fare, battery, temporary stop), reservation, ports
//   share ports                   each port: free scooters (id, battery) and free slots
//   share tp <port>               the player to a port (a, b, c or the full id), 2 m in front of the slots
//   share signup                  signs up with the quiz passed
//   share rent <id>               rents a scooter as the app would (no walking there)
//   share return                  ends the rental when it can end now (parked in a free slot, or stranded)
//   share stock <port> <n>        story setter: n scooters docked at the port
//   share block <port> <n>        story setter: n slots taken by others
//   share battery <id|rental> <0..1>
//   share fail <id> [on|off]      the scooter refuses to unlock
// Registered into IwDevConsole.Extra after the first scene load (Iwatsuki never references the game).
using System.Globalization;
using System.Text;
using Iwatsuki;
using UnityEngine;

namespace Game
{
    public static class ShareDevCommands
    {
        static bool added;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        public static void Register()
        {
            if (added) return;
            added = true;
            IwDevConsole.Extra.Add(Run);
            IwDevConsole.ExtraHelp.Add("share [ports|tp <port>|signup|rent <id>|return]  rental state, go to a port, sign up, rent, end");
            IwDevConsole.ExtraHelp.Add("share stock|block <port> <n> / share battery <id|rental> <0..1> / share fail <id> [on|off]");
        }

        static string F(float x) { return x.ToString("0.00", CultureInfo.InvariantCulture); }

        static string PortId(ShareSystem s, string arg)
        {
            if (string.IsNullOrEmpty(arg)) return "";
            if (s.Content.Port(arg) != null) return arg;
            string id = "port_" + arg;
            return s.Content.Port(id) != null ? id : "";
        }

        /// <summary>(verb, rest) -> lines, or null when the verb is not "share". Public for the tests.</summary>
        public static string[] Run(string verb, string rest)
        {
            if (verb != "share") return null;
            var s = ShareSystem.I;
            if (s == null || s.Model == null) return new[] { "no share system in this scene" };
            var m = s.Model;
            var parts = (rest ?? "").ToLowerInvariant().Split(new[] { ' ' }, System.StringSplitOptions.RemoveEmptyEntries);
            string a = parts.Length > 0 ? parts[0] : "", arg = parts.Length > 1 ? parts[1] : "", arg2 = parts.Length > 2 ? parts[2] : "";
            double now = GameState.Data != null ? GameState.Data.playSeconds : 0.0;
            switch (a)
            {
                case "":
                    {
                        string rental = "no rental";
                        if (m.HasRental)
                        {
                            var v = m.Rental;
                            float min = m.Minutes(now);
                            rental = "rental " + m.Data.rentalVehicle + ": " + F(min) + " min, ¥" + m.Fare(min) + ", battery " + F(v != null ? v.battery : 0f)
                                + (m.Data.temporaryStop ? ", temporary stop" : "") + (s.RentalRidden ? ", ridden" : "")
                                + (s.CanReturnNow ? ", can end now" : "") + (m.Stranded ? ", STRANDED" : "");
                        }
                        string res = string.IsNullOrEmpty(m.Data.reservedVehicle) ? "" : ", reserved " + m.Data.reservedVehicle;
                        return new[] { "share: " + (m.SignedUp ? "signed up" : "not signed up") + ", " + rental + res,
                                       "receipts " + m.Data.receipts.Count + ", ports " + s.ports.Length + ", scooters " + s.scooters.Length };
                    }
                case "ports":
                    {
                        var lines = new string[s.Content.ports.Count];
                        for (int i = 0; i < lines.Length; i++)
                        {
                            var p = s.Content.ports[i];
                            var sb = new StringBuilder(p.id + " (" + p.label + "): ");
                            int n = 0;
                            for (int k = 0; k < m.Data.vehicles.Count; k++)
                            {
                                var v = m.Data.vehicles[k];
                                if (v.offline || v.port != p.id) continue;
                                sb.Append(n++ == 0 ? "" : ", ").Append(v.id).Append(' ').Append(F(v.battery));
                            }
                            if (n == 0) sb.Append("no scooters");
                            sb.Append("; free slots ").Append(m.FreeSlots(p.id)).Append(p.listOnly ? " (list only)" : "");
                            lines[i] = sb.ToString();
                        }
                        return lines;
                    }
                case "tp":
                    {
                        var player = GameRoot.I != null ? GameRoot.I.Player as GamePlayer : null;
                        if (player == null) return new[] { "no player" };
                        string id = PortId(s, arg);
                        var def = id.Length > 0 ? s.Content.Port(id) : null;
                        if (def == null || def.listOnly) return new[] { "ports: a b c" };
                        var r = player.rider;
                        if (r != null && r.Active) r.ForceDismount(null, true);
                        var port = s.Port(id);
                        var c = port != null ? port.transform.position : new Vector3(def.x, 0f, def.z);
                        var feet = RideVehicle.GroundAt(c + def.Forward * 2f);
                        player.Teleport(feet, def.yaw + 180f);
                        return new[] { "at " + id };
                    }
                case "signup": m.SignUp(true); return new[] { "signed up (quiz passed)" };
                case "rent":
                    {
                        if (string.IsNullOrEmpty(arg)) return new[] { "share rent <id>" };
                        var result = s.RentFromApp(arg);
                        return new[] { "rent " + arg + ": " + result.ToString() };
                    }
                case "return":
                    {
                        if (!m.HasRental) return new[] { "no rental" };
                        if (!s.CanReturnNow) return new[] { "can't end here: park in a free slot first" };
                        var rc = s.Return(false);
                        return new[] { rc != null ? "ended: " + rc.minutes + " min, ¥" + rc.yen + " at " + rc.toPort : "not ended" };
                    }
                case "stock":
                case "block":
                    {
                        string id = PortId(s, arg);
                        int n;
                        if (id.Length == 0 || !int.TryParse(arg2, NumberStyles.Integer, CultureInfo.InvariantCulture, out n)) return new[] { "share " + a + " <port> <n>" };
                        if (a == "stock") m.SetStock(id, n); else m.SetBlockedSlots(id, n);
                        return new[] { a + " " + id + " " + n };
                    }
                case "battery":
                    {
                        string id = arg == "rental" ? m.Data.rentalVehicle : arg;
                        float b;
                        if (string.IsNullOrEmpty(id) || m.Vehicle(id) == null || !float.TryParse(arg2, NumberStyles.Float, CultureInfo.InvariantCulture, out b))
                            return new[] { "share battery <id|rental> <0..1>" };
                        m.SetBattery(id, b);
                        return new[] { "battery " + id + " " + F(Mathf.Clamp01(b)) };
                    }
                case "fail":
                    {
                        if (string.IsNullOrEmpty(arg) || m.Vehicle(arg) == null) return new[] { "share fail <id> [on|off]" };
                        bool on = arg2 != "off";
                        m.SetUnlockFails(arg, on);
                        return new[] { arg + (on ? " refuses to unlock" : " unlocks again") };
                    }
                default:
                    return new[] { "share: unknown '" + a + "'. share [ports|tp|signup|rent|return|stock|block|battery|fail]" };
            }
        }
    }
}
