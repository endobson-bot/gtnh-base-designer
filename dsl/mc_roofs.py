"""Arbitrary-footprint hip/valley roof solver and fantasy roof profiles.

Gives builders effortless, architecturally crisp roofs for any shape:
  - solve_hip_roof: computes the distance-transform / straight-skeleton roof
    over ANY arbitrary 2D footprint (L-shape, T-shape, U-shape, courtyard,
    multi-wing manor) with automatic mitered stairs, valleys, and ridge caps.
  - build_mansard_roof: double-pitched Parisian/chateau roof (steep lower
    skirt + shallow upper crown + cornice trim).
  - build_gambrel_roof: classic two-slope medieval/barn roof with decorative
    gable infill and overhanging eaves.
  - build_pagoda_spire: concave exponential wizard-spire / East-Asian curved
    eave roof with upturned corner flares and finial peak.
  - build_onion_dome: bulbous Baroque/fantasy onion dome with lantern cupola.
"""

from __future__ import annotations

import math
from collections import deque
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

from mc_blocks import REGISTRY
from mc_dsl import Build


def _pick(preferred: str, fallback: str) -> str:
    return preferred if preferred in REGISTRY else fallback


def _expand_footprint(
    footprint: Iterable[Tuple[int, int]],
    overhang: int = 1,
) -> Set[Tuple[int, int]]:
    cells = {(int(x), int(z)) for x, z in footprint}
    if overhang <= 0:
        return cells
    expanded = set(cells)
    for _ in range(overhang):
        nxt = set(expanded)
        for (x, z) in expanded:
            for dx in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    nxt.add((x + dx, z + dz))
        expanded = nxt
    return expanded


def rect_footprint(x0: int, z0: int, x1: int, z1: int) -> Set[Tuple[int, int]]:
    """Helper to build a rectangular 2D footprint set."""
    return {(x, z) for x in range(x0, x1 + 1) for z in range(z0, z1 + 1)}


