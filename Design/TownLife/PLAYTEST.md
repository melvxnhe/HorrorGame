# Living Iwatsuki: playtest guide for Melvin

There are two builds in the project's `builds` folder:

- **`Iwatsuki_Windows_TownLife.zip`** is the release build. Use it for the performance walk (section 7).
- **`Iwatsuki_Windows_TownLife_Dev_part1.zip`** and **`_part2.zip`** together are the development build, which has the dev console. Use it for sections 1 to 6. Extract both parts into the same folder. The project folder refuses files over 500 MB, so the build is split.

To set up:

1. Extract both Dev parts into one folder.
2. Start `Iwatsuki.exe`.
3. Choose New Game. The game starts at 17:58 on Fri 15 Aug.

The dev console opens with the key left of 1 (^ on a German keyboard) or with F1. Commands used below:

- `clock HH:MM`
- `trains`
- `beats` and `beat <id>`
- `spawn`: lists the spawn points; `spawn <id>` takes you there.

Tell me what felt off. One line per item is enough (HUMAN_TODO H31).

## 1. Phone in hand on Route 122 (17:58)

1. Walk down Route 122 towards the P1 signal.
2. Tap **Tab**: the phone comes up in your hand, low right, and you keep walking at 1.5 m/s.
3. Read the messages and scroll スキマ while you walk.
4. **Sprint** (Shift): the phone goes down. Tap Tab again.
5. **Hold the right mouse button** for Focus (full phone). Let go to get back to walking with the phone in hand.
6. On a gamepad: hold LT for Focus. With LT held, the map zooms with RT or d-pad right and d-pad left.

Questions:

- Does reading while walking feel natural?
- Can you still see the road?
- Do you want a small "in hand" marker?
- Should the phone sit in the left hand instead?

## 2. The level crossing (two trains)

1. Type `trains` to see the next bells.
2. Type `spawn crossing` to stand by the crossing at P6.
3. Wait for two trains, one each way if you can. To skip the wait, `train east` or `train west 5` (5 cars) sends one.

What should happen:

- The bell starts about 35 s before the train.
- The arms come down 6-15 s after the bell.
- The arrows show the direction.
- The train passes at about 70-80 km/h, with the clatter over the crossing.
- The arms rise 6 s after it has cleared, unless a second train is due.
- The road behind the arms stays closed by the works barriers.

Questions:

- Are the timing and the sound believable?
- Is the bell too loud or too quiet?

## 3. Stand in the road, then on the tracks

1. Stand in the middle of Route 122 while cars come. Cars brake, wait and tap the horn after about 6 s. They never hit you.
2. Stand on the track beyond the crossing when a train is due. The train makes an emergency stop short of you with one long horn blast, then a few short taps while it waits.
3. Step off. About 12 s later the train creeps past and then speeds up.

Questions:

- Does it feel fair?
- Is anything too much or too little?

## 4. Night

1. Type `clock 19:30`. The town takes its night light at the next load, not at once.
2. Cause a load: walk into the station and back to the town, or pause, choose Return to title (the game saves) and then Continue.
3. Walk the same route.

Check:

- Headlights come on one by one from about 18:20.
- Trains are lit inside.
- TVs flicker behind the curtains at the houses with TV beats.

Questions:

- Is anything too bright or too dark?

## 5. Town traffic setting

1. Open Settings, Display, Town traffic.
2. Try **Low**, then **High**, and walk Route 122 for a minute each.

Questions:

- Which density feels like a real Obon evening?
- Does High cost frame rate on your PC?

## 6. Sound balance and place beats

1. Walk past the houses between 18:30 and 21:00.
2. Type `beats` to see them, or `beat <id>` to play one now.

Questions:

- Are the neighbours, TV, kitchen, dog, wind chime and shutter at the right level?
- Do they ever pile up or repeat?
- Do the scooter and bike riders look right next to the world?

## 7. Performance (H26)

1. Use the release zip `Iwatsuki_Windows_TownLife.zip`. `perf_walk.bat` is already in it, next to `Iwatsuki.exe`.
2. Double-click `perf_walk.bat`. It walks both routes in the evening scene, then in the night scene, about 6 minutes each. Don't touch the mouse or keyboard while it runs.
3. Send me the `perf_results` folder it writes next to the exe.
