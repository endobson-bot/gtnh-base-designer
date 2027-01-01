"""Pure-Python GTNH 2.9.x (Minecraft 1.7.10 + EndlessIDs) Anvil world reader & exporter.

Supports:
- Standard Minecraft 1.7.10 Anvil (.mca) region files
- Forge 1.7.10 FML.ItemData block ID -> modid:name registry from level.dat
- FalsePattern/EndlessIDs extended chunk NBT tags:
    * Block IDs: Blocks (bits 0..7) + Add (bits 8..11) + BlocksB2Hi (bits 12..15) + BlocksB3 (bits 16..23)
      plus legacy NotEnoughIDs Blocks16 (big-endian 16-bit)
    * Metadata:  Data (bits 0..3) + Data1High (bits 4..7) + Data2 (bits 8..15)
      plus legacy NotEnoughIDs Data16 (big-endian 16-bit)
    * Biomes:    Biomes16v2 (little-endian 16-bit), Biomes16 (legacy), Biomes (vanilla 8-bit)
- BlockLight & SkyLight nibbles, HeightMap, InhabitedTime, and TileEntities
- Export to gtnh-base-designer JSON (viewer_template.html / render_build.py) and
  GTNH 1.7.10 Schematica (.schematic) with automatic local ID remapping for IDs > 4095.
"""

from __future__ import annotations

import gzip
import hashlib
import io
import json
import math
import os
import re
import struct
import sys
import zlib
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple

# Allow importing sibling dsl/ modules when run from repo root or world_sync/
_REPO_ROOT = Path(__file__).resolve().parent.parent
_DSL_DIR = _REPO_ROOT / "dsl"
if str(_DSL_DIR) not in sys.path:
    sys.path.insert(0, str(_DSL_DIR))

from mc_blocks import BlockSpec, ID_META_TO_ALIAS, MC_NAME_TO_ID, REGISTRY  # noqa: E402
from mc_complex import decode_arch_shape_nbt, decode_carpenter_nbt, decode_multipart_nbt  # noqa: E402
from mc_schematic import NBTInt, write_schematic  # noqa: E402

# ---------------------------------------------------------------------------
# Minimal fast pure-Python NBT Reader (1.7.10 tags 0..11)
# ---------------------------------------------------------------------------
TAG_END = 0
TAG_BYTE = 1
TAG_SHORT = 2
TAG_INT = 3
TAG_LONG = 4
TAG_FLOAT = 5
TAG_DOUBLE = 6
TAG_BYTE_ARRAY = 7
TAG_STRING = 8
TAG_LIST = 9
TAG_COMPOUND = 10
TAG_INT_ARRAY = 11


class NBTReader:
    """Fast binary NBT parser using memoryview + struct.unpack_from."""

    def __init__(self, data: bytes) -> None:
        self.buf = memoryview(data)
        self.pos = 0
        self.length = len(data)

    def _read_bytes(self, n: int) -> bytes:
        end = self.pos + n
        if end > self.length:
            raise EOFError(f"Unexpected EOF in NBT stream at offset {self.pos} (need {n} bytes)")
        out = self.buf[self.pos : end].tobytes()
        self.pos = end
        return out

    def _read_str(self) -> str:
        (n,) = struct.unpack_from(">H", self.buf, self.pos)
        self.pos += 2
        end = self.pos + n
        if end > self.length:
            raise EOFError("Unexpected EOF reading NBT string")
        s = self.buf[self.pos : end].tobytes().decode("utf-8", errors="replace")
        self.pos = end
        return s

    def read_payload(self, tag_type: int) -> Any:
        if tag_type == TAG_BYTE:
            (v,) = struct.unpack_from(">b", self.buf, self.pos)
            self.pos += 1
            return v
        if tag_type == TAG_SHORT:
            (v,) = struct.unpack_from(">h", self.buf, self.pos)
            self.pos += 2
            return v
        if tag_type == TAG_INT:
            (v,) = struct.unpack_from(">i", self.buf, self.pos)
            self.pos += 4
            return v
        if tag_type == TAG_LONG:
            (v,) = struct.unpack_from(">q", self.buf, self.pos)
            self.pos += 8
            return v
        if tag_type == TAG_FLOAT:
            (v,) = struct.unpack_from(">f", self.buf, self.pos)
            self.pos += 4
            return v
        if tag_type == TAG_DOUBLE:
            (v,) = struct.unpack_from(">d", self.buf, self.pos)
            self.pos += 8
            return v
        if tag_type == TAG_BYTE_ARRAY:
            (n,) = struct.unpack_from(">i", self.buf, self.pos)
            self.pos += 4
            return self._read_bytes(n)
        if tag_type == TAG_STRING:
            return self._read_str()
        if tag_type == TAG_LIST:
            elem_type, n = struct.unpack_from(">Bi", self.buf, self.pos)
            self.pos += 5
            if n <= 0:
                return []
            return [self.read_payload(elem_type) for _ in range(n)]
        if tag_type == TAG_COMPOUND:
            out: Dict[str, Any] = {}
            while True:
                (t,) = struct.unpack_from(">B", self.buf, self.pos)
                self.pos += 1
                if t == TAG_END:
                    break
                name = self._read_str()
                out[name] = self.read_payload(t)
            return out
        if tag_type == TAG_INT_ARRAY:
            (n,) = struct.unpack_from(">i", self.buf, self.pos)
            self.pos += 4
            if n <= 0:
                return []
            vals = list(struct.unpack_from(f">{n}i", self.buf, self.pos))
            self.pos += 4 * n
            return vals
        raise ValueError(f"Unsupported NBT tag type: {tag_type}")

    def read_root(self) -> Tuple[str, Dict[str, Any]]:
        (t,) = struct.unpack_from(">B", self.buf, self.pos)
        self.pos += 1
        if t != TAG_COMPOUND:
            raise ValueError(f"Expected root TAG_COMPOUND (10), got {t}")
        name = self._read_str()
        return name, self.read_payload(TAG_COMPOUND)


