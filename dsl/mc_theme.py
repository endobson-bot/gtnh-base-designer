"""Architectural style transfer & instant theme re-skinner.

Transforms any finished Build into a completely different architectural theme
in one call while preserving:
  - All stair orientations (`:n`, `:s`, `:e`, `:w`, `_top`)
  - All slab variants (`_slab`, `_slab_top`)
  - All Stage 2A/2B TileEntity covers, materials, and painted facades
    (Forge Microblocks, Carpenter's Blocks, ArchitectureCraft, EnderIO)

Built-in curated themes:
  - "gothic_stone": Stone Brick, Deepslate, Spruce, Purple Glass, Lanterns
  - "thaumcraft_arcane": Arcane Stone, Voidstone, Greatwood/Dark Oak, Purple Glow
  - "elven_marble": Chisel Marble, Limestone, Quartz, Cyan/Gold Glass, Sea Lamps
  - "dwarven_basalt": Polished Blackstone, Deepslate, Nether Brass, Orange Glow
  - "industrial_lab": Chisel Lab Tile, Factory Dark, Tyrian, Cyan Neon Glow
  - "desert_citadel": Smooth Sandstone, Terracotta, Acacia/Oak, Blue Glass
"""

from __future__ import annotations

import copy
from dataclasses import dataclass
from typing import Dict, Optional

from mc_blocks import REGISTRY
from mc_dsl import Build


@dataclass(frozen=True)
class ArchitecturalTheme:
    """Semantic material roles for an architectural style."""
    name: str
    wall: str
    wall_alt: str
    trim: str
    frame: str
    roof_block: str
    roof_stair: str
    roof_slab: str
    stair_base: str
    slab_base: str
    floor: str
    floor_alt: str
    glass: str
    glass_pane: str
    accent_wool: str
    trim_wool: str
    glow: str
    lamp: str
    wall_fence: str


THEMES: Dict[str, ArchitecturalTheme] = {
    "gothic_stone": ArchitecturalTheme(
        name="gothic_stone",
        wall="stone_brick",
        wall_alt="cracked_stone_brick",
        trim="chiseled_stone_brick",
        frame="deepslate_bricks",
        roof_block="spruce_planks",
        roof_stair="spruce",
        roof_slab="deepslate_brick",
        stair_base="stone_brick",
        slab_base="stone_brick",
        floor="chisel_marble",
        floor_alt="stone_brick",
        glass="purple_stained_glass",
        glass_pane="purple_stained_glass_pane",
        accent_wool="purple_wool",
        trim_wool="yellow_wool",
        glow="chisel_glowstone_ornate",
        lamp="lantern",
        wall_fence="cobblestone_wall",
    ),
    "thaumcraft_arcane": ArchitecturalTheme(
        name="thaumcraft_arcane",
        wall="chisel_arcane",
        wall_alt="chisel_arcane_rune",
        trim="chisel_voidstone_runic_purple",
        frame="chisel_voidstone_brick",
        roof_block="dark_oak_planks",
        roof_stair="dark_oak",
        roof_slab="blackstone",
        stair_base="polished_blackstone_brick",
        slab_base="blackstone",
        floor="chisel_arcane",
        floor_alt="chisel_voidstone",
        glass="purple_stained_glass",
        glass_pane="purple_stained_glass_pane",
        accent_wool="purple_wool",
        trim_wool="magenta_wool",
        glow="color_glowstone_purple",
        lamp="soul_lantern",
        wall_fence="nether_brick_fence",
    ),
    "elven_marble": ArchitecturalTheme(
        name="elven_marble",
        wall="chisel_marble",
        wall_alt="chisel_limestone_brick",
        trim="chiseled_quartz",
        frame="chisel_limestone",
        roof_block="chisel_prismarine",
        roof_stair="birch",
        roof_slab="smooth_quartz",
        stair_base="smooth_quartz",
        slab_base="smooth_quartz",
        floor="chisel_marble",
        floor_alt="chisel_limestone",
        glass="light_blue_stained_glass",
        glass_pane="light_blue_stained_glass_pane",
        accent_wool="cyan_wool",
        trim_wool="yellow_wool",
        glow="botania_sea_lamp",
        lamp="lantern",
        wall_fence="cobblestone_wall",
    ),
    "dwarven_basalt": ArchitecturalTheme(
        name="dwarven_basalt",
        wall="polished_blackstone_bricks",
        wall_alt="deepslate_bricks",
        trim="chisel_nether_brass",
        frame="chiseled_blackstone",
        roof_block="nether_brick",
        roof_stair="nether_brick",
        roof_slab="nether_brick",
        stair_base="polished_blackstone_brick",
        slab_base="blackstone",
        floor="deepslate_bricks",
        floor_alt="chisel_bronze",
        glass="orange_stained_glass",
        glass_pane="orange_stained_glass_pane",
        accent_wool="red_wool",
        trim_wool="orange_wool",
        glow="color_glowstone_orange",
        lamp="lantern",
        wall_fence="deepslate_brick_wall",
    ),
    "industrial_lab": ArchitecturalTheme(
        name="industrial_lab",
        wall="chisel_lab_tile",
        wall_alt="chisel_lab_panel",
        trim="chisel_tyrian_plate",
        frame="chisel_factory_dark",
        roof_block="chisel_tyrian_dark",
        roof_stair="deepslate_brick",
        roof_slab="stone",
        stair_base="smooth_quartz",
        slab_base="stone",
        floor="chisel_factory_dark",
        floor_alt="chisel_lab_tile",
        glass="cyan_stained_glass",
        glass_pane="cyan_stained_glass_pane",
        accent_wool="light_blue_wool",
        trim_wool="gray_wool",
        glow="chisel_glowstone_neon",
        lamp="botania_sea_lamp",
        wall_fence="iron_bars",
    ),
    "desert_citadel": ArchitecturalTheme(
        name="desert_citadel",
        wall="smooth_sandstone",
        wall_alt="sandstone",
        trim="chiseled_sandstone",
        frame="orange_stained_clay",
        roof_block="red_stained_clay",
        roof_stair="acacia",
        roof_slab="sandstone",
        stair_base="sandstone",
        slab_base="sandstone",
        floor="chisel_limestone",
        floor_alt="sandstone",
        glass="blue_stained_glass",
        glass_pane="blue_stained_glass_pane",
        accent_wool="blue_wool",
        trim_wool="yellow_wool",
        glow="chisel_glowstone_ornate",
        lamp="lantern",
        wall_fence="cobblestone_wall",
    ),
}


