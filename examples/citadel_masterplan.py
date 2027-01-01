"""Showcase: Arcane Fortress Citadel Masterplan.

Demonstrates dsl/mc_masterplan.py, dsl/mc_fortress.py, and dsl/mc_atmosphere.py
working together to generate an entire fortified multi-building compound:
  - Terraced hillside HeightField with fortified curtain wall, overhanging
    machicolations, 4 corner watchtowers, and a twin-tower grand gatehouse
    with raised iron portcullis (mc_fortress)
  - Multi-district SitePlan: elevated Royal Keep (with corner bartizans & rose
    window), central Compass Rose & Brazier Plaza, East Guild Hall, and West
    Arcane Workshop auto-connected by grand stairways and spline roads (mc_masterplan)
  - Dramatic atmospheric VFX: levitating crystal obelisk in the plaza, tilted
    glowing orbiting rune rings above the keep, parabolic arcane energy arcs
    linking the obelisk to the towers, stained-glass god-rays inside the keep,
    and a floating sky-lantern welcome trail through the gatehouse (mc_atmosphere)
  - Baked AO shading & rain-runoff weathering (mc_shading)
"""

from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "dsl"))

from mc_atmosphere import (
    add_energy_beam,
    add_god_rays,
    add_grand_hearth,
    add_levitating_obelisk,
    add_orbiting_rune_ring,
    add_sky_lantern_trail,
)
from mc_dsl import Build
from mc_masterplan import SitePlan
from mc_shading import apply_rain_weathering, bake_ao_shading
from mc_terrain import sculpt_terraced_hills


def build_citadel_masterplan() -> Build:
    b = Build("citadel_masterplan")

    # 1. Shared terraced hillside terrain
    hf = sculpt_terraced_hills(-36, -34, 36, 36, base_y=0, amplitude=8, terraces=4, scale=0.038, seed=27)

    # 2. Declarative multi-building SitePlan
    plan = SitePlan("arcane_citadel")

    # Fortified perimeter curtain wall with 4 corner watchtowers & South grand gatehouse (edge 2: (28,24)->(-28,24))
    plan.add_perimeter_wall(
        corners=[(-28, -26), (28, -26), (28, 24), (-28, 24)],
        gate_edge=2,
        wall_height=8,
        tower_radius=4.0,
        tower_height=15,
    )

    # Terraced districts inside the citadel walls
    plan.add_pad("keep", cx=0, cz=-13, rx=8, rz=6, elevation=10, kind="keep", door_dir="s")
    plan.add_pad("plaza", cx=0, cz=6, rx=6, rz=6, elevation=4, kind="plaza", door_dir="n")
    plan.add_pad("guild_hall", cx=16, cz=3, rx=5, rz=6, elevation=5, kind="hall", door_dir="w")
    plan.add_pad("workshop", cx=-16, cz=3, rx=5, rz=6, elevation=5, kind="workshop", door_dir="e")

    # Auto-routed grand stairways & spline cobblestone roads between districts
    plan.connect("keep", "plaza", style="stairway", width=5)
    plan.connect("guild_hall", "plaza", style="road", width=3)
    plan.connect("workshop", "plaza", style="road", width=3)

    report = plan.compile(b, hf, base_y=0, water_level=1, scatter_foliage=True, seed=27)

    # 3. Dramatic Atmospheric & Arcane VFX (mc_atmosphere)
    # Levitating crystal obelisk rising from the center of the Compass Rose Plaza
    add_levitating_obelisk(b, cx=0, base_y=6, cz=6, hover_gap=3, height=9)

    # Tilted glowing orbiting rune rings circling above the Royal Keep spire
    add_orbiting_rune_ring(b, cx=0, cy=33, cz=-13, radius=8.5, tilt_x_deg=22, tilt_z_deg=-14, node_count=8)
    add_orbiting_rune_ring(
        b,
        cx=0,
        cy=35,
        cz=-13,
        radius=6.0,
        tilt_x_deg=-25,
        tilt_z_deg=18,
        ring_block="light_blue_stained_glass",
        rune_block="chisel_voidstone_runic_cyan",
        glow_block="botania_sea_lamp",
        node_count=6,
    )

    # Parabolic arcane energy arcs from the plaza obelisk up to the Keep & corner towers
    obelisk_tip = (0, 19, 6)
    add_energy_beam(b, obelisk_tip, (0, 32, -13), arc_height=5.0, thick=True)
    add_energy_beam(b, obelisk_tip, (-28, 24, 24), arc_height=4.0, sheath_block="purple_stained_glass")
    add_energy_beam(b, obelisk_tip, (28, 24, 24), arc_height=4.0, sheath_block="purple_stained_glass")

    # Stained-glass volumetric god-rays slanting down inside the Keep from its south rose window
    add_god_rays(
        b,
        [(0, 19, -8), (-1, 18, -8), (1, 18, -8)],
        ray_dir=(0.0, -0.78, -0.62),
        length=9,
        glass_block="yellow_stained_glass",
    )

    # Roaring grand hearth inside the Royal Keep's north wall
    add_grand_hearth(b, cx=0, floor_y=12, cz=-18, facing="s")

    # Ascending ribbon of warm floating sky-lanterns guiding visitors through the South Gatehouse
    add_sky_lantern_trail(b, (0, 11, 34), (0, 16, 14), count=7, sway=2.5)

    # 4. Baked AO Shading & Rain-Runoff Weathering across all masonry
    bake_ao_shading(
        b,
        target_materials={"stone_brick"},
        ramp="gray_stone",
        max_dist=5,
        sun_weight=0.28,
        dither=0.10,
        height_lift=0.12,
    )
    apply_rain_weathering(
        b,
        target_materials={"stone_brick", "tuff_bricks", "stone"},
        streak_chance=0.25,
        max_streak_len=4,
    )

    # Scenic camera presets
    b.add_camera("hero_dusk", pos=(52, 42, 54), target=(0, 15, 0))
    b.add_camera("gatehouse_golden", pos=(16, 18, 48), target=(0, 13, 12))
    b.add_camera("plaza_arcane", pos=(18, 20, 22), target=(0, 16, -2))
    print(f"Compiled SitePlan: {len(report.pad_doors)} pads, {len(b.voxels)} total blocks")
    return b


def main() -> None:
    out_dir = os.path.join(ROOT, "out", "citadel_masterplan")
    os.makedirs(out_dir, exist_ok=True)
    b = build_citadel_masterplan()
    json_path = os.path.join(out_dir, "citadel_masterplan.json")
    b.save_json(json_path)
    print(f"Saved {json_path}: bounds={b.bounds()}")


if __name__ == "__main__":
    main()
