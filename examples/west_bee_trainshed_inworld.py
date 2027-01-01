"""Composite the Option 2 West Bee Train-Shed Apiary Hall directly onto the real GTNH
server world terrain (including the main base south facade, existing bee terrace, snowy
hillside, and frozen lake shoreline) for Three.js multi-angle rendering & interactive
3D Walk-Mode inspection.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Dict, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "dsl"))
sys.path.insert(0, str(REPO_ROOT / "world_sync"))
sys.path.insert(0, str(REPO_ROOT / "examples"))

from anvil_reader import WorldSave  # noqa: E402
from mc_blocks import REGISTRY  # noqa: E402
from mc_dsl import Build  # noqa: E402
from west_bee_trainshed import (  # noqa: E402
    ORIGIN_X,
    ORIGIN_Y,
    ORIGIN_Z,
    build_west_bee_trainshed,
)

# Real-world bounding box around the Train Shed + Main Base south side + frozen lake shoreline
BOX_X1, BOX_X2 = -64, 40
BOX_Y1, BOX_Y2 = 60, 128
BOX_Z1, BOX_Z2 = 96, 162

# Map common GTNH / vanilla world blocks to registered mc_blocks aliases for crisp Three.js rendering
WORLD_BLOCK_MAP: Dict[str, str] = {
    "minecraft:grass": "grass",
    "minecraft:dirt": "dirt",
    "minecraft:stone": "stone",
    "minecraft:cobblestone": "cobblestone",
    "minecraft:gravel": "gravel",
    "minecraft:sand": "sand",
    "minecraft:snow": "snow_block",
    "minecraft:snow_layer": "snow_block",
    "minecraft:ice": "light_blue_stained_glass",
    "minecraft:packed_ice": "light_blue_stained_glass",
    "minecraft:water": "blue_stained_glass",
    "minecraft:flowing_water": "blue_stained_glass",
    "minecraft:log": "spruce_log_y",
    "minecraft:log2": "dark_oak_log_y",
    "minecraft:leaves": "spruce_leaves",
    "minecraft:leaves2": "dark_oak_leaves",
    "minecraft:planks": "oak_planks",
    "minecraft:stonebrick": "stone_brick",
    "minecraft:brick_block": "bricks",
    "minecraft:glass": "glass",
    "minecraft:stained_glass": "light_gray_stained_glass",
    "minecraft:cobblestone_wall": "cobblestone_wall",
    "minecraft:fence": "oak_fence",
    "minecraft:torch": "torch",
    "minecraft:chest": "oak_planks",
    "chisel:marble": "quartz_block",
    "chisel:concrete": "light_gray_stained_clay",
    "chisel:stonebricksmooth": "stone_brick",
    "etfuturum:cobbled_deepslate": "cobbled_deepslate",
    "etfuturum:deepslate": "deepslate",
    "Forestry:alveary": "tc_amber_brick",
    "Forestry:apiculture": "oak_planks",
    "gregtech:gt.blockmachines": "chisel_factory_dark",
    "StorageDrawers:fullDrawers1": "spruce_planks",
}

SKIP_WORLD_BLOCKS = {
    "minecraft:air",
    "minecraft:tallgrass",
    "minecraft:double_plant",
    "minecraft:yellow_flower",
    "minecraft:red_flower",
    "BiomesOPlenty:flowers",
    "BiomesOPlenty:foliage",
    "BiomesOPlenty:plants",
}


def _map_world_block(mc_name: str, meta: int) -> str | None:
    if mc_name in SKIP_WORLD_BLOCKS:
        return None
    if mc_name in WORLD_BLOCK_MAP:
        return WORLD_BLOCK_MAP[mc_name]
    # Try direct match on stripped name
    short = mc_name.split(":", 1)[-1]
    if short in REGISTRY:
        return short
    if "ore" in mc_name.lower() or "stone" in mc_name.lower():
        return "stone"
    if "wood" in mc_name.lower() or "plank" in mc_name.lower() or "slab" in mc_name.lower():
        return "spruce_planks"
    if "leaf" in mc_name.lower() or "leaves" in mc_name.lower():
        return "spruce_leaves"
    if "glass" in mc_name.lower():
        return "glass"
    if "brick" in mc_name.lower():
        return "stone_brick"
    return "stone"


def build_inworld_composite(world_dir: Path) -> Build:
    ws = WorldSave(str(world_dir))
    region = ws.extract_region(BOX_X1, BOX_Y1, BOX_Z1, BOX_X2, BOX_Y2, BOX_Z2, dim=0, name="trainshed_context")

    # Build Train Shed in local coordinates (origin = ORIGIN_X, ORIGIN_Y, ORIGIN_Z)
    shed = build_west_bee_trainshed()
    (s_min, s_max) = shed.bounds()

    # Composite into a single Build in shifted local coordinates: (wx - BOX_X1, wy - BOX_Y1, wz - BOX_Z1)
    comp = Build("west_bee_trainshed_inworld")

    # Helper to check if a world voxel is inside the Train Shed's interior clearance box
    def _in_shed_clearance(wx: int, wy: int, wz: int) -> bool:
        lx, ly, lz = wx - ORIGIN_X, wy - ORIGIN_Y, wz - ORIGIN_Z
        # Clear hillside dirt/snow inside the main hall & east gallery footprints
        if 0 <= lx <= 48 and 1 <= lz <= 27 and 3 <= ly <= 27:
            return True
        if 49 <= lx <= 64 and 11 <= lz <= 17 and 10 <= ly <= 25:
            return True
        return False

    # 1. Copy exposed surface + architecture voxels from real world (skip deep buried rock to keep mesh fast!)
    voxels = region.voxels
    for (wx, wy, wz), (mc_name, meta, _bl, _sl) in voxels.items():
        if _in_shed_clearance(wx, wy, wz):
            continue
        mapped = _map_world_block(mc_name, meta)
        if mapped is None:
            continue
        # Cull completely buried underground blocks (all 6 neighbors present & solid) to keep 3D viewer snappy
        if wy < 85 and mc_name in ("minecraft:stone", "minecraft:dirt", "minecraft:gravel"):
            buried = True
            for dx, dy, dz in ((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)):
                nb = voxels.get((wx + dx, wy + dy, wz + dz))
                if nb is None or nb[0] in SKIP_WORLD_BLOCKS or nb[0] == "minecraft:snow_layer":
                    buried = False
                    break
            if buried:
                continue
        comp.set(wx - BOX_X1, wy - BOX_Y1, wz - BOX_Z1, mapped)

    # 2. Overlay the Train Shed at (ORIGIN_X, ORIGIN_Y, ORIGIN_Z)
    for (lx, ly, lz), alias in shed.voxels.items():
        wx, wy, wz = lx + ORIGIN_X, ly + ORIGIN_Y, lz + ORIGIN_Z
        comp.set(wx - BOX_X1, wy - BOX_Y1, wz - BOX_Z1, alias)

    # 3. Extend Train Shed foundation piers cleanly down into sloping hillside if any gap exists below ORIGIN_Y
    for (lx, ly, lz), alias in shed.voxels.items():
        if ly == 0 and alias in ("deepslate_bricks", "tuff_bricks"):
            wx, wz = lx + ORIGIN_X, lz + ORIGIN_Z
            for wy in range(ORIGIN_Y - 1, BOX_Y1, -1):
                if comp.get(wx - BOX_X1, wy - BOX_Y1, wz - BOX_Z1) is not None:
                    break
                comp.set(wx - BOX_X1, wy - BOX_Y1, wz - BOX_Z1, "deepslate_bricks")

    # 4. In-world exterior & walk-up cameras (in composite local coords = world - (BOX_X1, BOX_Y1, BOX_Z1))
    def wpos(wx: float, wy: float, wz: float) -> Tuple[float, float, float]:
        return (wx - BOX_X1, wy - BOX_Y1, wz - BOX_Z1)

    comp.add_camera("inworld_sw_lake", pos=wpos(-62.0, 92.0, 160.0), target=wpos(-10.0, 82.0, 124.0), fov=58.0)
    comp.add_camera("inworld_se_base", pos=wpos(38.0, 102.0, 160.0), target=wpos(-12.0, 82.0, 126.0), fov=58.0)
    comp.add_camera("inworld_overlook", pos=wpos(0.0, 83.6, 129.0), target=wpos(-36.0, 78.5, 129.0), fov=74.0)
    comp.add_camera("inworld_terrace_entry", pos=wpos(24.0, 89.6, 120.0), target=wpos(6.0, 83.0, 129.0), fov=72.0)

    return comp


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--world-dir", default="out/server_snapshot/world/World")
    ap.add_argument("--out-dir", default="out/west_bee_trainshed_inworld")
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    comp = build_inworld_composite(Path(args.world_dir))
    json_path = out_dir / "west_bee_trainshed_inworld.json"
    comp.save_json(str(json_path))
    print(f"Saved in-world composite: {json_path} ({len(comp.voxels)} voxels)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
