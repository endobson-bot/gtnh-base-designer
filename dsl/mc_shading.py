"""Baked ambient occlusion, directional shading, and rain-runoff weathering.

Implements the signature texturing technique of master Minecraft builders:
  1. Per-voxel hemispherical sky Ambient Occlusion (AO) + directional sun
     exposure computed directly from the 3D voxel occupancy field.
  2. Tonal ramp remapping: shifts exposed masonry/timber blocks along an
     ordered dark -> mid -> light material ramp (custom or CIELAB-solved)
     so under-eave crevices, arch soffits, and wall-to-ground joints darken
     naturally while sunlit upper ridges brighten.
  3. Rain-runoff weathering: traces water dripping downward from overhanging
     ledges, eaves, and windowsills to place natural vertical moss and
     cracked-brick streaks rather than uniform random noise.
"""

from __future__ import annotations

import math
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

from mc_blocks import REGISTRY
from mc_dsl import Build


def _hash3(x: int, y: int, z: int, seed: int = 0) -> float:
    n = (x * 374761393 + y * 668265263 + z * 2147483647 + seed * 1442695041) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    n = n ^ (n >> 16)
    return (n & 0x7FFFFFFF) / 0x7FFFFFFF


# Built-in curated tonal ramps (darkest -> lightest)
TONAL_RAMPS: Dict[str, Tuple[str, ...]] = {
    "stone": (
        "cobbled_deepslate",
        "deepslate_bricks",
        "cobblestone",
        "stone_brick",
        "stone",
        "chisel_limestone_brick",
        "chisel_marble",
    ),
    "gray_stone": (
        "deepslate_bricks",
        "tuff_bricks",
        "cracked_stone_brick",
        "stone_brick",
        "stone",
        "chisel_limestone",
    ),
    "warm_sandstone": (
        "brown_stained_clay",
        "sandstone",
        "smooth_sandstone",
        "chisel_limestone",
        "chisel_marble",
    ),
    "dark_wood": (
        "dark_oak_planks",
        "spruce_planks",
        "oak_planks",
        "birch_planks",
    ),
    "arcane": (
        "chisel_voidstone_brick",
        "deepslate_bricks",
        "chisel_arcane",
        "stone_brick",
        "chisel_marble",
    ),
}

# Precomputed 14-ray upper-hemisphere sample directions for fast sky AO
_HEMI_RAYS: Tuple[Tuple[float, float, float], ...] = (
    (0.0, 1.0, 0.0),
    (0.55, 0.83, 0.0),
    (-0.55, 0.83, 0.0),
    (0.0, 0.83, 0.55),
    (0.0, 0.83, -0.55),
    (0.42, 0.80, 0.42),
    (-0.42, 0.80, 0.42),
    (0.42, 0.80, -0.42),
    (-0.42, 0.80, -0.42),
    (0.86, 0.50, 0.0),
    (-0.86, 0.50, 0.0),
    (0.0, 0.50, 0.86),
    (0.0, 0.50, -0.86),
    (0.60, 0.52, 0.60),
)


def _is_occluder(block_name: Optional[str]) -> bool:
    """Return True if a block casts meaningful ambient occlusion."""
    if block_name is None:
        return False
    if any(w in block_name for w in ("glass", "pane", "torch", "lantern", "carpet", "chain", "bars", "fence", "flower")):
        return False
    return True


def _is_surface_voxel(voxels: Dict[Tuple[int, int, int], str], x: int, y: int, z: int) -> bool:
    """Return True if voxel has at least one non-occluding 6-neighbor (exposed to view)."""
    for dx, dy, dz in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
        if not _is_occluder(voxels.get((x + dx, y + dy, z + dz))):
            return True
    return False


