"""Two-Story Geological Gallery + Toggleable Processing Basement (15 MV Stone Lily Farms).

Chunk-aligned 2x3 chunk modular wing (32W x 48L x 30H, X=0..31, Z=0..47, Y=0..29):
- Processing Basement (Y=1..8, ceiling/plenum Y=9):
  - Two 8-machine industrial processing lines (Centrifuges, Electrolyzers, Macerators)
  - Master Redstone Toggle Switchboard (turns basement extraction ON/OFF per line or globally)
  - Descending stairwell from Ground Floor SW alcove (X=7..9, Z=39..45)
- Ground Floor Gallery (Y=10):
  - 8 Stone Lily MV Industrial Farm bays (4 West, 4 East)
  - Tier-1 Storage: 1x1 Exhibit Storage Drawer flush in each bay's carved stone plinth
- Mezzanine Floor Gallery (Y=16):
  - 7 Stone Lily MV Industrial Farm bays (4 West, 3 East) with Tier-1 Exhibit Drawers
  - Tier-2 Storage (Bay 16, Mezzanine East Bay 3): 5x3 Bulk Storage Drawer Wall (15 drawers)
    backed by a Drawer Controller in the rear utility corridor
- Backpressure Flow (no Void Upgrades):
  Farm Output Bus -> Tier-1 Local Exhibit Drawer (Priority +10) -> Tier-2 Bay 16 Bulk Drawer
  (Priority 0) -> Toggleable Extraction -> Tier-3 Basement Processing.
  When Basement Processing is OFF, each stone type fills its Exhibit + Bulk drawers and halts
  its own Industrial Farm via default VOID_NONE backpressure.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO_ROOT / "dsl"))

from mc_blocks import BlockSpec, register_block, register_mod_block
from mc_dsl import Build

# Vertical offset: Basement occupies Y=0..9; Ground Floor Gallery surface sits at Y=10
BASEMENT_FLOOR_Y = 1
GALLERY_OFFSET_Y = 9  # Ground floor surface = 1 + 9 = 10; Mezzanine = 7 + 9 = 16


def register_gallery_blocks() -> None:
    """Register GTNH stone-lily blocks, Storage Drawers, and GT machine mockups."""
    # Vanilla blocks useful for Nether/End/Soul Sand bays
    register_block(BlockSpec("netherrack", "minecraft:netherrack", 87, 0, tex_key="cobblestone", color=(114, 52, 52), label="Netherrack"))
    register_block(BlockSpec("soul_sand", "minecraft:soul_sand", 88, 0, tex_key="dirt", color=(84, 64, 52), label="Soul Sand"))
    register_block(BlockSpec("end_stone", "minecraft:end_stone", 121, 0, tex_key="stone", color=(219, 222, 158), label="End Stone"))

    # Et Futurum Requiem 1.8 stones (Granite, Diorite, Andesite + Polished)
    register_mod_block("efr_granite", "etfuturum:stone", 1, tex_key="stone", color=(156, 108, 92), label="Granite")
    register_mod_block("efr_granite_polished", "etfuturum:stone", 2, tex_key="smooth_stone", color=(166, 118, 102), label="Polished Granite")
    register_mod_block("efr_diorite", "etfuturum:stone", 3, tex_key="cobblestone", color=(196, 196, 198), label="Diorite")
    register_mod_block("efr_diorite_polished", "etfuturum:stone", 4, tex_key="smooth_stone", color=(208, 208, 210), label="Polished Diorite")
    register_mod_block("efr_andesite", "etfuturum:stone", 5, tex_key="stone", color=(132, 134, 132), label="Andesite")
    register_mod_block("efr_andesite_polished", "etfuturum:stone", 6, tex_key="smooth_stone", color=(144, 146, 144), label="Polished Andesite")

    # GregTech Igneous / Metamorphic Stones
    register_mod_block("gt_black_granite", "gregtech:gt.blockgranites", 0, tex_key="stone", color=(28, 28, 32), label="Black Granite")
    register_mod_block("gt_black_granite_bricks", "gregtech:gt.blockgranites", 3, tex_key="stone_brick", color=(36, 36, 42), label="Black Granite Bricks")
    register_mod_block("gt_red_granite", "gregtech:gt.blockgranites", 8, tex_key="stone", color=(122, 42, 74), label="Red Granite")
    register_mod_block("gt_red_granite_bricks", "gregtech:gt.blockgranites", 11, tex_key="stone_brick", color=(138, 52, 86), label="Red Granite Bricks")
    register_mod_block("gt_basalt", "gregtech:gt.blockstones", 8, tex_key="stone", color=(46, 46, 50), label="Basalt")
    register_mod_block("gt_basalt_bricks", "gregtech:gt.blockstones", 11, tex_key="stone_brick", color=(56, 56, 62), label="Basalt Bricks")

    # CropsNH MV Industrial Farm structural mockup blocks (for accurate 5x4x3 visualization)
    register_mod_block("if_casing", "cropsnh:cropsnh.casings1", 0, tex_key="iron_block", color=(112, 122, 114), label="Agricultural Casing (IF)")
    register_mod_block("if_controller", "gregtech:gt.blockmachines", 1, tex_key="chiseled_stone_brick", color=(78, 138, 92), label="Industrial Farm Controller")
    register_mod_block("if_seedbed_mv", "cropsnh:cropsnh.seedBed", 2, tex_key="dirt", color=(102, 84, 62), label="MV Seed Bed (IF)")
    register_mod_block("if_hatch", "gregtech:gt.blockmachines", 2, tex_key="iron_block", color=(94, 108, 122), label="MV Hatch / Bus (IF)")
    register_mod_block("if_glass_mv", "bartworks:BW_GlasBlocks", 0, shape="full", occludes=False, tex_key="glass", color=(160, 210, 200), label="MV Borosilicate Glass (IF)")

    # Storage Drawers & Basement GT Processing Machine mockups
    register_mod_block("storage_drawer", "StorageDrawers:fullDrawers1", 1, tex_key="spruce_planks", color=(150, 110, 70), label="Storage Drawer (1x1, Locked)")
    register_mod_block("drawer_controller", "StorageDrawers:controller", 0, tex_key="chiseled_stone_brick", color=(164, 168, 174), label="Drawer Controller")
    register_mod_block("gt_centrifuge", "gregtech:gt.blockmachines", 3, tex_key="iron_block", color=(198, 152, 86), label="GT Centrifuge (MV/HV)")
    register_mod_block("gt_electrolyzer", "gregtech:gt.blockmachines", 4, tex_key="iron_block", color=(104, 148, 194), label="GT Electrolyzer / Macerator")
    register_mod_block("gt_pipe_line", "gregtech:gt.blockmachines", 5, tex_key="iron_block", color=(178, 120, 78), label="GT Item/Fluid Conduit Line")


# 15 Stone Lily bay themes + 16th Bulk Storage Drawer Wall bay
STONE_THEMES = {
    # Ground Floor West (Overworld & Modern Stones)
    ("ground", "west", 0): ("Stone Lily", "stone", "stone_brick", "chiseled_stone_brick", "lantern_hanging"),
    ("ground", "west", 1): ("Andesite Lily", "efr_andesite", "efr_andesite_polished", "stone_brick", "lantern_hanging"),
    ("ground", "west", 2): ("Diorite Lily", "efr_diorite", "efr_diorite_polished", "calcite", "lantern_hanging"),
    ("ground", "west", 3): ("Granite Lily", "efr_granite", "efr_granite_polished", "bricks", "lantern_hanging"),
    # Ground Floor East (Deep & GT Igneous/Metamorphic Stones)
    ("ground", "east", 0): ("Deepslate Lily", "deepslate", "deepslate_bricks", "chiseled_deepslate", "lantern_hanging"),
    ("ground", "east", 1): ("Tuff Lily", "tuff", "tuff_bricks", "tuff", "lantern_hanging"),
    ("ground", "east", 2): ("Marble Lily", "chisel_marble", "chisel_marble_brick", "chisel_marble_pillar", "lantern_hanging"),
    ("ground", "east", 3): ("Basalt Lily", "gt_basalt", "gt_basalt_bricks", "polished_blackstone", "lantern_hanging"),
    # Mezzanine West (GT Granites & Earth)
    ("mezz", "west", 0): ("Black Granite Lily", "gt_black_granite", "gt_black_granite_bricks", "chiseled_blackstone", "lantern_hanging"),
    ("mezz", "west", 1): ("Red Granite Lily", "gt_red_granite", "gt_red_granite_bricks", "nether_brick", "lantern_hanging"),
    ("mezz", "west", 2): ("Clay Lily", "clay", "hardened_clay", "bricks", "lantern_hanging"),
    ("mezz", "west", 3): ("Sand Lily", "sandstone", "smooth_sandstone", "chiseled_sandstone", "lantern_hanging"),
    # Mezzanine East (Nether, End & Bulk Drawer Wall)
    ("mezz", "east", 0): ("Nether Stone Lily", "netherrack", "nether_brick", "chisel_nether_brass", "lantern_hanging"),
    ("mezz", "east", 1): ("Soul Sand Lily", "soul_sand", "polished_blackstone_bricks", "blackstone", "soul_lantern_hanging"),
    ("mezz", "east", 2): ("End Stone Lily", "end_stone", "end_bricks", "smooth_sandstone", "lantern_hanging"),
    ("mezz", "east", 3): ("Bulk Drawer Wall & Control", "deepslate_bricks", "chiseled_deepslate", "smooth_quartz", "lantern_hanging"),
}

# Exact chunk-safe bay farm Z-starts (5-wide farms at z0..z0+4)
BAY_FARM_Z = [10, 18, 26, 34]
PIER_Z = [8, 16, 24, 32, 40]


def place_mv_industrial_farm(b: Build, side: str, y0: int, z0: int, name: str) -> None:
    """Place an exact 5W x 4H x 3D MV Industrial Farm mockup + reserve its multiblock zone."""
    if side == "west":
        x_back, x_mid, x_front = 3, 4, 5
        x_min, x_max = 3, 5
    else:
        x_front, x_mid, x_back = 26, 27, 28
        x_min, x_max = 26, 28

    b.reserve_zone(
        f"IF_{name.replace(' ', '_')}",
        x_min, y0, z0, x_max, y0 + 3, z0 + 4,
        multiblock=True,
    )
    b.clear(x_min, y0, z0, x_max, y0 + 3, z0 + 4)

    # Front wall (z0..z0+4)
    b.set(x_front, y0, z0, "if_casing")
    b.set(x_front, y0, z0 + 4, "if_casing")
    for dz in range(5):
        b.set(x_front, y0 + 1, z0 + dz, "if_casing")
        b.set(x_front, y0 + 2, z0 + dz, "if_casing")
    b.set(x_front, y0 + 1, z0 + 2, "if_controller")
    for dz in (1, 2, 3):
        b.set(x_front, y0 + 3, z0 + dz, "if_casing")

    # Middle slice (1 slice for MV)
    b.set(x_mid, y0 + 1, z0, "if_casing")
    b.set(x_mid, y0 + 1, z0 + 4, "if_casing")
    for dz in (1, 2, 3):
        b.set(x_mid, y0 + 1, z0 + dz, "if_seedbed_mv")
    b.set(x_mid, y0 + 2, z0, "if_glass_mv")
    b.set(x_mid, y0 + 2, z0 + 4, "if_glass_mv")
    b.set(x_mid, y0 + 3, z0 + 1, "if_glass_mv")
    b.set(x_mid, y0 + 3, z0 + 2, "oak_fence")
    b.set(x_mid, y0 + 3, z0 + 3, "if_glass_mv")

    # Back wall (5 hatches facing the rear 2-wide utility corridor)
    b.set(x_back, y0, z0, "if_casing")
    b.set(x_back, y0, z0 + 4, "if_casing")
    for dz in range(5):
        b.set(x_back, y0 + 1, z0 + dz, "if_casing")
        b.set(x_back, y0 + 2, z0 + dz, "if_casing")
    for dz in (1, 2, 3):
        b.set(x_back, y0 + 3, z0 + dz, "if_casing")
    for dz in (1, 2, 3):
        b.set(x_back, y0 + 1, z0 + dz, "if_hatch")
    for dz in (1, 3):
        b.set(x_back, y0 + 2, z0 + dz, "if_hatch")


def build_stone_bay(
    b: Build,
    floor_name: str,
    side: str,
    bay_idx: int,
    y_floor: int,
    z0: int,
) -> None:
    """Build a 7-wide recessed geological showcase bay with Tier-1 Exhibit Drawer (or Bay 16 Bulk Wall)."""
    name, stone_raw, stone_trim, stone_accent, lamp = STONE_THEMES[(floor_name, side, bay_idx)]
    y0 = y_floor + 1

    if side == "west":
        x_frame = 6
        x_farm_lo, x_farm_hi = 3, 5
        x_plinth_walk = 7
        x_front = 5
        x_mid = 4
        x_back = 3
    else:
        x_frame = 25
        x_farm_lo, x_farm_hi = 26, 28
        x_plinth_walk = 24
        x_front = 26
        x_mid = 27
        x_back = 28

    # 1. Floor plinth in the bay's own stone
    b.fill(x_farm_lo, y_floor, z0 - 1, x_frame, y_floor, z0 + 5, stone_trim)
    if floor_name == "ground":
        b.fill(x_plinth_walk, y_floor, z0, x_plinth_walk, y_floor, z0 + 4, stone_raw)

    # 2. Side cheek walls flanking the farm (z0-1 and z0+5)
    for z_cheek in (z0 - 1, z0 + 5):
        b.fill(x_farm_lo, y0, z_cheek, x_farm_hi, y0 + 4, z_cheek, stone_raw)
        b.set(x_frame, y0, z_cheek, stone_accent)
        b.fill(x_frame, y0 + 1, z_cheek, x_frame, y0 + 3, z_cheek, stone_trim)
        b.set(x_frame, y0 + 4, z_cheek, stone_accent)

    # 3. Overhead stone arch & cornice at y0+4
    b.fill(x_farm_lo, y0 + 4, z0, x_farm_hi, y0 + 4, z0 + 4, stone_raw)
    b.fill(x_frame, y0 + 4, z0, x_frame, y0 + 4, z0 + 4, stone_trim)
    b.set(x_frame, y0 + 4, z0 + 2, stone_accent)
    b.set(x_frame, y0 + 3, z0, stone_raw)
    b.set(x_frame, y0 + 3, z0 + 4, stone_raw)

    # 4. Warm lantern in the arch + recessed light in the walkway
    b.set(x_frame, y0 + 3, z0 + 2, lamp)
    b.set(x_plinth_walk, y_floor, z0 + 2, "glowstone")

    # 5. Place MV Industrial Farm + Tier-1 Exhibit Drawer, OR Tier-2 Bulk Drawer Wall in Bay 16
    if floor_name == "mezz" and side == "east" and bay_idx == 3:
        # TIER-2 STORAGE: Bay 16 Bulk Storage Drawer Wall (exact 5 wide x 3 tall = 15 drawers)
        # Floor step & smooth quartz dais
        b.fill(x_farm_lo, y0, z0, x_farm_hi, y0, z0 + 4, "smooth_quartz")
        # 5x3 grid of 15 locked bulk Storage Drawers at x=27, y=y0+1..y0+3, z=z0..z0+4
        b.fill(x_mid, y0 + 1, z0, x_mid, y0 + 3, z0 + 4, "storage_drawer")
        # Drawer Controller centered directly behind the drawer wall (x=28, y=y0+1, z=z0+2)
        # accessible from the East rear utility corridor (x=29..30) for conduit/ME hookup
        b.set(x_back, y0 + 1, z0 + 2, "drawer_controller")
        b.set(x_back, y0 + 2, z0 + 2, "gt_pipe_line")  # extraction conduit down to basement
        # Decorative overhead lamps illuminating the 15-drawer wall
        b.set(x_front, y0 + 3, z0 + 1, "lantern_hanging")
        b.set(x_front, y0 + 3, z0 + 3, "lantern_hanging")
    else:
        place_mv_industrial_farm(b, side, y0, z0, name)
        # Carved stone display pedestal in the y0 wildcard gap under the farm's legs
        b.fill(x_farm_lo, y0, z0 + 1, x_farm_hi, y0, z0 + 3, stone_raw)
        # TIER-1 STORAGE: Flush 1x1 Exhibit Storage Drawer directly beneath the Controller!
        # Fed from the rear Output Bus via a 2-block conduit tucked under the Seed Bed (x_mid, x_back)
        b.set(x_front, y0, z0 + 2, "storage_drawer")
        b.set(x_mid, y0, z0 + 2, "gt_pipe_line")
        b.set(x_back, y0, z0 + 2, "gt_pipe_line")


def build_processing_basement(b: Build) -> None:
    """Build the Tier-3 Toggleable Processing Basement (Y=0..9) directly under the Gallery."""
    # Y=0: Solid basement foundation
    b.fill(0, 0, 0, 31, 0, 47, "@foundation")
    # Y=1: Basement floor (patterned industrial deepslate + stone brick aisle)
    b.fill(0, 1, 0, 31, 1, 47, "@floor_dark")
    for x in range(4, 28):
        for z in range(4, 44):
            if x in (13, 14, 15, 16, 17, 18):
                b.set(x, 1, z, "@floor_a" if (x + z) % 2 == 0 else "@floor_b")
            elif x in (12, 19) or z in PIER_Z:
                b.set(x, 1, z, "@trim")

    # Outer basement retaining walls (Y=1..9)
    for x_wall in (0, 31):
        b.fill(x_wall, 1, 0, x_wall, 9, 47, "@wall_outer")
    for z_wall in (0, 47):
        b.fill(0, 1, z_wall, 31, 9, z_wall, "@wall_outer")

    # Basement structural columns aligned with upstairs gallery piers (Z = 8, 16, 24, 32, 40)
    for pz in PIER_Z:
        for cx in (6, 12, 19, 25):
            b.pillar(cx, pz, 2, 8, "@pier", base="@pier_cap", cap="@pier_cap")
        # Ceiling cross-beams at Y=8
        b.fill(1, 8, pz, 30, 8, pz, "@pier")
        # Hanging industrial lanterns along the central aisle
        b.set(14, 7, pz, "@lantern")
        b.set(17, 7, pz, "@lantern")

    # Ceiling / Inter-floor Utility Plenum at Y=9 (leaves rear shafts X=1..2 and X=29..30 open!)
    b.fill(1, 9, 1, 30, 9, 46, "@foundation")
    # Open vertical pipe/cable shafts connecting upstairs rear utility corridors to basement
    for bz in BAY_FARM_Z:
        b.clear(1, 9, bz + 1, 2, 9, bz + 3)
        b.clear(29, 9, bz + 1, 30, 9, bz + 3)

    # Recessed basement floor lighting (mob-safe throughout)
    for z in range(6, 44, 6):
        b.set(15, 1, z, "@light")
        b.set(16, 1, z, "@light")
        b.set(4, 1, z, "@light")
        b.set(27, 1, z, "@light")
        b.set(1, 1, z, "@light")
        b.set(30, 1, z, "@light")

    # =========================================================================
    # TWO PARALLEL PROCESSING LINES (West: 6 Centrifuges + SW Landing | East: 8 Electrolyzers)
    # =========================================================================
    # West Line (X=8..10, Bays 0..2; Bay 3 at Z=34..38 is kept clear as the basement stair landing!)
    # East Line (X=21..23, Bays 0..3)
    for bay_idx, bz in enumerate(BAY_FARM_Z):
        for dz in (1, 3):
            mz = bz + dz
            # East line gets all 4 bays (8 machine pairs)
            b.fill(21, 2, mz, 23, 2, mz, "@trim")
            b.set(21, 3, mz, "gt_electrolyzer")
            b.set(22, 3, mz, "gt_electrolyzer")
            b.set(23, 3, mz, "gt_pipe_line")
            # West line skips Bay 3 (bay_idx == 3, Z=34..38) to keep the stairwell landing open!
            if bay_idx < 3:
                b.fill(8, 2, mz, 10, 2, mz, "@trim")
                b.set(10, 3, mz, "gt_centrifuge")
                b.set(9, 3, mz, "gt_centrifuge")
                b.set(8, 3, mz, "gt_pipe_line")
        # Overhead distribution trunks
        if bay_idx < 3:
            b.fill(2, 6, bz + 2, 10, 6, bz + 2, "gt_pipe_line")
        b.fill(21, 6, bz + 2, 29, 6, bz + 2, "gt_pipe_line")

    # Longitudinal collection trunks (West stops cleanly at Z=32 before the SW landing!)
    b.fill(7, 3, 6, 7, 3, 32, "gt_pipe_line")
    b.fill(24, 3, 6, 24, 3, 40, "gt_pipe_line")
    # Vertical conduit risers connecting Y=3 machine trunks to Y=6 overhead header & Y=9 ceiling shafts
    b.fill(7, 3, 6, 7, 6, 6, "gt_pipe_line")
    b.fill(24, 3, 6, 24, 6, 6, "gt_pipe_line")
    for bay_idx, bz in enumerate(BAY_FARM_Z):
        if bay_idx < 3:
            b.fill(2, 6, bz + 2, 2, 9, bz + 2, "gt_pipe_line")
        b.fill(29, 6, bz + 2, 29, 9, bz + 2, "gt_pipe_line")
    # Master feed trunk from Bay 16 Drawer Controller (East rear shaft Z=36) to Switchboard (Z=6)
    b.fill(29, 6, 6, 29, 6, 36, "gt_pipe_line")
    b.fill(7, 6, 6, 29, 6, 6, "gt_pipe_line")

    # =========================================================================
    # MASTER REDSTONE TOGGLE SWITCHBOARD (North Focal Wall, X=13..18, Z=5..6)
    # =========================================================================
    b.fill(12, 2, 4, 19, 2, 7, "smooth_quartz")
    b.fill(13, 3, 5, 18, 5, 5, "@pier")
    b.set(14, 4, 5, "lit_redstone_lamp")  # West Centrifuge Line toggle
    b.set(15, 4, 5, "lit_redstone_lamp")  # Master Processing Toggle
    b.set(16, 4, 5, "lit_redstone_lamp")  # Master Processing Toggle
    b.set(17, 4, 5, "lit_redstone_lamp")  # East Electrolyzer/Macerator Line toggle
    b.fill(13, 3, 6, 18, 3, 6, "chiseled_deepslate")
    b.set(15, 3, 6, "drawer_controller")  # Basement intake buffer / ME interface spot
    b.set(16, 3, 6, "if_controller")      # Power / Redstone controller console

    # =========================================================================
    # WALL-HUGGING SOUTH STAIRCASE TO BASEMENT (Z=45..46, X=11 -> X=4)
    # =========================================================================
    # Hugs the solid South wall (Z=47), zero pillar conflicts, lands cleanly into
    # the open Basement SW Landing (West Bay 3 cleared at X=4..11, Z=33..44)!
    b.clear(3, 2, 45, 11, 9, 46)
    for step in range(8):  # step 0: X=11, Y=9 ... step 7: X=4, Y=2 -> exits onto Y=1 at X=3
        sx = 11 - step
        sy = 9 - step
        if sy > 2:
            b.fill(sx, 2, 45, sx, sy - 1, 46, "@pier")
        for sz in (45, 46):
            b.place_stair(sx, sy, sz, "stone_brick", "e", upside_down=False)
    # Decorative floor inlay & properly ceiling-mounted lanterns in the open SW basement landing
    b.fill(4, 1, 34, 11, 1, 44, "@floor_a")
    b.set(6, 1, 36, "@light")
    b.set(9, 1, 42, "@light")
    b.set(4, 8, 44, "@lantern")  # hangs under solid Y=9 ceiling (never floating in shaft!)
    b.set(9, 8, 44, "@lantern")


def build_gallery() -> Build:
    register_gallery_blocks()

    b = Build(
        "Two-Story Geological Gallery + Processing Basement (15 MV Stone Lily Farms)",
        palette={
            "foundation": "deepslate_bricks",
            "pier": "deepslate_bricks",
            "pier_cap": "chiseled_deepslate",
            "trim": "stone_brick",
            "trim_chiseled": "chiseled_stone_brick",
            "wall_outer": "deepslate_tiles",
            "floor_a": "smooth_stone_double_slab",
            "floor_b": "stone_brick",
            "floor_dark": "deepslate_tiles",
            "glass": "chisel_glass_steelframe",
            "glass_crown": "botania_managlass",
            "glass_ornate": "chisel_glass_ornate_steel",
            "glass_pane": "botania_managlass_pane",
            "railing": "iron_bars",
            "light": "glowstone",
            "lantern": "lantern_hanging",
        },
    )

    O = GALLERY_OFFSET_Y  # +9 vertical offset so Basement is Y=0..9 and Gallery is Y=10..29

    # =========================================================================
    # 0. TIER-3 TOGGLEABLE PROCESSING BASEMENT (Y=0..9)
    # =========================================================================
    build_processing_basement(b)

    # =========================================================================
    # 1. GROUND FLOOR PROMENADE (Y = 1 + O = 10)
    # =========================================================================
    y_g = 1 + O  # 10
    y_m = 7 + O  # 16

    # Ground floor surface (y_g = 10)
    b.fill(0, y_g, 0, 31, y_g, 47, "@floor_b")
    b.fill(1, y_g, 1, 2, y_g, 46, "@floor_dark")
    b.fill(29, y_g, 1, 30, y_g, 46, "@floor_dark")
    for x in range(8, 24):
        for z in range(2, 46):
            if x in (8, 23) or z in PIER_Z:
                b.set(x, y_g, z, "@floor_dark")
            elif x in (14, 15, 16, 17):
                if (x in (15, 16)) and (z % 4 == 0):
                    b.set(x, y_g, z, "@trim_chiseled")
                else:
                    b.set(x, y_g, z, "@floor_a")
            elif (x + z) % 2 == 0:
                b.set(x, y_g, z, "@floor_a")
            else:
                b.set(x, y_g, z, "@floor_b")

    # Carve the wall-hugging South basement stairwell opening (X=4..11, Z=45..46)
    # Hugs the South wall (Z=47), zero pillar conflict, entry open on East side (X=12)
    b.clear(4, y_g, 45, 11, y_g, 46)
    b.fill(3, y_g + 1, 44, 11, y_g + 1, 44, "@railing")
    b.fill(3, y_g + 1, 45, 3, y_g + 1, 46, "@railing")

    # Recessed floor accent lights along the central promenade & rear corridors
    for z in (12, 20, 28, 36):
        b.set(11, y_g, z, "@light")
        b.set(20, y_g, z, "@light")
    b.set(13, y_g, 43, "@light")
    b.set(18, y_g, 43, "@light")
    for z in range(4, 46, 6):
        b.set(1, y_g, z, "@light")
        b.set(30, y_g, z, "@light")

    # =========================================================================
    # 2. OUTER ENVELOPE WALLS WITH NOISE WEATHERING & ARCHITECTURAL RELIEF (Y=10..22)
    # =========================================================================
    def _hash3(x: int, y: int, z: int) -> float:
        n = (x * 374761393 + y * 668265263 + z * 2147483647) & 0xFFFFFFFF
        n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
        return ((n ^ (n >> 16)) & 0xFFFFFF) / float(0x1000000)

    def _fbm3(x: float, y: float, z: float) -> float:
        # Smooth 2-octave 3D value noise in [0, 1]
        val, amp, freq, norm = 0.0, 1.0, 0.22, 0.0
        for _ in range(2):
            fx, fy, fz = x * freq, y * freq, z * freq
            ix, iy, iz = int(fx // 1), int(fy // 1), int(fz // 1)
            tx, ty, tz = fx - ix, fy - iy, fz - iz
            tx = tx * tx * (3.0 - 2.0 * tx)
            ty = ty * ty * (3.0 - 2.0 * ty)
            tz = tz * tz * (3.0 - 2.0 * tz)
            c000 = _hash3(ix, iy, iz);     c100 = _hash3(ix + 1, iy, iz)
            c010 = _hash3(ix, iy + 1, iz); c110 = _hash3(ix + 1, iy + 1, iz)
            c001 = _hash3(ix, iy, iz + 1); c101 = _hash3(ix + 1, iy, iz + 1)
            c011 = _hash3(ix, iy + 1, iz + 1); c111 = _hash3(ix + 1, iy + 1, iz + 1)
            c00 = c000 + (c100 - c000) * tx; c10 = c010 + (c110 - c010) * tx
            c01 = c001 + (c101 - c001) * tx; c11 = c011 + (c111 - c011) * tx
            c0 = c00 + (c10 - c00) * ty;     c1 = c01 + (c11 - c01) * ty
            val += (c0 + (c1 - c0) * tz) * amp
            norm += amp
            amp *= 0.5
            freq *= 2.1
        return val / norm

    def weathered_wall(wx: int, wy: int, wz: int) -> str:
        # Height-weighted noise gradient: organic flush mossy stone rising from flowerbeds,
        # heavier dark deepslate near base, lighter weathered bricks/tuff above
        h_frac = (wy - y_g) / 12.0
        n = _fbm3(wx, wy, wz) * 0.65 + h_frac * 0.35
        if wy <= y_g + 4:
            moss_n = _fbm3(wx * 1.4 + 17.0, wy * 0.7, wz * 1.4 + 31.0)
            moss_score = moss_n - (wy - y_g) * 0.14
            if moss_score > 0.38:
                return "mossy_cobblestone" if moss_n > 0.62 else "mossy_stone_brick"
        if n < 0.34:
            return "deepslate_tiles"
        if n < 0.62:
            return "deepslate_bricks"
        if n < 0.80:
            return "cobbled_deepslate"
        return "tuff_bricks"

    def weathered_trim(wx: int, wy: int, wz: int) -> str:
        n = _fbm3(wx * 1.3, wy, wz * 1.3)
        if n < 0.18:
            return "mossy_stone_brick"
        if n < 0.30:
            return "cracked_stone_brick"
        return "stone_brick"

    for x_wall in (0, 31):
        for wy in range(y_g, 14 + O):
            for wz in range(0, 48):
                b.set(x_wall, wy, wz, weathered_wall(x_wall, wy, wz))
        # Vertical pilasters at every pier line with chiseled caps
        for pz in (0, *PIER_Z, 47):
            b.fill(x_wall, y_g, pz, x_wall, 13 + O, pz, "@pier")
            b.set(x_wall, y_g + 1, pz, "@pier_cap")
            b.set(x_wall, y_m, pz, "@pier_cap")
            b.set(x_wall, 13 + O, pz, "@pier_cap")
        # Weathered stone-brick belt courses at Mezzanine (y_m) and Cornice (13+O)
        for wz in range(0, 48):
            if wz not in (0, *PIER_Z, 47):
                b.set(x_wall, y_m, wz, weathered_trim(x_wall, y_m, wz))
                b.set(x_wall, 13 + O, wz, weathered_trim(x_wall, 13 + O, wz))
        # Framed 3-wide clerestory / gallery windows in each bay on both floors
        for bz in BAY_FARM_Z:
            for base_y in (2 + O, 8 + O):
                # Stone sill & lintel
                b.fill(x_wall, base_y, bz + 1, x_wall, base_y, bz + 3, "@trim")
                b.fill(x_wall, base_y + 3, bz + 1, x_wall, base_y + 3, bz + 3, "@trim")
                # Center glazed mullion window
                b.fill(x_wall, base_y + 1, bz + 1, x_wall, base_y + 2, bz + 3, "@glass_pane")
                b.fill(x_wall, base_y + 1, bz + 2, x_wall, base_y + 2, bz + 2, "@pier")

    for z_wall in (0, 47):
        for wy in range(y_g, 14 + O):
            for wx in range(0, 32):
                b.set(wx, wy, z_wall, weathered_wall(wx, wy, z_wall))
        for wx in range(0, 32):
            b.set(wx, y_m, z_wall, weathered_trim(wx, y_m, z_wall))
            b.set(wx, 13 + O, z_wall, weathered_trim(wx, 13 + O, z_wall))
        for px in (6, 12, 19, 25):
            b.fill(px, y_g, z_wall, px, 13 + O, z_wall, "@pier")
            b.set(px, 2 + O, z_wall, "@pier_cap")
            b.set(px, y_m, z_wall, "@pier_cap")
            b.set(px, 13 + O, z_wall, "@pier_cap")
        b.clear(13, 2 + O, z_wall, 18, 6 + O, z_wall)
        b.place_stair(13, 6 + O, z_wall, "deepslate_brick", "w", upside_down=True)
        b.place_stair(18, 6 + O, z_wall, "deepslate_brick", "e", upside_down=True)
        b.fill(13, 9 + O, z_wall, 18, 12 + O, z_wall, "@glass_pane")
        for wx in (8, 9, 10, 21, 22, 23):
            b.fill(wx, 3 + O, z_wall, wx, 5 + O, z_wall, "@glass_pane")
            b.fill(wx, 9 + O, z_wall, wx, 11 + O, z_wall, "@glass_pane")
        # Flush stone threshold across both North (Z=0) and South (Z=47) portals
        b.fill(13, y_g, z_wall, 18, y_g, z_wall, "@floor_a")

    b.set(12, 5 + O, 46, "@lantern")
    b.set(19, 5 + O, 46, "@lantern")

    # =========================================================================
    # 3. MEZZANINE BALCONIES, RAILINGS & REAR CORRIDORS (Y = 16)
    # =========================================================================
    b.fill(1, y_m, 1, 2, y_m, 46, "@floor_dark")
    b.fill(29, y_m, 1, 30, y_m, 46, "@floor_dark")
    for z in range(4, 46, 6):
        b.set(1, y_m, z, "@light")
        b.set(30, y_m, z, "@light")

    b.fill(7, y_m, 2, 9, y_m, 45, "@floor_a")
    b.fill(22, y_m, 2, 24, y_m, 45, "@floor_a")
    b.fill(9, y_m, 2, 9, y_m, 45, "@trim")
    b.fill(22, y_m, 2, 22, y_m, 45, "@trim")
    b.fill(9, y_m + 1, 8, 9, y_m + 1, 43, "@railing")
    b.fill(22, y_m + 1, 8, 22, y_m + 1, 43, "@railing")

    b.fill(7, y_m, 1, 24, y_m, 4, "@floor_a")
    b.fill(7, y_m, 4, 24, y_m, 4, "@trim")
    b.fill(10, y_m + 1, 4, 21, y_m + 1, 4, "@railing")
    b.fill(7, y_m, 43, 24, y_m, 46, "@floor_a")
    b.fill(7, y_m, 43, 24, y_m, 43, "@trim")
    b.fill(10, y_m + 1, 43, 21, y_m + 1, 43, "@railing")

    # =========================================================================
    # 4. TWIN GRAND STAIRCASES AT NORTH END (Y = 11..16)
    # =========================================================================
    for step in range(6):
        sy = 2 + O + step
        sz = 10 - step
        b.fill(10, 2 + O, sz, 12, sy - 1, sz, "@pier")
        b.fill(19, 2 + O, sz, 21, sy - 1, sz, "@pier")
        for sx in (10, 11, 12, 19, 20, 21):
            b.place_stair(sx, sy, sz, "stone_brick", "n", upside_down=False)
        b.set(12, sy, sz, "@trim")
        b.set(19, sy, sz, "@trim")
    b.clear(10, y_m + 1, 4, 12, y_m + 1, 4)
    b.clear(19, y_m + 1, 4, 21, y_m + 1, 4)
    b.pillar(12, 11, 2 + O, 3 + O, "@pier_cap")
    b.set(12, 4 + O, 11, "lantern")
    b.pillar(19, 11, 2 + O, 3 + O, "@pier_cap")
    b.set(19, 4 + O, 11, "lantern")

    # =========================================================================
    # 5. MAIN STRUCTURAL GALLERY PIERS & BALCONY COLUMNS
    # =========================================================================
    for pz in PIER_Z:
        for px in (6, 25):
            b.pillar(px, pz, 2 + O, 13 + O, "@pier", base="@pier_cap", cap="@pier_cap")
            b.set(px, y_m, pz, "@pier_cap")
            x_lo, x_hi = (3, 5) if px == 6 else (26, 28)
            b.fill(x_lo, 2 + O, pz, x_hi, 12 + O, pz, "@wall_outer")
        for cx in (9, 22):
            b.pillar(cx, pz, 2 + O, 13 + O, "@pier", base="@pier_cap", cap="@pier_cap")
            b.set(cx, y_m, pz, "@pier_cap")
            facing = "w" if cx == 9 else "e"
            lx = cx + (1 if cx == 9 else -1)
            # Skip lower corbel & lantern at Z=8 where the North Twin Grand Staircases rise!
            if pz != 8:
                b.place_stair(lx, 6 + O, pz, "deepslate_brick", facing, upside_down=True)
                b.set(lx, 5 + O, pz, "@lantern")
            b.place_stair(lx, 12 + O, pz, "deepslate_brick", facing, upside_down=True)
            b.set(lx, 11 + O, pz, "@lantern")

    # =========================================================================
    # 6. ALL 15 STONE LILY BAYS (WITH EXHIBIT DRAWERS) + BAY 16 BULK DRAWER WALL
    # =========================================================================
    for bay_idx, z0 in enumerate(BAY_FARM_Z):
        build_stone_bay(b, "ground", "west", bay_idx, y_floor=y_g, z0=z0)
        build_stone_bay(b, "ground", "east", bay_idx, y_floor=y_g, z0=z0)
        build_stone_bay(b, "mezz", "west", bay_idx, y_floor=y_m, z0=z0)
        build_stone_bay(b, "mezz", "east", bay_idx, y_floor=y_m, z0=z0)

    # =========================================================================
    # 7. STEPPED PITCHED SIDE ROOFS & VAULTED GLASS SKYLIGHT ATRIUM (Y=22..29)
    # =========================================================================
    b.fill(0, 13 + O, 0, 9, 13 + O, 47, "@pier")
    b.fill(22, 13 + O, 0, 31, 13 + O, 47, "@pier")
    for z in range(0, 48):
        is_rib = z in (0, *PIER_Z, 47)
        b.place_stair(1, 14 + O, z, "deepslate_brick", "e", upside_down=False)
        b.place_stair(30, 14 + O, z, "deepslate_brick", "w", upside_down=False)
        b.fill(2, 14 + O, z, 8, 14 + O, z, "@pier" if is_rib else "@wall_outer")
        b.fill(23, 14 + O, z, 29, 14 + O, z, "@pier" if is_rib else "@wall_outer")
        b.place_stair(4, 15 + O, z, "deepslate_brick", "e", upside_down=False)
        b.place_stair(27, 15 + O, z, "deepslate_brick", "w", upside_down=False)
        b.fill(5, 15 + O, z, 8, 15 + O, z, "@pier" if is_rib else "@wall_outer")
        b.fill(23, 15 + O, z, 26, 15 + O, z, "@pier" if is_rib else "@wall_outer")
        b.place_slab(0, 14 + O, z, "stone_brick", top=False)
        b.place_slab(31, 14 + O, z, "stone_brick", top=False)
    for pz in (0, *PIER_Z, 47):
        b.set(0, 14 + O, pz, "@pier_cap")
        b.set(31, 14 + O, pz, "@pier_cap")
        b.fill(5, 15 + O, pz, 8, 15 + O, pz, "@trim")
        b.fill(23, 15 + O, pz, 26, 15 + O, pz, "@trim")

    for lx in (11, 15, 16, 20):
        b.set(lx, y_m, 2, "@light")
        b.set(lx, y_m, 45, "@light")

    vault_profile = [
        (0, 1), (0, 2),
        (1, 3),
        (2, 4),
        (3, 5),
        (4, 6),
        (5, 6), (6, 6),
    ]
    for z in range(0, 48):
        is_rib = z in (0, *PIER_Z, 47)
        for dx, dy in vault_profile:
            y = 13 + O + dy
            if is_rib:
                mat = "@pier"
            elif dy >= 5:
                mat = "@glass_crown"  # Botania Managlass crystal-clear crown
            else:
                mat = "@glass"        # Chisel Steel-Framed conservatory lower vault
            b.set(9 + dx, y, z, mat)
            b.set(22 - dx, y, z, mat)
        if is_rib:
            b.fill(14, 20 + O, z, 17, 20 + O, z, "@trim")

    for z_end in (0, 47):
        b.fill(10, 14 + O, z_end, 21, 15 + O, z_end, "@glass_ornate")
        b.fill(11, 16 + O, z_end, 20, 16 + O, z_end, "@glass_ornate")
        b.fill(12, 17 + O, z_end, 19, 17 + O, z_end, "@glass_ornate")
        b.fill(13, 18 + O, z_end, 18, 18 + O, z_end, "@glass_ornate")
        for mx in (12, 15, 16, 19):
            b.fill(mx, 14 + O, z_end, mx, 17 + O, z_end, "@pier")

    for cz in (12, 20, 28, 36):
        for cx in (15, 16):
            b.fill(cx, 16 + O, cz, cx, 18 + O, cz, "@railing")
            b.set(cx, 15 + O, cz, "@lantern")

    # =========================================================================
    # 8. CAMERAS (GALLERY, EXHIBIT DRAWER CLOSEUP, BAY 16 WALL, BASEMENT)
    # =========================================================================
    b.add_camera("interior_gallery", pos=(15.5, 4.2 + O, 43.0), target=(15.5, 6.5 + O, 6.0), fov=74)
    b.add_camera("bay_closeup", pos=(14.0, 3.6 + O, 25.0), target=(5.5, 3.4 + O, 20.0), fov=66)
    b.add_camera("drawer_wall", pos=(18.0, 9.6 + O, 32.0), target=(26.5, 9.6 + O, 36.0), fov=68)
    b.add_camera("basement", pos=(15.5, 4.2, 41.0), target=(15.5, 3.6, 5.0), fov=76)
    return b


def main() -> None:
    parser = argparse.ArgumentParser(description="Build Two-Story Geological Gallery + Processing Basement")
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=REPO_ROOT / "out" / "stone_lily_gallery",
        help="Output directory for JSON and .schematic",
    )
    args = parser.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)

    b = build_gallery()
    report = b.lint()
    print(f"Build: {b.name}")
    print(f"Bounds: {b.bounds()} | Blocks: {len(b.voxels)}")
    print("Lint summary:", json.dumps(report, indent=2)[:800])

    json_path = args.out_dir / "stone_lily_gallery.json"
    schem_path = args.out_dir / "stone_lily_gallery.schematic"
    b.save_json(json_path)
    b.export_schematic(schem_path)
    print(f"Saved JSON: {json_path}")
    print(f"Saved Schematic: {schem_path}")


if __name__ == "__main__":
    main()
