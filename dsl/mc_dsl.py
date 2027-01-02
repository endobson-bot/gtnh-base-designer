"""Parametric voxel blueprint DSL for decorative Minecraft 1.7.10 / GTNH builds.

Coordinate system (matches Minecraft & Schematica):
  +X = East, +Y = Up, +Z = South
"""

from __future__ import annotations

import json
from collections import Counter, deque
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple

from mc_blocks import BlockSpec, REGISTRY, lookup_by_id_meta, resolve_block
from mc_complex import (
    CORNER_SLOTS,
    EDGE_SLOTS,
    FACE_SLOTS,
    POST_AXES,
    BomEntry,
    EntityPlacement,
    MicroPart,
    TileEntityPlacement,
    decode_arch_shape_nbt,
    decode_carpenter_nbt,
    decode_multipart_nbt,
    make_arch_shape_placement,
    make_carpenter_slope_placement,
    make_enderio_painted_placement,
    make_functional_block_placement,
    make_generic_te_placement,
    make_multipart_placement,
    mirror_te_placement,
    remap_te_materials,
    rotate_te_placement,
)
from mc_schematic import read_schematic, write_schematic


@dataclass
class ReservedZone:
    name: str
    x1: int
    y1: int
    z1: int
    x2: int
    y2: int
    z2: int
    multiblock: bool = False


