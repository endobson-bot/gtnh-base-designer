# Decorative CropsNH Garden — Functional & Engineering Spec

Reference specification for designing a small, decorative GTNH 2.9+ (`CropsNH`) botanical garden that passively grows every decorative flora crop (plus optional dye crops) in the mod without requiring industrial-scale farming.

All mechanics, constants, crop stats, soil rules, and rates below are verified directly against `GTNewHorizons/CropsNH` source (`CropLoader.java`, `TileEntityCropSticks.java`, `MTECropManager.java`, `SubSoilRequirementLoader.java`, `PotencyLoader.java`).

---

## 1. Target Operating Configuration

* **Crop Roster:** **33 core decorative flora crops** (covers every decorative plant/flower/vine/moss/mushroom/glowing flora crop in `CropsNH` across all tiers, T1–T7), plus **4 optional dedicated dye crops** (**37 plots total**).
* **Seed Stats:** `31 / 31 / 31` (Growth / Gain / Resistance).
  * `Resistance = 31` prevents weeds and sickness even at `Growth = 31`, so **no Weed-Ex** is required.
* **Automation:** Single **LV Crop Manager** (`MTECropManager`, `mTier = 1`), supplied with **water only** (no liquid fertilizer, no Weed-Ex).
* **Biome Assumption:** Normal biome (humidity ≤ 0.5, no liked biome tags). A humid biome (humidity ≥ 0.8) or matching biome tags speeds growth up further by ~35–55%.

---

## 2. LV Crop Manager Envelope, Power, and Water

### Working Volume (Single LV Crop Manager)
* **Horizontal radius:** `3 + 2 × tier = 5` → **`11 × 11` footprint** (121 tiles per layer).
* **Vertical radius:** `2` → **`5` blocks tall** (`Y - 2` to `Y + 2` relative to the Crop Manager block).
* **Placement tip:** Placing the LV Crop Manager **1–2 blocks underneath the center of the garden** hides the machine and all cabling/piping in a small undercroft, keeps all 121 surface tiles free for beds/paths/fountains, and still reaches raised planters or sunken beds within ±2 Y.

### Power Consumption (LV, `32 EU/t` max input)
* **Idle drain:** `0 EU/t` (requires `≥ 32 EU` stored to run its `50`-tick / `2.5 s` scan cycle; `1,024 EU` internal buffer).
* **Per-harvest cost:** `maxEUInput / 8 = 4 EU` per harvested crop.
* **Per-hydration cost:** `maxEUInput / 32 = 1 EU` per refill (each crop refills `20 L` every 20 growth ticks = `256 s`).
* **Harvest bonus:** `+5% × tier = +5%` extra drop rounds at LV.
* **Steady-state average power (all plots active, 31/31/31, normal biome + water):**
  * **33 flora crops:** **`0.060 EU/t`** (`1.20 EU/s`) — `0.054 EU/t` harvesting + `0.006 EU/t` watering.
  * **37 crops (+4 dyes):** **`0.066 EU/t`** (`1.32 EU/s`) — `0.059 EU/t` harvesting + `0.007 EU/t` watering.
  * *Practical sizing:* Literally any LV power source (single LV Solar Panel, small battery buffer, or shared LV line) is >100× overkill.

### Water Consumption (Water Only, 1:1 Potency)
* Each crop stick drains `1` water unit (`1 L` of `FluidRegistry.WATER`, potency `1`) every growth tick (`256` ticks = `12.8 s`).
* The Crop Manager tops up a crop stick to `200` whenever `waterStorage ≤ 180` (`20 L` burst every `256 s` per crop).
* **Steady-state average water demand:**
  * **33 flora crops:** **`2.58 L/s`** (`155 L/min`, `0.129 L/t`).
  * **37 crops (+4 dyes):** **`2.89 L/s`** (`173 L/min`, `0.145 L/t`).
* **Internal tank:** `32,000 L` (`32000 × mTier`), which holds **~3.1–3.4 hours** of reserve water on its own.
* *Practical sizing:* A single EnderIO Reservoir, Railcraft Water Tank, or LV Water Pump easily keeps it permanently full.

