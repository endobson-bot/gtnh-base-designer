"""Complex block & TileEntity definitions for GTNH 2.9.x base design.

Supports:
- Stage 2A (GTNH Schematica hologram + Printer compatible):
    * Forge Microblocks (ForgeMultipart:block, TE 'savedMultipart') with multi-part cell merging
    * ArchitectureCraft (ArchitectureCraft:shape, TE 'gcewing.shape')
    * Carpenter's Blocks (CarpentersBlocks:*, TE 'TileEntityCarpentersBlock' with portable cbUniqueId)
- Stage 2B (Manual placement / RenderBridgeMod beauty-shot + Three.js Stage 2 Focus guide):
    * EnderIO Painted Blocks (TE 'tileEntityPaintedBlock')
    * Thaumcraft 4, BiblioCraft, GregTech machine mockups, Vanilla TEs, and arbitrary custom TEs
    * Entities (item frames, paintings, armor stands)

All NBT field names, TE IDs, and slot encodings are verified against GTNewHorizons mod sources.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

from mc_blocks import BlockSpec, REGISTRY, resolve_block
from mc_schematic import NBTByte, NBTInt, NBTList, NBTShort, TAG_COMPOUND


# ---------------------------------------------------------------------------
# Sub-voxel preview primitives & BOM entries
# ---------------------------------------------------------------------------
@dataclass
class SubVoxelPrimitive:
    """Normalized [0..1] geometry primitive inside a single voxel cell for Three.js."""

    prim: str  # "box", "wedge", "cylinder"
    bounds: Tuple[float, float, float, float, float, float]  # x0, y0, z0, x1, y1, z1
    material_alias: str
    facing: str = "n"  # n, s, e, w (for wedges) or y, x, z (for cylinders)
    upside_down: bool = False


@dataclass
class BomEntry:
    item: str
    count: int = 1
    stage: str = "2a"  # "1", "2a", "2b"
    category: str = "tile_entity"
    notes: str = ""


@dataclass
class TileEntityPlacement:
    """A TileEntity-backed block at a single (x, y, z) cell."""

    mc_name: str
    meta: int
    te_id: str
    stage: str  # "2a" (Schematica-printable) or "2b" (manual / guide-only)
    category: str  # "microblock", "architecturecraft", "carpenters", "enderio_painted", "tile_entity"
    nbt: Dict[str, Any]  # Typed NBT fields (excluding x, y, z which are injected on export)
    primitives: List[SubVoxelPrimitive]
    bom_entries: List[BomEntry]
    label: str
    details: List[str] = field(default_factory=list)
    light: int = 0
    occludes: bool = False
    kind_data: Dict[str, Any] = field(default_factory=dict)

    def to_schematic_nbt(self, lx: int, ly: int, lz: int) -> Dict[str, Any]:
        out: Dict[str, Any] = {"id": self.te_id, "x": NBTInt(lx), "y": NBTInt(ly), "z": NBTInt(lz)}
        out.update(self.nbt)
        return out


@dataclass
class EntityPlacement:
    """A non-block entity (e.g., item frame, painting, armor stand) — always Stage 2B."""

    entity_id: str
    pos: Tuple[float, float, float]
    nbt: Dict[str, Any]
    label: str
    stage: str = "2b"
    bom_item: Optional[str] = None


# ---------------------------------------------------------------------------
# 1. Forge Microblocks (ForgeMultipart:block, TE 'savedMultipart')
# ---------------------------------------------------------------------------
FACE_SLOTS: Dict[str, int] = {
    "d": 0, "down": 0, "bottom": 0, "b": 0,
    "u": 1, "up": 1, "top": 1, "t": 1,
    "n": 2, "north": 2,
    "s": 3, "south": 3,
    "w": 4, "west": 4,
    "e": 5, "east": 5,
}
FACE_NAMES: Dict[int, str] = {0: "Bottom", 1: "Top", 2: "North", 3: "South", 4: "West", 5: "East"}

# PartMap.java edge indices (relative 0..11)
EDGE_SLOTS: Dict[str, int] = {
    # Along Y (vertical edges)
    "nw": 0, "nyn": 0,
    "sw": 1, "nyp": 1,
    "ne": 2, "pyn": 2,
    "se": 3, "pyp": 3,
    # Along Z (north-south horizontal edges)
    "bottom_w": 4, "down_w": 4, "nnz": 4,
    "bottom_e": 5, "down_e": 5, "pnz": 5,
    "top_w": 6, "up_w": 6, "npz": 6,
    "top_e": 7, "up_e": 7, "ppz": 7,
    # Along X (east-west horizontal edges)
    "bottom_n": 8, "down_n": 8, "xnn": 8,
    "top_n": 9, "up_n": 9, "xpn": 9,
    "bottom_s": 10, "down_s": 10, "xnp": 10,
    "top_s": 11, "up_s": 11, "xpp": 11,
}
EDGE_NAMES: Dict[int, str] = {
    0: "NW (Y)", 1: "SW (Y)", 2: "NE (Y)", 3: "SE (Y)",
    4: "Bottom-West (Z)", 5: "Bottom-East (Z)", 6: "Top-West (Z)", 7: "Top-East (Z)",
    8: "Bottom-North (X)", 9: "Top-North (X)", 10: "Bottom-South (X)", 11: "Top-South (X)",
}

# PartMap.java corner indices (relative 0..7)
CORNER_SLOTS: Dict[str, int] = {
    "bottom_nw": 0, "down_nw": 0, "nnn": 0,
    "top_nw": 1, "up_nw": 1, "npn": 1,
    "bottom_sw": 2, "down_sw": 2, "nnp": 2,
    "top_sw": 3, "up_sw": 3, "npp": 3,
    "bottom_ne": 4, "down_ne": 4, "pnn": 4,
    "top_ne": 5, "up_ne": 5, "ppn": 5,
    "bottom_se": 6, "down_se": 6, "pnp": 6,
    "top_se": 7, "up_se": 7, "ppp": 7,
}
CORNER_NAMES: Dict[int, str] = {
    0: "Bottom-NW", 1: "Top-NW", 2: "Bottom-SW", 3: "Top-SW",
    4: "Bottom-NE", 5: "Top-NE", 6: "Bottom-SE", 7: "Top-SE",
}

# PostMicroblock axis (0=Y, 1=Z, 2=X)
POST_AXES: Dict[str, int] = {"y": 0, "z": 1, "x": 2}
POST_NAMES: Dict[int, str] = {0: "Y", 1: "Z", 2: "X"}

# Mirror maps for X (flip W<->E) and Z (flip N<->S)
_FACE_MIRROR_X = {0: 0, 1: 1, 2: 2, 3: 3, 4: 5, 5: 4}
_FACE_MIRROR_Z = {0: 0, 1: 1, 2: 3, 3: 2, 4: 4, 5: 5}
_EDGE_MIRROR_X = {0: 2, 2: 0, 1: 3, 3: 1, 4: 5, 5: 4, 6: 7, 7: 6, 8: 8, 9: 9, 10: 10, 11: 11}
_EDGE_MIRROR_Z = {0: 1, 1: 0, 2: 3, 3: 2, 4: 4, 5: 5, 6: 6, 7: 7, 8: 10, 10: 8, 9: 11, 11: 9}
_CORNER_MIRROR_X = {0: 4, 4: 0, 1: 5, 5: 1, 2: 6, 6: 2, 3: 7, 7: 3}
_CORNER_MIRROR_Z = {0: 2, 2: 0, 1: 3, 3: 1, 4: 6, 6: 4, 5: 7, 7: 5}


def micro_material_key(spec: BlockSpec) -> str:
    """BlockMicroMaterial.materialKey(mc_name, meta): '<modid>:<block>' or '<modid>:<block>_<meta>'."""
    meta = spec.meta & 3 if spec.mc_name in ("minecraft:leaves", "minecraft:leaves2") else spec.meta
    return f"{spec.mc_name}_{meta}" if meta > 0 else spec.mc_name


def parse_micro_material_key(mat_key: str) -> BlockSpec:
    """Reverse BlockMicroMaterial.materialKey to a BlockSpec (auto-registering if needed)."""
    if ":" in mat_key:
        # Check for trailing _<meta>
        modid, rest = mat_key.split(":", 1)
        if "_" in rest:
            base, maybe_meta = rest.rsplit("_", 1)
            if maybe_meta.isdigit():
                return resolve_block(f"{modid}:{base}:{maybe_meta}")
        return resolve_block(mat_key)
    return resolve_block("stone_brick")


@dataclass(frozen=True)
class MicroPart:
    part_type: str  # "mcr_face", "mcr_hllw", "mcr_edge", "mcr_cnr", "mcr_post"
    slot: int  # relative slot or axis
    size: int  # thickness in eighths: 1 (2px), 2 (4px), 4 (8px), etc.
    material_alias: str

    def shape_byte(self) -> int:
        return ((self.size & 0x0F) << 4) | (self.slot & 0x0F)

    def slot_key(self) -> Tuple[str, int]:
        # Faces & hollows occupy the same 6 face slots
        grp = "face" if self.part_type in ("mcr_face", "mcr_hllw") else self.part_type
        return (grp, self.slot)

    def to_nbt(self) -> Dict[str, Any]:
        spec = resolve_block(self.material_alias)
        return {
            "id": self.part_type,
            "shape": NBTByte(self.shape_byte()),
            "material": micro_material_key(spec),
        }

    def size_label(self) -> str:
        px = self.size * 2
        if self.part_type == "mcr_face":
            name = {1: "Cover", 2: "Panel", 4: "Slab"}.get(self.size, f"Face({px}px)")
        elif self.part_type == "mcr_hllw":
            name = {1: "Hollow Cover", 2: "Hollow Panel", 4: "Hollow Slab"}.get(self.size, f"Hollow({px}px)")
        elif self.part_type == "mcr_edge":
            name = {1: "Cover Strip", 2: "Panel Strip", 4: "Pillar Strip"}.get(self.size, f"Strip({px}px)")
        elif self.part_type == "mcr_cnr":
            name = {1: "Cover Corner", 2: "Panel Corner", 4: "Slab Corner"}.get(self.size, f"Corner({px}px)")
        else:
            name = {1: "Post (2px)", 2: "Post (4px)", 4: "Pillar (8px)"}.get(self.size, f"Post({px}px)")
        return f"{name} ({px}px)"

    def slot_label(self) -> str:
        if self.part_type in ("mcr_face", "mcr_hllw"):
            return FACE_NAMES.get(self.slot, str(self.slot))
        if self.part_type == "mcr_edge":
            return EDGE_NAMES.get(self.slot, str(self.slot))
        if self.part_type == "mcr_cnr":
            return CORNER_NAMES.get(self.slot, str(self.slot))
        return f"Axis {POST_NAMES.get(self.slot, str(self.slot))}"

    def detail_string(self) -> str:
        spec = resolve_block(self.material_alias)
        return f"{self.size_label()} [{self.slot_label()}]: {spec.display_name()}"

    def bom_item_name(self) -> str:
        spec = resolve_block(self.material_alias)
        return f"Microblock {self.size_label()} ({spec.display_name()})"

    def mirror_x(self) -> "MicroPart":
        if self.part_type in ("mcr_face", "mcr_hllw"):
            return MicroPart(self.part_type, _FACE_MIRROR_X[self.slot], self.size, self.material_alias)
        if self.part_type == "mcr_edge":
            return MicroPart(self.part_type, _EDGE_MIRROR_X[self.slot], self.size, self.material_alias)
        if self.part_type == "mcr_cnr":
            return MicroPart(self.part_type, _CORNER_MIRROR_X[self.slot], self.size, self.material_alias)
        return self

    def mirror_z(self) -> "MicroPart":
        if self.part_type in ("mcr_face", "mcr_hllw"):
            return MicroPart(self.part_type, _FACE_MIRROR_Z[self.slot], self.size, self.material_alias)
        if self.part_type == "mcr_edge":
            return MicroPart(self.part_type, _EDGE_MIRROR_Z[self.slot], self.size, self.material_alias)
        if self.part_type == "mcr_cnr":
            return MicroPart(self.part_type, _CORNER_MIRROR_Z[self.slot], self.size, self.material_alias)
        return self

    def to_primitives(self) -> List[SubVoxelPrimitive]:
        d = max(0.0625, min(1.0, self.size / 8.0))
        mat = self.material_alias
        if self.part_type == "mcr_face":
            boxes = {
                0: (0.0, 0.0, 0.0, 1.0, d, 1.0),
                1: (0.0, 1.0 - d, 0.0, 1.0, 1.0, 1.0),
                2: (0.0, 0.0, 0.0, 1.0, 1.0, d),
                3: (0.0, 0.0, 1.0 - d, 1.0, 1.0, 1.0),
                4: (0.0, 0.0, 0.0, d, 1.0, 1.0),
                5: (1.0 - d, 0.0, 0.0, 1.0, 1.0, 1.0),
            }
            return [SubVoxelPrimitive("box", boxes[self.slot], mat)]

        if self.part_type == "mcr_hllw":
            # 4 frame bars leaving a 0.25..0.75 center cutout for cables/pipes
            lo, hi = 0.25, 0.75
            if self.slot in (0, 1):
                y0, y1 = (0.0, d) if self.slot == 0 else (1.0 - d, 1.0)
                return [
                    SubVoxelPrimitive("box", (0.0, y0, 0.0, 1.0, y1, lo), mat),
                    SubVoxelPrimitive("box", (0.0, y0, hi, 1.0, y1, 1.0), mat),
                    SubVoxelPrimitive("box", (0.0, y0, lo, lo, y1, hi), mat),
                    SubVoxelPrimitive("box", (hi, y0, lo, 1.0, y1, hi), mat),
                ]
            if self.slot in (2, 3):
                z0, z1 = (0.0, d) if self.slot == 2 else (1.0 - d, 1.0)
                return [
                    SubVoxelPrimitive("box", (0.0, 0.0, z0, 1.0, lo, z1), mat),
                    SubVoxelPrimitive("box", (0.0, hi, z0, 1.0, 1.0, z1), mat),
                    SubVoxelPrimitive("box", (0.0, lo, z0, lo, hi, z1), mat),
                    SubVoxelPrimitive("box", (hi, lo, z0, 1.0, hi, z1), mat),
                ]
            x0, x1 = (0.0, d) if self.slot == 4 else (1.0 - d, 1.0)
            return [
                SubVoxelPrimitive("box", (x0, 0.0, 0.0, x1, lo, 1.0), mat),
                SubVoxelPrimitive("box", (x0, hi, 0.0, x1, 1.0, 1.0), mat),
                SubVoxelPrimitive("box", (x0, lo, 0.0, x1, hi, lo), mat),
                SubVoxelPrimitive("box", (x0, lo, hi, x1, hi, 1.0), mat),
            ]

        if self.part_type == "mcr_edge":
            edges = {
                0: (0.0, 0.0, 0.0, d, 1.0, d),
                1: (0.0, 0.0, 1.0 - d, d, 1.0, 1.0),
                2: (1.0 - d, 0.0, 0.0, 1.0, 1.0, d),
                3: (1.0 - d, 0.0, 1.0 - d, 1.0, 1.0, 1.0),
                4: (0.0, 0.0, 0.0, d, d, 1.0),
                5: (1.0 - d, 0.0, 0.0, 1.0, d, 1.0),
                6: (0.0, 1.0 - d, 0.0, d, 1.0, 1.0),
                7: (1.0 - d, 1.0 - d, 0.0, 1.0, 1.0, 1.0),
                8: (0.0, 0.0, 0.0, 1.0, d, d),
                9: (0.0, 1.0 - d, 0.0, 1.0, 1.0, d),
                10: (0.0, 0.0, 1.0 - d, 1.0, d, 1.0),
                11: (0.0, 1.0 - d, 1.0 - d, 1.0, 1.0, 1.0),
            }
            return [SubVoxelPrimitive("box", edges[self.slot], mat)]

        if self.part_type == "mcr_cnr":
            px = 1.0 - d if (self.slot & 4) else 0.0
            pz = 1.0 - d if (self.slot & 2) else 0.0
            py = 1.0 - d if (self.slot & 1) else 0.0
            return [SubVoxelPrimitive("box", (px, py, pz, px + d, py + d, pz + d), mat)]

        # mcr_post: centered along axis (0=Y, 1=Z, 2=X)
        lo, hi = 0.5 - d * 0.5, 0.5 + d * 0.5
        if self.slot == 0:
            return [SubVoxelPrimitive("box", (lo, 0.0, lo, hi, 1.0, hi), mat)]
        if self.slot == 1:
            return [SubVoxelPrimitive("box", (lo, lo, 0.0, hi, hi, 1.0), mat)]
        return [SubVoxelPrimitive("box", (0.0, lo, lo, 1.0, hi, hi), mat)]


def make_multipart_placement(parts: Sequence[MicroPart]) -> TileEntityPlacement:
    """Build a ForgeMultipart TileEntityPlacement from 1 or more non-colliding MicroParts."""
    seen: Dict[Tuple[str, int], MicroPart] = {}
    ordered: List[MicroPart] = []
    for p in parts:
        key = p.slot_key()
        if key in seen:
            # Replace same-slot part cleanly
            ordered = [x for x in ordered if x.slot_key() != key]
        seen[key] = p
        ordered.append(p)

    prims: List[SubVoxelPrimitive] = []
    boms: List[BomEntry] = []
    details: List[str] = []
    max_light = 0
    for p in ordered:
        prims.extend(p.to_primitives())
        boms.append(BomEntry(item=p.bom_item_name(), count=1, stage="2a", category="microblock"))
        details.append(p.detail_string())
        spec = resolve_block(p.material_alias)
        if spec.light > max_light:
            max_light = spec.light

    return TileEntityPlacement(
        mc_name="ForgeMultipart:block",
        meta=0,
        te_id="savedMultipart",
        stage="2a",
        category="microblock",
        nbt={"parts": NBTList([p.to_nbt() for p in ordered], TAG_COMPOUND)},
        primitives=prims,
        bom_entries=boms,
        label=f"Forge Microblock ({len(ordered)} part{'s' if len(ordered) != 1 else ''})",
        details=details,
        light=max_light,
        occludes=False,
        kind_data={"type": "multipart", "parts": list(ordered)},
    )


def decode_multipart_nbt(te_nbt: Dict[str, Any]) -> Optional[TileEntityPlacement]:
    """Decode a 'savedMultipart' TileEntity compound into a TileEntityPlacement."""
    raw_parts = te_nbt.get("parts") or []
    parts: List[MicroPart] = []
    for pt in raw_parts:
        pid = str(pt.get("id", ""))
        if pid not in ("mcr_face", "mcr_hllw", "mcr_edge", "mcr_cnr", "mcr_post"):
            continue
        shape = int(pt.get("shape", 0)) & 0xFF
        size = max(1, (shape >> 4) & 0x0F)
        slot = shape & 0x0F
        mat_key = str(pt.get("material", "minecraft:stonebrick"))
        spec = parse_micro_material_key(mat_key)
        parts.append(MicroPart(pid, slot, size, spec.alias))
    if not parts:
        return None
    return make_multipart_placement(parts)


# ---------------------------------------------------------------------------
# 2. ArchitectureCraft (ArchitectureCraft:shape, TE 'gcewing.shape')
# ---------------------------------------------------------------------------
# Verified against GTNewHorizons/ArchitectureCraft Shape.java
ARCH_SHAPES: Dict[str, Tuple[int, str, str]] = {
    # alias: (Shape.id, Display Name, preview_kind)
    "roof_tile": (0, "Roof Tile", "wedge"),
    "roof_outer_corner": (1, "Roof Outer Corner", "wedge"),
    "roof_inner_corner": (2, "Roof Inner Corner", "wedge"),
    "roof_ridge": (3, "Gabled Roof Ridge", "box_low"),
    "roof_valley": (5, "Gabled Roof Valley", "box_low"),
    "roof_overhang": (7, "Roof Overhang", "wedge"),
    "cylinder": (10, "Cylinder", "cyl_full"),
    "cylinder_half": (11, "Half Cylinder", "cyl_half"),
    "cylinder_quarter": (12, "Quarter Cylinder", "cyl_quarter"),
    "round_outer_corner": (13, "Round Outer Corner", "box_full"),
    "round_inner_corner": (14, "Round Inner Corner", "box_full"),
    "pillar": (15, "Round Pillar", "cyl_pillar"),
    "post": (16, "Round Post", "cyl_post"),
    "pole": (17, "Round Pole", "cyl_pole"),
    "pillar_base": (20, "Round Pillar Base", "cyl_pillar"),
    "doric_capital": (21, "Doric Capital", "cyl_pillar"),
    "ionic_capital": (22, "Ionic Capital", "cyl_pillar"),
    "corinthian_capital": (23, "Corinthian Capital", "cyl_pillar"),
    "architrave": (27, "Architrave", "box_full"),
    "window_frame": (30, "Window Frame", "frame"),
    "window_corner": (31, "Window Corner", "frame"),
    "window_mullion": (32, "Window Mullion", "frame"),
    "sphere": (33, "Sphere", "cyl_full"),
    "hemisphere": (34, "Hemisphere", "cyl_half"),
    "cornice_lh": (50, "Cornice LH", "wedge_top"),
    "cornice_rh": (51, "Cornice RH", "wedge_top"),
    "arch_d1": (61, "Arch Diameter 1", "arch"),
    "arch_d2": (62, "Arch Diameter 2", "arch"),
    "arch_d3a": (63, "Arch Diameter 3A", "arch"),
    "arch_d3b": (64, "Arch Diameter 3B", "arch"),
    "arch_d3c": (65, "Arch Diameter 3C", "arch"),
    "arch_d4a": (66, "Arch Diameter 4A", "arch"),
    "arch_d4b": (67, "Arch Diameter 4B", "arch"),
    "arch_d4c": (68, "Arch Diameter 4C", "arch"),
    "banister_plain": (71, "Plain Banister", "banister"),
    "balustrade_fancy": (73, "Fancy Balustrade", "banister"),
}
ARCH_ID_TO_ALIAS: Dict[int, str] = {v[0]: k for k, v in ARCH_SHAPES.items()}
_TURN_TO_FACING = {0: "s", 1: "w", 2: "n", 3: "e"}
_FACING_TO_TURN = {"s": 0, "w": 1, "n": 2, "e": 3}


def _arch_preview_primitives(preview_kind: str, material_alias: str, side: int, turn: int, secondary_alias: Optional[str]) -> List[SubVoxelPrimitive]:
    facing = _TURN_TO_FACING.get(turn & 3, "s")
    upside_down = (side == 1)
    if preview_kind == "wedge":
        return [SubVoxelPrimitive("wedge", (0.0, 0.0, 0.0, 1.0, 1.0, 1.0), material_alias, facing=facing, upside_down=upside_down)]
    if preview_kind == "wedge_top":
        return [SubVoxelPrimitive("wedge", (0.0, 0.0, 0.0, 1.0, 1.0, 1.0), material_alias, facing=facing, upside_down=True)]
    if preview_kind == "box_low":
        return [SubVoxelPrimitive("box", (0.0, 0.0, 0.0, 1.0, 0.5, 1.0), material_alias)]
    if preview_kind in ("cyl_full", "cyl_pillar", "cyl_post", "cyl_pole"):
        r = {"cyl_full": 0.5, "cyl_pillar": 0.375, "cyl_post": 0.25, "cyl_pole": 0.125}[preview_kind]
        axis = "y" if side in (0, 1) else ("z" if side in (2, 3) else "x")
        if axis == "y":
            b = (0.5 - r, 0.0, 0.5 - r, 0.5 + r, 1.0, 0.5 + r)
        elif axis == "z":
            b = (0.5 - r, 0.5 - r, 0.0, 0.5 + r, 0.5 + r, 1.0)
        else:
            b = (0.0, 0.5 - r, 0.5 - r, 1.0, 0.5 + r, 0.5 + r)
        return [SubVoxelPrimitive("cylinder", b, material_alias, facing=axis)]
    if preview_kind == "cyl_half":
        return [SubVoxelPrimitive("cylinder", (0.0, 0.0, 0.0, 1.0, 0.5, 1.0), material_alias, facing="y")]
    if preview_kind == "cyl_quarter":
        return [SubVoxelPrimitive("cylinder", (0.0, 0.0, 0.0, 0.5, 1.0, 0.5), material_alias, facing="y")]
    if preview_kind == "arch":
        # Visual arch soffit approximation: upper lintel + sloped spandrel wedge
        return [
            SubVoxelPrimitive("box", (0.0, 0.72, 0.0, 1.0, 1.0, 1.0), material_alias),
            SubVoxelPrimitive("wedge", (0.0, 0.0, 0.0, 1.0, 0.72, 1.0), material_alias, facing=facing, upside_down=True),
        ]
    if preview_kind == "frame":
        prims = [
            SubVoxelPrimitive("box", (0.0, 0.0, 0.375, 1.0, 0.125, 0.625), material_alias),
            SubVoxelPrimitive("box", (0.0, 0.875, 0.375, 1.0, 1.0, 0.625), material_alias),
            SubVoxelPrimitive("box", (0.0, 0.125, 0.375, 0.125, 0.875, 0.625), material_alias),
            SubVoxelPrimitive("box", (0.875, 0.125, 0.375, 1.0, 0.875, 0.625), material_alias),
        ]
        if secondary_alias:
            prims.append(SubVoxelPrimitive("box", (0.125, 0.125, 0.45, 0.875, 0.875, 0.55), secondary_alias))
        return prims
    if preview_kind == "banister":
        return [
            SubVoxelPrimitive("box", (0.0, 0.82, 0.375, 1.0, 1.0, 0.625), material_alias),
            SubVoxelPrimitive("box", (0.2, 0.0, 0.4, 0.35, 0.82, 0.6), material_alias),
            SubVoxelPrimitive("box", (0.65, 0.0, 0.4, 0.8, 0.82, 0.6), material_alias),
        ]
    return [SubVoxelPrimitive("box", (0.0, 0.0, 0.0, 1.0, 1.0, 1.0), material_alias)]


def make_arch_shape_placement(
    shape_name: str,
    base_alias: str,
    *,
    side: int = 0,
    turn: int = 0,
    secondary_alias: Optional[str] = None,
) -> TileEntityPlacement:
    if shape_name not in ARCH_SHAPES:
        raise KeyError(f"Unknown ArchitectureCraft shape '{shape_name}'. Valid: {sorted(ARCH_SHAPES)}")
    shape_id, display, pkind = ARCH_SHAPES[shape_name]
    base_spec = resolve_block(base_alias)
    nbt: Dict[str, Any] = {
        "Shape": NBTInt(shape_id),
        "BaseName": base_spec.mc_name,
        "BaseData": NBTInt(base_spec.meta),
    }
    if side:
        nbt["side"] = NBTByte(side)
    if turn:
        nbt["turn"] = NBTByte(turn & 3)
    boms = [BomEntry(item=f"ArchitectureCraft {display} ({base_spec.display_name()})", count=1, stage="2a", category="architecturecraft")]
    details = [f"Shape: {display} (id={shape_id})", f"Material: {base_spec.display_name()}", f"Side={side}, Turn={turn & 3}"]
    if secondary_alias:
        sec_spec = resolve_block(secondary_alias)
        nbt["Name2"] = sec_spec.mc_name
        nbt["Data2"] = NBTInt(sec_spec.meta)
        boms.append(BomEntry(item=f"ArchitectureCraft Cladding ({sec_spec.display_name()})", count=1, stage="2a", category="architecturecraft"))
        details.append(f"Secondary: {sec_spec.display_name()}")

    mc_name = "ArchitectureCraft:shapeSE" if base_spec.light > 0 else "ArchitectureCraft:shape"
    prims = _arch_preview_primitives(pkind, base_spec.alias, side, turn & 3, secondary_alias)
    return TileEntityPlacement(
        mc_name=mc_name,
        meta=0,
        te_id="gcewing.shape",
        stage="2a",
        category="architecturecraft",
        nbt=nbt,
        primitives=prims,
        bom_entries=boms,
        label=f"ArchCraft {display} ({base_spec.display_name()})",
        details=details,
        light=base_spec.light,
        occludes=False,
        kind_data={"type": "arch_shape", "shape": shape_name, "base": base_spec.alias, "side": side, "turn": turn & 3, "secondary": secondary_alias},
    )


def decode_arch_shape_nbt(te_nbt: Dict[str, Any]) -> Optional[TileEntityPlacement]:
    shape_id = int(te_nbt.get("Shape", -1))
    shape_name = ARCH_ID_TO_ALIAS.get(shape_id, "roof_tile")
    base_name = str(te_nbt.get("BaseName", "minecraft:stonebrick"))
    base_data = int(te_nbt.get("BaseData", 0))
    base_spec = resolve_block(f"{base_name}:{base_data}" if base_data else base_name)
    sec_alias = None
    if te_nbt.get("Name2"):
        sec_name = str(te_nbt["Name2"])
        sec_data = int(te_nbt.get("Data2", 0))
        sec_alias = resolve_block(f"{sec_name}:{sec_data}" if sec_data else sec_name).alias
    return make_arch_shape_placement(
        shape_name,
        base_spec.alias,
        side=int(te_nbt.get("side", 0)),
        turn=int(te_nbt.get("turn", 0)),
        secondary_alias=sec_alias,
    )


# ---------------------------------------------------------------------------
# 3. Carpenter's Blocks (CarpentersBlocks:*, TE 'TileEntityCarpentersBlock')
# ---------------------------------------------------------------------------
# Verified against GTNewHorizons/CarpentersBlocks Slope.java
CARPENTER_SLOPES: Dict[str, Tuple[int, str, bool]] = {
    # alias: (cbMetadata, preview_facing, upside_down)
    "wedge_se": (0, "e", False),
    "wedge_nw": (1, "w", False),
    "wedge_ne": (2, "e", False),
    "wedge_sw": (3, "w", False),
    "wedge_n_top": (4, "n", True),
    "wedge_s_top": (5, "s", True),
    "wedge_w_top": (6, "w", True),
    "wedge_e_top": (7, "e", True),
    "wedge_n": (8, "n", False),
    "wedge_s": (9, "s", False),
    "wedge_w": (10, "w", False),
    "wedge_e": (11, "e", False),
}
CARPENTER_SLOPE_ID_TO_NAME: Dict[int, str] = {v[0]: k for k, v in CARPENTER_SLOPES.items()}


def make_carpenter_slope_placement(
    slope_name: str,
    cover_alias: str,
    *,
    glowstone: bool = False,
) -> TileEntityPlacement:
    if slope_name not in CARPENTER_SLOPES:
        raise KeyError(f"Unknown Carpenter's slope '{slope_name}'. Valid: {sorted(CARPENTER_SLOPES)}")
    cb_meta, facing, upside_down = CARPENTER_SLOPES[slope_name]
    cover_spec = resolve_block(cover_alias)
    attrs: List[Dict[str, Any]] = [
        {
            "cbAttribute": NBTByte(6),  # ATTR_COVER[6] = base cover
            "cbUniqueId": cover_spec.mc_name,
            "id": NBTShort(cover_spec.block_id),
            "Damage": NBTShort(cover_spec.meta),
            "Count": NBTByte(1),
        }
    ]
    boms = [
        BomEntry(item="Carpenter's Slope", count=1, stage="2a", category="carpenters"),
        BomEntry(item=f"{cover_spec.display_name()} (Carpenter Cover)", count=1, stage="2a", category="carpenters"),
    ]
    details = [f"Slope: {slope_name} (cbMetadata={cb_meta})", f"Cover: {cover_spec.display_name()}"]
    light = cover_spec.light
    if glowstone:
        attrs.append({
            "cbAttribute": NBTByte(21),  # ATTR_ILLUMINATOR
            "cbUniqueId": "minecraft:glowstone_dust",
            "id": NBTShort(348),
            "Damage": NBTShort(0),
            "Count": NBTByte(1),
        })
        boms.append(BomEntry(item="Glowstone Dust (Carpenter Illuminator)", count=1, stage="2a", category="carpenters"))
        details.append("Illuminated (Glowstone Dust)")
        light = 15

    nbt: Dict[str, Any] = {
        "cbMetadata": NBTInt(cb_meta),
        "cbAttrList": NBTList(attrs, TAG_COMPOUND),
        "cbDesign": "",
        "cbOwner": "",
    }
    for i in range(7):
        nbt[f"cbChiselDesign_{i}"] = ""

    return TileEntityPlacement(
        mc_name="CarpentersBlocks:blockCarpentersSlope",
        meta=0,
        te_id="TileEntityCarpentersBlock",
        stage="2a",
        category="carpenters",
        nbt=nbt,
        primitives=[SubVoxelPrimitive("wedge", (0.0, 0.0, 0.0, 1.0, 1.0, 1.0), cover_spec.alias, facing=facing, upside_down=upside_down)],
        bom_entries=boms,
        label=f"Carpenter's Slope ({cover_spec.display_name()})",
        details=details,
        light=light,
        occludes=False,
        kind_data={"type": "carpenter_slope", "slope": slope_name, "cover": cover_spec.alias, "glowstone": glowstone},
    )


def decode_carpenter_nbt(te_nbt: Dict[str, Any], mc_name: str = "CarpentersBlocks:blockCarpentersSlope") -> Optional[TileEntityPlacement]:
    cb_meta = int(te_nbt.get("cbMetadata", 8))
    cover_alias = "stone_brick"
    glow = False
    for attr in te_nbt.get("cbAttrList") or []:
        aid = int(attr.get("cbAttribute", -1))
        if aid == 6 and attr.get("cbUniqueId"):
            dmg = int(attr.get("Damage", 0))
            uid = str(attr["cbUniqueId"])
            cover_alias = resolve_block(f"{uid}:{dmg}" if dmg else uid).alias
        elif aid == 21:
            glow = True
    if "Slope" in mc_name:
        sname = CARPENTER_SLOPE_ID_TO_NAME.get(cb_meta, "wedge_n")
        return make_carpenter_slope_placement(sname, cover_alias, glowstone=glow)
    # Generic carpenter block fallback
    spec = resolve_block(cover_alias)
    return TileEntityPlacement(
        mc_name=mc_name,
        meta=0,
        te_id="TileEntityCarpentersBlock",
        stage="2a",
        category="carpenters",
        nbt=dict(te_nbt),
        primitives=[SubVoxelPrimitive("box", (0.0, 0.0, 0.0, 1.0, 1.0, 1.0), spec.alias)],
        bom_entries=[BomEntry(item=f"Carpenter's Block ({spec.display_name()})", count=1, stage="2a", category="carpenters")],
        label=f"Carpenter's Block ({spec.display_name()})",
        details=[f"Block: {mc_name}", f"Cover: {spec.display_name()}"],
        light=15 if glow else spec.light,
        occludes=True,
    )


# ---------------------------------------------------------------------------
# 4. Stage 2B Presets: EnderIO Painted Blocks, GT Mockups, Thaumcraft, Generic TE
# ---------------------------------------------------------------------------
ENDERIO_PAINTED_BLOCKS: Dict[str, Tuple[str, int, str]] = {
    # kind: (mc_name, light, shape_prim)
    "glowstone": ("EnderIO:blockPaintedGlowstone", 15, "box"),
    "fence": ("EnderIO:blockPaintedFence", 0, "post"),
    "stair": ("EnderIO:blockPaintedStair", 0, "wedge"),
    "slab": ("EnderIO:blockPaintedSlab", 0, "slab"),
    "wall": ("EnderIO:blockPaintedWall", 0, "post"),
}


def make_enderio_painted_placement(
    kind: str,
    source_alias: str,
    *,
    meta: int = 0,
    facing: str = "n",
    upside_down: bool = False,
) -> TileEntityPlacement:
    if kind not in ENDERIO_PAINTED_BLOCKS:
        raise KeyError(f"Unknown EnderIO painted kind '{kind}'. Valid: {sorted(ENDERIO_PAINTED_BLOCKS)}")
    mc_name, light, shape = ENDERIO_PAINTED_BLOCKS[kind]
    src = resolve_block(source_alias)
    if shape == "box":
        prims = [SubVoxelPrimitive("box", (0.0, 0.0, 0.0, 1.0, 1.0, 1.0), src.alias)]
    elif shape == "slab":
        prims = [SubVoxelPrimitive("box", (0.0, 0.5, 0.0, 1.0, 1.0, 1.0) if upside_down else (0.0, 0.0, 0.0, 1.0, 0.5, 1.0), src.alias)]
    elif shape == "wedge":
        prims = [SubVoxelPrimitive("wedge", (0.0, 0.0, 0.0, 1.0, 1.0, 1.0), src.alias, facing=facing, upside_down=upside_down)]
    else:
        prims = [SubVoxelPrimitive("box", (0.3125, 0.0, 0.3125, 0.6875, 1.0, 0.6875), src.alias)]

    return TileEntityPlacement(
        mc_name=mc_name,
        meta=meta,
        te_id="tileEntityPaintedBlock",
        stage="2b",
        category="enderio_painted",
        nbt={"sourceBlock": src.mc_name, "sourceBlockMeta": NBTInt(src.meta)},
        primitives=prims,
        bom_entries=[BomEntry(item=f"EnderIO Painted {kind.title()} ({src.display_name()})", count=1, stage="2b", category="enderio_painted")],
        label=f"Painted {kind.title()} ({src.display_name()})",
        details=[f"Block: {mc_name}", f"Painted as: {src.display_name()} ({src.mc_name}:{src.meta})"],
        light=max(light, src.light),
        occludes=(shape == "box"),
        kind_data={"type": "enderio_painted", "kind": kind, "source": src.alias, "meta": meta, "facing": facing, "upside_down": upside_down},
    )


def make_generic_te_placement(
    mc_name: str,
    te_id: str,
    nbt: Dict[str, Any],
    *,
    meta: int = 0,
    preview_alias: str = "iron_block",
    preview_bounds: Tuple[float, float, float, float, float, float] = (0.0, 0.0, 0.0, 1.0, 1.0, 1.0),
    label: str = "",
    details: Optional[List[str]] = None,
    stage: str = "2b",
    category: str = "tile_entity",
    light: int = 0,
    occludes: bool = False,
) -> TileEntityPlacement:
    spec = resolve_block(preview_alias)
    disp = label or f"{mc_name} ({te_id})"
    return TileEntityPlacement(
        mc_name=mc_name,
        meta=meta,
        te_id=te_id,
        stage=stage,
        category=category,
        nbt=dict(nbt),
        primitives=[SubVoxelPrimitive("box", preview_bounds, spec.alias)],
        bom_entries=[BomEntry(item=disp, count=1, stage=stage, category=category)],
        label=disp,
        details=details or [f"Block: {mc_name}:{meta}", f"TE: {te_id}"],
        light=light,
        occludes=occludes,
        kind_data={"type": "generic"},
    )


# ---------------------------------------------------------------------------
# 5. Stage 2B Functional Mod Blocks (Thaumcraft 4, Thaumic Energistics, AE2, OpenBlocks)
#    All IDs/metas verified against GTNH 2.9.2 scripts. Leave te_id="" so Forge
#    auto-initializes clean default TileEntities on chunk load in preview worlds.
# ---------------------------------------------------------------------------
_CRYSTAL_NAMES = {
    0: ("Air Crystal Cluster", "yellow_stained_glass"),
    1: ("Fire Crystal Cluster", "orange_stained_glass"),
    2: ("Water Crystal Cluster", "cyan_stained_glass"),
    3: ("Earth Crystal Cluster", "lime_stained_glass"),
    4: ("Order Crystal Cluster", "light_blue_stained_glass"),
    5: ("Entropy Crystal Cluster", "purple_stained_glass"),
    6: ("Mixed Crystal Cluster", "magenta_stained_glass"),
}


def make_functional_block_placement(
    kind: str,
    *,
    meta: int = 0,
    color_alias: str = "cyan_stained_glass",
) -> TileEntityPlacement:
    """Build a Stage 2B TileEntityPlacement for a real GTNH 2.9.2 functional block."""
    k = kind.strip().lower()

    if k == "tc_warded_jar":
        return TileEntityPlacement(
            mc_name="Thaumcraft:blockJar",
            meta=meta,
            te_id="",
            stage="2b",
            category="thaumcraft",
            nbt={},
            primitives=[
                SubVoxelPrimitive("cyl", (0.20, 0.00, 0.20, 0.80, 0.74, 0.80), "glass"),
                SubVoxelPrimitive("cyl", (0.26, 0.06, 0.26, 0.74, 0.56, 0.74), color_alias),
                SubVoxelPrimitive("cyl", (0.30, 0.74, 0.30, 0.70, 0.88, 0.70), "tc_greatwood_planks"),
            ],
            bom_entries=[BomEntry(item="Warded Jar", count=1, stage="2b", category="thaumcraft")],
            label="Warded Jar",
            details=["Block: Thaumcraft:blockJar:0", "Real Thaumcraft 4 Essentia storage"],
            light=0,
            occludes=False,
            kind_data={"type": "functional", "kind": k},
        )

    if k == "tc_arcane_pedestal":
        return TileEntityPlacement(
            mc_name="Thaumcraft:blockStoneDevice",
            meta=1,
            te_id="",
            stage="2b",
            category="thaumcraft",
            nbt={},
            primitives=[
                SubVoxelPrimitive("box", (0.06, 0.00, 0.06, 0.94, 0.22, 0.94), "tc_arcane_stone"),
                SubVoxelPrimitive("box", (0.22, 0.22, 0.22, 0.78, 0.78, 0.78), "tc_arcane_brick"),
                SubVoxelPrimitive("box", (0.12, 0.78, 0.12, 0.88, 1.00, 0.88), "tc_arcane_stone"),
            ],
            bom_entries=[BomEntry(item="Arcane Pedestal", count=1, stage="2b", category="thaumcraft")],
            label="Arcane Pedestal",
            details=["Block: Thaumcraft:blockStoneDevice:1", "Infusion Altar item pedestal"],
            light=0,
            occludes=False,
            kind_data={"type": "functional", "kind": k},
        )

    if k == "tc_runic_matrix":
        return TileEntityPlacement(
            mc_name="Thaumcraft:blockStoneDevice",
            meta=2,
            te_id="",
            stage="2b",
            category="thaumcraft",
            nbt={},
            primitives=[
                SubVoxelPrimitive("box", (0.12, 0.12, 0.12, 0.88, 0.88, 0.88), "tc_arcane_stone"),
                SubVoxelPrimitive("box", (0.25, 0.25, 0.25, 0.75, 0.75, 0.75), "color_glowstone_purple"),
            ],
            bom_entries=[BomEntry(item="Runic Matrix", count=1, stage="2b", category="thaumcraft")],
            label="Runic Matrix",
            details=["Block: Thaumcraft:blockStoneDevice:2", "Infusion Altar core (activate with wand)"],
            light=8,
            occludes=False,
            kind_data={"type": "functional", "kind": k},
        )

    if k == "tc_crucible":
        return TileEntityPlacement(
            mc_name="Thaumcraft:blockMetalDevice",
            meta=0,
            te_id="",
            stage="2b",
            category="thaumcraft",
            nbt={},
            primitives=[
                SubVoxelPrimitive("box", (0.06, 0.00, 0.06, 0.94, 0.88, 0.94), "polished_blackstone"),
                SubVoxelPrimitive("box", (0.14, 0.78, 0.14, 0.86, 0.90, 0.86), "color_glowstone_cyan"),
            ],
            bom_entries=[BomEntry(item="Crucible", count=1, stage="2b", category="thaumcraft")],
            label="Crucible",
            details=["Block: Thaumcraft:blockMetalDevice:0", "Thaumcraft Crucible / Thaumatorium base"],
            light=4,
            occludes=False,
            kind_data={"type": "functional", "kind": k},
        )

    if k == "tc_alchemical_furnace":
        return TileEntityPlacement(
            mc_name="Thaumcraft:blockStoneDevice",
            meta=0,
            te_id="",
            stage="2b",
            category="thaumcraft",
            nbt={},
            primitives=[
                SubVoxelPrimitive("box", (0.0, 0.0, 0.0, 1.0, 1.0, 1.0), "tc_arcane_stone"),
                SubVoxelPrimitive("box", (0.20, 0.15, -0.01, 0.80, 0.70, 1.01), "color_glowstone_magenta"),
            ],
            bom_entries=[BomEntry(item="Alchemical Furnace", count=1, stage="2b", category="thaumcraft")],
            label="Alchemical Furnace",
            details=["Block: Thaumcraft:blockStoneDevice:0", "Core of Advanced Alchemical Furnace"],
            light=8,
            occludes=True,
            kind_data={"type": "functional", "kind": k},
        )

    if k == "tc_alchemical_construct":
        return TileEntityPlacement(
            mc_name="Thaumcraft:blockMetalDevice",
            meta=9,
            te_id="",
            stage="2b",
            category="thaumcraft",
            nbt={},
            primitives=[
                SubVoxelPrimitive("box", (0.02, 0.02, 0.02, 0.98, 0.98, 0.98), "chisel_nether_brass"),
                SubVoxelPrimitive("box", (0.14, 0.14, 0.00, 0.86, 0.86, 1.00), "tc_arcane_brick"),
            ],
            bom_entries=[BomEntry(item="Alchemical Construct", count=1, stage="2b", category="thaumcraft")],
            label="Alchemical Construct",
            details=["Block: Thaumcraft:blockMetalDevice:9", "Forms Thaumatorium / Advanced Alchemical Furnace"],
            light=0,
            occludes=True,
            kind_data={"type": "functional", "kind": k},
        )

    if k == "tc_alembic":
        return TileEntityPlacement(
            mc_name="Thaumcraft:blockMetalDevice",
            meta=1,
            te_id="",
            stage="2b",
            category="thaumcraft",
            nbt={},
            primitives=[
                SubVoxelPrimitive("cyl", (0.16, 0.00, 0.16, 0.84, 0.82, 0.84), "chisel_nether_brass"),
                SubVoxelPrimitive("cyl", (0.34, 0.82, 0.34, 0.66, 1.00, 0.66), "tc_arcane_stone"),
            ],
            bom_entries=[BomEntry(item="Arcane Alembic", count=1, stage="2b", category="thaumcraft")],
            label="Arcane Alembic",
            details=["Block: Thaumcraft:blockMetalDevice:1", "Essentia distillation alembic"],
            light=0,
            occludes=False,
            kind_data={"type": "functional", "kind": k},
        )

    if k in ("tc_node_stabilizer", "tc_adv_node_stabilizer"):
        m = 10 if k == "tc_adv_node_stabilizer" else 9
        lbl = "Advanced Node Stabilizer" if m == 10 else "Node Stabilizer"
        return TileEntityPlacement(
            mc_name="Thaumcraft:blockStoneDevice",
            meta=m,
            te_id="",
            stage="2b",
            category="thaumcraft",
            nbt={},
            primitives=[
                SubVoxelPrimitive("box", (0.06, 0.00, 0.06, 0.94, 0.32, 0.94), "tc_arcane_stone"),
                SubVoxelPrimitive("cyl", (0.18, 0.32, 0.18, 0.82, 0.72, 0.82), "chisel_nether_brass"),
            ],
            bom_entries=[BomEntry(item=lbl, count=1, stage="2b", category="thaumcraft")],
            label=lbl,
            details=[f"Block: Thaumcraft:blockStoneDevice:{m}", "Energized Node containment base"],
            light=0,
            occludes=False,
            kind_data={"type": "functional", "kind": k},
        )

    if k == "tc_node_transducer":
        return TileEntityPlacement(
            mc_name="Thaumcraft:blockStoneDevice",
            meta=11,
            te_id="",
            stage="2b",
            category="thaumcraft",
            nbt={},
            primitives=[
                SubVoxelPrimitive("box", (0.10, 0.55, 0.10, 0.90, 1.00, 0.90), "tc_arcane_stone"),
                SubVoxelPrimitive("cyl", (0.24, 0.25, 0.24, 0.76, 0.55, 0.76), "color_glowstone_magenta"),
            ],
            bom_entries=[BomEntry(item="Node Transducer", count=1, stage="2b", category="thaumcraft")],
            label="Node Transducer",
            details=["Block: Thaumcraft:blockStoneDevice:11", "Energizes Aura Node below"],
            light=6,
            occludes=False,
            kind_data={"type": "functional", "kind": k},
        )

    if k == "tc_arcane_worktable":
        return TileEntityPlacement(
            mc_name="Thaumcraft:blockTable",
            meta=15,
            te_id="",
            stage="2b",
            category="thaumcraft",
            nbt={},
            primitives=[
                SubVoxelPrimitive("box", (0.06, 0.00, 0.06, 0.94, 0.82, 0.94), "tc_greatwood_planks"),
                SubVoxelPrimitive("box", (0.02, 0.82, 0.02, 0.98, 0.98, 0.98), "purple_stained_glass"),
            ],
            bom_entries=[BomEntry(item="Arcane Worktable", count=1, stage="2b", category="thaumcraft")],
            label="Arcane Worktable",
            details=["Block: Thaumcraft:blockTable:15", "Thaumcraft Arcane Crafting"],
            light=0,
            occludes=False,
            kind_data={"type": "functional", "kind": k},
        )

    if k == "tc_research_table":
        return TileEntityPlacement(
            mc_name="Thaumcraft:blockTable",
            meta=0,
            te_id="",
            stage="2b",
            category="thaumcraft",
            nbt={},
            primitives=[
                SubVoxelPrimitive("box", (0.08, 0.00, 0.08, 0.92, 0.84, 0.92), "tc_greatwood_planks"),
                SubVoxelPrimitive("box", (0.02, 0.84, 0.02, 0.98, 0.96, 0.98), "oak_planks"),
            ],
            bom_entries=[BomEntry(item="Thaumcraft Table (Research Table)", count=1, stage="2b", category="thaumcraft")],
            label="Thaumcraft Table",
            details=["Block: Thaumcraft:blockTable:0", "Place 2 adjacent + Scribing Tools for Research Table"],
            light=0,
            occludes=False,
            kind_data={"type": "functional", "kind": k},
        )

    if k == "tc_crystal_cluster":
        cm = max(0, min(6, meta))
        cname, calias = _CRYSTAL_NAMES[cm]
        return TileEntityPlacement(
            mc_name="Thaumcraft:blockCrystal",
            meta=cm,
            te_id="",
            stage="2b",
            category="thaumcraft",
            nbt={},
            primitives=[
                SubVoxelPrimitive("box", (0.36, 0.00, 0.36, 0.64, 0.68, 0.64), calias),
                SubVoxelPrimitive("box", (0.18, 0.00, 0.44, 0.42, 0.46, 0.68), calias),
                SubVoxelPrimitive("box", (0.56, 0.00, 0.22, 0.80, 0.50, 0.46), calias),
            ],
            bom_entries=[BomEntry(item=cname, count=1, stage="2b", category="thaumcraft")],
            label=cname,
            details=[f"Block: Thaumcraft:blockCrystal:{cm}", "Real Thaumcraft 4 Infusion Stabilizer"],
            light=8,
            occludes=False,
            kind_data={"type": "functional", "kind": k},
        )

    if k == "tc_tallow_candle":
        cm = max(0, min(15, meta))
        return TileEntityPlacement(
            mc_name="Thaumcraft:blockCandle",
            meta=cm,
            te_id="",
            stage="2b",
            category="thaumcraft",
            nbt={},
            primitives=[
                SubVoxelPrimitive("cyl", (0.40, 0.00, 0.40, 0.60, 0.54, 0.60), color_alias),
                SubVoxelPrimitive("box", (0.46, 0.54, 0.46, 0.54, 0.68, 0.54), "color_glowstone_cyan"),
            ],
            bom_entries=[BomEntry(item="Tallow Candle", count=1, stage="2b", category="thaumcraft")],
            label="Tallow Candle",
            details=[f"Block: Thaumcraft:blockCandle:{cm}", "Real Thaumcraft 4 Infusion Stabilizer"],
            light=12,
            occludes=False,
            kind_data={"type": "functional", "kind": k},
        )

    if k == "the_infusion_provider":
        return TileEntityPlacement(
            mc_name="thaumicenergistics:thaumicenergistics.block.infusion.provider",
            meta=0,
            te_id="",
            stage="2b",
            category="ae2",
            nbt={},
            primitives=[
                SubVoxelPrimitive("box", (0.0, 0.0, 0.0, 1.0, 1.0, 1.0), "chisel_voidstone_brick"),
                SubVoxelPrimitive("box", (0.14, 0.14, -0.01, 0.86, 0.86, 1.01), "color_glowstone_cyan"),
                SubVoxelPrimitive("box", (-0.01, 0.14, 0.14, 1.01, 0.86, 0.86), "color_glowstone_purple"),
            ],
            bom_entries=[BomEntry(item="Infusion Provider (Thaumic Energistics)", count=1, stage="2b", category="ae2")],
            label="Infusion Provider",
            details=["Block: thaumicenergistics:thaumicenergistics.block.infusion.provider:0", "AE2 Essentia supply for Infusion Altar"],
            light=6,
            occludes=True,
            kind_data={"type": "functional", "kind": k},
        )

    if k == "the_essentia_provider":
        return TileEntityPlacement(
            mc_name="thaumicenergistics:thaumicenergistics.block.essentia.provider",
            meta=0,
            te_id="",
            stage="2b",
            category="ae2",
            nbt={},
            primitives=[
                SubVoxelPrimitive("box", (0.0, 0.0, 0.0, 1.0, 1.0, 1.0), "chisel_voidstone_brick"),
                SubVoxelPrimitive("box", (0.18, 0.18, -0.01, 0.82, 0.82, 1.01), "color_glowstone_magenta"),
            ],
            bom_entries=[BomEntry(item="Essentia Provider (Thaumic Energistics)", count=1, stage="2b", category="ae2")],
            label="Essentia Provider",
            details=["Block: thaumicenergistics:thaumicenergistics.block.essentia.provider:0", "AE2 Essentia supply for Thaumatorium/Crucible"],
            light=6,
            occludes=True,
            kind_data={"type": "functional", "kind": k},
        )

    if k == "ae2_me_drive":
        return TileEntityPlacement(
            mc_name="appliedenergistics2:tile.BlockDrive",
            meta=0,
            te_id="",
            stage="2b",
            category="ae2",
            nbt={},
            primitives=[
                SubVoxelPrimitive("box", (0.0, 0.0, 0.0, 1.0, 1.0, 1.0), "deepslate_tiles"),
                SubVoxelPrimitive("box", (0.14, 0.12, -0.01, 0.86, 0.88, 1.01), "chisel_futura_screen"),
            ],
            bom_entries=[BomEntry(item="ME Drive (AE2)", count=1, stage="2b", category="ae2")],
            label="ME Drive",
            details=["Block: appliedenergistics2:tile.BlockDrive:0", "Holds AE2 / Thaumic Energistics Essentia Storage Cells"],
            light=4,
            occludes=True,
            kind_data={"type": "functional", "kind": k},
        )

    if k == "openblocks_elevator":
        m = max(0, min(15, meta))
        return TileEntityPlacement(
            mc_name="OpenBlocks:elevator",
            meta=m,
            te_id="",
            stage="2b",
            category="openblocks",
            nbt={},
            primitives=[
                SubVoxelPrimitive("box", (0.0, 0.0, 0.0, 1.0, 1.0, 1.0), "chisel_voidstone"),
                SubVoxelPrimitive("box", (0.20, 0.98, 0.20, 0.80, 1.01, 0.80), "color_glowstone_purple"),
            ],
            bom_entries=[BomEntry(item="OpenBlocks Elevator (Purple)", count=1, stage="2b", category="openblocks")],
            label="OpenBlocks Elevator",
            details=[f"Block: OpenBlocks:elevator:{m}", "Instant vertical transit between Floor 1 and Undercroft"],
            light=0,
            occludes=True,
            kind_data={"type": "functional", "kind": k},
        )

    raise ValueError(f"Unknown functional block kind: '{kind}'")


# ---------------------------------------------------------------------------
# Mirroring helper for any TileEntityPlacement
# ---------------------------------------------------------------------------
_ARCH_TURN_MIRROR_X = {0: 0, 2: 2, 1: 3, 3: 1}
_ARCH_TURN_MIRROR_Z = {0: 2, 2: 0, 1: 1, 3: 3}
_CARP_MIRROR_X = {"wedge_e": "wedge_w", "wedge_w": "wedge_e", "wedge_e_top": "wedge_w_top", "wedge_w_top": "wedge_e_top", "wedge_ne": "wedge_nw", "wedge_nw": "wedge_ne", "wedge_se": "wedge_sw", "wedge_sw": "wedge_se"}
_CARP_MIRROR_Z = {"wedge_n": "wedge_s", "wedge_s": "wedge_n", "wedge_n_top": "wedge_s_top", "wedge_s_top": "wedge_n_top", "wedge_ne": "wedge_se", "wedge_se": "wedge_ne", "wedge_nw": "wedge_sw", "wedge_sw": "wedge_nw"}


def mirror_te_placement(te: TileEntityPlacement, axis: str) -> TileEntityPlacement:
    kd = te.kind_data
    t = kd.get("type")
    if t == "multipart":
        parts = [p.mirror_x() if axis == "x" else p.mirror_z() for p in kd["parts"]]
        return make_multipart_placement(parts)
    if t == "arch_shape":
        side = kd["side"]
        turn = kd["turn"]
        if axis == "x":
            side = _FACE_MIRROR_X.get(side, side)
            turn = _ARCH_TURN_MIRROR_X.get(turn, turn)
        else:
            side = _FACE_MIRROR_Z.get(side, side)
            turn = _ARCH_TURN_MIRROR_Z.get(turn, turn)
        return make_arch_shape_placement(kd["shape"], kd["base"], side=side, turn=turn, secondary_alias=kd.get("secondary"))
    if t == "carpenter_slope":
        s = kd["slope"]
        ns = (_CARP_MIRROR_X if axis == "x" else _CARP_MIRROR_Z).get(s, s)
        return make_carpenter_slope_placement(ns, kd["cover"], glowstone=kd.get("glowstone", False))
    return te


# 90-degree clockwise rotation around +Y: (x, z) -> (-z, x), N -> E -> S -> W
_FACE_ROT90 = {0: 0, 1: 1, 2: 5, 5: 3, 3: 4, 4: 2}
_EDGE_ROT90 = {0: 2, 2: 3, 3: 1, 1: 0, 8: 5, 5: 10, 10: 4, 4: 8, 9: 7, 7: 11, 11: 6, 6: 9}
_CORNER_ROT90 = {0: 4, 4: 6, 6: 2, 2: 0, 1: 5, 5: 7, 7: 3, 3: 1}
_POST_ROT90 = {0: 0, 1: 2, 2: 1}
_CARP_ROT90 = {
    "wedge_n": "wedge_e", "wedge_e": "wedge_s", "wedge_s": "wedge_w", "wedge_w": "wedge_n",
    "wedge_n_top": "wedge_e_top", "wedge_e_top": "wedge_s_top", "wedge_s_top": "wedge_w_top", "wedge_w_top": "wedge_n_top",
    "wedge_nw": "wedge_ne", "wedge_ne": "wedge_se", "wedge_se": "wedge_sw", "wedge_sw": "wedge_nw",
}
_DIR_ROT90 = {"n": "e", "e": "s", "s": "w", "w": "n"}


def _rot90_micro_part(p: MicroPart) -> MicroPart:
    if p.part_type in ("mcr_face", "mcr_hllw"):
        return MicroPart(p.part_type, _FACE_ROT90[p.slot], p.size, p.material_alias)
    if p.part_type == "mcr_edge":
        return MicroPart(p.part_type, _EDGE_ROT90[p.slot], p.size, p.material_alias)
    if p.part_type == "mcr_cnr":
        return MicroPart(p.part_type, _CORNER_ROT90[p.slot], p.size, p.material_alias)
    if p.part_type == "mcr_post":
        return MicroPart(p.part_type, _POST_ROT90[p.slot], p.size, p.material_alias)
    return p


def rotate_te_placement(te: TileEntityPlacement, steps_cw: int = 1) -> TileEntityPlacement:
    """Rotate a TileEntityPlacement clockwise around +Y by `steps_cw * 90` degrees."""
    steps = steps_cw % 4
    if steps == 0:
        return te
    cur = te
    for _ in range(steps):
        kd = cur.kind_data
        t = kd.get("type")
        if t == "multipart":
            cur = make_multipart_placement([_rot90_micro_part(p) for p in kd["parts"]])
        elif t == "arch_shape":
            cur = make_arch_shape_placement(
                kd["shape"],
                kd["base"],
                side=_FACE_ROT90.get(kd["side"], kd["side"]),
                turn=(kd["turn"] + 1) & 3,
                secondary_alias=kd.get("secondary"),
            )
        elif t == "carpenter_slope":
            ns = _CARP_ROT90.get(kd["slope"], kd["slope"])
            cur = make_carpenter_slope_placement(ns, kd["cover"], glowstone=kd.get("glowstone", False))
        elif t == "enderio_painted":
            nf = _DIR_ROT90.get(kd.get("facing", "n"), "n")
            cur = make_enderio_painted_placement(
                kd["kind"], kd["source"], meta=kd.get("meta", 0), facing=nf, upside_down=kd.get("upside_down", False)
            )
    return cur


def remap_te_materials(te: TileEntityPlacement, alias_remap: Dict[str, str]) -> TileEntityPlacement:
    """Remap material aliases inside a TileEntityPlacement (for stamp palette_override)."""
    if not alias_remap:
        return te
    kd = te.kind_data
    t = kd.get("type")
    if t == "multipart":
        parts = [
            MicroPart(p.part_type, p.slot, p.size, alias_remap.get(p.material_alias, p.material_alias))
            for p in kd["parts"]
        ]
        return make_multipart_placement(parts)
    if t == "arch_shape":
        nb = alias_remap.get(kd["base"], kd["base"])
        ns = alias_remap.get(kd["secondary"], kd["secondary"]) if kd.get("secondary") else None
        return make_arch_shape_placement(kd["shape"], nb, side=kd["side"], turn=kd["turn"], secondary_alias=ns)
    if t == "carpenter_slope":
        nc = alias_remap.get(kd["cover"], kd["cover"])
        return make_carpenter_slope_placement(kd["slope"], nc, glowstone=kd.get("glowstone", False))
    if t == "enderio_painted":
        ns = alias_remap.get(kd["source"], kd["source"])
        return make_enderio_painted_placement(
            kd["kind"], ns, meta=kd.get("meta", 0), facing=kd.get("facing", "n"), upside_down=kd.get("upside_down", False)
        )
    return te