def parse_nbt_bytes(data: bytes) -> Dict[str, Any]:
    """Parse raw or gzip-compressed NBT bytes and return the root compound."""
    if len(data) >= 2 and data[:2] == b"\x1f\x8b":
        data = gzip.decompress(data)
    _, root = NBTReader(data).read_root()
    return root


# ---------------------------------------------------------------------------
# Vanilla 1.7.10 fallback ID -> mc_name map & biome names
# ---------------------------------------------------------------------------
VANILLA_ID_TO_NAME: Dict[int, str] = {
    0: "minecraft:air",
    1: "minecraft:stone",
    2: "minecraft:grass",
    3: "minecraft:dirt",
    4: "minecraft:cobblestone",
    5: "minecraft:planks",
    6: "minecraft:sapling",
    7: "minecraft:bedrock",
    8: "minecraft:flowing_water",
    9: "minecraft:water",
    10: "minecraft:flowing_lava",
    11: "minecraft:lava",
    12: "minecraft:sand",
    13: "minecraft:gravel",
    14: "minecraft:gold_ore",
    15: "minecraft:iron_ore",
    16: "minecraft:coal_ore",
    17: "minecraft:log",
    18: "minecraft:leaves",
    19: "minecraft:sponge",
    20: "minecraft:glass",
    21: "minecraft:lapis_ore",
    22: "minecraft:lapis_block",
    23: "minecraft:dispenser",
    24: "minecraft:sandstone",
    25: "minecraft:noteblock",
    26: "minecraft:bed",
    27: "minecraft:golden_rail",
    28: "minecraft:detector_rail",
    29: "minecraft:sticky_piston",
    30: "minecraft:web",
    31: "minecraft:tallgrass",
    32: "minecraft:deadbush",
    33: "minecraft:piston",
    35: "minecraft:wool",
    37: "minecraft:yellow_flower",
    38: "minecraft:red_flower",
    39: "minecraft:brown_mushroom",
    40: "minecraft:red_mushroom",
    41: "minecraft:gold_block",
    42: "minecraft:iron_block",
    43: "minecraft:double_stone_slab",
    44: "minecraft:stone_slab",
    45: "minecraft:brick_block",
    46: "minecraft:tnt",
    47: "minecraft:bookshelf",
    48: "minecraft:mossy_cobblestone",
    49: "minecraft:obsidian",
    50: "minecraft:torch",
    51: "minecraft:fire",
    52: "minecraft:mob_spawner",
    53: "minecraft:oak_stairs",
    54: "minecraft:chest",
    55: "minecraft:redstone_wire",
    56: "minecraft:diamond_ore",
    57: "minecraft:diamond_block",
    58: "minecraft:crafting_table",
    59: "minecraft:wheat",
    60: "minecraft:farmland",
    61: "minecraft:furnace",
    62: "minecraft:lit_furnace",
    63: "minecraft:standing_sign",
    64: "minecraft:wooden_door",
    65: "minecraft:ladder",
    66: "minecraft:rail",
    67: "minecraft:stone_stairs",
    68: "minecraft:wall_sign",
    69: "minecraft:lever",
    70: "minecraft:stone_pressure_plate",
    71: "minecraft:iron_door",
    72: "minecraft:wooden_pressure_plate",
    73: "minecraft:redstone_ore",
    74: "minecraft:lit_redstone_ore",
    75: "minecraft:unlit_redstone_torch",
    76: "minecraft:redstone_torch",
    77: "minecraft:stone_button",
    78: "minecraft:snow_layer",
    79: "minecraft:ice",
    80: "minecraft:snow",
    81: "minecraft:cactus",
    82: "minecraft:clay",
    83: "minecraft:reeds",
    84: "minecraft:jukebox",
    85: "minecraft:fence",
    86: "minecraft:pumpkin",
    87: "minecraft:netherrack",
    88: "minecraft:soul_sand",
    89: "minecraft:glowstone",
    90: "minecraft:portal",
    91: "minecraft:lit_pumpkin",
    95: "minecraft:stained_glass",
    96: "minecraft:trapdoor",
    97: "minecraft:monster_egg",
    98: "minecraft:stonebrick",
    99: "minecraft:brown_mushroom_block",
    100: "minecraft:red_mushroom_block",
    101: "minecraft:iron_bars",
    102: "minecraft:glass_pane",
    103: "minecraft:melon_block",
    106: "minecraft:vine",
    107: "minecraft:fence_gate",
    108: "minecraft:brick_stairs",
    109: "minecraft:stone_brick_stairs",
    110: "minecraft:mycelium",
    111: "minecraft:waterlily",
    112: "minecraft:nether_brick",
    113: "minecraft:nether_brick_fence",
    114: "minecraft:nether_brick_stairs",
    116: "minecraft:enchanting_table",
    121: "minecraft:end_stone",
    123: "minecraft:redstone_lamp",
    124: "minecraft:lit_redstone_lamp",
    125: "minecraft:double_wooden_slab",
    126: "minecraft:wooden_slab",
    128: "minecraft:sandstone_stairs",
    129: "minecraft:emerald_ore",
    130: "minecraft:ender_chest",
    133: "minecraft:emerald_block",
    134: "minecraft:spruce_stairs",
    135: "minecraft:birch_stairs",
    136: "minecraft:jungle_stairs",
    138: "minecraft:beacon",
    139: "minecraft:cobblestone_wall",
    143: "minecraft:wooden_button",
    145: "minecraft:anvil",
    146: "minecraft:trapped_chest",
    151: "minecraft:daylight_detector",
    152: "minecraft:redstone_block",
    153: "minecraft:quartz_ore",
    154: "minecraft:hopper",
    155: "minecraft:quartz_block",
    156: "minecraft:quartz_stairs",
    158: "minecraft:dropper",
    159: "minecraft:stained_hardened_clay",
    160: "minecraft:stained_glass_pane",
    161: "minecraft:leaves2",
    162: "minecraft:log2",
    163: "minecraft:acacia_stairs",
    164: "minecraft:dark_oak_stairs",
    170: "minecraft:hay_block",
    171: "minecraft:carpet",
    172: "minecraft:hardened_clay",
    173: "minecraft:coal_block",
    174: "minecraft:packed_ice",
    175: "minecraft:double_plant",
}