### Item Output & Storage
* **33 flora crops** produce **~46 distinct item types** (10 vanilla flowers drop both flower block and dye; Waterlily drops lily pad + pink dye; Moss drops 3 moss variants). **37 crops** produce **~50 distinct item types**.
* Pipe the LV Crop Manager's output into an AE2 Interface, Storage Drawers wall, or chest buffer so its internal output slots never fill up.

---

## 3. Architectural & Environmental Constraints

1. **Sky Access (Glass Greenhouse Roof Recommended):**
   * `canBlockSeeTheSky` grants `+2` nutrient points (`+10` scaled). Transparent blocks (glass, chisel glass, etc.) preserve sky access.
   * With water supplied, crops still grow indoors under opaque roofs (`np = 15 → 75` vs `17 → 85` with sky), losing only ~5–10% speed — **so decorative arches, beams, or partial roofs are totally fine.**
   * *(Without water, Tier 7 crops freeze completely in a normal biome, and Tier 5 crops freeze indoors. Supplying water eliminates both failure modes.)*
2. **Shaded / Dark Alcove Required (3 Crops):**
   * **Brown Mushroom:** `MaxLightLevelGrowthRequirement(9)` (light level ≤ 9).
   * **Red Mushroom:** `MaxLightLevelGrowthRequirement(9)` (light level ≤ 9).
   * **Torchberry:** `MaxLightLevelGrowthRequirement(10)` (light level ≤ 10).
   * *Design opportunity:* Place these 3 crops in a cozy shaded mushroom/torchberry grotto or covered overhang inside the `11 × 11` footprint, kept away from bright light sources (and mob-proofed via slabs/carpeting/magnum torch or light 8–9).
3. **Soil Zones (5 Distinct Soil Groups):**
   * **Dirt / Grass (14 flora + 4 optional dyes = 18 plots):** 10 Vanilla Flowers, Bamboo, Glowflower, Cinderpearl, Shimmerleaf *(+ Dayflower, Purple Tulip, Indigo, Inkbloom)*.
   * **Farmland (10 plots):** Vine, Waterlily, Ivy, Flowering Vine, Moss, Glowing Coral, Torchberry, Glint Weed, Ember Moss, Spanish Moss. *(Keep water within 4 blocks horizontally at the same Y-level so vanilla farmland stays hydrated; decorative water channels work naturally here.)*
   * **Netherrack (2 plots strictly, +4 glowshrooms optional):** Eyebulb, Thornvine *(strictly `netherrack`)*.
   * **Nether Mushroom Soil (4 plots):** BoP Glowshroom, Natura Blue/Green/Purple Glowshroom *(accepts `netherrack`, `mycelium`, `dirt`/`grass`, or `stone` — pairs cleanly with Netherrack in a glowing nether bed, or Mycelium in the mushroom zone)*.
   * **Mushroom Soil (2 plots):** Brown Mushroom, Red Mushroom *(accepts `mycelium`, `dirt`/`grass`, or `stone` — `mycelium` looks great in the shaded grotto)*.
   * **Sand (1 plot):** Cactus *(strictly `sand`)*.
4. **Subsoil Blocks Required (3 Plots — Placed 1 Block Directly Below the Soil Block):**
   * **Glowing Coral** (under Farmland): **Glowstone** (`minecraft:glowstone` or Chisel glowstone).
   * **Cinderpearl** (under Dirt/Grass): **Blaze Block** (`oreDict: blockBlaze`).
   * **Shimmerleaf** (under Dirt/Grass): **Quicksilver Block** (`oreDict: blockQuicksilver`).
5. **GT Pollution:** `BlockCropSticks` uses `Material.plants`, so keep the garden outside polluted industrial chunks.

---

## 4. Complete Crop Roster & Production Rates

All times below are for **1 crop stick** at **31/31/31** stats with an **LV Crop Manager + Water** in a **normal biome** (humidity ≤ 0.5, no liked biome tags), assuming sky access (except the 3 shaded crops, which are calculated indoors at `np = 15`).

