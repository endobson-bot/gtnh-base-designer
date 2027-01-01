"""Signed Distance Field (SDF) modeling & auto-normal stair/slab/slope fitting for GTNH builds.

Allows designing smooth, organic, and complex 3D architecture mathematically:
- Primitives: sphere, ellipsoid, box, round_box, cylinder, cone, torus, capsule, octagonal_prism
- CSG & Smooth Booleans: union, subtract, intersect, smooth_union(k), smooth_subtract(k), shell(t)
- Domain Warps: translate, scale, rotate_y, twist_y, taper_y, bend_x, repeat_xz, mirror_x/z
- Auto-Normal Fitting: computes central-difference surface normal ∇f(x,y,z) and automatically
  places oriented stairs, slabs, Carpenter's Blocks slopes, or ArchitectureCraft roof tiles!
"""

from __future__ import annotations

import math
from typing import Callable, Optional, Tuple

from mc_dsl import Build

SDFFunc = Callable[[float, float, float], float]


# ---------------------------------------------------------------------------
# 1. SDF Primitives (negative inside, 0 on surface, positive outside)
# ---------------------------------------------------------------------------
def sd_sphere(cx: float, cy: float, cz: float, r: float) -> SDFFunc:
    def f(x: float, y: float, z: float) -> float:
        return math.sqrt((x - cx) ** 2 + (y - cy) ** 2 + (z - cz) ** 2) - r
    return f


def sd_ellipsoid(cx: float, cy: float, cz: float, rx: float, ry: float, rz: float) -> SDFFunc:
    def f(x: float, y: float, z: float) -> float:
        px, py, pz = (x - cx) / rx, (y - cy) / ry, (z - cz) / rz
        k0 = math.sqrt(px * px + py * py + pz * pz)
        if k0 < 1e-6:
            return -min(rx, ry, rz)
        k1 = math.sqrt((px / rx) ** 2 + (py / ry) ** 2 + (pz / rz) ** 2)
        return k0 * (k0 - 1.0) / max(k1, 1e-6)
    return f


def sd_box(cx: float, cy: float, cz: float, hx: float, hy: float, hz: float) -> SDFFunc:
    def f(x: float, y: float, z: float) -> float:
        qx = abs(x - cx) - hx
        qy = abs(y - cy) - hy
        qz = abs(z - cz) - hz
        outside = math.sqrt(max(qx, 0.0) ** 2 + max(qy, 0.0) ** 2 + max(qz, 0.0) ** 2)
        inside = min(max(qx, qy, qz), 0.0)
        return outside + inside
    return f


def sd_round_box(cx: float, cy: float, cz: float, hx: float, hy: float, hz: float, r: float) -> SDFFunc:
    inner = sd_box(cx, cy, cz, max(0.0, hx - r), max(0.0, hy - r), max(0.0, hz - r))
    return lambda x, y, z: inner(x, y, z) - r


def sd_cylinder(cx: float, cz: float, y1: float, y2: float, r: float) -> SDFFunc:
    ym = 0.5 * (y1 + y2)
    hh = 0.5 * abs(y2 - y1)

    def f(x: float, y: float, z: float) -> float:
        dx = math.hypot(x - cx, z - cz) - r
        dy = abs(y - ym) - hh
        return min(max(dx, dy), 0.0) + math.hypot(max(dx, 0.0), max(dy, 0.0))
    return f


def sd_cone(cx: float, y_base: float, cz: float, r_base: float, height: float) -> SDFFunc:
    """Upward-pointing cone with base at y_base (radius r_base) and apex at y_base + height."""
    h = max(0.1, float(height))
    rb = max(0.1, float(r_base))

    def f(x: float, y: float, z: float) -> float:
        dy = y - y_base
        r_at_y = rb * (1.0 - max(0.0, min(1.0, dy / h)))
        dr = math.hypot(x - cx, z - cz) - r_at_y
        if dy < 0.0:
            return math.hypot(max(dr, 0.0), -dy)
        if dy > h:
            return math.hypot(math.hypot(x - cx, z - cz), dy - h)
        # Scale horizontal distance by cos(slope) for true Euclidean distance
        cos_a = h / math.hypot(h, rb)
        return max(dr * cos_a, -dy, dy - h)
    return f


def sd_torus(cx: float, cy: float, cz: float, major_r: float, minor_r: float, *, axis: str = "y") -> SDFFunc:
    def f(x: float, y: float, z: float) -> float:
        px, py, pz = x - cx, y - cy, z - cz
        if axis == "y":
            q = math.hypot(px, pz) - major_r
            return math.hypot(q, py) - minor_r
        if axis == "x":
            q = math.hypot(py, pz) - major_r
            return math.hypot(q, px) - minor_r
        q = math.hypot(px, py) - major_r
        return math.hypot(q, pz) - minor_r
    return f


