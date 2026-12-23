# P9 Screen: result of graphics round 2 (branch fr/p9)

State of each step; the newest state wins. Decisions: DECISIONS FR-370..FR-379.

## Built
- **Papers** (`Tools/world/cafe/item_paper.py`, hook in `cafe_items.py`): staff notice, order slip, receipt, taxi receipt drawn at 2048 with fibres, folds, crumples, worn thermal print. Models unchanged.

## What the integrator must run
- `Game.EditorTools.GameAssembler.AssembleAllBatch` (menus, phone, HUD, pickers and the title pose are generated into the scenes). No light bake.
