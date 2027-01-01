# West Bee Train-Shed Industrial Apiary Hall (Option 2 — Stepped-Down Meadow Hall)

Complete design bundle for the modular **Steampunk Brass & Brick Glass-Vaulted Train-Shed Industrial Apiary Hall** extending **west (`-X`)** from the existing GTNH bee terrace (`X = 20..34, Y = 87, Z = 114..122`).

## 1. World Placement & Site Geometry
* **Target Modpack / Shaders:** GTNH 2.9.2 (HV→EV), Angelica + Complementary Shaders (Unbound `r5.10.1`)
* **Schematica Paste Origin (`west_bee_trainshed.schematic`):** **`(-45, 70, 114)`** (places local `(0, 0, 0)` at `(-44, 70, 115)`)
  * Main Apiary Floor: **`Y = 74`** (with `Y = 73` 1-block subfloor conduit/cable chase)
  * Mezzanine Catwalks & East Overlook Balcony: **`Y = 81`**
  * East Stepped Viaduct Entry Gallery: climbs `X = +4 → +20`, `Y = 81 → Y = 87` directly to the existing bee terrace
  * Glass Barrel-Vault Apex: **`Y = 96`** (sits cleanly below the main base roof at `Y = 129`)
  * Sky clearance: clears the main base south wall at `Z = 113` (`Z = 114+` is 100% open sky)
* **Next West Expansion Bay Origin (`west_bee_trainshed_16b_bay.schematic`):** **`(-60, 70, 115)`**, then `-76`, `-92`, …

## 2. Sky-Visibility & Functional Engineering
* **Verified 100% Sky-Safe:** `228 / 228` hive pad columns checked — **`0` blocked**.
* **Glass Barrel Vault (`Z = 122..136`):** Continuous `lightOpacity == 0` clear + honey-amber stained glass over the entire 15-block center nave; all solid brass/copper arched trusses sit strictly on `x % 8 == 0` (aligned over cross-walkways and bay dividers).
* **Capacity (Initial 3 Chunk-Aligned Bays):**
  * Bay 1 (East): 8 full `3×3` Forestry **Alveary** pads
  * Bays 2 & 3 (Center & West): paired **Industrial Apiary** rows with center copper conduit channels + raised central flower-garden spine
  * North & South Side Aisles + Mezzanines: Gendustry lab benches, comb centrifuges, AE2 interfaces, and glowing `3×3` octagonal **Honey Vats** (`tc_amber_block` + `color_glowstone_orange` + `yellow_stained_glass`).
* **Lighting Lint:** `0` dark interior tiles.

## 3. Rendered Previews
* **Live GTNH 2.9.2 + Complementary Unbound — Southwest In-World Exterior:** [`docs/west_bee_trainshed_gtnh_inworld_sw.png`](../../docs/west_bee_trainshed_gtnh_inworld_sw.png)
* **Live GTNH 2.9.2 + Complementary Unbound — East Overlook Interior:** [`docs/west_bee_trainshed_gtnh_interior.png`](../../docs/west_bee_trainshed_gtnh_interior.png)
* **Three.js In-World Composite Multi-Angle Overview:** [`docs/west_bee_trainshed_three_inworld_overview.png`](../../docs/west_bee_trainshed_three_inworld_overview.png)

## 4. Schematics & Source
| File | Blocks | Purpose |
| :--- | ---: | :--- |
| [`schematics/west_bee_trainshed.schematic`](schematics/west_bee_trainshed.schematic) | 13,495 | Full 3-bay Train-Shed Hall + East Stepped Viaduct Entry + West Knock-Out Gable |
| [`schematics/west_bee_trainshed_16b_bay.schematic`](schematics/west_bee_trainshed_16b_bay.schematic) | 3,939 | Standalone repeatable 16-block West Expansion Bay |

* Parametric blueprint: [`examples/west_bee_trainshed.py`](../../examples/west_bee_trainshed.py)
* In-world terrain composite: [`examples/west_bee_trainshed_inworld.py`](../../examples/west_bee_trainshed_inworld.py)
* Full Bill of Materials: [`bom.json`](bom.json)
