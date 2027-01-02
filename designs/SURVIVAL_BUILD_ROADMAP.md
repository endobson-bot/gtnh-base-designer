# GTNH Survival Build Roadmap: Shape-First, Accents-Later

A survival construction plan for **Part I: South A Thaumcraft Wizard's Tower** (`60,646` total blocks) followed by **Part II: West Bee Train-Shed Industrial Apiary Hall** (`13,495` blocks, sketched for later refinement).

**Core Principle:** Build the **general shape & silhouette early** using tight, stage-sliced `.schematic` files (`designs/south_a_thaumcraft_citadel/schematics/stages/`). Each schematic has a minimal bounding box (so untouched shoreline stays clean!) and an exact, non-overlapping block list you can check off one by one.

---

## Stage-Sliced Schematics Quick Reference (Part I)

All 15 files in [`south_a_thaumcraft_citadel/schematics/stages/`](south_a_thaumcraft_citadel/schematics/stages/) form a verified **100% disjoint partition** (`59,945` Stage 1 architectural blocks + `528` Stage 2A microblocks + `155` Stage 2B real functional Thaumcraft/AE2/OpenBlocks blocks) — see [`stages_manifest.json`](south_a_thaumcraft_citadel/schematics/stages/stages_manifest.json) for full per-stage BOMs.

| Done | Stage Schematic | Schematica Origin `(X, Y, Z)` | Box Size `(W × H × L)` | Blocks |
| :---: | :--- | :--- | :--- | ---: |
| [ ] | [`stage1_bridge_frame.schematic`](south_a_thaumcraft_citadel/schematics/stages/stage1_bridge_frame.schematic) | **`(116, 55, 72)`** | `9 × 33 × 56` | 2,162 |
| [ ] | [`stage2a_spire_underwater.schematic`](south_a_thaumcraft_citadel/schematics/stages/stage2a_spire_underwater.schematic) | **`(68, 55, 103)`** | `104 × 8 × 101` | 17,929 |
| [ ] | [`stage2b_spire_undercroft.schematic`](south_a_thaumcraft_citadel/schematics/stages/stage2b_spire_undercroft.schematic) | **`(69, 63, 110)`** | `102 × 21 × 92` | 8,480 |
| [ ] | [`stage2c_spire_crown.schematic`](south_a_thaumcraft_citadel/schematics/stages/stage2c_spire_crown.schematic) | **`(89, 84, 118)`** | `68 × 4 × 70` | 6,345 |
| [ ] | [`stage3a_tower_plinth_f1.schematic`](south_a_thaumcraft_citadel/schematics/stages/stage3a_tower_plinth_f1.schematic) | **`(96, 88, 128)`** | `49 × 18 × 49` | 5,716 |
| [ ] | [`stage3b_tower_f2_f3.schematic`](south_a_thaumcraft_citadel/schematics/stages/stage3b_tower_f2_f3.schematic) | **`(106, 106, 138)`** | `29 × 31 × 29` | 1,618 |
| [ ] | [`stage4_spire_strata_fill.schematic`](south_a_thaumcraft_citadel/schematics/stages/stage4_spire_strata_fill.schematic) | **`(69, 63, 110)`** | `102 × 25 × 92` | 9,534 |
| [ ] | [`stage5a_bridge_stone_fill.schematic`](south_a_thaumcraft_citadel/schematics/stages/stage5a_bridge_stone_fill.schematic) | **`(116, 64, 72)`** | `9 × 24 × 56` | 717 |
| [ ] | [`stage5b_tower_stone_fill.schematic`](south_a_thaumcraft_citadel/schematics/stages/stage5b_tower_stone_fill.schematic) | **`(95, 64, 129)`** | `49 × 82 × 47` | 4,389 |
| [ ] | [`stage7a_bridge_accents.schematic`](south_a_thaumcraft_citadel/schematics/stages/stage7a_bridge_accents.schematic) | **`(116, 65, 76)`** | `9 × 25 × 52` | 169 |
| [ ] | [`stage7b_spire_tower_trim.schematic`](south_a_thaumcraft_citadel/schematics/stages/stage7b_spire_tower_trim.schematic) | **`(69, 65, 111)`** | `102 × 78 × 91` | 2,078 |
| [ ] | [`stage8_arcane_lights_and_glass.schematic`](south_a_thaumcraft_citadel/schematics/stages/stage8_arcane_lights_and_glass.schematic) | **`(96, 65, 128)`** | `49 × 84 × 52` | 706 |
| [ ] | [`stage9_microblocks.schematic`](south_a_thaumcraft_citadel/schematics/stages/stage9_microblocks.schematic) | **`(102, 92, 134)`** | `37 × 45 × 37` | 528 parts |
| [ ] | [`stage10_thaumcraft_functional.schematic`](south_a_thaumcraft_citadel/schematics/stages/stage10_thaumcraft_functional.schematic) | **`(108, 65, 145)`** | `25 × 63 × 21` | 155 blocks |
| [ ] | [`stage11_post_end_crying_obsidian.schematic`](south_a_thaumcraft_citadel/schematics/stages/stage11_post_end_crying_obsidian.schematic) | **`(96, 65, 86)`** | `39 × 60 × 94` | 102 blocks |

