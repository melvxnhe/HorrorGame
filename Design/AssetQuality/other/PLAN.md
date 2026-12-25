# Asset quality, thread C: other assets (phase AQ, from 2026-12-25)

Melvin: "a huge asset quality update ... each to be the best and im actually talking the best in the entire world. if you think it is, try and disprove it each loop."
Workflow of all three threads: `../WORKFLOW.md` (copy of the project file). This file adapts it to everything that is neither a building nor a plant.

## Families

Rank = screen time x distance from the best, first guess of the lead after looking at the pictures of 2026-12-24; the researchers correct it.

| Id | Family | Generators (owner of these files while the family is open) | Rank |
|---|---|---|---|
| road | Asphalt, patches, cracks, paint, kerbs, gutters, lids, paving, coin parks | `streets_world.py` (roads, markings, lots), `town_road.py`, `town_wear.py`, `IwTown.shader` | 1 |
| cars | Kei cars, hatch, minivan, van, truck, parked and driving; ride car cabin | `streets_cars.py`, `car_dress.py`, `streets_cars_textures.py`, `traffic/vehicles_build.py`, `car/ride_body_build.py`, `IwPaint.shader`, `IwPaintGlass.shader` | 2 |
| walls | Block walls, fences, gates, guard rails, railway fence, hoarding | wall part of `streets_world.py`, `IwWorld` colliders unchanged | 3 |
| poles | Power poles, transformers, wires, street lamps, small lamp fittings | `streets_poles.py`, `light_build.py`, wire and lamp part of `streets_world.py` | 4 |
| signs | Signals, traffic signs, mirrors, bus stops, boards, barriers, cones, bollards, banners | `streets_kit.py`, `transit/transit_build.py`, `transit_textures.py`, sign textures | 5 |
| vend | Drinks machines, bins, phone box, post box, pay machine, smoking stand | `streets_vending.py`, `phone_box.py`, `street_things_textures.py` | 6 |
| yard | AC units, gas bottles, meters, heaters, hoses, buckets, racks, sheds, benches, planters, laundry, bicycles' shelters | `streets_fill.py`, `streets_small.py`, `streets_fill_textures.py`, `streets_ao.py` | 7 |
| cycles | Player's bike, parked bikes, rental scooter, moped, port signs | `bike/`, `share/`, `Prop_Bicycle*`, `Prop_Scooter`, `Veh_Bicycle`, `Veh_Scooter` | 8 |
| people | Figures in vehicles, the player's hands, arms, legs | `people/` | 9 |
| bus | Community bus and taxi, outside and inside | `transit/bus_*.py`, `transit/taxi_*.py` | 10 |
| train | Trains from outside, track, crossing, overhead line | `trains/`, railway part of `streets_world.py` | 11 |
| rail | Station furniture and signs, train interior | `station/`, `Assets/Game/Editor/Rail/` (furniture), `CarriageBuilder*` | 12 |
| front | Cafe guest room: tables, chairs, booths, lamps, things on tables, walls' decoration | `cafe_kits.py`, `cafe_shapes.py`, `cafe_dress.py`, `textures/cafe.py` | 13 |
| bar | Cafe bar, machines, kitchen, staff room, yard | `cafe_work.py`, bar part of `cafe_dress.py` / `cafe_geo.py` | 14 |
| items | Pocket items, papers, the phone in the hand | `cafe_items.py`, `item_paper.py`, phone model | 15 |
| shrine | Shrine, torii, lanterns, stones, the mound's retaining wall and stairs | `nature_shrine.py`, `nature_shrine_textures.py`, wall part of `nature_mound.py` | 16 |

Shared by all families: `assetlib.py` (modelling, baking, wear), shader `Iwatsuki/Asset`, the picture studio `Tools/world/studio/`.

## Loop

`bars/<id>.md` (research, written before anything is built) -> builder in its own work tree -> studio pictures -> technical review -> 3 fresh disprovers -> verifier -> blind vote -> next round.
Results of every round: `rounds/<id>/`. State of every family and all open confirmed faults: `LEDGER.md`.
A family is done after two rounds in a row without a confirmed visible fault, a won blind vote, pictures from the engine in day, evening and night, and a passed technical review.
Words for a passed family: "we could not disprove it". After three rounds without visible gain: write down what limits it.

## Budgets

| What | main (2026-12-24) | Limit for all | Of it thread C |
|---|---|---|---|
| Town textures (counted by `IwMaterialBuilder`) | 281.7 MB | 480 MB | the shares in LEAD_DECISIONS.md |
| Draw calls, 64 evening views | mean 4,472 | not above main | not above main |
| Triangles, 64 evening views | mean 1.85 M | +25 % on average, paid with fewer draw calls | +12 % |
