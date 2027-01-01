"""Composite Shifted South A Natural Rock Spire + Gothic Arched Viaduct Bridge +
Grand F2 Variant 2B (Patterned Arcane + Forge Microblocks) for live in-world GTNH 2.9.2 rendering.

Site Center: (120, 62, 152) — shifted +1 chunk East (+16 X) and +1 chunk South (+16 Z)
from (104, 62, 136) for generous open frozen lake clearance from the base shoreline.

North Viaduct Bridge (along X = 120, local x = 0):
  - Connects the spire's North staircase apron (world Z = 124, Y = 87, local z = -28, y = 32)
    straight North across the frozen lake to the real grassy shoreline (world Z = 76, Y = 65,
    local z = -76, y = 10) right next to the base's eastern stairs.
  - 7-block-wide grand Gothic dark-stone viaduct (5-block walkable roadway + 1-block parapets)
    with 3 soaring pointed stone arches, lakebed-anchored piers (Y=55), subtle Runic Voidstone
    pier accents, standing Lanterns & Soul Lanterns, and a shoreline gatehouse archway!
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "dsl"))
sys.path.insert(0, str(REPO_ROOT / "examples"))

from mc_dsl import Build
from south_a_rock_spire import CROWN_Y, WATER_Y, WORLD_ORIGIN_Y, build_south_a_rock_spire
from f2_2b_multicolor import (
    Y1_BOT,
    Y3_BOT,
    add_interior_details,
    add_microblock_details,
    build_2b_multicolor_shell,
    _wall_at,
    _frame_at,
    _floor_at,
)

# Shifted +1 chunk East (+16 X) and +1 chunk South (+16 Z) from (104, 62, 136)
SITE_X = 120
SITE_Z = 152


def _add_north_gothic_bridge(b: Build) -> None:
    """Build a grand Gothic arched dark-stone viaduct from the spire's North plateau to the real North shore.

    Local coordinates (relative to SITE_X=120, WORLD_ORIGIN_Y=55, SITE_Z=152):
      - Spire North plateau landing: z = -28, deck y = CROWN_Y (32, world Y = 87)
      - Shoreline plaza landing    : z = -76, deck y = 10 (world Y = 65)
      - Total span: 48 blocks (z = -28 down to z = -76)
      - Smooth stepped descent: drops 22 blocks over 44 blocks (1 block every 2 blocks of Z)
        with polished_blackstone_brick stairs facing South (+Z) so you can sprint smoothly all the way up!
    """
    z_start = -28   # Spire North apron (world Z=124, Y=87)
    z_end = -76     # Real North shore (world Z=76, Y=65)
    y_start = CROWN_Y  # 32 (world Y=87)
    y_end = 10         # 10 (world Y=65)

    hw_walk = 2     # Walkable deck: x in -2..2 (5 blocks wide)
    hw_full = 3     # Parapets at x = +-3 (7 blocks overall)

    # Pier positions along Z (3 soaring arched spans across the frozen lake!)
    pier_zs = [-38, -52, -66, -76]

    def deck_y_at(z: int) -> int:
        # Flat landing on spire end (-28..-30) and shore end (-74..-76), smooth 1-in-2 slope between
        if z >= -30:
            return y_start
        if z <= -74:
            return y_end
        t = (-30 - z) / float(-30 - (-74))  # 0 at spire -> 1 at shore
        return int(round(y_start + (y_end - y_start) * t))

    # 1. Deck, stairs, parapets & lanterns along the entire span
    for z in range(z_end, z_start + 1):
        dy = deck_y_at(z)
        dy_south = deck_y_at(min(z_start, z + 1))
        is_step = (dy_south > dy)

        # Clear headroom above the deck (in case spire rim rock protrudes at z=-28..-32)
        for x in range(-hw_walk, hw_walk + 1):
            for cy in range(dy + 1, dy + 7):
                b.set(x, cy, z, None)

        # Roadway deck & structural underside (2 blocks thick)
        for x in range(-hw_full, hw_full + 1):
            b.set(x, dy - 1, z, _frame_at(x, dy - 1, z))
            if abs(x) == hw_full:
                # Raised curb & parapet wall
                b.set(x, dy, z, _frame_at(x, dy, z))
                is_post = (z in pier_zs) or (z in (-31, -45, -59, -73))
                if is_post:
                    b.set(x, dy + 1, z, "chiseled_blackstone")
                    b.set(x, dy + 2, z, "soul_lantern" if (z in pier_zs) else "lantern")
                else:
                    b.set(x, dy + 1, z, "blackstone_wall")
            else:
                # Walkable surface: smooth stair when rising +1 toward the spire, else dark-stone paving with center runner
                if is_step:
                    b.set(x, dy, z, _floor_at(x, dy, z))
                    b.place_stair(x, dy + 1, z, "polished_blackstone_brick", "s")
                else:
                    if x == 0:
                        b.set(x, dy, z, "tc_arcane_stone" if (z % 2 == 0) else "polished_blackstone_bricks")
                    else:
                        b.set(x, dy, z, _floor_at(x, dy, z))

    # 1b. Seamless North spire apron paving connecting bridge deck (z=-28) to tower North plinth stairs (z=-24)
    for z in range(z_start + 1, -24):
        for x in range(-hw_full, hw_full + 1):
            b.set(x, y_start - 1, z, _frame_at(x, y_start - 1, z))
            if abs(x) == hw_full:
                b.set(x, y_start, z, _frame_at(x, y_start, z))
            elif x == 0:
                b.set(x, y_start, z, "tc_arcane_stone" if (z % 2 == 0) else "polished_blackstone_bricks")
            else:
                b.set(x, y_start, z, _floor_at(x, y_start, z))
            for cy in range(y_start + 1, y_start + 7):
                b.set(x, cy, z, None)

    # 2. Lakebed-anchored stone piers (y=0 -> deck_y) with Gothic cutwaters & Runic Voidstone accents
    for pz in pier_zs:
        py_top = deck_y_at(pz) - 1
        for dz in (-1, 0, 1):
            for x in range(-hw_full, hw_full + 1):
                for y in range(0, py_top + 1):
                    # Flared cutwater footing below waterline +2
                    if y <= WATER_Y + 2:
                        b.set(x, y, pz + dz, "deepslate_bricks" if (y % 2 == 0) else "blackstone")
                    else:
                        b.set(x, y, pz + dz, _wall_at(x, y, pz + dz))
            # Pointed cutwater prow extending +-1 in X below waterline
            for sx in (-1, 1):
                for y in range(0, min(py_top, WATER_Y + 3)):
                    b.set(sx * (hw_full + 1), y, pz, "deepslate_bricks")
                if py_top >= WATER_Y + 4:
                    b.set(sx * (hw_full + 1), WATER_Y + 3, pz, "blackstone_slab")
        # Subtle glowing Runic Voidstone & Amethyst pier lantern jewel facing E/W
        if py_top >= WATER_Y + 5:
            ymid = (WATER_Y + 3 + py_top) // 2
            for sx in (-1, 1):
                b.set(sx * hw_full, ymid, pz, "chisel:voidstoneRunic:9")
                b.set(sx * hw_full, ymid - 1, pz, "crying_obsidian")
                b.set(sx * hw_full, ymid + 1, pz, "crying_obsidian")

    # 3. Soaring Gothic Stone Arches between consecutive piers (and from first pier to spire crag)
    arch_spans = [(-26, -38), (-38, -52), (-52, -66), (-66, -76)]
    for za, zb in arch_spans:
        z_lo, z_hi = min(za, zb), max(za, zb)
        span_len = z_hi - z_lo
        z_mid = (z_lo + z_hi) / 2.0
        half_span = span_len / 2.0
        for z in range(z_lo + 1, z_hi):
            dy = deck_y_at(z)
            # Elliptical/pointed arch intrados curve: highest at midspan, dropping smoothly into piers
            u = abs(z - z_mid) / max(1.0, half_span)  # 0 at crown, 1 at pier
            arch_drop = int(round((u ** 1.85) * min(9.0, max(3.0, (dy - WATER_Y - 2) * 0.75))))
            y_arch_bot = max(WATER_Y + 1, dy - 2 - arch_drop)
            for y in range(y_arch_bot, dy - 1):
                # Outer spandrel ribs at x = +-3 (solid) and subtle inner arch soffit at x = -2..2 on the arch ring itself
                for sx in (-1, 1):
                    b.set(sx * hw_full, y, z, _frame_at(sx * hw_full, y, z))
                if y == y_arch_bot:
                    for x in range(-hw_walk, hw_walk + 1):
                        b.set(x, y, z, "polished_blackstone_bricks")

    # 4. Shoreline Landing Gatehouse Arch & Plaza (world Z = 76..72, Y = 65)
    y_shore = y_end
    for z in range(z_end - 4, z_end + 1):
        for x in range(-4, 5):
            # Foundation down to lakebed/ground so no floating corners
            for fy in range(y_shore - 4, y_shore + 1):
                b.set(x, fy, z, _floor_at(x, fy, z) if fy == y_shore else "deepslate_bricks")
            for cy in range(y_shore + 1, y_shore + 8):
                b.set(x, cy, z, None)
    # Twin Gothic gatehouse pillars flanking the bridge entrance at z = z_end (world Z=76)
    for sx in (-1, 1):
        px = sx * 3
        for y in range(y_shore + 1, y_shore + 8):
            b.set(px, y, z_end, "chiseled_blackstone" if y in (y_shore + 1, y_shore + 7) else _frame_at(px, y, z_end))
        b.set(px, y_shore + 8, z_end, "soul_lantern")
        b.set(px, y_shore + 4, z_end, "chisel:voidstoneRunic:10")
    # Pointed overhead arch lintel connecting the gatehouse pillars
    for x in range(-2, 3):
        arch_y = y_shore + 7 + (1 if abs(x) <= 1 else 0)
        b.set(x, arch_y, z_end, _frame_at(x, arch_y, z_end))
        if x == 0:
            b.set(0, arch_y + 1, z_end, "color_glowstone_cyan")
            b.set(0, arch_y + 2, z_end, "lantern")


def build_south_a_citadel_inworld(*, furnished: bool = True, microblocks: bool = True) -> Tuple[Build, Tuple[int, int, int]]:
    """Combine widened South A rock spire + Gothic North Viaduct Bridge + Variant 2B citadel + microblocks."""
    spire = build_south_a_rock_spire(hollow=True, include_water_ring=False)
    tower = build_2b_multicolor_shell(include_stairs=True)
    if furnished:
        add_interior_details(tower)
    if microblocks:
        add_microblock_details(tower)

    y_offset = CROWN_Y + 1  # local y=33 -> world Y=88 (tower plinth y=0)
    for (tx, ty, tz), alias in tower.voxels.items():
        spire.voxels[(tx, ty + y_offset, tz)] = alias
    for (tx, ty, tz), te in tower.tile_entities.items():
        spire.tile_entities[(tx, ty + y_offset, tz)] = te

    # Add the grand Gothic arched bridge connecting spire North apron -> real North shore!
    _add_north_gothic_bridge(spire)

    (min_x, min_y, min_z), _ = spire.bounds()
    origin = (SITE_X + min_x, WORLD_ORIGIN_Y + min_y, SITE_Z + min_z)

    def world_cam(wx: float, wy: float, wz: float) -> Tuple[float, float, float]:
        return (wx - SITE_X, wy - WORLD_ORIGIN_Y, wz - SITE_Z)

    tower_y0 = WORLD_ORIGIN_Y + y_offset  # World Y=88

    spire.name = "South A Shifted Wide Spire + Gothic Bridge + Grand F2 2B"
    spire.cameras = {
        # 1. Hero view from SW frozen lake showing real base on left, widened overhang-free spire, bridge & tower!
        "lake_low_sw": {
            "pos": list(world_cam(52.0, 78.0, 204.0)),
            "target": list(world_cam(120.0, tower_y0 + 10.0, 152.0)),
            "fov": 60.0,
        },
        # 2. Hero view from NW base shoreline showing the Gothic bridge sweeping straight from shore to spire!
        "bridge_hero_nw": {
            "pos": list(world_cam(78.0, 88.0, 92.0)),
            "target": list(world_cam(120.0, tower_y0 + 4.0, 138.0)),
            "fov": 62.0,
        },
        # 3. Low dramatic view from NE frozen lake showing the arched viaduct silhouette + spire profile (zero overhang!)
        "bridge_profile_ne": {
            "pos": list(world_cam(168.0, 78.0, 102.0)),
            "target": list(world_cam(120.0, tower_y0 + 2.0, 134.0)),
            "fov": 62.0,
        },
        # 4. Lakefront hero from SE looking NW across the widened crag toward the real base & mountains!
        "lake_hero_se": {
            "pos": list(world_cam(188.0, 92.0, 218.0)),
            "target": list(world_cam(120.0, tower_y0 + 12.0, 152.0)),
            "fov": 58.0,
        },
        # 5. Eye-level walkup right on the bridge approach looking up through the shoreline gatehouse to the citadel!
        "bridge_walkup": {
            "pos": list(world_cam(120.0, 68.5, 70.0)),
            "target": list(world_cam(120.0, tower_y0 + 16.0, 152.0)),
            "fov": 66.0,
        },
    }
    return spire, origin


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, default=REPO_ROOT / "out" / "south_a_inworld_v2")
    args = ap.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)

    combo, origin = build_south_a_citadel_inworld(furnished=True, microblocks=True)
    bundle = combo.export_two_stage(args.out_dir, prefix="south_a_v2_f2_2b")
    meta = {
        "site_center": [SITE_X, 62, SITE_Z],
        "origin": list(origin),
        "voxels": len(combo.voxels),
        "tile_entities": len(combo.tile_entities),
        "bundle": bundle,
    }
    (args.out_dir / "paste_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
