# South A Thaumcraft Wizard's Tower — Review Bundle (v2D)

Complete design package for the **Grand F2 Void Citadel (Variant 2B / v2D — Patterned Arcane + Forge Microblocks)** perched atop the widened, overhang-free **South A Natural Rock Spire** (with a carved subterranean **Undercroft Growth Cavern**) and connected to the real base shoreline via a **7-block-wide Gothic arched stone viaduct bridge**.

## 1. World Placement & Site Geometry
- **Target Modpack / Shaders:** GTNH 2.9.2 (HV→EV progression), Angelica + Complementary Shaders (Unbound r5.10.1)
- **Site Center (Real Server World, Dim 0):** `(120, 62, 152)` — Chunk `(7, 9)` (+1 chunk East, +1 chunk South of initial `(104, 62, 136)` for generous frozen-lake clearance)
- **Composite Paste Origin (`south_a_v2_*.schematic`):** **`(68, 55, 72)`** (`104 × 94 × 132`)
  - Lakebed root: `Y = 55`
  - Frozen lake surface: `Y = 62`
  - Undercroft Growth Cavern floor: `Y = 65` (`35×35` clear, `18` blocks tall)
  - Shoreline gatehouse plaza landing: `(120, 65, 76)`
  - Wide overhang-free walkable spire plateau: `Y = 87` (seamless bridge-to-plinth apron paving across `z = -27..-25`)
  - Tower plinth base: `Y = 88` (`49 × 61 × 49` overall)

## 2. Architecture & Thaumcraft Functional Specs
- **Style:** Grand F2 (8-fold rotationally symmetrical 3-story pointed-arch colonnade × dark-stone vertical gradient: `obsidian` → `blackstone` → `chisel_voidstone_brick` → `polished_blackstone_bricks` → `deepslate_tiles` → `tc_arcane_brick`).
- **Patterned Arcane Accents (zero flat neon blocks):** 5-color Thaumic spectrum using `chisel:voidstoneRunic` (blue/purple/magenta/cyan/light-blue), `chisel:futura:4`, `ExtraUtilities:color_lightgem` (Colored Glowstone, light-15) veiled behind matching `stained_glass`, `etfuturum:crying_obsidian`, `etfuturum:amethyst_block`, and standing `etfuturum:lantern` / `etfuturum:soul_lantern` on solid posts (zero hanging/wall-mounted lanterns).
- **v2C + v2D Verified Refinements:** 100% 8-fold Floor 2 exterior symmetry, all 4 Floor 1 cardinal portals clear, flush 5-color Floor 2 arcane lancets, dark-stone ribbed ceiling vaults (`y_ceil - 1`) with solid-arm standing-lantern Gothic chandeliers, 100% solid Floor 3 arena & South walkway (Flight 3 strictly on outer balcony `z = 11..12`), point-symmetric Vault stabilizer grid, zero dark interior tiles, and zero floating microblocks.
- **Floor-by-Floor Layout:**
  - **Subterranean Undercroft Growth Cavern (`35×35` clear, `18` blocks tall at world `Y = 65`):** Paved, mob-proof vaulted cavern inside the hollow rock spire with 8 dark-stone structural pillars, a 2-wide switchback stairwell from Floor 1 (`x = 5..6, z = 5..9`), and an aligned `chisel:futura:4` OpenBlocks Elevator / AE2 vertical conduit marker at `(0, z = -7)`.
  - **Floor 1 (`31×31` clear):** Dual symmetrical NW/NE switchback staircases (`F1 → F2`) with grounded piers, central Crucible / Thaumatorium dais, 4-tier **56-jar** SE/SW Greatwood Essentia Jar galleries, dedicated SE **Advanced Alchemical Furnace** (`3×3×3`) alcove, and SW **Thaumic Energistics AE2 Essentia Drives & Terminal** bank.
  - **Floor 2 (`21×21` + colonnade):** Inner SE staircase (`F2 → Vault → F3 South outer balcony`), central Energized Node containment pedestal, bookshelf library alcoves, research desk.
  - **Hidden Stabilizer Vault (`25×25`, true 3 blocks tall `y = 33..35`, world `Y = 121..123`):** Point-symmetric stabilizer grid markers inside `TileInfusionMatrix`'s verified `y - 10` scan box, plus the **Hidden Stabilizer Vault Beacon**: 1-tier `3×3` `iron_block` pyramid at `y = 33` (world `Y = 121`), live `minecraft:beacon` at `(0, 34, 0)` (world `Y = 122`), clear air at `y = 35`, and `purple_stained_glass` tint lens at Floor 3 center `(0, 36, 0)` (world `Y = 124`), shooting straight through the non-opaque Central Pedestal & Runic Matrix and a `cyan_stained_glass` focusing lens at the lower floating ring (`Y_RING1`).
  - **Floor 3 (`17×17` open-air arena):** Symmetrical 16-pedestal Infusion Altar + 4 corner Runic/Cyan Essentia Mirror / AE2 Provider plinths + overhead floating arcane rings & live two-tone beacon beam.
- **Stage 2A Forge Microblocks (`528` GTNH `microblocks.cfg`-verified parts, zero floating):** Overhanging balcony cornice moldings, portal jamb pilasters + amethyst spring-line bosses + dripstone lintels, orthogonally attached obsidian Gothic lancet mullions, interior wainscoting & ceiling crown moldings (`y_ceil - 1`), F3 pillar fluting ribs, and a walkable 2px octagonal altar dais step.

