"""Grand Showcase: Chateau & Conservatory Estate.

Showcases all 6 newly added visual/atmospheric design systems in one build:
  1. mc_roofs: L-shaped arbitrary-footprint hip & valley roof (`solve_hip_roof`),
     concave wizard-spire tower (`build_pagoda_spire`), and bulbous prismarine
     & brass onion-dome conservatory (`build_onion_dome`).
  2. mc_ornament: radial stained-glass Gothic rose window with Stage 2A
     microblocks (`build_rose_window`), pointed lancet windows, inlaid compass
     rose & glowing arcane circle.
  3. mc_landscape: formal hedged parterre courtyard with tiered fountain,
     meandering Catmull-Rom spline cobblestone road with lanterns, cascading
     cliffside waterfall & misty plunge pool, and mossy boulder/shrub scatter.
  4. mc_shading: baked hemispherical ambient occlusion + directional sun
     shading (`bake_ao_shading`) and vertical rain-runoff weathering.
  5. mc_theme: instant architectural style transfer exporting both the primary
     Gothic Stone estate and an Elven Marble re-skinned twin.
  6. renderer/: real-time directional sun shadows, Golden Hour / Dusk / Noon
     atmosphere presets, and Player-Scale Walk-Through mode.
"""

from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "dsl"))

from mc_dsl import Build
from mc_grammar import grow_tree
from mc_interiors import RoomBox, add_chimney, add_gothic_finial, furnish_grand_hall
from mc_landscape import (
    build_formal_garden,
    build_spline_road,
    build_waterfall,
    scatter_boulders_and_foliage,
)
from mc_ornament import (
    build_lancet_window,
    build_rose_window,
    inlay_arcane_circle,
    inlay_compass_rose,
    inlay_parquet_floor,
)
from mc_roofs import (
    build_onion_dome,
    build_pagoda_spire,
    rect_footprint,
    solve_hip_roof,
)
from mc_shading import apply_rain_weathering, bake_ao_shading
from mc_terrain import fit_foundation, sculpt_terraced_hills, stamp_terrain
from mc_theme import reskin_build


