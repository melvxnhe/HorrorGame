// GameAssembler.Car.cs  -  step "Car" of the game assembly (Design/CarRides/BUILD_PROMPT.md 6.5; DECISIONS CR-). Generator code only:
// every assembler run puts a CarPassenger next to GamePlayer and rebuilds GameRuntime/Car (CarRideDirector with rides.json, and
// CarCabinAudio with the own-synthesis cabin clips of Tools/car_audio/car_audio.py). The ride bodies themselves (Veh_KeiTall_Ride, cabin,
// seats, hotspots) are built by IwWorldBuilder.Traffic; the director adds the CarCabinControl interactables to their hotspots at scene
// start (Iwatsuki never references Game). Only GameRuntime is replaced, so no re-bake is needed.
using Iwatsuki;
using Iwatsuki.EditorTools;
using UnityEditor;
using UnityEngine;

namespace Game.EditorTools
{
    public static partial class GameAssembler
    {
        public const string RidesJsonPath = "Assets/Game/Content/rides.json";
        public const string CarAudioDir = "Assets/Game/Audio/Car";

        static partial void StepCar(Ctx c)
        {
            if (c.player == null) { c.Check("car: player present", false, "no player"); return; }
            var gp = c.player.GetComponent<GamePlayer>();
            var pas = AddCarPassenger(c.player, gp);
            c.Check("car: CarPassenger on the player next to GamePlayer", pas != null && gp != null && gp.passenger == pas, c.player.name);

            var json = AssetDatabase.LoadAssetAtPath<TextAsset>(RidesJsonPath);
            c.Check("car: rides.json present", json != null, RidesJsonPath);
            var content = CarRideContent.Load(json != null ? json.text : null);
            bool anyEnabled = false;
            foreach (var r in content.rides) if (r.enabled) anyEnabled = true;
            c.Check("car: rides.json parses, every ride a disabled placeholder (story rule)", content.rides.Count > 0 && !anyEnabled, content.rides.Count + " rides, enabled " + anyEnabled);

            var car = c.Child("Car").gameObject;
            var dir = car.GetComponent<CarRideDirector>(); if (dir == null) dir = car.AddComponent<CarRideDirector>();
            var au = WireCarAudio(car);
            dir.ridesJson = json; dir.cabinAudio = au;
            c.Check("car: CarCabinAudio wired (16 own clips, Prop3D preset)", au.Missing() == 0 && au.preset != null, au.Missing() + " clips missing, preset " + (au.preset != null));

            var sys = c.iwRuntime.GetComponentInChildren<IwTrafficSystem>(true);
            c.Check("car: traffic system present", sys != null, "IwatsukiRuntime/Traffic");
            GameObject body = null;
            if (sys != null && sys.rideBodyPrefabs != null) foreach (var b in sys.rideBodyPrefabs) if (b != null && b.name == IwWorldBuilder.RideBodyName) body = b;
            var cab = body != null ? body.GetComponent<IwCabin>() : null;
            c.Check("car: traffic system has the ride body with an IwCabin and a front_left seat", cab != null && cab.Seat("front_left") != null,
                body != null ? body.name : "no " + IwWorldBuilder.RideBodyName + " in rideBodyPrefabs (rebuild traffic: IwWorldBuilder.PatchTrafficBatch)");
            int bodies = 0;
            foreach (var r in content.rides) { bool found = false; if (sys != null) foreach (var b in sys.rideBodyPrefabs) if (b != null && b.name == r.body) found = true; if (found) bodies++; }
            c.Check("car: every ride's body is a ride body of the traffic system", bodies == content.rides.Count, bodies + " of " + content.rides.Count);
            c.Log("car: CarRideDirector with " + content.rides.Count + " placeholder rides, ride body " + (body != null ? body.name : "missing"));
        }

        /// <summary>CarPassenger on the player (idempotent), wired to GamePlayer and the Interactor. Public for the tests.</summary>
        public static CarPassenger AddCarPassenger(GameObject player, GamePlayer gp)
        {
            var p = player.GetComponent<CarPassenger>();
            if (p == null) p = player.AddComponent<CarPassenger>();
            p.player = gp; p.interactor = player.GetComponent<Interactor>();
            if (gp != null) gp.passenger = p;
            return p;
        }

        public static CarCabinAudio WireCarAudio(GameObject go)
        {
            var a = go.GetComponent<CarCabinAudio>();
            if (a == null) a = go.AddComponent<CarCabinAudio>();
            a.preset = AssetDatabase.LoadAssetAtPath<FtfAudioSourcePreset>(BikePresetPath);
            a.SetClips(n => AssetDatabase.LoadAssetAtPath<AudioClip>(CarAudioDir + "/" + n + ".wav"));
            return a;
        }
    }
}
