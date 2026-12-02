# LOOK_LOG

One entry per capture + check run. Append a row after every change to the look or lighting. Never edit old rows.

How a row is made: capture the scene with the capture script, run `python3 Tools/look_check.py <png>` (checks per report §10.12), write the result here.

Columns:

- **Date/time (UTC)**
- **Commit**: git short hash the capture was made from
- **Scene**, **Time of day** (evening / night / menu), **Camera state** (preset), **Resolution**
- **Grain-240 peak**: yes/no (row-difference spectrum peaks at 240 cycles per screen height)
- **Bleed right-only**: yes/no (colour trails right only; horizontal structures sharp)
- **UI**: crisp (overlay) / smeared (menu) / n.a.
- **Mean luma (target)**: measured / target, of 255
- **Scanline/vignette**: none / found
- **Result**: PASS / FAIL
- **Notes**

| Date/time (UTC) | Commit | Scene | Time of day | Camera state | Resolution | Grain-240 peak | Bleed right-only | UI crisp/smeared | Mean luma (target) | Scanline/vignette | PASS/FAIL | Notes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