def _classify_block_role(block_name: str, src: ArchitecturalTheme) -> Optional[str]:
    """Classify a block into a semantic role relative to `src` (or generic defaults)."""
    # Exact matches against source theme first
    for role in (
        "wall", "wall_alt", "trim", "frame", "roof_block", "floor", "floor_alt",
        "glass", "glass_pane", "accent_wool", "trim_wool", "glow", "lamp", "wall_fence",
    ):
        if getattr(src, role) == block_name:
            return role

    # Generic fallback classification for common architectural blocks
    if block_name in ("stone_brick", "mossy_stone_brick", "tuff_bricks"):
        return "wall"
    if block_name in ("cracked_stone_brick",):
        return "wall_alt"
    if block_name in ("chiseled_stone_brick", "chiseled_quartz", "chiseled_sandstone"):
        return "trim"
    if block_name in ("deepslate_bricks", "polished_blackstone_bricks", "chisel_voidstone_brick"):
        return "frame"
    if block_name.endswith("_stained_glass_pane"):
        return "glass_pane"
    if block_name.endswith("_stained_glass") and not block_name.startswith(("light_gray", "white", "blue", "light_blue")):
        return "glass"
    return None


def _remap_single_token(
    blk: str,
    src: ArchitecturalTheme,
    dst: ArchitecturalTheme,
    custom_map: Optional[Dict[str, str]] = None,
) -> str:
    """Remap a single block name (preserving stair/slab orientation suffixes)."""
    if custom_map and blk in custom_map:
        return custom_map[blk]

    # 1. Stairs: "<mat>_stairs:<facing>[_top]"
    if "_stairs:" in blk:
        mat, suffix = blk.split("_stairs:", 1)
        if mat == src.roof_stair:
            cand = f"{dst.roof_stair}_stairs:{suffix}"
            return cand if cand in REGISTRY else blk
        if mat == src.stair_base or mat in ("stone_brick", "deepslate_brick", "polished_blackstone_brick"):
            cand = f"{dst.stair_base}_stairs:{suffix}"
            return cand if cand in REGISTRY else blk
        return blk

    # 2. Slabs: "<mat>_slab[_top]"
    if blk.endswith("_slab") or blk.endswith("_slab_top"):
        top_sfx = "_slab_top" if blk.endswith("_slab_top") else "_slab"
        mat = blk[: -len(top_sfx)]
        if mat == src.roof_slab:
            cand = f"{dst.roof_slab}{top_sfx}"
            return cand if cand in REGISTRY else blk
        if mat == src.slab_base or mat in ("stone_brick", "deepslate_brick", "blackstone"):
            cand = f"{dst.slab_base}{top_sfx}"
            return cand if cand in REGISTRY else blk
        return blk

    # 3. Direct / semantic role mapping
    role = _classify_block_role(blk, src)
    if role is not None:
        target_blk = getattr(dst, role)
        if target_blk in REGISTRY:
            return target_blk

    return blk


def reskin_build(
    build: Build,
    target_theme: str | ArchitecturalTheme,
    *,
    source_theme: str | ArchitecturalTheme = "gothic_stone",
    custom_map: Optional[Dict[str, str]] = None,
    new_name: Optional[str] = None,
) -> Build:
    """Return a deep-copied Build re-skinned to `target_theme`.

    Preserves all geometry, stair/slab orientations, Stage 2A/2B TileEntity
    covers/materials, cameras, and zones. Natural terrain blocks (grass, dirt,
    leaves, stone, water) are intentionally left untouched.
    """
    src = THEMES[source_theme] if isinstance(source_theme, str) else source_theme
    dst = THEMES[target_theme] if isinstance(target_theme, str) else target_theme

    out = copy.deepcopy(build)
    out.name = new_name or f"{build.name}_{dst.name}"

    # Remap Stage 1 voxels
    for pos, blk in list(out.voxels.items()):
        new_blk = _remap_single_token(blk, src, dst, custom_map)
        if new_blk != blk:
            out.voxels[pos] = new_blk

    # Remap Stage 2A/2B TileEntity material references (covers, painted blocks, microblocks)
    def _remap_te_dict(obj):
        if isinstance(obj, dict):
            for k, v in list(obj.items()):
                if k in ("material", "cover", "facade", "block", "base_block") and isinstance(v, str):
                    obj[k] = _remap_single_token(v, src, dst, custom_map)
                else:
                    _remap_te_dict(v)
        elif isinstance(obj, list):
            for item in obj:
                _remap_te_dict(item)

    for te in out.tile_entities:
        if hasattr(te, "data"):
            _remap_te_dict(te.data)
        elif isinstance(te, dict):
            _remap_te_dict(te)

    return out