## 3. Concept Reference Images (`references/`)
- **Original D (Dark Stone + Glowing Arcane Palette):** [`references/01_original_d_palette.jpg`](references/01_original_d_palette.jpg)
- **Style S2 (Layered 8-Fold Symmetrical Arched Colonnade):** [`references/02_s2_architecture.jpg`](references/02_s2_architecture.jpg)
- **Option F2 (Locked-In Fusion — S2 Architecture × D Palette):** [`references/03_f2_target_fusion.jpg`](references/03_f2_target_fusion.jpg)

## 4. Rendered Previews (Live GTNH 2.9.2 + Complementary Unbound & Three.js)
- **In-World Wide Spire + Gothic Bridge + Citadel:** [`docs/south_a_v2_hero_showcase.png`](../../docs/south_a_v2_hero_showcase.png)
- **Subterranean Undercroft Growth Cavern:** [`docs/south_a_undercroft_cavern.png`](../../docs/south_a_undercroft_cavern.png)
- **Stage 1 vs. Stage 2A Forge Microblocks Close-Ups:** [`docs/south_a_microblocks_comparison.png`](../../docs/south_a_microblocks_comparison.png)
- **Shell + Stairs vs. Furnished Interior Sketches:** [`docs/f2_2b_patterned_shell_vs_furnished.png`](../../docs/f2_2b_patterned_shell_vs_furnished.png)

## 5. Schematics Included (`schematics/`)
| File | Blocks | TileEntities | Purpose |
| :--- | ---: | ---: | :--- |
| `south_a_v2_full.schematic` | 60,646 | 528 | Complete in-world Spire + Cavern + Bridge + Furnished Tower + Microblocks (paste at `68, 55, 72`) |
| `south_a_v2_stage1_shell.schematic` | 60,118 | 0 | Stage 1 full blocks only (Schematica Printer-ready) |
| `south_a_v2_stage2_microblocks.schematic` | 528 | 528 | Stage 2A Forge Microblocks overlay only |
| `tower_only_shell_stairs.schematic` | 13,090 | 0 | Standalone Tower Shell + Stairs (no interior furniture) |
| `tower_only_furnished_stage1.schematic` | 13,480 | 0 | Standalone Furnished Tower (Stage 1 full blocks) |
| `tower_only_furnished_with_microblocks.schematic` | 14,008 | 528 | Standalone Furnished Tower + 528 Forge Microblocks |
| `tower_only_microblocks_overlay.schematic` | 528 | 528 | Standalone Tower Microblocks overlay |

## 6. Generator Source Files
- Tower & Microblocks: [`examples/f2_2b_multicolor.py`](../../examples/f2_2b_multicolor.py)
- Widened Overhang-Free Spire: [`examples/south_a_rock_spire.py`](../../examples/south_a_rock_spire.py)
- In-World Composite + Gothic Bridge + Undercroft Cavern: [`examples/south_a_inworld_citadel.py`](../../examples/south_a_inworld_citadel.py)

Regenerate everything (including mobile-ready 3D HTML viewer):
```bash
python3 examples/south_a_inworld_citadel.py --out-dir out/south_a_inworld_v2
python3 renderer/render_build.py out/south_a_inworld_v2/south_a_v2_f2_2b.json \
  --out-dir out/south_a_inworld_v2/three_renders \
  --html out/south_a_inworld_v2/viewer.html
```

## 7. Bill of Materials Summary

### Full Composite (Wide Spire + Undercroft Cavern + Gothic Bridge + Furnished Tower + Microblocks)
Full list in [`bom_full_spire_bridge_tower.json`](bom_full_spire_bridge_tower.json):

| Material / Item | Stage | Count |
| :--- | :---: | ---: |
| `Deepslate` | 1 | 12,350 |
| `Blackstone` | 1 | 9,078 |
| `Tuff` | 1 | 7,938 |
| `Cobbled Deepslate` | 1 | 6,066 |
| `Gravel` | 1 | 4,870 |
| `Stone` | 1 | 2,991 |
| `Voidstone Bricks` | 1 | 2,725 |
| `Deepslate Tiles` | 1 | 2,654 |
| `Cobblestone` | 1 | 2,068 |
| `Deepslate Bricks` | 1 | 1,492 |
| `Voidstone` | 1 | 1,156 |
| `Polished Blackstone` | 1 | 1,061 |
| `Obsidian` | 1 | 1,022 |
| `Arcane Stone` | 1 | 743 |
| `Snow Block` | 1 | 633 |
| `Polished Blackstone Bricks` | 1 | 574 |
| `Polished Blackstone Brick Stairs` | 1 | 506 |
| `Blackstone Wall` | 1 | 441 |
| `Microblock Cover Strip (2px) (Deepslate Tiles)` | 2a | 188 |
| `Cobblestone Slab` | 1 | 169 |
| *... (46 more entries in JSON)* | | |

### Standalone Tower + Microblocks Only
Full list in [`bom_tower_only.json`](bom_tower_only.json):

| Material / Item | Stage | Count |
| :--- | :---: | ---: |
| `Blackstone` | 1 | 3,017 |
| `Deepslate Tiles` | 1 | 2,252 |
| `Voidstone Bricks` | 1 | 2,213 |
| `Obsidian` | 1 | 907 |
| `Polished Blackstone` | 1 | 875 |
| `Voidstone` | 1 | 680 |
| `Arcane Stone` | 1 | 614 |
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