> **Tip:** In **Mod Options → Schematica → Config → Render**, setting **`Highlight Air = false`** also hides the purple overlay on untouched lake ice inside the spire's bounding box while keeping blue/red block highlights active. Stage 10 can be placed anytime after Stage 5B (or saved for last after microblocks).

---

## High-Level Flow

```mermaid
flowchart TD
  subgraph ActA["Act A: General Shape & Silhouette (Holes OK!)"]
    S1["Stage 1: Bridge Frame (2,162)"] --> S2["Stage 2A/2B/2C: Spire Primary Rock (26,304)"]
    S2 --> S3["Stage 3A/3B: Tower Primary Shell (7,334)"]
  end
  subgraph ActB["Act B: Dither-Fill & Playable Move-In"]
    S4["Stage 4: Spire Strata Fill (15,984)"] --> S5["Stage 5A/5B: Voidstone & Obsidian Fill (5,106)"]
    S5 --> S6["Stage 6: Functional Thaumcraft Move-In"]
  end
  subgraph ActC["Act C: Trim, Arcane Accents & Polish"]
    S7["Stage 7A/7B: Trim, Arcane Stone & Snow (2,311)"] --> S8["Stage 8: Arcane Glow, Glass & Lanterns (917)"]
    S8 --> S9["Stage 9: Forge Microblocks (528)"]
  end
  ActA --> ActB --> ActC
  ActC --> PartII["Part II: West Bee Train-Shed<br/>(Same Shape-First → Accents-Later flow)"]
```

---

## Part I — South A Thaumcraft Wizard's Tower (`south_a_thaumcraft_citadel`)

- **Stage-Sliced Schematics:** [`south_a_thaumcraft_citadel/schematics/stages/`](south_a_thaumcraft_citadel/schematics/stages/) (regenerated via [`examples/export_south_a_stages.py`](../examples/export_south_a_stages.py))
- **Combined Reference Schematics:** [`south_a_v2_stage1_shell.schematic`](south_a_thaumcraft_citadel/schematics/south_a_v2_stage1_shell.schematic) & [`south_a_v2_stage2_microblocks.schematic`](south_a_thaumcraft_citadel/schematics/south_a_v2_stage2_microblocks.schematic) at `(68, 55, 72)`
- **Full BOM:** [`bom_full_spire_bridge_tower.json`](south_a_thaumcraft_citadel/bom_full_spire_bridge_tower.json) | **Tower-Only BOM:** [`bom_tower_only.json`](south_a_thaumcraft_citadel/bom_tower_only.json)