VANILLA_BIOMES: Dict[int, str] = {
    0: "Ocean",
    1: "Plains",
    2: "Desert",
    3: "Extreme Hills",
    4: "Forest",
    5: "Taiga",
    6: "Swampland",
    7: "River",
    8: "Hell",
    9: "Sky",
    10: "FrozenOcean",
    11: "FrozenRiver",
    12: "Ice Plains",
    13: "Ice Mountains",
    14: "MushroomIsland",
    16: "Beach",
    21: "Jungle",
    24: "Deep Ocean",
    27: "Birch Forest",
    29: "Roofed Forest",
    30: "Cold Taiga",
    32: "Mega Taiga",
    35: "Savanna",
    37: "Mesa",
}

# Build reverse lookup from (mc_name, meta) -> BlockSpec for known vanilla blocks
_MC_NAME_META_TO_SPEC: Dict[Tuple[str, int], BlockSpec] = {}
_MC_NAME_TO_DEFAULT_SPEC: Dict[str, BlockSpec] = {}
for _spec in REGISTRY.values():
    _MC_NAME_META_TO_SPEC.setdefault((_spec.mc_name, _spec.meta), _spec)
    _MC_NAME_TO_DEFAULT_SPEC.setdefault(_spec.mc_name, _spec)


# ---------------------------------------------------------------------------
# EndlessIDs subchunk & biome decoding helpers
# ---------------------------------------------------------------------------
def _nibble(arr: bytes, idx: int) -> int:
    """Minecraft Anvil NibbleArray: even index = low nibble, odd index = high nibble."""
    b = arr[idx >> 1]
    return (b & 0x0F) if (idx & 1) == 0 else ((b >> 4) & 0x0F)


def decode_section_blocks(sec: Dict[str, Any]) -> Tuple[List[int], List[int], bytes, bytes]:
    """Decode a 16x16x16 Anvil/EndlessIDs section into (block_ids, metas, block_light, sky_light).

    Verified against FalsePattern/EndlessIDs BlockIDManager.java and BlockMetaManager.java.
    """
    n = 4096
    # 1. Block IDs
    if "Blocks16" in sec:
        # Legacy NotEnoughIDs DFU: big-endian unsigned shorts
        raw16: bytes = sec["Blocks16"]
        block_ids = list(struct.unpack(f">{n}H", raw16[: n * 2]))
    else:
        b1: bytes = sec["Blocks"]
        b2_low: Optional[bytes] = sec.get("Add")
        b2_high: Optional[bytes] = sec.get("BlocksB2Hi")
        b3: Optional[bytes] = sec.get("BlocksB3")

        if b2_low is None and b2_high is None and b3 is None:
            block_ids = list(b1)
        else:
            block_ids = [0] * n
            for i in range(n):
                bid = b1[i]
                if b2_low is not None:
                    bid |= _nibble(b2_low, i) << 8
                if b2_high is not None:
                    bid |= _nibble(b2_high, i) << 12
                if b3 is not None:
                    bid |= b3[i] << 16
                block_ids[i] = bid

    # 2. Metadata
    if "Data16" in sec:
        raw_d16: bytes = sec["Data16"]
        metas = list(struct.unpack(f">{n}H", raw_d16[: n * 2]))
    else:
        m1_low: bytes = sec.get("Data", b"\x00" * 2048)
        m1_high: Optional[bytes] = sec.get("Data1High")
        m2: Optional[bytes] = sec.get("Data2")
        metas = [0] * n
        for i in range(n):
            meta = _nibble(m1_low, i)
            if m1_high is not None:
                meta |= _nibble(m1_high, i) << 4
            if m2 is not None:
                meta |= m2[i] << 8
            metas[i] = meta

    block_light: bytes = sec.get("BlockLight", b"\x00" * 2048)
    sky_light: bytes = sec.get("SkyLight", b"\xff" * 2048)
    return block_ids, metas, block_light, sky_light


