"""Terrain sculptor, foundation auto-fitter, and point-to-point span bridges.

Pure-Python procedural landscaping & site-integration toolkit for Minecraft
1.7.10 / GTNH architectural designs. Focused on visual beauty:
  - Seedable 2D/3D fBM & ridged-multifractal noise + thermal talus smoothing
  - Rock crag / spire plateaus, floating islands, and terraced hills
  - Geological rock-strata & slope-aware grass/cliff/moss terrain renderer
  - Automatic foundation skirts, corner buttresses, arched undercrofts & pilings
  - Point-to-point multi-span Gothic arched bridges, catenary suspension bridges,
    and grand terraced stairways (axis-aligned or diagonal)
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Callable, Dict, Iterable, List, Optional, Sequence, Set, Tuple

from mc_blocks import REGISTRY
from mc_dsl import Build


# ---------------------------------------------------------------------------
# Deterministic Value / Gradient Noise (pure Python, zero external deps)
# ---------------------------------------------------------------------------

def _hash2(ix: int, iz: int, seed: int = 0) -> float:
    n = (ix * 374761393 + iz * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    n = n ^ (n >> 16)
    return (n & 0x7FFFFFFF) / 0x7FFFFFFF


def _hash3(ix: int, iy: int, iz: int, seed: int = 0) -> float:
    n = (
        ix * 374761393
        + iy * 668265263
        + iz * 2147483647
        + seed * 1442695041
    ) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    n = n ^ (n >> 16)
    return (n & 0x7FFFFFFF) / 0x7FFFFFFF


def _smoothstep(t: float) -> float:
    return t * t * (3.0 - 2.0 * t)


def value_noise2(x: float, z: float, seed: int = 0) -> float:
    """Smooth 2D value noise in [0, 1]."""
    ix = math.floor(x)
    iz = math.floor(z)
    fx = _smoothstep(x - ix)
    fz = _smoothstep(z - iz)
    v00 = _hash2(ix, iz, seed)
    v10 = _hash2(ix + 1, iz, seed)
    v01 = _hash2(ix, iz + 1, seed)
    v11 = _hash2(ix + 1, iz + 1, seed)
    nx0 = v00 + (v10 - v00) * fx
    nx1 = v01 + (v11 - v01) * fx
    return nx0 + (nx1 - nx0) * fz


def value_noise3(x: float, y: float, z: float, seed: int = 0) -> float:
    """Smooth 3D value noise in [0, 1]."""
    ix, iy, iz = math.floor(x), math.floor(y), math.floor(z)
    fx = _smoothstep(x - ix)
    fy = _smoothstep(y - iy)
    fz = _smoothstep(z - iz)
    c000 = _hash3(ix, iy, iz, seed)
    c100 = _hash3(ix + 1, iy, iz, seed)
    c010 = _hash3(ix, iy + 1, iz, seed)
    c110 = _hash3(ix + 1, iy + 1, iz, seed)
    c001 = _hash3(ix, iy, iz + 1, seed)
    c101 = _hash3(ix + 1, iy, iz + 1, seed)
    c011 = _hash3(ix, iy + 1, iz + 1, seed)
    c111 = _hash3(ix + 1, iy + 1, iz + 1, seed)
    x00 = c000 + (c100 - c000) * fx
    x10 = c010 + (c110 - c010) * fx
    x01 = c001 + (c101 - c001) * fx
    x11 = c011 + (c111 - c011) * fx
    y0 = x00 + (x10 - x00) * fy
    y1 = x01 + (x11 - x01) * fy
    return y0 + (y1 - y0) * fz


def fbm2(
    x: float,
    z: float,
    octaves: int = 4,
    lacunarity: float = 2.0,
    gain: float = 0.5,
    seed: int = 0,
) -> float:
    """Fractal Brownian Motion in [0, 1]."""
    amp = 1.0
    freq = 1.0
    total = 0.0
    norm = 0.0
    for i in range(octaves):
        total += amp * value_noise2(x * freq, z * freq, seed + i * 97)
        norm += amp
        amp *= gain
        freq *= lacunarity
    return total / norm if norm > 0 else 0.0


def ridged2(
    x: float,
    z: float,
    octaves: int = 4,
    lacunarity: float = 2.05,
    gain: float = 0.5,
    seed: int = 0,
) -> float:
    """Ridged multifractal noise in [0, 1] for sharp cliff crags and ridges."""
    amp = 1.0
    freq = 1.0
    total = 0.0
    norm = 0.0
    for i in range(octaves):
        n = value_noise2(x * freq, z * freq, seed + i * 131)
        ridge = 1.0 - abs(2.0 * n - 1.0)
        total += amp * (ridge * ridge)
        norm += amp
        amp *= gain
        freq *= lacunarity
    return total / norm if norm > 0 else 0.0


# ---------------------------------------------------------------------------
# HeightField Data Structure & Sculptors
# ---------------------------------------------------------------------------

@dataclass
class HeightField:
    """2D integer heightmap indexed by (x, z) -> surface y."""
    heights: Dict[Tuple[int, int], int] = field(default_factory=dict)
    default_y: int = 0

    def at(self, x: int, z: int) -> int:
        return self.heights.get((x, z), self.default_y)

    def set(self, x: int, z: int, y: int) -> None:
        self.heights[(x, z)] = int(y)

    def slope(self, x: int, z: int) -> float:
        """Estimate local surface steepness (max height delta to 4-neighbors)."""
        y0 = self.at(x, z)
        deltas = [
            abs(y0 - self.at(x + 1, z)),
            abs(y0 - self.at(x - 1, z)),
            abs(y0 - self.at(x, z + 1)),
            abs(y0 - self.at(x, z - 1)),
        ]
        return float(max(deltas))

    def bounds(self) -> Tuple[int, int, int, int]:
        if not self.heights:
            return (0, 0, 0, 0)
        xs = [k[0] for k in self.heights]
        zs = [k[1] for k in self.heights]
        return (min(xs), min(zs), max(xs), max(zs))

    def flatten_pad(
        self,
        cx: float,
        cz: float,
        rx: float,
        rz: float,
        target_y: int,
        blend_margin: float = 4.0,
        rectangular: bool = True,
    ) -> None:
        """Smoothly level a buildable terrace pad onto the heightfield."""
        for (x, z), y in list(self.heights.items()):
            dx = abs(x - cx)
            dz = abs(z - cz)
            if rectangular:
                dist = max(dx - rx, dz - rz, 0.0)
            else:
                norm_r = math.hypot(dx / max(rx, 0.5), dz / max(rz, 0.5))
                dist = max(0.0, (norm_r - 1.0) * min(rx, rz))
            if dist <= 0.0:
                self.heights[(x, z)] = int(target_y)
            elif dist < blend_margin:
                t = _smoothstep(dist / blend_margin)
                self.heights[(x, z)] = int(round(target_y * (1.0 - t) + y * t))

    @classmethod
    def extract_from_build(cls, build: Build, default_y: int = 0) -> "HeightField":
        """Extract the highest occupied Y at every (x, z) column in a Build."""
        heights: Dict[Tuple[int, int], int] = {}
        for (x, y, z) in build.voxels.keys():
            cur = heights.get((x, z))
            if cur is None or y > cur:
                heights[(x, z)] = y
        return cls(heights=heights, default_y=default_y)


def smooth_heightfield(
    hf: HeightField,
    iterations: int = 2,
    talus_angle: int = 2,
) -> HeightField:
    """Relax overly steep spikes via thermal talus erosion."""
    cur = dict(hf.heights)
    for _ in range(iterations):
        nxt = dict(cur)
        for (x, z), y in cur.items():
            neighbors = [
                cur[(x + dx, z + dz)]
                for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))
                if (x + dx, z + dz) in cur
            ]
            if not neighbors:
                continue
            avg = sum(neighbors) / len(neighbors)
            max_diff = max(abs(y - ny) for ny in neighbors)
            if max_diff > talus_angle:
                nxt[(x, z)] = int(round(y * 0.55 + avg * 0.45))
        cur = nxt
    return HeightField(heights=cur, default_y=hf.default_y)


def sculpt_rock_spire(
    x0: int,
    z0: int,
    x1: int,
    z1: int,
    base_y: int = 0,
    peak_y: int = 18,
    plateau_rx: float = 8.0,
    plateau_rz: float = 8.0,
    center: Optional[Tuple[float, float]] = None,
    crag_scale: float = 0.08,
    seed: int = 42,
) -> HeightField:
    """Sculpt a dramatic natural rock crag / mesa with a flat summit plateau."""
    cx, cz = center if center is not None else ((x0 + x1) * 0.5, (z0 + z1) * 0.5)
    max_rx = max((x1 - x0) * 0.5, plateau_rx + 2.0)
    max_rz = max((z1 - z0) * 0.5, plateau_rz + 2.0)
    heights: Dict[Tuple[int, int], int] = {}

    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            # Domain warp for organic silhouette
            wx = (fbm2(x * crag_scale, z * crag_scale, octaves=3, seed=seed + 11) - 0.5) * 4.5
            wz = (fbm2(x * crag_scale, z * crag_scale, octaves=3, seed=seed + 29) - 0.5) * 4.5
            dx = (x - cx + wx) / max_rx
            dz = (z - cz + wz) / max_rz
            r = math.hypot(dx, dz)

            # Plateau core check (unwarped inner core stays reliably flat)
            pr = math.hypot(
                (x - cx) / max(plateau_rx, 1.0),
                (z - cz) / max(plateau_rz, 1.0),
            )
            if pr <= 1.0:
                heights[(x, z)] = peak_y
                continue

            # Steep rocky falloff outside plateau with ridged crag ribs
            edge_t = max(0.0, min(1.0, (pr - 1.0) / max(1.0, (max_rx / max(plateau_rx, 1.0)) - 0.6)))
            falloff = math.pow(max(0.0, 1.0 - edge_t), 1.45)
            crag = ridged2(x * crag_scale * 1.4, z * crag_scale * 1.4, octaves=3, seed=seed + 7)
            talus = fbm2(x * crag_scale * 0.9, z * crag_scale * 0.9, octaves=3, seed=seed + 53)

            # Terraced strata bands on cliff faces
            raw_h = falloff * (0.72 + 0.28 * crag) + (1.0 - falloff) * 0.14 * talus
            y = base_y + int(round(raw_h * (peak_y - base_y)))
            if r > 1.08:
                y = min(y, base_y + int(round(talus * 2.5)))
            heights[(x, z)] = max(base_y, min(peak_y, y))

    return HeightField(heights=heights, default_y=base_y)


def sculpt_terraced_hills(
    x0: int,
    z0: int,
    x1: int,
    z1: int,
    base_y: int = 0,
    amplitude: int = 12,
    terraces: int = 4,
    scale: float = 0.045,
    seed: int = 7,
) -> HeightField:
    """Sculpt rolling hills with optional stepped garden/agricultural terraces."""
    heights: Dict[Tuple[int, int], int] = {}
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            n = fbm2(x * scale, z * scale, octaves=4, seed=seed)
            if terraces > 1:
                step = n * terraces
                k = math.floor(step)
                f = step - k
                # Smoothly quantize into crisp terrace benches
                n = (k + _smoothstep(max(0.0, (f - 0.65) / 0.35))) / terraces
            heights[(x, z)] = base_y + int(round(n * amplitude))
    return HeightField(heights=heights, default_y=base_y)


def stamp_terrain(
    build: Build,
    hf: HeightField,
    base_y: int = 0,
    strata: Optional[Sequence[Tuple[float, str, str]]] = None,
    top_block: str = "grass",
    sub_block: str = "dirt",
    cliff_slope: float = 2.0,
    moss_chance: float = 0.20,
    water_level: Optional[int] = None,
    water_block: str = "blue_stained_glass",
    seed: int = 0,
) -> int:
    """Render a HeightField into a Build with geological strata and cliff detailing.

    strata: sequence of (fraction_of_height, primary_block, variant_block)
            from bottom to top.
    """
    if strata is None:
        strata = [
            (0.28, "cobbled_deepslate", "deepslate_bricks"),
            (0.62, "stone", "cobblestone"),
            (0.86, "stone", "tuff_bricks"),
            (1.01, "cobblestone", "mossy_cobblestone"),
        ]
    # Fallback safely if any block isn't in REGISTRY
    valid_strata = []
    for frac, b1, b2 in strata:
        p1 = b1 if b1 in REGISTRY else "stone"
        p2 = b2 if b2 in REGISTRY else "cobblestone"
        valid_strata.append((frac, p1, p2))

    min_y = min(hf.heights.values()) if hf.heights else base_y
    max_y = max(hf.heights.values()) if hf.heights else base_y + 1
    span = max(1, max_y - base_y)
    placed = 0

    for (x, z), top_y in hf.heights.items():
        slope = hf.slope(x, z)
        is_cliff = slope >= cliff_slope
        # Slight strata warp so rock layers look geological rather than laser-flat
        warp = (fbm2(x * 0.09, z * 0.09, octaves=2, seed=seed + 101) - 0.5) * 0.14

        for y in range(base_y, top_y + 1):
            depth = top_y - y
            if depth == 0 and not is_cliff:
                if water_level is not None and top_y <= water_level:
                    blk = "gravel" if _hash2(x, z, seed + 5) > 0.4 else "sand"
                else:
                    blk = top_block
            elif depth <= 2 and not is_cliff:
                blk = sub_block
            else:
                frac = max(0.0, min(1.0, (y - base_y) / span + warp))
                chosen = ("stone", "cobblestone")
                for s_frac, b1, b2 in valid_strata:
                    if frac <= s_frac:
                        chosen = (b1, b2)
                        break
                noise_v = _hash3(x, y, z, seed + 17)
                blk = chosen[1] if noise_v < 0.32 else chosen[0]
                # Mossy weathering on exposed cliff ledges
                if depth == 0 and is_cliff and _hash3(x, y, z, seed + 73) < moss_chance:
                    blk = "mossy_cobblestone" if "mossy_cobblestone" in REGISTRY else blk

            build.set(x, y, z, blk)
            placed += 1

        if water_level is not None and top_y < water_level:
            for wy in range(top_y + 1, water_level + 1):
                build.set(x, wy, z, water_block)
                placed += 1

    return placed


def sculpt_floating_island(
    build: Build,
    cx: int,
    cy: int,
    cz: int,
    rx: int = 12,
    rz: int = 12,
    depth: int = 14,
    top_rise: int = 3,
    top_block: str = "grass",
    sub_block: str = "dirt",
    rock_primary: str = "stone",
    rock_secondary: str = "cobblestone",
    rock_deep: str = "cobbled_deepslate",
    seed: int = 13,
) -> HeightField:
    """Sculpt a dramatic 3D floating island with a grassy crown and jagged stalactite base."""
    top_heights: Dict[Tuple[int, int], int] = {}
    deep_blk = rock_deep if rock_deep in REGISTRY else "stone"

    for x in range(cx - rx - 2, cx + rx + 3):
        for z in range(cz - rz - 2, cz + rz + 3):
            wx = (fbm2(x * 0.11, z * 0.11, octaves=3, seed=seed + 3) - 0.5) * 3.0
            wz = (fbm2(x * 0.11, z * 0.11, octaves=3, seed=seed + 19) - 0.5) * 3.0
            r = math.hypot((x - cx + wx) / max(rx, 1), (z - cz + wz) / max(rz, 1))
            if r > 1.0:
                continue

            # Gentle undulating top surface
            dome_top = (1.0 - r * r) * top_rise
            micro = fbm2(x * 0.14, z * 0.14, octaves=2, seed=seed + 41) * 1.2
            top_y = cy + int(round(dome_top + micro * (1.0 - r * 0.5)))
            top_heights[(x, z)] = top_y

            # Tapered, stalactite-cragged underside
            stalactite = ridged2(x * 0.18, z * 0.18, octaves=3, seed=seed + 77)
            cone = math.pow(max(0.0, 1.0 - r), 0.85)
            bot_depth = int(round(depth * cone * (0.45 + 0.65 * stalactite)))
            bot_y = cy - max(1, bot_depth)

            for y in range(bot_y, top_y + 1):
                d_top = top_y - y
                if d_top == 0:
                    blk = top_block
                elif d_top <= 2 and r < 0.92:
                    blk = sub_block
                elif y < cy - depth * 0.55:
                    blk = deep_blk
                else:
                    blk = rock_secondary if _hash3(x, y, z, seed + 5) < 0.35 else rock_primary
                build.set(x, y, z, blk)

    return HeightField(heights=top_heights, default_y=cy)


# ---------------------------------------------------------------------------
# Foundation Skirt & Retaining Wall Auto-Fitter
# ---------------------------------------------------------------------------

def fit_foundation(
    build: Build,
    hf: HeightField,
    footprint: Tuple[int, int, int, int] | Iterable[Tuple[int, int]],
    floor_y: int,
    style: str = "buttressed",
    wall_block: str = "stone_brick",
    trim_block: str = "chiseled_stone_brick",
    accent_block: str = "mossy_stone_brick",
    stair_base: str = "stone_brick",
    pillar_spacing: int = 5,
    embed_depth: int = 2,
    seed: int = 0,
) -> int:
    """Automatically drop structural foundations from floor_y down into terrain hf.

    style:
      - "buttressed": solid masonry skirt with projecting buttress piers every
                      `pillar_spacing` blocks, stepped plinths, and mossy soil line.
      - "retaining": battered stone retaining wall (widening 1 block per 4 blocks
                     of drop) with stone cap trim.
      - "pilings": open timber/stone pier stilts + horizontal cross-bracing beams
                   (great for lakeside docks, cliffside decks, or industrial pads).
      - "arched": masonry piers connected by recessed semicircular arches underneath.
    """
    if (
        isinstance(footprint, tuple)
        and len(footprint) == 4
        and all(isinstance(v, int) for v in footprint)
    ):
        x0, z0, x1, z1 = footprint
        cells: Set[Tuple[int, int]] = {
            (x, z) for x in range(x0, x1 + 1) for z in range(z0, z1 + 1)
        }
    else:
        cells = {(int(x), int(z)) for x, z in footprint}
        if not cells:
            return 0
        x0 = min(x for x, _ in cells)
        x1 = max(x for x, _ in cells)
        z0 = min(z for _, z in cells)
        z1 = max(z for _, z in cells)

    # Identify perimeter cells and their outward normal
    perimeter: Dict[Tuple[int, int], Tuple[int, int]] = {}
    for (x, z) in cells:
        out_dx, out_dz = 0, 0
        if (x - 1, z) not in cells:
            out_dx -= 1
        if (x + 1, z) not in cells:
            out_dx += 1
        if (x, z - 1) not in cells:
            out_dz -= 1
        if (x, z + 1) not in cells:
            out_dz += 1
        if out_dx != 0 or out_dz != 0:
            perimeter[(x, z)] = (out_dx, out_dz)

    placed = 0

    def _pick_masonry(x: int, y: int, z: int, ground_y: int) -> str:
        if y == floor_y - 1:
            return trim_block
        if y <= ground_y + 1 and _hash3(x, y, z, seed + 19) < 0.45:
            return accent_block
        if _hash3(x, y, z, seed + 31) < 0.14:
            return accent_block
        return wall_block

    if style == "pilings":
        for (x, z) in cells:
            is_corner = (x in (x0, x1)) and (z in (z0, z1))
            is_grid = ((x - x0) % pillar_spacing == 0) and ((z - z0) % pillar_spacing == 0)
            is_perim_post = (x, z) in perimeter and (
                ((x - x0) % pillar_spacing == 0) or ((z - z0) % pillar_spacing == 0)
            )
            if not (is_corner or is_grid or is_perim_post):
                continue
            gy = hf.at(x, z)
            for y in range(gy - embed_depth, floor_y):
                build.set(x, y, z, trim_block if is_corner else wall_block)
                placed += 1
        # Cross-bracing rim beam just below floor_y
        for (x, z) in perimeter:
            if hf.at(x, z) < floor_y - 1:
                build.set(x, floor_y - 1, z, trim_block)
                placed += 1
        return placed

    # Solid perimeter skirt (buttressed / retaining / arched)
    for (x, z), (odx, odz) in perimeter.items():
        gy = hf.at(x, z)
        drop = floor_y - gy
        if drop <= 0:
            continue

        is_corner = (odx != 0 and odz != 0)
        is_pier = is_corner or (
            (odx != 0 and (z - z0) % pillar_spacing == 0)
            or (odz != 0 and (x - x0) % pillar_spacing == 0)
        )

        # Arched undercroft leaves an open arch bay between piers when drop >= 5
        arch_cut_y = None
        if style == "arched" and not is_pier and drop >= 5:
            if odx != 0:
                bay_pos = (z - z0) % pillar_spacing
            else:
                bay_pos = (x - x0) % pillar_spacing
            bay_center = pillar_spacing * 0.5
            half_span = max(1.0, (pillar_spacing - 1) * 0.5)
            norm = abs(bay_pos - bay_center) / half_span
            if norm < 0.95:
                arch_rise = max(1, int(round(math.sqrt(max(0.0, 1.0 - norm * norm)) * min(3, drop - 2))))
                arch_cut_y = floor_y - 2 - (min(3, drop - 2) - arch_rise)

        for y in range(gy - embed_depth, floor_y):
            if arch_cut_y is not None and y < arch_cut_y and y > gy:
                continue
            build.set(x, y, z, _pick_masonry(x, y, z, gy))
            placed += 1

        # Projecting buttress pier + stepped stair cap
        if style == "buttressed" and is_pier and drop >= 3:
            bx = x + (1 if odx > 0 else (-1 if odx < 0 else 0))
            bz = z + (1 if odz > 0 else (-1 if odz < 0 else 0))
            b_gy = hf.at(bx, bz)
            buttress_top = floor_y - 2
            for y in range(b_gy - embed_depth, buttress_top + 1):
                build.set(bx, y, bz, _pick_masonry(bx, y, bz, b_gy))
                placed += 1
            # Capping stair facing inward toward the wall
            if buttress_top + 1 < floor_y and not is_corner:
                if odx > 0:
                    facing = "w"
                elif odx < 0:
                    facing = "e"
                elif odz > 0:
                    facing = "n"
                else:
                    facing = "s"
                if f"{stair_base}_stairs:{facing}" in REGISTRY:
                    build.place_stair(bx, buttress_top + 1, bz, stair_base, facing=facing)
                    placed += 1

        # Battered retaining wall widens outward with depth
        if style == "retaining" and drop >= 4:
            for y in range(gy - embed_depth, floor_y - 2):
                depth_below = (floor_y - 1) - y
                outset = min(3, depth_below // 3)
                for step in range(1, outset + 1):
                    rx = x + (odx * step if odx != 0 else 0)
                    rz = z + (odz * step if odz != 0 else 0)
                    build.set(rx, y, rz, _pick_masonry(rx, y, rz, gy))
                    placed += 1

    # Fill interior support pad 1 block beneath floor_y so no hollow underside shows
    for (x, z) in cells:
        if (x, z) not in perimeter and hf.at(x, z) < floor_y - 1:
            build.set(x, floor_y - 1, z, wall_block)
            placed += 1

    return placed


# ---------------------------------------------------------------------------
# Point-to-Point Parametric Bridges & Grand Stairways
# ---------------------------------------------------------------------------

def _basis_for_segment(
    p0: Tuple[int, int, int],
    p1: Tuple[int, int, int],
) -> Tuple[float, float, float, float, float]:
    """Return horizontal length L, forward unit (fx, fz), and right unit (rx, rz)."""
    dx = p1[0] - p0[0]
    dz = p1[2] - p0[2]
    horiz = math.hypot(dx, dz)
    if horiz < 1e-6:
        return 0.0, 1.0, 0.0, 0.0, 1.0
    fx, fz = dx / horiz, dz / horiz
    rx, rz = -fz, fx
    return horiz, fx, fz, rx, rz


def build_arched_bridge(
    build: Build,
    p0: Tuple[int, int, int],
    p1: Tuple[int, int, int],
    width: int = 5,
    spans: int = 2,
    arch_rise: int = 5,
    deck_crown: int = 1,
    deck_block: str = "stone_brick",
    deck_trim: str = "chiseled_stone_brick",
    arch_block: str = "deepslate_bricks",
    parapet_block: str = "cobblestone_wall",
    pillar_block: str = "stone_brick",
    lamp_block: str = "lantern",
    hf: Optional[HeightField] = None,
    default_pier_bottom: Optional[int] = None,
    ground_end_piers: bool = True,
) -> int:
    """Build a multi-span Gothic/masonry arched bridge between any two 3D points."""
    horiz, fx, fz, rx, rz = _basis_for_segment(p0, p1)
    if horiz < 2.0:
        return 0

    arch_blk = arch_block if arch_block in REGISTRY else "stone_brick"
    lamp_blk = lamp_block if lamp_block in REGISTRY else "glowstone"
    parapet_blk = parapet_block if parapet_block in REGISTRY else "cobblestone_wall"
    half_w = width * 0.5
    steps = max(2, int(math.ceil(horiz * 2.0)))
    pier_bot_fallback = (
        default_pier_bottom
        if default_pier_bottom is not None
        else min(p0[1], p1[1]) - arch_rise - 5
    )

    placed = 0
    pier_ts = [k / spans for k in range(spans + 1)]

    for i in range(steps + 1):
        t = i / steps
        cx = p0[0] + (p1[0] - p0[0]) * t
        cz = p0[2] + (p1[2] - p0[2]) * t
        # Gentle camelback crown along the bridge deck
        deck_y = int(round(p0[1] + (p1[1] - p0[1]) * t + math.sin(math.pi * t) * deck_crown))

        # Local span coordinate u in [0, 1] for underside arch profile
        span_u = (t * spans) % 1.0
        if t >= 1.0 - 1e-6:
            span_u = 1.0
        # Pointed Gothic-ish arch profile: steeper crown than a pure semicircle
        dist_from_mid = abs(span_u - 0.5) * 2.0  # 0 at crown, 1 at pier
        arch_soffit_offset = int(round(arch_rise * (1.0 - math.pow(1.0 - dist_from_mid, 0.72))))
        soffit_y = deck_y - 1 - arch_soffit_offset

        w_steps = max(1, int(math.ceil(width * 2)))
        for wi in range(w_steps + 1):
            lat = -half_w + (wi / w_steps) * width
            bx = int(round(cx + rx * lat))
            bz = int(round(cz + rz * lat))
            is_edge = (wi == 0 or wi == w_steps)

            # Deck surface
            build.set(bx, deck_y, bz, deck_trim if is_edge else deck_block)
            placed += 1

            # Spandrel masonry & arch ring beneath deck
            for y in range(soffit_y, deck_y):
                blk = arch_blk if (y == soffit_y or is_edge) else deck_block
                build.set(bx, y, bz, blk)
                placed += 1

            # Parapet balustrade on outer edges
            if is_edge:
                build.set(bx, deck_y + 1, bz, parapet_blk)
                placed += 1
            else:
                # Clear headroom above deck
                for cy_air in range(deck_y + 1, deck_y + 4):
                    if build.get(bx, cy_air, bz) is not None:
                        build.clear(bx, cy_air, bz, bx, cy_air, bz)

    # Build grounded piers and lamp posts at span junctions
    for idx_p, pt in enumerate(pier_ts):
        px = p0[0] + (p1[0] - p0[0]) * pt
        pz = p0[2] + (p1[2] - p0[2]) * pt
        deck_y = int(round(p0[1] + (p1[1] - p0[1]) * pt + math.sin(math.pi * pt) * deck_crown))
        is_end = idx_p == 0 or idx_p == len(pier_ts) - 1

        for lat_i in range(-int(math.ceil(half_w)), int(math.ceil(half_w)) + 1):
            for fwd_i in (-1, 0, 1):
                bx = int(round(px + rx * lat_i + fx * fwd_i))
                bz = int(round(pz + rz * lat_i + fz * fwd_i))
                if is_end and not ground_end_piers:
                    bot_y = deck_y - arch_rise - 1
                elif hf is not None and (bx, bz) in hf.heights:
                    bot_y = hf.at(bx, bz) - 2
                else:
                    bot_y = pier_bot_fallback
                for y in range(bot_y, deck_y):
                    build.set(bx, y, bz, pillar_block)
                    placed += 1

        # Twin lantern posts atop each pier edge
        for sign in (-1.0, 1.0):
            lx = int(round(px + rx * sign * half_w))
            lz = int(round(pz + rz * sign * half_w))
            build.set(lx, deck_y + 1, lz, deck_trim)
            build.set(lx, deck_y + 2, lz, parapet_blk)
            build.set(lx, deck_y + 3, lz, lamp_blk)
            placed += 3

    return placed


def build_suspension_bridge(
    build: Build,
    p0: Tuple[int, int, int],
    p1: Tuple[int, int, int],
    width: int = 3,
    sag: float = 2.5,
    tower_height: int = 7,
    deck_block: str = "spruce_slab",
    edge_block: str = "spruce_planks",
    tower_block: str = "spruce_log",
    cable_block: str = "chain",
    railing_block: str = "oak_fence",
    lamp_block: str = "lantern_hanging",
    hf: Optional[HeightField] = None,
) -> int:
    """Build a catenary suspension bridge with twin anchor towers and hanging cables."""
    horiz, fx, fz, rx, rz = _basis_for_segment(p0, p1)
    if horiz < 3.0:
        return 0

    cable_blk = cable_block if cable_block in REGISTRY else "iron_bars"
    lamp_blk = lamp_block if lamp_block in REGISTRY else "lantern"
    if lamp_blk not in REGISTRY:
        lamp_blk = "glowstone"
    half_w = width * 0.5
    steps = max(4, int(math.ceil(horiz * 2.0)))
    placed = 0

    # Anchor towers at p0 and p1
    for anchor in (p0, p1):
        ax, ay, az = anchor
        for sign in (-1.0, 1.0):
            tx = int(round(ax + rx * sign * (half_w + 0.5)))
            tz = int(round(az + rz * sign * (half_w + 0.5)))
            bot_y = (hf.at(tx, tz) - 2) if hf is not None else ay - 4
            for y in range(bot_y, ay + tower_height + 1):
                build.set(tx, y, tz, tower_block)
                placed += 1
        # Overhead crossbar + central hanging lantern
        top_y = ay + tower_height
        for wi in range(-int(math.ceil(half_w + 1)), int(math.ceil(half_w + 1)) + 1):
            bx = int(round(ax + rx * wi))
            bz = int(round(az + rz * wi))
            build.set(bx, top_y, bz, edge_block)
            placed += 1
        build.set(ax, top_y - 1, az, lamp_blk)
        placed += 1

    # Catenary deck, railings, main cables, and vertical hangers
    for i in range(steps + 1):
        t = i / steps
        cx = p0[0] + (p1[0] - p0[0]) * t
        cz = p0[2] + (p1[2] - p0[2]) * t
        base_y = p0[1] + (p1[1] - p0[1]) * t
        parabola = 4.0 * t * (1.0 - t)  # 0 at ends, 1 at center
        deck_y = int(round(base_y - sag * parabola))

        # Main suspension cable drops from tower_height down toward deck+2 at midspan
        cable_y = int(round(base_y + tower_height * (1.0 - 0.78 * parabola)))

        w_steps = max(1, int(math.ceil(width * 2)))
        for wi in range(w_steps + 1):
            lat = -half_w + (wi / w_steps) * width
            bx = int(round(cx + rx * lat))
            bz = int(round(cz + rz * lat))
            is_edge = (wi == 0 or wi == w_steps)
            build.set(bx, deck_y, bz, edge_block if is_edge else deck_block)
            placed += 1
            if is_edge:
                build.set(bx, deck_y + 1, bz, railing_block)
                build.set(bx, cable_y, bz, cable_blk)
                placed += 2
                # Vertical hanger rods every ~3 blocks
                if i % 6 == 0 and cable_y > deck_y + 2:
                    for hy in range(deck_y + 2, cable_y):
                        build.set(bx, hy, bz, cable_blk)
                        placed += 1

    return placed


def build_grand_stairway(
    build: Build,
    p0: Tuple[int, int, int],
    p1: Tuple[int, int, int],
    width: int = 5,
    stair_base: str = "stone_brick",
    landing_block: str = "chiseled_stone_brick",
    under_block: str = "stone_brick",
    balustrade_block: str = "cobblestone_wall",
    lamp_block: str = "lantern",
    hf: Optional[HeightField] = None,
) -> int:
    """Build a grounded grand stairway with balustrades and lanterns from p0 to p1."""
    # Ensure we step upward from low to high
    low, high = (p0, p1) if p0[1] <= p1[1] else (p1, p0)
    horiz, fx, fz, rx, rz = _basis_for_segment(low, high)
    if horiz < 1.0:
        return 0

    # Determine dominant cardinal facing for stair orientation
    if abs(fx) >= abs(fz):
        facing = "e" if fx > 0 else "w"
    else:
        facing = "s" if fz > 0 else "n"

    lamp_blk = lamp_block if lamp_block in REGISTRY else "glowstone"
    has_stair = f"{stair_base}_stairs:{facing}" in REGISTRY
    half_w = width * 0.5
    steps = max(2, int(math.ceil(horiz * 1.5)))
    placed = 0
    prev_y = low[1]

    for i in range(steps + 1):
        t = i / steps
        cx = low[0] + (high[0] - low[0]) * t
        cz = low[2] + (high[2] - low[2]) * t
        y = int(round(low[1] + (high[1] - low[1]) * t))
        is_step_up = y > prev_y
        prev_y = y

        w_steps = max(1, int(math.ceil(width * 2)))
        for wi in range(w_steps + 1):
            lat = -half_w + (wi / w_steps) * width
            bx = int(round(cx + rx * lat))
            bz = int(round(cz + rz * lat))
            is_edge = (wi == 0 or wi == w_steps)

            if is_edge:
                build.set(bx, y, bz, landing_block)
                build.set(bx, y + 1, bz, balustrade_block)
                placed += 2
                if i % 8 == 0 or i == steps:
                    build.set(bx, y + 2, bz, lamp_blk)
                    placed += 1
            else:
                if is_step_up and has_stair:
                    build.place_stair(bx, y, bz, stair_base, facing=facing)
                else:
                    build.set(bx, y, bz, landing_block if (i == 0 or i == steps) else under_block)
                placed += 1

            # Ground masonry underneath the stairway
            bot_y = (hf.at(bx, bz) - 1) if hf is not None else low[1] - 2
            for gy in range(bot_y, y):
                build.set(bx, gy, bz, under_block)
                placed += 1

    return placed