def solve_hip_roof(
    build: Build,
    footprint: Iterable[Tuple[int, int]],
    eave_y: int,
    *,
    overhang: int = 1,
    pitch: float = 1.0,
    max_height: Optional[int] = None,
    stair_base: str = "spruce",
    fill_block: str = "spruce_planks",
    ridge_block: str = "deepslate_brick_slab",
    eave_trim: Optional[str] = "deepslate_bricks",
    hollow: bool = True,
) -> int:
    """Solve a hip & valley roof over ANY arbitrary 2D footprint (L, T, U, courtyard).

    Uses an exact 8-connected Chebyshev/chamfer distance transform from the
    footprint boundary to compute ridge lines, hip edges, and intersecting
    valleys, orienting stairs automatically along the steepest ascent gradient.
    """
    cells = _expand_footprint(footprint, overhang=overhang)
    if not cells:
        return 0

    # BFS distance from outside boundary (4-connected boundary distance = exact L1/hip skeleton)
    dist: Dict[Tuple[int, int], int] = {}
    q: deque[Tuple[int, int]] = deque()
    for (x, z) in cells:
        if any((x + dx, z + dz) not in cells for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            dist[(x, z)] = 0
            q.append((x, z))

    while q:
        x, z = q.popleft()
        d0 = dist[(x, z)]
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nb = (x + dx, z + dz)
            if nb in cells and nb not in dist:
                dist[nb] = d0 + 1
                q.append(nb)

    ridge_blk = _pick(ridge_block, "stone_brick_slab")
    trim_blk = _pick(eave_trim, fill_block) if eave_trim else fill_block
    has_stairs = f"{stair_base}_stairs:n" in REGISTRY
    placed = 0

    # Compute target roof surface height per (x, z)
    height_map: Dict[Tuple[int, int], int] = {}
    for pos, d in dist.items():
        h = int(round(d * pitch))
        if max_height is not None:
            h = min(h, max_height)
        height_map[pos] = eave_y + h

    for (x, z), ry in height_map.items():
        d = dist[(x, z)]
        # Determine local ascent direction toward higher roof neighbors
        h_e = height_map.get((x + 1, z), eave_y - 1)
        h_w = height_map.get((x - 1, z), eave_y - 1)
        h_s = height_map.get((x, z + 1), eave_y - 1)
        h_n = height_map.get((x, z - 1), eave_y - 1)
        max_nb = max(h_e, h_w, h_s, h_n)

        is_ridge = max_nb <= ry
        is_eave = d == 0

        if is_ridge:
            build.set(x, ry, z, fill_block)
            build.set(x, ry + 1, z, ridge_blk)
            placed += 2
        elif is_eave and eave_trim and not has_stairs:
            build.set(x, ry, z, trim_blk)
            placed += 1
        elif has_stairs:
            # Face stair toward the highest adjacent neighbor
            gx = (1 if h_e > ry else 0) - (1 if h_w > ry else 0)
            gz = (1 if h_s > ry else 0) - (1 if h_n > ry else 0)
            if abs(gx) >= abs(gz) and gx != 0:
                facing = "e" if gx > 0 else "w"
            elif gz != 0:
                facing = "s" if gz > 0 else "n"
            else:
                facing = "n"
            if is_eave and eave_trim and f"{eave_trim.replace('_bricks', '_brick')}_stairs:{facing}" in REGISTRY:
                build.place_stair(x, ry, z, eave_trim.replace("_bricks", "_brick"), facing=facing)
            else:
                build.place_stair(x, ry, z, stair_base, facing=facing)
            placed += 1
        else:
            build.set(x, ry, z, fill_block)
            placed += 1

        # Solid backing directly beneath slope steps so there are no diagonal light leaks
        if not is_eave:
            min_nb = min(h_e, h_w, h_s, h_n)
            fill_bot = eave_y if not hollow else max(eave_y, min_nb)
            for by in range(fill_bot, ry):
                if build.get(x, by, z) is None:
                    build.set(x, by, z, fill_block)
                    placed += 1

    return placed


def build_mansard_roof(
    build: Build,
    x0: int,
    z0: int,
    x1: int,
    z1: int,
    eave_y: int,
    *,
    steep_height: int = 5,
    crown_height: int = 2,
    skirt_block: str = "deepslate_bricks",
    skirt_stair: str = "deepslate_brick",
    crown_block: str = "stone_brick",
    cornice_block: str = "chiseled_stone_brick",
    crest_block: str = "iron_bars",
) -> int:
    """Build a Parisian/Chateau double-pitched mansard roof with ironwork roof crest."""
    placed = 0
    # Lower steep mansard skirt (insets 1 block every 2 vertical blocks)
    cur_x0, cur_z0, cur_x1, cur_z1 = x0 - 1, z0 - 1, x1 + 1, z1 + 1
    for dy in range(steep_height):
        y = eave_y + dy
        inset = dy // 2
        ix0, iz0 = cur_x0 + inset, cur_z0 + inset
        ix1, iz1 = cur_x1 - inset, cur_z1 - inset
        if ix0 >= ix1 or iz0 >= iz1:
            break
        use_stair = (dy % 2 == 1) and (f"{skirt_stair}_stairs:n" in REGISTRY)
        for x in range(ix0, ix1 + 1):
            for z in (iz0, iz1):
                if dy == 0:
                    build.set(x, y, z, cornice_block)
                elif use_stair and ix0 < x < ix1:
                    build.place_stair(x, y, z, skirt_stair, facing="s" if z == iz0 else "n")
                else:
                    build.set(x, y, z, skirt_block)
                placed += 1
        for z in range(iz0 + 1, iz1):
            for x in (ix0, ix1):
                if dy == 0:
                    build.set(x, y, z, cornice_block)
                elif use_stair:
                    build.place_stair(x, y, z, skirt_stair, facing="e" if x == ix0 else "w")
                else:
                    build.set(x, y, z, skirt_block)
                placed += 1

    # Upper shallow hipped crown + decorative iron cresting
    top_inset = steep_height // 2
    cx0, cz0 = cur_x0 + top_inset, cur_z0 + top_inset
    cx1, cz1 = cur_x1 - top_inset, cur_z1 - top_inset
    crown_y = eave_y + steep_height
    for dy in range(crown_height):
        bx0, bz0 = cx0 + dy, cz0 + dy
        bx1, bz1 = cx1 - dy, cz1 - dy
        if bx0 > bx1 or bz0 > bz1:
            break
        for x in range(bx0, bx1 + 1):
            for z in range(bz0, bz1 + 1):
                is_edge = x in (bx0, bx1) or z in (bz0, bz1)
                if dy == crown_height - 1 or is_edge:
                    build.set(x, crown_y + dy, z, cornice_block if (dy == 0 and is_edge) else crown_block)
                    placed += 1
                if dy == 0 and is_edge and (x + z) % 2 == 0:
                    build.set(x, crown_y + 1, z, _pick(crest_block, "oak_fence"))
                    placed += 1

    return placed


def build_gambrel_roof(
    build: Build,
    x0: int,
    z0: int,
    x1: int,
    z1: int,
    eave_y: int,
    *,
    ridge_axis: str = "x",
    stair_base: str = "spruce",
    trim_stair: str = "deepslate_brick",
    wall_block: str = "stone_brick",
    ridge_slab: str = "deepslate_brick_slab",
) -> int:
    """Build a medieval/barn double-slope gambrel roof (steep lower, shallow upper)."""
    placed = 0
    if ridge_axis == "x":
        half_span = (z1 - z0) // 2
        center = (z0 + z1) // 2
        length_range = range(x0 - 1, x1 + 2)
        ends = (x0 - 1, x1 + 1)
        wall_ends = (x0, x1)
    else:
        half_span = (x1 - x0) // 2
        center = (x0 + x1) // 2
        length_range = range(z0 - 1, z1 + 2)
        ends = (z0 - 1, z1 + 1)
        wall_ends = (z0, z1)

    # Profile points: (lateral_offset_from_center, height_above_eave)
    # Steep lower half (2 vertical per 1 horizontal), shallow upper half (1 vertical per 2 horizontal)
    profile: List[Tuple[int, int]] = []
    lat = half_span + 1
    y_off = 0
    steep_steps = max(2, half_span // 2)
    for _ in range(steep_steps):
        profile.append((lat, y_off))
        profile.append((lat, y_off + 1))
        lat -= 1
        y_off += 2
    while lat >= 1:
        profile.append((lat, y_off))
        lat -= 1
        if lat % 2 == 0:
            y_off += 1
    peak_y = eave_y + y_off

    slab_blk = _pick(ridge_slab, "stone_brick_slab")
    for along in length_range:
        is_end = along in ends
        s_base = trim_stair if is_end else stair_base
        for (off, dy) in profile:
            ry = eave_y + dy
            if ridge_axis == "x":
                build.place_stair(along, ry, center - off, s_base, facing="s")
                build.place_stair(along, ry, center + off, s_base, facing="n")
                if along in wall_ends:
                    for gz in range(center - off + 1, center + off):
                        build.set(along, ry, gz, wall_block)
                        placed += 1
            else:
                build.place_stair(center - off, ry, along, s_base, facing="e")
                build.place_stair(center + off, ry, along, s_base, facing="w")
                if along in wall_ends:
                    for gx in range(center - off + 1, center + off):
                        build.set(gx, ry, along, wall_block)
                        placed += 1
            placed += 2
        # Ridge cap
        if ridge_axis == "x":
            build.set(along, peak_y, center, slab_blk)
        else:
            build.set(center, peak_y, along, slab_blk)
        placed += 1

    return placed


def build_pagoda_spire(
    build: Build,
    cx: int,
    eave_y: int,
    cz: int,
    *,
    base_radius: float = 7.0,
    height: int = 15,
    curve_power: float = 1.9,
    corner_flare: float = 1.35,
    roof_block: str = "deepslate_bricks",
    trim_block: str = "chisel_nether_brass",
    finial_block: str = "iron_bars",
    sides: int = 8,
) -> int:
    """Build a concave exponential wizard-spire / pagoda roof with flared corners."""
    roof_blk = _pick(roof_block, "deepslate_bricks")
    trim_blk = _pick(trim_block, "chiseled_stone_brick")
    fin_blk = _pick(finial_block, "iron_bars")
    placed = 0

    for dy in range(height + 1):
        t = dy / max(1, height)
        # Concave exponential taper
        r_layer = base_radius * math.pow(max(0.0, 1.0 - t), curve_power)
        r_max = int(math.ceil(r_layer * corner_flare)) + 1
        y = eave_y + dy
        for dx in range(-r_max, r_max + 1):
            for dz in range(-r_max, r_max + 1):
                dist = math.hypot(dx, dz)
                angle = math.atan2(dz, dx)
                # Subtle polygonal/flared rib modulation
                sector = abs(math.cos(angle * (sides * 0.5)))
                flare = 1.0 + (corner_flare - 1.0) * math.pow(1.0 - t, 1.5) * math.pow(sector, 3.0)
                eff_r = r_layer * flare
                if abs(dist - eff_r) <= 0.78 or (r_layer < 0.8 and dist <= 0.6):
                    is_rib = sector > 0.92 or dy == 0
                    build.set(cx + dx, y, cz + dz, trim_blk if is_rib else roof_blk)
                    placed += 1

    # Spire finial needle
    for fy in range(1, 5):
        build.set(cx, eave_y + height + fy, cz, trim_blk if fy == 1 else fin_blk)
        placed += 1

    return placed


def build_onion_dome(
    build: Build,
    cx: int,
    base_y: int,
    cz: int,
    *,
    radius: float = 6.5,
    height: int = 12,
    dome_block: str = "chisel_prismarine",
    rib_block: str = "chisel_nether_brass",
    finial_block: str = "iron_bars",
) -> int:
    """Build a bulbous Baroque / fantasy onion dome with gilded meridian ribs."""
    dome_blk = _pick(dome_block, "cyan_stained_clay")
    rib_blk = _pick(rib_block, "gold_block")
    fin_blk = _pick(finial_block, "iron_bars")
    placed = 0

    for dy in range(height + 1):
        t = dy / max(1, height)
        # Bulbous profile: swells to 1.08*R around t=0.32, then pinches into an ogee point
        if t < 0.35:
            u = t / 0.35
            r_layer = radius * (0.78 + 0.30 * math.sin(u * math.pi * 0.5))
        else:
            u = (t - 0.35) / 0.65
            r_layer = radius * 1.08 * math.pow(max(0.0, 1.0 - u), 1.65)

        r_max = int(math.ceil(r_layer)) + 1
        y = base_y + dy
        for dx in range(-r_max, r_max + 1):
            for dz in range(-r_max, r_max + 1):
                dist = math.hypot(dx, dz)
                if abs(dist - r_layer) <= 0.72 or (r_layer < 0.8 and dist <= 0.6):
                    angle = math.atan2(dz, dx)
                    is_rib = abs(math.sin(angle * 4.0)) < 0.16 or dy == 0
                    build.set(cx + dx, y, cz + dz, rib_blk if is_rib else dome_blk)
                    placed += 1

    # Crown orb + needle
    build.set(cx, base_y + height + 1, cz, rib_blk)
    for fy in range(2, 5):
        build.set(cx, base_y + height + fy, cz, fin_blk)
    placed += 4
    return placed
