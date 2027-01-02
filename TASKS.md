# GTNH Base Building & Progression — Task Tracker

**World:** GregTech: New Horizons · **Maintained by:** Eric Dobson & Antigravity · **Updated:** 2027-01-01

> Track active in-game base builds, terraforming, and GTNH progression goals here. Check off subtasks (`- [x]`) as you build, update statuses (`Not Started`, `In Progress`, `Blocked`, `Done`), and move finished milestones to **Completed Milestones** to keep the active lists scannable.

## Active Projects Overview

High-level snapshot of all active base building and progression tracks. Update the current phase and next concrete step here so it is easy to see what to work on next in a play session.

| Project | Type | Current Phase | Status | Next Concrete Step |
| --- | --- | --- | --- | --- |
| The Tower (Thaumcraft) | Base Build | Planning / Staging | In Progress | Bridge frame & shoreline staging |
| The Bees (Apiary Hall) | Base Build & Bees | Design / Prep | Not Started | Finalize hall layout & breeding targets |
| The Gardens | Base Build | Design / Prep | Not Started | Place Decorative Crop Garden & Stone Lily Gallery |
| Silverwood Biome Changing | Terraforming / Magic | Planning | Not Started | Gather Silverwood saplings & map target chunks |
| Base Chunk Loading (Y=16) | Infrastructure | Design Ready | Not Started | Craft 12–16 Personal Anchors & place Y=16 grid |
| GTNH Tech & Magic Progression | Progression | Ongoing | In Progress | Add current tier milestones & bottlenecks |

## Base Building & Terraforming Plans

Detailed checklists for each major base area. Add coordinates, material notes, or sub-tasks directly under each project.

### 1. The Tower — South A Thaumcraft Wizard's Tower

Shape-first, accents-later build across the lake (bridge, crag spire, and 3-story Thaumcraft tower). See [`designs/SURVIVAL_BUILD_ROADMAP.md`](designs/SURVIVAL_BUILD_ROADMAP.md) for the full 15-stage schematic breakdown and coordinates.

- [ ] **Prep & Staging:** Shoreline chest/drawer wall near `(120, 65, 76)` and bulk Deepslate, Tuff, and Blackstone supply
- [ ] **Act A — Silhouette:** North Gothic Bridge frame, spire underwater/undercroft/crown primary rock, and tower primary shell
- [ ] **Act B — Fill & Move-In:** Spire strata fill, bridge/tower stone fill, and functional Thaumcraft setup move-in
- [ ] **Act C — Trim & Polish:** Bridge/tower accents, arcane lights & glass, microblocks, and post-End crying obsidian

### 2. The Bees — West Bee Train-Shed & Apiary Progression

Dedicated apiary hall ([`designs/west_bee_trainshed/`](designs/west_bee_trainshed/)) for bee breeding, alveary/industrial apiary housing, and comb processing.

- [ ] Site prep & finalize West Bee Train-Shed layout and materials
- [ ] Build train-shed structural shell, lighting, and interior bays
- [ ] Set up target bee breeding lines, housing (Apiaries / Industrial Apiaries / Alvearies), and comb processing

### 3. The Gardens — Decorative Crop Garden & Stone Lily Gallery

Botanical and IC2 crop areas combining aesthetics with useful resource crops ([`designs/decorative_crop_garden/`](designs/decorative_crop_garden/) & [`designs/stone_lily_gallery/`](designs/stone_lily_gallery/)).

- [ ] Site prep and gather stone, wood, glass, and flower materials
- [ ] Build the Decorative Crop Garden and set up water/crop beds
- [ ] Build the Two-Story Stone Lily Gallery and populate Stone Lilies / botanical displays

### 4. Silverwood Biome Changing

Converting target base chunks to Magical Forest biome using Silverwood trees and pure nodes (for Thaumcraft, bees, and base aesthetics).

- [ ] Define target biome conversion footprint (which chunks around the base/tower/gardens to convert)
- [ ] Stockpile Silverwood saplings and growth acceleration (Hoe of Growth / bone meal / lamps)
- [ ] Plant and grow Silverwood trees systematically to spawn pure nodes across target chunks
- [ ] Verify biome shift and prune/landscape remaining trees & pure node logs cleanly into the base

### 5. Base Chunk Loading — Underground Y=16 Dual Personal Anchor Tunnel Grid

Online-only, zero-overlap Railcraft Personal Anchor H-grid at `Y = 16` (100% solid rock, invisible from the surface), fed by overhead **EnderIO Item Conduits** (`Y = 18`) from a central vertical riser + **OpenBlocks Elevator** shaft at `(16, 15..98, 56)`. Keeps the entire base loaded whenever either player is online and unloads 5 minutes after both log off. See [`designs/chunkloader_grid/README.md`](designs/chunkloader_grid/README.md) for full coordinates and BOM (`designs/schematics/chunkloader_grid/chunkloader_core_y16.schematic` at `(-9, 15, 7)` or `chunkloader_full_y16.schematic` at `(-9, 15, -25)`).

- [ ] **Craft & Prep:** 12 Personal Anchors (6 pairs core; or 16 for full), 344 EnderIO Item Conduits (462 full), 6 OpenBlocks Elevators, 22–33 Glowstone, 262–375 Stone Bricks
- [ ] **Dig Shaft & Hub `(16, 15..98, 56)`:** Dig `2×1` vertical shaft for OpenBlocks Elevators (`Y = 15, 33, 51, 69, 87, 98`) + vertical Item Conduit riser at `(16, 18..98, 55)`
- [ ] **Ender Pearl Supply:** Connect Enderbloom (31/31/31) pearl output into `(16, 98, 55)` set to **Extract (Always Active, Round-Robin)**
- [ ] **Dig & Place Core H-Grid (`Y = 16`):** Load `chunkloader_core_y16` at `(-9, 15, 7)`, dig the `Y = 16..18` H-tunnels, place overhead Item Conduits, and place anchor pairs at `A1..A6` (you place west anchor, friend places east anchor at each pocket)
- [ ] **Optional Add-Ons:** Branch to `A7` `(8, 16, -24)` for North Mob Farm / XP Obelisks and `A8` `(88, 16, 72)` for East House & Apiaries (`chunkloader_full_y16`)
- [ ] **Verify:** Confirm all anchors receive pearls via Round-Robin, load all 54–69 chunks, and release tickets 5 minutes after both players disconnect

## In-Game Progression & Milestones

Track GTNH tech tier goals, magic unlocks, automation lines, and resource gathering bottlenecks that support your base builds and progression.

| Goal / Milestone | Category | Priority | Status | Dependencies / Notes |
| --- | --- | --- | --- | --- |
| Add current voltage tier / next tier unlock | Tech / GT | P1 | Not Started | List key machines or multiblocks needed |
| Add Thaumcraft research & infusion goals | Magic | P2 | Not Started | Supports Tower move-in & Silverwood work |
| Bulk building material production | Resources | P1 | Not Started | Deepslate, Tuff, Blackstone, Glass, Wood |
| Power, storage & logistics upgrades | Infrastructure | P2 | Not Started | AE2 / drawers / transport between base zones |

## Backlog & Future Base Ideas

Quick scratchpad for future builds, farms, or progression goals to promote once current projects wrap up.

- [ ] Add future base zones, farms, or progression ideas here

## Completed Milestones

Move finished builds and major progression milestones here to keep the active lists focused.

| Date | Project | Milestone | Notes |
| --- | --- | --- | --- |
| 2027-01-01 | Planning | Set up GTNH Base Building & Progression tracker | Migrated into `gtnh-base-designer` as `TASKS.md` |