def sd_capsule(p1: Tuple[float, float, float], p2: Tuple[float, float, float], r: float) -> SDFFunc:
    ax, ay, az = p1
    bx, by, bz = p2
    bax, bay, baz = bx - ax, by - ay, bz - az
    ba2 = max(1e-6, bax * bax + bay * bay + baz * baz)

    def f(x: float, y: float, z: float) -> float:
        pax, pay, paz = x - ax, y - ay, z - az
        h = max(0.0, min(1.0, (pax * bax + pay * bay + paz * baz) / ba2))
        return math.sqrt((pax - bax * h) ** 2 + (pay - bay * h) ** 2 + (paz - baz * h) ** 2) - r
    return f


def sd_octagonal_prism(cx: float, cz: float, y1: float, y2: float, apothem: float) -> SDFFunc:
    ym = 0.5 * (y1 + y2)
    hh = 0.5 * abs(y2 - y1)
    k = math.sqrt(0.5)

    def f(x: float, y: float, z: float) -> float:
        px, pz = abs(x - cx), abs(z - cz)
        d_oct = max(px, pz, (px + pz) * k) - apothem
        dy = abs(y - ym) - hh
        return min(max(d_oct, dy), 0.0) + math.hypot(max(d_oct, 0.0), max(dy, 0.0))
    return f


# ---------------------------------------------------------------------------
# 2. CSG & Smooth Boolean Operations
# ---------------------------------------------------------------------------
def op_union(*sdfs: SDFFunc) -> SDFFunc:
    return lambda x, y, z: min(s(x, y, z) for s in sdfs)


def op_intersect(*sdfs: SDFFunc) -> SDFFunc:
    return lambda x, y, z: max(s(x, y, z) for s in sdfs)


def op_subtract(base: SDFFunc, cut: SDFFunc) -> SDFFunc:
    return lambda x, y, z: max(base(x, y, z), -cut(x, y, z))


def op_smooth_union(a: SDFFunc, b: SDFFunc, k: float = 1.5) -> SDFFunc:
    """Polynomial smooth-min union creating organic architectural fillets of radius ~k."""
    kk = max(1e-4, float(k))

    def f(x: float, y: float, z: float) -> float:
        d1, d2 = a(x, y, z), b(x, y, z)
        h = max(kk - abs(d1 - d2), 0.0) / kk
        return min(d1, d2) - h * h * kk * 0.25
    return f


def op_smooth_subtract(base: SDFFunc, cut: SDFFunc, k: float = 1.2) -> SDFFunc:
    kk = max(1e-4, float(k))

    def f(x: float, y: float, z: float) -> float:
        d1, d2 = base(x, y, z), cut(x, y, z)
        h = max(kk - abs(-d2 - d1), 0.0) / kk
        return max(d1, -d2) + h * h * kk * 0.25
    return f


def op_shell(sdf: SDFFunc, thickness: float = 1.0) -> SDFFunc:
    half = 0.5 * abs(thickness)
    return lambda x, y, z: abs(sdf(x, y, z)) - half


# ---------------------------------------------------------------------------
# 3. Domain Warps & Symmetry
# ---------------------------------------------------------------------------
def op_translate(sdf: SDFFunc, dx: float, dy: float, dz: float) -> SDFFunc:
    return lambda x, y, z: sdf(x - dx, y - dy, z - dz)


def op_rotate_y(sdf: SDFFunc, angle_deg: float, cx: float = 0.0, cz: float = 0.0) -> SDFFunc:
    rad = math.radians(-angle_deg)
    c, s = math.cos(rad), math.sin(rad)

    def f(x: float, y: float, z: float) -> float:
        lx, lz = x - cx, z - cz
        return sdf(cx + lx * c - lz * s, y, cz + lx * s + lz * c)
    return f


def op_twist_y(sdf: SDFFunc, deg_per_block: float, cx: float = 0.0, cz: float = 0.0, y_origin: float = 0.0) -> SDFFunc:
    """Twist an SDF around the vertical Y axis through (cx, cz) — great for twisted Gothic spires!"""
    rad_per_y = math.radians(deg_per_block)

    def f(x: float, y: float, z: float) -> float:
        ang = -(y - y_origin) * rad_per_y
        c, s = math.cos(ang), math.sin(ang)
        lx, lz = x - cx, z - cz
        return sdf(cx + lx * c - lz * s, y, cz + lx * s + lz * c)
    return f


def op_taper_y(sdf: SDFFunc, y_base: float, rate: float, cx: float = 0.0, cz: float = 0.0) -> SDFFunc:
    """Linearly taper horizontal cross-section as Y increases (e.g. rate=0.03 narrows radius with height)."""
    def f(x: float, y: float, z: float) -> float:
        scale = max(0.15, 1.0 - rate * max(0.0, y - y_base))
        return sdf(cx + (x - cx) / scale, y, cz + (z - cz) / scale) * scale
    return f


def op_mirror_x(sdf: SDFFunc, axis_x: float = 0.0) -> SDFFunc:
    return lambda x, y, z: sdf(axis_x + abs(x - axis_x), y, z)


def op_mirror_z(sdf: SDFFunc, axis_z: float = 0.0) -> SDFFunc:
    return lambda x, y, z: sdf(x, y, axis_z + abs(z - axis_z))


