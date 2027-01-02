# Silverwood 13×13 Sky Grid (Frost Forest → Magical Forest)

Sky-platform dirt layouts for converting the Frost Forest base biome to Magical Forest using Thaumcraft Silverwood Pure Nodes (`±7` max range, spaced 13 blocks apart for ~1.9h average corner fill).

## Schematics

| Schematic | Schematica Origin `(X, Y, Z)` | Box Size `(W × H × L)` | Pads (5×5 Dirt) | Dirt Blocks |
| :--- | :--- | :--- | :---: | :---: |
| `silverwood_13x13_core.schematic` | **`(-24, 180, 8)`** | `122 × 1 × 109` | 55 | 1,375 (21.5 stacks) |
| `silverwood_13x13_full.schematic` | **`(-24, 180, -31)`** | `148 × 1 × 148` | 91 | 2,275 (35.5 stacks) |

Both entries are registered in `../Coordinates.json` for Schematica auto-positioning.

## Usage
1. Plant each Silverwood sapling in the exact center of each 5×5 Dirt pad (3rd block in from each edge).
2. Grow with a **Hoe of Growth** (instant) and harvest leaves with a **Manasteel / Thaumium / Void Grafter** (10% extra sapling drop per leaf).
3. Check for a **Pure Node** (~30% chance) before chopping:
   - **No Pure Node:** Lumber Axe the trunk in one chop and replant.
   - **Has Pure Node:** Hold Shift (or use a normal axe) to clear surrounding logs/leaves while leaving the single Pure Node log block floating until the `13×13` column below finishes converting to Magical Forest.

![Silverwood 13x13 Dirt Pad Grid Map](silverwood_13x13_map.png)
