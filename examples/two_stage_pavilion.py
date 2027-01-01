"""Two-Stage GTNH Pavilion Demo: Stage 1 Shell + Stage 2 Microblocks, ArchitectureCraft, Carpenter's & EnderIO.

Demonstrates the full two-stage workflow:
  - Stage 1: Clean 16x16 chunk-aligned structural masonry & timber shell (printer-safe).
  - Stage 2A: Forge Microblocks (wainscoting, cornice moldings, hollow floor cable covers, window mullions),
              ArchitectureCraft (round columns, curved doorway arches, roof slopes),
              Carpenter's Blocks (illuminated sloped roof eaves).
  - Stage 2B: EnderIO Painted Glowstone (flush seamless floor lighting) + GregTech controller mockup.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "dsl"))

from mc_dsl import Build
from mc_schematic import NBTByte, NBTInt


def build_two_stage_pavilion() -> Build:
    b = Build(
        "gtnh_two_stage_pavilion",
        palette={
            "foundation": "deepslate_bricks",
            "wall": "chisel_marble",
            "trim": "polished_blackstone_bricks",
            "wood": "spruce_planks",
            "frame": "dark_oak_log_y",
            "floor_a": "smooth_stone_double_slab",
            "floor_b": "deepslate_tiles",
            "glass": "cyan_stained_glass_pane",
            "roof": "deepslate_tile",
            "accent": "chisel_nether_brass",
        },
    )

    # ------------------------------------------------------------------
    # STAGE 1: Structural Shell (16x16 chunk-aligned: x=0..15, z=0..15)
    # ------------------------------------------------------------------
    # Floor with decorative border
    b.fill(0, 0, 0, 15, 0, 15, "@floor_a")
    b.hollow_box(0, 0, 0, 15, 0, 15, "@floor_b", floor=False, ceiling=False)
    b.hollow_box(2, 0, 2, 13, 0, 13, "@foundation", floor=False, ceiling=False)

    # Corner structural piers & foundation plinth
    for cx in (1, 14):
        for cz in (1, 14):
            b.pillar(cx, cz, 1, 7, "@foundation", base="@trim", cap="@trim")

    # Recessed marble walls (leaving 4-wide doorway on South z=14 and tall windows on E/W/N)
    for x in range(2, 14):
        for y in range(1, 7):
            # North wall (z=1)
            if 5 <= x <= 10 and 2 <= y <= 5:
                b.set(x, y, 1, "@glass")
            else:
                b.set(x, y, 1, "@wall" if y > 1 else "@foundation")
            # South facade (z=14) with grand 4-wide portal (x=6..9, y=1..5)
            if 6 <= x <= 9 and 1 <= y <= 5:
                continue
            b.set(x, y, 14, "@wall" if y > 1 else "@foundation")

    for z in range(2, 14):
        for y in range(1, 7):
            is_win = (4 <= z <= 6 or 9 <= z <= 11) and (2 <= y <= 5)
            for wx in (1, 14):
                if is_win:
                    b.set(wx, y, z, "@glass")
                else:
                    b.set(wx, y, z, "@wall" if y > 1 else "@foundation")

    # Top wall plate & ceiling ring
    b.hollow_box(1, 7, 1, 14, 7, 14, "@trim", floor=False, ceiling=False)
    b.fill(2, 7, 2, 13, 7, 13, "@wood")

    # Stage 1 pitched roof core (leaving eave rows for Stage 2A slopes!)
    b.gable_roof_z(1, 14, 1, 14, y_eave=8, stair_material="@roof", trim_material="polished_blackstone_brick", gable_fill="@wall")

    # ------------------------------------------------------------------
    # STAGE 2A: Forge Microblocks, ArchitectureCraft & Carpenter's Blocks
    # ------------------------------------------------------------------
    # 1. ArchitectureCraft round classical pillars flanking the South entrance & corners
    for px in (4, 11):
        b.arch_shape(px, 1, 15, "pillar_base", "@wall")
        for py in range(2, 6):
            b.arch_shape(px, py, 15, "pillar", "@wall")
        b.arch_shape(px, 6, 15, "doric_capital", "@wall")

    # 2. ArchitectureCraft curved doorway arch spanning the South portal (x=6..9, y=5, z=14)
    b.arch_shape(6, 5, 14, "arch_d2", "@trim", side=0, turn=0)
    b.arch_shape(9, 5, 14, "arch_d2", "@trim", side=0, turn=2)
    b.arch_shape(7, 5, 14, "arch_d1", "@accent", side=0, turn=0)
    b.arch_shape(8, 5, 14, "arch_d1", "@accent", side=0, turn=0)

    # 3. Carpenter's Blocks illuminated eave slopes along East & West overhangs (x=0 and x=15)
    for z in range(1, 15):
        glow = (z in (3, 7, 8, 12))
        b.carpenter_slope(0, 7, z, "wedge_e_top", "@trim", glowstone=glow)
        b.carpenter_slope(15, 7, z, "wedge_w_top", "@trim", glowstone=glow)

    # 4. Forge Microblocks: Interior crown molding cornice ring at y=6
    b.micro_cornice_ring(2, 2, 13, 13, y=6, material="@accent", thickness=1, edge_pos="top")

    # 5. Forge Microblocks: Interior wainscoting (2px panels + 4px cap strips) along interior walls
    b.micro_wainscot(2, 2, 13, 2, y=1, face="n", panel_material="@wood", cap_material="@accent")
    b.micro_wainscot(2, 2, 2, 13, y=1, face="w", panel_material="@wood", cap_material="@accent")
    b.micro_wainscot(13, 2, 13, 13, y=1, face="e", panel_material="@wood", cap_material="@accent")

    # 6. Forge Microblocks: Exterior decorative trim strips & brass corner bosses on South facade
    for x in (2, 3, 5, 10, 12, 13):
        b.micro_strip(x, 6, 15, "top_n", "@accent", thickness=1)
        b.micro_cover(x, 1, 15, "n", "@trim", thickness=1)
    # Center vertical mullions in front of North window
    for y in range(2, 6):
        b.micro_post(7, y, 0, "y", "@trim", thickness=1)
        b.micro_post(8, y, 0, "y", "@trim", thickness=1)

    # 7. Forge Microblocks: Hollow floor cable-chase access panels in center aisle
    for z in range(4, 12, 2):
        b.micro_hollow(7, 0, z, "u", "@trim", thickness=2)
        b.micro_hollow(8, 0, z, "u", "@trim", thickness=2)

    # ------------------------------------------------------------------
    # STAGE 2B: EnderIO Painted Glowstone & GregTech Machine Mockup
    # ------------------------------------------------------------------
    # Flush seamless floor lighting (looks like smooth stone, emits light 15!)
    for lx in (4, 11):
        for lz in (4, 8, 11):
            b.enderio_painted(lx, 0, lz, "glowstone", "@floor_a")
    # Ceiling painted glowstone strips
    for lx in (5, 10):
        for lz in (5, 10):
            b.enderio_painted(lx, 7, lz, "glowstone", "@wood")

    # GregTech machine mockup centerpiece (Visual placeholder for beauty shots & Stage 2B guide)
    b.tile_entity(
        7, 1, 4,
        mc_name="gregtech:gt.blockmachines",
        te_id="BaseMetaTileEntity",
        nbt={"mID": NBTInt(1154), "mFacing": NBTByte(3)},
        preview_like="chisel_tyrian_blue",
        label="GT Multiblock Controller Mockup (mID=1154)",
        details=["Block: gregtech:gt.blockmachines", "TE: BaseMetaTileEntity (mID=1154)", "Stage 2B: Place manually in survival"],
    )

    # Cameras
    b.add_camera("interior", pos=(7.8, 2.6, 12.2), target=(7.5, 3.2, 2.0), fov=74)
    b.add_camera("portal_closeup", pos=(12.5, 4.0, 21.5), target=(7.5, 3.8, 14.0), fov=55)

    return b


if __name__ == "__main__":
    out_dir = REPO_ROOT / "out" / "two_stage_pavilion"
    b = build_two_stage_pavilion()
    bundle = b.export_two_stage(out_dir)
    lint = b.lint()
    print(json.dumps({"lint": lint, "bundle": bundle}, indent=2))
