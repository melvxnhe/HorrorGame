// SaveData.cs  -  the save-file schema (Design/PhaseC/RESEARCH_PHONE_INTERACTION.md R7, RESEARCH_MENUS.md C.4, PLAN 1 #10).
// JsonUtility-friendly: public fields, lists instead of dictionaries. One file per save under <persistentDataPath>/saves/.
// Every system that keeps state between sessions writes into one section here; world objects use their persistent id
// (GamePersistentId) and an opaque per-component state string (IGameStateful) so the schema does not grow with every new prop.
// saveVersion rises with every incompatible change; SaveSystem migrates older files.
using System;
using System.Collections.Generic;
using UnityEngine;

namespace Game
{
    public enum SaveKind { Auto = 0, Manual = 1, Chapter = 2 }

    [Serializable]
    public class SaveData
    {
        public const int CurrentVersion = 1;

        // ---- header (shown on the load page)
        public int saveVersion = CurrentVersion;
        public string buildId = "";
        public string savedUtc = "";              // ISO 8601
        public double playSeconds;
        public SaveKind kind;
        public int slot;                          // manual 1-3, auto 0 (current) / 1 (previous)
        public string chapterId = "";
        public string placeName = "";             // "Café staff room"
        public string thumbnailFile = "";         // PNG next to the save, optional

        // ---- scene, clock and player
        public string scene = "evening";          // evening | night | day (GameRoot.sceneKey)
        public int dayIndex;                      // in-game day (0 = 15 August, the story's first day; placeholder)
        public const float StartClock = 17 * 60 + 58;     // New Game: the 18:00 bell rings, the last bus (18:17) can be caught (DECISIONS FR-1)
        public float clockMinutes = StartClock;   // in-game clock, absolute minutes after the midnight before day `dayIndex` (runs past 1440)
        public Vector3 playerPos;
        public float playerYaw, playerPitch;
        public bool crouched;
        public int droneNight = -1;               // game night (NightNow) whose opening drone was heard (SceneAmbience, FR-417); -1 = none

        // ---- story
        public List<FlagEntry> flags = new List<FlagEntry>();
        public string objectiveId = "";
        public List<string> firedBeats = new List<string>();

        // ---- world objects (doors, drawers, switches, items, one-shot triggers)
        public List<ObjectState> objects = new List<ObjectState>();

        // ---- pockets
        public List<string> pockets = new List<string>();
        public List<string> inspectedItems = new List<string>();

        // ---- phone
        public PhoneSave phone = new PhoneSave();

        // ---- rail (train ride, Design/Train/BUILD_PROMPT.md R1): IC card balance, cash, the gate a card entered by
        public RailSave rail = new RailSave();

        // ---- travel: bike, share scooters, taxi / bus
        public BikeSave bike = new BikeSave();     // the player's bike (Design/Bike, BK-7); older saves read the default: parked at home
        public ShareSave share = new ShareSave();  // rental e-scooters (Design/Scooter, SC-8); older saves read the default: start stock
        public TransitSave transit = new TransitSave();   // last taxi / bus fare (Design/Transit 10.5, 12.2); older saves read the default