def compute_voxel_ao(
    build: Build,
    coords: Optional[Iterable[Tuple[int, int, int]]] = None,
    max_dist: int = 5,
    sun_dir: Tuple[float, float, float] = (0.55, 0.72, 0.42),
    sun_weight: float = 0.28,
) -> Dict[Tuple[int, int, int], float]:
    """Compute combined sky Ambient Occlusion + directional sun exposure in [0.0, 1.0].

    0.0 = deeply occluded crevice / under-eave shadow
    1.0 = fully open sunlit crest
    """
    voxels = build.voxels
    sl = math.hypot(*sun_dir)
    sx, sy, sz = (sun_dir[0] / sl, sun_dir[1] / sl, sun_dir[2] / sl) if sl > 1e-6 else (0.5, 0.7, 0.5)

    target_coords = list(coords) if coords is not None else [
        pos for pos in voxels.keys() if _is_surface_voxel(voxels, *pos)
    ]

    result: Dict[Tuple[int, int, int], float] = {}
    for (x, y, z) in target_coords:
        # 1. Estimate outward surface normal from empty 6-neighbors
        nx, ny, nz = 0.0, 0.0, 0.0
        for dx, dy, dz in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
            if not _is_occluder(voxels.get((x + dx, y + dy, z + dz))):
                nx += dx
                ny += dy
                nz += dz
        nl = math.hypot(nx, ny, nz)
        if nl > 1e-6:
            nx, ny, nz = nx / nl, ny / nl, nz / nl
        else:
            nx, ny, nz = 0.0, 1.0, 0.0

        # Start rays slightly offset along the exposed normal so the voxel doesn't self-hit
        ox = x + nx * 0.65
        oy = y + ny * 0.65
        oz = z + nz * 0.65

        # 2. Cast hemisphere AO rays
        open_rays = 0.0
        for (rx, ry, rz) in _HEMI_RAYS:
            hit = False
            for step in range(1, max_dist + 1):
                px = int(round(ox + rx * step))
                py = int(round(oy + ry * step))
                pz = int(round(oz + rz * step))
                if (px, py, pz) != (x, y, z) and _is_occluder(voxels.get((px, py, pz))):
                    hit = True
                    break
            if not hit:
                open_rays += 1.0
        ao = open_rays / len(_HEMI_RAYS)

        # Ground-contact / inward-corner darkening bonus (checks 8 horizontal neighbors at y and y+1)
        solid_adj = 0
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                if dx == 0 and dz == 0:
                    continue
                if _is_occluder(voxels.get((x + dx, y, z + dz))):
                    solid_adj += 1
        crevice_penalty = max(0.0, (solid_adj - 3) / 5.0) * 0.22
        if _is_occluder(voxels.get((x, y - 1, z))) and not _is_occluder(voxels.get((x + int(round(nx)), y, z + int(round(nz))))):
            # Ground-line contact shadow if adjacent horizontal ground is also solid
            if _is_occluder(voxels.get((x + int(round(nx)), y - 1, z + int(round(nz))))):
                crevice_penalty += 0.14

        # 3. Directional sun dot product + short sun-shadow ray
        ndotl = max(0.0, nx * sx + ny * sy + nz * sz)
        sun_vis = 1.0
        if ndotl > 0.05:
            for step in range(1, max_dist + 2):
                px = int(round(ox + sx * step))
                py = int(round(oy + sy * step))
                pz = int(round(oz + sz * step))
                if (px, py, pz) != (x, y, z) and _is_occluder(voxels.get((px, py, pz))):
                    sun_vis = 0.0
                    break
        sun_term = ndotl * sun_vis

        val = (1.0 - sun_weight) * ao + sun_weight * sun_term - crevice_penalty
        result[(x, y, z)] = max(0.0, min(1.0, val))

    return result


