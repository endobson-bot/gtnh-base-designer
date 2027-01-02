"""Vanilla Minecraft 1.7.10 block catalog for GTNH base design & Schematica export.

Every entry maps a human-friendly alias (or canonical 'minecraft:<name>:<meta>')
to exact 1.7.10 numeric block ID, metadata (0-15), shape, rendering properties,
and light emission. Designed to be cleanly extensible for modded GTNH blocks.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


@dataclass(frozen=True)
class BlockSpec:
    alias: str
    mc_name: str  # e.g. "minecraft:stonebrick"
    block_id: int  # 1.7.10 numeric ID
    meta: int = 0
    shape: str = "full"  # full, slab_bottom, slab_top, stair, fence, wall, pane, glass, pillar, torch, carpet, bars, trapdoor, cross, air
    facing: str = ""  # n, s, e, w, y, x, z (for stairs/logs/pillars/torches)
    upside_down: bool = False
    occludes: bool = True  # opaque full cube for AO & face culling
    light: int = 0  # 0-15 light emission
    tex_key: str = ""  # procedural/atlas texture key
    color: Tuple[int, int, int] = (180, 180, 180)
    alpha: float = 1.0
    label: str = ""
    has_tile_entity: bool = False
    usable: bool = True
    has_recipe: bool = False

    def display_name(self) -> str:
        return self.label or self.alias.replace("_", " ").title()


# Core registry: alias -> BlockSpec
REGISTRY: Dict[str, BlockSpec] = {}
# Reverse lookup: (block_id, meta) -> alias
ID_META_TO_ALIAS: Dict[Tuple[int, int], str] = {}
# Name lookup: mc_name -> block_id
MC_NAME_TO_ID: Dict[str, int] = {}


def register_block(spec: BlockSpec) -> BlockSpec:
    REGISTRY[spec.alias] = spec
    ID_META_TO_ALIAS.setdefault((spec.block_id, spec.meta), spec.alias)
    MC_NAME_TO_ID.setdefault(spec.mc_name, spec.block_id)
    return spec


# ---------------------------------------------------------------------------
# Color palette for 1.7.10 wool / stained clay / stained glass / carpet
# ---------------------------------------------------------------------------
DYE_COLORS: Tuple[Tuple[str, int, Tuple[int, int, int], Tuple[int, int, int]], ...] = (
    # (name, meta, wool/glass rgb, hardened_clay rgb)
    ("white", 0, (221, 221, 221), (209, 178, 161)),
    ("orange", 1, (219, 125, 62), (161, 83, 37)),
    ("magenta", 2, (179, 80, 188), (149, 88, 108)),
    ("light_blue", 3, (107, 138, 201), (113, 108, 137)),
    ("yellow", 4, (177, 166, 39), (186, 133, 35)),
    ("lime", 5, (65, 174, 56), (103, 117, 52)),
    ("pink", 6, (208, 132, 153), (161, 78, 78)),
    ("gray", 7, (64, 64, 64), (57, 42, 35)),
    ("light_gray", 8, (154, 161, 161), (135, 106, 97)),
    ("cyan", 9, (46, 110, 137), (86, 91, 91)),
    ("purple", 10, (126, 61, 181), (118, 70, 86)),
    ("blue", 11, (46, 56, 141), (74, 59, 91)),
    ("brown", 12, (79, 50, 31), (77, 51, 35)),
    ("green", 13, (53, 70, 27), (76, 83, 42)),
    ("red", 14, (150, 52, 48), (143, 61, 46)),
    ("black", 15, (25, 22, 22), (37, 22, 16)),
)

WOOD_SPECIES: Tuple[Tuple[str, int, Tuple[int, int, int], Tuple[int, int, int]], ...] = (
    # (name, planks_meta, planks_rgb, bark_rgb)
    ("oak", 0, (162, 130, 78), (102, 81, 50)),
    ("spruce", 1, (103, 77, 46), (58, 37, 16)),
    ("birch", 2, (195, 179, 123), (216, 214, 208)),
    ("jungle", 3, (153, 110, 76), (86, 67, 27)),
    ("acacia", 4, (169, 91, 51), (103, 97, 87)),
    ("dark_oak", 5, (66, 43, 20), (50, 37, 21)),
)


def _init_vanilla_1710() -> None:
    # Air
    register_block(BlockSpec("air", "minecraft:air", 0, 0, shape="air", occludes=False, tex_key="air", color=(0, 0, 0), alpha=0.0, label="Air"))

    # Core stone & masonry
    register_block(BlockSpec("stone", "minecraft:stone", 1, 0, tex_key="stone", color=(125, 125, 125), label="Stone"))
    register_block(BlockSpec("grass", "minecraft:grass", 2, 0, tex_key="grass", color=(105, 152, 72), label="Grass Block"))
    register_block(BlockSpec("dirt", "minecraft:dirt", 3, 0, tex_key="dirt", color=(134, 96, 67), label="Dirt"))
    register_block(BlockSpec("cobblestone", "minecraft:cobblestone", 4, 0, tex_key="cobblestone", color=(122, 122, 122), label="Cobblestone"))
    register_block(BlockSpec("mossy_cobblestone", "minecraft:mossy_cobblestone", 48, 0, tex_key="mossy_cobblestone", color=(100, 122, 95), label="Mossy Cobblestone"))
    register_block(BlockSpec("bedrock", "minecraft:bedrock", 7, 0, tex_key="bedrock", color=(84, 84, 84), label="Bedrock"))
    register_block(BlockSpec("sand", "minecraft:sand", 12, 0, tex_key="sand", color=(219, 211, 160), label="Sand"))
    register_block(BlockSpec("gravel", "minecraft:gravel", 13, 0, tex_key="gravel", color=(130, 127, 126), label="Gravel"))

    # Sandstone
    register_block(BlockSpec("sandstone", "minecraft:sandstone", 24, 0, tex_key="sandstone", color=(217, 209, 157), label="Sandstone"))
    register_block(BlockSpec("chiseled_sandstone", "minecraft:sandstone", 24, 1, tex_key="chiseled_sandstone", color=(214, 205, 152), label="Chiseled Sandstone"))
    register_block(BlockSpec("smooth_sandstone", "minecraft:sandstone", 24, 2, tex_key="smooth_sandstone", color=(222, 214, 164), label="Smooth Sandstone"))

    # Stone bricks
    register_block(BlockSpec("stone_brick", "minecraft:stonebrick", 98, 0, tex_key="stone_brick", color=(122, 122, 122), label="Stone Bricks"))
    register_block(BlockSpec("mossy_stone_brick", "minecraft:stonebrick", 98, 1, tex_key="mossy_stone_brick", color=(106, 118, 98), label="Mossy Stone Bricks"))
    register_block(BlockSpec("cracked_stone_brick", "minecraft:stonebrick", 98, 2, tex_key="cracked_stone_brick", color=(116, 116, 116), label="Cracked Stone Bricks"))
    register_block(BlockSpec("chiseled_stone_brick", "minecraft:stonebrick", 98, 3, tex_key="chiseled_stone_brick", color=(118, 118, 118), label="Chiseled Stone Bricks"))

    # Bricks, Nether, Obsidian, Clay, Metals, Quartz
    register_block(BlockSpec("bricks", "minecraft:brick_block", 45, 0, tex_key="bricks", color=(146, 86, 70), label="Bricks"))
    register_block(BlockSpec("obsidian", "minecraft:obsidian", 49, 0, tex_key="obsidian", color=(20, 18, 29), label="Obsidian"))
    register_block(BlockSpec("nether_brick", "minecraft:nether_brick", 112, 0, tex_key="nether_brick", color=(44, 22, 26), label="Nether Brick"))
    register_block(BlockSpec("clay", "minecraft:clay", 82, 0, tex_key="clay", color=(158, 164, 176), label="Clay Block"))
    register_block(BlockSpec("hardened_clay", "minecraft:hardened_clay", 172, 0, tex_key="hardened_clay", color=(150, 92, 66), label="Hardened Clay"))
    register_block(BlockSpec("snow_block", "minecraft:snow", 80, 0, tex_key="snow", color=(239, 251, 251), label="Snow Block"))
    register_block(BlockSpec("packed_ice", "minecraft:packed_ice", 174, 0, tex_key="packed_ice", color=(165, 194, 245), label="Packed Ice"))

    register_block(BlockSpec("iron_block", "minecraft:iron_block", 42, 0, tex_key="iron_block", color=(219, 219, 219), label="Block of Iron"))
    register_block(BlockSpec("gold_block", "minecraft:gold_block", 41, 0, tex_key="gold_block", color=(249, 236, 78), label="Block of Gold"))
    register_block(BlockSpec("lapis_block", "minecraft:lapis_block", 22, 0, tex_key="lapis_block", color=(29, 71, 165), label="Lapis Lazuli Block"))
    register_block(BlockSpec("diamond_block", "minecraft:diamond_block", 57, 0, tex_key="diamond_block", color=(97, 219, 213), label="Block of Diamond"))
    register_block(BlockSpec("emerald_block", "minecraft:emerald_block", 133, 0, tex_key="emerald_block", color=(81, 217, 117), label="Block of Emerald"))
    register_block(BlockSpec("redstone_block", "minecraft:redstone_block", 152, 0, tex_key="redstone_block", color=(171, 27, 9), label="Block of Redstone"))
    register_block(BlockSpec("coal_block", "minecraft:coal_block", 173, 0, tex_key="coal_block", color=(21, 21, 21), label="Block of Coal"))

    # Quartz (1.7.10: 0=block, 1=chiseled, 2=pillar_y, 3=pillar_x, 4=pillar_z)
    register_block(BlockSpec("quartz_block", "minecraft:quartz_block", 155, 0, tex_key="quartz_block", color=(236, 233, 226), label="Block of Quartz"))
    register_block(BlockSpec("chiseled_quartz", "minecraft:quartz_block", 155, 1, tex_key="chiseled_quartz", color=(232, 229, 222), label="Chiseled Quartz"))
    register_block(BlockSpec("quartz_pillar", "minecraft:quartz_block", 155, 2, shape="pillar", facing="y", tex_key="quartz_pillar", color=(235, 232, 225), label="Pillar Quartz (Y)"))
    register_block(BlockSpec("quartz_pillar_y", "minecraft:quartz_block", 155, 2, shape="pillar", facing="y", tex_key="quartz_pillar", color=(235, 232, 225), label="Pillar Quartz (Y)"))
    register_block(BlockSpec("quartz_pillar_x", "minecraft:quartz_block", 155, 3, shape="pillar", facing="x", tex_key="quartz_pillar", color=(235, 232, 225), label="Pillar Quartz (X)"))
    register_block(BlockSpec("quartz_pillar_z", "minecraft:quartz_block", 155, 4, shape="pillar", facing="z", tex_key="quartz_pillar", color=(235, 232, 225), label="Pillar Quartz (Z)"))

    # Double smooth stone slab (iconic 1.7.10 decorative block: 43:8)
    register_block(BlockSpec("smooth_stone_double_slab", "minecraft:double_stone_slab", 43, 8, tex_key="smooth_stone", color=(163, 163, 163), label="Smooth Stone (Double Slab)"))
    register_block(BlockSpec("stone_double_slab", "minecraft:double_stone_slab", 43, 0, tex_key="stone_slab", color=(155, 155, 155), label="Stone Double Slab"))

    # Lighting
    register_block(BlockSpec("glowstone", "minecraft:glowstone", 89, 0, tex_key="glowstone", light=15, color=(230, 198, 118), label="Glowstone"))
    register_block(BlockSpec("redstone_lamp", "minecraft:redstone_lamp", 123, 0, tex_key="redstone_lamp_off", light=0, color=(100, 62, 34), label="Redstone Lamp (Off)"))
    register_block(BlockSpec("lit_redstone_lamp", "minecraft:lit_redstone_lamp", 124, 0, tex_key="redstone_lamp_on", light=15, color=(224, 178, 108), label="Redstone Lamp (Lit)"))
    register_block(BlockSpec("jack_o_lantern", "minecraft:lit_pumpkin", 91, 0, tex_key="glowstone", light=15, color=(216, 134, 34), label="Jack o'Lantern"))
    register_block(BlockSpec("torch", "minecraft:torch", 50, 5, shape="torch", facing="y", occludes=False, light=14, tex_key="torch", color=(255, 210, 90), label="Torch"))
    register_block(BlockSpec("beacon", "minecraft:beacon", 138, 0, shape="glass", occludes=False, light=15, tex_key="beacon", color=(130, 232, 224), alpha=0.85, label="Beacon"))

    # Functional / decorative accents
    register_block(BlockSpec("bookshelf", "minecraft:bookshelf", 47, 0, tex_key="bookshelf", color=(144, 106, 62), label="Bookshelf"))
    register_block(BlockSpec("crafting_table", "minecraft:crafting_table", 58, 0, tex_key="oak_planks", color=(140, 98, 57), label="Crafting Table"))
    register_block(BlockSpec("glass", "minecraft:glass", 20, 0, shape="glass", occludes=False, tex_key="glass", color=(205, 235, 245), alpha=0.35, label="Glass"))
    register_block(BlockSpec("glass_pane", "minecraft:glass_pane", 102, 0, shape="pane", occludes=False, tex_key="glass", color=(205, 235, 245), alpha=0.4, label="Glass Pane"))
    register_block(BlockSpec("iron_bars", "minecraft:iron_bars", 101, 0, shape="bars", occludes=False, tex_key="iron_bars", color=(145, 148, 152), alpha=0.85, label="Iron Bars"))
    register_block(BlockSpec("fence", "minecraft:fence", 85, 0, shape="fence", occludes=False, tex_key="oak_planks", color=(162, 130, 78), label="Oak Fence"))
    register_block(BlockSpec("oak_fence", "minecraft:fence", 85, 0, shape="fence", occludes=False, tex_key="oak_planks", color=(162, 130, 78), label="Oak Fence"))
    register_block(BlockSpec("nether_brick_fence", "minecraft:nether_brick_fence", 113, 0, shape="fence", occludes=False, tex_key="nether_brick", color=(44, 22, 26), label="Nether Brick Fence"))
    register_block(BlockSpec("cobblestone_wall", "minecraft:cobblestone_wall", 139, 0, shape="wall", occludes=False, tex_key="cobblestone", color=(122, 122, 122), label="Cobblestone Wall"))
    register_block(BlockSpec("mossy_cobblestone_wall", "minecraft:cobblestone_wall", 139, 1, shape="wall", occludes=False, tex_key="mossy_cobblestone", color=(100, 122, 95), label="Mossy Cobblestone Wall"))
    register_block(BlockSpec("trapdoor", "minecraft:trapdoor", 96, 0, shape="slab_bottom", occludes=False, tex_key="oak_planks", color=(142, 108, 62), label="Trapdoor"))

    # Planks, Logs (Y/X/Z), Leaves
    for species, pmeta, prgb, brgb in WOOD_SPECIES:
        register_block(BlockSpec(f"{species}_planks", "minecraft:planks", 5, pmeta, tex_key=f"{species}_planks", color=prgb, label=f"{species.replace('_', ' ').title()} Planks"))
        if pmeta < 4:
            log_id, log_name, base_m = 17, "minecraft:log", pmeta
            leaf_id, leaf_name, leaf_m = 18, "minecraft:leaves", pmeta | 4  # +4 = no decay
        else:
            log_id, log_name, base_m = 162, "minecraft:log2", pmeta - 4
            leaf_id, leaf_name, leaf_m = 161, "minecraft:leaves2", (pmeta - 4) | 4

        register_block(BlockSpec(f"{species}_log", log_name, log_id, base_m, shape="pillar", facing="y", tex_key=f"{species}_log", color=brgb, label=f"{species.replace('_', ' ').title()} Log"))
        register_block(BlockSpec(f"{species}_log_y", log_name, log_id, base_m, shape="pillar", facing="y", tex_key=f"{species}_log", color=brgb, label=f"{species.replace('_', ' ').title()} Log (Y)"))
        register_block(BlockSpec(f"{species}_log_x", log_name, log_id, base_m | 4, shape="pillar", facing="x", tex_key=f"{species}_log", color=brgb, label=f"{species.replace('_', ' ').title()} Log (X)"))
        register_block(BlockSpec(f"{species}_log_z", log_name, log_id, base_m | 8, shape="pillar", facing="z", tex_key=f"{species}_log", color=brgb, label=f"{species.replace('_', ' ').title()} Log (Z)"))
        register_block(BlockSpec(f"{species}_leaves", leaf_name, leaf_id, leaf_m, shape="full", occludes=False, tex_key="leaves", color=(66, 114, 48), alpha=0.92, label=f"{species.replace('_', ' ').title()} Leaves"))

    # Wool, Stained Clay, Stained Glass, Stained Glass Pane, Carpet
    for dye, meta, wrgb, crgb in DYE_COLORS:
        title = dye.replace("_", " ").title()
        register_block(BlockSpec(f"{dye}_wool", "minecraft:wool", 35, meta, tex_key="wool", color=wrgb, label=f"{title} Wool"))
        register_block(BlockSpec(f"{dye}_stained_clay", "minecraft:stained_hardened_clay", 159, meta, tex_key="hardened_clay", color=crgb, label=f"{title} Stained Clay"))
        register_block(BlockSpec(f"{dye}_stained_glass", "minecraft:stained_glass", 95, meta, shape="glass", occludes=False, tex_key="stained_glass", color=wrgb, alpha=0.42, label=f"{title} Stained Glass"))
        register_block(BlockSpec(f"{dye}_stained_glass_pane", "minecraft:stained_glass_pane", 160, meta, shape="pane", occludes=False, tex_key="stained_glass", color=wrgb, alpha=0.48, label=f"{title} Stained Glass Pane"))
        register_block(BlockSpec(f"{dye}_carpet", "minecraft:carpet", 171, meta, shape="carpet", occludes=False, tex_key="wool", color=wrgb, label=f"{title} Carpet"))

    # Stone Slabs (ID 44, meta 0-7 bottom, 8-15 top)
    stone_slabs = [
        ("stone", 0, "stone_slab", (155, 155, 155)),
        ("sandstone", 1, "sandstone", (217, 209, 157)),
        ("cobblestone", 3, "cobblestone", (122, 122, 122)),
        ("brick", 4, "bricks", (146, 86, 70)),
        ("stone_brick", 5, "stone_brick", (122, 122, 122)),
        ("nether_brick", 6, "nether_brick", (44, 22, 26)),
        ("quartz", 7, "quartz_block", (236, 233, 226)),
    ]
    for name, smeta, tkey, rgb in stone_slabs:
        title = name.replace("_", " ").title()
        register_block(BlockSpec(f"{name}_slab", "minecraft:stone_slab", 44, smeta, shape="slab_bottom", occludes=False, tex_key=tkey, color=rgb, label=f"{title} Slab"))
        register_block(BlockSpec(f"{name}_slab_top", "minecraft:stone_slab", 44, smeta | 8, shape="slab_top", occludes=False, tex_key=tkey, color=rgb, label=f"{title} Slab (Top)"))

    # Wooden Slabs (ID 126, meta 0-5 bottom, 8-13 top)
    for species, pmeta, prgb, _ in WOOD_SPECIES:
        title = species.replace("_", " ").title()
        register_block(BlockSpec(f"{species}_slab", "minecraft:wooden_slab", 126, pmeta, shape="slab_bottom", occludes=False, tex_key=f"{species}_planks", color=prgb, label=f"{title} Slab"))
        register_block(BlockSpec(f"{species}_slab_top", "minecraft:wooden_slab", 126, pmeta | 8, shape="slab_top", occludes=False, tex_key=f"{species}_planks", color=prgb, label=f"{title} Slab (Top)"))

    # Stairs (1.7.10 metadata: 0=east, 1=west, 2=south, 3=north; +4 = upside down)
    stair_types = [
        ("oak", "minecraft:oak_stairs", 53, "oak_planks", (162, 130, 78)),
        ("cobblestone", "minecraft:stone_stairs", 67, "cobblestone", (122, 122, 122)),
        ("brick", "minecraft:brick_stairs", 108, "bricks", (146, 86, 70)),
        ("stone_brick", "minecraft:stone_brick_stairs", 109, "stone_brick", (122, 122, 122)),
        ("nether_brick", "minecraft:nether_brick_stairs", 114, "nether_brick", (44, 22, 26)),
        ("sandstone", "minecraft:sandstone_stairs", 128, "sandstone", (217, 209, 157)),
        ("spruce", "minecraft:spruce_stairs", 134, "spruce_planks", (103, 77, 46)),
        ("birch", "minecraft:birch_stairs", 135, "birch_planks", (195, 179, 123)),
        ("jungle", "minecraft:jungle_stairs", 136, "jungle_planks", (153, 110, 76)),
        ("quartz", "minecraft:quartz_stairs", 156, "quartz_block", (236, 233, 226)),
        ("acacia", "minecraft:acacia_stairs", 163, "acacia_planks", (169, 91, 51)),
        ("dark_oak", "minecraft:dark_oak_stairs", 164, "dark_oak_planks", (66, 43, 20)),
    ]
    # In 1.7.10: meta 0 ascends towards +X (east), 1 towards -X (west), 2 towards +Z (south), 3 towards -Z (north)
    facing_meta = [("e", 0), ("w", 1), ("s", 2), ("n", 3)]
    for name, mc_name, bid, tkey, rgb in stair_types:
        title = name.replace("_", " ").title()
        for fdir, fmeta in facing_meta:
            register_block(BlockSpec(f"{name}_stairs:{fdir}", mc_name, bid, fmeta, shape="stair", facing=fdir, upside_down=False, occludes=False, tex_key=tkey, color=rgb, label=f"{title} Stairs"))
            register_block(BlockSpec(f"{name}_stairs:{fdir}_top", mc_name, bid, fmeta | 4, shape="stair", facing=fdir, upside_down=True, occludes=False, tex_key=tkey, color=rgb, label=f"{title} Stairs (Top)"))


_init_vanilla_1710()

# Auto-allocated synthetic IDs (>= 1000) for modded blocks; export_schematic remaps
# them to compact local IDs + SchematicaMapping so they are EndlessIDs-safe everywhere.
_NEXT_MOD_ID = 1000


def register_mod_block(
    alias: str,
    mc_name: str,
    meta: int = 0,
    *,
    shape: str = "full",
    facing: str = "",
    upside_down: bool = False,
    occludes: bool = True,
    light: int = 0,
    tex_key: str = "stone_brick",
    color: Tuple[int, int, int] = (140, 140, 140),
    alpha: float = 1.0,
    label: str = "",
    has_tile_entity: bool = False,
    usable: bool = True,
    has_recipe: bool = False,
) -> BlockSpec:
    global _NEXT_MOD_ID
    bid = MC_NAME_TO_ID.get(mc_name)
    if bid is None:
        bid = _NEXT_MOD_ID
        _NEXT_MOD_ID += 1
        MC_NAME_TO_ID[mc_name] = bid
    return register_block(
        BlockSpec(
            alias=alias,
            mc_name=mc_name,
            block_id=bid,
            meta=meta,
            shape=shape,
            facing=facing,
            upside_down=upside_down,
            occludes=occludes,
            light=light,
            tex_key=tex_key,
            color=color,
            alpha=alpha,
            label=label or alias.replace("_", " ").title(),
            has_tile_entity=has_tile_entity,
            usable=usable,
            has_recipe=has_recipe,
        )
    )


def _register_mod_stairs(prefix: str, mc_name: str, tex_key: str, color: Tuple[int, int, int], title: str) -> None:
    for fdir, fmeta in (("e", 0), ("w", 1), ("s", 2), ("n", 3)):
        register_mod_block(f"{prefix}_stairs:{fdir}", mc_name, fmeta, shape="stair", facing=fdir, upside_down=False, occludes=False, tex_key=tex_key, color=color, label=f"{title} Stairs")
        register_mod_block(f"{prefix}_stairs:{fdir}_top", mc_name, fmeta | 4, shape="stair", facing=fdir, upside_down=True, occludes=False, tex_key=tex_key, color=color, label=f"{title} Stairs (Top)")


def _register_mod_slab(prefix: str, mc_name: str, base_meta: int, tex_key: str, color: Tuple[int, int, int], title: str) -> None:
    register_mod_block(f"{prefix}_slab", mc_name, base_meta, shape="slab_bottom", occludes=False, tex_key=tex_key, color=color, label=f"{title} Slab")
    register_mod_block(f"{prefix}_slab_top", mc_name, base_meta | 8, shape="slab_top", occludes=False, tex_key=tex_key, color=color, label=f"{title} Slab (Top)")


def _init_gtnh_292_decorative() -> None:
    # ------------------------------------------------------------------
    # Et Futurum Requiem (Deepslate, Blackstone, Smooth Quartz, Copper, Purpur, End Bricks, Tuff, Amethyst)
    # ------------------------------------------------------------------
    register_mod_block("deepslate", "etfuturum:deepslate", 0, tex_key="stone", color=(76, 76, 82), label="Deepslate")
    register_mod_block("cobbled_deepslate", "etfuturum:cobbled_deepslate", 0, tex_key="cobblestone", color=(72, 72, 78), label="Cobbled Deepslate")
    register_mod_block("polished_deepslate", "etfuturum:polished_deepslate", 0, tex_key="smooth_stone", color=(74, 74, 80), label="Polished Deepslate")
    register_mod_block("efr_smooth_stone", "etfuturum:smooth_stone", 0, tex_key="smooth_stone", color=(163, 163, 163), label="Smooth Stone")
    register_mod_block("deepslate_bricks", "etfuturum:deepslate_bricks", 0, tex_key="stone_brick", color=(68, 68, 74), label="Deepslate Bricks")
    register_mod_block("deepslate_tiles", "etfuturum:deepslate_bricks", 2, tex_key="stone_brick", color=(56, 56, 62), label="Deepslate Tiles")
    register_mod_block("chiseled_deepslate", "etfuturum:deepslate_bricks", 4, tex_key="chiseled_stone_brick", color=(66, 66, 72), label="Chiseled Deepslate")
    register_mod_block("deepslate_brick_wall", "etfuturum:deepslate_brick_wall", 0, shape="wall", occludes=False, tex_key="stone_brick", color=(68, 68, 74), label="Deepslate Brick Wall")
    _register_mod_stairs("deepslate_brick", "etfuturum:deepslate_brick_stairs", "stone_brick", (68, 68, 74), "Deepslate Brick")
    _register_mod_stairs("deepslate_tile", "etfuturum:deepslate_tile_stairs", "stone_brick", (56, 56, 62), "Deepslate Tile")
    _register_mod_stairs("polished_deepslate", "etfuturum:polished_deepslate_stairs", "smooth_stone", (74, 74, 80), "Polished Deepslate")
    _register_mod_slab("deepslate_brick", "etfuturum:deepslate_brick_slab", 0, "stone_brick", (68, 68, 74), "Deepslate Brick")

    register_mod_block("blackstone", "etfuturum:blackstone", 0, tex_key="stone", color=(42, 38, 46), label="Blackstone")
    register_mod_block("polished_blackstone", "etfuturum:blackstone", 1, tex_key="smooth_stone", color=(48, 44, 54), label="Polished Blackstone")
    register_mod_block("polished_blackstone_bricks", "etfuturum:blackstone", 2, tex_key="stone_brick", color=(44, 40, 48), label="Polished Blackstone Bricks")
    register_mod_block("chiseled_blackstone", "etfuturum:blackstone", 4, tex_key="chiseled_stone_brick", color=(52, 48, 58), label="Chiseled Polished Blackstone")
    register_mod_block("gilded_blackstone", "etfuturum:gilded_blackstone", 0, tex_key="cobblestone", color=(76, 62, 42), label="Gilded Blackstone")
    register_mod_block("blackstone_wall", "etfuturum:blackstone_wall", 0, shape="wall", occludes=False, tex_key="stone_brick", color=(44, 40, 48), label="Blackstone Wall")
    _register_mod_stairs("blackstone", "etfuturum:blackstone_stairs", "stone", (42, 38, 46), "Blackstone")
    _register_mod_stairs("polished_blackstone_brick", "etfuturum:polished_blackstone_brick_stairs", "stone_brick", (44, 40, 48), "Polished Blackstone Brick")
    _register_mod_slab("blackstone", "etfuturum:blackstone_slab", 0, "stone", (42, 38, 46), "Blackstone")

    register_mod_block("smooth_quartz", "etfuturum:smooth_quartz", 0, tex_key="quartz_block", color=(238, 234, 226), label="Smooth Quartz")
    register_mod_block("quartz_bricks", "etfuturum:quartz_bricks", 0, tex_key="stone_brick", color=(234, 230, 222), label="Quartz Bricks")
    register_mod_block("calcite", "etfuturum:calcite", 0, tex_key="stone", color=(224, 224, 218), label="Calcite")
    _register_mod_stairs("smooth_quartz", "etfuturum:smooth_quartz_stairs", "quartz_block", (238, 234, 226), "Smooth Quartz")
    _register_mod_slab("smooth_quartz", "etfuturum:smooth_quartz_slab", 0, "quartz_block", (238, 234, 226), "Smooth Quartz")

    register_mod_block("tuff", "etfuturum:tuff", 0, tex_key="stone", color=(108, 109, 102), label="Tuff")
    register_mod_block("tuff_bricks", "etfuturum:tuff", 2, tex_key="stone_brick", color=(104, 106, 99), label="Tuff Bricks")
    register_mod_block("tuff_wall", "etfuturum:tuff_wall", 0, shape="wall", occludes=False, tex_key="stone_brick", color=(104, 106, 99), label="Tuff Wall")
    _register_mod_stairs("tuff_brick", "etfuturum:tuff_brick_stairs", "stone_brick", (104, 106, 99), "Tuff Brick")

    register_mod_block("copper_block", "etfuturum:copper_block", 0, tex_key="iron_block", color=(192, 107, 79), label="Block of Copper")
    register_mod_block("exposed_copper", "etfuturum:copper_block", 1, tex_key="iron_block", color=(161, 125, 103), label="Exposed Copper")
    register_mod_block("weathered_copper", "etfuturum:copper_block", 2, tex_key="iron_block", color=(100, 160, 119), label="Weathered Copper")
    register_mod_block("oxidized_copper", "etfuturum:copper_block", 3, tex_key="iron_block", color=(82, 162, 132), label="Oxidized Copper")
    register_mod_block("cut_copper", "etfuturum:copper_block", 4, tex_key="smooth_stone", color=(191, 106, 80), label="Cut Copper")
    register_mod_block("waxed_cut_copper", "etfuturum:copper_block", 12, tex_key="smooth_stone", color=(191, 106, 80), label="Waxed Cut Copper")
    register_mod_block("chiseled_copper", "etfuturum:chiseled_copper", 8, tex_key="chiseled_stone_brick", color=(191, 106, 80), label="Waxed Chiseled Copper")
    register_mod_block("amethyst_block", "etfuturum:amethyst_block", 0, tex_key="quartz_block", color=(133, 97, 191), label="Block of Amethyst")
    register_mod_block("purpur_block", "etfuturum:purpur_block", 0, tex_key="stone_brick", color=(169, 125, 169), label="Purpur Block")
    register_mod_block("purpur_pillar", "etfuturum:purpur_pillar", 0, shape="pillar", facing="y", tex_key="quartz_pillar", color=(171, 129, 171), label="Purpur Pillar")
    _register_mod_stairs("purpur", "etfuturum:purpur_stairs", "stone_brick", (169, 125, 169), "Purpur")
    _register_mod_slab("purpur", "etfuturum:purpur_slab", 0, "stone_brick", (169, 125, 169), "Purpur")
    register_mod_block("end_bricks", "etfuturum:end_bricks", 0, tex_key="stone_brick", color=(218, 224, 162), label="End Stone Bricks")
    register_mod_block("end_brick_wall", "etfuturum:end_brick_wall", 0, shape="wall", occludes=False, tex_key="stone_brick", color=(218, 224, 162), label="End Stone Brick Wall")
    _register_mod_stairs("end_brick", "etfuturum:end_brick_stairs", "stone_brick", (218, 224, 162), "End Stone Brick")
    _register_mod_slab("end_brick", "etfuturum:end_brick_slab", 0, "stone_brick", (218, 224, 162), "End Stone Brick")

    # ------------------------------------------------------------------
    # Thaumcraft 4 (Arcane Stone, Eldritch Stone, Greatwood, Silverwood)
    # ------------------------------------------------------------------
    register_mod_block("tc_arcane_stone", "Thaumcraft:blockCosmeticSolid", 6, tex_key="smooth_stone", color=(96, 94, 114), label="Arcane Stone")
    register_mod_block("tc_arcane_brick", "Thaumcraft:blockCosmeticSolid", 7, tex_key="stone_brick", color=(92, 90, 112), label="Arcane Stone Brick")
    register_mod_block("tc_ancient_stone", "Thaumcraft:blockCosmeticSolid", 11, tex_key="stone_brick", color=(76, 78, 86), label="Ancient Stone")
    register_mod_block("tc_eldritch_stone", "Thaumcraft:blockCosmeticSolid", 15, tex_key="chiseled_stone_brick", color=(62, 60, 74), label="Eldritch Stone")
    register_mod_block("tc_amber_block", "Thaumcraft:blockCosmeticOpaque", 0, shape="glass", occludes=False, tex_key="stained_glass", color=(226, 148, 38), alpha=0.82, label="Amber Block")
    register_mod_block("tc_amber_brick", "Thaumcraft:blockCosmeticOpaque", 1, shape="glass", occludes=False, tex_key="bricks", color=(218, 138, 32), alpha=0.88, label="Amber Brick")
    register_mod_block("tc_greatwood_planks", "Thaumcraft:blockWoodenDevice", 6, tex_key="dark_oak_planks", color=(76, 54, 44), label="Greatwood Planks")
    register_mod_block("tc_silverwood_planks", "Thaumcraft:blockWoodenDevice", 7, tex_key="birch_planks", color=(204, 210, 218), label="Silverwood Planks")
    _register_mod_stairs("tc_arcane", "Thaumcraft:blockStairsArcaneStone", "stone_brick", (92, 90, 112), "Arcane Stone")
    _register_mod_stairs("tc_eldritch", "Thaumcraft:blockStairsEldritch", "stone_brick", (62, 60, 74), "Eldritch Stone")
    _register_mod_slab("tc_arcane", "Thaumcraft:blockCosmeticSlabStone", 0, "stone_brick", (92, 90, 112), "Arcane Stone")
    _register_mod_slab("tc_eldritch", "Thaumcraft:blockCosmeticSlabStone", 1, "stone_brick", (62, 60, 74), "Eldritch Stone")

    # ------------------------------------------------------------------
    # Railcraft (Abyssal, Quarried, Infernal, Frostbound, Bloodstained)
    # ------------------------------------------------------------------
    for rname, mc_n, rgb in (
        ("rc_abyssal", "Railcraft:brick.abyssal", (48, 54, 62)),
        ("rc_quarried", "Railcraft:brick.quarried", (218, 216, 206)),
        ("rc_infernal", "Railcraft:brick.infernal", (92, 64, 52)),
        ("rc_frostbound", "Railcraft:brick.frostbound", (152, 184, 208)),
        ("rc_bloodstained", "Railcraft:brick.bloodstained", (108, 58, 58)),
        ("rc_bleachedbone", "Railcraft:brick.bleachedbone", (212, 205, 186)),
    ):
        title = rname.replace("rc_", "Railcraft ").title()
        register_mod_block(f"{rname}_brick", mc_n, 0, tex_key="stone_brick", color=rgb, label=f"{title} Brick")
        register_mod_block(f"{rname}_fitted", mc_n, 1, tex_key="smooth_stone", color=rgb, label=f"{title} Fitted")
        register_mod_block(f"{rname}_block", mc_n, 2, tex_key="stone", color=rgb, label=f"{title} Block")
        register_mod_block(f"{rname}_carved", mc_n, 4, tex_key="chiseled_stone_brick", color=rgb, label=f"{title} Carved")
        register_mod_block(f"{rname}_ornate", mc_n, 5, tex_key="chiseled_stone_brick", color=rgb, label=f"{title} Ornate")

    # ------------------------------------------------------------------
    # Chisel (Marble, Limestone, Tyrian, Voidstone, Runic Voidstone, Futura,
    #         Nether Brass, Bronze, Arcane, Laboratory, Factory, Temple, Holystone, Grimstone)
    # ------------------------------------------------------------------
    register_mod_block("chisel_marble", "chisel:marble", 0, tex_key="quartz_block", color=(228, 228, 228), label="Chisel Marble")
    register_mod_block("chisel_marble_brick", "chisel:marble", 1, tex_key="stone_brick", color=(226, 226, 226), label="Chisel Marble Bricks")
    register_mod_block("chisel_marble_panel", "chisel:marble", 7, tex_key="smooth_stone", color=(230, 230, 230), label="Chisel Marble Panel")
    register_mod_block("chisel_marble_pillar", "chisel:marble_pillar", 0, shape="pillar", facing="y", tex_key="quartz_pillar", color=(228, 228, 228), label="Chisel Marble Pillar")
    _register_mod_stairs("chisel_marble", "chisel:marble_stairs.0", "quartz_block", (228, 228, 228), "Chisel Marble")
    _register_mod_slab("chisel_marble", "chisel:marble_slab", 0, "quartz_block", (228, 228, 228), "Chisel Marble")

    register_mod_block("chisel_limestone", "chisel:limestone", 0, tex_key="sandstone", color=(208, 202, 174), label="Chisel Limestone")
    register_mod_block("chisel_limestone_brick", "chisel:limestone", 1, tex_key="stone_brick", color=(204, 198, 170), label="Chisel Limestone Bricks")
    _register_mod_stairs("chisel_limestone", "chisel:limestone_stairs.0", "sandstone", (208, 202, 174), "Chisel Limestone")
    _register_mod_slab("chisel_limestone", "chisel:limestone_slab", 0, "sandstone", (208, 202, 174), "Chisel Limestone")

    # Tyrian (dark ornate magitech plating)
    register_mod_block("chisel_tyrian_plate", "chisel:tyrian", 0, tex_key="smooth_stone", color=(66, 72, 78), label="Tyrian Futuristic Plate")
    register_mod_block("chisel_tyrian_shiny", "chisel:tyrian", 2, tex_key="chiseled_stone_brick", color=(78, 86, 94), label="Tyrian Ornate Plate")
    register_mod_block("chisel_tyrian_dark", "chisel:tyrian", 5, tex_key="stone_brick", color=(48, 52, 60), label="Tyrian Dark Plate")
    register_mod_block("chisel_tyrian_blue", "chisel:tyrian", 9, tex_key="smooth_stone", color=(52, 72, 92), label="Tyrian Blue-Steel Plate")
    register_mod_block("chisel_tyrian_gold", "chisel:tyrian", 11, tex_key="chiseled_stone_brick", color=(96, 86, 60), label="Tyrian Gilded Plate")

    # Voidstone & Runic Voidstone (Thaumcraft-perfect!)
    register_mod_block("chisel_voidstone", "chisel:voidstone", 0, tex_key="obsidian", color=(38, 30, 52), label="Voidstone")
    register_mod_block("chisel_voidstone_brick", "chisel:voidstone", 3, tex_key="stone_brick", color=(44, 34, 60), label="Voidstone Bricks")
    register_mod_block("chisel_voidstone_pillar", "chisel:voidstonePillar", 0, shape="pillar", facing="y", tex_key="quartz_pillar", color=(46, 36, 64), label="Voidstone Pillar")
    register_mod_block("chisel_voidstone_runic_purple", "chisel:voidstoneRunic", 10, tex_key="chiseled_stone_brick", light=0, color=(94, 48, 138), label="Runic Voidstone (Purple)")
    register_mod_block("chisel_voidstone_runic_cyan", "chisel:voidstoneRunic", 9, tex_key="chiseled_stone_brick", light=0, color=(42, 112, 132), label="Runic Voidstone (Cyan)")
    register_mod_block("chisel_voidstone_runic_gold", "chisel:voidstoneRunic", 4, tex_key="chiseled_stone_brick", light=0, color=(158, 128, 48), label="Runic Voidstone (Gold)")

    # Arcane, Futura, Brass, Bronze, Lab, Factory, Temple, Holystone, Grimstone, Prismarine
    register_mod_block("chisel_arcane", "chisel:arcane", 0, tex_key="stone_brick", color=(98, 92, 124), label="Chisel Arcane Stone")
    register_mod_block("chisel_arcane_rune", "chisel:arcane", 4, tex_key="chiseled_stone_brick", color=(108, 98, 136), label="Chisel Arcane Runic")
    register_mod_block("chisel_futura_screen", "chisel:futura", 0, tex_key="chiseled_stone_brick", color=(62, 112, 128), label="Futura Screen")
    register_mod_block("chisel_futura_controller", "chisel:futura", 2, tex_key="chiseled_stone_brick", color=(96, 68, 138), label="Futura Controller")
    register_mod_block("chisel_nether_brass", "chisel:nether_brassBlock", 0, tex_key="iron_block", color=(166, 128, 62), label="Chisel Nether Brass")
    register_mod_block("chisel_bronze", "chisel:bronzeblock", 0, tex_key="iron_block", color=(178, 124, 68), label="Chisel Bronze Block")
    register_mod_block("chisel_lab_tile", "chisel:laboratoryblock", 0, tex_key="smooth_stone", color=(216, 220, 224), label="Laboratory Tile")
    register_mod_block("chisel_lab_panel", "chisel:laboratoryblock", 2, tex_key="stone_brick", color=(204, 210, 216), label="Laboratory Panel")
    register_mod_block("chisel_factory_dark", "chisel:factoryblock", 6, tex_key="smooth_stone", color=(78, 76, 74), label="Factory Dark Plate")
    register_mod_block("chisel_temple", "chisel:templeblock", 0, tex_key="stone_brick", color=(88, 116, 112), label="Temple Block")
    register_mod_block("chisel_holystone", "chisel:holystone", 0, tex_key="stone_brick", color=(218, 214, 198), label="Holystone")
    register_mod_block("chisel_grimstone", "chisel:grimstone", 0, tex_key="stone_brick", color=(58, 56, 58), label="Grimstone")
    register_mod_block("chisel_prismarine", "chisel:prismarineBlock", 0, tex_key="stone_brick", color=(96, 162, 152), label="Chisel Prismarine")
    register_mod_block("chisel_dark_prismarine", "chisel:darkprismarineBlock", 0, tex_key="stone_brick", color=(52, 92, 82), label="Chisel Dark Prismarine")
    register_mod_block("chisel_glowstone_ornate", "chisel:glowstone", 1, tex_key="glowstone", light=15, color=(236, 206, 124), label="Chisel Ornate Glowstone")
    register_mod_block("chisel_glowstone_neon", "chisel:glowstone", 14, tex_key="glowstone", light=15, color=(244, 224, 148), label="Chisel Neon Glowstone")

    # Ztones (sleek architectural tiles + flat lamps)
    register_mod_block("ztones_korp", "Ztones:tile.korpBlock", 0, tex_key="smooth_stone", color=(62, 64, 68), label="Ztones Korp")
    register_mod_block("ztones_korp_dark", "Ztones:tile.korpBlock", 15, tex_key="smooth_stone", color=(40, 42, 46), label="Ztones Korp Dark")
    register_mod_block("ztones_myst", "Ztones:tile.mystBlock", 0, tex_key="stone_brick", color=(92, 66, 118), label="Ztones Myst")
    register_mod_block("ztones_aurora", "Ztones:auroraBlock", 0, tex_key="quartz_block", color=(112, 192, 212), label="Ztones Aurora")
    register_mod_block("ztones_lamp_flat", "Ztones:lampf", 0, tex_key="glowstone", light=15, color=(240, 244, 250), label="Ztones Flat Lamp")

    # Crying Obsidian, Concrete (16 colors), Lanterns, Soul Lanterns, Chains (Et Futurum)
    register_mod_block("crying_obsidian", "etfuturum:crying_obsidian", 0, tex_key="obsidian", light=10, color=(46, 20, 74), label="Crying Obsidian")
    register_mod_block("lantern", "etfuturum:lantern", 0, shape="torch", occludes=False, light=15, color=(255, 195, 90), label="Lantern (Standing)")
    register_mod_block("lantern_hanging", "etfuturum:lantern", 1, shape="torch", occludes=False, light=15, color=(255, 195, 90), label="Lantern (Hanging)")
    register_mod_block("soul_lantern", "etfuturum:soul_lantern", 0, shape="torch", occludes=False, light=12, color=(90, 225, 235), label="Soul Lantern (Standing)")
    register_mod_block("soul_lantern_hanging", "etfuturum:soul_lantern", 1, shape="torch", occludes=False, light=12, color=(90, 225, 235), label="Soul Lantern (Hanging)")
    register_mod_block("chain", "etfuturum:chain", 0, shape="fence", occludes=False, light=0, color=(64, 68, 76), label="Chain")

    # Botania luminous decorative blocks
    register_mod_block("botania_sea_lamp", "Botania:seaLamp", 0, tex_key="glowstone", light=15, color=(152, 218, 212), label="Botania Sea Lantern")
    register_mod_block("botania_shimmerrock", "Botania:shimmerrock", 0, tex_key="quartz_block", light=0, color=(196, 178, 214), label="Shimmerrock")
    register_mod_block("botania_bifrost", "Botania:bifrostPerm", 0, shape="glass", occludes=False, light=10, color=(178, 128, 235), alpha=0.6, label="Bifrost Block")
    register_mod_block("botania_managlass", "Botania:manaGlass", 0, shape="glass", occludes=False, light=15, tex_key="glass", color=(180, 238, 252), alpha=0.36, label="Managlass")
    register_mod_block("botania_managlass_pane", "Botania:manaGlassPane", 0, shape="pane", occludes=False, light=15, tex_key="glass", color=(180, 238, 252), alpha=0.44, label="Managlass Pane")

    # Chisel Antiblocks (fullbright CTM), ExtraUtilities Lapis Caelestis & Colored Glowstone (16 colors), Et Futurum Concrete (16 colors)
    for dye, wmeta, wrgb, _ in DYE_COLORS:
        title = dye.replace("_", " ").title()
        anti_meta = 15 - wmeta
        register_mod_block(
            f"antiblock_{dye}", "chisel:antiBlock", anti_meta,
            tex_key="quartz_block", light=15, color=wrgb, label=f"Antiblock ({title})"
        )
        register_mod_block(
            f"lapis_caelestis_{dye}", "ExtraUtilities:greenscreen", wmeta,
            tex_key="quartz_block", light=15, color=wrgb, label=f"Lapis Caelestis ({title})"
        )
        register_mod_block(
            f"color_glowstone_{dye}", "ExtraUtilities:color_lightgem", wmeta,
            tex_key="glowstone", light=15, color=wrgb, label=f"Colored Glowstone ({title})"
        )
        register_mod_block(
            f"concrete_{dye}", "etfuturum:concrete", wmeta,
            tex_key="hardened_clay", light=0, color=wrgb, label=f"{title} Concrete"
        )


_init_gtnh_292_decorative()


def _init_gtnh_flowers_and_glass() -> None:
    """Register full GTNH 2.9.2 non-spreading flower suite and modded glass repertoire."""
    # --- 1. Vanilla 1.7.10 Flowers & Ground Cover ---
    register_block(BlockSpec("tall_grass", "minecraft:tallgrass", 31, 1, shape="cross", occludes=False, tex_key="oak_leaves", color=(102, 158, 72), label="Tall Grass"))
    register_block(BlockSpec("fern", "minecraft:tallgrass", 31, 2, shape="cross", occludes=False, tex_key="spruce_leaves", color=(84, 140, 68), label="Fern"))
    register_block(BlockSpec("flower_dandelion", "minecraft:yellow_flower", 37, 0, shape="cross", occludes=False, tex_key="oak_leaves", color=(244, 214, 52), label="Dandelion"))
    vanilla_red_flowers = [
        (0, "flower_poppy", (216, 48, 48), "Poppy"),
        (1, "flower_blue_orchid", (64, 184, 224), "Blue Orchid"),
        (2, "flower_allium", (188, 108, 224), "Allium"),
        (3, "flower_azure_bluet", (222, 226, 214), "Azure Bluet"),
        (4, "flower_red_tulip", (206, 56, 44), "Red Tulip"),
        (5, "flower_orange_tulip", (234, 134, 48), "Orange Tulip"),
        (6, "flower_white_tulip", (234, 236, 232), "White Tulip"),
        (7, "flower_pink_tulip", (234, 154, 186), "Pink Tulip"),
        (8, "flower_oxeye_daisy", (238, 238, 232), "Oxeye Daisy"),
    ]
    for meta, alias, rgb, lbl in vanilla_red_flowers:
        register_block(BlockSpec(alias, "minecraft:red_flower", 38, meta, shape="cross", occludes=False, tex_key="oak_leaves", color=rgb, label=lbl))

    # --- 2. Et Futurum Requiem Flowers, Petals & Non-Spreading Glow Lichen ---
    register_mod_block("efr_cornflower", "etfuturum:cornflower", 0, shape="cross", occludes=False, tex_key="oak_leaves", color=(72, 114, 218), label="Cornflower (EFR)")
    register_mod_block("efr_rose", "etfuturum:rose", 0, shape="cross", occludes=False, tex_key="oak_leaves", color=(204, 34, 46), label="Rose (EFR)")
    register_mod_block("efr_wither_rose", "etfuturum:wither_rose", 0, shape="cross", occludes=False, tex_key="oak_leaves", color=(48, 38, 42), label="Wither Rose (EFR)")
    register_mod_block("efr_pink_petals", "etfuturum:pink_petals", 0, shape="carpet", occludes=False, tex_key="oak_leaves", color=(240, 168, 202), label="Pink Petals (EFR)")
    register_mod_block("efr_glow_lichen", "etfuturum:glow_lichen", 0, shape="carpet", occludes=False, light=7, tex_key="oak_leaves", color=(116, 156, 134), label="Glow Lichen (EFR)")

    # --- 3. Botania 16-Color Mystical & Glimmering Flowers (non-spreading!) ---
    botania_colors = [
        (0, "white", (242, 242, 242), "White"),
        (1, "orange", (234, 134, 48), "Orange"),
        (2, "magenta", (204, 88, 198), "Magenta"),
        (3, "light_blue", (112, 168, 232), "Light Blue"),
        (4, "yellow", (244, 218, 62), "Yellow"),
        (5, "lime", (128, 210, 56), "Lime"),
        (6, "pink", (242, 146, 178), "Pink"),
        (7, "gray", (92, 92, 96), "Gray"),
        (8, "light_gray", (176, 176, 178), "Light Gray"),
        (9, "cyan", (62, 168, 178), "Cyan"),
        (10, "purple", (142, 74, 206), "Purple"),
        (11, "blue", (58, 92, 206), "Blue"),
        (12, "brown", (128, 86, 54), "Brown"),
        (13, "green", (74, 138, 56), "Green"),
        (14, "red", (198, 48, 48), "Red"),
        (15, "black", (38, 38, 44), "Black"),
    ]
    for meta, cname, rgb, title in botania_colors:
        register_mod_block(f"botania_flower_{cname}", "Botania:flower", meta, shape="cross", occludes=False, tex_key="oak_leaves", color=rgb, label=f"Mystical {title} Flower")
        register_mod_block(f"botania_shiny_flower_{cname}", "Botania:shinyFlower", meta, shape="cross", occludes=False, light=8, tex_key="oak_leaves", color=rgb, label=f"Glimmering {title} Flower")

    # --- 4. Biomes O' Plenty Non-Spreading Flowers ---
    bop_flowers = [
        ("BiomesOPlenty:flowers", 0, "bop_clover", (98, 156, 68), "Clover (BoP)"),
        ("BiomesOPlenty:flowers", 1, "bop_swampflower", (126, 186, 148), "Swampflower (BoP)"),
        ("BiomesOPlenty:flowers", 3, "bop_glowflower", (156, 232, 212), "Glowflower (BoP)"),
        ("BiomesOPlenty:flowers", 4, "bop_hydrangea", (116, 158, 224), "Blue Hydrangea (BoP)"),
        ("BiomesOPlenty:flowers", 5, "bop_cosmos", (236, 142, 64), "Orange Cosmos (BoP)"),
        ("BiomesOPlenty:flowers", 6, "bop_daffodil", (246, 218, 118), "Pink Daffodil (BoP)"),
        ("BiomesOPlenty:flowers", 7, "bop_wildflower", (184, 96, 178), "Wildflower (BoP)"),
        ("BiomesOPlenty:flowers", 8, "bop_violet", (128, 72, 194), "Violet (BoP)"),
        ("BiomesOPlenty:flowers", 9, "bop_anemone", (236, 234, 224), "White Anemone (BoP)"),
        ("BiomesOPlenty:flowers2", 0, "bop_hibiscus", (236, 116, 156), "Pink Hibiscus (BoP)"),
        ("BiomesOPlenty:flowers2", 1, "bop_lily_of_the_valley", (238, 242, 236), "Lily of the Valley (BoP)"),
        ("BiomesOPlenty:flowers2", 3, "bop_lavender", (174, 128, 224), "Lavender (BoP)"),
        ("BiomesOPlenty:flowers2", 4, "bop_goldenrod", (238, 198, 56), "Goldenrod (BoP)"),
        ("BiomesOPlenty:flowers2", 5, "bop_bluebells", (96, 134, 224), "Bluebells (BoP)"),
    ]
    for mc_name, meta, alias, rgb, lbl in bop_flowers:
        light = 7 if alias == "bop_glowflower" else 0
        register_mod_block(alias, mc_name, meta, shape="cross", occludes=False, light=light, tex_key="oak_leaves", color=rgb, label=lbl)

    # --- 5. Full GTNH Modded Glass Suite ---
    chisel_glasses = [
        (0, "chisel_glass_bubble", (196, 224, 234), "Chisel Bubble Glass"),
        (1, "chisel_glass_chinese", (212, 222, 218), "Chisel Chinese Glass"),
        (2, "chisel_glass_japanese", (218, 224, 222), "Chisel Japanese Glass"),
        (3, "chisel_glass_dungeon", (142, 152, 156), "Chisel Dungeon Glass"),
        (4, "chisel_glass_light", (216, 234, 240), "Chisel Light Glass"),
        (5, "chisel_glass_noborder", (206, 230, 238), "Chisel Borderless Glass"),
        (6, "chisel_glass_ornate_steel", (174, 194, 202), "Chisel Ornate Steel Glass"),
        (7, "chisel_glass_screen", (184, 202, 208), "Chisel Screen Glass"),
        (8, "chisel_glass_shale", (166, 184, 188), "Chisel Shale Glass"),
        (9, "chisel_glass_steelframe", (168, 188, 198), "Chisel Steel-Framed Glass"),
        (10, "chisel_glass_stone", (176, 188, 190), "Chisel Stone-Framed Glass"),
        (11, "chisel_glass_streak", (202, 226, 234), "Chisel Streak Glass"),
        (12, "chisel_glass_thickgrid", (178, 198, 204), "Chisel Thick-Grid Glass"),
        (13, "chisel_glass_thingrid", (192, 214, 222), "Chisel Thin-Grid Glass"),
        (14, "chisel_glass_ironfence", (162, 178, 186), "Chisel Iron-Fence Glass"),
        (15, "chisel_glass_clear", (214, 236, 244), "Chisel Clear Glass"),
    ]
    for meta, alias, rgb, lbl in chisel_glasses:
        register_mod_block(alias, "chisel:glass", meta, shape="full", occludes=False, tex_key="glass", color=rgb, label=lbl)

    register_mod_block("botania_elfglass", "Botania:elfGlass", 0, shape="full", occludes=False, light=4, tex_key="glass", color=(158, 226, 206), label="Botania Elven Glass")
    register_mod_block("botania_elfglass_pane", "Botania:elfGlassPane", 0, shape="pane", occludes=False, light=4, tex_key="glass", color=(158, 226, 206), label="Botania Elven Glass Pane")
    register_mod_block("enderio_fused_quartz", "EnderIO:blockFusedQuartz", 0, shape="full", occludes=False, tex_key="glass", color=(216, 228, 234), label="EnderIO Fused Quartz")
    register_mod_block("enderio_quite_clear_glass", "EnderIO:blockFusedQuartz", 1, shape="full", occludes=False, tex_key="glass", color=(224, 240, 246), label="EnderIO Quite Clear Glass")
    register_mod_block("enderio_enlightened_quartz", "EnderIO:blockFusedQuartz", 2, shape="full", occludes=False, light=15, tex_key="glass", color=(234, 242, 246), label="EnderIO Enlightened Fused Quartz")
    register_mod_block("enderio_enlightened_clear_glass", "EnderIO:blockFusedQuartz", 3, shape="full", occludes=False, light=15, tex_key="glass", color=(236, 246, 250), label="EnderIO Enlightened Clear Glass")
    register_mod_block("tcon_clear_glass", "TConstruct:GlassBlock", 0, shape="full", occludes=False, tex_key="glass", color=(220, 238, 244), label="Tinkers' Clear Glass")
    register_mod_block("tcon_clear_pane", "TConstruct:GlassPane", 0, shape="pane", occludes=False, tex_key="glass", color=(220, 238, 244), label="Tinkers' Clear Glass Pane")
    register_mod_block("ae2_quartz_glass", "appliedenergistics2:tile.BlockQuartzGlass", 0, shape="full", occludes=False, tex_key="glass", color=(194, 214, 228), label="AE2 Quartz Glass")
    register_mod_block("exu_ethereal_glass", "ExtraUtilities:etherealglass", 0, shape="full", occludes=False, tex_key="glass", color=(188, 232, 224), label="Extra Utilities Ethereal Glass")
    register_mod_block("efr_tinted_glass", "etfuturum:tinted_glass", 0, shape="full", occludes=False, tex_key="glass", color=(68, 56, 78), label="Tinted Glass (EFR)")
    register_mod_block("bw_borosilicate_glass", "bartworks:BW_GlasBlocks", 0, shape="full", occludes=False, tex_key="glass", color=(166, 214, 206), label="Borosilicate Glass (BW)")
    register_mod_block("gt_tinted_glass", "gregtech:gt.blocktintedglass", 0, shape="full", occludes=False, tex_key="glass", color=(96, 108, 114), label="GregTech Tinted Glass")
    register_mod_block("ic2_reinforced_glass", "IC2:blockAlloyGlass", 0, shape="full", occludes=False, tex_key="glass", color=(146, 168, 174), label="IC2 Reinforced Glass")


_init_gtnh_flowers_and_glass()


# ---------------------------------------------------------------------------
# Full GTNH 2.9.x Catalog (generated via `daemon.py dump-blocks` + `build_catalog.py`)
# ---------------------------------------------------------------------------
DEFAULT_CATALOG_PATH = Path(__file__).resolve().parent / "gtnh_block_catalog.json"
_CATALOG_CACHE: Optional[Dict[str, Dict[str, Any]]] = None
_CATALOG_PATH_LOADED: Optional[Path] = None

_STAIR_FACING_META: Dict[str, Tuple[str, int, bool]] = {
    "e": ("e", 0, False),
    "w": ("w", 1, False),
    "s": ("s", 2, False),
    "n": ("n", 3, False),
    "e_top": ("e", 4, True),
    "w_top": ("w", 5, True),
    "s_top": ("s", 6, True),
    "n_top": ("n", 7, True),
}


def load_catalog(path: Optional[Path] = None, *, force: bool = False) -> Dict[str, Dict[str, Any]]:
    """Lazily load `dsl/gtnh_block_catalog.json` (mc_name:meta -> compact metadata dict)."""
    global _CATALOG_CACHE, _CATALOG_PATH_LOADED
    if not force and _CATALOG_CACHE is not None and (path is None or _CATALOG_PATH_LOADED == Path(path)):
        return _CATALOG_CACHE
    target = Path(path) if path is not None else DEFAULT_CATALOG_PATH
    if not target.exists():
        _CATALOG_CACHE = {}
        _CATALOG_PATH_LOADED = target
        return _CATALOG_CACHE
    data = json.loads(target.read_text(encoding="utf-8"))
    blocks = data.get("blocks", {})
    _CATALOG_CACHE = blocks if isinstance(blocks, dict) else {}
    _CATALOG_PATH_LOADED = target
    return _CATALOG_CACHE


def catalog_info(mc_name_or_key: str, meta: Optional[int] = None) -> Optional[Dict[str, Any]]:
    """Return catalog metadata dict for 'modid:name' (with optional meta) or 'modid:name:meta'."""
    cat = load_catalog()
    if not cat:
        return None
    parts = mc_name_or_key.strip().split(":")
    if len(parts) < 2:
        return None
    mc_name = f"{parts[0]}:{parts[1]}"
    if meta is None:
        meta = int(parts[2]) if len(parts) > 2 and parts[2].isdigit() else 0
    return cat.get(f"{mc_name}:{meta}") or cat.get(f"{mc_name}:0")


def is_known_gtnh_block(mc_name_or_key: str, meta: Optional[int] = None) -> bool:
    """Return True if the given block exists in the verified GTNH 2.9.x block catalog."""
    return catalog_info(mc_name_or_key, meta) is not None


def _infer_tex_key(shape: str, light: int, alpha: float, occludes: bool) -> str:
    if shape == "glass" or shape == "pane":
        return "glass"
    if shape == "bars":
        return "iron_bars"
    if shape == "torch":
        return "torch"
    if shape == "cross":
        return "oak_leaves"
    if shape == "pillar":
        return "quartz_pillar"
    if light >= 12:
        return "glowstone"
    if not occludes and alpha < 0.85:
        return "glass"
    return "smooth_stone"


def resolve_block(name_or_alias: str) -> BlockSpec:
    """Resolve a curated alias or raw 'modid:name[:meta|:facing|:top]' enriched from gtnh_block_catalog.json."""
    key = name_or_alias.strip()
    if key in REGISTRY:
        return REGISTRY[key]
    # Support raw 'modid:blockname', 'modid:blockname:meta',
    # 'modid:blockname:n' / 'n_top' (stairs), or 'modid:blockname[:meta]:top' (slabs)
    if ":" in key:
        parts = key.split(":")
        mc_name = f"{parts[0]}:{parts[1]}"
        meta = 0
        override_shape: Optional[str] = None
        facing = ""
        upside_down = False

        if len(parts) == 3:
            p2 = parts[2].lower()
            if p2.isdigit():
                meta = int(p2)
            elif p2 in _STAIR_FACING_META:
                facing, meta, upside_down = _STAIR_FACING_META[p2]
                override_shape = "stair"
            elif p2 == "top":
                meta = 8
                override_shape = "slab_top"
        elif len(parts) >= 4:
            if parts[2].isdigit():
                meta = int(parts[2])
            if parts[3].lower() == "top":
                meta = meta | 8
                override_shape = "slab_top"

        if override_shape is None and mc_name in MC_NAME_TO_ID:
            bid = MC_NAME_TO_ID[mc_name]
            alias = ID_META_TO_ALIAS.get((bid, meta))
            if alias:
                return REGISTRY[alias]

        # Enrich from verified GTNH block catalog when available
        base_meta = meta & 7 if override_shape == "slab_top" else (0 if override_shape == "stair" else meta)
        rec = catalog_info(mc_name, base_meta)
        if rec is not None:
            shape = override_shape or str(rec.get("s", "full"))
            occludes = False if shape != "full" else bool(rec.get("o", True))
            light = int(rec.get("lt", 0))
            has_te = bool(rec.get("te", False))
            usable = bool(rec.get("u", True))
            has_recipe = bool(rec.get("r", False))
            raw_c = rec.get("c", [140, 140, 140])
            color = (int(raw_c[0]), int(raw_c[1]), int(raw_c[2]))
            alpha = float(rec.get("a", 1.0))
            if shape in ("glass", "pane") and alpha >= 0.99:
                alpha = 0.45
            label = str(rec.get("l") or f"{mc_name}:{meta}")
            if override_shape == "slab_top" and "(Top)" not in label:
                label = f"{label} (Top)"
            elif upside_down and "(Top)" not in label:
                label = f"{label} (Top)"
            tex_key = _infer_tex_key(shape, light, alpha, occludes)
            return register_mod_block(
                key,
                mc_name,
                meta,
                shape=shape,
                facing=facing,
                upside_down=upside_down,
                occludes=occludes,
                light=light,
                tex_key=tex_key,
                color=color,
                alpha=alpha,
                label=label,
                has_tile_entity=has_te,
                usable=usable,
                has_recipe=has_recipe,
            )

        return register_mod_block(
            key,
            mc_name,
            meta,
            shape=override_shape or "full",
            facing=facing,
            upside_down=upside_down,
            occludes=(override_shape is None),
            label=f"{mc_name}:{meta}",
        )
    raise KeyError(f"Unknown block alias '{name_or_alias}'. Check mc_blocks.REGISTRY or gtnh_block_catalog.json.")


def find_blocks(
    *,
    mod: Optional[str] = None,
    query: Optional[str] = None,
    shape: Optional[str] = None,
    light_min: Optional[int] = None,
    light_max: Optional[int] = None,
    color: Optional[Tuple[int, int, int]] = None,
    allow_te: bool = False,
    allow_unusable: bool = False,
    craftable_only: bool = False,
    opaque_only: bool = False,
    limit: int = 30,
) -> List[Dict[str, Any]]:
    """Search the verified GTNH block catalog by mod, name, shape, light level, or RGB color.

    By default, excludes TileEntity blocks (`allow_te=False`) and non-survival/unobtainable
    blocks (`allow_unusable=False`). Set `craftable_only=True` to restrict to blocks with an
    explicit crafting/smelting/chisel/GT/Thaumcraft/Botania recipe.
    """
    cat = load_catalog()
    mod_l = mod.lower() if mod else None
    q_terms = [t for t in query.lower().split() if t] if query else []
    shape_l = shape.lower() if shape else None

    matches: List[Tuple[float, str, Dict[str, Any]]] = []
    for key, rec in cat.items():
        has_te = bool(rec.get("te", False))
        if has_te and not allow_te:
            continue
        usable = bool(rec.get("u", True))
        if not usable and not allow_unusable:
            continue
        has_recipe = bool(rec.get("r", False))
        if craftable_only and not has_recipe:
            continue
        modid = key.split(":", 1)[0].lower()
        if mod_l and mod_l not in modid:
            continue
        bshape = str(rec.get("s", "full")).lower()
        if shape_l and bshape != shape_l:
            continue
        occludes = bool(rec.get("o", True))
        if opaque_only and not occludes:
            continue
        light = int(rec.get("lt", 0))
        if light_min is not None and light < light_min:
            continue
        if light_max is not None and light > light_max:
            continue

        label = str(rec.get("l", key))
        if q_terms:
            hay = f"{key.lower()} {label.lower()}"
            if not all(t in hay for t in q_terms):
                continue

        raw_c = rec.get("c", [140, 140, 140])
        rgb = (int(raw_c[0]), int(raw_c[1]), int(raw_c[2]))
        dist = 0.0
        if color is not None:
            dist = math.sqrt(
                (rgb[0] - color[0]) ** 2
                + (rgb[1] - color[1]) ** 2
                + (rgb[2] - color[2]) ** 2
            )

        item: Dict[str, Any] = {
            "key": key,
            "label": label,
            "color": rgb,
            "shape": bshape,
            "light": light,
            "occludes": occludes,
            "has_tile_entity": has_te,
            "usable": usable,
            "has_recipe": has_recipe,
        }
        if color is not None:
            item["color_dist"] = round(dist, 1)
        matches.append((dist, key, item))

    matches.sort(key=lambda t: (t[0], t[1]))
    return [m[2] for m in matches[: max(1, limit)]]


def lookup_by_id_meta(block_id: int, meta: int) -> Optional[BlockSpec]:
    alias = ID_META_TO_ALIAS.get((block_id, meta))
    if alias:
        return REGISTRY[alias]
    alias0 = ID_META_TO_ALIAS.get((block_id, 0))
    if alias0:
        return REGISTRY[alias0]
    return None


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description="Search the verified GTNH 2.9.x block catalog.")
    ap.add_argument("--mod", help="Filter by mod ID substring (e.g. chisel, Botania, etfuturum, Ztones)")
    ap.add_argument("--query", "-q", help="Filter by name/label keywords (e.g. 'marble brick')")
    ap.add_argument("--shape", help="Filter by shape (full, stair, slab_bottom, wall, fence, glass, pane, cross, torch)")
    ap.add_argument("--light-min", type=int, help="Minimum light level (0-15)")
    ap.add_argument("--light-max", type=int, help="Maximum light level (0-15)")
    ap.add_argument("--color", help="Target RGB color as R,G,B (sorts results by color closeness)")
    ap.add_argument("--allow-te", action="store_true", help="Include TileEntity blocks")
    ap.add_argument("--allow-unusable", action="store_true", help="Include non-survival / unobtainable blocks")
    ap.add_argument("--craftable-only", action="store_true", help="Only blocks with an explicit crafting/processing recipe")
    ap.add_argument("--opaque-only", action="store_true", help="Only full opaque blocks")
    ap.add_argument("--limit", type=int, default=30, help="Max results to display")
    args = ap.parse_args()

    target_rgb = None
    if args.color:
        parts = [int(x.strip()) for x in args.color.split(",")]
        target_rgb = (parts[0], parts[1], parts[2])

    cat = load_catalog()
    if not cat:
        print(f"No catalog found at {DEFAULT_CATALOG_PATH}. Run daemon.py dump-blocks + dsl/build_catalog.py.")
    else:
        rows = find_blocks(
            mod=args.mod,
            query=args.query,
            shape=args.shape,
            light_min=args.light_min,
            light_max=args.light_max,
            color=target_rgb,
            allow_te=args.allow_te,
            allow_unusable=args.allow_unusable,
            craftable_only=args.craftable_only,
            opaque_only=args.opaque_only,
            limit=args.limit,
        )
        print(f"Catalog: {len(cat)} variants | Showing {len(rows)} matches:")
        for r in rows:
            extra = []
            if r["shape"] != "full":
                extra.append(r["shape"])
            if r["light"] > 0:
                extra.append(f"light={r['light']}")
            if r["has_tile_entity"]:
                extra.append("TE")
            if not r["usable"]:
                extra.append("UNUSABLE")
            if r["has_recipe"]:
                extra.append("craftable")
            if "color_dist" in r:
                extra.append(f"d={r['color_dist']}")
            tag = f" [{' '.join(extra)}]" if extra else ""
            print(f"  {r['key']:<45} rgb={r['color']}  {r['label']}{tag}")