def build_grand_chateau() -> Build:
    b = Build("grand_chateau_estate")

    # 1. Sculpt terraced hillside with a leveled manor terrace at y=8
    hf = sculpt_terraced_hills(-34, -28, 34, 32, base_y=0, amplitude=9, terraces=4, scale=0.04, seed=14)
    hf.flatten_pad(0, -4, 20, 16, target_y=8, blend_margin=6.0, rectangular=True)
    # Lower terrace at front-south for the spline road & plunge pool
    hf.flatten_pad(0, 22, 24, 7, target_y=2, blend_margin=5.0, rectangular=True)
    stamp_terrain(b, hf, base_y=0, water_level=1, moss_chance=0.20, seed=14)

    floor_y = 9
    eave_y = 21

    # 2. L-Shaped Gothic Chateau (Main Hall + West Wing)
    main_wing = rect_footprint(-14, -16, 12, -4)
    west_wing = rect_footprint(-14, -16, -2, 6)
    chateau_fp = main_wing | west_wing

    fit_foundation(
        b,
        hf,
        chateau_fp,
        floor_y=floor_y,
        style="buttressed",
        wall_block="stone_brick",
        trim_block="chiseled_stone_brick",
        accent_block="mossy_stone_brick",
        pillar_spacing=6,
    )

    # Build L-shaped walls & parquet floor
    for (x, z) in chateau_fp:
        b.set(x, floor_y, z, "stone_brick")
        is_wall = any((x + dx, z + dz) not in chateau_fp for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        if is_wall:
            for y in range(floor_y + 1, eave_y):
                is_trim = y in (floor_y + 1, eave_y - 1)
                b.set(x, y, z, "chiseled_stone_brick" if is_trim else "stone_brick")

    inlay_parquet_floor(b, -13, floor_y, -15, 11, -5, style="herringbone")
    inlay_parquet_floor(b, -13, floor_y, -4, -3, 5, style="checkerboard", primary_block="chisel_marble", secondary_block="deepslate_bricks")

    # Arbitrary-footprint Hip & Valley Roof over the L-shaped chateau!
    solve_hip_roof(
        b,
        chateau_fp,
        eave_y=eave_y,
        overhang=1,
        pitch=0.95,
        stair_base="spruce",
        fill_block="spruce_planks",
        ridge_block="deepslate_brick_slab",
        eave_trim="deepslate_bricks",
    )

    # 3. Massive Radial Rose Window on the South-facing West Wing & Lancet Windows
    build_rose_window(b, -8, floor_y + 6, 6, radius=4, axis="z", with_stage2=True)
    for lx in (-4, 2, 8):
        build_lancet_window(b, lx, floor_y + 2, -4, width=3, height=8, axis="z")
    build_lancet_window(b, 12, floor_y + 2, -10, width=5, height=8, axis="x")

    # 4. Concave Wizard-Spire Tower at NW corner (-15, -17)
    tx, tz = -15, -17
    for y in range(floor_y - 2, eave_y + 6):
        for dx in range(-4, 5):
            for dz in range(-4, 5):
                d = (dx * dx + dz * dz) ** 0.5
                if 3.0 <= d <= 4.3:
                    b.set(tx + dx, y, tz + dz, "deepslate_bricks" if y in (floor_y, eave_y + 5) else "stone_brick")
                elif d < 3.0 and y == floor_y:
                    b.set(tx + dx, y, tz + dz, "chisel_arcane")
    build_pagoda_spire(
        b,
        tx,
        eave_y + 6,
        tz,
        base_radius=6.2,
        height=14,
        curve_power=1.85,
        corner_flare=1.32,
        roof_block="deepslate_bricks",
        trim_block="chisel_nether_brass",
    )

    # 5. Bulbous Onion-Dome Conservatory Wing on the East (cx=17, cz=-10)
    ox, oz = 17, -10
    for y in range(floor_y - 2, eave_y - 1):
        for dx in range(-5, 6):
            for dz in range(-5, 6):
                d = (dx * dx + dz * dz) ** 0.5
                if 4.0 <= d <= 5.2:
                    is_glass = (floor_y + 2 <= y <= eave_y - 3) and (abs(dx) > 1 and abs(dz) > 1)
                    b.set(ox + dx, y, oz + dz, "light_blue_stained_glass" if is_glass else "chisel_marble")
                elif d < 4.0 and y == floor_y:
                    b.set(ox + dx, y, oz + dz, "chisel_marble")
    inlay_arcane_circle(b, ox, floor_y, oz, radius=4)
    build_onion_dome(
        b,
        ox,
        eave_y - 1,
        oz,
        radius=5.5,
        height=11,
        dome_block="chisel_prismarine",
        rib_block="chisel_nether_brass",
    )

    # 6. Formal Courtyard Garden + Compass Rose Plaza inside the L-nook (x=0..14, z=-2..10)
    build_formal_garden(b, 0, floor_y - 1, -2, 14, 10, fountain=True, hedge_block="spruce_leaves")
    inlay_compass_rose(b, -8, floor_y - 1, 12, radius=4)

    # Interior Grand Hall furnishing + Roof Chimney
    furnish_grand_hall(b, RoomBox(-12, floor_y + 1, -14, 10, eave_y - 2, -6), carpet_color="red", border_color="yellow")
    add_chimney(b, 6, eave_y + 4, -13, height=7, smoke_wisps=True)
    add_gothic_finial(b, -8, eave_y + 7, 1, height=4)

    # 7. Cascading Cliffside Waterfall off the East Terrace into a Plunge Pool
    build_waterfall(
        b,
        top_pos=(18, floor_y - 1, 8),
        pool_y=2,
        outward_dir=(0, 1),
        width=3,
        pool_radius=4,
    )

    # 8. Meandering Catmull-Rom Spline Cobblestone Road & Mossy Scatter
    road_cells = build_spline_road(
        b,
        hf,
        waypoints=[(-30, 24), (-16, 22), (-8, 18), (-8, 16), (6, 20), (26, 24)],
        width=3.2,
        lantern_spacing=11,
    )
    keepout = set(chateau_fp) | road_cells | {
        (x, z) for x in range(-22, 26) for z in range(-24, 16)
    }
    scatter_boulders_and_foliage(b, hf, keepout=keepout, boulder_density=0.018, shrub_density=0.035, seed=9)
    grow_tree(b, -26, hf.at(-26, 10) + 1, 10, height=10, wood="spruce_log_y", leaves="spruce_leaves", canopy_radius=3.2, seed=22)
    grow_tree(b, 26, hf.at(26, -2) + 1, -2, height=9, wood="oak_log_y", leaves="oak_leaves", canopy_radius=3.0, seed=33)

    # 9. Baked Ambient Occlusion Shading & Vertical Rain-Runoff Weathering!
    bake_ao_shading(
        b,
        target_materials={"stone_brick"},
        ramp="gray_stone",
        max_dist=5,
        sun_weight=0.28,
        dither=0.10,
        height_lift=0.14,
    )
    apply_rain_weathering(
        b,
        target_materials={"stone_brick", "tuff_bricks", "stone"},
        streak_chance=0.30,
        max_streak_len=4,
    )

    # Scenic camera presets
    b.add_camera("hero_golden", pos=(44, 34, 42), target=(0, 14, -2))
    b.add_camera("courtyard_dusk", pos=(24, 18, 22), target=(2, 13, 2))
    b.add_camera("rose_window", pos=(-8, 16, 22), target=(-8, 15, 6))
    return b


def main() -> None:
    out_dir = os.path.join(ROOT, "out", "grand_chateau_estate")
    os.makedirs(out_dir, exist_ok=True)
    b = build_grand_chateau()
    json_path = os.path.join(out_dir, "grand_chateau_estate.json")
    b.save_json(json_path)
    print(f"Built {b.name}: {len(b.voxels)} blocks, bounds={b.bounds()}")

    # Also export an instant Elven Marble re-skinned twin via mc_theme!
    elven = reskin_build(b, "elven_marble", source_theme="gothic_stone")
    elven_path = os.path.join(out_dir, "grand_chateau_elven.json")
    elven.save_json(elven_path)
    print(f"Re-skinned {elven.name}: {len(elven.voxels)} blocks")


if __name__ == "__main__":
    main()