        // ---- helpers
        /// <summary>Calendar day of the clock now: dayIndex plus the midnights the clock has passed. The clock itself is never normalised
        /// (timetables and rides compare absolute minutes).</summary>
        public int DayNow { get { return dayIndex + Mathf.FloorToInt(clockMinutes / 1440f); } }
        /// <summary>Game night of the clock now: the day its evening belongs to; the hours after midnight still count to the evening before.</summary>
        public int NightNow { get { return dayIndex + Mathf.FloorToInt((clockMinutes - 720f) / 1440f); } }
        public int GetFlag(string key, int fallback = 0)
        {
            foreach (var f in flags) if (f.key == key) return f.value;
            return fallback;
        }
        public void SetFlag(string key, int value)
        {
            foreach (var f in flags) if (f.key == key) { f.value = value; return; }
            flags.Add(new FlagEntry { key = key, value = value });
        }
        public string GetObject(string id)
        {
            foreach (var o in objects) if (o.id == id) return o.state;
            return null;
        }
        public void SetObject(string id, string state)
        {
            foreach (var o in objects) if (o.id == id) { o.state = state; return; }
            objects.Add(new ObjectState { id = id, state = state });
        }
        /// <summary>Calendar date of the clock now (01-7, 14-5): past midnight it is the next day, after 31 August it is September.</summary>
        public DateTime DateNow { get { return Iwatsuki.IwCalendar.Date(DayNow); } }
        /// <summary>"8月15日 (金) 21:40" style in-game date and time for the load page and the Continue line.</summary>
        public string ClockLabel()
        {
            int m = Mathf.FloorToInt(clockMinutes) % (24 * 60); if (m < 0) m += 24 * 60;
            var date = DateNow;
            return date.Month + "月" + date.Day + "日 (" + "日月火水木金土"[(int)date.DayOfWeek] + ") " + (m / 60).ToString("00") + ":" + (m % 60).ToString("00");
        }
    }

    /// <summary>Train ride state (DECISIONS R-2). Section version like PhoneSave: files without it read 0 and SaveSystem.Migrate lifts them.
    /// Money is a placeholder amount until the story sets it (no wallet system exists yet).</summary>
    [Serializable]
    public class RailSave
    {
        public const int CurrentVersion = 1;
        public const int StartBalance = 1240, StartCash = 3000;     // placeholder amounts (R-2)
        public int version;                       // 0 in files written before the train ride
        public int icBalance = StartBalance;      // yen on the PASMO card (max 20 000)
        public int cash = StartCash;              // yen in the wallet
        public string inStation = "";             // station the card entered by; "" = outside the paid area
        public float inAtMinutes;                 // clock when it entered
        public string rideFrom = "", rideTo = ""; // set while a ride scene runs (RideController), "" otherwise
        public int rideRun = -1, rideDir;         // timetable run and direction of the ride
        public string rideStage = "";             // "" | "cruise" (carriage scene) | "pullin" (destination station scene)
        public int rideCar;                       // car index the player rides in (0 = car 1, Omiya end)
        public Vector3 rideLocal;                 // player feet in car-local coordinates (RailLayout car axes)
        public float rideYaw;                     // player yaw relative to the car
        public float rideKm;                      // km ridden since the card entered (riding past and back, R-5)
        public string townTime = "";              // not used any more: every load asks the clock (FR-16); kept for the save format
        public string arriveAt = "";              // RailSpawn id the next scene places the player at ("" = the saved position)
        public string arriveNote = "";            // a line to show after arriving ("taxi"; RailSpawn shows it once and clears it)
    }

    [Serializable] public class FlagEntry { public string key; public int value; }
    [Serializable] public class ObjectState { public string id; public string state; }

    [Serializable]
    public class PhoneSave
    {
        /// <summary>Section version (Town life M1). Files without it read 0; SaveSystem.Migrate lifts them (nothing to convert:
        /// PendingMessage.heldSeconds reads 0). New fields here keep SaveData.CurrentVersion, which is for incompatible changes.</summary>
        public const int CurrentVersion = 2;
        public int version;                       // 0 in files written before Town life; GameState.NewGame and Migrate set it
        public int battery = 82;
        public List<ThreadSave> threads = new List<ThreadSave>();
        public List<PendingMessage> pending = new List<PendingMessage>();
        public List<string> unlockedClips = new List<string>();
        public List<string> watchedClips = new List<string>();
        public List<string> likedClips = new List<string>();
        public int feedIndex;
        public List<string> discoveredPlaces = new List<string>();
        public string destinationId = "";
        public string lastApp = "messages";
    }

