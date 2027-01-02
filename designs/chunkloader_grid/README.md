# Underground Y=16 Dual Personal Anchor Tunnel Grid

Online-only, zero-overlap **Railcraft Personal Anchor** chunkloading layout for two players sharing the Overworld base, fed by a single **EnderIO Item Conduit** underground H-grid (no Ender Chests needed) and accessed via an **OpenBlocks Elevator** shaft. Keeps the entire base loaded whenever **either** player is online, and automatically unloads everything 5 minutes after **both** players log off (burning 0 fuel while offline and staying dormant across server restarts).

## 1. Schematics & Placement

The tunnel grid sits at **`Y = 15..18`** — verified **100% solid rock** (cave/lava-free) across all 8 anchor pockets and 19+ blocks below the deepest existing base TileEntity (`Y = 35`). Coordinates are pre-registered in [`designs/schematics/Coordinates.json`](../schematics/Coordinates.json).

| Variant | Schematica Origin `(X, Y, Z)` | Box `(W × H × L)` | Anchor Pairs | Chunks Covered | File |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **Core H-Grid (Recommended)** | **`(-9, 15, 7)`** | `51 × 84 × 99` | 6 pairs (12 anchors) | 54 (`cx=-2..3, cz=-1..7`) | [`chunkloader_core_y16.schematic`](schematics/chunkloader_core_y16.schematic) |
| **Full (+Mob Farm & East)** | **`(-9, 15, -25)`** | `99 × 84 × 131` | 8 pairs (16 anchors) | 69 (adds `(0,-2)` & `(5,4)`) | [`chunkloader_full_y16.schematic`](schematics/chunkloader_full_y16.schematic) |

Drag-and-drop copies are also in [`designs/schematics/chunkloader_grid/`](../schematics/chunkloader_grid/).

## 2. Tunnel Grid, Vertical Conduit Riser & Elevator Shaft

- **Walkable H-Grid (`Y = 15..18`):**
  - **West Spine (`X = -8`):** straight tunnel from `Z = 8` (`A1`) → `Z = 56` (`A3`) → `Z = 104` (`A5`)
  - **East Spine (`X = 40`):** straight tunnel from `Z = 8` (`A2`) → `Z = 56` (`A4`) → `Z = 104` (`A6`)
  - **Cross-Tunnel (`Z = 56`):** straight tunnel from `X = -8` (`A3`) → `X = 16` (**Central Hub**) → `X = 40` (`A4`)
  - *(Full variant also adds straight branches to `A7` North Mob Farm and `A8` East House.)*
  - **Cross-section:** `Y = 15` Stone Brick floor (flush Glowstone every 12 blocks — 100% mob-proof), `Y = 16..17` clear 2-tall walkway, `Y = 18` overhead **EnderIO Item Conduit** (walk right underneath it!).
- **Central Hub & Vertical Shaft at `(16, 15..98, 56)` (chunk `(1, 3)`):**
  - **OpenBlocks Elevator Shaft** at `(16, Y, 56)` with 6 stops at **`Y = 15, 33, 51, 69, 87, 98`** (max step `18 ≤ 20`, matching GTNH's `OpenBlocks.cfg` `searchDistance = 20` and `maxPassThrough = 4`). Keep the `1×1` shaft open air between stops.
  - **Vertical EnderIO Item Conduit Riser** right beside the elevator at **`(16, 18..98, 55)`** — connect your Ender Pearl supply (chest, drawer, or AE2 interface) at **`(16, 98, 55)`** set to **Extract (Always Active, Round-Robin)** so every anchor stays evenly topped off.

## 3. Anchor Pocket Coordinates (`Y = 16`)

At each pocket, **Player A** places the west Personal Anchor `(X-1, 16, Z)` and **Player B** places the east Personal Anchor `(X+1, 16, Z)`. The center `(X, 16..17, Z)` stays open so you walk right through, while two EnderIO Item Conduit drops at `Y = 17` feed the top of both anchors from the `Y = 18` overhead spine.

| Spot | Chunk `(cx, cz)` | Pocket Center `(X, Y, Z)` | Player A Anchor | Player B Anchor | Primary Zone |
| :---: | :---: | :---: | :---: | :---: | :--- |
| **A1** | `(-1, 0)` | `(-8, 16, 8)` | `(-9, 16, 8)` | `(-7, 16, 8)` | NW CropsNH |
| **A2** | `(2, 0)` | `(40, 16, 8)` | `(39, 16, 8)` | `(41, 16, 8)` | NE CropsNH & Trees |
| **A3** | `(-1, 3)` | `(-8, 16, 56)` | `(-9, 16, 56)` | `(-7, 16, 56)` | West Factory & Thaumcraft |
| **A4** | `(2, 3)` | `(40, 16, 56)` | `(39, 16, 56)` | `(41, 16, 56)` | East Factory & Smeltery |
| **A5** | `(-1, 6)` | `(-8, 16, 104)` | `(-9, 16, 104)` | `(-7, 16, 104)` | SW Factory & Solars |
| **A6** | `(2, 6)` | `(40, 16, 104)` | `(39, 16, 104)` | `(41, 16, 104)` | SE Tanks & Alvearies |
| *A7* | *(0, -2)* | *(8, 16, -24)* | *(7, 16, -24)* | *(9, 16, -24)* | *Full only: Mob Farm / XP Obelisks* |
| *A8* | *(5, 4)* | *(88, 16, 72)* | *(87, 16, 72)* | *(89, 16, 72)* | *Full only: East House & Apiaries* |

## 4. Bill of Materials

| Item | Core (6 pairs) | Full (8 pairs) | Notes |
| :--- | :---: | :---: | :--- |
| **Railcraft Personal Anchor** (`Railcraft:machine.alpha:2`) | 12 | 16 | Half placed by each player |
| **EnderIO Item Conduit** (`EnderIO:blockConduitBundle:0`) | 344 | 462 | Overhead H-grid + drops + 81-block vertical riser |
| **OpenBlocks Elevator** (`OpenBlocks:elevator:0`) | 6 | 6 | Stops at `Y = 15, 33, 51, 69, 87, 98` |
| **Glowstone** (`minecraft:glowstone`) | 22 | 33 | Flush in `Y = 15` floor every 12 blocks + pocket centers |
| **Stone Bricks** (`minecraft:stonebrick`) | 262 | 375 | `Y = 15` walkway & `3×3` pocket pads (optional if you prefer natural stone) |

## 5. Fueling & Future Wings

- **Fuel burn rate:** Each active Personal Anchor burns **0.25 Ender Pearls / hour** (1 pearl per 4 hours). The 6-pair core burns **1.5 pearls/hr** (3.0 pearls/hr when both players are online simultaneously)—easily outproduced by a single fertilized 31/31/31 CropsNH **Enderbloom** (`3.36–5.21` direct pearls/hr).
- **Future wing expansions** (just extend any tunnel end at `Y = 16` and continue the `Y = 18` Item Conduit):
  - West Bee Train-Shed: `(-3, 8)` → `(-40, 16, 136)` (branch SW from `A5`)
  - NW Stone Lily Gallery & Garden: `(-3, -3)` → `(-40, 16, -40)` and `(-1, -3)` → `(-8, 16, -40)` (extend north from `A1`)
  - South A Thaumcraft Tower: `(6, 8)` → `(104, 16, 136)`, `(9, 8)` → `(152, 16, 136)`, `(7, 11)` → `(120, 16, 184)` (branch SE from `A6`)

Regenerate with:
```bash
python3 designs/chunkloader_grid/build_chunkloader_grid.py
```
