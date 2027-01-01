"""Parametric voxel blueprint DSL for decorative Minecraft 1.7.10 / GTNH builds.

Coordinate system (matches Minecraft & Schematica):
  +X = East, +Y = Up, +Z = South
"""

from __future__ import annotations

import json
from collections import Counter, deque
from dataclasses import dataclass
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple

from mc_blocks import BlockSpec, REGISTRY, lookup_by_id_meta, resolve_block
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
    """Parametric 3D voxel blueprint with palette tokens, architectural helpers, linting, and Schematica I/O."""

    def __init__(self, name: str = "unnamed", palette: Optional[Dict[str, str]] = None) -> None:
        self.name = name
        self.palette: Dict[str, str] = dict(palette or {})
        self.voxels: Dict[Tuple[int, int, int], str] = {}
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
    # Symmetry & GTNH zones
    # ------------------------------------------------------------------
    def mirror_x(self, axis_x: float) -> None:
        """Mirror existing blocks across plane X = axis_x (flipping E/W stair facings)."""
        flip_dir = {"e": "w", "w": "e", "n": "n", "s": "s"}
        additions: Dict[Tuple[int, int, int], str] = {}
        for (x, y, z), alias in self.voxels.items():
            mx = int(round(2 * axis_x - x))
            if (mx, y, z) in self.voxels:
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

    def mirror_z(self, axis_z: float) -> None:
        """Mirror existing blocks across plane Z = axis_z (flipping N/S stair facings)."""
        flip_dir = {"n": "s", "s": "n", "e": "e", "w": "w"}
        additions: Dict[Tuple[int, int, int], str] = {}
        for (x, y, z), alias in self.voxels.items():
            mz = int(round(2 * axis_z - z))
            if (x, y, mz) in self.voxels:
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
    # Bounds, BOM, and Linting
    # ------------------------------------------------------------------
    def bounds(self) -> Tuple[Tuple[int, int, int], Tuple[int, int, int]]:
        if not self.voxels:
            return (0, 0, 0), (0, 0, 0)
        xs = [p[0] for p in self.voxels]
        ys = [p[1] for p in self.voxels]
        zs = [p[2] for p in self.voxels]
        return (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))

    def bom(self) -> List[Dict[str, Any]]:
        counts: Counter[str] = Counter()
        for alias in self.voxels.values():
            spec = REGISTRY[alias]
            # Group stair orientations & slab top/bottom into crafting item
            item_name = spec.display_name().replace(" (Top)", "").replace(" (X)", "").replace(" (Y)", "").replace(" (Z)", "")
            counts[item_name] += 1
        out = []
        for item_name, count in counts.most_common():
            stacks, rem = divmod(count, 64)
            out.append({"item": item_name, "count": count, "stacks": stacks, "remainder": rem})
        return out

    def lint(self) -> Dict[str, Any]:
        """Run structural, chunk-alignment, reserved-zone, and interior lighting checks."""
        warnings: List[str] = []
        (min_x, min_y, min_z), (max_x, max_y, max_z) = self.bounds()
        w = max_x - min_x + 1
        h = max_y - min_y + 1
        l = max_z - min_z + 1

        # 1. Reserved zone intrusions & chunk-boundary check for multiblocks
        for z in self.zones:
            intrusions = 0
            for x in range(z.x1, z.x2 + 1):
                for y in range(z.y1, z.y2 + 1):
                    for zz in range(z.z1, z.z2 + 1):
                        if (x, y, zz) in self.voxels:
                            intrusions += 1
            if intrusions > 0:
                warnings.append(f"Zone '{z.name}' has {intrusions} solid block intrusions.")
            if z.multiblock:
                if (z.x1 // 16) != (z.x2 // 16) or (z.z1 // 16) != (z.z2 // 16):
                    warnings.append(f"Multiblock zone '{z.name}' straddles a 16x16 chunk boundary!")

        # 2. Floating block check (block with zero 6-neighbors and above min_y)
        floating = 0
        for x, y, z in self.voxels:
            if y == min_y:
                continue
            has_neighbor = any(
                (x + dx, y + dy, z + dz) in self.voxels
                for dx, dy, dz in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))
            )
            if not has_neighbor:
                floating += 1
        if floating > 0:
            warnings.append(f"Found {floating} completely disconnected floating block(s).")

        # 3. Block-light BFS for interior mob-spawn check (light < 8 on walkable solid blocks under roof)
        light_map: Dict[Tuple[int, int, int], int] = {}
        q: deque[Tuple[int, int, int, int]] = deque()
        for pos, alias in self.voxels.items():
            em = REGISTRY[alias].light
            if em > 0:
                light_map[pos] = em
                q.append((pos[0], pos[1], pos[2], em))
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
                if nb is not None and nb.occludes:
                    continue
                if light_map.get((nx, ny, nz), 0) < nlv:
                    light_map[(nx, ny, nz)] = nlv
                    q.append((nx, ny, nz, nlv))

        dark_spots = 0
        for (x, y, z), alias in self.voxels.items():
            spec = REGISTRY[alias]
            if not spec.occludes:
                continue
            # Walkable: 2 air blocks above, and at least one block somewhere above (interior)
            if (x, y + 1, z) not in self.voxels and (x, y + 2, z) not in self.voxels:
                has_roof = any((x, ry, z) in self.voxels for ry in range(y + 3, max_y + 1))
                if has_roof and light_map.get((x, y + 1, z), 0) < 8:
                    dark_spots += 1
        if dark_spots > 0:
            warnings.append(f"Interior lighting: {dark_spots} roofed floor tile(s) have block-light < 8 (mob spawn risk).")

        return {
            "name": self.name,
            "dimensions": {"width_x": w, "height_y": h, "length_z": l},
            "bounds": {"min": [min_x, min_y, min_z], "max": [max_x, max_y, max_z]},
            "total_blocks": len(self.voxels),
            "chunks_spanned": [((max_x // 16) - (min_x // 16) + 1), ((max_z // 16) - (min_z // 16) + 1)],
            "dark_interior_tiles": dark_spots,
            "warnings": warnings,
        }

    # ------------------------------------------------------------------
    # Serialization: JSON & GTNH 1.7.10 .schematic
    # ------------------------------------------------------------------
    def to_dict(self) -> Dict[str, Any]:
        (min_x, min_y, min_z), (max_x, max_y, max_z) = self.bounds()
        palette_list: List[Dict[str, Any]] = []
        alias_to_idx: Dict[str, int] = {}
        blocks_compact: List[List[int]] = []

        for (x, y, z), alias in sorted(self.voxels.items()):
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
            blocks_compact.append([x - min_x, y - min_y, z - min_z, alias_to_idx[alias]])

        shifted_cams = {}
        for cname, cam in self.cameras.items():
            shifted_cams[cname] = {
                "pos": [cam["pos"][0] - min_x, cam["pos"][1] - min_y, cam["pos"][2] - min_z],
                "target": [cam["target"][0] - min_x, cam["target"][1] - min_y, cam["target"][2] - min_z],
                "fov": cam.get("fov", 70.0),
            }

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
            "cameras": shifted_cams,
            "bom": self.bom(),
            "lint": self.lint(),
        }

    def save_json(self, path: str) -> Dict[str, Any]:
        data = self.to_dict()
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, separators=(",", ":"))
        return data

    def export_schematic(self, path: str) -> Dict[str, Any]:
        """Export to a 1.7.10 GTNH Schematica .schematic file (EndlessIDs-safe via SchematicaMapping)."""
        (min_x, min_y, min_z), (max_x, max_y, max_z) = self.bounds()
        width = max_x - min_x + 1
        height = max_y - min_y + 1
        length = max_z - min_z + 1
        size = width * height * length
        block_ids = [0] * size
        metadata = [0] * size
        mapping: Dict[str, int] = {"minecraft:air": 0}
        next_local_id = 200  # Vanilla 1.7.10 IDs end at 175; 200..4095 are safe local IDs remapped via SchematicaMapping

        for (x, y, z), alias in self.voxels.items():
            spec = REGISTRY[alias]
            if spec.mc_name not in mapping:
                if spec.mc_name.startswith("minecraft:") and 0 <= spec.block_id <= 199:
                    mapping[spec.mc_name] = spec.block_id
                else:
                    mapping[spec.mc_name] = next_local_id
                    next_local_id += 1
            local_id = mapping[spec.mc_name]
            lx, ly, lz = x - min_x, y - min_y, z - min_z
            idx = lx + (ly * length + lz) * width
            block_ids[idx] = local_id
            metadata[idx] = spec.meta

        write_schematic(path, width, height, length, block_ids, metadata, mapping)
        return {"path": path, "width": width, "height": height, "length": length, "blocks": len(self.voxels), "unique_blocks": len(mapping) - 1}

    @classmethod
    def from_schematic(cls, path: str, name: Optional[str] = None) -> "Build":
        """Import an existing 1.7.10 .schematic file into a Build."""
        raw = read_schematic(path)
        w, h, l = raw["width"], raw["height"], raw["length"]
        ids, metas = raw["block_ids"], raw["metadata"]
        b = cls(name=name or path.rsplit("/", 1)[-1])
        for y in range(h):
            for z in range(l):
                for x in range(w):
                    idx = x + (y * l + z) * w
                    bid = ids[idx]
                    if bid == 0:
                        continue
                    spec = lookup_by_id_meta(bid, metas[idx])
                    if spec is not None:
                        b.voxels[(x, y, z)] = spec.alias
        return b
