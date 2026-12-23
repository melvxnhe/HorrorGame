# P5: vehicles and people (graphics loop, round 2)

Branch `fr/p5`. Pictures: `/home/user/fr_work/graphics/r2/P5/` (`before/`, `after/`). DECISIONS numbers FR-330 to FR-334.

## Changes

| Change | State | What and why |
|---|---|---|
| People (FR-330) | built | Seven figures in thirteen poses instead of capsule dolls: driver of every car, van and truck, taxi driver, bus driver, three bus passengers, cyclist, scooter rider, ride driver, the player's own arms and legs on the city bike and the rental scooter. Bodies, faces, hair and clothes from the CC0 data of MakeHuman; `Tools/world/people/people_prepare.py` shapes, dresses and poses them (hands closed round the wheel or the grip, feet on the pedals), lets the cloth fall into folds (`drape.py`, own solver), bakes the shadow of the body on itself and packs one atlas per figure. No figure is like a real person; no logo is left on the clothes. The rider's top still changes colour (tint mask, per vehicle). |
| Light in the bus (FR-331) | built | The ceiling lamps now light seats, floor, poles and passengers: baked per corner by `cabin_light.py` into vertex blue, shaders `Iwatsuki/Cabin` and `Iwatsuki/Person`. No Light component. The driver's part stays dark, as in a real bus at night. |
| Number plates (FR-332) | built | 14 invented plates (6 kei, 6 white, 2 green for taxi and bus) instead of one blank one: area name of the town itself, which no vehicle office uses, and kana that are never issued. |
| Lamps (FR-333) | built | A lit lamp shows its core, its bowl, the light line and the LED blocks of the brake lamp instead of a white or red slab. One map for all lamps, no extra draw. The rear plate is lit by its small lamp. |
| Car details (FR-334) | built | Rain visors over the door windows, roof mouldings, rear wiper, inner mirror with drive recorder and inspection sticker, a silver sun shade behind the windscreen of two kinds of parked cars; hubcaps with ten spokes and brake dust (they were the brightest part of a car in the dark). No new material. |