def decode_chunk_biomes(level: Dict[str, Any]) -> List[int]:
    """Decode 256 (16x16) biome IDs from chunk Level NBT.

    Verified against FalsePattern/EndlessIDs BiomeManager.java & Hooks.java:
    - Biomes16v2: 512 bytes, little-endian unsigned 16-bit
    - Biomes16:   512 bytes, legacy split byte arrays
    - Biomes:     256 bytes, vanilla unsigned 8-bit
    """
    if "Biomes16v2" in level:
        raw: bytes = level["Biomes16v2"]
        if len(raw) >= 512:
            return list(struct.unpack("<256H", raw[:512]))
    if "Biomes16" in level:
        raw = level["Biomes16"]
        if len(raw) >= 512:
            return [raw[i] | (raw[i + 256] << 8) for i in range(256)]
    if "Biomes" in level:
        raw = level["Biomes"]
        return [b for b in raw[:256]]
    return [0] * 256


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------
@dataclass
class ChunkData:
    cx: int
    cz: int
    inhabited_time: int
    biomes: List[int]  # 256 entries, indexed (z << 4) | x
    height_map: List[int]  # 256 entries, indexed (z << 4) | x
    sections: Dict[int, Tuple[List[int], List[int], bytes, bytes]]  # sy -> (ids, metas, bl, sl)
    tile_entities: List[Dict[str, Any]]