    [Serializable]
    public class ThreadSave
    {
        public string threadId;
        public List<string> delivered = new List<string>();   // message ids in order
        public List<string> read = new List<string>();
        public List<ChoiceSave> answers = new List<ChoiceSave>();
    }

    /// <summary>The player's bike (Design/Bike/PLAN.md "Saving"). placed = false: at its home spot (New Game, saves from before the bike).
    /// condition: 0 Ok, 1 Flat, 2 ChainOff, 3 Missing, 4 Moved, 5 Removed (BikeCondition). A save made while riding loads standing still on
    /// the bike; a load inside a no-ride zone gets the player off and parks the bike outside.</summary>
    [Serializable]
    public class BikeSave
    {
        public bool placed;
        public Vector3 pos;
        public float yaw;
        public bool locked;
        public int condition;
        public bool riding;
        public string spotId = "";
        public string profile = "";
    }

    /// <summary>Rental e-scooters (Design/Scooter/BUILD_PROMPT.md 6.8). placed = false: the start stock (New Game, older saves).
    /// Times are GameState play seconds (the meter runs in real play time).</summary>
    [Serializable]
    public class ShareSave
    {
        public bool placed;
        public bool signedUp, quizPassed;
        public List<ShareVehicleSave> vehicles = new List<ShareVehicleSave>();
        public List<SharePortSave> ports = new List<SharePortSave>();
        public string rentalVehicle = "";        // empty = no rental
        public double rentalStart;
        public bool temporaryStop;
        public float rentalMeters;
        public string rentalFromPort = "";
        public string rentalStartClock = "";
        public bool riding;                      // saved while on the rented scooter: loads standing still on it
        public string reservedVehicle = "";
        public double reservedUntil;
        public int receiptCounter;
        public List<ShareReceipt> receipts = new List<ShareReceipt>();
    }

    /// <summary>A fleet scooter: docked (port + slot), free-standing (port empty, slot -1, pos / yaw: a temporary stop) or offline
    /// (not in the world; a story took it out of the stock).</summary>
    [Serializable]
    public class ShareVehicleSave
    {
        public string id = "";
        public string port = "";
        public int slot = -1;
        public Vector3 pos;
        public float yaw;
        public float battery = 1f;
        public bool offline;
        public bool unlockFails;
    }

    /// <summary>Story state of a port: slots blocked by others (full port without scooters to rent).</summary>
    [Serializable] public class SharePortSave { public string id = ""; public int blocked; }

    [Serializable]
    public class ShareReceipt
    {
        public int number;
        public string vehicle = "", fromPort = "", toPort = "";
        public string startClock = "", endClock = "";
        public float minutes, meters;
        public int yen;
        public bool photo;
    }

    /// <summary>The last paid taxi ride (the receipt item's text is filled from it, TransitMath.ReceiptText) and the last bus ride
    /// (Design/Transit/BUILD_PROMPT.md 10.5, 12.2; no wallet, answer 3). Minutes are minutes after midnight, days the save's dayIndex.</summary>
    [Serializable]
    public class TransitSave
    {
        public int taxiFare, taxiDay, taxiRides;
        public float taxiMinute;
        public string taxiFrom = "", taxiTo = "";
        public int busFare, busDay, busRides;
        public bool busIc;
        public float busMinute;
        public string busFrom = "", busTo = "";
    }

    [Serializable] public class ChoiceSave { public string messageId; public string choiceId; }
    /// <summary>heldSeconds: how long a delivery.prefer = "walking" message has waited for the player to walk (Town life M1).</summary>
    [Serializable] public class PendingMessage { public string threadId; public string messageId; public float delaySeconds; public float heldSeconds; }

    /// <summary>A component whose state survives saving. Its GameObject carries a GamePersistentId.</summary>
    public interface IGameStateful
    {
        /// <summary>Opaque state (short string or JSON); null = nothing to save.</summary>
        string CaptureState();
        void RestoreState(string state);
    }
}
