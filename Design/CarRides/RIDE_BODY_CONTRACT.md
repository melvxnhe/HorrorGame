# Ride body contract (Veh_KeiTall_Ride)

Dec 20, 2026 · the interface between the ride body model (`Tools/world/car/ride_body_build.py`), the Iwatsuki prefab builder (`IwWorldBuilder.Traffic`, ride bodies) and the game (`Assets/Game/Runtime/Car/`). Build prompt: `Design/CarRides/BUILD_PROMPT.md` 6.4 and 6.6.

## Files

- `Assets/Iwatsuki/Art/Traffic/Veh_KeiTall_Ride.fbx`: made by `/home/user/bpyvenv/bin/python Tools/world/car/ride_body_build.py`.
- `Assets/Iwatsuki/Art/Traffic/Veh_KeiTall_Ride.json`: written by the same script.

## Axes

Vehicle space = the Unity axes of the vehicle root: x to the vehicle's right, y up, z forward, origin = footprint centre on the ground (the same as `Vehicles.json`). Blender axes as in the world scripts: front = -Y, the car's right = -X, z up; vehicle space from Blender: (x, y, z) -> (-x, z, -y). Japan is right-hand drive: the driver sits on the RIGHT (+x), the player's lift seat `front_left` on the LEFT (-x), the kerb side.

## Objects in the FBX (names exact)

| Object | What | Notes |
|---|---|---|
| `Body_LOD0` | exterior shell of `kei_tall` (`Tools/world/blender/streets_cars.py`), same numbers | without the simple `interior()` and without the driver silhouette; the front-left door glass is NOT part of it; materials as the traffic body (`IW_Car_Body` paint, `IW_Car_Headlamp`, `IW_Car_TailLamp`, glass, trim) so the prefab builder's lamp and paint code works |
| `Body_LOD1`, `Body_LOD2` | as `Veh_KeiTall` | LOD1 / LOD2 have no cabin |
| `WheelL_LOD0`, `WheelR_LOD0`, `WheelL_LOD1`, `WheelR_LOD1` | as `Veh_KeiTall` | one wheel per side, origin on the axle |
| `Cabin_LOD0` | the first-person cabin, static | floor, door cards to the belt line with window switches and handles, A/B/C pillar trims, headliner, dashboard (RHD: meter hood on the right, centre stack with a radio face, glove box opening on the left), steering wheel, centre mirror (dark glass, no camera), seats with headrests, rear bench, belt buckle and strap at the front left; own geometry only |
| `Driver_Seated` | own low-poly seated driver in the right front seat, hands on the wheel | material `IW_Veh_Driver` or own dark cloth / skin |
| `Glass_FL` | the front-left door glass, its own object | origin at its own centre; it slides straight down (local -y) by `windowDrop` m into the door |
| `Visor_FL` | passenger sun visor | origin on its hinge line (hinge along vehicle x), turns down about local x |
| `GloveLid` | glove box lid | origin on its lower hinge line (along x), opens about local x |
| `DashLights` | meter faces and radio display | material `IW_Car_DashLight` (the builder makes Off / On variants; emissive only, no Light) |
| `RoofLamp` | the roof lamp lens | material `IW_Car_RoofLamp` (Off / On variants) |

Triangle budget for `Body_LOD0 + Cabin_LOD0 + Driver_Seated + parts`: about 6-10 k more than `Veh_KeiTall` LOD0.

## Veh_KeiTall_Ride.json

Same fields as the `Veh_KeiTall` entry of `Vehicles.json` (`length`, `width`, `height`, `wheelbase`, `wheelRadius`, `wheels`, `lamps`, `indicators`, `kind`, `kei`), plus:

```
"cabin": {
  "seats": {                       // eye point of a seated adult (vehicle space), rest yaw (deg, 0 = forward), where they stand after getting out
    "front_left":  { "eye": [x, y, z], "yaw": 0, "exit": [x, 0, z], "yawLimit": 110, "pitchUp": 40, "pitchDown": 50, "door": "L", "phone": true },
    "driver":      { ... "door": "R" },
    "rear_left":   { ... "yawLimit": 120 },
    "rear_right":  { ... }
  },
  "hotspots": {                    // trigger boxes (centre, size in vehicle space) the game turns into interactables
    "Hotspot_DoorOutside": { "pos": [x, y, z], "size": [sx, sy, sz] },   // OUTSIDE the body box: centre x < -(width/2) - 0.03
    "Hotspot_DoorInside":  { ... },  // the inside handle of the front-left door
    "Hotspot_Belt":        { ... },  // the belt at the front-left B pillar / buckle
    "Hotspot_Window":      { ... },  // window switch on the front-left door card
    "Hotspot_Radio":       { ... },  // radio knob on the centre stack
    "Hotspot_GloveBox":    { ... },  // the glove box lid
    "Hotspot_Visor":       { ... }   // the passenger visor
  },
  "pivots": { "Glass_FL": [x, y, z], "Visor_FL": [x, y, z], "GloveLid": [x, y, z] },
  "windowDrop": 0.42,
  "zone": { "pos": [x, 0.05, z], "size": [sx, sy, sz] },   // cabin sound box (IwIndoorZone), from the floor up
  "tris": { "Body_LOD0": n, "Cabin_LOD0": n, "Driver_Seated": n, "parts": n }
}
```

Hotspot boxes are small (5-25 cm) and placed where the player's view ray from the seat eye (reach 2.0 m) meets them; none overlaps another.

## Prefab (IwWorldBuilder.Traffic, `Assets/Iwatsuki/Generated/Traffic/Veh_KeiTall_Ride.prefab`)

Built like `Veh_KeiTall` (wheel pivots, lamps, indicators, night beam and road glow, box collider, kinematic rigidbody, layer Vehicle, `IwVehicleRig`), plus: `Cabin_LOD0`, `Driver_Seated` and the parts in LOD0 only; an `IwCabin` on the root with one `IwSeatAnchor` per seat (child objects `Seat_<id>` under `Body`, so they pitch with the body), the moving parts, the dash and roof lamp material pairs, an `IwIndoorZone` child `CabinZone` (inactive until a player sits inside) and one child `Hotspot_<Kind>` per hotspot with a trigger `BoxCollider` (layer Default). The game (`CarRideDirector.AddControls`) adds a `CarCabinControl` to each hotspot at scene start. `IwTrafficSystem.rideBodyPrefabs` = [this prefab], `ridePaints` = the kei paints.
