# c7iwa: Iwatsuki station and the ground of both plazas (critics' round 7)

Branch `fr/c7iwa`. Nothing here was run in Unity: C# compiles (`wcompile.sh`), geometry and light are proven by numbers outside the engine.

| Finding | Cause | Change | Proof | Cost |
|---|---|---|---|---|
| C7D-1 dark band on the platforms | track signs at x -30, 7 cm under the canopy lamp at x -30 | signs at -32.5 (`StationBuilder.Track.cs`) (FR-670) | direct light on the floor at x -30, relative: evening 14 -> 132, night 0 -> 231 | none |
| C7D-5 platform 1 without a lamp for 10 m | lamps beside departure boards were left out | they stand 2.1 m along (x -17.9 and 42.1) (FR-670) | x -23: 0 -> 14, x -20: 23 -> 85, x -18: 69 -> 154 | 2 baked lights |
| C7E-2 hard edge across Higashi's plaza | `MakeLight` never set the range of a rectangle: 10 m | 20 m hall panels, 30 m lit pictures (FR-671) | see the critic's 10.6 m edge | some bake time (rectangles reach more texels) |
| C7D-2 ground of a test scene | paving at double size, asphalt picture without wear | town shader, town pictures, one wear map per plaza (FR-672) | mean asphalt 0.31 -> 0.34, paving 0.50 -> 0.49, spread x 3.8 and x 2.1 | 2 maps (1024 x 768, 1024 x 1024), 4 materials more per station |
| C7D-7 tangle on the ticket machines | two sizes, no line gap | one sentence, full size (FR-675) | read | none |
