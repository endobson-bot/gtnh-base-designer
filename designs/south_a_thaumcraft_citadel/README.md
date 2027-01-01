# South A Thaumcraft Wizard's Tower — Review Bundle

Complete design package for the **Grand F2 Void Citadel (Variant 2B — Patterned Arcane + Forge Microblocks)** perched atop the widened, overhang-free **South A Natural Rock Spire** and connected to the real base shoreline via a **7-block-wide Gothic arched stone viaduct bridge**.

## 1. World Placement & Site Geometry
- **Target Modpack / Shaders:** GTNH 2.9.2 (HV→EV progression), Angelica + Complementary Shaders (Unbound r5.10.1)
- **Site Center (Real Server World, Dim 0):** `(120, 62, 152)` — Chunk `(7, 9)` (+1 chunk East, +1 chunk South of initial `(104, 62, 136)` for generous frozen-lake clearance)
- **Composite Paste Origin (`south_a_v2_*.schematic`):** **`(68, 55, 72)`** (`104 × 94 × 132`)
  - Lakebed root: `Y = 55`
  - Frozen lake surface: `Y = 62`
  - Shoreline gatehouse plaza landing: `(120, 65, 76)`
  - Wide overhang-free walkable spire plateau: `Y = 87`
  - Tower plinth base: `Y = 88` (`49 × 61 × 49` overall)

