"""Unit tests for dsl/mc_terrain.py and dsl/mc_interiors.py."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mc_dsl import Build
from mc_terrain import (
    HeightField,
    build_arched_bridge,
    build_grand_stairway,
    build_suspension_bridge,
    fbm2,
    fit_foundation,
    ridged2,
    sculpt_floating_island,
    sculpt_rock_spire,
    sculpt_terraced_hills,
    smooth_heightfield,
    stamp_terrain,
)
from mc_interiors import (
    RoomBox,
    add_banner_flags,
    add_chandelier,
    add_chimney,
    add_dormer_window,
    add_flying_buttresses,
    add_gothic_finial,
    add_wall_lanterns,
    detect_doorways,
    furnish_grand_hall,
    furnish_machine_bay,
    furnish_thaumcraft_study,
)


def test_noise_and_heightfields():
    v1 = fbm2(1.5, 2.3, octaves=4, seed=10)
    v2 = fbm2(1.5, 2.3, octaves=4, seed=10)
    assert v1 == v2, "fbm2 must be deterministic"
    assert 0.0 <= v1 <= 1.0
    r1 = ridged2(0.7, -1.2, octaves=3, seed=5)
    assert 0.0 <= r1 <= 1.0

    hf = sculpt_rock_spire(-12, -12, 12, 12, base_y=0, peak_y=16, plateau_rx=5, plateau_rz=5, seed=42)
    assert hf.at(0, 0) == 16, "Summit center must sit at peak_y"
    assert hf.at(12, 12) < 16, "Outer edge must drop below peak"

    sm = smooth_heightfield(hf, iterations=2, talus_angle=2)
    assert len(sm.heights) == len(hf.heights)

    hills = sculpt_terraced_hills(0, 0, 16, 16, base_y=2, amplitude=10, terraces=4, seed=3)
    assert min(hills.heights.values()) >= 2
    assert max(hills.heights.values()) <= 12

    hills.flatten_pad(8, 8, 3, 3, target_y=8, blend_margin=3.0)
    assert hills.at(8, 8) == 8


def test_terrain_stamping_and_floating_island():
    b = Build("terrain_test")
    hf = sculpt_rock_spire(-8, -8, 8, 8, base_y=0, peak_y=10, plateau_rx=3, plateau_rz=3, seed=1)
    n = stamp_terrain(b, hf, base_y=0, water_level=2, seed=1)
    assert n > 500
    assert b.get(0, 10, 0) is not None

    # Extract heightfield back from build
    extracted = HeightField.extract_from_build(b)
    assert extracted.at(0, 0) == 10

    # Floating island
    b2 = Build("island_test")
    ihf = sculpt_floating_island(b2, 0, 20, 0, rx=7, rz=7, depth=10, top_rise=2, seed=9)
    assert len(ihf.heights) > 80
    assert b2.get(0, 20, 0) is not None
    assert b2.get(0, 12, 0) is not None  # stalactite underside exists


def test_foundation_styles():
    hf = sculpt_rock_spire(-10, -10, 10, 10, base_y=0, peak_y=12, plateau_rx=3, plateau_rz=3, seed=7)
    for style in ("buttressed", "retaining", "pilings", "arched"):
        b = Build(f"found_{style}")
        placed = fit_foundation(b, hf, (-6, -6, 6, 6), floor_y=12, style=style, pillar_spacing=4)
        assert placed > 40, f"Foundation style {style} placed too few blocks ({placed})"
        # Corner pier should reach down into terrain
        corner_gy = hf.at(-6, -6)
        assert b.get(-6, corner_gy, -6) is not None, f"Style {style} did not ground corner"


def test_bridges_and_stairways():
    b = Build("bridges_test")
    n1 = build_arched_bridge(b, (0, 10, 0), (24, 12, 6), width=5, spans=2, arch_rise=5)
    assert n1 > 200
    assert b.get(0, 10, 0) is not None
    assert b.get(24, 12, 6) is not None

    n2 = build_suspension_bridge(b, (0, 10, 18), (20, 10, 18), width=3, sag=2.0, tower_height=6)
    assert n2 > 100

    n3 = build_grand_stairway(b, (0, 0, -10), (12, 8, -10), width=5)
    assert n3 > 100


def test_interior_furnishers_and_doorways():
    b = Build("interior_test")
    # Hollow shell from (0,0,0) to (14,9,12)
    b.hollow_box(0, 0, 0, 14, 9, 12, "stone_brick")
    # Carve a doorway on the west wall (x=0, z=6, y=1..2)
    b.clear(0, 1, 6, 0, 2, 6)
    room = RoomBox(1, 1, 1, 13, 8, 11)

    doors = detect_doorways(b, room)
    assert (1, 6) in doors, "Doorway on west wall must be detected"

    n_hall = furnish_grand_hall(b, room)
    assert n_hall > 40
    # Doorway tile should not be blocked by a planter or wall sconce at y=2
    assert b.get(1, 2, 6) is None

    # Thaumcraft study
    b2 = Build("study_test")
    b2.hollow_box(0, 0, 0, 12, 8, 12, "chisel_arcane")
    room2 = RoomBox(1, 1, 1, 11, 7, 11)
    assert furnish_thaumcraft_study(b2, room2) > 40

    # Machine bay
    b3 = Build("bay_test")
    b3.hollow_box(0, 0, 0, 14, 8, 12, "chisel_factory_dark")
    room3 = RoomBox(1, 1, 1, 13, 7, 11)
    assert furnish_machine_bay(b3, room3) > 40


def test_exterior_greeblers():
    b = Build("greeble_test")
    b.hollow_box(0, 0, 0, 16, 12, 12, "stone_brick")

    assert add_flying_buttresses(b, wall_coord=16, positions=[2, 6, 10], base_y=0, top_y=11, axis="x", outward_sign=1) > 40
    assert add_dormer_window(b, 8, 12, 12, facing="s", width=5, height=5) > 20
    assert add_chimney(b, 2, 12, 2, height=7, smoke_wisps=True) > 20
    assert add_wall_lanterns(b, [(4, 5, 0), (12, 5, 0)], outward_dx=0, outward_dz=-1) == 4
    assert add_banner_flags(b, [(8, 9, 0)], outward_dx=0, outward_dz=-1, length=4) == 5
    assert add_gothic_finial(b, 8, 13, 6, height=4) > 3
    assert add_chandelier(b, 8, 11, 6, radius=2, drop=3) > 10


if __name__ == "__main__":
    test_noise_and_heightfields()
    test_terrain_stamping_and_floating_island()
    test_foundation_styles()
    test_bridges_and_stairways()
    test_interior_furnishers_and_doorways()
    test_exterior_greeblers()
    print("ALL TERRAIN & INTERIOR TOOL TESTS PASSED!")
