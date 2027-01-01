"""Natural sculpted rock pillar (sea-stack crag) for South A (104, 62, 136).

Designed to sit directly on the real South A lakebed (Y=55..59), rise through
the frozen lake (Y=62), and cradle the Grand F2 Void Citadel (`f2_void_citadel_v2.py`)
at Y=88 (41x41 octagonal plinth + 4 cardinal grand staircases out to +-24).

Features:
  - Asymmetric multi-lobe sea-stack silhouette with 3D fBm crag noise, wave-cut
    waist (Y=64..74), cantilevered cliff ledges (Y=75..87), and 4 natural rock
    spurs supporting the cardinal grand staircases (with a slightly broader NW
    approach facing the base's SE terrace).
  - 3 detached satellite sea-stacks / skerries poking out of the frozen lake.
  - Tilted geological stratification (deepslate, cobbled_deepslate, tuff, stone,
    cobblestone, mossy_cobblestone, blackstone) + subtle amethyst/crying_obsidian
    fissures in upper shadow clefts + snow-dusted ledges + hanging wall stalactites.
  - Shell-hollowed interior (3-block minimum wall thickness) for survival-friendly BOM
    and optional hidden cavern inside the spire.

Usage:
  python3 examples/south_a_rock_spire.py --out-dir out/south_a_spire [--with-tower] [--variant void_dual_v2]
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Dict, List, Set, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "dsl"))
sys.path.insert(0, str(REPO_ROOT / "examples"))

from mc_dsl import Build  # noqa: E402
from f2_void_citadel_v2 import build_void_v2, octagon_points  # noqa: E402


# ---------------------------------------------------------------------------
# Smooth 3D value noise & fBm (deterministic, zero external dependencies)
# ---------------------------------------------------------------------------
def _hash_int(x: int, y: int, z: int, seed: int) -> float:
    n = (x * 374761393 + y * 668265263 + z * 2147483647 + seed * 1442695041) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    n = (n ^ (n >> 16)) & 0xFFFFFFFF
    return n / 4294967296.0


def _fade(t: float) -> float:
    return t * t * (3.0 - 2.0 * t)


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def value_noise3(x: float, y: float, z: float, seed: int = 101) -> float:
    xi, yi, zi = math.floor(x), math.floor(y), math.floor(z)
    xf, yf, zf = _fade(x - xi), _fade(y - yi), _fade(z - zi)

    c000 = _hash_int(xi, yi, zi, seed)
    c100 = _hash_int(xi + 1, yi, zi, seed)
    c010 = _hash_int(xi, yi + 1, zi, seed)
    c110 = _hash_int(xi + 1, yi + 1, zi, seed)
    c001 = _hash_int(xi, yi, zi + 1, seed)
    c101 = _hash_int(xi + 1, yi, zi + 1, seed)
    c011 = _hash_int(xi, yi + 1, zi + 1, seed)
    c111 = _hash_int(xi + 1, yi + 1, zi + 1, seed)

    x00 = _lerp(c000, c100, xf)
    x10 = _lerp(c010, c110, xf)
    x01 = _lerp(c001, c101, xf)
    x11 = _lerp(c011, c111, xf)
    y0 = _lerp(x00, x10, yf)
    y1 = _lerp(x01, x11, yf)
    return _lerp(y0, y1, zf) * 2.0 - 1.0  # [-1, 1]


def fbm3(x: float, y: float, z: float, *, octaves: int = 3, seed: int = 101) -> float:
    total = 0.0
    amp = 0.55
    freq = 1.0
    norm = 0.0
    for i in range(octaves):
        total += amp * value_noise3(x * freq, y * freq, z * freq, seed + i * 79)
        norm += amp
        amp *= 0.5
        freq *= 2.05
    return total / norm


# ---------------------------------------------------------------------------
# South A Rock Spire Geometry
# ---------------------------------------------------------------------------
# World reference for South A:
#   Center = (104, 62, 136)
#   Lakebed Y = 55..59, Waterline Y = 62, Tower Plinth Base Y = 88
# We build in local coordinates where y=0 corresponds to world Y=55:
#   local y=0  -> world Y=55 (lakebed root)
#   local y=7  -> world Y=62 (frozen lake surface)
#   local y=32 -> world Y=87 (top rim of rock pillar)
#   local y=33 -> world Y=88 (tower plinth y=0)

WORLD_ORIGIN_Y = 55
WATER_Y = 7       # world Y=62
CROWN_Y = 32      # world Y=87 (tower sits at y=33 -> world Y=88)


def _tower_support_footprint() -> Tuple[Set[Tuple[int, int]], Set[Tuple[int, int]]]:
    """Return (tower_direct_footprint, walkable_plateau_footprint) at y=CROWN_Y."""
    plinth_fill, _ = octagon_points(20, 12)
    direct: Set[Tuple[int, int]] = set(plinth_fill)
    # 4 cardinal grand staircases extend out to +-24, half-width 3 (+1 margin = 4)
    for d in range(20, 26):
        for t in range(-4, 5):
            direct.add((t, d))
            direct.add((t, -d))
            direct.add((d, t))
            direct.add((-d, t))

    # Walkable rocky plateau extending 5-8 blocks outside the plinth & 4-5 blocks past stair landings
    plateau, _ = octagon_points(26, 15)
    plateau = set(plateau) | set(direct)
    for d in range(25, 30):
        for t in range(-6, 7):
            plateau.add((t, d))
            plateau.add((t, -d))
            plateau.add((d, t))
            plateau.add((-d, t))
    return direct, plateau


def _spire_radius_at(theta: float, y: int, *, seed: int = 42) -> float:
    """Compute organic target radius at angle theta and local height y (0..CROWN_Y).

    Wider crag-plateau sea-stack profile:
    - Broad rocky shoals & buttresses anchored in the lakebed (r ~ 31..35 at waterline)
    - Steep, furrowed cliff faces rising to a wide walkable plateau (r ~ 26..29 at crown)
    - Slightly steeper cliff on the N/NW face to preserve open water toward the base shoreline
    """
    t = y / float(CROWN_Y)  # 0 at lakebed (Y=55), 1 at crown (Y=87)

    # Wider plateau crown (~25.5) flaring downward to broad rocky base (~31.5)
    base_r = _lerp(31.5, 25.4, t ** 0.85)
    base_r += 1.4 * math.sin(t * math.pi * 2.0 - 0.5)

    # Keep the NW shore-facing cliff slightly steeper at the waterline so a clean water channel remains
    da_nw = math.atan2(math.sin(theta - (-3.0 * math.pi / 4.0)), math.cos(theta - (-3.0 * math.pi / 4.0)))
    nw_trim = 3.2 * math.exp(-(da_nw * da_nw) / (2.0 * 0.55 * 0.55)) * (1.0 - 0.65 * t)
    base_r -= nw_trim

    # Asymmetric vertical rock ridges & deep gullies
    tw = theta + 0.14 * t
    ribs = (
        3.2 * math.sin(3.0 * tw + 0.9)
        + 2.5 * math.cos(5.0 * tw - 1.1)
        + 1.3 * math.sin(7.0 * tw + 2.3)
    )
    rib_weight = 1.20 - 0.55 * t
    r = base_r + ribs * rib_weight

    # Sweeping natural cliff buttresses under the 4 cardinal staircase aprons
    for ang, strength in [
        (0.0, 4.6),            # East (+X)
        (math.pi, 5.0),        # West (-X)
        (math.pi / 2, 4.6),    # South (+Z)
        (-math.pi / 2, 4.8),   # North (-Z, bridge landing!)
    ]:
        da = math.atan2(math.sin(theta - ang), math.cos(theta - ang))
        sigma = _lerp(0.32, 0.22, t)
        lobe = math.exp(-(da * da) / (2.0 * sigma * sigma))
        spur_taper = _lerp(1.15, 0.95, t)
        r += strength * lobe * spur_taper

    return r


def build_south_a_rock_spire(
    *,
    hollow: bool = True,
    include_water_ring: bool = False,
    seed: int = 42,
) -> Build:
    """Build the sculpted natural rock plateau spire for South A (local y=0..32 -> world Y=55..87)."""
    b = Build("South A Natural Rock Spire (Wide Plateau)")
    direct_top, plateau_top = _tower_support_footprint()

    solid: Set[Tuple[int, int, int]] = set()

    # 1. Primary sculpted volcanic crag volume
    max_r = 40
    for y in range(0, CROWN_Y + 1):
        for x in range(-max_r, max_r + 1):
            for z in range(-max_r, max_r + 1):
                dist = math.hypot(x, z)
                if dist > max_r:
                    continue
                theta = math.atan2(z, x)
                target_r = _spire_radius_at(theta, y, seed=seed)
                n_crag = fbm3(x * 0.08, y * 0.11, z * 0.08, octaves=3, seed=seed)
                n_ledge = fbm3(x * 0.045, y * 0.28, z * 0.045, octaves=2, seed=seed + 503)
                disp = 3.8 * n_crag + 1.6 * n_ledge
                if y >= CROWN_Y - 2:
                    disp *= 0.60
                if dist <= target_r + disp:
                    solid.add((x, y, z))

    # 2. Guarantee flat walkable ground across the entire plateau & staircase aprons
    for x, z in plateau_top:
        # Organic outer edge jitter outside direct_top so the plateau rim stays natural, not geometric
        if (x, z) not in direct_top:
            edge_n = fbm3(x * 0.14, 0.0, z * 0.14, octaves=2, seed=seed + 409)
            if math.hypot(x, z) > 27.5 + edge_n * 2.5 and abs(x) > 6 and abs(z) > 6:
                continue
        for y in range(CROWN_Y - 3, CROWN_Y + 1):
            solid.add((x, y, z))

    # Tapered organic cliff corbeling beneath any protruding plateau overhangs
    for y in range(CROWN_Y - 4, 0, -1):
        above_xz = [(x, z) for (x, yy, z) in solid if yy == y + 1]
        for x, z in above_xz:
            if (x, y, z) in solid:
                continue
            nbrs = sum(
                1
                for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))
                if (x + dx, y + 1, z + dz) in solid
            )
            if nbrs >= 4:
                n_under = fbm3(x * 0.12, y * 0.18, z * 0.12, octaves=2, seed=seed + 911)
                if n_under > -0.22:
                    solid.add((x, y, z))

    # 3. Three natural boulder outcrops on the outer diagonal plateau rim (y=33..36)
    # framing the courtyard ground without blocking any staircase or walkway
    rim_crags = [
        (23, -22, 4, 3.5, 51),
        (-23, 21, 5, 3.8, 67),
        (22, 23, 3, 3.2, 83),
    ]
    for rx, rz, extra_h, br, soff in rim_crags:
        for dy in range(1, extra_h + 1):
            y = CROWN_Y + dy
            u = dy / float(extra_h)
            r_y = br * (1.0 - 0.65 * u)
            ri = int(math.ceil(r_y + 2))
            for dx in range(-ri, ri + 1):
                for dz in range(-ri, ri + 1):
                    px, pz = rx + dx, rz + dz
                    if (px, pz) in direct_top:
                        continue
                    if math.hypot(dx, dz) <= r_y + 0.9 * fbm3(px * 0.2, y * 0.25, pz * 0.2, octaves=2, seed=seed + soff):
                        if (px, y - 1, pz) in solid:
                            solid.add((px, y, pz))

    # 4. Three detached satellite sea-stacks / skerries poking out of the frozen lake
    skerries = [
        (-36, 24, WATER_Y + 11, 5.4, 11),   # SW jagged pinnacle
        (36, -21, WATER_Y + 8, 4.8, 23),    # NE crag tooth
        (25, 36, WATER_Y + 6, 4.4, 37),     # SE low frost skerry
    ]
    for sx, sz, top_y, br, soff in skerries:
        for y in range(0, top_y + 1):
            u = y / float(max(1, top_y))
            r_y = br * (1.0 - 0.72 * (u ** 1.15)) + 0.8
            ri = int(math.ceil(r_y + 3))
            for dx in range(-ri, ri + 1):
                for dz in range(-ri, ri + 1):
                    lean_x = dx - u * (1.4 if sx > 0 else -1.4)
                    lean_z = dz - u * (1.2 if sz > 0 else -1.2)
                    d = math.hypot(lean_x, lean_z)
                    n = fbm3((sx + dx) * 0.18, y * 0.22, (sz + dz) * 0.18, octaves=2, seed=seed + soff)
                    if d <= r_y + 1.4 * n:
                        solid.add((sx + dx, y, sz + dz))

    # 5. Optional hollowing (keep 3-block-thick rock shell for survival-friendly BOM)
    if hollow:
        interior: Set[Tuple[int, int, int]] = set()
        for x, y, z in solid:
            if y < 2 or y > CROWN_Y - 3:
                continue
            is_deep = True
            for dx in (-2, -1, 0, 1, 2):
                for dy in (-2, -1, 0, 1, 2):
                    for dz in (-2, -1, 0, 1, 2):
                        if abs(dx) + abs(dy) + abs(dz) <= 3:
                            if (x + dx, y + dy, z + dz) not in solid:
                                is_deep = False
                                break
                    if not is_deep:
                        break
                if not is_deep:
                    break
            if is_deep:
                interior.add((x, y, z))
        render_solid = solid - interior
    else:
        render_solid = set(solid)

    # 6. Geological stratification & walkable top ground texturing
    for x, y, z in sorted(render_solid):
        n_str = fbm3(x * 0.075, y * 0.11, z * 0.075, octaves=3, seed=seed + 211)
        n_fine = _hash_int(x, y, z, seed + 307)
        strata = y + x * 0.13 - z * 0.10 + n_str * 5.0

        open_neighbors = sum(
            1
            for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))
            if (x + dx, y, z + dz) not in solid
        )

        if y == CROWN_Y and (x, z) in direct_top:
            blk = "deepslate" if n_fine < 0.55 else ("blackstone" if n_fine < 0.85 else "tuff")
        elif y == CROWN_Y and (x, y + 1, z) not in solid:
            # Walkable rocky courtyard ground around the tower: subtle weathered path & cliff stone
            on_cardinal_apron = (abs(x) <= 4 and abs(z) >= 24) or (abs(z) <= 4 and abs(x) >= 24)
            if on_cardinal_apron:
                blk = "cobblestone" if n_fine < 0.35 else ("gravel" if n_fine < 0.58 else "tuff")
            elif n_str > 0.25:
                blk = "stone" if n_fine < 0.6 else "tuff"
            elif n_str < -0.20:
                blk = "deepslate" if n_fine < 0.6 else "cobbled_deepslate"
            else:
                blk = "tuff" if n_fine < 0.55 else "cobblestone"
        elif y <= WATER_Y + 2:
            if y <= 2 and n_fine < 0.35:
                blk = "gravel"
            elif y in (WATER_Y, WATER_Y + 1) and n_str > 0.42 and open_neighbors > 0:
                blk = "mossy_cobblestone" if n_fine < 0.65 else "cobbled_deepslate"
            elif strata % 7.0 < 3.2:
                blk = "deepslate"
            elif n_fine < 0.5:
                blk = "cobbled_deepslate"
            else:
                blk = "blackstone" if n_str < -0.1 else "tuff"
        elif y >= CROWN_Y - 6:
            vein = fbm3(x * 0.16, y * 0.11, z * 0.16, octaves=2, seed=seed + 881)
            if open_neighbors >= 1 and vein > 0.62 and (x, z) not in direct_top:
                blk = "amethyst_block" if n_fine > 0.45 else "crying_obsidian"
            elif strata % 6.0 < 2.2:
                blk = "blackstone"
            elif strata % 6.0 < 4.4:
                blk = "deepslate"
            else:
                blk = "cobbled_deepslate" if n_fine < 0.55 else "tuff"
        else:
            band = strata % 11.0
            if band < 3.0:
                blk = "deepslate" if n_fine < 0.65 else "cobbled_deepslate"
            elif band < 5.8:
                blk = "tuff" if n_fine < 0.7 else "cobblestone"
            elif band < 8.8:
                blk = "stone" if n_fine < 0.72 else "cobblestone"
            else:
                blk = "cobbled_deepslate" if n_fine < 0.55 else "stone"

        b.set(x, y, z, blk)

    # 7. Clustered snow drifts on sheltered ledges & outer plateau rim + slab softening + stalactites
    for x, y, z in list(solid):
        if y < WATER_Y + 1:
            continue
        if (x, y + 1, z) not in solid:
            if y == CROWN_Y and (x, z) in direct_top:
                continue
            # Keep cardinal staircase aprons clear & walkable!
            if y == CROWN_Y and ((abs(x) <= 4 and abs(z) >= 24) or (abs(z) <= 4 and abs(x) >= 24)):
                continue
            drift = fbm3(x * 0.12, 0.0, z * 0.12, octaves=2, seed=seed + 613)
            h = _hash_int(x, y, z, seed + 619)
            # On the top plateau, keep snow to the outer edges so the inner walkway around the plinth stays clear
            if y == CROWN_Y:
                if math.hypot(x, z) >= 23.5 and drift > 0.28:
                    b.set(x, y + 1, z, "snow_block")
            elif y >= WATER_Y + 2 and drift > 0.18:
                b.set(x, y + 1, z, "snow_block")
            elif y < CROWN_Y and drift < -0.15 and h < 0.35:
                b.set(x, y + 1, z, "blackstone_slab" if y >= CROWN_Y - 6 else "cobblestone_slab")

        if WATER_Y + 4 <= y <= CROWN_Y and (x, y - 1, z) not in solid and (x, y - 2, z) not in solid:
            h_stal = _hash_int(x, y, z, seed + 733)
            if h_stal > 0.90:
                wall_blk = "blackstone_wall" if y >= CROWN_Y - 6 else "tuff_wall"
                b.set(x, y - 1, z, wall_blk)
                if h_stal > 0.96 and (x, y - 3, z) not in solid:
                    b.set(x, y - 2, z, wall_blk)

    # 8. Optional reference frozen-lake plane at y=WATER_Y for standalone renders
    if include_water_ring:
        for x in range(-44, 45):
            for z in range(-44, 45):
                if math.hypot(x, z) <= 44.5 and (x, WATER_Y, z) not in solid:
                    b.set(x, WATER_Y, z, "light_blue_stained_glass")

    b.cameras["shore_low"] = {"pos": [-64, WATER_Y + 14, -60], "target": [0, CROWN_Y - 6, 0], "fov": 58.0}
    b.cameras["lake_hero"] = {"pos": [68, WATER_Y + 20, 64], "target": [0, CROWN_Y - 4, 0], "fov": 58.0}
    return b


def build_spire_with_tower(variant_key: str = "void_dual_v2", *, include_water_ring: bool = True) -> Build:
    """Combine the South A natural rock spire with the Grand F2 Void Citadel perched on top."""
    spire = build_south_a_rock_spire(hollow=True, include_water_ring=include_water_ring)
    tower = build_void_v2(variant_key)

    y_offset = CROWN_Y + 1  # tower y=0 sits at local y=33 (world Y=88)
    for (tx, ty, tz), alias in tower.voxels.items():
        spire.voxels[(tx, ty + y_offset, tz)] = alias

    spire.name = f"South A Wide Rock Plateau + {tower.name}"
    spire.cameras["shore_low"] = {"pos": [-76, WATER_Y + 18, -72], "target": [0, y_offset + 12, 0], "fov": 58.0}
    spire.cameras["lake_hero"] = {"pos": [82, WATER_Y + 26, 78], "target": [0, y_offset + 12, 0], "fov": 58.0}
    return spire


def main() -> None:
    ap = argparse.ArgumentParser(description="Build South A natural rock spire (+ optional Void Citadel)")
    ap.add_argument("--out-dir", default="out/south_a_spire", help="Output directory")
    ap.add_argument("--with-tower", action="store_true", help="Also build combined rock spire + Void Citadel")
    ap.add_argument("--variant", default="void_dual_v2", choices=["void_dual_v2", "void_amethyst_v2"])
    ap.add_argument("--water-ring", action="store_true", help="Include reference frozen lake ring at Y=62")
    args = ap.parse_args()

    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)

    spire = build_south_a_rock_spire(hollow=True, include_water_ring=args.water_ring)
    spire_json = out / "south_a_rock_spire.json"
    spire_schem = out / "south_a_rock_spire.schematic"
    spire.save_json(str(spire_json))
    schem_info = spire.export_schematic(str(spire_schem))
    print("Rock Spire (standalone):", json.dumps({
        "blocks": len(spire.voxels),
        "bounds": spire.bounds(),
        "schematic": schem_info,
        "world_paste_origin": [104 + spire.bounds()[0][0], WORLD_ORIGIN_Y + spire.bounds()[0][1], 136 + spire.bounds()[0][2]],
        "top_bom": spire.bom()[:10],
    }, indent=2))

    if args.with_tower:
        combo = build_spire_with_tower(args.variant, include_water_ring=True)
        combo_json = out / f"south_a_spire_with_{args.variant}.json"
        combo.save_json(str(combo_json))
        print("Combined Spire + Tower:", json.dumps({
            "json": str(combo_json),
            "blocks": len(combo.voxels),
            "bounds": combo.bounds(),
        }, indent=2))


if __name__ == "__main__":
    main()
