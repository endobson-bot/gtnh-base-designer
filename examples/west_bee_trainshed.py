"""Stepped-Down Meadow Steampunk Train-Shed Industrial Apiary Hall (Option 2).

Designed to extend WEST (-X) from the existing GTNH bee terrace:
  - Existing bee terrace : world X = 20..34, Z = 114..122, floor Y = 87
  - Main base south wall : world Z = 113 (sky 100% unobstructed from Z >= 114)
  - Train-Shed footprint :
      * 3 chunk-aligned modular bays (48 blocks long): world X = -44 .. +4 (local x = 0..48)
      * East Stepped Entry Gallery (connects to current bees): world X = +5 .. +20 (local x = 49..64)
      * North-South width: 29 blocks, world Z = 115 .. 143 (local z = 0..28)
      * Main Apiary Floor: world Y = 74 (local y = 4, with local y = 0..3 foundation & subfloor chase)
      * Mezzanine Catwalk: world Y = 81 (local y = 11)
      * Glass Barrel-Vault Apex: world Y = 97 (local y = 27)

Sky-visibility engineering (verified against GTNH ForestryMC source):
  - Every hive pad in the North Hive Bank (local z = 8..10) and South Hive Bank (local z = 18..20)
    within each 7-block sub-bay (x % 8 in 1..7) has 100% unobstructed sky access through
    lightOpacity==0 clear/honey-amber stained glass.
  - All solid brass/copper arched roof trusses sit strictly on x % 8 == 0 (aligned over
    cross-walkways and bay dividers) — zero solid blocks above any hive!
  - All non-sky machinery (Gendustry, centrifuges, honey vats, AE2) sits neatly in the
    North & South brick side-aisles and upper mezzanines.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "dsl"))

from mc_dsl import Build  # noqa: E402

# World placement anchor (local (0, 0, 0) -> world (ORIGIN_X, ORIGIN_Y, ORIGIN_Z))
ORIGIN_X = -44
ORIGIN_Y = 70   # Main floor at local y = 4 -> world Y = 74; foundation down to Y = 70
ORIGIN_Z = 115  # Clears main base south wall at Z = 113; south wall at Z = 143

FLOOR_Y = 4      # world Y = 74 (walkable main floor)
CHASE_Y = 3      # world Y = 73 (1-block subfloor conduit/pipe chase)
MEZZ_Y = 11      # world Y = 81 (mezzanine catwalk & East overlook balcony)
EAVE_Y = 17      # world Y = 87 (matches existing bee terrace Y = 87!)
VAULT_BASE_Y = 18  # spring line of central glass barrel vault (world Y = 88)
VAULT_APEX_Y = 26  # apex of central glass barrel vault (world Y = 96)

NUM_BAYS = 3
BAY_LEN = 16
HALL_LEN = NUM_BAYS * BAY_LEN  # 48 (x = 0..48 inclusive -> 49 blocks with end trusses)
HALL_W = 29                    # z = 0..28 inclusive (center z = 14)
Z_CENTER = 14

# Nave bounds (glass barrel vault spans z = 7..21, width = 15)
NAVE_Z1 = 7
NAVE_Z2 = 21

# Hive bank Z ranges (each 3 blocks deep: fits 3x3 Alvearies or paired Industrial Apiaries)
NORTH_HIVE_Z = (8, 10)
SOUTH_HIVE_Z = (18, 20)

# Blocks that have lightOpacity == 0 in Minecraft 1.7.10 (bees see sky right through them)
SKY_TRANSPARENT_BLOCKS = {
    "glass",
    "glass_pane",
    "yellow_stained_glass",
    "yellow_stained_glass_pane",
    "orange_stained_glass",
    "orange_stained_glass_pane",
    "white_stained_glass",
    "white_stained_glass_pane",
    "light_gray_stained_glass",
    "light_gray_stained_glass_pane",
    "glowstone",
    "color_glowstone_orange",
    "color_glowstone_yellow",
    "chisel_glowstone_ornate",
    "torch",
    "carpet_yellow",
    "carpet_orange",
}


def make_palette() -> Dict[str, str]:
    return {
        # 60% Primary masonry (warm red brick + dark slate plinth/roof)
        "brick": "bricks",
        "plinth": "deepslate_bricks",
        "plinth_alt": "tuff_bricks",
        "roof_slate": "deepslate_tiles",
        "floor_main": "polished_blackstone_bricks",
        "floor_aisle": "tuff_bricks",
        "floor_trim": "cut_copper",
        "floor_hive": "spruce_planks",
        "mezz_floor": "dark_oak_planks",
        # 30% Structural brass/copper/dark-slate frame
        "brass": "chisel_nether_brass",
        "bronze": "chisel_bronze",
        "copper": "cut_copper",
        "copper_raw": "copper_block",
        "copper_patina": "oxidized_copper",
        "frame_dark": "deepslate_bricks",
        "railing": "iron_bars",
        # 10% Glazing, honey-amber accents, warm lighting
        "glass_clear": "glass",
        "glass_pane": "light_gray_stained_glass_pane",
        "glass_honey": "yellow_stained_glass",
        "glass_amber": "orange_stained_glass",
        "amber_block": "tc_amber_block",
        "amber_brick": "tc_amber_brick",
        "glow_honey": "color_glowstone_orange",
        "glow_warm": "color_glowstone_yellow",
        "lantern": "lantern",
        "lantern_hang": "lantern_hanging",
        "planter_soil": "grass",
        "planter_curb": "dark_oak_planks",
        "wood_trim": "spruce_log_y",
    }


def _vault_y_for_z(z: int) -> int:
    """Elliptical barrel-vault height profile across nave z = 7..21 (center z = 14)."""
    dz = abs(z - Z_CENTER)
    radius_z = 7.0
    radius_y = float(VAULT_APEX_Y - VAULT_BASE_Y)  # 8.0
    t = min(1.0, dz / radius_z)
    return VAULT_BASE_Y + int(round(radius_y * math.sqrt(max(0.0, 1.0 - t * t))))


def _is_truss_x(x: int) -> bool:
    """Brass arched roof trusses sit strictly on x % 8 == 0 (never above hive pads)."""
    return (x % 8) == 0


def build_single_bay(b: Build, x0: int, bay_idx: int, *, include_west_truss: bool = True) -> None:
    """Build one modular 16-block-long Train-Shed bay spanning x0 .. x0+16."""
    x1 = x0 + BAY_LEN

    # ------------------------------------------------------------------
    # 1. Foundation Plinth, Subfloor Conduit Chase & Main Floor (y=0..4)
    # ------------------------------------------------------------------
    for x in range(x0, x1 + 1):
        for z in range(0, HALL_W):
            # Solid perimeter foundation down to y=0
            if z in (0, 1, HALL_W - 2, HALL_W - 1) or _is_truss_x(x):
                b.fill(x, 0, z, x, CHASE_Y, z, "@plinth")
            else:
                # Subfloor slab at y=2 leaving y=3 open as 1-block conduit/cable chase!
                b.set(x, 0, z, "@plinth_alt")
                b.set(x, 1, z, "@plinth_alt")
                b.set(x, 2, z, "@plinth_alt")
                b.set(x, CHASE_Y, z, None)

            # Main Floor (y = FLOOR_Y)
            if z in (0, HALL_W - 1):
                b.set(x, FLOOR_Y, z, "@plinth")
            elif z in (1, 2, 3, 4, 5, 6, 22, 23, 24, 25, 26, 27):
                # Side aisles (calm dark slate border + tuff tile center)
                b.set(x, FLOOR_Y, z, "@floor_main" if (z in (1, 6, 22, 27) or _is_truss_x(x)) else "@floor_aisle")
            elif z in (NAVE_Z1, NAVE_Z2):
                # Copper-trimmed nave border runner
                b.set(x, FLOOR_Y, z, "@floor_trim" if not _is_truss_x(x) else "@brass")
            elif (NORTH_HIVE_Z[0] <= z <= NORTH_HIVE_Z[1]) or (SOUTH_HIVE_Z[0] <= z <= SOUTH_HIVE_Z[1]):
                # Hive bank floor: cross-aisle paving at x%8==0, warm spruce deck under hives
                if _is_truss_x(x):
                    b.set(x, FLOOR_Y, z, "@floor_trim")
                else:
                    b.set(x, FLOOR_Y, z, "@floor_hive")
            elif z in (11, 12, 16, 17):
                # Twin nave walkways flanking central flower spine (calm framed stone with truss cross-stripes)
                b.set(x, FLOOR_Y, z, "@floor_main" if (_is_truss_x(x) or z in (11, 17)) else "@floor_aisle")
            else:
                # Central flower garden spine (z = 13..15)
                b.set(x, FLOOR_Y, z, "@floor_trim" if _is_truss_x(x) else "@floor_main")

    # ------------------------------------------------------------------
    # 2. Outer Brick Walls (North z=0, South z=28) with 3-Depth Relief
    # ------------------------------------------------------------------
    for side_z, inward in ((0, 1), (HALL_W - 1, -1)):
        for x in range(x0, x1 + 1):
            is_major_pier = (x % 16 == 0)
            is_minor_pier = (x % 8 == 0) and not is_major_pier
            if is_major_pier:
                # Proud dark-slate & brass structural buttress pilaster
                b.fill(x, FLOOR_Y, side_z, x, FLOOR_Y + 2, side_z, "@plinth")
                b.fill(x, FLOOR_Y + 3, side_z, x, MEZZ_Y - 1, side_z, "@frame_dark")
                b.set(x, MEZZ_Y, side_z, "@brass")
                b.fill(x, MEZZ_Y + 1, side_z, x, EAVE_Y - 2, side_z, "@frame_dark")
                b.set(x, EAVE_Y - 1, side_z, "@copper")
                b.set(x, EAVE_Y, side_z, "@brass")
                # Exterior buttress projection (depth layer +1)
                out_z = side_z - inward
                b.fill(x, 0, out_z, x, FLOOR_Y + 2, out_z, "@plinth")
                b.fill(x, FLOOR_Y + 3, out_z, x, MEZZ_Y, out_z, "@frame_dark")
                b.place_stair(x, MEZZ_Y + 1, out_z, "deepslate_brick", "s" if side_z == 0 else "n")
            elif is_minor_pier:
                # Mid-bay brick + brass accent pilaster
                b.fill(x, FLOOR_Y, side_z, x, FLOOR_Y + 1, side_z, "@plinth")
                b.fill(x, FLOOR_Y + 2, side_z, x, MEZZ_Y - 1, side_z, "@brick")
                b.set(x, MEZZ_Y, side_z, "@brass")
                b.fill(x, MEZZ_Y + 1, side_z, x, EAVE_Y - 1, side_z, "@brick")
                b.set(x, EAVE_Y, side_z, "@brass")
            else:
                # Recessed brick bay with tall arched ground & mezzanine factory windows
                dx = x % 8  # 1..7
                # Base plinth & dado
                b.fill(x, FLOOR_Y, side_z, x, FLOOR_Y + 1, side_z, "@plinth")
                b.set(x, FLOOR_Y + 2, side_z, "@brick")
                # Ground-floor arched window at dx in 2..6
                if dx in (2, 3, 4, 5, 6):
                    win_top = MEZZ_Y - 2 if dx in (3, 4, 5) else MEZZ_Y - 3
                    b.fill(x, FLOOR_Y + 3, side_z, x, win_top, side_z, "@glass_pane")
                    if win_top + 1 <= MEZZ_Y - 1:
                        b.fill(x, win_top + 1, side_z, x, MEZZ_Y - 1, side_z, "@brick")
                else:
                    b.fill(x, FLOOR_Y + 3, side_z, x, MEZZ_Y - 1, side_z, "@brick")
                # Brass belt course at mezzanine level
                b.set(x, MEZZ_Y, side_z, "@copper")
                # Mezzanine arched factory window at dx in 2..6
                b.set(x, MEZZ_Y + 1, side_z, "@brick")
                if dx in (2, 3, 4, 5, 6):
                    win_top2 = EAVE_Y - 2 if dx in (3, 4, 5) else EAVE_Y - 3
                    b.fill(x, MEZZ_Y + 2, side_z, x, win_top2, side_z, "@glass_pane")
                    if win_top2 + 1 <= EAVE_Y - 1:
                        b.fill(x, win_top2 + 1, side_z, x, EAVE_Y - 1, side_z, "@brick")
                else:
                    b.fill(x, MEZZ_Y + 2, side_z, x, EAVE_Y - 1, side_z, "@brick")
                # Top cornice
                b.set(x, EAVE_Y, side_z, "@plinth")

    # ------------------------------------------------------------------
    # 3. Side-Aisle Lean-To Dark-Slate Roofs (z=0..6 and z=22..28)
    # ------------------------------------------------------------------
    for x in range(x0, x1 + 1):
        # North lean-to roof rising from z=-1 (overhang) up to z=6 (nave clerestory wall)
        # Slope: 1 block up every 2 blocks inward -> y = EAVE_Y at z=-1,0 up to EAVE_Y+3 at z=6
        for step, (nz, sz) in enumerate(((0, 28), (1, 27), (2, 26), (3, 25), (4, 24), (5, 23), (6, 22))):
            ry = EAVE_Y + (step // 2)
            mat = "@brass" if _is_truss_x(x) else "@roof_slate"
            if step % 2 == 0 and not _is_truss_x(x):
                b.place_stair(x, ry + 1, nz, "deepslate_tile", "s")
                b.place_stair(x, ry + 1, sz, "deepslate_tile", "n")
                b.set(x, ry, nz, "@brick" if nz > 0 else "@plinth")
                b.set(x, ry, sz, "@brick" if sz < 28 else "@plinth")
            else:
                b.set(x, ry + 1, nz, mat)
                b.set(x, ry + 1, sz, mat)
        # Roof eave overhang (+1 outside walls)
        b.place_stair(x, EAVE_Y, -1, "deepslate_tile", "s")
        b.place_stair(x, EAVE_Y, HALL_W, "deepslate_tile", "n")

    # ------------------------------------------------------------------
    # 4. Mezzanine Catwalks (y = MEZZ_Y, z = 1..6 and z = 22..27)
    # ------------------------------------------------------------------
    for x in range(x0, x1 + 1):
        for mz in (1, 2, 3, 4, 5):
            b.set(x, MEZZ_Y, mz, "@mezz_floor")
            b.set(x, MEZZ_Y, HALL_W - 1 - mz, "@mezz_floor")
        # Brass fascia beam along nave edge (z=6 and z=22) — strictly OUTSIDE nave z=7..21!
        b.set(x, MEZZ_Y, 6, "@brass")
        b.set(x, MEZZ_Y, 22, "@brass")
        # Iron-bar railings with brass posts at truss lines
        if _is_truss_x(x):
            b.set(x, MEZZ_Y + 1, 6, "@brass")
            b.set(x, MEZZ_Y + 1, 22, "@brass")
        else:
            b.set(x, MEZZ_Y + 1, 6, "@railing")
            b.set(x, MEZZ_Y + 1, 22, "@railing")

    # ------------------------------------------------------------------
    # 5. Nave Arcade Columns & Upper Clerestory Wall (z=6 and z=22)
    # ------------------------------------------------------------------
    for x in range(x0, x1 + 1):
        if _is_truss_x(x):
            if x == x0 and not include_west_truss:
                continue
            # Full-height nave structural column (deepslate + brass bands) at z=6 and z=22
            for cz in (6, 22):
                b.fill(x, FLOOR_Y, cz, x, FLOOR_Y + 1, cz, "@plinth")
                b.fill(x, FLOOR_Y + 2, cz, x, MEZZ_Y - 1, cz, "@frame_dark")
                b.set(x, MEZZ_Y, cz, "@brass")
                b.fill(x, MEZZ_Y + 1, cz, x, VAULT_BASE_Y - 1, cz, "@frame_dark")
                b.set(x, VAULT_BASE_Y, cz, "@brass")
                # Hanging lanterns under mezzanine & truss spring line (strictly at z=6/22, never over hives)
                b.set(x, MEZZ_Y - 1, cz + (1 if cz == 6 else -1), "@lantern_hang")
                # Victorian brass/deepslate corbel brackets flanking column along X (strictly at z=6/22)
                for dx_b, face in ((-1, "e"), (1, "w")):
                    bx = x + dx_b
                    if x0 < bx < x1:
                        b.place_stair(bx, MEZZ_Y - 1, cz, "deepslate_brick", face, upside_down=True)
                        b.place_stair(bx, VAULT_BASE_Y - 1, cz, "deepslate_brick", face, upside_down=True)
        else:
            # Clerestory ribbon window between lean-to roof (y=20) and barrel vault base (y=18..20)
            # Keep z=6 and z=22 open from MEZZ_Y+2..EAVE_Y+1 so mezzanine overlooks the nave!
            b.set(x, VAULT_BASE_Y, 6, "@copper")
            b.set(x, VAULT_BASE_Y, 22, "@copper")

    # ------------------------------------------------------------------
    # 6. Soaring Glass Barrel-Vault Roof (z = 7..21, 100% SKY-SAFE!)
    # ------------------------------------------------------------------
    for x in range(x0, x1 + 1):
        if x == x0 and not include_west_truss:
            continue
        is_truss = _is_truss_x(x)
        for z in range(NAVE_Z1, NAVE_Z2 + 1):
            vy = _vault_y_for_z(z)
            # Connect adjacent vertical steps cleanly so there are no diagonal gaps in the barrel vault
            vy_prev = _vault_y_for_z(max(NAVE_Z1, z - 1))
            vy_next = _vault_y_for_z(min(NAVE_Z2, z + 1))
            y_lo = min(vy, vy_prev, vy_next)
            y_lo = max(VAULT_BASE_Y, min(vy, y_lo + 1)) if vy > y_lo else vy

            for y in range(y_lo, vy + 1):
                if is_truss:
                    # Bold brass & copper arched truss strictly on x % 8 == 0!
                    if y == vy:
                        b.set(x, y, z, "@brass" if (z % 2 == 0) else "@copper")
                    else:
                        b.set(x, y, z, "@bronze")
                else:
                    # 100% lightOpacity==0 glass vault! Clear crystal glass with warm honey-amber bands
                    dx = x % 8
                    if z == Z_CENTER or dx == 4:
                        b.set(x, y, z, "@glass_honey")
                    elif abs(z - Z_CENTER) == 4:
                        b.set(x, y, z, "@glass_amber")
                    else:
                        b.set(x, y, z, "@glass_clear")

        # Hanging brass chandelier ONLY along center spine z = 14 on truss lines (never over hives!)
        if is_truss:
            b.set(x, VAULT_APEX_Y - 1, Z_CENTER, "@railing")
            b.set(x, VAULT_APEX_Y - 2, Z_CENTER, "@railing")
            b.set(x, VAULT_APEX_Y - 3, Z_CENTER, "@brass")
            b.set(x, VAULT_APEX_Y - 4, Z_CENTER, "@lantern_hang")

    # ------------------------------------------------------------------
    # 7. Interior Functional Details (Sky-Safe Hives, Flower Spine, Honey Vats)
    # ------------------------------------------------------------------
    # 7a. Central Raised Flower Planters (z = 13..15) in each 7-block sub-bay
    for sub_x0 in (x0 + 1, x0 + 9):
        sub_x1 = sub_x0 + 6
        # Curb border
        for x in range(sub_x0, sub_x1 + 1):
            b.set(x, FLOOR_Y + 1, 13, "@planter_curb")
            b.set(x, FLOOR_Y + 1, 15, "@planter_curb")
            if x in (sub_x0, sub_x1):
                b.set(x, FLOOR_Y + 1, 14, "@planter_curb")
                b.set(x, FLOOR_Y + 2, 14, "@lantern")
            else:
                b.set(x, FLOOR_Y + 1, 14, "@planter_soil")
                # Lush flowering hedge/herb placeholder on grass (swap for Forestry/BoP flowers in-game)
                if x % 2 == 0:
                    b.set(x, FLOOR_Y + 2, 14, "oak_leaves")

        # 7b. Placeholder Bee Hive Banks (North z=8..10, South z=18..20)
        # Visualized as warm oak/spruce/amber Alveary & Industrial Apiary stations
        for bank_z0, bank_z1 in (NORTH_HIVE_Z, SOUTH_HIVE_Z):
            if bay_idx == 0:
                # Bay 1 (East): 3x3 Alveary pedestals (2 per sub-bay per side = 8 Alvearies in Bay 1!)
                for ax in (sub_x0 + 1, sub_x0 + 5):
                    # 3x3 alveary footprint: x in ax-1..ax+1, z in bank_z0..bank_z1, height 3
                    b.fill(ax - 1, FLOOR_Y + 1, bank_z0, ax + 1, FLOOR_Y + 3, bank_z1, "oak_planks")
                    # Decorative golden honey band on middle layer
                    for dx_a in (-1, 0, 1):
                        for dz_a in (0, 2):
                            b.set(ax + dx_a, FLOOR_Y + 2, bank_z0 + dz_a, "@amber_brick")
                    # Wooden slab cap on top (Forestry Alveary requires wood slabs on top!)
                    for dx_a in (-1, 0, 1):
                        for dz_a in (0, 1, 2):
                            b.place_slab(ax + dx_a, FLOOR_Y + 4, bank_z0 + dz_a, "spruce")
            else:
                # Bays 2 & 3: Industrial Apiary rows (paired rows with center copper conduit channel)
                for x in range(sub_x0, sub_x1 + 1):
                    if x == sub_x0 + 3:
                        # Mini flower pot + warm lamp in the middle of the row
                        b.set(x, FLOOR_Y + 1, bank_z0 + 1, "@planter_soil")
                        b.set(x, FLOOR_Y + 2, bank_z0 + 1, "oak_leaves")
                    else:
                        # Paired Industrial Apiaries on outer edges of bank (100% sky clear!)
                        b.set(x, FLOOR_Y + 1, bank_z0, "@amber_brick")
                        b.set(x, FLOOR_Y + 1, bank_z1, "@amber_brick")
                        # Center recessed cable/pipe duct
                        b.set(x, FLOOR_Y + 1, bank_z0 + 1, "@copper")

    # 7c. Glowing Honey Vats in South Side-Aisle (z = 24..26, ground floor -> through mezzanine!)
    vat_x = x0 + 8
    # Place 1 grand glowing cylindrical Honey Vat per bay centered at x = x0+4, z = 25 (off truss!)
    vx, vz = x0 + 4, 25
    for y in range(FLOOR_Y + 1, MEZZ_Y + 4):
        is_cap = (y in (FLOOR_Y + 1, MEZZ_Y + 3))
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                if abs(dx) == 1 and abs(dz) == 1:
                    continue  # octagonal cross-section
                if is_cap:
                    b.set(vx + dx, y, vz + dz, "@copper")
                elif dx == 0 and dz == 0:
                    b.set(vx + dx, y, vz + dz, "@glow_honey" if y % 2 == 0 else "@amber_block")
                else:
                    b.set(vx + dx, y, vz + dz, "@glass_honey")
    # Decorative copper overhead pipe from Honey Vat into wall
    b.fill(vx, MEZZ_Y + 4, vz, vx, MEZZ_Y + 4, 27, "@copper_raw")

    # 7d. North Side-Aisle Gendustry Lab Benches & Copper Pipework (z = 2..4)
    for x in range(x0 + 2, x0 + 15):
        if x % 8 == 0:
            continue
        if x % 2 == 0:
            # Machine workbench row along North wall (z = 2)
            b.set(x, FLOOR_Y + 1, 2, "chisel_factory_dark")
            b.set(x, MEZZ_Y + 1, 2, "@bronze")
        else:
            b.set(x, FLOOR_Y + 1, 2, "@copper")
            b.set(x, MEZZ_Y + 1, 2, "bookshelf")
    # Warm ground-floor & mezzanine side-aisle lighting (prevents any dark corners)
    for lx in (x0 + 4, x0 + 12):
        b.set(lx, MEZZ_Y - 1, 3, "@lantern_hang")
        b.set(lx, EAVE_Y, 3, "@lantern_hang")
        b.set(lx, MEZZ_Y - 1, 25, "@lantern_hang")
        b.set(lx, EAVE_Y, 25, "@lantern_hang")


def build_west_expansion_gable(b: Build) -> None:
    """Build the finished West Gable (x = 0) with a grand arched knock-out glass window.

    When expanding west with Bay 4 (x = -16..0), simply remove the glass infill inside the arch!
    """
    x = 0
    # Side-aisle gable brick walls (z = 0..6 and z = 22..28)
    for z in list(range(1, 6)) + list(range(23, 28)):
        step = z if z < 7 else (HALL_W - 1 - z)
        ry = EAVE_Y + (step // 2)
        b.fill(x, FLOOR_Y + 1, z, x, ry, z, "@brick")
        # Small arched side-aisle windows
        if z in (3, 25):
            b.fill(x, FLOOR_Y + 3, z, x, MEZZ_Y - 2, z, "@glass_pane")
            b.fill(x, MEZZ_Y + 2, z, x, EAVE_Y - 2, z, "@glass_pane")
        b.set(x, MEZZ_Y, z, "@brass")

    # Grand Nave Arched Glass Gable (z = 7..21) — clear & amber glass framed in brass
    for z in range(NAVE_Z1, NAVE_Z2 + 1):
        vy = _vault_y_for_z(z)
        # Low brick wainscot curb except center double-doorway (z = 13..15)
        if z not in (13, 14, 15):
            b.fill(x, FLOOR_Y + 1, z, x, FLOOR_Y + 2, z, "@plinth")
            y_start = FLOOR_Y + 3
        else:
            # Tall arched exit doorway opening west (future expansion promenade!)
            y_start = FLOOR_Y + 6
            b.set(x, FLOOR_Y + 5, 13, "@brass")
            b.set(x, FLOOR_Y + 5, 15, "@brass")
            b.set(x, FLOOR_Y + 6, 14, "@brass")

        for y in range(y_start, vy):
            if y == MEZZ_Y or z in (10, 18):
                b.set(x, y, z, "@brass")
            elif (y + z) % 4 == 0:
                b.set(x, y, z, "@glass_honey")
            else:
                b.set(x, y, z, "@glass_clear")

    # Proud 1-block 3D gable arch overhang & flanking portal pilasters at x = -1
    for z in range(NAVE_Z1, NAVE_Z2 + 1):
        vy = _vault_y_for_z(z)
        b.set(-1, vy, z, "@roof_slate" if (z % 2 == 0) else "@brass")
    for z in (6, 22):
        b.fill(-1, 0, z, -1, FLOOR_Y + 2, z, "@plinth")
        b.fill(-1, FLOOR_Y + 3, z, -1, VAULT_BASE_Y - 1, z, "@frame_dark")
        b.set(-1, MEZZ_Y, z, "@brass")
        b.set(-1, VAULT_BASE_Y, z, "@brass")
    # Portal canopy lanterns flanking West double-doorway
    b.set(-1, FLOOR_Y + 5, 12, "@lantern_hang")
    b.set(-1, FLOOR_Y + 5, 16, "@lantern_hang")


def build_east_overlook_and_entry_gallery(b: Build) -> None:
    """Build the East Overlook Balcony (x = 45..48, y = MEZZ_Y), twin staircases down to
    FLOOR_Y, and the Stepped-Down Covered Entry Gallery (x = 49..64) ascending smoothly from
    MEZZ_Y (world Y = 81) up to the existing bee terrace (world Y = 87, x = 64)!
    """
    x_east = HALL_LEN  # 48

    # 1. East End Wall (x = 48) with grand arched glass rose/clerestory above Mezzanine
    for z in list(range(1, 6)) + list(range(23, 28)):
        step = z if z < 7 else (HALL_W - 1 - z)
        ry = EAVE_Y + (step // 2)
        b.fill(x_east, FLOOR_Y + 1, z, x_east, ry, z, "@brick")
        b.set(x_east, MEZZ_Y, z, "@brass")

    for z in range(NAVE_Z1, NAVE_Z2 + 1):
        vy = _vault_y_for_z(z)
        # Solid brick lower wall below East Overlook Balcony (y = FLOOR_Y+1 .. MEZZ_Y)
        b.fill(x_east, FLOOR_Y + 1, z, x_east, MEZZ_Y, z, "@brick")
        b.set(x_east, MEZZ_Y, z, "@brass")
        # Open grand arched entry portal from East Gallery at z = 12..16, y = MEZZ_Y+1..MEZZ_Y+5
        for y in range(MEZZ_Y + 1, vy):
            if 12 <= z <= 16 and y <= MEZZ_Y + 5:
                if (z in (12, 16) and y == MEZZ_Y + 5):
                    b.set(x_east, y, z, "@brass")
                else:
                    b.set(x_east, y, z, None)
            elif z in (11, 17):
                b.set(x_east, y, z, "@brass")
            elif (y + z) % 3 == 0:
                b.set(x_east, y, z, "@glass_honey")
            else:
                b.set(x_east, y, z, "@glass_clear")

    # 2. East Overlook Balcony (x = 45..47, z = 6..22, y = MEZZ_Y) + Twin Staircases to FLOOR_Y
    # Note: Overlook sits inside the East entry zone (x = 45..47), so clear Bay 1's easternmost hives
    # under x = 45..47 (keeping all hives strictly in sky-clear x = 1..44!).
    for x in range(44, 48):
        for z in range(7, 22):
            b.clear(x, FLOOR_Y + 1, z, x, MEZZ_Y - 1, z)
            b.set(x, FLOOR_Y, z, "@floor_main" if (x + z) % 2 == 0 else "@floor_aisle")
    for x in range(45, 48):
        for z in range(7, 22):
            b.set(x, MEZZ_Y, z, "@mezz_floor")
            if x == 45:
                b.set(x, MEZZ_Y, z, "@brass")
                if z not in (8, 9, 19, 20):  # Leave openings for twin staircases!
                    b.set(x, MEZZ_Y + 1, z, "@railing" if z not in (11, 14, 17) else "@brass")
        # Lanterns on balcony posts
        b.set(45, MEZZ_Y + 2, 11, "@lantern")
        b.set(45, MEZZ_Y + 2, 17, "@lantern")

    # Twin Grand Staircases descending West from East Overlook (y = MEZZ_Y=11 -> FLOOR_Y=4)
    # Placed in the North & South side-aisle transitions (z = 4..5 and z = 23..24) so they
    # NEVER block a single sky column in the central hive nave!
    for step in range(MEZZ_Y - FLOOR_Y):  # 7 steps: y = 11 down to 5
        sx = 44 - step  # x = 44 down to 38
        sy = MEZZ_Y - step
        for sz in (4, 5, 23, 24):
            b.clear(sx, sy, sz, sx, MEZZ_Y + 2, sz)
            b.set(sx, sy - 1, sz, "@plinth")
            b.place_stair(sx, sy, sz, "deepslate_brick", "e")

    # 3. Twin Steaming Brick Chimneys on the East Factory Shoulder (x = 47..48, z = 1..3 and z = 25..27)
    for cz in (2, 26):
        b.fill(47, EAVE_Y + 1, cz - 1, 49, VAULT_APEX_Y + 3, cz + 1, "@brick")
        b.clear(48, EAVE_Y + 1, cz, 48, VAULT_APEX_Y + 3, cz)
        # Chimney crown
        b.fill(47, VAULT_APEX_Y + 4, cz - 1, 49, VAULT_APEX_Y + 4, cz + 1, "@plinth")
        b.set(48, VAULT_APEX_Y + 4, cz, None)
        b.set(47, VAULT_APEX_Y + 2, cz, "@copper")
        b.set(49, VAULT_APEX_Y + 2, cz, "@copper")

    # 4. Covered Stepped Entry Gallery (x = 49..64, z = 11..17)
    # Connects East Overlook Balcony (x = 48, y = MEZZ_Y = 11 -> world Y=81)
    # UP to existing bee terrace (x = 64 -> world X=20, y = EAVE_Y = 17 -> world Y=87)!
    z_g1, z_g2 = 11, 17
    for i in range(16):  # x = 49..64
        gx = 49 + i
        # Smooth climb: 6 blocks up over 16 blocks (flat landing at ends, 1 step every 2 blocks)
        if i <= 1:
            gy = MEZZ_Y
        elif i >= 13:
            gy = EAVE_Y
        else:
            gy = MEZZ_Y + ((i - 1) // 2)
        gy_east = MEZZ_Y if (i + 1) <= 1 else (EAVE_Y if (i + 1) >= 13 else MEZZ_Y + (i // 2))
        is_step = (gy_east > gy)

        # Arched stone viaduct foundation (solid piers every 4 blocks, open arched vaults between!)
        is_pier = (i % 4 == 0) or (i == 15)
        for z in range(z_g1, z_g2 + 1):
            if is_pier:
                b.fill(gx, 2, z, gx, gy, z, "@plinth")
                if z in (z_g1, z_g2):
                    b.set(gx, gy, z, "@brass")
            else:
                # Deck slab + vaulted arch spandrel under the gallery floor
                arch_drop = 2 if (i % 4 in (1, 3)) else 1
                b.fill(gx, gy - arch_drop, z, gx, gy, z, "@plinth_alt" if z not in (z_g1, z_g2) else "@plinth")
                if z in (z_g1, z_g2) and (i % 4 in (1, 3)):
                    face = "w" if (i % 4 == 1) else "e"
                    b.place_stair(gx, gy - arch_drop - 1, z, "deepslate_brick", face, upside_down=True)

            # Walkable gallery floor / steps
            if z_g1 < z < z_g2:
                b.clear(gx, gy + 1, z, gx, gy + 6, z)
                if is_step:
                    b.place_stair(gx, gy + 1, z, "deepslate_brick", "e")
                else:
                    b.set(gx, gy, z, "@floor_trim" if z == Z_CENTER else "@floor_main")

        # Gallery side walls with glass windows & brass pilasters
        for sz in (z_g1, z_g2):
            if i % 4 == 0:
                b.fill(gx, gy + 1, sz, gx, gy + 4, sz, "@frame_dark")
                b.set(gx, gy + 5, sz, "@brass")
                b.set(gx, gy + 4, sz + (1 if sz == z_g1 else -1), "@lantern_hang")
            else:
                b.set(gx, gy + 1, sz, "@brick")
                b.fill(gx, gy + 2, sz, gx, gy + 4, sz, "@glass_pane")
                b.set(gx, gy + 5, sz, "@copper")

        # Gallery glass-and-brass arched skylight roof
        for z in range(z_g1, z_g2 + 1):
            dz = abs(z - Z_CENTER)
            ry = gy + 6 + (2 if dz <= 1 else (1 if dz == 2 else 0))
            if i % 4 == 0:
                b.set(gx, ry, z, "@brass" if dz <= 1 else "@copper")
            else:
                b.set(gx, ry, z, "@glass_honey" if dz == 0 else "@glass_clear")


def verify_sky_visibility(b: Build) -> Tuple[int, List[Tuple[int, int, int, str]]]:
    """Verify 100% of hive pad columns have only sky-transparent blocks (lightOpacity==0) overhead."""
    checked = 0
    violations: List[Tuple[int, int, int, str]] = []
    # Check all hive bank columns across bays (excluding x=45..48 East Overlook)
    for bay in range(NUM_BAYS):
        x0 = bay * BAY_LEN
        for sub_x0 in (x0 + 1, x0 + 9):
            for x in range(sub_x0, sub_x0 + 7):
                if x >= 44:
                    continue  # East Overlook / transition zone
                for bank_z0, bank_z1 in (NORTH_HIVE_Z, SOUTH_HIVE_Z):
                    for z in range(bank_z0, bank_z1 + 1):
                        checked += 1
                        # Scan strictly above hive top (y >= FLOOR_Y + 5) up to vault apex + 5
                        for y in range(FLOOR_Y + 5, VAULT_APEX_Y + 6):
                            spec = b.get(x, y, z)
                            if spec is not None and spec.alias not in SKY_TRANSPARENT_BLOCKS:
                                violations.append((x, y, z, spec.alias))
                                break
    return checked, violations


def build_west_bee_trainshed() -> Build:
    b = Build("west_bee_trainshed_v1", palette=make_palette())

    # 3 chunk-aligned 16-block bays (x = 0..48 -> world X = -44..+4)
    for bay_idx in range(NUM_BAYS):
        build_single_bay(b, bay_idx * BAY_LEN, bay_idx, include_west_truss=(bay_idx == 0))

    build_west_expansion_gable(b)
    build_east_overlook_and_entry_gallery(b)

    # Reserve functional zones
    b.reserve_zone("north_hive_bank", 1, FLOOR_Y + 1, NORTH_HIVE_Z[0], 43, FLOOR_Y + 4, NORTH_HIVE_Z[1])
    b.reserve_zone("south_hive_bank", 1, FLOOR_Y + 1, SOUTH_HIVE_Z[0], 43, FLOOR_Y + 4, SOUTH_HIVE_Z[1])
    b.reserve_zone("subfloor_conduit_chase", 1, CHASE_Y, 1, 47, CHASE_Y, HALL_W - 2)

    # Cameras: hero exterior, East Overlook eye-level looking down the nave, and ground-floor hive aisle
    b.add_camera(
        "overlook_interior",
        pos=(44.0, MEZZ_Y + 2.6, float(Z_CENTER)),
        target=(8.0, FLOOR_Y + 4.5, float(Z_CENTER)),
        fov=75.0,
    )
    b.add_camera(
        "hive_aisle",
        pos=(36.0, FLOOR_Y + 2.6, 11.5),
        target=(6.0, FLOOR_Y + 5.0, 14.0),
        fov=74.0,
    )
    b.add_camera(
        "exterior_sw",
        pos=(-18.0, 26.0, 48.0),
        target=(26.0, 12.0, 14.0),
        fov=58.0,
    )

    return b


def build_single_expansion_bay() -> Build:
    """Standalone repeatable 16-block West Expansion Bay (stamp at X=-60, -76, -92, ...)."""
    b = Build("west_bee_trainshed_bay_module", palette=make_palette())
    build_single_bay(b, 0, bay_idx=2, include_west_truss=True)
    return b


def main() -> int:
    parser = argparse.ArgumentParser(description="Build West Bee Train-Shed Apiary Hall")
    parser.add_argument("--out-dir", default="out/west_bee_trainshed", help="Output directory")
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    b = build_west_bee_trainshed()
    checked, violations = verify_sky_visibility(b)
    print(f"Sky visibility check: {checked} hive columns checked, {len(violations)} blocked.")
    if violations:
        for v in violations[:10]:
            print("  BLOCKED:", v)

    lint_report = b.lint()
    print(f"Lint summary: warnings={len(lint_report.get('warnings', []))}, "
          f"dark_tiles={lint_report.get('dark_interior_tiles_count', 0)}, "
          f"total_blocks={len(b.voxels)}")

    json_path = out_dir / "west_bee_trainshed.json"
    b.save_json(str(json_path))
    schem_path = out_dir / "west_bee_trainshed.schematic"
    b.export_schematic(str(schem_path))

    # Also export repeatable single 16-block bay module
    bay_b = build_single_expansion_bay()
    bay_schem = out_dir / "west_bee_trainshed_16b_bay.schematic"
    bay_b.export_schematic(str(bay_schem))

    meta = {
        "paste_origin_world": [ORIGIN_X, ORIGIN_Y, ORIGIN_Z],
        "main_floor_world_y": ORIGIN_Y + FLOOR_Y,
        "mezzanine_world_y": ORIGIN_Y + MEZZ_Y,
        "vault_apex_world_y": ORIGIN_Y + VAULT_APEX_Y,
        "next_west_bay_origin_world": [ORIGIN_X - BAY_LEN, ORIGIN_Y, ORIGIN_Z],
        "sky_checked_columns": checked,
        "sky_violations": len(violations),
        "total_blocks": len(b.voxels),
    }
    (out_dir / "paste_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(json.dumps(meta, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
