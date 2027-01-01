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
    "botania_managlass",
    "botania_managlass_pane",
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
        "glass_clear": "botania_managlass",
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


FOUNDATION_MIN_Y = -8  # extends perimeter walls & piers down to world Y = 62 (zero floating foundations)


def build_single_bay(
    b: Build,
    x0: int,
    bay_idx: int,
    *,
    include_west_truss: bool = True,
    is_full_hall: bool = True,
) -> None:
    """Build one modular 16-block-long Train-Shed bay spanning x0 .. x0+16."""
    x1 = x0 + BAY_LEN

    # ------------------------------------------------------------------
    # 1. Foundation Plinth (down to world Y=62), Subfloor Chase & Floor
    # ------------------------------------------------------------------
    for x in range(x0, x1 + 1):
        for z in range(0, HALL_W):
            is_outer_skirt = z in (0, 1, HALL_W - 2, HALL_W - 1) or (is_full_hall and x in (0, HALL_LEN))
            if is_outer_skirt:
                # Deep perimeter foundation skirt down to FOUNDATION_MIN_Y (world Y = 62)
                b.fill(x, FOUNDATION_MIN_Y, z, x, CHASE_Y, z, "@plinth")
            elif _is_truss_x(x):
                # Deep structural pier footing at y = FOUNDATION_MIN_Y..2
                b.fill(x, FOUNDATION_MIN_Y, z, x, 2, z, "@plinth")
                # Subfloor conduit pass-through openings at y = CHASE_Y under hive banks & side aisles
                if z in (3, 4, 8, 9, 10, 18, 19, 20, 24, 25):
                    b.set(x, CHASE_Y, z, None)
                else:
                    b.set(x, CHASE_Y, z, "@plinth")
            else:
                # Subfloor slab at y=0..2 leaving y=3 open as continuous conduit/cable chase
                b.set(x, 0, z, "@plinth_alt")
                b.set(x, 1, z, "@plinth_alt")
                b.set(x, 2, z, "@plinth_alt")
                b.set(x, CHASE_Y, z, None)

            # Main Floor (y = FLOOR_Y)
            if z in (0, HALL_W - 1):
                b.set(x, FLOOR_Y, z, "@plinth")
            elif z in (1, 2, 3, 4, 5, 6, 22, 23, 24, 25, 26, 27):
                # Side aisles (calm dark slate border + tuff tile center + warm recessed floor lights)
                if z in (4, 24) and (x % 4 == 2):
                    b.set(x, FLOOR_Y, z, "@glow_warm")
                else:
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
                # Twin nave walkways flanking central flower spine (with warm recessed strip lights)
                if z in (12, 16) and (x % 4 == 2):
                    b.set(x, FLOOR_Y, z, "@glow_warm")
                else:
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
            # North hillside climbs to Y=87 toward the east; convert buried North windows to blind retaining arches
            north_ground_buried = is_full_hall and (side_z == 0) and (x >= 25)
            north_mezz_buried = is_full_hall and (side_z == 0) and (x >= 40)

            if is_major_pier:
                # Proud dark-slate & brass structural buttress pilaster
                b.fill(x, FLOOR_Y, side_z, x, FLOOR_Y + 2, side_z, "@plinth")
                b.fill(x, FLOOR_Y + 3, side_z, x, MEZZ_Y - 1, side_z, "@frame_dark")
                b.set(x, MEZZ_Y, side_z, "@brass")
                b.fill(x, MEZZ_Y + 1, side_z, x, EAVE_Y - 2, side_z, "@frame_dark")
                b.set(x, EAVE_Y - 1, side_z, "@copper")
                b.set(x, EAVE_Y, side_z, "@brass")
                # Exterior buttress projection grounded down to FOUNDATION_MIN_Y
                out_z = side_z - inward
                b.fill(x, FOUNDATION_MIN_Y, out_z, x, FLOOR_Y + 2, out_z, "@plinth")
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
                # Ground-floor arched window (or blind retaining arch on buried NE hillside)
                if dx in (2, 3, 4, 5, 6):
                    win_top = MEZZ_Y - 2 if dx in (3, 4, 5) else MEZZ_Y - 3
                    infill = "@plinth_alt" if north_ground_buried else "@glass_pane"
                    b.fill(x, FLOOR_Y + 3, side_z, x, win_top, side_z, infill)
                    if north_ground_buried and dx == 4:
                        # Recessed warm sconce inside blind retaining arch
                        b.set(x, FLOOR_Y + 4, side_z + inward, "@lantern")
                        b.set(x, FLOOR_Y + 3, side_z + inward, "@brass")
                    if win_top + 1 <= MEZZ_Y - 1:
                        b.fill(x, win_top + 1, side_z, x, MEZZ_Y - 1, side_z, "@brick")
                else:
                    b.fill(x, FLOOR_Y + 3, side_z, x, MEZZ_Y - 1, side_z, "@brick")
                # Brass belt course at mezzanine level
                b.set(x, MEZZ_Y, side_z, "@copper")
                # Mezzanine arched factory window (or blind arch on buried NE corner)
                b.set(x, MEZZ_Y + 1, side_z, "@brick")
                if dx in (2, 3, 4, 5, 6):
                    win_top2 = EAVE_Y - 2 if dx in (3, 4, 5) else EAVE_Y - 3
                    infill2 = "@plinth_alt" if north_mezz_buried else "@glass_pane"
                    b.fill(x, MEZZ_Y + 2, side_z, x, win_top2, side_z, infill2)
                    if north_mezz_buried and dx == 4:
                        b.set(x, MEZZ_Y + 3, side_z + inward, "@lantern")
                        b.set(x, MEZZ_Y + 2, side_z + inward, "@brass")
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
            # Recessed warm mezzanine floor lights at mz=4 & 24 so mezzanine is 100% mob-proof
            if mz == 4 and (x % 4 == 2):
                b.set(x, MEZZ_Y, mz, "@glow_warm")
                b.set(x, MEZZ_Y, HALL_W - 1 - mz, "@glow_warm")
            else:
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
    # 5. Nave Arcade Columns & Sealed Managlass Clerestory (z=6 and z=22)
    # ------------------------------------------------------------------
    for x in range(x0, x1 + 1):
        if _is_truss_x(x):
            if x == x0 and not include_west_truss:
                continue
            # Full-height nave structural column (deepslate + brass bands) at z=6 and z=22
            for cz in (6, 22):
                inward = 1 if cz == 6 else -1
                b.fill(x, FLOOR_Y, cz, x, FLOOR_Y + 1, cz, "@plinth")
                b.fill(x, FLOOR_Y + 2, cz, x, MEZZ_Y - 1, cz, "@frame_dark")
                b.set(x, MEZZ_Y, cz, "@brass")
                b.fill(x, MEZZ_Y + 1, cz, x, VAULT_BASE_Y - 1, cz, "@frame_dark")
                b.set(x, VAULT_BASE_Y, cz, "@brass")
                # Seal truss clerestory column at y = VAULT_BASE_Y+1 .. VAULT_BASE_Y+2 (y=19..20)
                b.set(x, VAULT_BASE_Y + 1, cz, "@brass")
                b.set(x, VAULT_BASE_Y + 2, cz, "@brass")
                # Supported hanging lantern under brass corbel bracket at z=7/21 (strictly on truss x%8==0!)
                b.set(x, MEZZ_Y, cz + inward, "@brass")
                b.set(x, MEZZ_Y - 1, cz + inward, "@lantern_hang")
                # Victorian brass/deepslate corbel brackets flanking column along X (strictly at z=6/22)
                for dx_b, face in ((-1, "e"), (1, "w")):
                    bx = x + dx_b
                    if x0 < bx < x1:
                        b.place_stair(bx, MEZZ_Y - 1, cz, "deepslate_brick", face, upside_down=True)
                        b.place_stair(bx, VAULT_BASE_Y - 1, cz, "deepslate_brick", face, upside_down=True)
        else:
            # Clerestory ribbon at z=6 and z=22: copper beam at y=18 + sealed Managlass at y=19
            b.set(x, VAULT_BASE_Y, 6, "@copper")
            b.set(x, VAULT_BASE_Y, 22, "@copper")
            b.set(x, VAULT_BASE_Y + 1, 6, "@glass_clear")
            b.set(x, VAULT_BASE_Y + 1, 22, "@glass_clear")

    # ------------------------------------------------------------------
    # 6. Soaring Managlass Barrel-Vault Roof (z = 7..21, 100% SKY-SAFE!)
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
                    # 100% lightOpacity==0 Managlass vault with warm honey-amber bands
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
        # In the easternmost sub-bay (x = 41..47), stop cleanly at x = 43 so the East Overlook lobby isn't sliced!
        if is_full_hall and sub_x1 >= 44:
            sub_x1 = 43
        # Curb border
        for x in range(sub_x0, sub_x1 + 1):
            b.set(x, FLOOR_Y + 1, 13, "@planter_curb")
            b.set(x, FLOOR_Y + 1, 15, "@planter_curb")
            if x in (sub_x0, sub_x1):
                b.set(x, FLOOR_Y + 1, 14, "@planter_curb")
                b.set(x, FLOOR_Y + 2, 14, "@lantern")
            else:
                b.set(x, FLOOR_Y + 1, 14, "@planter_soil")
                if x % 2 == 0:
                    b.set(x, FLOOR_Y + 2, 14, "oak_leaves")

        # 7b. Placeholder Bee Hive Banks (North z=8..10, South z=18..20)
        for bank_z0, bank_z1 in (NORTH_HIVE_Z, SOUTH_HIVE_Z):
            if bay_idx == 0:
                # Bay 1 (West): 3x3 Alveary pedestals (2 per sub-bay per side = 8 Alvearies)
                for ax in (sub_x0 + 1, sub_x0 + 5):
                    if ax + 1 > sub_x1:
                        continue
                    b.fill(ax - 1, FLOOR_Y + 1, bank_z0, ax + 1, FLOOR_Y + 3, bank_z1, "oak_planks")
                    for dx_a in (-1, 0, 1):
                        for dz_a in (0, 2):
                            b.set(ax + dx_a, FLOOR_Y + 2, bank_z0 + dz_a, "@amber_brick")
                    for dx_a in (-1, 0, 1):
                        for dz_a in (0, 1, 2):
                            b.place_slab(ax + dx_a, FLOOR_Y + 4, bank_z0 + dz_a, "spruce")
            else:
                # Bays 2 & 3 (Center & East): Industrial Apiary rows with center copper conduit channel
                for x in range(sub_x0, sub_x1 + 1):
                    if x == sub_x0 + 3 and sub_x1 - sub_x0 >= 5:
                        b.set(x, FLOOR_Y + 1, bank_z0 + 1, "@planter_soil")
                        b.set(x, FLOOR_Y + 2, bank_z0 + 1, "oak_leaves")
                    else:
                        b.set(x, FLOOR_Y + 1, bank_z0, "@amber_brick")
                        b.set(x, FLOOR_Y + 1, bank_z1, "@amber_brick")
                        b.set(x, FLOOR_Y + 1, bank_z0 + 1, "@copper")

    # 7c. Glowing Honey Vats in South Side-Aisle (z = 24..26, ground floor -> through mezzanine!)
    # Shift Bay 3's vat west to x0+3 (x=35) so the South staircase bottom landing (x=37) stays roomy!
    vx = (x0 + 3) if (is_full_hall and bay_idx == 2) else (x0 + 4)
    vz = 25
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

    # 7d. North Side-Aisle Gendustry Lab Benches & Copper Pipework (z = 2)
    for x in range(x0 + 2, x0 + 15):
        if x % 8 == 0:
            continue
        if x % 2 == 0:
            b.set(x, FLOOR_Y + 1, 2, "chisel_factory_dark")
            if not (is_full_hall and x >= 38):
                b.set(x, MEZZ_Y + 1, 2, "@bronze")
        else:
            b.set(x, FLOOR_Y + 1, 2, "@copper")
            if not (is_full_hall and x >= 38):
                b.set(x, MEZZ_Y + 1, 2, "bookshelf")
    # Warm ground-floor & mezzanine side-aisle lanterns (all properly suspended — zero floating!)
    for lx in (x0 + 4, x0 + 12):
        # Ground-floor lanterns hang directly under mezzanine floor (y = MEZZ_Y = 11)
        b.set(lx, MEZZ_Y - 1, 3, "@lantern_hang")
        b.set(lx, MEZZ_Y - 1, 25, "@lantern_hang")
        # Upper mezzanine lanterns hang on iron-bar rods from the lean-to slate roof (y = 19)
        b.set(lx, EAVE_Y + 1, 3, "@railing")
        b.set(lx, EAVE_Y, 3, "@lantern_hang")
        b.set(lx, EAVE_Y + 1, 25, "@railing")
        b.set(lx, EAVE_Y, 25, "@lantern_hang")


