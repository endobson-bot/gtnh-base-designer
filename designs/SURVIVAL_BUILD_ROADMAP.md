# GTNH Survival Build Roadmap: Shape-First, Accents-Later

A survival construction plan for **Part I: South A Thaumcraft Wizard's Tower** (`60,646` total blocks) followed by **Part II: West Bee Train-Shed Industrial Apiary Hall** (`13,495` blocks, sketched for later refinement).

**Core Principle:** Build the **general shape & silhouette early** with just 3–5 bulk block types per pass. Leave intentional **dithered holes** where rarer stone variants, trim, or glowing accents go—Schematica Printer will naturally skip whatever isn't in your inventory and highlight only the remaining holes when you return for later passes.

---

## High-Level Flow

```mermaid
flowchart TD
  subgraph ActA["Act A: General Shape & Silhouette (Holes OK!)"]
    S1["Stage 1: Bridge Frame (~2.3k)"] --> S2["Stage 2: Spire Primary Rock (~26.3k)"]
    S2 --> S3["Stage 3: Tower Primary Shell (~7.3k)"]
  end
  subgraph ActB["Act B: Dither-Fill & Playable Move-In"]
    S4["Stage 4: Spire Secondary Strata (~15.0k)"] --> S5["Stage 5: Tower Secondary Stone (~4.9k)"]
    S5 --> S6["Stage 6: Functional Thaumcraft Move-In"]
  end
  subgraph ActC["Act C: Trim, Arcane Accents & Polish"]
    S7["Stage 7: Architectural Trim & Snow (~1.7k)"] --> S8["Stage 8: Arcane Glow, Glass & Lanterns (~0.9k)"]
    S8 --> S9["Stage 9: Forge Microblocks (528)"]
  end
  ActA --> ActB --> ActC
  ActC --> PartII["Part II: West Bee Train-Shed<br/>(Same Shape-First → Accents-Later flow)"]
```

---

## Part I — South A Thaumcraft Wizard's Tower (`south_a_thaumcraft_citadel`)

**Authoritative Schematics** ([`south_a_thaumcraft_citadel/schematics/`](south_a_thaumcraft_citadel/schematics/)):
- **Stage 1 (Stages 1–8 below, Printer-ready):** `south_a_v2_stage1_shell.schematic` — paste at **`(68, 55, 72)`** (site center `(120, 62, 152)`).
- **Stage 2A (Stage 9 below, hand-placed overlay):** `south_a_v2_stage2_microblocks.schematic` — paste at **`(68, 55, 72)`**.
- **Full BOM:** [`bom_full_spire_bridge_tower.json`](south_a_thaumcraft_citadel/bom_full_spire_bridge_tower.json) | **Tower-Only BOM:** [`bom_tower_only.json`](south_a_thaumcraft_citadel/bom_tower_only.json).