### Stage 0 — Minimal Prep (Start Fast)
- [ ] Copy the files in `designs/south_a_thaumcraft_citadel/schematics/stages/` into `.minecraft/schematics/`.
- [ ] Drop a **Shoreline Staging Chest/Drawer wall** near `(120, 65, 76)` and keep **Silk Touch** (for Deepslate), **Schematica Printer**, and flight gear ready.
- [ ] Start passive gathering of the **Big 3 bulk stones** first: **Deepslate**, **Tuff**, and **Blackstone** (you don't need Voidstone, Arcane Stone, Glowstone, Amethyst, or Microblocks until Act B/C!).

---

### Act A — General Shape & Silhouette (Holes OK!)
*Goal: Get the bridge, crag island, and full 3-story tower standing in the skyline with minimal hotbar clutter. Use temporary torches for mob-proofing.*

#### Stage 1 — North Gothic Bridge Structural Frame (`2,162` blocks)
- **Schematic:** `stage1_bridge_frame.schematic` at **`(116, 55, 72)`** (`9 × 33 × 56`)
- **Blocks (6 types):** `Deepslate Bricks` (`853`), `Blackstone` (`731`), `Polished Blackstone Bricks` (`283`), `Polished Blackstone Brick Stairs` (`110`), `Polished Blackstone` (`97`), `Deepslate Tiles` (`88`).
- [ ] Build the 4 lakebed piers (`Z = 114, 100, 86, 76`), arch ribs, shoreline plaza foundation, and sprintable stair deck up to the spire plateau (`Y = 87`).
- **Result:** Usable, sprintable walkway from your base straight to the build site—with zero shoreline bounding-box sprawl!

#### Stage 2 — Rock Spire Underwater & Primary Mass (`32,754` blocks)
- [ ] **2A. Underwater & Ice-Line Footing (`Y = 55..62`, `17,929` blocks — ALL rock strata combined so you only dive once!):** `stage2a_spire_underwater.schematic` at **`(68, 55, 103)`** (`104 × 8 × 101`).
- [ ] **2B. Above-Ice & Undercroft Shell (`Y = 63..83`, `8,480` blocks — `Deepslate`, `Tuff`, `Cobbled Deepslate`):** `stage2b_spire_undercroft.schematic` at **`(69, 63, 110)`** (`102 × 21 × 92`).
- [ ] **2C. Spire Crown & Plateau (`Y = 84..87`, `6,345` blocks — `Deepslate`, `Tuff`, `Cobbled Deepslate`):** `stage2c_spire_crown.schematic` at **`(89, 84, 118)`** (`68 × 4 × 70`).
- **Result:** Underwater work is 100% finished forever, and the volcanic island silhouette + `Y = 87` building platform exist!

#### Stage 3 — Tower Primary Silhouette: Plinth → Floor 3 (`7,334` blocks, 6 dark stones)
*Carry `Blackstone`, `Deepslate Tiles`, `Polished Blackstone`, `Deepslate Bricks`, `Polished Blackstone Bricks`, `Polished Blackstone Brick Stairs`.*
- [ ] **3A. Plinth & Floor 1 (`Y = 88..105`, `5,716` blocks):** `stage3a_tower_plinth_f1.schematic` at **`(96, 88, 128)`** (`49 × 18 × 49`).
- [ ] **3B. Floor 2, Vault & Floor 3 (`Y = 106..148`, `1,618` blocks):** `stage3b_tower_f2_f3.schematic` at **`(106, 106, 138)`** (`29 × 31 × 29`).
- **Result:** The **entire 3-story Wizard's Tower silhouette** is standing on your lakefront spire and walkable from bottom to top!

---

### Act B — Dither-Fill & Playable Move-In
*Goal: Close all dithered holes so the structure is 100% solid, then move Thaumcraft machinery in.*

#### Stage 4 — Spire & Undercroft Above-Ice Secondary Strata Fill (`9,534` blocks)
- **Schematic:** `stage4_spire_strata_fill.schematic` at **`(69, 63, 110)`** (`102 × 25 × 92`, strictly `Y = 63..87` above the ice!)
- **Blocks:** `Blackstone`, `Gravel`, `Stone`, `Cobblestone`, `Cobblestone Slab`, `Mossy Cobblestone`, plus Undercroft stairwell/floor stones.
- [ ] Sweep bottom-to-top above the ice with Schematica Printer to plug every rock hole in the spire, skerries, and Undercroft walls.

#### Stage 5 — Bridge & Tower Secondary Stone Fill (`5,106` blocks)
*Closes all dark-stone gradient holes with Chisel Voidstone, Voidstone Bricks, Obsidian, and Tuff Bricks.*
- [ ] **5A. Bridge Voidstone & Obsidian (`717` blocks):** `stage5a_bridge_stone_fill.schematic` at **`(116, 64, 72)`** (`9 × 24 × 56`).
- [ ] **5B. Tower & Undercroft Voidstone & Obsidian (`4,389` blocks):** `stage5b_tower_stone_fill.schematic` at **`(95, 64, 129)`** (`49 × 82 × 47`).

#### Stage 6 — Functional Thaumcraft & AE2 Move-In (Playable Base Milestone!)
*Move your actual gameplay into the solid tower before spending time on decorative trim & microblocks.*
- [ ] **Vertical Transit:** Install 2× **OpenBlocks Elevators** + AE2 vertical conduit at `(120, 91, 145)` (F1) ↔ `(120, 65, 145)` (Undercroft).
- [ ] **Floor 1 (Essentia Hall):** Place Crucible/Thaumatorium on the center dais, **56 Warded Jars** on the SE/SW galleries, SE **Advanced Alchemical Furnace**, and SW **Thaumic Energistics AE2** drives & terminal.
- [ ] **Floor 2 (Arcane Study):** Place Research Table, Arcane Worktable, and central **Energized Node** containment.
- [ ] **Vault (`Y = 121..123`):** Populate the point-symmetric stabilizer grid (Iron pyramid + Beacon are placed in Stage 8 or here).
- [ ] **Floor 3 (`Y = 124`):** Place the 16-pedestal **Infusion Altar**, Runic Matrix, and 4 corner Essentia Mirror / AE2 Provider plinths.

---

### Act C — Trim, Arcane Accents & Final Manual Stages
*Goal: Layer on all specialty stonework, glowing arcane colors, permanent lighting, snow, microblocks, and finally the real functional Thaumcraft/AE2/OpenBlocks blocks.*

#### Stage 7 — Architectural Trim, Arcane Stonework & Snow (`2,259` blocks)
- [ ] **7A. Bridge Trim & Accents (`181` blocks):** `stage7a_bridge_accents.schematic` at **`(116, 65, 76)`** (`9 × 25 × 52`) — Bridge `Blackstone Wall`, `Arcane Stone`, `Chiseled Blackstone`, `Crying Obsidian`, `Runic Voidstone`, and `Lanterns`.
- [ ] **7B. Spire & Tower Trim (`2,078` blocks):** `stage7b_spire_tower_trim.schematic` at **`(69, 65, 111)`** (`102 × 78 × 91`) — Pure architecture only (zero fake placeholders!): `Arcane Stone` / `Brick`, `Blackstone Wall` / `Chiseled` / `Slab`, `Snow Block` (`633`), `Greatwood Planks` (`53`), `Bookshelf` (`30`), etc.

#### Stage 8 — Arcane Lighting, Glowing Accents & Stained Glass (`796` blocks)
- **Schematic:** `stage8_arcane_lights_and_glass.schematic` at **`(96, 65, 128)`** (`49 × 84 × 52`)
- [ ] Place all 5-color `Colored Glowstone`, veiled `Stained Glass`, `Block of Amethyst`, `Runic Voidstone`, `Crying Obsidian`, `Soul Lantern` & `Lantern`, and the Vault `Iron Block` (`9`) + `Beacon` (`1`), then remove temporary torches.

#### Stage 9 — Stage 2A Forge Microblocks Polish (`528` parts)
- **Schematic:** `stage9_microblocks.schematic` at **`(102, 92, 134)`** (`37 × 45 × 37`) — hand-placed hologram overlay.
- [ ] Batch-saw all 528 parts upfront (`Deepslate Tiles` 188, `Polished Blackstone` 152, `Polished Blackstone Bricks` 80, `Obsidian` 64, `Deepslate Bricks` 60, `Dark Oak Planks` 24, `Crying Obsidian` 24, `Block of Amethyst` 32) and sweep balcony cornices → portals → F2 lancets → interior crown moldings → F3 pillar fluting & dais step.

#### Stage 10 — Stage 2B Real Functional Thaumcraft, AE2 & OpenBlocks (`155` blocks, Manual Placement)
- **Schematic:** `stage10_thaumcraft_functional.schematic` at **`(108, 65, 145)`** (`25 × 63 × 21`) — real GTNH 2.9.2 modded blocks (also stamped automatically into Creative preview worlds via `south_a_v2_full.schematic`!).
- [ ] Place the real functional blocks by hand (can also be moved in early right after Stage 5B):
  - **Floor 1:** `53× Warded Jar`, `1× Crucible` + `10× Alchemical Construct` + `4× Arcane Alembic`, `3× ME Drive (AE2)`, `3× Essentia Provider (Thaumic Energistics)`
  - **Floor 2:** `1× Advanced Node Stabilizer`, `1× Node Transducer`, `1× Arcane Worktable`, `2× Thaumcraft Table` (tap with Scribing Tools for Research Table)
  - **Stabilizer Vault (`Y = 121`):** `30× Tallow Candle` + `22× Crystal Clusters` (point-symmetric real Infusion Stabilizers)
  - **Floor 3 (`Y = 124`):** `17× Arcane Pedestal`, `1× Runic Matrix`, `4× Infusion Provider (Thaumic Energistics)`
  - **Vertical Transit:** `2× OpenBlocks Elevator (Purple)` at `(120, 91, 145)` ↔ `(120, 65, 145)`

#### Stage 11 — Post-End Polish: Crying Obsidian Fill (`102` blocks)
- **Schematic:** `stage11_post_end_crying_obsidian.schematic` at **`(96, 65, 86)`** (`39 × 60 × 94`) — `102× Crying Obsidian` (12 on the bridge piers, 5 in spire fissures, 85 on the tower).
- [ ] Once you've reached the End (HEE `Laboratory Obsidian` + `Spectral Tear`), fill in all 102 Crying Obsidian gaps (plus the `24` Crying Obsidian microblock cover strips from Stage 9).

---

## Part II — West Bee Train-Shed Industrial Apiary Hall (Sketch — Refine Later)

**Design Bundle:** [`west_bee_trainshed/README.md`](west_bee_trainshed/README.md) | **BOM:** [`bom.json`](west_bee_trainshed/bom.json)
**Schematica Origin:** `west_bee_trainshed.schematic` at **`(-45, 62, 114)`** (3 chunk bays + east viaduct + Botania Managlass barrel vault).

Follows the exact same **Shape-First → Functional Move-In → Accents-Later** rhythm (ready to refine & stage-slice when Part I wraps up):

- **Stage B1 — Site Clearing & Floor Footprint (`Y = 62..74`):** Clear meadow footprint, ground foundations, lay `Y = 73` subfloor conduit chase and `Y = 74` main floor (`Tuff Bricks` & `Deepslate Bricks`, reusing Tower stone pipelines).
- **Stage B2 — Primary Hall Silhouette & East Viaduct (`Y = 75..88`):** Raise brick/tuff/deepslate walls and East stepped viaduct + North L-turn bridge meeting the existing bee terrace (`Y = 87`).
- **Stage B3 — Sky-Safe Managlass Barrel Vault (`Y = 88..96`):** Glaze the continuous Botania Managlass + honey-amber stained glass vault (verified `228/228` sky-safe).
- **Stage B4 — Functional Apiary & Lab Move-In:** Bay 1 (8× `3×3` Forestry Alveary pads), Bays 2–3 (paired Industrial Apiary rows + flower-garden spine), side aisles & mezzanines (Gendustry lab, comb centrifuges, AE2 interfaces).
- **Stage B5 — Steampunk Metal Trim, Woodwork & Honey Vat Accents:** `x % 8 == 0` Brass/Copper arched trusses, mezzanine woodwork, glowing `3×3` Honey Vats, and lanterns.
- **Stage B6 — Modular West Expansion Bays (As Needed):** Knock out the west gable and repeat B1–B5 using `west_bee_trainshed_16b_bay.schematic` at `(-60, 62, 114)`, `(-76, 62, 114)`, etc.

---

## Part III — NW Stone Lily Geological Gallery & Manicured Botanical Garden (`stone_lily_gallery`)

A two-story geological exhibition hall housing all **15 MV CropsNH Stone Lily Industrial Farms** (3-tier backpressure storage: Exhibit Drawers → Bay 16 Bulk Drawer Wall → Toggleable Processing Basement), wrapped in a **Manicured Botanical Garden** with an octagonal marble reflecting fountain and 27 non-spreading GTNH flower species.

- **Stage-Sliced Schematics:** [`stone_lily_gallery/schematics/stages/`](stone_lily_gallery/schematics/stages/) (regenerated via [`designs/stone_lily_gallery/export_stages.py`](stone_lily_gallery/export_stages.py))
- **Drop-In Schematica Folder:** [`designs/schematics/stone_lily_stages/`](schematics/stone_lily_stages/) + [`designs/schematics/stone_lily_full/`](schematics/stone_lily_full/) (pre-indexed in `Coordinates.json`!)
- **Combined Reference Schematics:** [`stone_lily_gallery.schematic`](stone_lily_gallery/schematics/stone_lily_gallery.schematic) at `(-48, 57, -64)` & [`stone_lily_garden_stage2.schematic`](stone_lily_gallery/schematics/stone_lily_garden_stage2.schematic) at `(-60, 64, -74)`

### Stage-Sliced Schematics Quick Reference (Part III)

All 11 files form a verified **100% disjoint partition** (`16,061` Gallery + `11,684` Garden = `27,745` total blocks) — see [`stages_manifest.json`](stone_lily_gallery/schematics/stages/stages_manifest.json) for full per-stage BOMs.

| Done | Stage Schematic | Schematica Origin `(X, Y, Z)` | Box Size `(W × H × L)` | Blocks |
| :---: | :--- | :--- | :--- | ---: |
| [ ] | [`slg_stage1_basement_shell.schematic`](stone_lily_gallery/schematics/stages/slg_stage1_basement_shell.schematic) | **`(-48, 57, -64)`** | `32 × 10 × 48` | 6,026 |
| [ ] | [`slg_stage2_gallery_frame.schematic`](stone_lily_gallery/schematics/stages/slg_stage2_gallery_frame.schematic) | **`(-48, 67, -64)`** | `32 × 13 × 48` | 5,117 |
| [ ] | [`slg_stage3_roof_and_skylight.schematic`](stone_lily_gallery/schematics/stages/slg_stage3_roof_and_skylight.schematic) | **`(-48, 80, -64)`** | `32 × 7 × 48` | 2,236 |
| [ ] | [`slg_stage4_ground_bays.schematic`](stone_lily_gallery/schematics/stages/slg_stage4_ground_bays.schematic) | **`(-45, 67, -60)`** | `26 × 6 × 41` | 660 |
| [ ] | [`slg_stage5_mezz_bays.schematic`](stone_lily_gallery/schematics/stages/slg_stage5_mezz_bays.schematic) | **`(-45, 73, -55)`** | `26 × 6 × 31` | 650 |
| [ ] | [`slg_stage6_glazing_trim_lighting.schematic`](stone_lily_gallery/schematics/stages/slg_stage6_glazing_trim_lighting.schematic) | **`(-48, 58, -64)`** | `32 × 27 × 48` | 467 |
| [ ] | [`slg_stage7_farms_storage_basement.schematic`](stone_lily_gallery/schematics/stages/slg_stage7_farms_storage_basement.schematic) | **`(-46, 60, -58)`** | `28 × 18 × 35` | 905 |
| [ ] | [`slg_stage8_garden_terrace.schematic`](stone_lily_gallery/schematics/stages/slg_stage8_garden_terrace.schematic) | **`(-60, 64, -74)`** | `56 × 5 × 73` | 9,270 |
| [ ] | [`slg_stage9_garden_paths_fountain.schematic`](stone_lily_gallery/schematics/stages/slg_stage9_garden_paths_fountain.schematic) | **`(-58, 67, -74)`** | `52 × 5 × 73` | 1,246 |
| [ ] | [`slg_stage10_garden_hedges_lights.schematic`](stone_lily_gallery/schematics/stages/slg_stage10_garden_hedges_lights.schematic) | **`(-59, 67, -73)`** | `54 × 6 × 72` | 406 |
| [ ] | [`slg_stage11_garden_flowers.schematic`](stone_lily_gallery/schematics/stages/slg_stage11_garden_flowers.schematic) | **`(-59, 68, -73)`** | `54 × 1 × 71` | 762 |

### Act A — Basement & Structural Shell (Shape-First, Bulk Deepslate & Stone Brick)
- [ ] **Stage 1 — Basement Shell & South Stairwell (`6,026` blocks, `Y = 57..66`):** Excavate the `32 × 10 × 48` basement footprint (`(-48, 57, -64)` to `(-17, 66, -17)`) and pour the deepslate/stone-brick vault + wall-hugging South staircase (`slg_stage1_basement_shell.schematic`).
- [ ] **Stage 2 — Two-Story Gallery Frame & Mezzanine (`5,117` blocks, `Y = 67..79`):** Raise the ground floor (`Y = 67`), noise-weathered deepslate/tuff/mossy exterior walls, interior structural piers, mezzanine balconies (`Y = 73`), and twin North grand staircases (`slg_stage2_gallery_frame.schematic`).
- [ ] **Stage 3 — Pitched Side Roofs & Vaulted Managlass Skylight (`2,236` blocks, `Y = 80..86`):** Cap the building with the stepped deepslate side roofs, stone-brick skylight ribs, **Botania Managlass** crown (`328`), **Chisel Steel-Framed Glass** lower vault (`328`), and **Chisel Ornate Steel Glass** gable arches (`64`) (`slg_stage3_roof_and_skylight.schematic`).

### Act B — Geological Showcase Bays, Glazing & Functional Move-In (Playable Farm Milestone!)
- [ ] **Stage 4 — Ground-Floor Showcase Bays (`660` blocks, `Y = 67..72`):** Dress all 8 ground-floor alcoves in their matching stones (Stone, Andesite, Diorite, Granite, Deepslate, Tuff, Marble, Basalt) (`slg_stage4_ground_bays.schematic`).
- [ ] **Stage 5 — Mezzanine Showcase Bays (`650` blocks, `Y = 73..78`):** Dress all 8 mezzanine alcoves (Black Granite, Red Granite, Netherrack, Soul Sand, Clay, Sandstone, End Stone, plus Bay 16 Bulk Wall frame) (`slg_stage5_mezz_bays.schematic`). *Note: End Stone (`53`) & End Bricks (`24`) in Bay 7 can be filled once you have Endstone.*
- [ ] **Stage 6 — Windows, Railings & Permanent Lighting (`467` blocks):** Install `184×` Botania Managlass Panes, `115×` Iron Bars, `104×` Glowstone, `59×` Hanging Lanterns, `1×` Soul Lantern, and `4×` Redstone Switchboard Lamps (`slg_stage6_glazing_trim_lighting.schematic`).
- [ ] **Stage 7 — Functional Move-In: 15 MV Industrial Farms, Storage & Basement (`905` blocks):** Install the 15 MV CropsNH Industrial Farms (bay-by-bay as you craft them), Tier-1 Exhibit Storage Drawers, Bay 16 `5×3` Bulk Drawer Wall + Controllers, rear utility pipes, and the toggleable Basement Electrolyzer/Centrifuge processing lines (`slg_stage7_farms_storage_basement.schematic`).

### Act C — Stage 2 Manicured Botanical Garden (Exterior Landscaping)
- [ ] **Stage 8 — Garden Terrace Earthworks & Retaining Wall (`9,270` blocks, `Y = 64..68`):** Level the `56 × 73` surrounding valley terrace with dirt/grass and build the deepslate/stone-brick retaining perimeter wall (`slg_stage8_garden_terrace.schematic`).
- [ ] **Stage 9 — Forecourt Plaza, Perimeter Paths & Marble Fountain (`1,246` blocks, `Y = 67..71`):** Lay the Grand South forecourt plaza, 4-corner mitered gravel promenade (straight North/South on the East side), and the octagonal Chisel Marble reflecting fountain (`slg_stage9_garden_paths_fountain.schematic`).
- [ ] **Stage 10 — Parterre Box Hedges, Topiaries & Lampposts (`406` blocks, `Y = 67..72`):** Place the `140×` Oak Leaf parterre hedges, `192×` Spruce Leaf topiaries, `24×` garden lampposts, and fountain glowstone (`slg_stage10_garden_hedges_lights.schematic`).
- [ ] **Stage 11 — Botanical Flowerbeds (`762` blocks, `Y = 68`):** Plant the non-spreading, 100% farmable Vanilla, Botania Mystical + Glimmering, and Et Futurum Requiem flower palette (zero biome-locked BoP flowers) (`slg_stage11_garden_flowers.schematic`).

