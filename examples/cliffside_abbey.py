"""Showcase: Cliffside Abbey & Floating Sanctum.

Demonstrates dsl/mc_terrain.py and dsl/mc_interiors.py working together
with our architectural DSL to produce a scenic, multi-elevation landmark:
  1. Sculpted craggy rock spire plateau + strata cliff faces (mc_terrain)
  2. Perched Gothic Abbey with auto-fitted buttressed foundations (fit_foundation)
  3. Exterior architectural greebling: flying buttresses, roof dormers,
     corbeled chimney with smoke wisps, hanging lanterns, banners, and finials
  4. Furnished Grand Nave & Arcane Study interiors (viewable via Y/X/Z slicer!)
  5. Floating island shrine linked by a multi-span Gothic arched bridge, plus
     a grand cliffside stairway and catenary suspension overlook bridge.
"""

from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "dsl"))

from mc_dsl import Build
from mc_geo import auto_light_dark_spots
from mc_grammar import drape_vines, grow_tree, wrap_building_facades
from mc_interiors import (
    RoomBox,
    add_banner_flags,
    add_chimney,
    add_dormer_window,
    add_flying_buttresses,
    add_gothic_finial,
    add_wall_lanterns,
    furnish_grand_hall,
    furnish_thaumcraft_study,
)
from mc_terrain import (
    build_arched_bridge,
    build_grand_stairway,
    build_suspension_bridge,
    fit_foundation,
    sculpt_floating_island,
    sculpt_rock_spire,
    smooth_heightfield,
    stamp_terrain,
)