def op_repeat_xz(sdf: SDFFunc, period_x: float, period_z: float) -> SDFFunc:
    def f(x: float, y: float, z: float) -> float:
        rx = ((x + 0.5 * period_x) % period_x) - 0.5 * period_x if period_x > 0 else x
        rz = ((z + 0.5 * period_z) % period_z) - 0.5 * period_z if period_z > 0 else z
        return sdf(rx, y, rz)
    return f


# ---------------------------------------------------------------------------
# 4. Voxelization + Auto-Normal Stair/Slab/Slope Fitting
# ---------------------------------------------------------------------------
def sdf_normal(sdf: SDFFunc, x: float, y: float, z: float, eps: float = 0.5) -> Tuple[float, float, float]:
    nx = sdf(x + eps, y, z) - sdf(x - eps, y, z)
    ny = sdf(x, y + eps, z) - sdf(x, y - eps, z)
    nz = sdf(x, y, z + eps) - sdf(x, y, z - eps)
    mag = math.sqrt(nx * nx + ny * ny + nz * nz)
    if mag < 1e-6:
        return (0.0, 1.0, 0.0)
    return (nx / mag, ny / mag, nz / mag)


def voxelize_sdf(
    b: Build,
    sdf: SDFFunc,
    bounds: Tuple[int, int, int, int, int, int],
    material: str | Callable[[int, int, int], Optional[str]],
    *,
    fit_mode: str = "blocks",  # "blocks" | "stairs" | "carpenters" | "archcraft"
    stair_material: Optional[str] = None,
    slab_material: Optional[str] = None,
    slope_cover: Optional[str] = None,
    surface_threshold: float = 0.0,
    overwrite: bool = True,
) -> int:
    """Sample `sdf` across `bounds=(x1,y1,z1,x2,y2,z2)` and emit voxels + optional normal-fitted stairs/slopes.

    fit_mode:
      - 'blocks': pure solid blocks wherever sdf <= surface_threshold.
      - 'stairs': Stage 1 normal-fitted stairs & slabs on sloped outer surface cells.
      - 'carpenters': Stage 2A Carpenter's Blocks slopes aligned to the true SDF surface normal!
      - 'archcraft': Stage 2A ArchitectureCraft roof_tile shapes aligned to the true SDF surface normal!
    """
    x1, y1, z1, x2, y2, z2 = bounds
    xa, xb = min(x1, x2), max(x1, x2)
    ya, yb = min(y1, y2), max(y1, y2)
    za, zb = min(z1, z2), max(z1, z2)

    placed = 0
    for x in range(xa, xb + 1):
        for y in range(ya, yb + 1):
            for z in range(za, zb + 1):
                d = sdf(float(x), float(y), float(z))
                if d > surface_threshold:
                    continue
                if not overwrite and ((x, y, z) in b.voxels or (x, y, z) in b.tile_entities):
                    continue
                mat = material(x, y, z) if callable(material) else material
                if mat is None:
                    continue

                # Interior solid block (well inside surface) or pure block mode
                if fit_mode == "blocks" or d <= surface_threshold - 0.85:
                    b.set(x, y, z, mat)
                    placed += 1
                    continue

                # Outer surface cell (-0.85 < d <= 0): fit stair / slab / slope to surface normal!
                nx, ny, nz = sdf_normal(sdf, float(x), float(y), float(z))
                horiz = math.hypot(nx, nz)
                # Facing direction = direction the slope ascends toward (opposite of outward horizontal normal!)
                if abs(nx) >= abs(nz):
                    asc_dir = "w" if nx > 0 else "e"
                else:
                    asc_dir = "n" if nz > 0 else "s"

                # Shallow horizontal cap -> slab (if available)
                if fit_mode == "stairs" and slab_material and abs(ny) > 0.86 and horiz < 0.45:
                    b.place_slab(x, y, z, slab_material, top=(ny < 0))
                    placed += 1
                    continue

                # Sloped surface (~25° to ~70°): fit stair, Carpenter's slope, or ArchCraft roof_tile
                if 0.30 <= abs(ny) <= 0.86 and horiz >= 0.30:
                    upside_down = (ny < 0)
                    if fit_mode == "stairs" and stair_material:
                        b.place_stair(x, y, z, stair_material, asc_dir, upside_down=upside_down)
                        placed += 1
                        continue
                    if fit_mode == "carpenters":
                        sname = f"wedge_{asc_dir}_top" if upside_down else f"wedge_{asc_dir}"
                        b.carpenter_slope(x, y, z, sname, slope_cover or mat)
                        placed += 1
                        continue
                    if fit_mode == "archcraft":
                        turn_map = {"s": 0, "w": 1, "n": 2, "e": 3}
                        b.arch_shape(x, y, z, "roof_tile", slope_cover or mat, side=(1 if upside_down else 0), turn=turn_map[asc_dir])
                        placed += 1
                        continue

                b.set(x, y, z, mat)
                placed += 1
    return placed