### A. Core Decorative Flora (33 Crops)

| # | Crop | Tier | Growth Dur | Soil | Subsoil | Light / Notes | Primary Drop(s) | Time / Stack (64) |
| :-: | :--- | :-: | :-: | :--- | :--- | :--- | :--- | :---: |
| 1 | **Allium** | T2 | 600 | Dirt/Grass | — | Sky | Allium (25%) + Magenta Dye (75%) | 2.9 hr *(flower)* / 58 min *(dye)* |
| 2 | **Azure Bluet** | T2 | 600 | Dirt/Grass | — | Sky | Azure Bluet (25%) + Light Gray Dye (75%) | 2.9 hr / 58 min |
| 3 | **Blue Orchid** | T2 | 600 | Dirt/Grass | — | Sky | Blue Orchid (25%) + Light Blue Dye (75%) | 2.9 hr / 58 min |
| 4 | **Dandelion** | T2 | 600 | Dirt/Grass | — | Sky | Dandelion (25%) + Yellow Dye (75%) | 2.9 hr / 58 min |
| 5 | **Orange Tulip** | T2 | 600 | Dirt/Grass | — | Sky | Orange Tulip (25%) + Orange Dye (75%) | 2.9 hr / 58 min |
| 6 | **Oxeye Daisy** | T2 | 600 | Dirt/Grass | — | Sky | Oxeye Daisy (25%) + Light Gray Dye (75%) | 2.9 hr / 58 min |
| 7 | **Pink Tulip** | T2 | 600 | Dirt/Grass | — | Sky | Pink Tulip (25%) + Pink Dye (75%) | 2.9 hr / 58 min |
| 8 | **Poppy** | T2 | 600 | Dirt/Grass | — | Sky | Poppy (25%) + Red Dye (75%) | 2.9 hr / 58 min |
| 9 | **Red Tulip** | T2 | 600 | Dirt/Grass | — | Sky | Red Tulip (25%) + Red Dye (75%) | 2.9 hr / 58 min |
| 10 | **White Tulip** | T2 | 600 | Dirt/Grass | — | Sky | White Tulip (25%) + Light Gray Dye (75%) | 2.9 hr / 58 min |
| 11 | **Brown Mushroom** | T1 | 400 | Mycelium/Dirt/Stone | — | **Light ≤ 9** | Brown Mushroom (100%) | 29 min |
| 12 | **Red Mushroom** | T1 | 400 | Mycelium/Dirt/Stone | — | **Light ≤ 9** | Red Mushroom (100%) | 29 min |
| 13 | **Vine** | T2 | 450 | Farmland | — | Sky | 2× Vine (100%) | 20 min |
| 14 | **Waterlily** | T2 | 450 | Farmland | — | Sky | 2× Lily Pad (80%) + 2× Pink Dye (20%) | 25 min *(lily pad)* |
| 15 | **Cactus** | T3 | 450 | Sand | — | Sky | Cactus (100%) | 37 min |
| 16 | **Eyebulb** (BoP) | T1 | 450 | Netherrack | — | Sky | Eyebulb (100%) | 33 min |
| 17 | **Bamboo** (BoP) | T2 | 250 | Dirt/Grass | — | Sky | 2× Bamboo (100%) | 12 min |
| 18 | **Ivy** (BoP) | T2 | 450 | Farmland | — | Sky | Ivy (100%) | 35 min |
| 19 | **Flowering Vine** (BoP) | T3 | 675 | Farmland | — | Sky | Flowering Vine (100%) | 55 min |
| 20 | **Glowflower** (BoP) | T3 | 2000 | Dirt/Grass | — | Sky | Glowflower (100%) | **2.8 hr** |
| 21 | **Glowshroom** (BoP) | T3 | 600 | Netherrack/Mycelium | — | Sky | BoP Glowshroom (100%) | 51 min |
| 22 | **Moss** (BoP/TF) | T4 | 450 | Farmland | — | Sky | Tree Moss (65%), BoP Moss (30%), TF Moss (5%) | 1.1 hr / 2.4 hr / **14.5 hr** |
| 23 | **Glowing Coral** (BoP) | T5 | 450 | Farmland | **Glowstone** | Sky | 2× Glowing Coral (100%) | 29 min |
| 24 | **Blue Glowshroom** (Natura) | T3 | 600 | Netherrack/Mycelium | — | Sky | Blue Glowshroom (100%) | 51 min |
| 25 | **Green Glowshroom** (Natura) | T3 | 600 | Netherrack/Mycelium | — | Sky | Green Glowshroom (100%) | 51 min |
| 26 | **Purple Glowshroom** (Natura) | T3 | 600 | Netherrack/Mycelium | — | Sky | Purple Glowshroom (100%) | 51 min |
| 27 | **Thornvine** (Natura) | T3 | 450 | Netherrack | — | Sky | Thornvines (100%) | 37 min |
| 28 | **Torchberry** (TF) | T2 | 150 | Farmland | — | **Light ≤ 10** | Torchberries (100%) | 13 min |
| 29 | **Glint Weed** (Witchery) | T4 | 1100 | Farmland | — | Sky | Glint Weed (100%) | 1.7 hr |
| 30 | **Cinderpearl** (TC) | T5 | 4000 | Dirt/Grass | **Blaze Block** | Sky | Cinderpearl (100%) | **7.0 hr** |
| 31 | **Shimmerleaf** (TC) | T5 | 4000 | Dirt/Grass | **Quicksilver Block** | Sky | Shimmerleaf (100%) | **7.0 hr** |
| 32 | **Ember Moss** (Witchery) | T7 | 1100 | Farmland | — | Sky | Ember Moss (100%) | 2.5 hr |
| 33 | **Spanish Moss** (Witchery) | T7 | 675 | Farmland | — | Sky | Spanish Moss (100%) | 1.6 hr |

