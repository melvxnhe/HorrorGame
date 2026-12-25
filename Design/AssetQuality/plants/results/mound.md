# Plants: mound wood (family M)

Work folder `/home/user/pw/work/mound/`, pictures `/home/user/pw/show/mound/`.

| File | What |
|---|---|
| `Tools/world/plants/tex_mound.py` | set `Plant_Mound` (1024 x 1024, 2.7 MB as BC7 with mips, both pictures): culms of five ages, bamboo plumes, ferns, sasa, aoki, yatsude, palm fan, litter, sticks, sheath |
| `Tools/world/plants/pl_mound.py` | materials `IW_Plant_Mound` and `IW_Plant_MoundTree`, makers of one culm (`Culm`, `culm_wood`, `culm_leaves`), small plants, young trees (`Sapling`), light in the wood (`Fog`), kit pieces |
| `Tools/world/plants/pl_mound_wood.py` | puts `Nature_MoundTrees` together in cells of 7 m (`chunks(lay)`): trees, edge trees, bamboo, saplings, undergrowth, wall edge, ivy, steps, floor, then the cuts, then the light |

## What stands (2026-12-25, end of round 1)

| Piece | Triangles by level | State |
|---|---|---|
| `Nature_MoundTrees` | 489,284 near / 164,019 mid / 49,558 away, 42 cells, 9 / 24 m, FBX 38.3 MB | built from the committed code and pictures |
| `Tree_Bamboo` | 13,492 / 1,672 / 544 / 218 | built from the committed code |
| `Tree_Bamboo_B` | 11,330 / 1,266 / 424 / 174 | same |
| `Tree_Bamboo_C` | 14,284 / 1,718 / 568 / 236 | same |
| Pictures `Plant_Mound` | 2.7 MB of 3 | a new run of `tex_mound.py` gives byte for byte the same files |

The 9.3 MB in the census are 2.7 MB of this family and 6.7 MB of `Plant_TreeLeaf`, the set of the trees family. The wood uses it for its crowns (that was the order) and the census charges a picture to the first family that names it, which is `mound` by the alphabet. In the game it is loaded once.

## Last part of round 1 (ROUND1C)

| Order | What was done |
|---|---|
| Leaves glow at the street lamp (`li_lamp`) | `lamp_room()`: no leaf within 1.7 m of a lamp head, up to 3.2 m in the direction in which the lamp throws its light, no wood within 1.2 m. Votive lanterns: 0.42 m. The glow is gone |
| Bough before the house (`gr_shrine_steps`) | It was part of a crown that the view cut had divided. `lamp_room()` keeps the house walls (0.45 m) and the foot of the steps free; `orphans()` then takes away everything that is not joined to the ground (101 / 44 / 13 faces) |
| Right side of the steps thin and dark (`gr_shrine_gate`) | 10 large plants from the ground to the height of the rail, 12 ferns behind the cheek wall, leaves more open to the light on that side. It is full now; it stays a little darker than the left because the upper lantern stands on the left |
| Mesh behind the code | it was not: a complete new build gave the same triangle numbers. Now built again with everything on this page |

Found by myself and repaired: brown shards and ferns stuck out of the face of the retaining wall (the terrain mesh dips behind the coping, things were laid into the dip; `Ground` now closes it). Stems of the yatsude shone orange beside the lanterns (now green). Pale stones lay on the slope like balls (deeper now, none at the west foot). Bamboo straw and twigs lay like orange lace in the light of the lanterns (now broad leaves and dark twigs there).
Five trees of the layout stand on the line of the retaining wall or close to it, half the trunk hung over the pavement: they are drawn 0.2 to 0.9 m further in, behind the coping, with roots over the edge. Their colliders and the layout are unchanged; nobody can walk up there.
A row of aoki, yatsude and ferns stands behind the fence right of the lower lantern.

## What is still weaker than the best
- Behind the fence right of the lower lantern the wood is black in the evening. Main showed golden boughs there, because its whole wood took the light of one probe. The new row of shrubs is there but gets little light 4 m from the lantern. Judge it after the next bake.
- Dwarf bamboo further than 2.5 m from a way is made of pictures; from 2 to 3 m at the west foot one can see that by day.
- From the platform and the memorial small holes with sky and houses stay between the trunks by day.
- The chunk is the largest share of the plants' triangles in a view (27 % in the lead's census before this part); its meshes take 30 MB. Near level 489,000 of 500,000. The largest cell has about 65,000 corners: a little more and it needs 32-bit indices.
- All pictures are from the bench. Nothing of this has run in Unity; light comes from the probes of the old bake.

Pictures of the end state beside main: `/home/user/pw/show/mound/` (`day.png`, `evening.png`, `night.png`).

## Commands

```
PY=/home/user/bpyvenv/bin/python
/home/user/pw/heavy.sh $PY Tools/world/plants/tex_mound.py [cells]      # pictures, about 15 s
/home/user/pw/heavy.sh $PY Tools/world/plants/pl_mound_wood.py          # the chunk and kit/mound.json, 4 to 6 minutes; MOUND_CACHE=<folder> keeps every step
/home/user/pw/heavy.sh $PY /home/user/pw/work/mound/pieces.py [names]   # kit pieces without build.py's merge (the shared nature_baked_ids.json stays as it is)
/home/user/pw/work/mound/views.sh OUTDIR day,evening,night [views]      # the mound in the town through the bench
$PY /home/user/pw/work/mound/pick.py x,y,z,yaw,pitch px,py              # which mesh covers a pixel of a view
```