def build_cliffside_abbey() -> Build:
    b = Build(
        "cliffside_abbey",
        palette={
            "foundation": "deepslate_bricks",
            "wall": "stone_brick",
            "frame": "deepslate_bricks",
            "trim": "chiseled_stone_brick",
            "accent": "chisel_marble",
            "glass": "purple_stained_glass_pane",
        },
    )

    # 1. Sculpt main craggy rock spire with flat buildable summit at y=16
    hf = sculpt_rock_spire(
        x0=-26,
        z0=-24,
        x1=24,
        z1=24,
        base_y=0,
        peak_y=16,
        plateau_rx=13.5,
        plateau_rz=11.5,
        center=(-2.0, 0.0),
        crag_scale=0.075,
        seed=42,
    )
    hf = smooth_heightfield(hf, iterations=2, talus_angle=2)
    stamp_terrain(b, hf, base_y=0, water_level=2, moss_chance=0.22, seed=42)

    # 2. Main Gothic Abbey perched on summit plateau (floor at y=17)
    ax0, az0, ax1, az1 = -14, -9, 10, 9
    floor_y = 17
    wall_top = 29

    # Auto-fit buttressed stone foundation down into the craggy cliff edges
    fit_foundation(
        b,
        hf,
        (ax0, az0, ax1, az1),
        floor_y=floor_y,
        style="buttressed",
        wall_block="stone_brick",
        trim_block="chiseled_stone_brick",
        accent_block="mossy_stone_brick",
        stair_base="stone_brick",
        pillar_spacing=6,
        seed=7,
    )

    # Abbey floor & hollow masonry shell
    b.fill(ax0, floor_y, az0, ax1, floor_y, az1, "chisel_marble")
    b.fill(ax0 + 1, floor_y, az0 + 1, ax1 - 1, floor_y, az1 - 1, "stone_brick")
    b.hollow_box(ax0, floor_y + 1, az0, ax1, wall_top, az1, "stone_brick")

    # Split-grammar Gothic facade detailing around the Abbey walls
    wrap_building_facades(
        b,
        ax0,
        az0,
        ax1,
        az1,
        floor_y + 1,
        wall_top,
        portal_side="e",
        portal_width=3,
        with_stage2=True,
    )

    # Carve grand front entrance on East wall (x=10, z=0) & South cliff stair door (x=-2, z=9)
    b.clear(ax1, floor_y + 1, -1, ax1, floor_y + 4, 1)
    b.clear(-3, floor_y + 1, az1, -1, floor_y + 4, az1)
    # Interior dividing arch between Grand Nave (x=-6..9) and Arcane Study (x=-13..-7)
    for z in range(az0 + 1, az1):
        for y in range(floor_y + 1, wall_top):
            if not (-2 <= z <= 2 and y <= floor_y + 5):
                b.set(-6, y, z, "stone_brick")

    # Pitched dark-spruce & deepslate gable roof running along X
    ridge_z = 0
    half_span = (az1 - az0) // 2  # 9
    for x in range(ax0 - 1, ax1 + 2):
        is_gable_end = x in (ax0 - 1, ax1 + 1)
        for step in range(half_span + 2):
            ry = wall_top + step
            zn = ridge_z - (half_span + 1 - step)
            zs = ridge_z + (half_span + 1 - step)
            roof_stair = "deepslate_brick" if is_gable_end else "spruce"
            if step <= half_span:
                b.place_stair(x, ry, zn, roof_stair, facing="s")
                b.place_stair(x, ry, zs, roof_stair, facing="n")
                # Fill gable triangle walls at ax0 and ax1
                if x in (ax0, ax1):
                    for gz in range(zn + 1, zs):
                        b.set(x, ry, gz, "stone_brick")
            else:
                b.set(x, ry, ridge_z, "deepslate_brick_slab")

    # 3. Exterior Architectural Greebling!
    # Flying buttresses flanking North and South walls (grounded into cliff terrain!)
    add_flying_buttresses(
        b,
        wall_coord=az0,
        positions=[-10, -4, 2, 8],
        base_y=floor_y - 2,
        top_y=wall_top - 1,
        axis="z",
        outward_sign=-1,
        reach=4,
        stone_block="stone_brick",
        trim_block="chiseled_stone_brick",
        stair_base="stone_brick",
        pinnacle=True,
        hf=hf,
    )
    add_flying_buttresses(
        b,
        wall_coord=az1,
        positions=[-10, 4, 8],
        base_y=floor_y - 2,
        top_y=wall_top - 1,
        axis="z",
        outward_sign=1,
        reach=4,
        stone_block="stone_brick",
        trim_block="chiseled_stone_brick",
        stair_base="stone_brick",
        pinnacle=True,
        hf=hf,
    )

    # Roof dormer windows on South & North pitched slopes
    add_dormer_window(b, -8, wall_top + 2, az1 - 1, facing="s", width=5, height=4, roof_stair="spruce", glass_block="yellow_stained_glass_pane")
    add_dormer_window(b, 4, wall_top + 2, az1 - 1, facing="s", width=5, height=4, roof_stair="spruce", glass_block="yellow_stained_glass_pane")
    add_dormer_window(b, -2, wall_top + 2, az0 + 1, facing="n", width=5, height=4, roof_stair="spruce", glass_block="yellow_stained_glass_pane")

    # Corbeled brick chimney with drifting smoke wisps
    add_chimney(b, -12, wall_top + 3, -4, height=8, brick_block="bricks", trim_block="stone_brick", smoke_wisps=True)

    # Roof ridge finials
    for fx in (ax0, -2, ax1):
        add_gothic_finial(b, fx, wall_top + half_span + 2, ridge_z, height=5)

    # Hanging medieval banners & cantilevered wall lanterns
    add_banner_flags(
        b,
        [(ax1, wall_top - 2, -4), (ax1, wall_top - 2, 4)],
        outward_dx=1,
        outward_dz=0,
        primary_wool="purple_wool",
        trim_wool="yellow_wool",
        length=5,
    )
    add_wall_lanterns(
        b,
        [(ax1, floor_y + 5, -2), (ax1, floor_y + 5, 2), (-5, floor_y + 5, az1), (1, floor_y + 5, az1)],
        outward_dx=1,
        outward_dz=0,
    )

    # 4. Rich Interior Furnishings (Grand Nave + Arcane Study)
    nave_room = RoomBox(-5, floor_y + 1, az0 + 1, ax1 - 1, wall_top - 1, az1 - 1)
    furnish_grand_hall(
        b,
        nave_room,
        carpet_color="red",
        border_color="yellow",
        wood_base="dark_oak",
        chandelier=True,
        wall_sconces=True,
        planters=True,
    )
    study_room = RoomBox(ax0 + 1, floor_y + 1, az0 + 1, -7, wall_top - 1, az1 - 1)
    furnish_thaumcraft_study(
        b,
        study_room,
        stone_block="chisel_arcane",
        rune_block="chisel_arcane_rune",
        carpet_color="purple",
    )

    # 5. Floating Island Shrine to the East
    island_cx, island_cy, island_cz = 40, 17, 0
    sculpt_floating_island(
        b,
        cx=island_cx,
        cy=island_cy,
        cz=island_cz,
        rx=10,
        rz=10,
        depth=14,
        top_rise=2,
        seed=99,
    )
    # Small open-air gazebo pavilion on the floating island
    g_y = island_cy + 2
    for dx in range(-4, 5):
        for dz in range(-4, 5):
            if abs(dx) + abs(dz) <= 6:
                b.set(island_cx + dx, g_y, island_cz + dz, "chisel_marble" if (dx + dz) % 2 == 0 else "chisel_arcane")
    for px, pz in ((-3, -3), (3, -3), (-3, 3), (3, 3)):
        for dy in range(1, 7):
            b.set(island_cx + px, g_y + dy, island_cz + pz, "quartz_pillar_y")
    for step in range(5):
        r = 4 - step
        for dx in range(-r, r + 1):
            for dz in range(-r, r + 1):
                if abs(dx) == r or abs(dz) == r or step == 4:
                    b.set(island_cx + dx, g_y + 7 + step, island_cz + dz, "deepslate_bricks" if step < 4 else "chisel_glowstone_ornate")
    add_gothic_finial(b, island_cx, g_y + 12, island_cz, height=4)
    # Glowing arcane crystal centerpiece inside gazebo
    b.set(island_cx, g_y + 1, island_cz, "chisel_arcane_rune")
    b.set(island_cx, g_y + 2, island_cz, "botania_sea_lamp")

    # 6. Multi-Span Gothic Arched Bridge from Abbey East Door to Floating Island!
    build_arched_bridge(
        b,
        p0=(ax1 + 1, floor_y, 0),
        p1=(island_cx - 9, g_y, 0),
        width=5,
        spans=2,
        arch_rise=6,
        deck_crown=1,
        deck_block="stone_brick",
        deck_trim="chiseled_stone_brick",
        arch_block="deepslate_bricks",
        parapet_block="cobblestone_wall",
        pillar_block="stone_brick",
        lamp_block="lantern",
        hf=hf,
        default_pier_bottom=2,
        ground_end_piers=False,
    )

    # 7. Grand Cliffside Stairway descending South from the Abbey courtyard
    build_grand_stairway(
        b,
        p0=(-2, floor_y, az1 + 1),
        p1=(-2, 3, 24),
        width=5,
        stair_base="stone_brick",
        landing_block="chiseled_stone_brick",
        balustrade_block="cobblestone_wall",
        lamp_block="lantern",
        hf=hf,
    )

    # 8. Small overlook crag to the West + Catenary Suspension Bridge
    sculpt_floating_island(b, cx=-34, cy=16, cz=-6, rx=6, rz=6, depth=9, top_rise=1, seed=21)
    build_suspension_bridge(
        b,
        p0=(ax0 - 2, floor_y, -5),
        p1=(-29, 17, -6),
        width=3,
        sag=2.0,
        tower_height=6,
        deck_block="spruce_slab",
        edge_block="spruce_planks",
        tower_block="dark_oak_log",
        cable_block="chain",
        railing_block="oak_fence",
        lamp_block="lantern_hanging",
        hf=hf,
    )

    # 9. Organic L-system trees & hanging vines on the cliffs and island
    grow_tree(b, -34, 18, -6, height=9, wood="dark_oak_log_y", leaves="spruce_leaves", canopy_radius=3.0, seed=5)
    grow_tree(b, island_cx + 5, g_y, island_cz + 5, height=8, wood="oak_log_y", leaves="oak_leaves", canopy_radius=2.8, seed=12)
    drape_vines(b, island_cx - 10, island_cy - 1, island_cz - 10, island_cx + 10, island_cy + 1, island_cz + 10, leaf_material="oak_leaves", density=0.14, max_drop=5, seed=3)

    auto_light_dark_spots(b, mode="enderio_painted", stage1_lamp="lantern", max_lights=24)

    # Add scenic camera presets
    b.add_camera("hero_se", pos=(52, 42, 44), target=(8, 18, 0))
    b.add_camera("bridge_angle", pos=(24, 24, 28), target=(22, 18, 0))
    b.add_camera("abbey_nw", pos=(-44, 38, -32), target=(-2, 22, 0))
    return b


def main() -> None:
    out_dir = os.path.join(ROOT, "out", "cliffside_abbey")
    os.makedirs(out_dir, exist_ok=True)
    b = build_cliffside_abbey()
    json_path = os.path.join(out_dir, "cliffside_abbey.json")
    b.save_json(json_path)
    report = b.lint()
    print(f"Built {b.name}: {len(b.voxels)} blocks, bounds={b.bounds()}")
    print(f"Lint: dark_interior={report.get('dark_interior_tiles', 0)}, warnings={len(report.get('warnings', []))}")


if __name__ == "__main__":
    main()
