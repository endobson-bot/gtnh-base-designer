# West Bee Train-Shed Industrial Apiary Hall (Option 2 — Stepped-Down Meadow Hall)

Complete design bundle for the modular **Steampunk Brass & Brick Glass-Vaulted Train-Shed Industrial Apiary Hall** extending **west (`-X`)** from the existing GTNH bee terrace (`X = 20..34, Y = 87, Z = 114..122`).

## 1. World Placement & Site Geometry
* **Target Modpack / Shaders:** GTNH 2.9.2 (HV→EV), Angelica + Complementary Shaders (Unbound `r5.10.1`)
* **Schematica Paste Origin (`west_bee_trainshed.schematic`):** **`(-45, 62, 114)`** (foundations grounded down to world `Y = 62`; places local `(0, 0, 0)` at `(-44, 70, 115)`)
  * Main Apiary Floor: **`Y = 74`** (with `Y = 73` continuous subfloor conduit/cable chase)
  * Mezzanine Catwalks & East Overlook Balcony: **`Y = 81`** (with twin staircases, continuous railings, and full North & South mezzanine circulation)
  * East Stepped Viaduct + North L-Turn Bridge: climbs `X = +4 → +20`, `Y = 81 → Y = 87` and turns north (`Z = 126 → 120`) to meet the existing bee terrace flush at `X = 19..20, Y = 87, Z = 120..122`
  * Managlass Barrel-Vault Apex: **`Y = 96`** (sits cleanly below the main base roof at `Y = 129`)
  * Sky clearance: clears the main base south wall at `Z = 113` (`Z = 114+` is 100% open sky)
* **Next West Expansion Bay Origin (`west_bee_trainshed_16b_bay.schematic`):** **`(-60, 62, 114)`**, then `-76`, `-92`, …

## 2. Sky-Visibility & Functional Engineering
* **Verified 100% Sky-Safe:** `228 / 228` hive pad columns checked — **`0` blocked**.
* **Botania Managlass Barrel Vault (`Z = 122..136`):** Continuous `lightOpacity == 0` luminous `Botania:manaGlass` + honey-amber stained glass over the entire 15-block center nave; all solid brass/copper arched trusses sit strictly on `x % 8 == 0` (aligned over cross-walkways and bay dividers).
* **Capacity (Initial 3 Chunk-Aligned Bays):**
  * Bay 1 (West): 8 full `3×3` Forestry **Alveary** pads
  * Bays 2 & 3 (Center & East): paired **Industrial Apiary** rows with center copper conduit channels + raised central flower-garden spine
  * North & South Side Aisles + Mezzanines: Gendustry lab benches, comb centrifuges, AE2 interfaces, and glowing `3×3` octagonal **Honey Vats** (`tc_amber_block` + `color_glowstone_orange` + `yellow_stained_glass`).
* **Lighting & Structural Lint:** `0` dark interior tiles, `0` floating hanging lanterns, `0` lint warnings.

## 3. Rendered Previews
* **Live GTNH 2.9.2 + Complementary Unbound — Southwest In-World Exterior:** [`docs/west_bee_trainshed_gtnh_inworld_sw.png`](../../docs/west_bee_trainshed_gtnh_inworld_sw.png)
* **Live GTNH 2.9.2 + Complementary Unbound — East Overlook Interior:** [`docs/west_bee_trainshed_gtnh_interior.png`](../../docs/west_bee_trainshed_gtnh_interior.png)
* **Three.js In-World Composite Multi-Angle Overview:** [`docs/west_bee_trainshed_three_inworld_overview.png`](../../docs/west_bee_trainshed_three_inworld_overview.png)

## 4. Schematics & Source
| File | Purpose |
| :--- | :--- |
| [`schematics/west_bee_trainshed.schematic`](schematics/west_bee_trainshed.schematic) | Full 3-bay Managlass Train-Shed Hall + Grounded Foundations + East Stepped Viaduct & North L-Turn Bridge |
| [`schematics/west_bee_trainshed_16b_bay.schematic`](schematics/west_bee_trainshed_16b_bay.schematic) | Standalone repeatable 16-block West Expansion Bay |

* Parametric blueprint: [`examples/west_bee_trainshed.py`](../../examples/west_bee_trainshed.py)
* In-world terrain composite: [`examples/west_bee_trainshed_inworld.py`](../../examples/west_bee_trainshed_inworld.py)
* Full Bill of Materials: [`bom.json`](bom.json)
