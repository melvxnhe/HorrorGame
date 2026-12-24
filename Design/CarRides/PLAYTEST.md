# Car rides playtest (H35)

The development build: `Iwatsuki_Windows_Review_Dev_part1.zip`, `_part2.zip` ... in the project's `builds` folder. Unzip all parts into one folder.

Take the development build: only it has the dev console (key left of 1, or F1).

Every ride in the game data is a placeholder and switched off (no story yet), so rides are started from the console.

## 1. A lift from where you stand

1. Walk to any street with traffic (the café street or R122 works well).
2. Console: `ride here`. A kei car comes from out of sight and stops at the kerb next to you with its hazards on. `ride info` shows where it is.
3. Walk to the passenger door (front left) and Use it: fade, door sounds, you are seated.
4. Use the belt ("Buckle up"). The car leaves 1 s after the click.
5. Ride: look around (the view stops at the seat's limits), Tab for the phone, Use the window switch, the radio knob, the glove box and the sun visor.
6. At the drop-off the car pulls to the kerb. Use the door ("Get out"): fade, you stand next to the car, it drives off as ordinary traffic.

Check: Does the seated view feel right (wider or narrower, the small tilt with the car)? Are the fades too slow or too fast? Does the car drive believably (lights, queues, pulling to the kerb)?

## 2. The placeholder rides

- `ride list` shows the two placeholder rides. `ride lift_placeholder_coinpark_cafe` sends one to its pick-up at the coin parking. `ride lift_placeholder_cafe_museum` has a 4 s stop on the way where you may get out.
- Finish a ride once, start it again, and hold Use for 1.5 s while riding (one press when Options > Controls has long actions on "single press"): it skips to the drop-off in a fade (only on rides you finished before).

## 3. Things to try to break it

- Stand on the road where the car should stop: it stops behind you and still counts as arrived.
- Walk away and never get in: the car drives off on its own after 3 minutes.
- `ride end` while seated puts you down beside the car.
- Open the phone, the pause menu and the dev console while riding. Load a save while riding.
- Night (console `clock 19:30`, then walk into the station and back to the town): the dash glows, and the car has no headlight beam (no lights, by the project's rules).

## 4. Listening (H36)

Engine idle and pull-away, road noise inside, window open (louder road), doors, belt, indicator tick, radio click and bed, navi chime, glove box, visor. Say which are too loud, too quiet or wrong.

## Known limits

- With today's lane closures no lane crosses the railway, so a ride never meets the Tobu level crossing yet (the full stop at crossings is built and tested).
- No player driving: "rides only" is the recommendation in force until the open choices are picked (H37).
