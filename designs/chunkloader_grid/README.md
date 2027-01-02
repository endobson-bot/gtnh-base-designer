# Underground Y=16 Dual Personal Anchor Chunkloading Grid

Online-only, zero-overlap **Railcraft Personal Anchor** chunkloading layout for two players sharing the Overworld base. Keeps the entire base loaded whenever **either** player is online, and automatically unloads everything 5 minutes after **both** players log off (burning 0 fuel while offline and staying dormant across server restarts).

## 1. Schematics & Placement

Both schematics sit at **`Y = 15..17`** — verified **100% solid rock** (cave/lava-free) across all 8 anchor pockets and 19+ blocks below the deepest existing base TileEntity (`Y = 35`). Coordinates are pre-registered in [`designs/schematics/Coordinates.json`](../schematics/Coordinates.json).

| Variant | Schematica Origin `(X, Y, Z)` | Box `(W × H × L)` | Anchor Pairs | Chunks Covered | File |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **Core (Recommended)** | **`(-9, 15, 7)`** | `51 × 3 × 99` | 6 pairs (12 anchors) | 54 (`cx=-2..3, cz=-1..7`) | [`chunkloader_core_y16.schematic`](schematics/chunkloader_core_y16.schematic) |
| **Full (+Mob Farm & East)** | **`(-9, 15, -25)`** | `99 × 3 × 131` | 8 pairs (16 anchors) | 69 (adds `(0,-2)` & `(5,4)`) | [`chunkloader_full_y16.schematic`](schematics/chunkloader_full_y16.schematic) |

Drag-and-drop copies are also in [`designs/schematics/chunkloader_grid/`](../schematics/chunkloader_grid/).

## 2. Anchor Pocket Coordinates (`Y = 16`)

At each pocket, **Player A** places the west Personal Anchor `(X-1, 16, Z)` and **Player B** places the east Personal Anchor `(X+1, 16, Z)`. A shared **Ender Chest** sits between them at `(X, 16, Z)` with 3 **EnderIO Item Conduits** on top (`Y = 17`) extracting Ender Pearls into both anchors, and a flush **Glowstone** at `(X, 15, Z)` keeps every pocket mob-proof.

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

## 3. Bill of Materials

| Item | Core (6 pairs) | Full (8 pairs) | Notes |
| :--- | :---: | :---: | :--- |
| **Railcraft Personal Anchor** (`Railcraft:machine.alpha:2`) | 12 | 16 | Half placed by each player |
| **EnderStorage Ender Chest** (`EnderStorage:enderChest:0`) | 6 | 8 | Set all to your Ender Pearl supply color code (optional if hand-fueling) |
| **EnderIO Item Conduit** (`EnderIO:blockConduitBundle:0`) | 18 | 24 | Extract (Always Active) from Ender Chest → Insert into both anchors |
| **Glowstone** (`minecraft:glowstone`) | 6 | 8 | Flush in `Y = 15` floor center |
| **Stone Bricks** (`minecraft:stonebrick`) | 48 | 64 | `3×3` pocket floor marker at `Y = 15` |

## 4. Fueling & Future Wings

- **Fuel burn rate:** Each active Personal Anchor burns **0.25 Ender Pearls / hour** (1 pearl per 4 hours). The 6-pair core burns **1.5 pearls/hr** (3.0 pearls/hr when both players are online simultaneously)—easily outproduced by a single fertilized 31/31/31 CropsNH **Enderbloom** (`3.36–5.21` direct pearls/hr).
- **Future wing anchor centers** (add later as needed):
  - West Bee Train-Shed: `(-3, 8)` → `(-40, 16, 136)`
  - NW Stone Lily Gallery & Garden: `(-3, -3)` → `(-40, 16, -40)` and `(-1, -3)` → `(-8, 16, -40)`
  - South A Thaumcraft Tower: `(6, 8)` → `(104, 16, 136)`, `(9, 8)` → `(152, 16, 136)`, `(7, 11)` → `(120, 16, 184)`

Regenerate with:
```bash
python3 designs/chunkloader_grid/build_chunkloader_grid.py
```