class Build:
    """Parametric 3D voxel blueprint with palette tokens, complex TileEntities, two-stage export, linting, and Schematica I/O."""

    def __init__(self, name: str = "unnamed", palette: Optional[Dict[str, str]] = None) -> None:
        self.name = name
        self.palette: Dict[str, str] = dict(palette or {})
        self.voxels: Dict[Tuple[int, int, int], str] = {}
        self.tile_entities: Dict[Tuple[int, int, int], TileEntityPlacement] = {}
        self.entities: List[EntityPlacement] = []
        self.zones: List[ReservedZone] = []
        self.cameras: Dict[str, Dict[str, Any]] = {}

    # ------------------------------------------------------------------
    # Palette & core placement
    # ------------------------------------------------------------------
    def resolve(self, token: str) -> BlockSpec:
        """Resolve a palette token (e.g. '@frame' or 'frame') or block alias."""
        key = token[1:] if token.startswith("@") else token
        if key in self.palette:
            return resolve_block(self.palette[key])
        return resolve_block(key)

    def set(self, x: int, y: int, z: int, block: Optional[str]) -> None:
        pos = (int(x), int(y), int(z))
        self.tile_entities.pop(pos, None)
        if block is None or block == "air":
            self.voxels.pop(pos, None)
            return
        spec = self.resolve(block)
        if spec.shape == "air":
            self.voxels.pop(pos, None)
        else:
            self.voxels[pos] = spec.alias

    def get(self, x: int, y: int, z: int) -> Optional[BlockSpec]:
        alias = self.voxels.get((int(x), int(y), int(z)))
        return REGISTRY[alias] if alias else None

    def clear(self, x1: int, y1: int, z1: int, x2: int, y2: int, z2: int) -> None:
        self.fill(x1, y1, z1, x2, y2, z2, None)

    def fill(
        self,
        x1: int,
        y1: int,
        z1: int,
        x2: int,
        y2: int,
        z2: int,
        block: Optional[str],
        *,
        pattern: Optional[Callable[[int, int, int], Optional[str]]] = None,
    ) -> None:
        xa, xb = min(x1, x2), max(x1, x2)
        ya, yb = min(y1, y2), max(y1, y2)
        za, zb = min(z1, z2), max(z1, z2)
        for x in range(xa, xb + 1):
            for y in range(ya, yb + 1):
                for z in range(za, zb + 1):
                    b = pattern(x, y, z) if pattern else block
                    self.set(x, y, z, b)

    def hollow_box(
        self,
        x1: int,
        y1: int,
        z1: int,
        x2: int,
        y2: int,
        z2: int,
        block: str,
        *,
        floor: bool = True,
        ceiling: bool = True,
    ) -> None:
        xa, xb = min(x1, x2), max(x1, x2)
        ya, yb = min(y1, y2), max(y1, y2)
        za, zb = min(z1, z2), max(z1, z2)
        for x in range(xa, xb + 1):
            for y in range(ya, yb + 1):
                for z in range(za, zb + 1):
                    on_x = x in (xa, xb)
                    on_z = z in (za, zb)
                    on_y_bot = floor and y == ya
                    on_y_top = ceiling and y == yb
                    if on_x or on_z or on_y_bot or on_y_top:
                        self.set(x, y, z, block)

    def pillar(self, x: int, z: int, y1: int, y2: int, block: str, *, base: Optional[str] = None, cap: Optional[str] = None) -> None:
        ya, yb = min(y1, y2), max(y1, y2)
        for y in range(ya, yb + 1):
            if base and y == ya:
                self.set(x, y, z, base)
            elif cap and y == yb:
                self.set(x, y, z, cap)
            else:
                self.set(x, y, z, block)

    def place_stair(self, x: int, y: int, z: int, material: str, facing: str, upside_down: bool = False) -> None:
        mat = self.palette.get(material[1:] if material.startswith("@") else material, material)
        if mat.endswith("_stairs"):
            mat = mat[: -len("_stairs")]
        suffix = f"{facing}_top" if upside_down else facing
        self.set(x, y, z, f"{mat}_stairs:{suffix}")

    def place_slab(self, x: int, y: int, z: int, material: str, top: bool = False) -> None:
        mat = self.palette.get(material[1:] if material.startswith("@") else material, material)
        if mat.endswith("_slab"):
            mat = mat[: -len("_slab")]
        self.set(x, y, z, f"{mat}_slab_top" if top else f"{mat}_slab")

    def arch_x(
        self,
        x1: int,
        x2: int,
        y_base: int,
        y_top: int,
        z: int,
        block: str,
        stair_material: Optional[str] = None,
    ) -> None:
        """Build a decorative doorway/bay arch spanning x1..x2 at fixed z."""
        xa, xb = min(x1, x2), max(x1, x2)
        self.pillar(xa, z, y_base, y_top, block)
        self.pillar(xb, z, y_base, y_top, block)
        self.fill(xa, y_top, z, xb, y_top, z, block)
        if stair_material and (xb - xa) >= 4:
            self.place_stair(xa + 1, y_top - 1, z, stair_material, "w", upside_down=True)
            self.place_stair(xb - 1, y_top - 1, z, stair_material, "e", upside_down=True)

    def arch_z(
        self,
        z1: int,
        z2: int,
        y_base: int,
        y_top: int,
        x: int,
        block: str,
        stair_material: Optional[str] = None,
    ) -> None:
        """Build a decorative doorway/bay arch spanning z1..z2 at fixed x."""
        za, zb = min(z1, z2), max(z1, z2)
        self.pillar(x, za, y_base, y_top, block)
        self.pillar(x, zb, y_base, y_top, block)
        self.fill(x, y_top, za, x, y_top, zb, block)
        if stair_material and (zb - za) >= 4:
            self.place_stair(x, y_top - 1, za + 1, stair_material, "n", upside_down=True)
            self.place_stair(x, y_top - 1, zb - 1, stair_material, "s", upside_down=True)

    def gable_roof_z(
        self,
        x1: int,
        x2: int,
        z1: int,
        z2: int,
        y_eave: int,
        stair_material: str,
        *,
        trim_material: Optional[str] = None,
        gable_fill: Optional[str] = None,
        ridge_slab: Optional[str] = None,
    ) -> int:
        """Build a pitched gable roof whose ridge runs along Z (sloping down toward x1 and x2). Returns peak Y."""
        xa, xb = min(x1, x2), max(x1, x2)
        za, zb = min(z1, z2), max(z1, z2)
        span = xb - xa
        steps = span // 2
        for s in range(steps + 1):
            y = y_eave + s
            lx = xa + s
            rx = xb - s
            for z in range(za, zb + 1):
                is_trim = trim_material is not None and z in (za, zb)
                mat = trim_material if is_trim else stair_material
                if lx < rx:
                    self.place_stair(lx, y, z, mat, "e", upside_down=False)
                    self.place_stair(rx, y, z, mat, "w", upside_down=False)
                    if s > 0:
                        self.place_stair(lx, y - 1, z, mat, "w", upside_down=True)
                        self.place_stair(rx, y - 1, z, mat, "e", upside_down=True)
                else:
                    # Odd-width peak
                    if ridge_slab:
                        self.place_slab(lx, y, z, ridge_slab, top=False)
                    else:
                        self.set(lx, y, z, f"{mat}_planks" if f"{mat}_planks" in REGISTRY else mat)
            # Optional gable infill on interior faces (za+1, zb-1)
            if gable_fill and lx + 1 <= rx - 1 and (zb - za) >= 2:
                for gx in range(lx + 1, rx):
                    self.set(gx, y, za + 1, gable_fill)
                    self.set(gx, y, zb - 1, gable_fill)
        return y_eave + steps

    # ------------------------------------------------------------------
    # Stage 2A: Forge Microblocks, ArchitectureCraft, Carpenter's Blocks
    # ------------------------------------------------------------------
    def _set_te(self, x: int, y: int, z: int, te: TileEntityPlacement) -> None:
        pos = (int(x), int(y), int(z))
        self.voxels.pop(pos, None)
        self.tile_entities[pos] = te

    def micro_part(self, x: int, y: int, z: int, part_type: str, slot: int, size: int, material: str) -> None:
        """Add a Forge Microblock part to (x, y, z), merging cleanly with existing parts in the same cell."""
        pos = (int(x), int(y), int(z))
        spec = self.resolve(material)
        new_part = MicroPart(part_type, int(slot), int(size), spec.alias)
        existing = self.tile_entities.get(pos)
        if existing is not None and existing.kind_data.get("type") == "multipart":
            parts = list(existing.kind_data["parts"]) + [new_part]
        else:
            parts = [new_part]
        self._set_te(pos[0], pos[1], pos[2], make_multipart_placement(parts))

    def micro_cover(self, x: int, y: int, z: int, face: str, material: str, thickness: int = 1) -> None:
        """Place a Forge Microblock face cover/panel/slab (thickness in eighths: 1=2px, 2=4px, 4=8px)."""
        slot = FACE_SLOTS[face.lower()]
        self.micro_part(x, y, z, "mcr_face", slot, thickness, material)

    def micro_hollow(self, x: int, y: int, z: int, face: str, material: str, thickness: int = 1) -> None:
        """Place a Forge Microblock hollow cover/panel/slab (cable/pipe pass-through)."""
        slot = FACE_SLOTS[face.lower()]
        self.micro_part(x, y, z, "mcr_hllw", slot, thickness, material)

    def micro_strip(self, x: int, y: int, z: int, edge: str, material: str, thickness: int = 1) -> None:
        """Place a Forge Microblock edge strip (e.g. edge='top_n', 'bottom_s', 'nw', 'se')."""
        slot = EDGE_SLOTS[edge.lower()]
        self.micro_part(x, y, z, "mcr_edge", slot, thickness, material)

    def micro_corner(self, x: int, y: int, z: int, corner: str, material: str, thickness: int = 1) -> None:
        """Place a Forge Microblock corner nook (e.g. corner='top_nw', 'bottom_se')."""
        slot = CORNER_SLOTS[corner.lower()]
        self.micro_part(x, y, z, "mcr_cnr", slot, thickness, material)

    def micro_post(self, x: int, y: int, z: int, axis: str, material: str, thickness: int = 2) -> None:
        """Place a centered Forge Microblock post/pillar along 'x', 'y', or 'z'.

        ForgeMultipart PostMicroClass only populates bounds for even thicknesses 2 (4px), 4 (8px), and 6 (12px).
        """
        if thickness not in (2, 4, 6):
            raise ValueError(f"ForgeMultipart PostMicroblock thickness must be 2, 4, or 6 (got {thickness})")
        ax = POST_AXES[axis.lower()]
        self.micro_part(x, y, z, "mcr_post", ax, thickness, material)

    def micro_cornice_ring(
        self, x1: int, z1: int, x2: int, z2: int, y: int, material: str, *, thickness: int = 1, edge_pos: str = "top"
    ) -> None:
        """Run a continuous Forge Microblock molding/cornice strip along the interior perimeter of x1..x2, z1..z2."""
        xa, xb = min(x1, x2), max(x1, x2)
        za, zb = min(z1, z2), max(z1, z2)
        for x in range(xa, xb + 1):
            self.micro_strip(x, y, za, f"{edge_pos}_n", material, thickness=thickness)
            self.micro_strip(x, y, zb, f"{edge_pos}_s", material, thickness=thickness)
        for z in range(za, zb + 1):
            self.micro_strip(xa, y, z, f"{edge_pos}_w", material, thickness=thickness)
            self.micro_strip(xb, y, z, f"{edge_pos}_e", material, thickness=thickness)

    def micro_wainscot(
        self, x1: int, z1: int, x2: int, z2: int, y: int, face: str, panel_material: str, *, cap_material: Optional[str] = None
    ) -> None:
        """Add thin 2px wall wainscoting covers along a horizontal span, optionally topped with a cap strip."""
        xa, xb = min(x1, x2), max(x1, x2)
        za, zb = min(z1, z2), max(z1, z2)
        f = face.lower()
        edge_map = {"n": "top_n", "s": "top_s", "w": "top_w", "e": "top_e"}
        for x in range(xa, xb + 1):
            for z in range(za, zb + 1):
                self.micro_cover(x, y, z, f, panel_material, thickness=1)
                if cap_material and f in edge_map:
                    self.micro_strip(x, y, z, edge_map[f], cap_material, thickness=2)

    def arch_shape(
        self,
        x: int,
        y: int,
        z: int,
        shape: str,
        material: str,
        *,
        side: int = 0,
        turn: int = 0,
        secondary: Optional[str] = None,
    ) -> None:
        """Place an ArchitectureCraft shape block (roof_tile, arch_d1..d4c, pillar, window_frame, banister_plain, etc.)."""
        base_spec = self.resolve(material)
        sec_alias = self.resolve(secondary).alias if secondary else None
        self._set_te(x, y, z, make_arch_shape_placement(shape, base_spec.alias, side=side, turn=turn, secondary_alias=sec_alias))

    def carpenter_slope(
        self, x: int, y: int, z: int, slope: str, cover: str, *, glowstone: bool = False
    ) -> None:
        """Place a Carpenter's Blocks slope with a portable cbUniqueId cover and optional glowstone illumination."""
        cover_spec = self.resolve(cover)
        self._set_te(x, y, z, make_carpenter_slope_placement(slope, cover_spec.alias, glowstone=glowstone))

    # ------------------------------------------------------------------
    # Stage 2B: EnderIO Painted Blocks, Generic TileEntities & Entities
    # ------------------------------------------------------------------
    def enderio_painted(
        self,
        x: int,
        y: int,
        z: int,
        kind: str,
        source: str,
        *,
        meta: int = 0,
        facing: str = "n",
        upside_down: bool = False,
    ) -> None:
        """Place an EnderIO painted block (glowstone, fence, stair, slab, wall)."""
        src_spec = self.resolve(source)
        self._set_te(x, y, z, make_enderio_painted_placement(kind, src_spec.alias, meta=meta, facing=facing, upside_down=upside_down))

    def tile_entity(
        self,
        x: int,
        y: int,
        z: int,
        mc_name: str,
        te_id: str,
        nbt: Dict[str, Any],
        *,
        meta: int = 0,
        preview_like: str = "iron_block",
        preview_bounds: Tuple[float, float, float, float, float, float] = (0.0, 0.0, 0.0, 1.0, 1.0, 1.0),
        label: str = "",
        details: Optional[List[str]] = None,
        stage: str = "2b",
        category: str = "tile_entity",
        light: int = 0,
        occludes: bool = False,
    ) -> None:
        """Place an arbitrary TileEntity-backed block (GT machines, Thaumcraft decor, BiblioCraft, vanilla TEs)."""
        pspec = self.resolve(preview_like)
        self._set_te(
            x, y, z,
            make_generic_te_placement(
                mc_name, te_id, nbt, meta=meta, preview_alias=pspec.alias, preview_bounds=preview_bounds,
                label=label, details=details, stage=stage, category=category, light=light, occludes=occludes,
            ),
        )

    def functional_block(
        self,
        x: int,
        y: int,
        z: int,
        kind: str,
        *,
        meta: int = 0,
        color_alias: str = "cyan_stained_glass",
    ) -> None:
        """Place a real GTNH 2.9.2 Stage 2B functional block (Thaumcraft, AE2, OpenBlocks, etc.)."""
        self._set_te(x, y, z, make_functional_block_placement(kind, meta=meta, color_alias=color_alias))

    def add_entity(
        self, entity_id: str, pos: Tuple[float, float, float], nbt: Dict[str, Any], label: str, *, bom_item: Optional[str] = None
    ) -> None:
        """Record a non-block entity (item frame, painting, armor stand) in Stage 2B."""
        self.entities.append(EntityPlacement(entity_id=entity_id, pos=pos, nbt=dict(nbt), label=label, stage="2b", bom_item=bom_item))

    # ------------------------------------------------------------------
    # Symmetry & GTNH zones
    # ------------------------------------------------------------------
    def mirror_x(self, axis_x: float) -> None:
        """Mirror existing blocks & TileEntities across plane X = axis_x."""
        flip_dir = {"e": "w", "w": "e", "n": "n", "s": "s"}
        additions: Dict[Tuple[int, int, int], str] = {}
        for (x, y, z), alias in self.voxels.items():
            mx = int(round(2 * axis_x - x))
            if (mx, y, z) in self.voxels or (mx, y, z) in self.tile_entities:
                continue
            spec = REGISTRY[alias]
            if spec.shape == "stair":
                base = alias.split(":")[0]
                nf = flip_dir[spec.facing]
                new_alias = f"{base}:{nf}_top" if spec.upside_down else f"{base}:{nf}"
                additions[(mx, y, z)] = new_alias
            else:
                additions[(mx, y, z)] = alias
        self.voxels.update(additions)

        te_add: Dict[Tuple[int, int, int], TileEntityPlacement] = {}
        for (x, y, z), te in self.tile_entities.items():
            mx = int(round(2 * axis_x - x))
            if (mx, y, z) in self.tile_entities or (mx, y, z) in self.voxels:
                continue
            te_add[(mx, y, z)] = mirror_te_placement(te, "x")
        self.tile_entities.update(te_add)

    def mirror_z(self, axis_z: float) -> None:
        """Mirror existing blocks & TileEntities across plane Z = axis_z."""
        flip_dir = {"n": "s", "s": "n", "e": "e", "w": "w"}
        additions: Dict[Tuple[int, int, int], str] = {}
        for (x, y, z), alias in self.voxels.items():
            mz = int(round(2 * axis_z - z))
            if (x, y, mz) in self.voxels or (x, y, mz) in self.tile_entities:
                continue
            spec = REGISTRY[alias]
            if spec.shape == "stair":
                base = alias.split(":")[0]
                nf = flip_dir[spec.facing]
                new_alias = f"{base}:{nf}_top" if spec.upside_down else f"{base}:{nf}"
                additions[(x, y, mz)] = new_alias
            else:
                additions[(x, y, mz)] = alias
        self.voxels.update(additions)

        te_add: Dict[Tuple[int, int, int], TileEntityPlacement] = {}
        for (x, y, z), te in self.tile_entities.items():
            mz = int(round(2 * axis_z - z))
            if (x, y, mz) in self.tile_entities or (x, y, mz) in self.voxels:
                continue
            te_add[(x, y, mz)] = mirror_te_placement(te, "z")
        self.tile_entities.update(te_add)

    # ------------------------------------------------------------------
    # Composable Sub-Builds: stamp(), 90° Rotation & Radial Symmetry
    # ------------------------------------------------------------------
    @staticmethod
    def _rotate_alias_y90(alias: str, steps_cw: int) -> str:
        steps = steps_cw % 4
        if steps == 0:
            return alias
        spec = REGISTRY.get(alias)
        if spec is None:
            return alias
        rot_dir = {"n": "e", "e": "s", "s": "w", "w": "n"}
        cur = alias
        for _ in range(steps):
            sp = REGISTRY[cur]
            if sp.shape == "stair":
                base = cur.split(":")[0]
                nf = rot_dir.get(sp.facing, sp.facing)
                cur = f"{base}:{nf}_top" if sp.upside_down else f"{base}:{nf}"
            elif sp.shape == "pillar" and sp.facing in ("x", "z"):
                if cur.endswith("_x"):
                    cand = cur[:-2] + "_z"
                    if cand in REGISTRY:
                        cur = cand
                elif cur.endswith("_z"):
                    cand = cur[:-2] + "_x"
                    if cand in REGISTRY:
                        cur = cand
        return cur

    @staticmethod
    def _flip_alias(alias: str, axis: str) -> str:
        spec = REGISTRY.get(alias)
        if spec is None or spec.shape != "stair":
            return alias
        fmap = {"e": "w", "w": "e", "n": "n", "s": "s"} if axis == "x" else {"n": "s", "s": "n", "e": "e", "w": "w"}
        base = alias.split(":")[0]
        nf = fmap.get(spec.facing, spec.facing)
        return f"{base}:{nf}_top" if spec.upside_down else f"{base}:{nf}"

    def stamp(
        self,
        sub: "Build",
        offset: Tuple[int, int, int] = (0, 0, 0),
        *,
        rot_y: int = 0,
        flip_x: bool = False,
        flip_z: bool = False,
        palette_override: Optional[Dict[str, str]] = None,
        overwrite: bool = True,
        pivot: Tuple[int, int] = (0, 0),
    ) -> None:
        """Stamp another Build into this Build with 90° Y-rotation, optional mirroring, and palette remapping.

        rot_y: rotation clockwise around +Y in degrees (0, 90, 180, 270) or quarter-turn steps.
        palette_override: maps palette token names (e.g. 'wall' or '@wall') OR raw source block aliases
            to replacement block aliases/tokens resolved against this Build's palette.
        """
        steps = (rot_y // 90) % 4 if rot_y % 90 == 0 else int(round(rot_y / 90.0)) % 4
        ox, oy, oz = int(offset[0]), int(offset[1]), int(offset[2])
        px, pz = int(pivot[0]), int(pivot[1])

        # Build concrete alias -> alias remap from palette_override
        alias_remap: Dict[str, str] = {}
        if palette_override:
            for k, v in palette_override.items():
                key = k[1:] if k.startswith("@") else k
                src_alias = sub.resolve(key).alias if key in sub.palette or key in REGISTRY else key
                dst_alias = self.resolve(v).alias
                alias_remap[src_alias] = dst_alias

        def xform_xz(x: int, z: int) -> Tuple[int, int]:
            lx, lz = x - px, z - pz
            if flip_x:
                lx = -lx
            if flip_z:
                lz = -lz
            for _ in range(steps):
                lx, lz = -lz, lx
            return ox + lx + px, oz + lz + pz

        for (x, y, z), alias in sub.voxels.items():
            nx, nz = xform_xz(x, z)
            ny = oy + y
            if not overwrite and ((nx, ny, nz) in self.voxels or (nx, ny, nz) in self.tile_entities):
                continue
            a = alias_remap.get(alias, alias)
            if flip_x:
                a = self._flip_alias(a, "x")
            if flip_z:
                a = self._flip_alias(a, "z")
            a = self._rotate_alias_y90(a, steps)
            self.tile_entities.pop((nx, ny, nz), None)
            self.voxels[(nx, ny, nz)] = a

        for (x, y, z), te in sub.tile_entities.items():
            nx, nz = xform_xz(x, z)
            ny = oy + y
            if not overwrite and ((nx, ny, nz) in self.voxels or (nx, ny, nz) in self.tile_entities):
                continue
            t2 = remap_te_materials(te, alias_remap)
            if flip_x:
                t2 = mirror_te_placement(t2, "x")
            if flip_z:
                t2 = mirror_te_placement(t2, "z")
            t2 = rotate_te_placement(t2, steps)
            self.voxels.pop((nx, ny, nz), None)
            self.tile_entities[(nx, ny, nz)] = t2

        for zobj in sub.zones:
            c1 = xform_xz(zobj.x1, zobj.z1)
            c2 = xform_xz(zobj.x2, zobj.z2)
            self.reserve_zone(
                zobj.name,
                c1[0], oy + zobj.y1, c1[1],
                c2[0], oy + zobj.y2, c2[1],
                multiblock=zobj.multiblock,
            )

    def radial_array(
        self,
        sub: "Build",
        center: Tuple[int, int] = (0, 0),
        *,
        y_offset: int = 0,
        count: int = 4,
        palette_override: Optional[Dict[str, str]] = None,
        overwrite: bool = True,
    ) -> None:
        """Stamp `sub` radially around `center=(cx, cz)` at 4 cardinal (90°) or 8 (45° voxel-rotated) steps."""
        cx, cz = int(center[0]), int(center[1])
        if count == 4:
            for deg in (0, 90, 180, 270):
                self.stamp(sub, offset=(cx, y_offset, cz), rot_y=deg, palette_override=palette_override, overwrite=overwrite)
            return
        import math
        for i in range(count):
            deg = (360.0 * i) / count
            if abs(deg % 90.0) < 1e-6:
                self.stamp(sub, offset=(cx, y_offset, cz), rot_y=int(round(deg)), palette_override=palette_override, overwrite=overwrite)
            else:
                rad = math.radians(deg)
                ca, sa = math.cos(rad), math.sin(rad)
                steps = int(round(deg / 90.0)) % 4
                for (x, y, z), alias in sub.voxels.items():
                    nx = cx + int(round(x * ca - z * sa))
                    nz = cz + int(round(x * sa + z * ca))
                    ny = y_offset + y
                    if not overwrite and ((nx, ny, nz) in self.voxels or (nx, ny, nz) in self.tile_entities):
                        continue
                    self.voxels[(nx, ny, nz)] = self._rotate_alias_y90(alias, steps)
                for (x, y, z), te in sub.tile_entities.items():
                    nx = cx + int(round(x * ca - z * sa))
                    nz = cz + int(round(x * sa + z * ca))
                    ny = y_offset + y
                    if not overwrite and ((nx, ny, nz) in self.voxels or (nx, ny, nz) in self.tile_entities):
                        continue
                    self.tile_entities[(nx, ny, nz)] = rotate_te_placement(te, steps)

    def reserve_zone(
        self,
        name: str,
        x1: int,
        y1: int,
        z1: int,
        x2: int,
        y2: int,
        z2: int,
        *,
        multiblock: bool = False,
    ) -> None:
        self.zones.append(
            ReservedZone(
                name=name,
                x1=min(x1, x2),
                y1=min(y1, y2),
                z1=min(z1, z2),
                x2=max(x1, x2),
                y2=max(y1, y2),
                z2=max(z1, z2),
                multiblock=multiblock,
            )
        )

    def add_camera(self, name: str, pos: Tuple[float, float, float], target: Tuple[float, float, float], fov: float = 70.0) -> None:
        self.cameras[name] = {"pos": list(pos), "target": list(target), "fov": fov}

    # ------------------------------------------------------------------
    # Bounds, Stage-Split BOM, and Linting
    # ------------------------------------------------------------------
    def _all_positions(self) -> List[Tuple[int, int, int]]:
        if not self.tile_entities:
            return list(self.voxels.keys())
        return list(self.voxels.keys()) + list(self.tile_entities.keys())

    def bounds(self) -> Tuple[Tuple[int, int, int], Tuple[int, int, int]]:
        pts = self._all_positions()
        if not pts:
            return (0, 0, 0), (0, 0, 0)
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        zs = [p[2] for p in pts]
        return (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))

    def bom(self, stage: str = "all") -> List[Dict[str, Any]]:
        """Bill of Materials filtered by stage: 'all', '1', '2', '2a', or '2b'."""
        counts: Counter[Tuple[str, str]] = Counter()  # (item_name, stage_tag)
        if stage in ("all", "1", "stage1"):
            for alias in self.voxels.values():
                spec = REGISTRY[alias]
                item_name = spec.display_name().replace(" (Top)", "").replace(" (X)", "").replace(" (Y)", "").replace(" (Z)", "")
                counts[(item_name, "1")] += 1
        if stage in ("all", "2", "stage2", "2a", "stage2a", "2b", "stage2b"):
            for te in self.tile_entities.values():
                if stage in ("2a", "stage2a") and te.stage != "2a":
                    continue
                if stage in ("2b", "stage2b") and te.stage != "2b":
                    continue
                for b in te.bom_entries:
                    counts[(b.item, b.stage)] += b.count
            if stage in ("all", "2", "stage2", "2b", "stage2b"):
                for ent in self.entities:
                    counts[(ent.bom_item or ent.label, "2b")] += 1

        # Aggregate by item_name for output
        by_item: Dict[str, Tuple[int, str]] = {}
        for (item_name, st), cnt in counts.items():
            prev = by_item.get(item_name)
            by_item[item_name] = (cnt + (prev[0] if prev else 0), prev[1] if prev else st)

        out = []
        for item_name, (count, st) in sorted(by_item.items(), key=lambda kv: (-kv[1][0], kv[0])):
            stacks, rem = divmod(count, 64)
            out.append({"item": item_name, "count": count, "stacks": stacks, "remainder": rem, "stage": st})
        return out

    def bom_by_stage(self) -> Dict[str, List[Dict[str, Any]]]:
        return {
            "all": self.bom("all"),
            "stage1": self.bom("1"),
            "stage2": self.bom("2"),
            "stage2a": self.bom("2a"),
            "stage2b": self.bom("2b"),
        }

    def compute_light_map(self) -> Dict[Tuple[int, int, int], int]:
        """Run Minecraft-style 6-neighbor block-light BFS across Stage 1 + Stage 2 emissive blocks."""
        (min_x, min_y, min_z), (max_x, max_y, max_z) = self.bounds()
        light_map: Dict[Tuple[int, int, int], int] = {}
        q: deque[Tuple[int, int, int, int]] = deque()
        for pos, alias in self.voxels.items():
            em = REGISTRY[alias].light
            if em > 0:
                light_map[pos] = em
                q.append((pos[0], pos[1], pos[2], em))
        for pos, te in self.tile_entities.items():
            if te.light > 0:
                light_map[pos] = max(light_map.get(pos, 0), te.light)
                q.append((pos[0], pos[1], pos[2], te.light))
        while q:
            x, y, z, lv = q.popleft()
            if lv <= 1:
                continue
            nlv = lv - 1
            for dx, dy, dz in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
                nx, ny, nz = x + dx, y + dy, z + dz
                if not (min_x <= nx <= max_x and min_y <= ny <= max_y and min_z <= nz <= max_z):
                    continue
                nb = self.get(nx, ny, nz)
                nte = self.tile_entities.get((nx, ny, nz))
                if (nb is not None and nb.occludes) or (nte is not None and nte.occludes):
                    continue
                if light_map.get((nx, ny, nz), 0) < nlv:
                    light_map[(nx, ny, nz)] = nlv
                    q.append((nx, ny, nz, nlv))
        return light_map

    def find_dark_interior_tiles(self) -> List[Tuple[int, int, int, int]]:
        """Return list of (x, y, z, light_level) for roofed walkable floor tiles with block-light < 8."""
        (_, _, _), (_, max_y, _) = self.bounds()
        occupied = set(self.voxels.keys()) | set(self.tile_entities.keys())
        light_map = self.compute_light_map()
        dark: List[Tuple[int, int, int, int]] = []
        for (x, y, z), alias in sorted(self.voxels.items()):
            spec = REGISTRY[alias]
            if not spec.occludes:
                continue
            if (x, y + 1, z) not in occupied and (x, y + 2, z) not in occupied:
                has_roof = any((x, ry, z) in occupied for ry in range(y + 3, max_y + 1))
                if has_roof:
                    lv = light_map.get((x, y + 1, z), 0)
                    if lv < 8:
                        dark.append((x, y, z, lv))
        return dark

    def lint(self) -> Dict[str, Any]:
        """Run structural, chunk-alignment, reserved-zone, and interior lighting checks across Stage 1 + 2."""
        warnings: List[str] = []
        (min_x, min_y, min_z), (max_x, max_y, max_z) = self.bounds()
        w = max_x - min_x + 1
        h = max_y - min_y + 1
        l = max_z - min_z + 1
        occupied = set(self.voxels.keys()) | set(self.tile_entities.keys())

        # 1. Reserved zone intrusions & chunk-boundary check for multiblocks
        for z in self.zones:
            intrusions = 0
            for x in range(z.x1, z.x2 + 1):
                for y in range(z.y1, z.y2 + 1):
                    for zz in range(z.z1, z.z2 + 1):
                        if (x, y, zz) in occupied:
                            intrusions += 1
            if intrusions > 0:
                warnings.append(f"Zone '{z.name}' has {intrusions} solid block intrusions.")
            if z.multiblock:
                if (z.x1 // 16) != (z.x2 // 16) or (z.z1 // 16) != (z.z2 // 16):
                    warnings.append(f"Multiblock zone '{z.name}' straddles a 16x16 chunk boundary!")

        # 2. Floating block check
        floating = 0
        for x, y, z in occupied:
            if y == min_y:
                continue
            has_neighbor = any(
                (x + dx, y + dy, z + dz) in occupied
                for dx, dy, dz in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))
            )
            if not has_neighbor:
                floating += 1
        if floating > 0:
            warnings.append(f"Found {floating} completely disconnected floating block(s).")

        # 3. Block-light BFS for interior mob-spawn check
        dark_list = self.find_dark_interior_tiles()
        dark_spots = len(dark_list)
        if dark_spots > 0:
            warnings.append(f"Interior lighting: {dark_spots} roofed floor tile(s) have block-light < 8 (mob spawn risk).")

        # 4. Stage-1 TileEntity safety check (blocks that need NBT via mc_complex.py)
        te_aliases = sorted({alias for alias in self.voxels.values() if REGISTRY[alias].has_tile_entity})
        if te_aliases:
            sample = ", ".join(te_aliases[:5])
            extra = f" (+{len(te_aliases) - 5} more)" if len(te_aliases) > 5 else ""
            warnings.append(
                f"Stage-1 voxels include {len(te_aliases)} TileEntity block type(s) ({sample}{extra}); "
                "use mc_complex.py if NBT state is required."
            )

        # 5. Survival-usability check (blocks marked unobtainable / creative-only / NEI-hidden)
        unusable_aliases = sorted({alias for alias in self.voxels.values() if not REGISTRY[alias].usable})
        if unusable_aliases:
            sample = ", ".join(unusable_aliases[:5])
            extra = f" (+{len(unusable_aliases) - 5} more)" if len(unusable_aliases) > 5 else ""
            warnings.append(
                f"Stage-1 voxels include {len(unusable_aliases)} non-survival/unusable block type(s) ({sample}{extra})."
            )

        s2a = sum(1 for te in self.tile_entities.values() if te.stage == "2a")
        s2b = sum(1 for te in self.tile_entities.values() if te.stage == "2b")
        return {
            "name": self.name,
            "dimensions": {"width_x": w, "height_y": h, "length_z": l},
            "bounds": {"min": [min_x, min_y, min_z], "max": [max_x, max_y, max_z]},
            "total_blocks": len(occupied),
            "stage1_blocks": len(self.voxels),
            "stage2a_tile_entities": s2a,
            "stage2b_tile_entities": s2b,
            "stage2b_entities": len(self.entities),
            "chunks_spanned": [((max_x // 16) - (min_x // 16) + 1), ((max_z // 16) - (min_z // 16) + 1)],
            "dark_interior_tiles": dark_spots,
            "warnings": warnings,
        }

    # ------------------------------------------------------------------
    # Serialization: JSON (v2 with subvoxels, stages & light heatmap) & .schematic
    # ------------------------------------------------------------------
    def to_dict(self) -> Dict[str, Any]:
        (min_x, min_y, min_z), (max_x, max_y, max_z) = self.bounds()
        palette_list: List[Dict[str, Any]] = []
        alias_to_idx: Dict[str, int] = {}
        blocks_compact: List[List[int]] = []

        def ensure_palette(alias: str) -> int:
            if alias not in alias_to_idx:
                spec = REGISTRY[alias]
                alias_to_idx[alias] = len(palette_list)
                palette_list.append(
                    {
                        "alias": spec.alias,
                        "mc_name": spec.mc_name,
                        "id": spec.block_id,
                        "meta": spec.meta,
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
                )
            return alias_to_idx[alias]

        for (x, y, z), alias in sorted(self.voxels.items()):
            pidx = ensure_palette(alias)
            blocks_compact.append([x - min_x, y - min_y, z - min_z, pidx])

        complex_list: List[Dict[str, Any]] = []
        for (x, y, z), te in sorted(self.tile_entities.items()):
            parts_json = []
            for prim in te.primitives:
                pidx = ensure_palette(prim.material_alias)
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
                    "stage": te.stage,
                    "category": te.category,
                    "mc_name": te.mc_name,
                    "te_id": te.te_id,
                    "label": te.label,
                    "details": list(te.details),
                    "light": te.light,
                    "occludes": te.occludes,
                    "parts": parts_json,
                }
            )

        shifted_cams = {}
        for cname, cam in self.cameras.items():
            shifted_cams[cname] = {
                "pos": [cam["pos"][0] - min_x, cam["pos"][1] - min_y, cam["pos"][2] - min_z],
                "target": [cam["target"][0] - min_x, cam["target"][1] - min_y, cam["target"][2] - min_z],
                "fov": cam.get("fov", 70.0),
            }

        dark_tiles = [
            [x - min_x, y - min_y, z - min_z, lv]
            for (x, y, z, lv) in self.find_dark_interior_tiles()
        ]

        return {
            "name": self.name,
            "dimensions": {
                "width": max_x - min_x + 1,
                "height": max_y - min_y + 1,
                "length": max_z - min_z + 1,
            },
            "origin": [min_x, min_y, min_z],
            "palette": palette_list,
            "voxels": blocks_compact,
            "complex": complex_list,
            "dark_tiles": dark_tiles,
            "cameras": shifted_cams,
            "bom": self.bom("all"),
            "bom_by_stage": self.bom_by_stage(),
            "lint": self.lint(),
        }

    def save_json(self, path: str) -> Dict[str, Any]:
        data = self.to_dict()
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, separators=(",", ":"))
        return data

    def export_schematic(self, path: str, *, stage: str = "all") -> Dict[str, Any]:
        """Export to a 1.7.10 GTNH Schematica .schematic file (EndlessIDs-safe via SchematicaMapping).

        stage:
          - 'all': Stage 1 voxels + all Stage 2A & 2B TileEntities + Entities (best for GTNH RenderBridgeMod).
          - '1' / 'stage1': Stage 1 voxels only (clean structural shell, zero TileEntities).
          - '2a' / 'stage2a': Stage 2A Schematica-printable TileEntities only (same bounding box & origin!).
          - '2' / 'stage2': All Stage 2A + 2B TileEntities only (same bounding box & origin!).
          - 'schematica_safe': Stage 1 voxels + Stage 2A Schematica-printable TileEntities (excludes manual 2B TEs).
        """
        (min_x, min_y, min_z), (max_x, max_y, max_z) = self.bounds()
        width = max_x - min_x + 1
        height = max_y - min_y + 1
        length = max_z - min_z + 1
        size = width * height * length
        block_ids = [0] * size
        metadata = [0] * size
        mapping: Dict[str, int] = {"minecraft:air": 0}
        next_local_id = 200  # Vanilla 1.7.10 IDs end at 175; 200..4095 are safe local IDs remapped via SchematicaMapping

        def alloc_id(mc_name: str, default_id: int = -1) -> int:
            nonlocal next_local_id
            if mc_name not in mapping:
                if mc_name.startswith("minecraft:") and 0 <= default_id <= 199:
                    mapping[mc_name] = default_id
                else:
                    mapping[mc_name] = next_local_id
                    next_local_id += 1
            return mapping[mc_name]

        placed_blocks = 0
        if stage in ("all", "1", "stage1", "schematica_safe"):
            for (x, y, z), alias in self.voxels.items():
                spec = REGISTRY[alias]
                local_id = alloc_id(spec.mc_name, spec.block_id)
                lx, ly, lz = x - min_x, y - min_y, z - min_z
                idx = lx + (ly * length + lz) * width
                block_ids[idx] = local_id
                metadata[idx] = spec.meta
                placed_blocks += 1

        exported_tes: List[Dict[str, Any]] = []
        if stage in ("all", "2", "stage2", "2a", "stage2a", "2b", "stage2b", "schematica_safe"):
            for (x, y, z), te in sorted(self.tile_entities.items()):
                if stage in ("2a", "stage2a", "schematica_safe") and te.stage != "2a":
                    continue
                if stage in ("2b", "stage2b") and te.stage != "2b":
                    continue
                local_id = alloc_id(te.mc_name)
                lx, ly, lz = x - min_x, y - min_y, z - min_z
                idx = lx + (ly * length + lz) * width
                block_ids[idx] = local_id
                metadata[idx] = te.meta
                if te.te_id:
                    exported_tes.append(te.to_schematic_nbt(lx, ly, lz))
                placed_blocks += 1

        exported_ents: List[Dict[str, Any]] = []
        if stage in ("all", "2", "stage2"):
            for ent in self.entities:
                enbt = dict(ent.nbt)
                enbt["id"] = ent.entity_id
                enbt["Pos"] = [ent.pos[0] - min_x, ent.pos[1] - min_y, ent.pos[2] - min_z]
                exported_ents.append(enbt)

        Path(path).parent.mkdir(parents=True, exist_ok=True)
        write_schematic(
            path, width, height, length, block_ids, metadata, mapping,
            tile_entities=exported_tes, entities=exported_ents,
        )
        return {
            "path": path,
            "stage": stage,
            "width": width,
            "height": height,
            "length": length,
            "blocks": placed_blocks,
            "tile_entities": len(exported_tes),
            "entities": len(exported_ents),
            "unique_blocks": len(mapping) - 1,
        }

    def export_two_stage(self, out_dir: str | Path, prefix: Optional[str] = None) -> Dict[str, Any]:
        """Export the full two-stage bundle: JSON + stage1_shell + stage2_detail + full schematics."""
        out = Path(out_dir)
        out.mkdir(parents=True, exist_ok=True)
        name = prefix or self.name
        json_path = str(out / f"{name}.json")
        s1_path = str(out / f"{name}_stage1_shell.schematic")
        s2a_path = str(out / f"{name}_stage2_detail.schematic")
        full_path = str(out / f"{name}_full.schematic")

        self.save_json(json_path)
        s1 = self.export_schematic(s1_path, stage="1")
        s2a = self.export_schematic(s2a_path, stage="2a")
        full = self.export_schematic(full_path, stage="all")
        return {
            "json": json_path,
            "stage1_shell": s1,
            "stage2_detail": s2a,
            "full": full,
        }

    @classmethod
    def from_schematic(cls, path: str, name: Optional[str] = None) -> "Build":
        """Import an existing 1.7.10 .schematic file (including TileEntities) into a Build."""
        raw = read_schematic(path)
        w, h, l = raw["width"], raw["height"], raw["length"]
        ids, metas = raw["block_ids"], raw["metadata"]
        id_to_name = {int(v): str(k) for k, v in raw["mapping"].items()}
        b = cls(name=name or path.rsplit("/", 1)[-1])

        te_by_pos: Dict[Tuple[int, int, int], Dict[str, Any]] = {}
        for te in raw.get("tile_entities", []):
            if "x" in te and "y" in te and "z" in te:
                te_by_pos[(int(te["x"]), int(te["y"]), int(te["z"]))] = te

        for y in range(h):
            for z in range(l):
                for x in range(w):
                    idx = x + (y * l + z) * w
                    bid = ids[idx]
                    if bid == 0:
                        continue
                    mc_name = id_to_name.get(bid)
                    te_nbt = te_by_pos.get((x, y, z))
                    if te_nbt is not None:
                        tid = str(te_nbt.get("id", ""))
                        decoded = None
                        if tid == "savedMultipart":
                            decoded = decode_multipart_nbt(te_nbt)
                        elif tid == "gcewing.shape":
                            decoded = decode_arch_shape_nbt(te_nbt)
                        elif tid.startswith("TileEntityCarpenters"):
                            decoded = decode_carpenter_nbt(te_nbt, mc_name or "CarpentersBlocks:blockCarpentersSlope")
                        if decoded is not None:
                            b.tile_entities[(x, y, z)] = decoded
                            continue
                        # Preserve unknown TE generically
                        clean_nbt = {k: v for k, v in te_nbt.items() if k not in ("id", "x", "y", "z")}
                        b.tile_entities[(x, y, z)] = make_generic_te_placement(
                            mc_name or f"id:{bid}", tid or "unknown", clean_nbt, meta=metas[idx]
                        )
                        continue
                    spec = None
                    if mc_name:
                        try:
                            spec = resolve_block(f"{mc_name}:{metas[idx]}" if metas[idx] else mc_name)
                        except KeyError:
                            spec = None
                    if spec is None:
                        spec = lookup_by_id_meta(bid, metas[idx])
                    if spec is not None:
                        b.voxels[(x, y, z)] = spec.alias
        return b