def build_west_expansion_gable(b: Build) -> None:
    """Build the finished West Gable (x = 0) with a grand arched knock-out Managlass window.

    When expanding west with Bay 4 (x = -16..0), simply remove the glass/railing infill inside the arch!
    """
    x = 0
    # Side-aisle gable brick walls (z = 0..6 and z = 22..28)
    for z in list(range(1, 6)) + list(range(23, 28)):
        step = z if z < 7 else (HALL_W - 1 - z)
        ry = EAVE_Y + (step // 2)
        b.fill(x, FLOOR_Y + 1, z, x, ry, z, "@brick")
        if z in (3, 25):
            b.fill(x, FLOOR_Y + 3, z, x, MEZZ_Y - 2, z, "@glass_pane")
            b.fill(x, MEZZ_Y + 2, z, x, EAVE_Y - 2, z, "@glass_pane")
        b.set(x, MEZZ_Y, z, "@brass")

    # Grand Nave Arched Managlass Gable (z = 7..21) — clear Managlass & honey glass framed in brass
    for z in range(NAVE_Z1, NAVE_Z2 + 1):
        vy = _vault_y_for_z(z)
        if z not in (13, 14, 15):
            b.fill(x, FLOOR_Y + 1, z, x, FLOOR_Y + 2, z, "@plinth")
            y_start = FLOOR_Y + 3
        else:
            # Knock-out future promenade doorway — safely enclosed with iron-bar railing + Managlass transom
            # (prevents falling off the 9-block west hillside drop until Bay 4 is pasted!)
            b.set(x, FLOOR_Y + 1, z, "@railing")
            b.fill(x, FLOOR_Y + 2, z, x, FLOOR_Y + 4, z, "@glass_clear")
            y_start = FLOOR_Y + 6
            b.set(x, FLOOR_Y + 5, 13, "@brass")
            b.set(x, FLOOR_Y + 5, 14, "@glass_clear")
            b.set(x, FLOOR_Y + 5, 15, "@brass")
            b.set(x, FLOOR_Y + 6, 14, "@brass")

        for y in range(y_start, vy):
            if y == MEZZ_Y or z in (10, 18):
                b.set(x, y, z, "@brass")
            elif (y + z) % 4 == 0:
                b.set(x, y, z, "@glass_honey")
            else:
                b.set(x, y, z, "@glass_clear")

    # Proud 1-block 3D gable arch overhang (continuous vertical connectors — zero floating corners!)
    for z in range(NAVE_Z1, NAVE_Z2 + 1):
        vy = _vault_y_for_z(z)
        vy_prev = _vault_y_for_z(max(NAVE_Z1, z - 1))
        vy_next = _vault_y_for_z(min(NAVE_Z2, z + 1))
        y_lo = min(vy, vy_prev, vy_next)
        y_lo = max(VAULT_BASE_Y, min(vy, y_lo + 1)) if vy > y_lo else vy
        for y in range(y_lo, vy + 1):
            b.set(-1, y, z, "@roof_slate" if (z % 2 == 0 and y == vy) else "@brass")
    for z in (6, 22):
        b.fill(-1, FOUNDATION_MIN_Y, z, -1, FLOOR_Y + 2, z, "@plinth")
        b.fill(-1, FLOOR_Y + 3, z, -1, VAULT_BASE_Y - 1, z, "@frame_dark")
        b.set(-1, MEZZ_Y, z, "@brass")
        b.set(-1, VAULT_BASE_Y, z, "@brass")
    # Portal canopy lanterns flanking West knock-out archway, suspended from brass brackets
    for lz in (12, 16):
        b.set(-1, FLOOR_Y + 6, lz, "@brass")
        b.set(-1, FLOOR_Y + 5, lz, "@lantern_hang")


def build_east_overlook_and_entry_gallery(b: Build) -> None:
    """Build the East Overlook Balcony (x = 45..48, y = MEZZ_Y), twin staircases down to
    FLOOR_Y, grounded twin chimneys, and the Stepped-Down Covered Entry Gallery (x = 49..64)
    with a North L-Turn Bridge connecting flush onto the existing bee terrace (world X=16..20,
    Y=87, Z=114..122)!
    """
    x_east = HALL_LEN  # 48

    # 1. East End Wall (x = 48) with grand arched Managlass clerestory above Mezzanine
    for z in list(range(1, 6)) + list(range(23, 28)):
        step = z if z < 7 else (HALL_W - 1 - z)
        ry = EAVE_Y + (step // 2)
        b.fill(x_east, FLOOR_Y + 1, z, x_east, ry, z, "@brick")
        b.set(x_east, MEZZ_Y, z, "@brass")

    for z in range(NAVE_Z1, NAVE_Z2 + 1):
        vy = _vault_y_for_z(z)
        b.fill(x_east, FLOOR_Y + 1, z, x_east, MEZZ_Y, z, "@brick")
        b.set(x_east, MEZZ_Y, z, "@brass")
        # Open grand arched entry portal from East Gallery at z = 12..16, y = MEZZ_Y+1..MEZZ_Y+5
        for y in range(MEZZ_Y + 1, vy):
            if 12 <= z <= 16 and y <= MEZZ_Y + 5:
                if z in (12, 16) and y == MEZZ_Y + 5:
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
    for x in range(44, 48):
        for z in range(7, 22):
            b.clear(x, FLOOR_Y + 1, z, x, MEZZ_Y - 1, z)
            if x == 46 and z in (9, 14, 19):
                b.set(x, FLOOR_Y, z, "@glow_warm")
            else:
                b.set(x, FLOOR_Y, z, "@floor_main" if (x + z) % 2 == 0 else "@floor_aisle")
    for x in range(45, 48):
        for z in range(7, 22):
            if x == 46 and z in (9, 14, 19):
                b.set(x, MEZZ_Y, z, "@glow_warm")
            else:
                b.set(x, MEZZ_Y, z, "@mezz_floor")
            if x == 45:
                b.set(x, MEZZ_Y, z, "@brass")
                # Continuous safe balcony railing across the entire nave span (z = 7..21)
                b.set(x, MEZZ_Y + 1, z, "@railing" if z not in (11, 14, 17) else "@brass")
        b.set(45, MEZZ_Y + 2, 11, "@lantern")
        b.set(45, MEZZ_Y + 2, 17, "@lantern")

    # Open 2-block-wide walk-through passages from East Overlook onto BOTH Mezzanines & Staircases!
    for cz in (6, 22):
        b.set(45, MEZZ_Y + 1, cz, "@brass")  # clean corner newel post
        b.clear(46, MEZZ_Y + 1, cz, 47, MEZZ_Y + 3, cz)

    # Twin Grand Staircases descending West from East Overlook (y = MEZZ_Y=11 -> FLOOR_Y=4)
    # Placed in North & South side-aisle transitions (z = 4..5 and z = 23..24) — 100% sky-safe!
    for step in range(MEZZ_Y - FLOOR_Y):  # 7 steps: y = 11 down to 5
        sx = 44 - step  # x = 44 down to 38
        sy = MEZZ_Y - step
        for sz in (4, 5, 23, 24):
            b.clear(sx, sy, sz, sx, MEZZ_Y + 3, sz)
            b.set(sx, sy - 1, sz, "@plinth")
            b.place_stair(sx, sy, sz, "deepslate_brick", "e")
    # Stairwell guardrails along mezzanine side of both openings (z = 3 and z = 25, x = 38..44)
    for gx_rail in range(38, 45):
        mat = "@brass" if gx_rail in (38, 44) else "@railing"
        b.set(gx_rail, MEZZ_Y + 1, 3, mat)
        b.set(gx_rail, MEZZ_Y + 1, 25, mat)
    b.set(38, MEZZ_Y + 2, 3, "@lantern")
    b.set(38, MEZZ_Y + 2, 25, "@lantern")

    # 3. Grounded Twin Brick Chimneys on East Factory Corners (x = 46..48, z = 1..3 and z = 25..27)
    # Flush with East wall (x = 48) with solid brick hearth/flue shaft grounded down to FLOOR_Y!
    for cz in (2, 26):
        b.fill(46, FLOOR_Y + 1, cz - 1, 48, VAULT_APEX_Y + 3, cz + 1, "@brick")
        b.clear(47, FLOOR_Y + 2, cz, 47, VAULT_APEX_Y + 3, cz)
        # Decorative hearth base & mezzanine brass collar
        b.fill(46, FLOOR_Y + 1, cz - 1, 48, FLOOR_Y + 2, cz + 1, "@plinth")
        for dx_c in (46, 47, 48):
            for dz_c in (cz - 1, cz, cz + 1):
                if dx_c == 47 and dz_c == cz:
                    continue
                b.set(dx_c, MEZZ_Y, dz_c, "@brass")
                b.set(dx_c, VAULT_APEX_Y + 2, dz_c, "@copper")
                b.set(dx_c, VAULT_APEX_Y + 4, dz_c, "@plinth")
        b.set(47, VAULT_APEX_Y + 4, cz, None)

    # 4. Covered Stepped Entry Gallery (x = 49..64, z = 11..17)
    # Connects East Overlook (x = 48, y = MEZZ_Y = 11 -> world Y=81) UP to terrace level (y = EAVE_Y = 17 -> world Y=87)
    z_g1, z_g2 = 11, 17
    gy_prev = MEZZ_Y
    for i in range(16):  # x = 49..64
        gx = 49 + i
        if i <= 1:
            gy = MEZZ_Y
        elif i >= 12:
            gy = EAVE_Y
        else:
            gy = MEZZ_Y + ((i - 1) // 2)
        gy_east = MEZZ_Y if (i + 1) <= 1 else (EAVE_Y if (i + 1) >= 12 else MEZZ_Y + (i // 2))
        is_step = (gy_east > gy)

        # Arched stone viaduct foundation grounded to FOUNDATION_MIN_Y (world Y = 62)
        is_pier = (i % 4 == 0) or (i == 15)
        for z in range(z_g1, z_g2 + 1):
            if is_pier:
                b.fill(gx, FOUNDATION_MIN_Y, z, gx, gy, z, "@plinth")
                if z in (z_g1, z_g2):
                    b.set(gx, gy, z, "@brass")
            else:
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
                elif z == Z_CENTER and i % 4 == 2:
                    b.set(gx, gy, z, "@glow_warm")
                else:
                    b.set(gx, gy, z, "@floor_trim" if z == Z_CENTER else "@floor_main")

        # Gallery side walls with glass windows, brass pilasters & supported hanging lanterns
        for sz in (z_g1, z_g2):
            inward_z = 1 if sz == z_g1 else -1
            if i % 4 == 0:
                b.fill(gx, gy + 1, sz, gx, gy + 4, sz, "@frame_dark")
                b.set(gx, gy + 5, sz, "@brass")
                # Brass corbel bracket directly above lantern so zero lanterns float
                b.set(gx, gy + 5, sz + inward_z, "@brass")
                b.set(gx, gy + 4, sz + inward_z, "@lantern_hang")
            else:
                b.set(gx, gy + 1, sz, "@brick")
                b.fill(gx, gy + 2, sz, gx, gy + 4, sz, "@glass_pane")
                b.set(gx, gy + 5, sz, "@copper")

        # Gallery Managlass-and-brass arched skylight roof (with sealed vertical step risers!)
        for z in range(z_g1, z_g2 + 1):
            dz = abs(z - Z_CENTER)
            ry = gy + 6 + (2 if dz <= 1 else (1 if dz == 2 else 0))
            ry_prev_step = gy_prev + 6 + (2 if dz <= 1 else (1 if dz == 2 else 0))
            if i % 4 == 0:
                b.set(gx, ry, z, "@brass" if dz <= 1 else "@copper")
            else:
                b.set(gx, ry, z, "@glass_honey" if dz == 0 else "@glass_clear")
            # Seal diagonal step-up gap when gy rises!
            if gy > gy_prev:
                for y_fill in range(ry_prev_step, ry):
                    b.set(gx, y_fill, z, "@brass" if i % 4 == 0 else "@glass_clear")
        gy_prev = gy

    # Seal the East end of the viaduct (x = 64, z = 11..17) with a grand Managlass overlook window
    # (instead of an open 14-block drop-off!)
    for z in range(z_g1 + 1, z_g2):
        dz = abs(z - Z_CENTER)
        ry = EAVE_Y + 6 + (2 if dz <= 1 else (1 if dz == 2 else 0))
        b.set(64, EAVE_Y + 1, z, "@brick")
        b.fill(64, EAVE_Y + 2, z, 64, ry - 1, z, "@glass_honey" if dz == 0 else "@glass_clear")
        b.set(64, ry, z, "@brass")

    # 5. Covered North L-Turn Bridge (local x = 59..64, z = 6..11, y = EAVE_Y = 17 -> world Y = 87)
    # Connects the East Viaduct landing (world X = 15..20, Z = 126..132) flush onto the existing
    # bee terrace (world X = 19..30+, Y = 87, Z = 114..122)!
    bx1, bx2 = 59, 64  # world X = 15..20 (walkable 16..19)
    bz_north, bz_south = 6, 11  # world Z = 121..126
    for bz in range(bz_north, bz_south + 1):
        is_pier_z = (bz in (bz_north, bz_south))
        for bx in range(bx1, bx2 + 1):
            if is_pier_z:
                b.fill(bx, FOUNDATION_MIN_Y, bz, bx, EAVE_Y, bz, "@plinth")
                if bx in (bx1, bx2):
                    b.set(bx, EAVE_Y, bz, "@brass")
            else:
                b.fill(bx, EAVE_Y - 2, bz, bx, EAVE_Y, bz, "@plinth_alt" if bx not in (bx1, bx2) else "@plinth")
            if bx1 < bx < bx2:
                b.clear(bx, EAVE_Y + 1, bz, bx, EAVE_Y + 6, bz)
                if bz == 8 and bx in (61, 62):
                    b.set(bx, EAVE_Y, bz, "@glow_warm")
                else:
                    b.set(bx, EAVE_Y, bz, "@floor_trim" if bx in (61, 62) else "@floor_main")
        # Side walls on West (x = 59) & East (x = 64) of L-turn bridge
        for sx in (bx1, bx2):
            if is_pier_z:
                b.fill(sx, EAVE_Y + 1, bz, sx, EAVE_Y + 4, bz, "@frame_dark")
                b.set(sx, EAVE_Y + 5, bz, "@brass")
            else:
                b.set(sx, EAVE_Y + 1, bz, "@brick")
                b.fill(sx, EAVE_Y + 2, bz, sx, EAVE_Y + 4, bz, "@glass_pane")
                b.set(sx, EAVE_Y + 5, bz, "@copper")
        # Arched Managlass skylight roof spanning x = 59..64
        for bx in range(bx1, bx2 + 1):
            dx_b = min(abs(bx - 61), abs(bx - 62))
            ry = EAVE_Y + 6 + (2 if dx_b == 0 else (1 if dx_b == 1 else 0))
            if is_pier_z:
                b.set(bx, ry, bz, "@brass" if dx_b <= 1 else "@copper")
            else:
                b.set(bx, ry, bz, "@glass_honey" if dx_b == 0 else "@glass_clear")

    # Clear the North-wall opening of the main viaduct at z = 11 (x = 60..63) so the L-turn is wide open!
    b.clear(60, EAVE_Y + 1, 11, 63, EAVE_Y + 5, 11)
    # Seal the single L-turn skylight roof junction block at (62, EAVE_Y + 5 = 22, 11) -> wait: ry at z=11 is EAVE_Y+6=23, so seal (60..63, EAVE_Y+5, 11) if needed — actually seal (62, EAVE_Y+5, 11) above the 4-high archway!
    b.set(60, EAVE_Y + 5, 11, "@brass")
    b.set(61, EAVE_Y + 5, 11, "@glass_clear")
    b.set(62, EAVE_Y + 5, 11, "@glass_clear")
    b.set(63, EAVE_Y + 5, 11, "@brass")
    # Open the East side of the North L-turn landing strictly at z = 6..7 (world Z = 121..122,
    # flush with the existing bee terrace; keep z = 8 closed so there is no south drop-off!)
    b.clear(64, EAVE_Y + 1, 6, 64, EAVE_Y + 4, 7)
    b.set(64, EAVE_Y + 5, 6, "@brass")
    b.set(64, EAVE_Y + 5, 7, "@brass")
    # Framing lanterns at the terrace entry archway (z = 6, x = 60 & 63)
    b.set(60, EAVE_Y + 5, 7, "@brass")
    b.set(60, EAVE_Y + 4, 7, "@lantern_hang")
    b.set(63, EAVE_Y + 5, 7, "@brass")
    b.set(63, EAVE_Y + 4, 7, "@lantern_hang")
    # Flush terrace apron step at z = 5 (world Z = 120, X = 16..19, Y = 87) meeting existing grass terrace
    for bx in range(60, 64):
        b.fill(bx, FOUNDATION_MIN_Y, 5, bx, EAVE_Y, 5, "@plinth")
        b.set(bx, EAVE_Y, 5, "@floor_main")
        b.clear(bx, EAVE_Y + 1, 5, bx, EAVE_Y + 4, 5)


def verify_sky_visibility(b: Build) -> Tuple[int, List[Tuple[int, int, int, str]]]:
    """Verify 100% of hive pad columns have only sky-transparent blocks (lightOpacity==0) overhead."""
    checked = 0
    violations: List[Tuple[int, int, int, str]] = []
    for bay in range(NUM_BAYS):
        x0 = bay * BAY_LEN
        for sub_x0 in (x0 + 1, x0 + 9):
            for x in range(sub_x0, sub_x0 + 7):
                if x >= 44:
                    continue
                for bank_z0, bank_z1 in (NORTH_HIVE_Z, SOUTH_HIVE_Z):
                    for z in range(bank_z0, bank_z1 + 1):
                        checked += 1
                        for y in range(FLOOR_Y + 5, VAULT_APEX_Y + 6):
                            spec = b.get(x, y, z)
                            if spec is not None and spec.alias not in SKY_TRANSPARENT_BLOCKS:
                                violations.append((x, y, z, spec.alias))
                                break
    return checked, violations


def build_west_bee_trainshed() -> Build:
    b = Build("west_bee_trainshed_v2", palette=make_palette())

    # 3 chunk-aligned 16-block bays (x = 0..48 -> world X = -44..+4)
    for bay_idx in range(NUM_BAYS):
        build_single_bay(b, bay_idx * BAY_LEN, bay_idx, include_west_truss=(bay_idx == 0), is_full_hall=True)

    build_west_expansion_gable(b)
    build_east_overlook_and_entry_gallery(b)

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
    """Standalone repeatable 16-block West Expansion Bay."""
    b = Build("west_bee_trainshed_bay_module", palette=make_palette())
    build_single_bay(b, 0, bay_idx=2, include_west_truss=True, is_full_hall=False)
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
    dark_tiles = lint_report.get("dark_interior_tiles", 0)
    print(f"Lint summary: warnings={len(lint_report.get('warnings', []))}, "
          f"dark_tiles={dark_tiles}, "
          f"total_blocks={len(b.voxels)}")
    for w in lint_report.get("warnings", []):
        print("  LINT:", w)

    json_path = out_dir / "west_bee_trainshed.json"
    b.save_json(str(json_path))
    schem_path = out_dir / "west_bee_trainshed.schematic"
    b.export_schematic(str(schem_path))

    # Export BOM JSON
    bom_path = out_dir / "bom.json"
    bom_path.write_text(json.dumps(b.bom(), indent=2), encoding="utf-8")

    # Also export repeatable single 16-block bay module
    bay_b = build_single_expansion_bay()
    bay_schem = out_dir / "west_bee_trainshed_16b_bay.schematic"
    bay_b.export_schematic(str(bay_schem))

    b_min, _ = b.bounds()
    bay_min, _ = bay_b.bounds()
    meta = {
        "local_origin_world": [ORIGIN_X, ORIGIN_Y, ORIGIN_Z],
        "schematic_paste_origin_world": [ORIGIN_X + b_min[0], ORIGIN_Y + b_min[1], ORIGIN_Z + b_min[2]],
        "paste_origin_world": [ORIGIN_X, ORIGIN_Y, ORIGIN_Z],
        "main_floor_world_y": ORIGIN_Y + FLOOR_Y,
        "mezzanine_world_y": ORIGIN_Y + MEZZ_Y,
        "vault_apex_world_y": ORIGIN_Y + VAULT_APEX_Y,
        "next_west_bay_origin_world": [
            ORIGIN_X - BAY_LEN + bay_min[0],
            ORIGIN_Y + bay_min[1],
            ORIGIN_Z + bay_min[2],
        ],
        "sky_checked_columns": checked,
        "sky_violations": len(violations),
        "dark_interior_tiles": dark_tiles,
        "total_blocks": len(b.voxels),
    }
    (out_dir / "paste_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(json.dumps(meta, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