@dataclass
class ExtractedRegion:
    name: str
    dim: int
    min_pos: Tuple[int, int, int]
    max_pos: Tuple[int, int, int]
    # world (x, y, z) -> (mc_name, meta, block_light, sky_light)
    voxels: Dict[Tuple[int, int, int], Tuple[str, int, int, int]]
    # world (x, z) -> biome_id
    biomes: Dict[Tuple[int, int], int]
    # world (x, z) -> highest non-air Y inside box
    surface_y: Dict[Tuple[int, int], int]
    tile_entities: List[Dict[str, Any]]
    chunks_loaded: List[Tuple[int, int]]
    chunks_missing: List[Tuple[int, int]]
    # world (x, y, z) of air block directly above a solid block -> (block_light, sky_light)
    surface_air_light: Dict[Tuple[int, int, int], Tuple[int, int]] = field(default_factory=dict)

    def dimensions(self) -> Tuple[int, int, int]:
        return (
            self.max_pos[0] - self.min_pos[0] + 1,
            self.max_pos[1] - self.min_pos[1] + 1,
            self.max_pos[2] - self.min_pos[2] + 1,
        )

    def block_counts(self) -> List[Tuple[str, int]]:
        c: Counter[str] = Counter()
        for mc_name, meta, _, _ in self.voxels.values():
            key = f"{mc_name}:{meta}" if meta else mc_name
            c[key] += 1
        return c.most_common()

    def survey_report(self) -> Dict[str, Any]:
        w, h, l = self.dimensions()
        min_x, min_y, min_z = self.min_pos
        max_x, max_y, max_z = self.max_pos

        ys = sorted(self.surface_y.values())
        elev = (
            {
                "min_y": ys[0],
                "median_y": ys[len(ys) // 2],
                "max_y": ys[-1],
                "columns_with_blocks": len(ys),
            }
            if ys
            else {"min_y": None, "median_y": None, "max_y": None, "columns_with_blocks": 0}
        )

        biome_counts: Counter[str] = Counter()
        for bid in self.biomes.values():
            bname = VANILLA_BIOMES.get(bid, f"biome_{bid}")
            biome_counts[f"{bname} ({bid})"] += 1

        # Count dark walkable spots (block_light < 8 on air directly above a solid block with 2-block headroom)
        dark_interior = 0
        dark_outdoor = 0
        for (ax, ay, az), (bl, sl) in self.surface_air_light.items():
            if ay + 1 > max_y or (ax, ay + 1, az) in self.voxels:
                continue
            below = self.voxels.get((ax, ay - 1, az))
            if below is None:
                continue
            mc_name = below[0]
            if any(tok in mc_name for tok in ("water", "lava", "tallgrass", "flower", "leaves", "torch", "snow_layer")):
                continue
            if bl < 8:
                if sl < 8:
                    dark_interior += 1
                else:
                    dark_outdoor += 1

        te_by_id: Counter[str] = Counter()
        gt_machines: Counter[int] = Counter()
        for te in self.tile_entities:
            tid = str(te.get("id", "unknown"))
            te_by_id[tid] += 1
            if "mID" in te and isinstance(te["mID"], int):
                gt_machines[te["mID"]] += 1

        min_cx, max_cx = min_x >> 4, max_x >> 4
        min_cz, max_cz = min_z >> 4, max_z >> 4

        return {
            "name": self.name,
            "dimension": self.dim,
            "bounds": {"min": [min_x, min_y, min_z], "max": [max_x, max_y, max_z]},
            "dimensions": {"width_x": w, "height_y": h, "length_z": l},
            "chunks": {
                "range_x": [min_cx, max_cx],
                "range_z": [min_cz, max_cz],
                "loaded": len(self.chunks_loaded),
                "missing": len(self.chunks_missing),
            },
            "total_non_air_blocks": len(self.voxels),
            "elevation": elev,
            "lighting": {
                "dark_interior_walkable_tiles": dark_interior,
                "dark_outdoor_walkable_tiles": dark_outdoor,
            },
            "biomes": dict(biome_counts.most_common(12)),
            "top_blocks": [{"block": k, "count": v} for k, v in self.block_counts()[:30]],
            "tile_entities": {
                "total": len(self.tile_entities),
                "by_id": dict(te_by_id.most_common(20)),
                "gregtech_mIDs": dict(gt_machines.most_common(20)),
            },
        }

    def to_designer_dict(self) -> Dict[str, Any]:
        """Convert to the exact JSON format consumed by renderer/render_build.py & viewer_template.html."""
        min_x, min_y, min_z = self.min_pos
        w, h, l = self.dimensions()
        palette_list: List[Dict[str, Any]] = []
        key_to_idx: Dict[Tuple[str, int], int] = {}
        blocks_compact: List[List[int]] = []
        complex_list: List[Dict[str, Any]] = []
        bom_counter: Counter[Tuple[str, str]] = Counter()

        def ensure_palette_key(mc_name: str, meta: int) -> int:
            pkey = (mc_name, meta)
            if pkey not in key_to_idx:
                pentry = _synthesize_palette_entry(mc_name, meta)
                key_to_idx[pkey] = len(palette_list)
                palette_list.append(pentry)
            return key_to_idx[pkey]

        # Index TileEntities by world (x, y, z)
        te_by_pos: Dict[Tuple[int, int, int], Dict[str, Any]] = {}
        for te in self.tile_entities:
            if "x" in te and "y" in te and "z" in te:
                te_by_pos[(int(te["x"]), int(te["y"]), int(te["z"]))] = te

        for (x, y, z), (mc_name, meta, _, _) in sorted(self.voxels.items()):
            te = te_by_pos.get((x, y, z))
            if te is not None:
                tid = str(te.get("id", ""))
                decoded = None
                if tid == "savedMultipart":
                    decoded = decode_multipart_nbt(te)
                elif tid == "gcewing.shape":
                    decoded = decode_arch_shape_nbt(te)
                elif tid.startswith("TileEntityCarpenters"):
                    decoded = decode_carpenter_nbt(te, mc_name)
                if decoded is not None:
                    parts_json = []
                    for prim in decoded.primitives:
                        pspec = REGISTRY[prim.material_alias]
                        pidx = ensure_palette_key(pspec.mc_name, pspec.meta)
                        parts_json.append(
                            {
                                "prim": prim.prim,
                                "bounds": [round(v, 4) for v in prim.bounds],
                                "palette_idx": pidx,
                                "facing": prim.facing,
                                "upside_down": prim.upside_down,
                            }
                        )
                    complex_list.append(
                        {
                            "pos": [x - min_x, y - min_y, z - min_z],
                            "stage": decoded.stage,
                            "category": decoded.category,
                            "mc_name": decoded.mc_name,
                            "te_id": decoded.te_id,
                            "label": decoded.label,
                            "details": list(decoded.details),
                            "light": decoded.light,
                            "occludes": decoded.occludes,
                            "parts": parts_json,
                        }
                    )
                    for b in decoded.bom_entries:
                        bom_counter[(b.item, decoded.mc_name)] += b.count
                    continue
                if "mID" in te and isinstance(te["mID"], int):
                    pidx = ensure_palette_key(mc_name, meta)
                    mid = int(te["mID"])
                    complex_list.append(
                        {
                            "pos": [x - min_x, y - min_y, z - min_z],
                            "stage": "2b",
                            "category": "gregtech",
                            "mc_name": mc_name,
                            "te_id": tid,
                            "label": f"GregTech Machine (mID={mid})",
                            "details": [f"Block: {mc_name}:{meta}", f"TE: {tid}", f"mID: {mid}"],
                            "light": 0,
                            "occludes": True,
                            "parts": [{"prim": "box", "bounds": [0, 0, 0, 1, 1, 1], "palette_idx": pidx, "facing": "n", "upside_down": False}],
                        }
                    )
                    bom_counter[(f"GregTech mID={mid}", mc_name)] += 1
                    continue

            pidx = ensure_palette_key(mc_name, meta)
            blocks_compact.append([x - min_x, y - min_y, z - min_z, pidx])
            pe = palette_list[pidx]
            bom_counter[(pe["label"], pe["mc_name"])] += 1

        bom = [
            {"label": label, "mc_name": mc_name, "count": count}
            for (label, mc_name), count in bom_counter.most_common()
        ]

        survey = self.survey_report()
        return {
            "name": self.name,
            "dimensions": {"width": w, "height": h, "length": l},
            "origin": [min_x, min_y, min_z],
            "palette": palette_list,
            "voxels": blocks_compact,
            "complex": complex_list,
            "cameras": {},
            "bom": bom,
            "lint": {
                "name": self.name,
                "dimensions": {"width_x": w, "height_y": h, "length_z": l},
                "bounds": {"min": list(self.min_pos), "max": list(self.max_pos)},
                "total_blocks": len(self.voxels),
                "chunks_spanned": [
                    (self.max_pos[0] >> 4) - (self.min_pos[0] >> 4) + 1,
                    (self.max_pos[2] >> 4) - (self.min_pos[2] >> 4) + 1,
                ],
                "warnings": (
                    [f"{len(self.chunks_missing)} chunk(s) in box were missing from snapshot."]
                    if self.chunks_missing
                    else []
                ),
            },
            "world_survey": survey,
        }

    def save_designer_json(self, path: str | Path) -> Dict[str, Any]:
        data = self.to_designer_dict()
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, separators=(",", ":"))
        return data

    def export_schematic(self, path: str | Path, *, include_tile_entities: bool = True) -> Dict[str, Any]:
        """Export to a GTNH 1.7.10 Schematica .schematic file (including TileEntities).

        Automatically remaps EndlessIDs block IDs (> 4095) into compact local IDs (256..4095)
        with exact SchematicaMapping entries so GTNH Schematica & RenderBridgeMod load them cleanly.
        """
        min_x, min_y, min_z = self.min_pos
        w, h, l = self.dimensions()
        size = w * h * l
        block_ids = [0] * size
        metadata = [0] * size

        # Build compact local ID mapping: keep vanilla IDs < 256, assign modded blocks 256..4095
        name_to_local_id: Dict[str, int] = {"minecraft:air": 0}
        next_mod_id = 256

        for (x, y, z), (mc_name, meta, _, _) in self.voxels.items():
            if mc_name not in name_to_local_id:
                vanilla_id = MC_NAME_TO_ID.get(mc_name)
                if vanilla_id is not None and 0 < vanilla_id < 256 and vanilla_id not in name_to_local_id.values():
                    name_to_local_id[mc_name] = vanilla_id
                else:
                    if next_mod_id > 4095:
                        raise ValueError("Region exceeds 4095 unique block types supported by 1.7.10 .schematic")
                    name_to_local_id[mc_name] = next_mod_id
                    next_mod_id += 1
            lx, ly, lz = x - min_x, y - min_y, z - min_z
            idx = lx + (ly * l + lz) * w
            block_ids[idx] = name_to_local_id[mc_name]
            metadata[idx] = meta & 0xFFFF

        shifted_tes: List[Dict[str, Any]] = []
        if include_tile_entities:
            for te in self.tile_entities:
                if "x" in te and "y" in te and "z" in te:
                    tcopy = dict(te)
                    tcopy["x"] = NBTInt(int(te["x"]) - min_x)
                    tcopy["y"] = NBTInt(int(te["y"]) - min_y)
                    tcopy["z"] = NBTInt(int(te["z"]) - min_z)
                    shifted_tes.append(tcopy)

        Path(path).parent.mkdir(parents=True, exist_ok=True)
        write_schematic(
            str(path), w, h, l, block_ids, metadata, name_to_local_id,
            tile_entities=shifted_tes,
        )
        return {
            "path": str(path),
            "width": w,
            "height": h,
            "length": l,
            "blocks": len(self.voxels),
            "tile_entities": len(shifted_tes),
            "unique_block_types": len(name_to_local_id) - 1,
        }


