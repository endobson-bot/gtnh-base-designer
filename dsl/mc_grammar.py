"""Architectural Split Grammars (CGA-style), L-Systems, and Wave Function Collapse (WFC) for GTNH builds.

Provides:
1. CGA Split Grammar (`BandRule`, `build_facade`, `wrap_building_facades`):
   Subdivides any wall footprint into vertical bands (plinth, stories, cornice, parapet)
   and balanced repeating horizontal bays (corner piers, pilasters, recessed windows, portals).
2. L-Systems & Organic Decor (`grow_tree`, `grow_crystal_cluster`, `drape_vines`):
   Procedural gnarled Greatwood/Silverwood/Spruce trees, Thaumcraft crystal spires, and hanging vines.
3. Wave Function Collapse (`WfcTile`, `solve_wfc_grid`, `stamp_wfc_layout`):
   Constraint-propagating modular tile solver with auto-rotation & backtracking for connected
   multi-chunk hallways, cloisters, factory floors, and courtyards.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Set, Tuple

from mc_dsl import Build


# ---------------------------------------------------------------------------
# 1. CGA-Style Architectural Facade Split Grammar
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class BandRule:
    """Vertical facade band definition: fixed height (int > 0) or proportional weight (height=0)."""

    kind: str  # "plinth" | "story" | "band" | "cornice" | "parapet"
    height: int = 0  # 0 => flexible proportional fill
    weight: float = 1.0
    material: str = "@wall"
    trim: str = "@trim"
    glass: str = "@glass"
    bay_width: int = 4  # target repeating bay width for "story" bands


DEFAULT_GOTHIC_BANDS: Tuple[BandRule, ...] = (
    BandRule("plinth", height=2, material="@foundation", trim="@trim"),
    BandRule("story", height=0, weight=1.0, material="@wall", trim="@frame", glass="@glass", bay_width=4),
    BandRule("cornice", height=1, material="@frame", trim="@accent"),
    BandRule("parapet", height=1, material="@trim", trim="@frame"),
)


def _allocate_bands(total_h: int, bands: Sequence[BandRule]) -> List[Tuple[BandRule, int, int]]:
    fixed_sum = sum(r.height for r in bands if r.height > 0)
    flex_rules = [r for r in bands if r.height <= 0]
    rem = max(0, total_h - fixed_sum)
    total_w = sum(max(0.1, r.weight) for r in flex_rules) or 1.0

    heights: List[int] = []
    used_flex = 0
    for idx, r in enumerate(bands):
        if r.height > 0:
            heights.append(r.height)
        else:
            is_last_flex = all(x.height > 0 for x in bands[idx + 1 :])
            if is_last_flex:
                h = max(1, rem - used_flex)
            else:
                h = max(1, int(round(rem * (max(0.1, r.weight) / total_w))))
                used_flex += h
            heights.append(h)

    out: List[Tuple[BandRule, int, int]] = []
    cur = 0
    for r, h in zip(bands, heights):
        if cur >= total_h:
            break
        end = min(total_h, cur + h)
        out.append((r, cur, end - 1))
        cur = end
    return out


def build_facade(
    b: Build,
    a1: int,
    a2: int,
    y1: int,
    y2: int,
    fixed_coord: int,
    *,
    axis: str = "x",
    outward: int = 1,  # +1 or -1 perpendicular to facade
    bands: Sequence[BandRule] = DEFAULT_GOTHIC_BANDS,
    corner_pier: str = "@frame",
    portal_width: int = 0,
    with_stage2: bool = True,
) -> None:
    """Apply a CGA split grammar to a facade spanning a1..a2 along `axis` ('x' or 'z') and y1..y2.

    Builds in 3 depth layers:
      - Outer (+outward): corner piers, pilasters, cornice overhang, parapet merlons
      - Mid (0): primary wall masonry & plinth
      - Recessed (-outward): glazed window panes
    """
    lo, hi = min(a1, a2), max(a1, a2)
    ya, yb = min(y1, y2), max(y1, y2)
    span = hi - lo + 1
    total_h = yb - ya + 1
    if span < 3 or total_h < 2:
        return

    def put(a: int, y: int, depth: int, mat: Optional[str]) -> None:
        fc = fixed_coord + depth * outward
        x, z = (a, fc) if axis == "x" else (fc, a)
        b.set(x, y, z, mat)

    def put_micro_strip(a: int, y: int, depth: int, mat: str) -> None:
        fc = fixed_coord + depth * outward
        x, z = (a, fc) if axis == "x" else (fc, a)
        # Edge closest to the wall from the outward side
        if axis == "x":
            edge = "top_n" if outward > 0 else "top_s"
        else:
            edge = "top_w" if outward > 0 else "top_e"
        b.micro_strip(x, y, z, edge, mat, thickness=1)

    alloc = _allocate_bands(total_h, bands)
    mid_a = (lo + hi) * 0.5
    half_portal = portal_width * 0.5

    for rule, ry0, ry1 in alloc:
        y_lo, y_hi = ya + ry0, ya + ry1
        if rule.kind == "plinth":
            for a in range(lo, hi + 1):
                for y in range(y_lo, y_hi + 1):
                    if portal_width > 0 and abs(a - mid_a) < half_portal:
                        continue
                    put(a, y, 0, rule.material)
                    if y == y_lo:
                        put(a, y, 1, rule.trim if a in (lo, hi) else rule.material)
        elif rule.kind == "band":
            for a in range(lo, hi + 1):
                for y in range(y_lo, y_hi + 1):
                    put(a, y, 0, rule.material)
                    put(a, y, 1, rule.trim)
        elif rule.kind == "cornice":
            for a in range(lo, hi + 1):
                for y in range(y_lo, y_hi + 1):
                    put(a, y, 0, rule.material)
                    put(a, y, 1, rule.material)
                    if with_stage2 and a not in (lo, hi):
                        put_micro_strip(a, y - 1, 1, rule.trim)
        elif rule.kind == "parapet":
            for a in range(lo, hi + 1):
                for y in range(y_lo, y_hi + 1):
                    # Battlement / crenelated rhythm: solid corners + alternating merlons
                    if a in (lo, hi) or ((a - lo) % 2 == 0):
                        put(a, y, 1, rule.material)
        else:
            # "story": split interior span into balanced repeating bays
            inner = max(1, span - 2)
            n_bays = max(1, round(inner / max(3, rule.bay_width)))
            pilaster_positions: Set[int] = {lo, hi}
            for bi in range(1, n_bays):
                pilaster_positions.add(lo + int(round(bi * (span - 1) / n_bays)))

            for a in range(lo, hi + 1):
                is_pier = a in pilaster_positions
                in_portal = portal_width > 0 and abs(a - mid_a) < half_portal
                for y in range(y_lo, y_hi + 1):
                    if in_portal and y <= y_hi - 1:
                        put(a, y, 0, None)
                        continue
                    if is_pier:
                        put(a, y, 0, corner_pier)
                        put(a, y, 1, corner_pier if a in (lo, hi) else rule.trim)
                    elif y == y_lo or y == y_hi:
                        put(a, y, 0, rule.material)
                    else:
                        # Recessed glazing inside each bay
                        put(a, y, 0, rule.glass)


def wrap_building_facades(
    b: Build,
    x1: int,
    z1: int,
    x2: int,
    z2: int,
    y1: int,
    y2: int,
    *,
    bands: Sequence[BandRule] = DEFAULT_GOTHIC_BANDS,
    corner_pier: str = "@frame",
    portal_side: str = "s",
    portal_width: int = 4,
    with_stage2: bool = True,
) -> None:
    """Wrap all 4 faces of a rectangular footprint (x1..x2, z1..z2, y1..y2) with the CGA Split Grammar."""
    xa, xb = min(x1, x2), max(x1, x2)
    za, zb = min(z1, z2), max(z1, z2)
    build_facade(b, xa, xb, y1, y2, za, axis="x", outward=-1, bands=bands, corner_pier=corner_pier, portal_width=(portal_width if portal_side == "n" else 0), with_stage2=with_stage2)
    build_facade(b, xa, xb, y1, y2, zb, axis="x", outward=1, bands=bands, corner_pier=corner_pier, portal_width=(portal_width if portal_side == "s" else 0), with_stage2=with_stage2)
    build_facade(b, za, zb, y1, y2, xa, axis="z", outward=-1, bands=bands, corner_pier=corner_pier, portal_width=(portal_width if portal_side == "w" else 0), with_stage2=with_stage2)
    build_facade(b, za, zb, y1, y2, xb, axis="z", outward=1, bands=bands, corner_pier=corner_pier, portal_width=(portal_width if portal_side == "e" else 0), with_stage2=with_stage2)


# ---------------------------------------------------------------------------
# 2. L-Systems & Procedural Organic Decor (Trees, Crystals, Vines)
# ---------------------------------------------------------------------------
def lsystem_expand(axiom: str, rules: Dict[str, str], iterations: int) -> str:
    s = axiom
    for _ in range(max(0, iterations)):
        s = "".join(rules.get(ch, ch) for ch in s)
    return s


def _paint_segment(
    b: Build,
    p0: Tuple[float, float, float],
    p1: Tuple[float, float, float],
    radius: float,
    material: str,
) -> None:
    dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    dist = max(1.0, math.sqrt(dx * dx + dy * dy + dz * dz))
    steps = int(math.ceil(dist * 2.0))
    ri = int(math.ceil(radius))
    r2 = radius * radius
    for i in range(steps + 1):
        t = i / steps
        cx, cy, cz = p0[0] + dx * t, p0[1] + dy * t, p0[2] + dz * t
        if radius <= 0.55:
            b.set(int(round(cx)), int(round(cy)), int(round(cz)), material)
        else:
            bx0, by0, bz0 = int(round(cx)), int(round(cy)), int(round(cz))
            for ox in range(-ri, ri + 1):
                for oy in range(-ri, ri + 1):
                    for oz in range(-ri, ri + 1):
                        if ox * ox + oy * oy + oz * oz <= r2:
                            b.set(bx0 + ox, by0 + oy, bz0 + oz, material)


def grow_tree(
    b: Build,
    x: int,
    y: int,
    z: int,
    *,
    height: int = 11,
    trunk_radius: float = 1.2,
    wood: str = "spruce_log_y",
    leaves: str = "spruce_leaves",
    canopy_radius: float = 3.2,
    branches: int = 5,
    seed: int = 1337,
) -> None:
    """Grow an organic branching tree (Greatwood / Silverwood / Spruce) with roots, boughs, and leaf puffs."""
    rng = random.Random(seed)
    # Flared roots
    for r_idx in range(4):
        ang = (r_idx * math.pi * 0.5) + rng.uniform(-0.3, 0.3)
        rx = x + math.cos(ang) * (trunk_radius + 1.4)
        rz = z + math.sin(ang) * (trunk_radius + 1.4)
        _paint_segment(b, (x, y + 1.8, z), (rx, y, rz), max(0.5, trunk_radius * 0.55), wood)

    # Slightly organic curved main trunk
    top_x = x + rng.uniform(-0.8, 0.8)
    top_z = z + rng.uniform(-0.8, 0.8)
    mid_x = x + rng.uniform(-0.6, 0.6)
    mid_z = z + rng.uniform(-0.6, 0.6)
    mid_y = y + height * 0.55
    top_y = y + height
    _paint_segment(b, (x, y, z), (mid_x, mid_y, mid_z), trunk_radius, wood)
    _paint_segment(b, (mid_x, mid_y, mid_z), (top_x, top_y, top_z), max(0.5, trunk_radius * 0.7), wood)

    canopy_centers: List[Tuple[float, float, float, float]] = [(top_x, top_y + 1.0, top_z, canopy_radius)]

    # Recursive L-system-style branching boughs
    for i in range(branches):
        t_start = rng.uniform(0.55, 0.92)
        bx0 = x + (top_x - x) * t_start
        by0 = y + height * t_start
        bz0 = z + (top_z - z) * t_start
        az = (2.0 * math.pi * i) / max(1, branches) + rng.uniform(-0.35, 0.35)
        blen = rng.uniform(height * 0.32, height * 0.48)
        bx1 = bx0 + math.cos(az) * blen
        by1 = by0 + rng.uniform(1.5, 3.2)
        bz1 = bz0 + math.sin(az) * blen
        _paint_segment(b, (bx0, by0, bz0), (bx1, by1, bz1), max(0.45, trunk_radius * 0.45), wood)
        canopy_centers.append((bx1, by1 + 0.6, bz1, canopy_radius * rng.uniform(0.7, 0.95)))

    # Leaf canopy clouds (don't overwrite wood)
    wood_alias = b.resolve(wood).alias
    for cx, cy, cz, cr in canopy_centers:
        ri = int(math.ceil(cr))
        for dx in range(-ri, ri + 1):
            for dy in range(-ri, ri + 1):
                for dz in range(-ri, ri + 1):
                    # Slightly flattened oblate ellipsoid canopy
                    d = math.sqrt((dx / cr) ** 2 + (dy / (cr * 0.72)) ** 2 + (dz / cr) ** 2)
                    if d <= 1.0 - rng.uniform(0.0, 0.18):
                        px, py, pz = int(round(cx + dx)), int(round(cy + dy)), int(round(cz + dz))
                        if b.voxels.get((px, py, pz)) != wood_alias:
                            b.set(px, py, pz, leaves)


def grow_crystal_cluster(
    b: Build,
    x: int,
    y: int,
    z: int,
    *,
    count: int = 6,
    length: float = 4.5,
    material: str = "amethyst_block",
    tip_material: Optional[str] = "lapis_caelestis_purple",
    seed: int = 42,
) -> None:
    """Grow a radiating cluster of angled arcane crystal spires from (x, y, z)."""
    rng = random.Random(seed)
    for i in range(count):
        az = (2.0 * math.pi * i) / max(1, count) + rng.uniform(-0.3, 0.3)
        tilt = rng.uniform(0.18, 0.78) if i > 0 else 0.05
        L = length * (1.15 if i == 0 else rng.uniform(0.6, 1.0))
        dx = math.sin(tilt) * math.cos(az) * L
        dy = math.cos(tilt) * L
        dz = math.sin(tilt) * math.sin(az) * L
        _paint_segment(b, (x, y, z), (x + dx, y + dy, z + dz), 0.55 if i == 0 else 0.45, material)
        if tip_material:
            b.set(int(round(x + dx)), int(round(y + dy)), int(round(z + dz)), tip_material)


def drape_vines(
    b: Build,
    x1: int,
    y1: int,
    z1: int,
    x2: int,
    y2: int,
    z2: int,
    *,
    leaf_material: str = "spruce_leaves",
    density: float = 0.18,
    max_drop: int = 4,
    seed: int = 99,
) -> int:
    """Hang organic foliage strands downward from solid undersides inside the bounding box."""
    rng = random.Random(seed)
    xa, xb = min(x1, x2), max(x1, x2)
    ya, yb = min(y1, y2), max(y1, y2)
    za, zb = min(z1, z2), max(z1, z2)
    occupied = set(b.voxels.keys()) | set(b.tile_entities.keys())
    added = 0
    for x in range(xa, xb + 1):
        for z in range(za, zb + 1):
            for y in range(yb, ya, -1):
                if (x, y, z) in occupied and (x, y - 1, z) not in occupied:
                    if rng.random() < density:
                        drop = rng.randint(1, max(1, max_drop))
                        for d in range(1, drop + 1):
                            if (x, y - d, z) in occupied:
                                break
                            b.set(x, y - d, z, leaf_material)
                            added += 1
                    break
    return added


# ---------------------------------------------------------------------------
# 3. Wave Function Collapse (WFC) Modular Tile Solver
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class WfcTile:
    """A square N×N modular Build tile with directional sockets (N, E, S, W)."""

    name: str
    build: Build
    sockets: Tuple[str, str, str, str]  # (North/-Z, East/+X, South/+Z, West/-X)
    weight: float = 1.0
    rotations: Tuple[int, ...] = (0, 90, 180, 270)


@dataclass(frozen=True)
class _OrientedTile:
    tile: WfcTile
    rot_y: int  # 0, 90, 180, 270
    sockets: Tuple[str, str, str, str]  # rotated (N, E, S, W)


def _expand_oriented_tiles(tiles: Sequence[WfcTile]) -> List[_OrientedTile]:
    out: List[_OrientedTile] = []
    seen: Set[Tuple[str, Tuple[str, str, str, str], int]] = set()
    for t in tiles:
        for deg in t.rotations:
            steps = (deg // 90) % 4
            n, e, s, w = t.sockets
            # 90° CW rotates N->E->S->W, so new N came from old W: (W, N, E, S)
            cur = (n, e, s, w)
            for _ in range(steps):
                cur = (cur[3], cur[0], cur[1], cur[2])
            key = (t.name, cur, steps * 90)
            if key not in seen:
                seen.add(key)
                out.append(_OrientedTile(t, steps * 90, cur))
    return out


def solve_wfc_grid(
    tiles: Sequence[WfcTile],
    grid_w: int,
    grid_l: int,
    *,
    border_socket: Optional[str] = None,
    seed: int = 1337,
    max_attempts: int = 32,
) -> List[List[Tuple[WfcTile, int]]]:
    """Solve a grid_w × grid_l Wave Function Collapse layout with constraint propagation & backtracking.

    Returns a 2D list `result[gx][gz] = (WfcTile, rot_y_deg)`.
    If `border_socket` is given (e.g. 'wall'), outer edges of the grid must match `border_socket`.
    """
    oriented = _expand_oriented_tiles(tiles)
    if not oriented:
        raise ValueError("solve_wfc_grid requires at least one WfcTile.")
    n_opt = len(oriented)

    # Precompute compatibility: compat[dir_idx][opt_a] = set of opt_b allowed in neighbor dir_idx
    # dir_idx: 0=N(-Z), 1=E(+X), 2=S(+Z), 3=W(-X); opposite = (d + 2) % 4
    compat: List[List[Set[int]]] = [[set() for _ in range(n_opt)] for _ in range(4)]
    for i, a in enumerate(oriented):
        for j, b in enumerate(oriented):
            for d in range(4):
                if a.sockets[d] == b.sockets[(d + 2) % 4]:
                    compat[d][i].add(j)

    dirs = ((0, -1, 0), (1, 0, 1), (0, 1, 2), (-1, 0, 3))

    def propagate(dom: List[List[Set[int]]], queue: List[Tuple[int, int]]) -> bool:
        while queue:
            cx, cz = queue.pop()
            cur_set = dom[cx][cz]
            if not cur_set:
                return False
            for dx, dz, d in dirs:
                nx, nz = cx + dx, cz + dz
                if not (0 <= nx < grid_w and 0 <= nz < grid_l):
                    continue
                allowed: Set[int] = set()
                for opt in cur_set:
                    allowed |= compat[d][opt]
                nb = dom[nx][nz]
                new_nb = nb & allowed
                if not new_nb:
                    return False
                if len(new_nb) < len(nb):
                    dom[nx][nz] = new_nb
                    queue.append((nx, nz))
        return True

    rng = random.Random(seed)
    for _ in range(max_attempts):
        dom: List[List[Set[int]]] = [[set(range(n_opt)) for _ in range(grid_l)] for _ in range(grid_w)]
        init_q: List[Tuple[int, int]] = []
        if border_socket is not None:
            for gx in range(grid_w):
                for gz in range(grid_l):
                    s = dom[gx][gz]
                    if gz == 0:
                        s = {i for i in s if oriented[i].sockets[0] == border_socket}
                    if gx == grid_w - 1:
                        s = {i for i in s if oriented[i].sockets[1] == border_socket}
                    if gz == grid_l - 1:
                        s = {i for i in s if oriented[i].sockets[2] == border_socket}
                    if gx == 0:
                        s = {i for i in s if oriented[i].sockets[3] == border_socket}
                    dom[gx][gz] = s
                    init_q.append((gx, gz))
        if not propagate(dom, init_q):
            continue

        # Collapse loop
        ok = True
        while True:
            # Find uncollapsed cell with minimum entropy (> 1)
            candidates = [
                (len(dom[gx][gz]), rng.random(), gx, gz)
                for gx in range(grid_w)
                for gz in range(grid_l)
                if len(dom[gx][gz]) > 1
            ]
            if not candidates:
                break
            candidates.sort()
            _, _, gx, gz = candidates[0]
            opts = sorted(dom[gx][gz])
            weights = [max(0.01, oriented[i].tile.weight) for i in opts]
            pick = rng.choices(opts, weights=weights, k=1)[0]
            dom[gx][gz] = {pick}
            if not propagate(dom, [(gx, gz)]):
                ok = False
                break
        if ok:
            return [
                [(oriented[next(iter(dom[gx][gz]))].tile, oriented[next(iter(dom[gx][gz]))].rot_y) for gz in range(grid_l)]
                for gx in range(grid_w)
            ]
    raise RuntimeError(f"WFC failed to find a valid {grid_w}x{grid_l} layout after {max_attempts} attempts.")


def stamp_wfc_layout(
    target: Build,
    solved: List[List[Tuple[WfcTile, int]]],
    *,
    tile_size: int,
    origin: Tuple[int, int, int] = (0, 0, 0),
    palette_override: Optional[Dict[str, str]] = None,
) -> None:
    """Stamp a solved WFC grid into `target` Build, rotating each square tile around its local center."""
    ox, oy, oz = origin
    pivot = (tile_size // 2, tile_size // 2)
    for gx, col in enumerate(solved):
        for gz, (tile, rot_y) in enumerate(col):
            target.stamp(
                tile.build,
                offset=(ox + gx * tile_size, oy, oz + gz * tile_size),
                rot_y=rot_y,
                pivot=pivot,
                palette_override=palette_override,
            )
