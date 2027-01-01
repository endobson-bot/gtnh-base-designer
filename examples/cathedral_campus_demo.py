"""Cathedral Sanctum Campus Demo — Showcasing Enhancements #1, #2, and #3.

Built in ~70 lines using:
  - Composable kitbash components (`make_ribbed_bay`, `make_grand_portal`, `make_gothic_buttress`,
    `make_rose_window`, `make_watch_turret`) stamped with 90° rotation & radial symmetry
  - 3D geometry (`polygon_extrude`, ribbed `dome` with oculus, `catenary_bridge`)
  - Procedural surface brushes (`GradientBrush`, `weather_edges`)
  - Stage 2 auto-detailers (`auto_light_dark_spots` -> 0 dark tiles!, `auto_micro_trim`)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "dsl"))

from mc_dsl import Build
from mc_geo import (
    GradientBrush,
    apply_brush,
    auto_light_dark_spots,
    auto_micro_trim,
    catenary_bridge,
    dome,
    polygon_extrude,
    weather_edges,
)
from mc_kitbash import (
    make_gothic_buttress,
    make_grand_portal,
    make_ribbed_bay,
    make_rose_window,
    make_watch_turret,
)


def build_cathedral_campus() -> Build:
    pal = {
        "foundation": "deepslate_bricks",
        "wall": "chisel_marble",
        "frame": "polished_blackstone_bricks",
        "trim": "chiseled_blackstone",
        "accent": "chisel_nether_brass",
        "floor": "smooth_stone_double_slab",
        "glass": "cyan_stained_glass_pane",
        "glass_block": "cyan_stained_glass",
        "stair": "polished_blackstone_brick",
        "slab": "deepslate_brick",
        "light": "lantern",
    }
    b = Build("gtnh_cathedral_sanctum", palette=pal)
    cx, cz = 16, 16

    # 1. Central Octagonal Sanctum + Ribbed Oculus Dome
    polygon_extrude(b, cx, cz, radius=9.2, sides=8, y1=0, y2=11, material="@wall", hollow=True, floor="@floor")
    polygon_extrude(b, cx, cz, radius=9.6, sides=8, y1=0, y2=1, material="@foundation", hollow=True)
    polygon_extrude(b, cx, cz, radius=9.8, sides=8, y1=11, y2=11, material="@frame", hollow=True)
    dome(b, cx, 12, cz, radius=9.3, height=7, material="@wall", rib_material="@frame", rib_count=8, oculus_radius=2.0)

    # 2. Four Radially-Stamped Vaulted Nave Wings (with groin vaults + Stage 2 trim)
    bay = make_ribbed_bay(width=8, depth=6, height=9, palette=pal, with_stage2=True)
    b.stamp(bay, offset=(cx - 4, 0, cz + 8), rot_y=0)
    b.stamp(bay, offset=(cx + 4, 0, cz - 8), rot_y=180)
    b.stamp(bay, offset=(cx - 8, 0, cz - 4), rot_y=90)
    b.stamp(bay, offset=(cx + 8, 0, cz + 4), rot_y=270)

    # Clear archway openings connecting central sanctum to the 4 wings
    b.clear(cx - 2, 1, cz + 7, cx + 2, 6, cz + 10)
    b.clear(cx - 2, 1, cz - 10, cx + 2, 6, cz - 7)
    b.clear(cx - 10, 1, cz - 2, cx - 7, 6, cz + 2)
    b.clear(cx + 7, 1, cz - 2, cx + 10, 6, cz + 2)

    # 3. Grand South Portal + Rose Windows on N/E/W wings + 4 Diagonal Watch Turrets
    portal = make_grand_portal(width=6, height=7, palette=pal, with_stage2=True)
    b.stamp(portal, offset=(cx, 0, cz + 14), rot_y=0)

    rose = make_rose_window(radius=3, palette=pal, with_stage2=True)
    b.stamp(rose, offset=(cx, 2, cz - 14), rot_y=180)
    b.stamp(rose, offset=(cx - 14, 2, cz), rot_y=90)
    b.stamp(rose, offset=(cx + 14, 2, cz), rot_y=270)

    turret = make_watch_turret(radius=3, height=14, palette=pal, with_stage2=True)
    for dx, dz in ((-10, -10), (10, -10), (-10, 10), (10, 10)):
        b.stamp(turret, offset=(cx + dx, 0, cz + dz))

    # 4. Radially-Stamped Gothic Buttresses flanking the sanctum
    buttress = make_gothic_buttress(height=10, depth=3, palette=pal, with_stage2=True)
    for off, rot in (((cx - 5, 0, cz + 10), 0), ((cx + 5, 0, cz + 10), 0), ((cx - 5, 0, cz - 10), 180), ((cx + 5, 0, cz - 10), 180)):
        b.stamp(buttress, offset=off, rot_y=rot)

    # 5. Arched Entrance Bridge leading to the South Portal
    catenary_bridge(b, cx, 0, cz + 17, cx, 0, cz + 25, width=5, deck_material="@floor", arch_rise=1.6, arch_material="@foundation", rail_material="blackstone_wall")

    # 6. Procedural Vertical Gradient on lower masonry + subtle edge weathering
    grad = GradientBrush(["deepslate_tiles", "deepslate_bricks", "polished_blackstone_bricks"], y_min=0, y_max=3, jitter=0.25)
    apply_brush(b, grad, only_blocks=["deepslate_bricks"], bounds=(0, 0, 0, 32, 3, 45))
    weather_edges(b, ["polished_blackstone_bricks"], "deepslate_bricks", chance=0.20)

    # 7. Stage 2 Auto-Detailers: zero-dark-tile flush EnderIO Painted Glowstone + interior crown molding!
    auto_light_dark_spots(b, mode="enderio_painted", max_lights=48)
    auto_micro_trim(b, cornice_material="@accent", thickness=1)

    b.add_camera("sanctum_interior", pos=(cx, 3.0, cz + 9.0), target=(cx, 7.0, cz), fov=76)
    b.add_camera("portal_approach", pos=(cx + 8.0, 6.0, cz + 28.0), target=(cx, 7.0, cz + 10.0), fov=56)
    return b


if __name__ == "__main__":
    out_dir = REPO_ROOT / "out" / "cathedral_sanctum"
    b = build_cathedral_campus()
    bundle = b.export_two_stage(out_dir)
    print(json.dumps({"lint": b.lint(), "bundle": bundle}, indent=2))
