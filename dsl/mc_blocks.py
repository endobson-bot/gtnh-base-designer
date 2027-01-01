"""Vanilla Minecraft 1.7.10 block catalog for GTNH base design & Schematica export.

Every entry maps a human-friendly alias (or canonical 'minecraft:<name>:<meta>')
to exact 1.7.10 numeric block ID, metadata (0-15), shape, rendering properties,
and light emission. Designed to be cleanly extensible for modded GTNH blocks.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional, Tuple


@dataclass(frozen=True)
class BlockSpec:
    alias: str
    mc_name: str  # e.g. "minecraft:stonebrick"
    block_id: int  # 1.7.10 numeric ID
    meta: int = 0
    shape: str = "full"  # full, slab_bottom, slab_top, stair, fence, wall, pane, glass, pillar, torch, carpet, bars, trapdoor, air
    facing: str = ""  # n, s, e, w, y, x, z (for stairs/logs/pillars/torches)
    upside_down: bool = False
    occludes: bool = True  # opaque full cube for AO & face culling
    light: int = 0  # 0-15 light emission
    tex_key: str = ""  # procedural/atlas texture key
    color: Tuple[int, int, int] = (180, 180, 180)
    alpha: float = 1.0
    label: str = ""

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


def resolve_block(name_or_alias: str) -> BlockSpec:
    """Resolve an alias like 'stone_brick', 'quartz_stairs:n_top', or raw 'minecraft:stone:0'."""
    key = name_or_alias.strip()
    if key in REGISTRY:
        return REGISTRY[key]
    # Try raw format: minecraft:name[:meta]
    if key.startswith("minecraft:"):
        parts = key.split(":")
        mc_name = f"{parts[0]}:{parts[1]}"
        meta = int(parts[2]) if len(parts) > 2 else 0
        if mc_name in MC_NAME_TO_ID:
            bid = MC_NAME_TO_ID[mc_name]
            alias = ID_META_TO_ALIAS.get((bid, meta))
            if alias:
                return REGISTRY[alias]
            return BlockSpec(key, mc_name, bid, meta, label=mc_name)
    raise KeyError(f"Unknown block alias '{name_or_alias}'. Check mc_blocks.REGISTRY.")


def lookup_by_id_meta(block_id: int, meta: int) -> Optional[BlockSpec]:
    alias = ID_META_TO_ALIAS.get((block_id, meta))
    if alias:
        return REGISTRY[alias]
    alias0 = ID_META_TO_ALIAS.get((block_id, 0))
    if alias0:
        return REGISTRY[alias0]
    return None
