"""Advanced 3D geometry primitives, procedural surface brushes, and Stage 2 auto-detailers for GTNH builds.

Provides:
- Curves & Vaults: dome, pointed_arch, groin_vault, polygon_extrude, spiral_stair, catenary_bridge, CSG carving
- Procedural Brushes: GradientBrush, NoiseBlendBrush, apply_brush, weather_edges, feather_seam
- Stage 2 Auto-Detailers: auto_light_dark_spots (zero-dark-tile EnderIO painted glowstone), auto_micro_trim
"""

from __future__ import annotations

import math
from typing import Callable, Iterable, List, Optional, Sequence, Set, Tuple

from mc_blocks import REGISTRY
from mc_dsl import Build


# ---------------------------------------------------------------------------
# Deterministic 3D hash for organic masonry gradients & weathering
# ---------------------------------------------------------------------------
def hash3(x: int, y: int, z: int, seed: int = 1337) -> float:
    n = (x * 374761393 + y * 668265263 + z * 2147483647 + seed * 1442695041) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    n = (n ^ (n >> 16)) & 0xFFFFFFFF
    return n / 4294967296.0


# ---------------------------------------------------------------------------
# 1. Procedural Surface Brushes
# ---------------------------------------------------------------------------
class GradientBrush:
    """Vertical (or custom-axis) multi-stop organic gradient brush usable directly with Build.fill(pattern=...)."""

    def __init__(
        self,
        stops: Sequence[str],
        y_min: float,
        y_max: float,
        *,
        jitter: float = 0.22,
        cluster: int = 2,
        seed: int = 1337,
    ) -> None:
        if not stops:
            raise ValueError("GradientBrush requires at least one material stop.")
        self.stops = list(stops)
        self.y_min = float(y_min)
        self.y_max = float(max(y_max, y_min + 1e-4))
        self.jitter = float(jitter)
        self.cluster = max(1, int(cluster))
        self.seed = int(seed)

    def __call__(self, x: int, y: int, z: int) -> str:
        t = (y - self.y_min) / (self.y_max - self.y_min)
        c = self.cluster
        coarse = (hash3(x // c, y // c, z // c, self.seed + 17) - 0.5) * self.jitter * 1.25
        fine = (hash3(x, y, z, self.seed) - 0.5) * self.jitter
        val = max(0.0, min(0.9999, t + coarse + fine))
        return self.stops[int(val * len(self.stops))]


class NoiseBlendBrush:
    """Clustered multi-block weighted texture blend brush for natural stone/masonry variation."""

    def __init__(self, weighted_stops: Sequence[Tuple[str, float]], *, cluster: int = 2, seed: int = 2027) -> None:
        total = sum(w for _, w in weighted_stops)
        if total <= 0:
            raise ValueError("NoiseBlendBrush total weight must be > 0.")
        self.cdf: List[Tuple[float, str]] = []
        acc = 0.0
        for mat, w in weighted_stops:
            acc += w / total
            self.cdf.append((acc, mat))
        self.cluster = max(1, int(cluster))
        self.seed = int(seed)

    def __call__(self, x: int, y: int, z: int) -> str:
        c = self.cluster
        r = 0.65 * hash3(x // c, y // c, z // c, self.seed) + 0.35 * hash3(x, y, z, self.seed + 91)
        for thresh, mat in self.cdf:
            if r <= thresh:
                return mat
        return self.cdf[-1][1]


def apply_brush(
    b: Build,
    brush: Callable[[int, int, int], Optional[str]],
    *,
    only_blocks: Optional[Iterable[str]] = None,
    bounds: Optional[Tuple[int, int, int, int, int, int]] = None,
) -> int:
    """Repaint existing Stage 1 voxels matching `only_blocks` (and optional bounds) using `brush(x, y, z)`."""
    allowed: Optional[Set[str]] = None
    if only_blocks is not None:
        allowed = {b.resolve(tok).alias for tok in only_blocks}
    changed = 0
    for (x, y, z), alias in list(b.voxels.items()):
        if allowed is not None and alias not in allowed:
            continue
        if bounds is not None:
            x1, y1, z1, x2, y2, z2 = bounds
            if not (x1 <= x <= x2 and y1 <= y <= y2 and z1 <= z <= z2):
                continue
        new_tok = brush(x, y, z)
        if new_tok is not None:
            b.set(x, y, z, new_tok)
            changed += 1
    return changed


def weather_edges(
    b: Build,
    target_blocks: Iterable[str],
    replacement: str,
    *,
    chance: float = 0.35,
    min_exposed_faces: int = 2,
    seed: int = 4242,
) -> int:
    """Replace exposed masonry edges/corners (with >= min_exposed_faces air neighbors) for realistic weathering."""
    targets = {b.resolve(tok).alias for tok in target_blocks}
    rep_alias = b.resolve(replacement).alias
    occupied = set(b.voxels.keys()) | set(b.tile_entities.keys())
    to_change: List[Tuple[int, int, int]] = []
    for (x, y, z), alias in b.voxels.items():
        if alias not in targets:
            continue
        exposed = sum(
            1
            for dx, dy, dz in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))
            if (x + dx, y + dy, z + dz) not in occupied
        )
        if exposed >= min_exposed_faces and hash3(x, y, z, seed) < chance:
            to_change.append((x, y, z))
    for pos in to_change:
        b.voxels[pos] = rep_alias
    return len(to_change)


def feather_seam(
    b: Build,
    glow_blocks: Iterable[str],
    halo_blocks: Sequence[str],
    *,
    replace_only: Optional[Iterable[str]] = None,
    chance: float = 0.75,
    seed: int = 7777,
) -> int:
    """Feather glowing conduit blocks by replacing adjacent solid masonry with halo accent blocks."""
    glow_set = {b.resolve(tok).alias for tok in glow_blocks}
    halo_aliases = [b.resolve(tok).alias for tok in halo_blocks]
    rep_set = {b.resolve(tok).alias for tok in replace_only} if replace_only is not None else None
    glow_positions = [pos for pos, a in b.voxels.items() if a in glow_set]
    changed = 0
    for gx, gy, gz in glow_positions:
        for dx, dy, dz in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
            np = (gx + dx, gy + dy, gz + dz)
            cur = b.voxels.get(np)
            if cur is None or cur in glow_set or cur in halo_aliases:
                continue
            if rep_set is not None and cur not in rep_set:
                continue
            r = hash3(np[0], np[1], np[2], seed)
            if r < chance:
                b.voxels[np] = halo_aliases[int((r / max(chance, 1e-6)) * len(halo_aliases)) % len(halo_aliases)]
                changed += 1
    return changed


# ---------------------------------------------------------------------------
# 2. 3D Curves, Vaults, Domes, Polygons, Spirals & CSG Carving
# ---------------------------------------------------------------------------
def _pick_mat(mat: str | Callable[[int, int, int], Optional[str]], x: int, y: int, z: int) -> Optional[str]:
    return mat(x, y, z) if callable(mat) else mat


def polygon_extrude(
    b: Build,
    cx: float,
    cz: float,
    radius: float,
    sides: int,
    y1: int,
    y2: int,
    material: str | Callable[[int, int, int], Optional[str]],
    *,
    hollow: bool = True,
    wall_thickness: float = 1.15,
    rot_deg: float = 0.0,
    floor: Optional[str | Callable[[int, int, int], Optional[str]]] = None,
    ceiling: Optional[str | Callable[[int, int, int], Optional[str]]] = None,
) -> None:
    """Extrude a regular N-gon (octagon, hexagon, circle when sides>=24) from y1..y2."""
    ya, yb = min(y1, y2), max(y1, y2)
    r_outer = float(radius)
    r_inner = max(0.0, r_outer - wall_thickness)
    rot_rad = math.radians(rot_deg)
    # Precompute inward apothem normals for exact convex polygon half-space test
    apothem_outer = r_outer * math.cos(math.pi / sides)
    apothem_inner = r_inner * math.cos(math.pi / sides)
    normals = [
        (math.cos(rot_rad + (2.0 * math.pi * i + math.pi) / sides), math.sin(rot_rad + (2.0 * math.pi * i + math.pi) / sides))
        for i in range(sides)
    ]

    ri = int(math.ceil(r_outer)) + 1
    x0, x1 = int(math.floor(cx)) - ri, int(math.ceil(cx)) + ri
    z0, z1 = int(math.floor(cz)) - ri, int(math.ceil(cz)) + ri

    for x in range(x0, x1 + 1):
        dx = x - cx
        for z in range(z0, z1 + 1):
            dz = z - cz
            max_proj = max(dx * nx + dz * nz for nx, nz in normals)
            if max_proj > apothem_outer + 0.05:
                continue
            in_shell = (not hollow) or (max_proj >= apothem_inner - 0.05)
            for y in range(ya, yb + 1):
                if in_shell:
                    b.set(x, y, z, _pick_mat(material, x, y, z))
                elif floor is not None and y == ya:
                    b.set(x, y, z, _pick_mat(floor, x, y, z))
                elif ceiling is not None and y == yb:
                    b.set(x, y, z, _pick_mat(ceiling, x, y, z))


def dome(
    b: Build,
    cx: float,
    y_base: int,
    cz: float,
    radius: float,
    material: str | Callable[[int, int, int], Optional[str]],
    *,
    height: Optional[float] = None,
    hollow: bool = True,
    oculus_radius: float = 0.0,
    rib_material: Optional[str] = None,
    rib_count: int = 8,
) -> int:
    """Build a hemispherical or elliptical dome with optional oculus opening and radial ribs. Returns peak Y."""
    rx = float(radius)
    ry = float(height if height is not None else radius)
    ri = int(math.ceil(rx)) + 1
    hi = int(math.ceil(ry))
    for dy in range(0, hi + 1):
        y = y_base + dy
        for dx in range(-ri, ri + 1):
            for dz in range(-ri, ri + 1):
                hdist = math.hypot(dx, dz)
                if oculus_radius > 0 and dy >= hi - 2 and hdist < oculus_radius:
                    continue
                e = math.sqrt((dx / rx) ** 2 + (dz / rx) ** 2 + (dy / ry) ** 2)
                if e > 1.02:
                    continue
                if hollow and e < 1.0 - (1.25 / max(rx, ry)):
                    continue
                x, z = int(round(cx + dx)), int(round(cz + dz))
                is_rib = False
                if rib_material and rib_count > 0 and hdist > 0.75:
                    ang = (math.atan2(dz, dx) + math.pi) % (2.0 * math.pi / rib_count)
                    dist_to_ray = hdist * abs(math.sin(min(ang, (2.0 * math.pi / rib_count) - ang)))
                    if dist_to_ray <= 0.62:
                        is_rib = True
                b.set(x, y, z, rib_material if is_rib else _pick_mat(material, x, y, z))
    return y_base + hi


def pointed_arch(
    b: Build,
    a1: int,
    a2: int,
    y_base: int,
    y_peak: int,
    fixed_coord: int,
    material: str | Callable[[int, int, int], Optional[str]],
    *,
    axis: str = "x",
    thickness: int = 1,
    spandrel_fill: Optional[str | Callable[[int, int, int], Optional[str]]] = None,
) -> None:
    """Build a true Gothic pointed arch spanning a1..a2 along `axis` ('x' or 'z') at `fixed_coord`."""
    lo, hi = min(a1, a2), max(a1, a2)
    mid = (lo + hi) * 0.5
    half = max(1.0, (hi - lo) * 0.5)
    arch_h = max(1.0, float(y_peak - y_base))

    for t_off in range(thickness):
        fc = fixed_coord + t_off
        for a in range(lo, hi + 1):
            # Pointed Gothic profile: y(u) = y_base + arch_h * (1 - u^1.65) where u = |a - mid| / half
            u = abs(a - mid) / half
            y_curve = y_base + arch_h * math.sqrt(max(0.0, 1.0 - (u ** 1.75)))
            yi = int(round(y_curve))
            for y in range(y_base, y_peak + 1):
                x, z = (a, fc) if axis == "x" else (fc, a)
                if a in (lo, hi) or abs(y - yi) <= 0:
                    b.set(x, y, z, _pick_mat(material, x, y, z))
                elif spandrel_fill is not None and y > yi:
                    b.set(x, y, z, _pick_mat(spandrel_fill, x, y, z))


def groin_vault(
    b: Build,
    x1: int,
    x2: int,
    z1: int,
    z2: int,
    y_spring: int,
    y_peak: int,
    vault_material: str | Callable[[int, int, int], Optional[str]],
    *,
    rib_material: Optional[str] = None,
) -> None:
    """Build a ribbed groin vault (intersecting barrel vaults along X and Z) spanning x1..x2, z1..z2."""
    xa, xb = min(x1, x2), max(x1, x2)
    za, zb = min(z1, z2), max(z1, z2)
    cx, cz = (xa + xb) * 0.5, (za + zb) * 0.5
    rx, rz = max(1.0, (xb - xa) * 0.5), max(1.0, (zb - za) * 0.5)
    h = max(1.0, float(y_peak - y_spring))

    for x in range(xa, xb + 1):
        ux = min(1.0, abs(x - cx) / rx)
        for z in range(za, zb + 1):
            uz = min(1.0, abs(z - cz) / rz)
            # Groin vault height = max of the two orthogonal barrel arches
            hx = math.sqrt(max(0.0, 1.0 - ux * ux))
            hz = math.sqrt(max(0.0, 1.0 - uz * uz))
            y = y_spring + int(round(h * max(hx, hz)))
            is_diag_rib = rib_material is not None and (abs(ux - uz) <= 0.14 or x in (xa, xb) or z in (za, zb))
            b.set(x, y, z, rib_material if is_diag_rib else _pick_mat(vault_material, x, y, z))


def spiral_stair(
    b: Build,
    cx: int,
    cz: int,
    y1: int,
    y2: int,
    radius: int,
    slab_material: str,
    *,
    center_pillar: Optional[str] = None,
    outer_rail: Optional[str] = None,
    clockwise: bool = True,
    steps_per_turn: int = 16,
) -> None:
    """Build a walkable spiral staircase ascending from y1..y2 around (cx, cz)."""
    ya, yb = min(y1, y2), max(y1, y2)
    if center_pillar:
        b.pillar(cx, cz, ya, yb + 2, center_pillar)

    total_half_steps = (yb - ya) * 2
    sgn = 1.0 if clockwise else -1.0
    for hs in range(total_half_steps + 1):
        y = ya + (hs // 2)
        is_top = (hs % 2) == 1
        ang = sgn * (2.0 * math.pi * hs) / max(8, steps_per_turn)
        # Sweep radial tread from r=1..radius
        for r in range(1, radius + 1):
            for da in (-0.12, 0.0, 0.12):
                x = cx + int(round(r * math.cos(ang + da)))
                z = cz + int(round(r * math.sin(ang + da)))
                if (x, z) == (cx, cz):
                    continue
                b.place_slab(x, y, z, slab_material, top=is_top)
                # Ensure 3-block headroom above tread
                b.set(x, y + 1, z, None)
                b.set(x, y + 2, z, None)
                b.set(x, y + 3, z, None)
        if outer_rail:
            rx = cx + int(round((radius + 0.6) * math.cos(ang)))
            rz = cz + int(round((radius + 0.6) * math.sin(ang)))
            b.set(rx, y + 1, rz, outer_rail)


def catenary_bridge(
    b: Build,
    x1: int,
    y1: int,
    z1: int,
    x2: int,
    y2: int,
    z2: int,
    width: int,
    deck_material: str,
    *,
    arch_rise: float = 2.5,
    arch_material: Optional[str] = None,
    rail_material: Optional[str] = None,
) -> None:
    """Build a gently arched stone/timber bridge connecting (x1,y1,z1) to (x2,y2,z2)."""
    dx, dz = x2 - x1, z2 - z1
    dist = max(1.0, math.hypot(dx, dz))
    steps = int(math.ceil(dist * 2.0))
    # Perpendicular horizontal unit vector for width
    px, pz = -dz / dist, dx / dist
    half_w = (width - 1) * 0.5

    for i in range(steps + 1):
        t = i / steps
        gx = x1 + dx * t
        gz = z1 + dz * t
        # Parabolic arch deck rise: 4*t*(1-t) peaks at t=0.5
        deck_y = int(round(y1 + (y2 - y1) * t + arch_rise * 4.0 * t * (1.0 - t)))
        for wi in range(width):
            off = wi - half_w
            bx = int(round(gx + px * off))
            bz = int(round(gz + pz * off))
            b.set(bx, deck_y, bz, deck_material)
            if arch_material:
                b.set(bx, deck_y - 1, bz, arch_material)
            if rail_material and wi in (0, width - 1):
                b.set(bx, deck_y + 1, bz, rail_material)


def carve_sphere(b: Build, cx: float, cy: float, cz: float, radius: float) -> int:
    """CSG subtraction: remove all blocks/TEs within a sphere."""
    r2 = radius * radius
    removed = 0
    for pos in list(b.voxels.keys()) + list(b.tile_entities.keys()):
        if (pos[0] - cx) ** 2 + (pos[1] - cy) ** 2 + (pos[2] - cz) ** 2 <= r2:
            b.set(pos[0], pos[1], pos[2], None)
            removed += 1
    return removed


def carve_cylinder(b: Build, cx: float, cz: float, y1: int, y2: int, radius: float) -> int:
    """CSG subtraction: remove all blocks/TEs within a vertical cylinder y1..y2."""
    ya, yb = min(y1, y2), max(y1, y2)
    r2 = radius * radius
    removed = 0
    for pos in list(b.voxels.keys()) + list(b.tile_entities.keys()):
        if ya <= pos[1] <= yb and (pos[0] - cx) ** 2 + (pos[2] - cz) ** 2 <= r2:
            b.set(pos[0], pos[1], pos[2], None)
            removed += 1
    return removed


# ---------------------------------------------------------------------------
# 3. Stage 2 Auto-Detailers
# ---------------------------------------------------------------------------
def auto_light_dark_spots(
    b: Build,
    *,
    mode: str = "enderio_painted",
    stage1_lamp: str = "glowstone",
    max_lights: int = 64,
) -> int:
    """Iteratively eliminate mob-spawn dark spots (< 8 light) by placing flush EnderIO Painted Glowstone (or Stage 1 lamps).

    In 'enderio_painted' mode, each chosen dark floor block is converted into an EnderIO Painted Glowstone
    painted with that exact floor block's material — zero visual disruption, light=15!
    """
    placed = 0
    for _ in range(max_lights):
        dark = b.find_dark_interior_tiles()
        if not dark:
            break
        # Pick the darkest tile (tie-break closest to centroid of dark cluster for minimal lamp count)
        cx = sum(t[0] for t in dark) / len(dark)
        cz = sum(t[2] for t in dark) / len(dark)
        tx, ty, tz, _ = min(dark, key=lambda t: (t[3], (t[0] - cx) ** 2 + (t[2] - cz) ** 2))
        floor_alias = b.voxels.get((tx, ty, tz))
        if mode == "enderio_painted" and floor_alias:
            b.enderio_painted(tx, ty, tz, "glowstone", floor_alias)
        else:
            b.set(tx, ty, tz, stage1_lamp)
        placed += 1
    return placed


def auto_micro_trim(
    b: Build,
    *,
    cornice_material: Optional[str] = "@trim",
    wainscot_material: Optional[str] = None,
    cap_material: Optional[str] = None,
    thickness: int = 1,
) -> int:
    """Automatically add Stage 2 Forge Microblock interior crown molding and/or wainscoting along wall edges.

    Scans empty interior air cells that are adjacent to an opaque wall on N/S/E/W AND adjacent to
    an opaque ceiling (for cornice) or floor (for wainscoting).
    """
    (min_x, min_y, min_z), (max_x, max_y, max_z) = b.bounds()
    occupied = set(b.voxels.keys()) | set(b.tile_entities.keys())

    def is_solid(x: int, y: int, z: int) -> bool:
        sp = b.get(x, y, z)
        return sp is not None and sp.occludes

    added = 0
    dirs = (("n", 0, -1), ("s", 0, 1), ("w", -1, 0), ("e", 1, 0))
    for x in range(min_x + 1, max_x):
        for y in range(min_y + 1, max_y):
            for z in range(min_z + 1, max_z):
                if (x, y, z) in occupied:
                    continue
                # Must be roofed (interior)
                if not any((x, ry, z) in occupied for ry in range(y + 1, max_y + 1)):
                    continue
                has_ceil = is_solid(x, y + 1, z)
                has_floor = is_solid(x, y - 1, z)
                if not has_ceil and not has_floor:
                    continue
                for face, dx, dz in dirs:
                    if not is_solid(x + dx, y, z + dz):
                        continue
                    if has_ceil and cornice_material:
                        b.micro_strip(x, y, z, f"top_{face}", cornice_material, thickness=thickness)
                        added += 1
                    if has_floor and wainscot_material:
                        b.micro_cover(x, y, z, face, wainscot_material, thickness=thickness)
                        if cap_material:
                            b.micro_strip(x, y, z, f"top_{face}", cap_material, thickness=min(2, thickness + 1))
                        added += 1
    return added
