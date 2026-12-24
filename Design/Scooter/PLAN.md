# Rental scooters in Iwatsuki: plan and layout

Dec 18, 2026 · Claude Doc (the full plan, with sources, the port map and the milestone drawing): https://claude.ai/artifact/Pk7BnkVhd4H1FWzMS4zKwx

This file is the repo copy of the plan's decisions and numbers; the doc carries the research and the citations. Build instructions: `BUILD_PROMPT.md`.

## Summary

Build one rental vehicle first: a seated e-scooter (特定小型原付, 20 km/h road, 6 km/h pavement mode) taken from share ports through a phone app, as a ride profile on the city-bike thread's riding state. It is the only rental two-wheeler that really ran in Saitama City in both possible Augusts (HELLO CYCLING's seated 電動サイクル since Feb 2024; LUUP only from 10 Sept 2026, near Urawa). A standing kickscooter is a cheap second profile. The 50cc / 110cc Lite moped stays a traffic vehicle unless the story wants the player to own one. Every brand stays generic (WORLD.md).

## Real world, August 2025 vs 2026

| Item | Aug 2025 | Aug 2026 |
|---|---|---|
| E-scooters (特定小型原付) | legal since 1 Jul 2023 | same |
| LUUP in Saitama City | none (one 2022 trial elsewhere) | none until 10 Sept 2026 (13 ports, Urawa area) |
| HELLO CYCLING seated e-scooter | in Saitama City since Feb 2024; no Iwatsuki station confirmed | not re-checked |
| Share-bike ports in 岩槻区 | HELLO CYCLING in 本町 (a coin park, the NTT building), shrines, konbini | same |
| New 50cc mopeds | made until 31 Oct 2025 | 110cc Lite (4.0 kW) on sale since Dec 2025 |

## Rules (both years)

E-scooter: no licence, 16+, at most 190 x 60 cm and 0.6 kW, plate and 自賠責, 20 km/h (setting fixed while riding), pavement only where signed and at 6 km/h with the green speed lamp blinking, two-stage right turns everywhere, helmet an effort duty, phone in hand ¥12,000. Moped: 30 km/h, licence, helmet, two-stage turns only at 3+ lane signals. Headlights are always on in the real world; the game lights them without a `Light` (no-flashlight rule).

## Vehicles

| Vehicle | Speed | Suggestion |
|---|---|---|
| A. Seated rental e-scooter | 5.56 m/s road, 1.67 m/s pavement | first (S1) |
| B. Standing kickscooter | same | second (S2) |
| C. Rental e-assist bike at the same ports | ~4.7 m/s | with B, if bikes exist |
| D. Owned 50cc / 110cc moped | 8.33 m/s | only for a story reason (S3) |

## Rental flow

Find a port in the phone app -> first ride only: age check and rules quiz -> reserve (optional, 30 min) -> unlock at the scooter -> ride (phone pocketed while moving) -> temporary stop anywhere legal (meter runs) -> return in a free slot of any port: lock, return photo, receipt (¥200 per 15 min, receipt only). Failure states are real app states: no free vehicle, port full, battery low, unlock failed.

## Ports (layout lots)

| Port | Lot | Centre (x, z) | Start stock |
|---|---|---|---|
| A: coin park by the origin | `lot_origin_coinpark` | (24.5, 9.3) | 3 |
| B: Route 122 coin park | `lot_r122s_13` | (179.1, -46.3) | 2 |
| C: Prefectural Road 2 coin park (was the civic car park `lot_civic_carpark`, which is behind the world boundary: DECISIONS FR-30) | `lot_p2nw_05` | (286.1, 19.0) | 1 |
| Station (list only) | off the core | (-236, -114) | none, full |

No-ride zones added for scooters: plaza P8 and the hall forecourt (the bike's zones stay: shrine stairs, mound, café).

## Handling (seated e-scooter)

Top 5.56 m/s, pavement 1.67 m/s, throttle 1.2-1.5 m/s², brake 3 m/s², wheelbase ~0.95 m, steer 35° -> 10° at top speed, eye ~1.45 m, body 1.29 x 0.60 m. Head bob off (footsteps come from the bob). Road buzz and jolts on joints; small roll, +2-3° FOV at speed.

## Look and sound

Emissive lens + the traffic/bike road-glow patch, no light; green speed lamp solid / blinking; display with mode letter and 4 battery bars; ports with painted bay, slot rail, lock LEDs, generic sign. Own-synthesis sounds: motor whine, solid-tyre roll, wind, jolts, brake, unlock chime, lock / mode / low-battery beeps, horn.

## Hooks (systems only, all off)

Empty port, full port, unlock fails, battery runs out, temporary stop, return photo, no-ride zones, on-foot-only beats, events `RideStarted` / `RideEnded` / `PortEntered`.

## Open choices for Melvin

In-game year; which scooters; how real the operator is; headlight; phone while riding; rules quiz; money; pavement riding; laws; player's age and licence (story); operator name, colour and plate text. The answers in force for the build are in `BUILD_PROMPT.md` section 2.