def bake_ao_shading(
    build: Build,
    target_materials: Set[str] | Sequence[str],
    ramp: Sequence[str] | str = "gray_stone",
    *,
    max_dist: int = 5,
    sun_dir: Tuple[float, float, float] = (0.55, 0.72, 0.42),
    sun_weight: float = 0.28,
    dither: float = 0.12,
    height_lift: float = 0.15,
    seed: int = 17,
) -> int:
    """Remap exposed voxels matching `target_materials` along a dark->light tonal ramp.

    Parameters:
      - target_materials: block names eligible for tonal shading (leaves trim,
        windows, stairs, roofs untouched unless explicitly listed).
      - ramp: list of block names ordered darkest -> lightest, or a key in TONAL_RAMPS.
      - dither: subtle deterministic jitter so tonal bands blend organically.
      - height_lift: gently brightens upper courses vs. lower foundation courses.
    """
    if isinstance(ramp, str):
        ramp_list = list(TONAL_RAMPS.get(ramp, TONAL_RAMPS["gray_stone"]))
    else:
        ramp_list = list(ramp)
    ramp_list = [b for b in ramp_list if b in REGISTRY]
    if len(ramp_list) < 2:
        return 0

    targets = set(target_materials)
    eligible = [
        pos for pos, blk in build.voxels.items()
        if blk in targets and _is_surface_voxel(build.voxels, *pos)
    ]
    if not eligible:
        return 0

    ys = [p[1] for p in eligible]
    min_y, max_y = min(ys), max(ys)
    span_y = max(1, max_y - min_y)

    ao_map = compute_voxel_ao(build, coords=eligible, max_dist=max_dist, sun_dir=sun_dir, sun_weight=sun_weight)
    changed = 0
    n_ramp = len(ramp_list)

    for (x, y, z), score in ao_map.items():
        h_norm = (y - min_y) / span_y
        jitter = (_hash3(x, y, z, seed) - 0.5) * 2.0 * dither
        t = score * (1.0 - height_lift) + h_norm * height_lift + jitter
        t = max(0.0, min(1.0, t))
        idx = min(n_ramp - 1, int(round(t * (n_ramp - 1))))
        new_blk = ramp_list[idx]
        if build.voxels.get((x, y, z)) != new_blk:
            build.set(x, y, z, new_blk)
            changed += 1

    return changed


def apply_rain_weathering(
    build: Build,
    target_materials: Set[str] | Sequence[str] = ("stone_brick", "cobblestone", "stone"),
    *,
    moss_block: str = "mossy_stone_brick",
    cracked_block: str = "cracked_stone_brick",
    streak_chance: float = 0.35,
    max_streak_len: int = 5,
    seed: int = 42,
) -> int:
    """Simulate rainwater dripping downward from ledges, sills, and eaves.

    Finds exposed horizontal ledges (solid block with air above and air beside)
    and traces downward streaks of moss & cracked stone along vertical walls.
    """
    targets = set(target_materials)
    moss_blk = moss_block if moss_block in REGISTRY else "mossy_cobblestone"
    crack_blk = cracked_block if cracked_block in REGISTRY else "cobblestone"
    voxels = build.voxels

    # Find drip origins: blocks directly beneath a ledge or exposed top edge
    drip_starts: List[Tuple[int, int, int]] = []
    for (x, y, z), blk in voxels.items():
        if blk not in targets:
            continue
        # Top of a wall/ledge or block directly under an overhanging eave
        above_air = not _is_occluder(voxels.get((x, y + 1, z)))
        overhang_above = any(
            _is_occluder(voxels.get((x + dx, y + 1, z + dz)))
            and not _is_occluder(voxels.get((x + dx, y, z + dz)))
            for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))
        )
        if above_air or overhang_above:
            if _hash3(x, y, z, seed) < streak_chance:
                drip_starts.append((x, y, z))

    changed = 0
    for (x, y, z) in drip_starts:
        streak_len = 1 + int(_hash3(x, y, z, seed + 13) * max_streak_len)
        for dy in range(streak_len):
            cy = y - dy
            cur = voxels.get((x, cy, z))
            if cur not in targets:
                break
            if not _is_surface_voxel(voxels, x, cy, z):
                break
            # Moss stronger near the top of the drip, cracked stone lower down
            r = _hash3(x, cy, z, seed + 29)
            if dy == 0 or r < 0.58 - dy * 0.08:
                build.set(x, cy, z, moss_blk)
            else:
                build.set(x, cy, z, crack_blk)
            changed += 1

    return changed