### Stage 0 — Minimal Prep (Start Fast)
- [ ] Copy `south_a_v2_stage1_shell.schematic` into `.minecraft/schematics/` and anchor at `(68, 55, 72)` (verify shoreline landing at `(120, 65, 76)`).
- [ ] Drop a **Shoreline Staging Chest/Drawer wall** near `(120, 65, 76)` and keep **Silk Touch** (for Deepslate), **Schematica Printer**, and flight gear ready.
- [ ] Start passive gathering of the **Big 3 bulk stones** first: **Deepslate**, **Tuff**, and **Blackstone** (you don't need Voidstone, Arcane Stone, Glowstone, Amethyst, or Microblocks until Act B/C!).

---

### Act A — General Shape & Silhouette (Holes OK!)
*Goal: Get the bridge, crag island, and full 3-story tower standing in the skyline with minimal hotbar clutter. Use temporary torches for mob-proofing.*

#### Stage 1 — North Gothic Bridge Structural Frame (~2,300 blocks)
*Coords: `X = 116..124, Z = 72..124, Y = 55..87`*
- **Blocks to carry (4 types):** `Deepslate Bricks` (~850), `Blackstone` (~730), `Polished Blackstone Bricks` (~280), `Polished Blackstone Brick Stairs` (~110).
- **Skip for now:** Voidstone, Obsidian, Arcane Stone, Walls, Chiseled Blackstone, Crying Obsidian, Runic Voidstone, Lanterns.
- [ ] Build the 4 lakebed piers (`Z = 114, 100, 86, 76`), arch ribs, and sprintable stair deck up to the spire plateau (`Y = 87`).
- **Result:** Usable, sprintable walkway from your base straight to the build site.

#### Stage 2 — Rock Spire Primary Mass (~26,350 blocks, 3 bulk stones)
*Coords: Centered at `(120, 62, 152), Y = 55..87`*
- **Blocks to carry (3 types):** `Deepslate` (`12,350`), `Tuff` (`7,938`), `Cobbled Deepslate` (`6,066`).
- **Skip for now (intentional dither holes):** Blackstone, Gravel, Stone, Cobble, Snow, Amethyst, Crying Obsidian, Glowstone, Lanterns.
- [ ] **2A. Lakebed & Ice Line (`Y = 55..64`):** Establish the broad crag footprint & 3 satellite skerries.
- [ ] **2B. Undercroft Cavern Shell (`Y = 65..83`):** Lay the cavern floor sub-base at `Y = 65` and raise the hollow spire shell (3-block wall thickness) around the `35×35` cavern.
- [ ] **2C. Spire Crown & Plateau (`Y = 84..87`):** Cap the cavern ceiling and finish the `Y = 87` plateau meeting the North bridge.
- **Result:** The entire volcanic island silhouette and `Y = 87` building platform exist! (Swiss-cheese rock look is totally fine here.)

#### Stage 3 — Tower Primary Silhouette: Plinth → Floor 3 (~7,330 blocks, 5 dark stones)
*Coords: Centered at `(120, 88, 152), Y = 88..148`*
- **Blocks to carry (5–6 types):** `Blackstone` (`3,003`), `Deepslate Tiles` (`2,234`), `Polished Blackstone` (`875`), `Deepslate Bricks` (`577`), `Polished Blackstone Bricks` (`291`), `Polished Blackstone Brick Stairs` (`346`).
- **Skip for now (intentional dither holes):** Voidstone/Voidstone Bricks, Obsidian, Arcane Stone, Walls, Chiseled, Slabs, Glowstone, Glass, Amethyst, Lanterns, Furniture.
- [ ] **3A. Plinth & Cardinal Grand Staircases (`Y = 88..91`):** Anchor the `49×49` octagonal base on the plateau.
- [ ] **3B. Floor 1 Shell & Dual NW/NE Staircases (`Y = 92..105`):** Main `31×31` hall silhouette + playable stairs to F2.
- [ ] **3C. Floor 2 Colonnade & SE Staircase (`Y = 106..120`):** `21×21` octagonal second story + stairs to Vault/F3.
- [ ] **3D. Vault & Floor 3 Arena + Crown Pillars (`Y = 121..148`):** Complete the full tower height and silhouette!
- **Result:** The **entire Wizard's Tower silhouette** is now standing on your lakefront spire and walkable from bottom to top!

---

### Act B — Dither-Fill & Playable Move-In
*Goal: Close all the dithered holes so the structure is 100% solid, then move Thaumcraft machinery in.*

#### Stage 4 — Spire & Undercroft Secondary Strata Fill (~15,000 blocks)
*Closes all rock-spire dither holes using the remaining geological layers.*
- **Blocks to carry:** `Blackstone` (~5,000), `Gravel` (`4,870`), `Stone` (`2,991`), `Cobblestone` (`2,068`), `Cobblestone Slab` (`169`), `Mossy Cobblestone` (`17`).
- [ ] Sweep bottom-to-top with Schematica Printer to plug every rock hole in the spire, skerries, and Undercroft walls.
- **Result:** Spire and Undercroft Cavern are 100% solid and naturally stratified.

#### Stage 5 — Tower & Bridge Secondary Stone Fill (~5,050 blocks)
*Closes all dark-stone gradient holes across the Bridge, Undercroft, and Tower.*
- **Blocks to carry:** `Voidstone Bricks` (`2,725`), `Voidstone` (`1,156`), `Obsidian` (`1,022`), `Tuff Bricks` (`153`).
  *(Tip: Batch-craft ~3,900 base Chisel Voidstone once, then chisel `2,725` into Voidstone Bricks.)*
- [ ] Sweep Bridge → Undercroft → Tower F1–F3 to fill in the Voidstone & Obsidian gradient bands.
- **Result:** Every wall, arch, floor, and ceiling is now solid dark stone with the full `obsidian → blackstone → voidstone → deepslate` gradient.

#### Stage 6 — Functional Thaumcraft & AE2 Move-In (Playable Base Milestone!)
*Move your actual gameplay into the solid tower before spending time on decorative trim & microblocks.*
- [ ] **Vertical Transit:** Install 2× **OpenBlocks Elevators** + AE2 vertical conduit at `(120, 91, 145)` (F1) ↔ `(120, 65, 145)` (Undercroft).
- [ ] **Floor 1 (Essentia Hall):** Place Crucible/Thaumatorium on the center dais, **56 Warded Jars** on the SE/SW galleries, SE **Advanced Alchemical Furnace**, and SW **Thaumic Energistics AE2** drives & terminal.
- [ ] **Floor 2 (Arcane Study):** Place Research Table, Arcane Worktable, and central **Energized Node** containment.
- [ ] **Vault (`Y = 121..123`):** Place the `3×3` `Block of Iron` (`9`) pyramid at `Y = 121`, live `Beacon` (`1`) at `(120, 122, 152)` (keep `(120, 123, 152)` air!), and populate the point-symmetric stabilizer grid.
- [ ] **Floor 3 (`Y = 124`):** Place the 16-pedestal **Infusion Altar**, Runic Matrix, and 4 corner Essentia Mirror / AE2 Provider plinths.

---

### Act C — Trim, Arcane Accents & Final Polish
*Goal: Layer on all specialty stonework, glowing arcane colors, permanent lighting, snow, and microblocks.*

#### Stage 7 — Architectural Trim, Arcane Stonework & Snow (~2,150 blocks)
- **Thaumcraft Stonework:** `Arcane Stone` (`743`), `Arcane Stone Brick` (`62`), `Arcane Stone Slab` (`20`) — batch-craft on the Arcane Worktable.
- **Parapets, Cornices & Slabs:** `Blackstone Wall` (`441`), `Chiseled Polished Blackstone` (`164`), `Blackstone Slab` (`71`), `Deepslate Brick Slab` (`39`), `Tuff Wall` (`2`).
- **Weathering & Interior Woodwork:** `Snow Block` (`633`, spire ledges & roofs), `Greatwood Planks` (`55`), `Bookshelf` (`30`), `Iron Bars` (`4`), `Amber Brick` (`4`), `Chisel Nether Brass` (`3`), `Crafting Table` (`1`), `Spruce Stairs` (`1`).
- [ ] Sweep Bridge → Spire → Tower to lock in all stonework trim, parapets, bookshelves, and snow dusting.

#### Stage 8 — Arcane Lighting, Glowing Accents & Stained Glass (~830 blocks)
*Replaces all temporary torches and brings the 5-color Thaumic spectrum to life!*
- **5-Color Colored Glowstone (`294` total):** Purple `112`, Cyan `73`, Blue `56`, Magenta `29`, Light Blue `24`.
- **5-Color Stained Glass Veils (`128` total):** Cyan `32`, Purple `31`, Light Blue `25`, Blue `20`, Magenta `20` *(includes the F3 center Purple beacon lens at `(120, 124, 152)` and lower floating-ring Cyan lens)*.
- **Crystal & Runic Accents (`366` total):** `Block of Amethyst` (`135`), `Runic Voidstone` (`122`: Cyan `43`, Purple `26`, `:11` `24`, `:3` `17`, `:2` `12`), `Crying Obsidian` (`102`), `chisel:futura:4` (`7`).
- **Permanent Lighting (`157` total):** `Soul Lantern` (`79`), `Lantern` (`78`) — standing on bridge posts, Undercroft sconces, and Gothic chandeliers.
- [ ] Place all glowing accents, stained-glass veils, floating-ring jewels, and lanterns, then remove temporary torches.

#### Stage 9 — Stage 2A Forge Microblocks Polish (`528` parts)
*Load `south_a_v2_stage2_microblocks.schematic` at `(68, 55, 72)` as a hand-placed hologram overlay.*
- [ ] Batch-saw all 528 parts upfront:
  - `188×` Cover Strip (2px) — Deepslate Tiles
  - `140×` Cover Strip (2px) + `12×` Cover (2px) — Polished Blackstone
  - `80×` Cover Strip (2px) — Polished Blackstone Bricks
  - `64×` Cover Strip (2px) — Obsidian
  - `60×` Cover Strip (2px) — Deepslate Bricks
  - `24×` Cover (2px) — Dark Oak Planks
  - `24×` Cover Strip (2px) — Crying Obsidian
  - `16×` Cover Strip (2px) + `16×` Panel Corner (4px) — Block of Amethyst
- [ ] Place by detail group: balcony cornices → portal pilasters/amethyst bosses/lintels → F2 obsidian lancet mullions → interior wainscoting & crown moldings → F3 pillar fluting & octagonal dais step.

---

## Part II — West Bee Train-Shed Industrial Apiary Hall (Sketch — Refine Later)

**Design Bundle:** [`west_bee_trainshed/README.md`](west_bee_trainshed/README.md) | **BOM:** [`bom.json`](west_bee_trainshed/bom.json)
**Schematica Origin:** `west_bee_trainshed.schematic` at **`(-45, 70, 114)`** (`13,495` blocks, 3 chunk bays + east viaduct).

Follows the exact same **Shape-First → Functional Move-In → Accents-Later** rhythm (ready to refine when Part I wraps up):

- **Stage B1 — Site Clearing & Floor Footprint (`Y = 70..74`):**
  - Clear the stepped-down meadow footprint (`X = -44..4, Y = 73..97, Z = 116..142` and east entry `X = 5..20, Y = 80..95, Z = 126..132`).
  - Lay the `Y = 73` subfloor conduit chase and `Y = 74` main floor using bulk `Tuff Bricks` (`3,693`) & `Deepslate Bricks` (`2,733`) (reusing your Tower stone pipelines!).
- **Stage B2 — Primary Hall Silhouette & East Viaduct (`Y = 75..88`):**
  - Raise the main brick/tuff/deepslate walls (`Bricks` `1,388`, `Polished Blackstone Bricks` `530`, `Deepslate Tile/Brick Stairs` `552`, `Deepslate Tiles` `255`) and East stepped viaduct connecting to your existing bee terrace (`Y = 87`).
  - *Skip for now:* Glass vault, brass/copper trusses, wood catwalks, Honey Vats, and lanterns.
- **Stage B3 — Sky-Safe Glass Barrel Vault (`Y = 88..96`):**
  - Glaze the continuous clear + honey-amber barrel vault (`Glass` `1,022`, `Yellow Stained Glass` `373`, `Orange Stained Glass` `72`, `Light Gray Stained Glass Panes` `396` — verified `228/228` sky-safe).
- **Stage B4 — Functional Apiary & Lab Move-In:**
  - Bay 1 (East): 8× `3×3` Forestry **Alveary** pads.
  - Bays 2–3 (Center/West): Paired **Industrial Apiary** rows + central flower-garden spine (`Grass Block` `33`, `Oak Leaves` `22`).
  - Side aisles & mezzanines: Gendustry lab, comb centrifuges, AE2 interfaces.
- **Stage B5 — Steampunk Metal Trim, Woodwork & Honey Vat Accents:**
  - Add the `x % 8 == 0` arched trusses & industrial trim: `Cut Copper` (`515`), `Chisel Nether Brass` (`479`), `Chisel Bronze Block` (`58`), `Iron Bars` (`102`), `Factory Dark Plate` (`18`), `Block of Copper` (`9`).
  - Add mezzanine woodwork (`Dark Oak` `544`, `Spruce` `228` + `72` slabs, `Oak` `168`, `Bookshelf` `18`), glowing `3×3` **Honey Vats** (`Amber Brick` `132`, `Amber Block` `12`, `Colored Glowstone Orange` `9`), and `Lanterns` (`49` hanging + `13` standing).
- **Stage B6 — Modular West Expansion Bays (As Needed):**
  - Knock out the west gable and repeat B1–B5 using `west_bee_trainshed_16b_bay.schematic` (`3,939` blocks) at `(-60, 70, 115)`, `(-76, 70, 115)`, etc.
