"""Unit tests for mc_fortress.py, mc_atmosphere.py, and mc_masterplan.py."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mc_dsl import Build
from mc_fortress import (
    build_bartizan,
    build_curtain_wall,
    build_gatehouse,
    build_watchtower,
)
from mc_atmosphere import (
    add_brazier,
    add_energy_beam,
    add_god_rays,
    add_grand_hearth,
    add_levitating_obelisk,
    add_orbiting_rune_ring,
    add_sky_lantern_trail,
)
from mc_masterplan import SitePlan
from mc_terrain import sculpt_terraced_hills


def test_fortress_components():
    b = Build("fort_test")
    hf = sculpt_terraced_hills(-20, -20, 20, 20, base_y=0, amplitude=4, terraces=2, seed=3)

    n_wall = build_curtain_wall(
        b,
        [(-14, -14), (14, -14), (14, 14), (-14, 14)],
        hf=hf,
        wall_height=8,
        closed=True,
        skip_zones=[(0, 14, 6.0)],
    )
    assert n_wall > 400

    n_tower = build_watchtower(b, -14, -14, hf=hf, radius=3.8, height=14, roof_height=6)
    assert n_tower > 200

    n_bart = build_bartizan(b, 0, 10, 0, radius=2.2, height=5)
    assert n_bart > 60

    n_gate = build_gatehouse(b, 0, 14, axis="z", hf=hf, gate_width=5, gate_height=7)
    assert n_gate > 300


def test_atmosphere_vfx():
    b = Build("atmo_test")
    b.fill(-10, 0, -10, 10, 0, 10, "stone_brick")

    assert add_god_rays(b, [(0, 8, -4), (1, 8, -4)], ray_dir=(0.4, -0.8, 0.4), length=10) > 8
    assert add_orbiting_rune_ring(b, 0, 16, 0, radius=6.0, node_count=6) > 30
    assert add_levitating_obelisk(b, 0, 1, 0, hover_gap=3, height=7) > 25
    assert add_energy_beam(b, (-8, 12, 0), (8, 16, 0), arc_height=4.0, thick=True) > 20
    assert add_sky_lantern_trail(b, (-6, 6, 8), (6, 12, 8), count=6) >= 6
    assert add_brazier(b, 5, 1, 5) == 12
    assert add_grand_hearth(b, -5, 1, -5, facing="s") > 30


def test_site_masterplan():
    b = Build("plan_test")
    hf = sculpt_terraced_hills(-26, -26, 26, 26, base_y=0, amplitude=6, terraces=3, seed=9)

    plan = SitePlan("mini_citadel")
    plan.add_perimeter_wall([(-20, -20), (20, -20), (20, 20), (-20, 20)], gate_edge=2, wall_height=7)
    plan.add_pad("keep", 0, -10, 6, 5, elevation=8, kind="keep", door_dir="s")
    plan.add_pad("plaza", 0, 3, 5, 5, elevation=4, kind="plaza", door_dir="n")
    plan.add_pad("hall", 11, 2, 4, 4, elevation=4, kind="hall", door_dir="w")
    plan.connect("keep", "plaza", style="auto", width=3)
    plan.connect("hall", "plaza", style="auto", width=3)

    report = plan.compile(b, hf, base_y=0, water_level=1, seed=9)
    assert report.total_blocks > 3000
    assert "keep" in report.pad_doors
    assert "plaza" in report.pad_doors


if __name__ == "__main__":
    test_fortress_components()
    test_atmosphere_vfx()
    test_site_masterplan()
    print("ALL CITADEL, FORTRESS & ATMOSPHERE TESTS PASSED!")
