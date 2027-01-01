"""Organic landscaping: spline roads, cascading waterfalls, and formal gardens.

Brings exteriors and courtyards to life around any architectural build:
  - build_spline_road: Catmull-Rom spline cobblestone/slab road draped over
    a HeightField with feathered gravel edges, stone curbs, and roadside
    lantern posts.
  - build_waterfall: carves a natural stream & plunging waterfall off a cliff
    or floating island into a ringed plunge pool with misty white-glass spray
    and mossy boulders.
  - build_tiered_fountain: ornate multi-tier marble/stone courtyard fountain
    with water jets and glowing basin.
  - build_formal_garden: hedged parterre courtyard with gravel paths, corner
    lanterns, trellised arbor, and central fountain or statue plinth.
  - scatter_boulders_and_foliage: natural mossy rock outcrops and shrub/bush
    clusters that respect keep-out footprints.
"""

from __future__ import annotations

import math
from typing import Iterable, List, Optional, Sequence, Set, Tuple

from mc_blocks import REGISTRY
from mc_dsl import Build
from mc_terrain import HeightField


def _pick(preferred: str, fallback: str) -> str:
    return preferred if preferred in REGISTRY else fallback


def _hash2(ix: int, iz: int, seed: int = 0) -> float:
    n = (ix * 374761393 + iz * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    n = n ^ (n >> 16)
    return (n & 0x7FFFFFFF) / 0x7FFFFFFF


def _catmull_rom(
    p0: Tuple[float, float],
    p1: Tuple[float, float],
    p2: Tuple[float, float],
    p3: Tuple[float, float],
    t: float,
) -> Tuple[float, float]:
    t2 = t * t
    t3 = t2 * t
    x = 0.5 * (
        (2.0 * p1[0])
        + (-p0[0] + p2[0]) * t
        + (2.0 * p0[0] - 5.0 * p1[0] + 4.0 * p2[0] - p3[0]) * t2
        + (-p0[0] + 3.0 * p1[0] - 3.0 * p2[0] + p3[0]) * t3
    )
    z = 0.5 * (
        (2.0 * p1[1])
        + (-p0[1] + p2[1]) * t
        + (2.0 * p0[1] - 5.0 * p1[1] + 4.0 * p2[1] - p3[1]) * t2
        + (-p0[1] + 3.0 * p1[1] - 3.0 * p2[1] + p3[1]) * t3
    )
    return x, z


def sample_spline_xz(
    waypoints: Sequence[Tuple[float, float]],
    samples_per_segment: int = 16,
) -> List[Tuple[float, float]]:
    """Sample a smooth Catmull-Rom spline through 2D (x, z) waypoints."""
    if len(waypoints) < 2:
        return list(waypoints)
    pts = [waypoints[0]] + list(waypoints) + [waypoints[-1]]
    out: List[Tuple[float, float]] = []
    for i in range(1, len(pts) - 2):
        for s in range(samples_per_segment):
            t = s / samples_per_segment
            out.append(_catmull_rom(pts[i - 1], pts[i], pts[i + 1], pts[i + 2], t))
    out.append(waypoints[-1])
    return out


# ---------------------------------------------------------------------------
# Terrain-Hugging Spline Roads & Paths
# ---------------------------------------------------------------------------

def build_spline_road(
    build: Build,
    hf: HeightField,
    waypoints: Sequence[Tuple[float, float]],
    *,
    width: float = 3.2,
    core_blocks: Sequence[str] = ("cobblestone", "stone_brick", "gravel"),
    edge_block: str = "mossy_cobblestone",
    lantern_spacing: int = 10,
    post_block: str = "cobblestone_wall",
    lamp_block: str = "lantern",
    seed: int = 11,
) -> Set[Tuple[int, int]]:
    """Drape a meandering cobblestone & gravel road across a HeightField.

    Returns the set of (x, z) cells occupied by the road (useful as a keep-out
    mask for boulder/foliage scatter).
    """
    samples = sample_spline_xz(waypoints, samples_per_segment=18)
    cores = [_pick(b, "cobblestone") for b in core_blocks]
    edge_blk = _pick(edge_block, "gravel")
    post_blk = _pick(post_block, "oak_fence")
    lamp_blk = _pick(lamp_block, "glowstone")

    half_w = width * 0.5
    road_cells: Set[Tuple[int, int]] = set()
    lamp_dist = 0.0
    prev_pt = samples[0]

    for idx, (sx, sz) in enumerate(samples):
        step_len = math.hypot(sx - prev_pt[0], sz - prev_pt[1])
        lamp_dist += step_len

        r_int = int(math.ceil(half_w + 1.0))
        ix0, iz0 = int(round(sx)), int(round(sz))
        for dx in range(-r_int, r_int + 1):
            for dz in range(-r_int, r_int + 1):
                x, z = ix0 + dx, iz0 + dz
                if (x, z) not in hf.heights:
                    continue
                d = math.hypot(x - sx, z - sz)
                if d <= half_w + 0.35:
                    y = hf.at(x, z)
                    h_v = _hash2(x, z, seed)
                    if d > half_w - 0.55 and h_v < 0.6:
                        blk = edge_blk
                    else:
                        blk = cores[int(h_v * len(cores)) % len(cores)]
                    build.set(x, y, z, blk)
                    # Clear grass/foliage 1-2 blocks directly above road
                    for cy in (y + 1, y + 2):
                        if build.get(x, cy, z) is not None:
                            build.clear(x, cy, z, x, cy, z)
                    road_cells.add((x, z))

        # Place alternating roadside lantern posts
        if lamp_dist >= lantern_spacing and idx + 1 < len(samples):
            lamp_dist = 0.0
            nx = samples[idx + 1][0] - sx
            nz = samples[idx + 1][1] - sz
            nl = math.hypot(nx, nz)
            if nl > 1e-4:
                rx, rz = -nz / nl, nx / nl
                side = 1.0 if (idx % 2 == 0) else -1.0
                lx = int(round(sx + rx * side * (half_w + 1.2)))
                lz = int(round(sz + rz * side * (half_w + 1.2)))
                if (lx, lz) in hf.heights:
                    ly = hf.at(lx, lz)
                    build.set(lx, ly + 1, lz, post_blk)
                    build.set(lx, ly + 2, lz, post_blk)
                    build.set(lx, ly + 3, lz, lamp_blk)

        prev_pt = (sx, sz)

    return road_cells


# ---------------------------------------------------------------------------
# Cascading Waterfalls & Plunge Pools
# ---------------------------------------------------------------------------

def build_waterfall(
    build: Build,
    top_pos: Tuple[int, int, int],
    pool_y: int,
    *,
    outward_dir: Tuple[int, int] = (0, 1),
    width: int = 3,
    pool_radius: int = 4,
    water_block: str = "light_blue_stained_glass",
    deep_water_block: str = "blue_stained_glass",
    mist_block: str = "white_stained_glass",
    rock_block: str = "mossy_cobblestone",
    seed: int = 19,
) -> int:
    """Create a plunging waterfall curtain with a ringed mossy plunge pool and mist spray."""
    tx, ty, tz = top_pos
    dx, dz = outward_dir
    # Perpendicular horizontal axis
    rx, rz = -dz, dx
    w_blk = _pick(water_block, "glass")
    dw_blk = _pick(deep_water_block, "glass")
    m_blk = _pick(mist_block, "white_stained_glass")
    r_blk = _pick(rock_block, "cobblestone")
    half_w = width // 2
    placed = 0

    # Short upper chute leading to the lip
    for back in range(-2, 1):
        for w in range(-half_w, half_w + 1):
            bx = tx + dx * back + rx * w
            bz = tz + dz * back + rz * w
            build.set(bx, ty, bz, w_blk)
            build.set(bx, ty - 1, bz, r_blk)
            placed += 2

    # Falling water curtain stepping slightly outward as it drops
    drop = max(1, ty - pool_y)
    for step in range(drop + 1):
        y = ty - step
        out = 1 + (1 if step > drop * 0.45 else 0)
        for w in range(-half_w, half_w + 1):
            bx = tx + dx * out + rx * w
            bz = tz + dz * out + rz * w
            blk = dw_blk if (w == 0 and step % 2 == 0) else w_blk
            build.set(bx, y, bz, blk)
            placed += 1

    # Plunge pool basin at pool_y
    px = tx + dx * (pool_radius // 2 + 2)
    pz = tz + dz * (pool_radius // 2 + 2)
    for ox in range(-pool_radius - 1, pool_radius + 2):
        for oz in range(-pool_radius - 1, pool_radius + 2):
            dist = math.hypot(ox, oz)
            if dist > pool_radius + 1.1:
                continue
            bx, bz = px + ox, pz + oz
            if dist >= pool_radius - 0.3:
                # Mossy boulder rim
                build.set(bx, pool_y, bz, r_blk if _hash2(bx, bz, seed) < 0.7 else "stone")
                if _hash2(bx, bz, seed + 5) < 0.28:
                    build.set(bx, pool_y + 1, bz, r_blk)
                    placed += 1
                placed += 1
            else:
                build.set(bx, pool_y - 1, bz, "gravel" if dist < pool_radius * 0.5 else "stone")
                build.set(bx, pool_y, bz, dw_blk if dist < pool_radius * 0.55 else w_blk)
                placed += 2

    # Floating mist spray right where the waterfall hits the pool
    hit_x, hit_z = tx + dx * 2, tz + dz * 2
    for ox in range(-half_w - 1, half_w + 2):
        for oz in range(-1, 2):
            if _hash2(hit_x + ox, hit_z + oz, seed + 31) < 0.55:
                build.set(hit_x + ox, pool_y + 1, hit_z + oz, m_blk)
                placed += 1

    return placed


# ---------------------------------------------------------------------------
# Formal Courtyard Gardens & Tiered Fountains
# ---------------------------------------------------------------------------

def build_tiered_fountain(
    build: Build,
    cx: int,
    y: int,
    cz: int,
    *,
    radius: int = 4,
    stone_block: str = "chisel_marble",
    trim_block: str = "chiseled_stone_brick",
    water_block: str = "light_blue_stained_glass",
    glow_block: str = "botania_sea_lamp",
) -> int:
    """Build an ornate multi-tier courtyard fountain."""
    st = _pick(stone_block, "quartz_block")
    tr = _pick(trim_block, "stone_brick")
    wt = _pick(water_block, "glass")
    gl = _pick(glow_block, "glowstone")
    placed = 0

    # Outer octagonal basin
    for dx in range(-radius, radius + 1):
        for dz in range(-radius, radius + 1):
            dist = math.hypot(dx, dz)
            if dist > radius + 0.35:
                continue
            bx, bz = cx + dx, cz + dz
            if dist >= radius - 0.65:
                build.set(bx, y, bz, tr)
                build.set(bx, y + 1, bz, st)
                placed += 2
            else:
                build.set(bx, y, bz, gl if dist < 1.5 else st)
                build.set(bx, y + 1, bz, wt)
                placed += 2

    # Central sculpted pedestal & upper bowl
    for dy in range(1, 6):
        build.set(cx, y + dy, cz, tr if dy in (1, 3, 5) else st)
        placed += 1
    for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        build.set(cx + dx, y + 3, cz + dz, st)
        build.set(cx + dx, y + 4, cz + dz, wt)
        build.set(cx + dx, y + 2, cz + dz, wt)
        placed += 3
    build.set(cx, y + 6, cz, wt)
    placed += 1

    return placed


def build_formal_garden(
    build: Build,
    x0: int,
    y: int,
    z0: int,
    x1: int,
    z1: int,
    *,
    path_block: str = "gravel",
    curb_block: str = "stone_brick",
    hedge_block: str = "spruce_leaves",
    fountain: bool = True,
    lantern_block: str = "lantern",
) -> int:
    """Create a symmetrical hedged parterre garden with gravel walkways and optional fountain."""
    path = _pick(path_block, "gravel")
    curb = _pick(curb_block, "stone_brick")
    hedge = _pick(hedge_block, "oak_leaves")
    lamp = _pick(lantern_block, "glowstone")
    cx, cz = (x0 + x1) // 2, (z0 + z1) // 2
    placed = 0

    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            on_cross_path = abs(x - cx) <= 1 or abs(z - cz) <= 1
            on_outer_ring = x in (x0, x1) or z in (z0, z1)
            on_hedge_ring = (
                (x in (x0 + 1, x1 - 1) or z in (z0 + 1, z1 - 1))
                and not on_cross_path
            )
            if on_outer_ring:
                build.set(x, y, z, curb)
                placed += 1
            elif on_cross_path:
                build.set(x, y, z, path)
                placed += 1
            else:
                build.set(x, y, z, "grass")
                placed += 1
                if on_hedge_ring:
                    build.set(x, y + 1, z, hedge)
                    build.set(x, y + 2, z, hedge)
                    placed += 2

    # Corner lamp pillars
    for lx in (x0, x1):
        for lz in (z0, z1):
            build.set(lx, y + 1, lz, curb)
            build.set(lx, y + 2, lz, _pick("cobblestone_wall", curb))
            build.set(lx, y + 3, lz, lamp)
            placed += 3

    # Central tiered fountain if garden is large enough
    if fountain and min(x1 - x0, z1 - z0) >= 10:
        placed += build_tiered_fountain(build, cx, y, cz, radius=3)

    return placed


def scatter_boulders_and_foliage(
    build: Build,
    hf: HeightField,
    *,
    keepout: Optional[Set[Tuple[int, int]]] = None,
    boulder_density: float = 0.015,
    shrub_density: float = 0.03,
    leaf_block: str = "oak_leaves",
    seed: int = 77,
) -> int:
    """Scatter natural mossy boulders and low foliage shrubs across gentle terrain slopes."""
    avoid = keepout or set()
    leaf = _pick(leaf_block, "oak_leaves")
    placed = 0

    for (x, z), y in hf.heights.items():
        if (x, z) in avoid or hf.slope(x, z) >= 2.0:
            continue
        if build.voxels.get((x, y, z)) != "grass":
            continue
        r = _hash2(x, z, seed)
        if r < boulder_density:
            # 2-4 block mossy rock outcrop
            build.set(x, y + 1, z, "mossy_cobblestone")
            placed += 1
            for dx, dz in ((1, 0), (0, 1)):
                if (x + dx, z + dz) not in avoid and _hash2(x + dx, z + dz, seed + 3) < 0.65:
                    build.set(x + dx, hf.at(x + dx, z + dz) + 1, z + dz, "cobblestone")
                    placed += 1
        elif r < boulder_density + shrub_density:
            build.set(x, y + 1, z, leaf)
            placed += 1
            if _hash2(x, z, seed + 9) < 0.45:
                build.set(x, y + 2, z, leaf)
                placed += 1

    return placed