### B. Optional Dedicated Dye Crops (+4 Crops → 37 Total)

| # | Crop | Tier | Growth Dur | Soil | Subsoil | Light / Notes | Primary Drop | Time / Stack (64) |
| :-: | :--- | :-: | :-: | :--- | :--- | :--- | :--- | :---: |
| 34 | **Dayflower** | T2 | 600 | Dirt/Grass | — | Sky | Cyan Dye (100%) | 44 min |
| 35 | **Purple Tulip** | T2 | 600 | Dirt/Grass | — | Sky | Purple Dye (100%) | 44 min |
| 36 | **Indigo** | T2 | 1200 | Dirt/Grass | — | Sky | Indigo Blossom (100%) | 1.5 hr |
| 37 | **Inkbloom** | T4 | 600 | Dirt/Grass | — | Sky | Ink Sac / Black Dye (100%) | 58 min |

*(Optional future expansion: 6 vanilla wood bonsais at T1 and 15 stone lilies at T1–T2 are also low-tier, if ever desired in a separate wing.)*

---

## 5. Sensitivity Comparison (Slowest Crops, 31/31/31 + LV Crop Manager)

| Crop | No Water, Sky (Normal Biome) | **Water + Sky (Normal Biome)** | Water + Indoors (Normal Biome) | Water + Sky (Humid/Liked Biome) |
| :--- | :---: | :---: | :---: | :---: |
| **Cinderpearl / Shimmerleaf** (T5) | 24.3 hr | **7.0 hr** | 7.4 hr | 4.6 hr |
| **Moss → TF Moss Patch** (T4, 5% drop) | 25.8 hr | **14.5 hr** | 16.1 hr | 9.7 hr |
| **Vanilla Flower block** (T2, 25% drop) | 4.4 hr | **2.9 hr** | 3.2 hr | 2.0 hr |
| **Glowflower** (T3) | 4.1 hr | **2.8 hr** | 2.9 hr | 1.9 hr |
| **Ember Moss** (T7) | **0 (frozen)** | **2.5 hr** | 2.7 hr | 1.6 hr |
| **Spanish Moss** (T7) | **0 (frozen)** | **1.6 hr** | 1.7 hr | 0.9 hr |