## 2. Architecture & Thaumcraft Functional Specs
- **Style:** Grand F2 (8-fold rotationally symmetrical 3-story pointed-arch colonnade × dark-stone vertical gradient: `obsidian` → `blackstone` → `chisel_voidstone_brick` → `polished_blackstone_bricks` → `deepslate_tiles` → `tc_arcane_brick`).
- **Patterned Arcane Accents (zero flat neon blocks):** 5-color Thaumic spectrum using `chisel:voidstoneRunic` (blue/purple/magenta/cyan/light-blue), `chisel:futura:4`, `ExtraUtilities:color_lightgem` (Colored Glowstone, light-15) veiled behind matching `stained_glass`, `etfuturum:crying_obsidian`, `etfuturum:amethyst_block`, and standing `etfuturum:lantern` / `etfuturum:soul_lantern`.
- **v2C/v2D Architectural Refinements (PR #1 + Second-Review Fixes):** 100% 8-fold Floor 2 exterior symmetry, all 4 Floor 1 cardinal portals cleared, flush 5-color Floor 2 arcane lancets, true 3-block walkable Stabilizer Vault (`y = 33..35`) with live hidden beacon (`y = 34` over `y = 33` iron base) beneath Floor 3's solid `y = 36` floor & South portal, preserved dark-stone ribbed ceiling vaults + interior ceiling crown moldings (`y_ceil - 1`), cleared West F1→F2 stairwell (no floating bookshelves), unobstructed mid-landings, solid-post stair lanterns, 0 dark interior tiles (`b.lint()`), 0 floating microblocks, and seamless bridge-to-plinth apron paving.
- **Floor-by-Floor Layout:**
  - **Floor 1 (`31×31` clear):** Dual symmetrical L-shaped staircases (`F1 → F2`), central Alchemical Furnace / Crucible dais, 4 diagonal tiered Greatwood Essentia Jar gallery alcoves.
  - **Floor 2 (`21×21` + colonnade):** Inner SE staircase (`F2 → Vault → F3 South outer balcony`), central Energized Node containment pedestal, bookshelf library alcoves, research desk.
  - **Hidden Stabilizer Vault (`25×25`, 3 blocks tall: `local y = 33..35`):** Directly beneath Floor 3 within `TileInfusionMatrix`'s verified `y - 10` scan box (point-symmetric stabilizer marker grid, 400–500+ candle/skull capacity), accessed via a discreet 2-wide service doorway off the South landing.
  - **Hidden Stabilizer Vault Beacon:** Compact 1-tier `3×3` `iron_block` pyramid at `local y = 33` (world `Y = 121`) + live `minecraft:beacon` at `(0, 34, 0)` (world `Y = 122`), shooting a live two-tone arcane beam through `purple_stained_glass` at Floor 3 center `(0, 36, 0)` (world `Y = 124`), straight through the non-opaque Central Pedestal & Runic Matrix, and through a `cyan_stained_glass` focusing lens at the lower crown ring (`Y_RING1`).
  - **Floor 3 (`17×17` open-air arena):** Symmetrical 16-pedestal Infusion Altar + 4 corner Runic/Cyan Essentia Mirror / AE2 Provider plinths + overhead floating arcane rings & translucent crystalline beacon.
- **Stage 2A Forge Microblocks (`528` GTNH `microblocks.cfg`-verified parts, 0 floating):** Overhanging balcony cornice moldings, portal jamb pilasters + amethyst spring-line bosses + dripstone lintels, orthogonally attached obsidian Gothic lancet mullions, interior wainscoting & ceiling crown moldings, F3 pillar fluting ribs, and a walkable 2px octagonal altar dais step.

## 3. Concept Reference Images (`references/`)
These three storyboard concepts define the locked-in architectural direction:
- **Original D (Dark Stone + Glowing Arcane Palette):** [`references/01_original_d_palette.jpg`](references/01_original_d_palette.jpg)
- **Style S2 (Layered 8-Fold Symmetrical Arched Colonnade):** [`references/02_s2_architecture.jpg`](references/02_s2_architecture.jpg)
- **Option F2 (Locked-In Fusion — S2 Architecture × D Palette):** [`references/03_f2_target_fusion.jpg`](references/03_f2_target_fusion.jpg)

## 4. Rendered Previews (Live GTNH 2.9.2 + Complementary Unbound)
- **In-World Wide Spire + Gothic Bridge + Citadel:** [`docs/south_a_v2_hero_showcase.png`](../../docs/south_a_v2_hero_showcase.png)
- **Stage 1 vs. Stage 2A Forge Microblocks Close-Ups:** [`docs/south_a_microblocks_comparison.png`](../../docs/south_a_microblocks_comparison.png)
- **Shell + Stairs vs. Furnished Interior Sketches:** [`docs/f2_2b_patterned_shell_vs_furnished.png`](../../docs/f2_2b_patterned_shell_vs_furnished.png)

## 5. Schematics Included (`schematics/`)
| File | Blocks | TileEntities | Purpose |
| :--- | ---: | ---: | :--- |
| `south_a_v2_full.schematic` | 58,081 | 528 | Complete in-world Spire + Bridge + Furnished Tower + Microblocks (paste at `68, 55, 72`) |
| `south_a_v2_stage1_shell.schematic` | 57,553 | 0 | Stage 1 full blocks only (Schematica Printer-ready) |
| `south_a_v2_stage2_microblocks.schematic` | 528 | 528 | Stage 2A Forge Microblocks overlay only |
| `tower_only_shell_stairs.schematic` | 13,090 | 0 | Standalone Tower Shell + Stairs (no interior furniture) |
| `tower_only_furnished_stage1.schematic` | 13,405 | 0 | Standalone Furnished Tower (Stage 1 full blocks) |
| `tower_only_furnished_with_microblocks.schematic` | 13,933 | 528 | Standalone Furnished Tower + 528 Forge Microblocks |
| `tower_only_microblocks_overlay.schematic` | 528 | 528 | Standalone Tower Microblocks overlay |

## 6. Generator Source Files
- Tower & Microblocks: [`examples/f2_2b_multicolor.py`](../../examples/f2_2b_multicolor.py)
- Widened Overhang-Free Spire: [`examples/south_a_rock_spire.py`](../../examples/south_a_rock_spire.py)
- In-World Composite + Gothic Bridge: [`examples/south_a_inworld_citadel.py`](../../examples/south_a_inworld_citadel.py)

Regenerate everything (including mobile-ready 3D HTML viewer):
```bash
python3 examples/south_a_inworld_citadel.py --out-dir out/south_a_inworld_v2
python3 renderer/render_build.py out/south_a_inworld_v2/south_a_v2_f2_2b.json \
  --out-dir out/south_a_inworld_v2/three_renders \
  --html out/south_a_inworld_v2/viewer.html
```

## 7. Bill of Materials Summary

### Full Composite (Wide Spire + Gothic Bridge + Furnished Tower + Microblocks)
Full list in [`bom_full_spire_bridge_tower.json`](bom_full_spire_bridge_tower.json):

| Material / Item | Stage | Count |
| :--- | :---: | ---: |
| `Deepslate` | 1 | 11,208 |
| `Blackstone` | 1 | 8,779 |
| `Tuff` | 1 | 7,944 |
| `Cobbled Deepslate` | 1 | 6,077 |
| `Gravel` | 1 | 4,870 |
| `Stone` | 1 | 2,991 |
| `Voidstone Bricks` | 1 | 2,470 |
| `Deepslate Tiles` | 1 | 2,337 |
| `Cobblestone` | 1 | 2,068 |
| `Deepslate Bricks` | 1 | 1,427 |
| `Voidstone` | 1 | 1,025 |
| `Obsidian` | 1 | 1,022 |
| `Polished Blackstone` | 1 | 972 |
| `Arcane Stone` | 1 | 637 |
| `Snow Block` | 1 | 633 |
| `Polished Blackstone Bricks` | 1 | 574 |
| `Polished Blackstone Brick Stairs` | 1 | 456 |
| `Blackstone Wall` | 1 | 429 |
| `Microblock Cover Strip (2px) (Deepslate Tiles)` | 2a | 188 |
| `Cobblestone Slab` | 1 | 169 |
| *... (46 more entries in JSON)* | | |

### Standalone Tower + Microblocks Only
Full list in [`bom_tower_only.json`](bom_tower_only.json):

| Material / Item | Stage | Count |
| :--- | :---: | ---: |
| `Blackstone` | 1 | 3,017 |
| `Deepslate Tiles` | 1 | 2,249 |
| `Voidstone Bricks` | 1 | 2,213 |
| `Obsidian` | 1 | 907 |
| `Polished Blackstone` | 1 | 875 |
| `Voidstone` | 1 | 680 |
| `Arcane Stone` | 1 | 600 |
| `Deepslate Bricks` | 1 | 574 |
| `Blackstone Wall` | 1 | 347 |
| `Polished Blackstone Brick Stairs` | 1 | 346 |
| `Polished Blackstone Bricks` | 1 | 291 |
| `Microblock Cover Strip (2px) (Deepslate Tiles)` | 2a | 188 |
| `Tuff Bricks` | 1 | 153 |
| `Microblock Cover Strip (2px) (Polished Blackstone)` | 2a | 140 |
| `Block of Amethyst` | 1 | 128 |
| `Chiseled Polished Blackstone` | 1 | 119 |
| `Colored Glowstone (Purple)` | 1 | 105 |
| `Crying Obsidian` | 1 | 84 |
| `Microblock Cover Strip (2px) (Polished Blackstone Bricks)` | 2a | 80 |
| `Colored Glowstone (Cyan)` | 1 | 67 |
| *... (35 more entries in JSON)* | | |
