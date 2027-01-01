"""Unit tests for mc_shading, mc_roofs, mc_ornament, mc_landscape, and mc_theme."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mc_dsl import Build
from mc_shading import apply_rain_weathering, bake_ao_shading, compute_voxel_ao
from mc_roofs import (
    build_gambrel_roof,
    build_mansard_roof,
    build_onion_dome,
    build_pagoda_spire,
    rect_footprint,
    solve_hip_roof,
)
from mc_ornament import (
    build_lancet_window,
    build_rose_window,
    inlay_arcane_circle,
    inlay_compass_rose,
    inlay_parquet_floor,
)
from mc_landscape import (
    build_formal_garden,
    build_spline_road,
    build_tiered_fountain,
    build_waterfall,
    scatter_boulders_and_foliage,
)
from mc_terrain import sculpt_terraced_hills, stamp_terrain
from mc_theme import THEMES, reskin_build


def test_shading_and_weathering():
    b = Build("shade_test")
    # Floor + overhanging wall + roof eave to create clear AO contrast
    b.fill(0, 0, 0, 12, 0, 12, "stone_brick")
    b.hollow_box(2, 1, 2, 10, 8, 10, "stone_brick")
    b.fill(1, 9, 1, 11, 9, 11, "deepslate_bricks")  # overhanging eave

    ao = compute_voxel_ao(b, max_dist=4)
    assert len(ao) > 50
    # Under-eave crevice should have lower AO than open exposed corner at top
    under_eave = ao.get((2, 8, 2), 1.0)
    open_roof = ao.get((1, 9, 1), 0.0)
    assert under_eave < open_roof, f"Expected under-eave AO ({under_eave}) < roof ({open_roof})"

    changed = bake_ao_shading(b, {"stone_brick"}, ramp="gray_stone")
    assert changed > 10

    # Weathering on a fresh wall
    b2 = Build("weather_test")
    b2.hollow_box(0, 0, 0, 10, 8, 10, "stone_brick")
    w_changed = apply_rain_weathering(b2, {"stone_brick"}, streak_chance=0.8, max_streak_len=4)
    assert w_changed > 5


def test_roof_solvers():
    b = Build("roof_test")
    # L-shaped footprint
    fp = rect_footprint(0, 0, 12, 6) | rect_footprint(0, 0, 6, 12)
    n_hip = solve_hip_roof(b, fp, eave_y=8, overhang=1)
    assert n_hip > 100

    b2 = Build("mansard_test")
    assert build_mansard_roof(b2, 0, 0, 10, 10, eave_y=8) > 80

    b3 = Build("gambrel_test")
    assert build_gambrel_roof(b3, 0, 0, 12, 10, eave_y=8) > 80

    b4 = Build("pagoda_test")
    assert build_pagoda_spire(b4, 0, 10, 0, base_radius=6.0, height=12) > 80

    b5 = Build("onion_test")
    assert build_onion_dome(b5, 0, 10, 0, radius=5.5, height=10) > 80


def test_ornaments_and_mosaics():
    b = Build("ornament_test")
    assert build_rose_window(b, 0, 10, 0, radius=5, axis="z", with_stage2=True) > 60
    assert len(b.tile_entities) > 0, "Rose window with_stage2=True should emit microblock trim"
    assert build_lancet_window(b, 12, 2, 0, width=5, height=9, axis="z") > 30
    assert inlay_compass_rose(b, 0, 0, 15, radius=6) > 80
    assert inlay_arcane_circle(b, 16, 0, 15, radius=6) > 80
    assert inlay_parquet_floor(b, -10, 0, -10, -2, -2, style="herringbone") == 81


def test_landscaping():
    b = Build("landscape_test")
    hf = sculpt_terraced_hills(-12, -12, 12, 12, base_y=0, amplitude=6, terraces=3, seed=5)
    stamp_terrain(b, hf, base_y=0, seed=5)
    road_cells = build_spline_road(b, hf, [(-10, -10), (0, -2), (10, 8)], width=3.0)
    assert len(road_cells) > 40

    assert build_waterfall(b, (0, 10, 0), pool_y=2, outward_dir=(0, 1), width=3, pool_radius=3) > 40
    assert build_tiered_fountain(b, 0, 2, 0, radius=3) > 30
    assert build_formal_garden(b, -6, 2, -6, 6, 6, fountain=True) > 100
    assert scatter_boulders_and_foliage(b, hf, keepout=road_cells, boulder_density=0.05, shrub_density=0.08) > 0


def test_theme_reskinner():
    b = Build("theme_src")
    b.fill(0, 0, 0, 6, 4, 6, "stone_brick")
    b.place_stair(3, 5, 0, "spruce", facing="s")
    b.set(3, 2, 0, "purple_stained_glass_pane")
    b.micro_cover(0, 2, 0, "w", "deepslate_bricks", thickness=2)

    for theme_name in THEMES:
        if theme_name == "gothic_stone":
            continue
        re = reskin_build(b, theme_name, source_theme="gothic_stone")
        assert re.name == f"theme_src_{theme_name}"
        assert len(re.voxels) == len(b.voxels)
        # Stair orientation ":s" must be preserved
        assert re.voxels[(3, 5, 0)].endswith(":s")

    elven = reskin_build(b, "elven_marble", source_theme="gothic_stone")
    assert elven.voxels[(0, 0, 0)] == "chisel_marble"
    assert elven.voxels[(3, 2, 0)] == "light_blue_stained_glass_pane"


if __name__ == "__main__":
    test_shading_and_weathering()
    test_roof_solvers()
    test_ornaments_and_mosaics()
    test_landscaping()
    test_theme_reskinner()
    print("ALL VISUAL TECHNIQUE TESTS PASSED!")