# ---------------------------------------------------------------------------
# Palette synthesis for vanilla + modded GTNH blocks
# ---------------------------------------------------------------------------
def _deterministic_color(key: str, base_range: Tuple[int, int] = (75, 210)) -> Tuple[int, int, int]:
    digest = hashlib.md5(key.encode("utf-8")).digest()
    lo, hi = base_range
    span = hi - lo
    return (
        lo + (digest[0] % span),
        lo + (digest[1] % span),
        lo + (digest[2] % span),
    )


def _synthesize_palette_entry(mc_name: str, meta: int) -> Dict[str, Any]:
    # 1. Exact or default match in gtnh-base-designer vanilla registry
    spec = _MC_NAME_META_TO_SPEC.get((mc_name, meta)) or _MC_NAME_TO_DEFAULT_SPEC.get(mc_name)
    if spec is not None:
        return {
            "alias": f"{spec.alias}" if spec.meta == meta else f"{spec.alias}:{meta}",
            "mc_name": mc_name,
            "id": spec.block_id,
            "meta": meta,
            "shape": spec.shape,
            "facing": spec.facing,
            "upside_down": spec.upside_down,
            "occludes": spec.occludes,
            "light": spec.light,
            "tex_key": spec.tex_key,
            "color": list(spec.color),
            "alpha": spec.alpha,
            "label": spec.display_name(),
        }

    # 2. Heuristics for uncataloged vanilla & modded GTNH blocks
    lower = mc_name.lower()
    modid, _, bname = mc_name.partition(":")
    short_label = f"{modid}:{bname}" + (f":{meta}" if meta else "")

    shape = "full"
    occludes = True
    alpha = 1.0
    light = 0
    tex_key = "stone"
    color = _deterministic_color(f"{mc_name}:{meta}")

    if "water" in lower:
        shape, occludes, alpha, tex_key, color = "glass", False, 0.55, "glass", (56, 118, 205)
    elif "lava" in lower:
        shape, occludes, light, tex_key, color = "full", True, 15, "glowstone", (232, 102, 24)
    elif "glass_pane" in lower or "pane" in lower:
        shape, occludes, alpha, tex_key = "pane", False, 0.45, "glass"
    elif "glass" in lower or "clear" in lower:
        shape, occludes, alpha, tex_key = "glass", False, 0.45, "glass"
    elif "torch" in lower:
        shape, occludes, light, tex_key, color = "torch", False, 14, "torch", (245, 198, 72)
    elif "glow" in lower or "lamp" in lower or "lantern" in lower or "light" in lower:
        light, tex_key = 15, "glowstone"
    elif "slab" in lower:
        shape, occludes = ("slab_top" if (meta & 8) else "slab_bottom"), False
    elif "stair" in lower:
        shape, occludes = "stair", False
    elif "fence" in lower or "post" in lower:
        shape, occludes = "fence", False
    elif "wall" in lower and "sign" not in lower:
        shape, occludes = "wall", False
    elif "carpet" in lower or "snow_layer" in lower or "pressure_plate" in lower:
        shape, occludes = "carpet", False
    elif "leaves" in lower or "foliage" in lower:
        occludes, tex_key, color = False, "stone", (62, 128, 52)
    elif "tallgrass" in lower or "flower" in lower or "bush" in lower or "sapling" in lower or "crop" in lower:
        shape, occludes, color = "torch", False, (86, 156, 62)
    elif "log" in lower or "wood" in lower or "plank" in lower:
        tex_key, color = "oak_planks", (132, 98, 62)
    elif "brick" in lower:
        tex_key = "stone_brick"
    elif "gregtech" in modid.lower():
        tex_key = "iron_block"
        if "machine" in lower:
            color = (158, 172, 186)
        elif "casing" in lower:
            color = (130, 142, 156)
        elif "ore" in lower:
            tex_key, color = "stone", (142, 134, 128)
    elif "appliedenergistics" in modid.lower():
        tex_key, color = "iron_block", (110, 128, 168)
    elif "chisel" in modid.lower():
        tex_key = "stone_brick"

    return {
        "alias": short_label,
        "mc_name": mc_name,
        "id": 0,
        "meta": meta,
        "shape": shape,
        "facing": "",
        "upside_down": False,
        "occludes": occludes,
        "light": light,
        "tex_key": tex_key,
        "color": list(color),
        "alpha": alpha,
        "label": short_label,
    }


# ---------------------------------------------------------------------------
# WorldSave: reads level.dat + region/*.mca (any dimension)
# ---------------------------------------------------------------------------
_REGION_RE = re.compile(r"^r\.(-?\d+)\.(-?\d+)\.mca$")


class WorldSave:
    """Read-only accessor for a GTNH 2.9.x (1.7.10 + EndlessIDs) world save directory."""

    def __init__(self, world_dir: str | Path) -> None:
        self.root = Path(world_dir)
        if not self.root.exists():
            raise FileNotFoundError(f"World directory does not exist: {self.root}")
        self.level_info: Dict[str, Any] = {}
        self.id_to_name: Dict[int, str] = dict(VANILLA_ID_TO_NAME)
        self._load_level_dat()

    def _load_level_dat(self) -> None:
        level_path = self.root / "level.dat"
        if not level_path.exists():
            return
        root = parse_nbt_bytes(level_path.read_bytes())
        data = root.get("Data", {})
        self.level_info = {
            "level_name": data.get("LevelName", self.root.name),
            "spawn": [int(data.get("SpawnX", 0)), int(data.get("SpawnY", 64)), int(data.get("SpawnZ", 0))],
            "time": int(data.get("Time", 0)),
            "day_time": int(data.get("DayTime", 0)),
            "seed": int(data.get("RandomSeed", 0)),
            "version": int(data.get("version", 0)),
        }
        fml = root.get("FML", {})
        item_data = fml.get("ItemData", [])
        block_count = 0
        for entry in item_data:
            k = entry.get("K", "")
            v = entry.get("V")
            if isinstance(k, str) and isinstance(v, int):
                # Forge 1.7.10 prefixes block registry keys with \x01 and item keys with \x02
                if k.startswith("\x01"):
                    self.id_to_name[v] = k[1:]
                    block_count += 1
        self.level_info["fml_block_entries"] = block_count

    def region_dir(self, dim: int = 0) -> Path:
        if dim == 0:
            return self.root / "region"
        return self.root / f"DIM{dim}" / "region"

    def list_dimensions(self) -> List[int]:
        dims: List[int] = []
        if (self.root / "region").is_dir():
            dims.append(0)
        for p in sorted(self.root.iterdir()):
            if p.is_dir() and p.name.startswith("DIM"):
                try:
                    d = int(p.name[3:])
                except ValueError:
                    continue
                if (p / "region").is_dir():
                    dims.append(d)
        return sorted(dims)

    def list_regions(self, dim: int = 0) -> List[Tuple[int, int, Path]]:
        rdir = self.region_dir(dim)
        if not rdir.is_dir():
            return []
        out: List[Tuple[int, int, Path]] = []
        for p in sorted(rdir.iterdir()):
            m = _REGION_RE.match(p.name)
            if m:
                out.append((int(m.group(1)), int(m.group(2)), p))
        return out

    def list_chunks(self, dim: int = 0) -> List[Tuple[int, int]]:
        """Fast header-only scan of all populated chunks in a dimension."""
        chunks: List[Tuple[int, int]] = []
        for rx, rz, rpath in self.list_regions(dim):
            if rpath.stat().st_size < 8192:
                continue
            with open(rpath, "rb") as f:
                locs = f.read(4096)
            for idx in range(1024):
                (val,) = struct.unpack_from(">I", locs, idx * 4)
                if val != 0:
                    lx = idx & 31
                    lz = idx >> 5
                    chunks.append((rx * 32 + lx, rz * 32 + lz))
        return chunks

    def read_chunk(self, cx: int, cz: int, dim: int = 0) -> Optional[ChunkData]:
        rx, rz = cx >> 5, cz >> 5
        lx, lz = cx & 31, cz & 31
        rpath = self.region_dir(dim) / f"r.{rx}.{rz}.mca"
        if not rpath.exists():
            return None

        idx = (lx & 31) | ((lz & 31) << 5)
        with open(rpath, "rb") as f:
            f.seek(idx * 4)
            loc_bytes = f.read(4)
            if len(loc_bytes) < 4:
                return None
            (loc,) = struct.unpack(">I", loc_bytes)
            if loc == 0:
                return None
            sector_offset = loc >> 8
            sector_count = loc & 0xFF
            if sector_offset < 2 or sector_count == 0:
                return None
            f.seek(sector_offset * 4096)
            header = f.read(5)
            if len(header) < 5:
                return None
            length, comp_type = struct.unpack(">IB", header)
            if length <= 1:
                return None
            payload = f.read(length - 1)

        if comp_type == 1:
            raw_nbt = gzip.decompress(payload)
        elif comp_type == 2:
            raw_nbt = zlib.decompress(payload)
        elif comp_type == 3:
            raw_nbt = payload
        else:
            raise ValueError(f"Unsupported Anvil chunk compression type {comp_type} at chunk ({cx}, {cz})")

        root = parse_nbt_bytes(raw_nbt)
        level = root.get("Level", root)
        biomes = decode_chunk_biomes(level)
        height_map = list(level.get("HeightMap", [0] * 256))
        inhabited = int(level.get("InhabitedTime", 0))
        tile_entities = list(level.get("TileEntities", []))

        sections: Dict[int, Tuple[List[int], List[int], bytes, bytes]] = {}
        for sec in level.get("Sections", []):
            sy = int(sec["Y"])
            sections[sy] = decode_section_blocks(sec)

        return ChunkData(
            cx=cx,
            cz=cz,
            inhabited_time=inhabited,
            biomes=biomes,
            height_map=height_map,
            sections=sections,
            tile_entities=tile_entities,
        )

    def resolve_block_name(self, block_id: int) -> str:
        return self.id_to_name.get(block_id, f"unknown:block_{block_id}")

    def extract_region(
        self,
        x1: int,
        y1: int,
        z1: int,
        x2: int,
        y2: int,
        z2: int,
        *,
        dim: int = 0,
        name: str = "world_extract",
        skip_blocks: Optional[Set[str]] = None,
    ) -> ExtractedRegion:
        """Extract all non-air blocks, biomes, lighting, and TileEntities inside a world bounding box."""
        min_x, max_x = min(x1, x2), max(x1, x2)
        min_y, max_y = max(0, min(y1, y2)), min(255, max(y1, y2))
        min_z, max_z = min(z1, z2), max(z1, z2)

        skip = set(skip_blocks or set())
        skip.add("minecraft:air")

        voxels: Dict[Tuple[int, int, int], Tuple[str, int, int, int]] = {}
        biomes: Dict[Tuple[int, int], int] = {}
        surface_y: Dict[Tuple[int, int], int] = {}
        surface_air_light: Dict[Tuple[int, int, int], Tuple[int, int]] = {}
        tile_entities: List[Dict[str, Any]] = []
        chunks_loaded: List[Tuple[int, int]] = []
        chunks_missing: List[Tuple[int, int]] = []

        min_cx, max_cx = min_x >> 4, max_x >> 4
        min_cz, max_cz = min_z >> 4, max_z >> 4
        min_sy, max_sy = min_y >> 4, max_y >> 4

        for cx in range(min_cx, max_cx + 1):
            for cz in range(min_cz, max_cz + 1):
                chunk = self.read_chunk(cx, cz, dim=dim)
                if chunk is None:
                    chunks_missing.append((cx, cz))
                    continue
                chunks_loaded.append((cx, cz))

                # Overlap in local chunk coordinates
                lx0 = max(0, min_x - (cx << 4))
                lx1 = min(15, max_x - (cx << 4))
                lz0 = max(0, min_z - (cz << 4))
                lz1 = min(15, max_z - (cz << 4))

                # Biomes
                for lz in range(lz0, lz1 + 1):
                    wz = (cz << 4) + lz
                    for lx in range(lx0, lx1 + 1):
                        wx = (cx << 4) + lx
                        biomes[(wx, wz)] = chunk.biomes[(lz << 4) | lx]

                # Blocks
                for sy in range(min_sy, max_sy + 1):
                    sec = chunk.sections.get(sy)
                    if sec is None:
                        continue
                    ids, metas, bl_arr, sl_arr = sec
                    ly0 = max(0, min_y - (sy << 4))
                    ly1 = min(15, max_y - (sy << 4))
                    for ly in range(ly0, ly1 + 1):
                        wy = (sy << 4) + ly
                        y_off = ly << 8
                        for lz in range(lz0, lz1 + 1):
                            wz = (cz << 4) + lz
                            yz_off = y_off | (lz << 4)
                            for lx in range(lx0, lx1 + 1):
                                idx = yz_off | lx
                                wx = (cx << 4) + lx
                                bid = ids[idx]
                                if bid == 0:
                                    if (wx, wy - 1, wz) in voxels:
                                        surface_air_light[(wx, wy, wz)] = (
                                            _nibble(bl_arr, idx),
                                            _nibble(sl_arr, idx),
                                        )
                                    continue
                                mc_name = self.resolve_block_name(bid)
                                if mc_name in skip:
                                    continue
                                meta = metas[idx]
                                bl = _nibble(bl_arr, idx)
                                sl = _nibble(sl_arr, idx)
                                voxels[(wx, wy, wz)] = (mc_name, meta, bl, sl)
                                prev_y = surface_y.get((wx, wz), -1)
                                if wy > prev_y:
                                    surface_y[(wx, wz)] = wy

                # TileEntities inside bounding box
                for te in chunk.tile_entities:
                    tx = te.get("x")
                    ty = te.get("y")
                    tz = te.get("z")
                    if (
                        isinstance(tx, int)
                        and isinstance(ty, int)
                        and isinstance(tz, int)
                        and min_x <= tx <= max_x
                        and min_y <= ty <= max_y
                        and min_z <= tz <= max_z
                    ):
                        tile_entities.append(te)

        return ExtractedRegion(
            name=name,
            dim=dim,
            min_pos=(min_x, min_y, min_z),
            max_pos=(max_x, max_y, max_z),
            voxels=voxels,
            biomes=biomes,
            surface_y=surface_y,
            tile_entities=tile_entities,
            chunks_loaded=chunks_loaded,
            chunks_missing=chunks_missing,
            surface_air_light=surface_air_light,
        )
