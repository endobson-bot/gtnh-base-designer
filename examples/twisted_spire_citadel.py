"""Twisted Arcane Spire & WFC Cloister Demo — Showcasing SDFs (#1), Split Grammars/L-Systems/WFC (#2), and CIELAB Palette Solver (#4)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "dsl"))

from mc_dsl import Build
from mc_geo import GradientBrush, auto_light_dark_spots
from mc_grammar import (
    BandRule,
    WfcTile,
    drape_vines,
    grow_crystal_cluster,
    grow_tree,
    solve_wfc_grid,
    stamp_wfc_layout,
    wrap_building_facades,
)
from mc_palette import solve_gradient, suggest_60_30_10_palette
from mc_sdf import (
    op_shell,
    op_smooth_union,
    op_taper_y,
    op_twist_y,
    sd_cone,
    sd_octagonal_prism,
    sd_torus,
    voxelize_sdf,
)


def _make_cloister_tile(name: str, open_dirs: str, pal: dict) -> Build:
    t = Build(name, palette=pal)
    t.fill(0, 0, 0, 4, 0, 4, "@floor")
    # Corner pillars & perimeter arches where closed
    for cx in (0, 4):
        for cz in (0, 4):
            t.pillar(cx, cz, 1, 4, "@frame")
    t.fill(0, 5, 0, 4, 5, 4, "@wall")
    t.clear(1, 5, 1, 3, 5, 3)  # open courtyard skylight in center of each tile
    if "N" not in open_dirs:
        t.fill(1, 1, 0, 3, 4, 0, "@wall")
        t.fill(2, 2, 0, 2, 3, 0, "@glass")
    if "S" not in open_dirs:
        t.fill(1, 1, 4, 3, 4, 4, "@wall")
        t.fill(2, 2, 4, 2, 3, 4, "@glass")
    if "W" not in open_dirs:
        t.fill(0, 1, 1, 0, 4, 3, "@wall")
        t.fill(0, 2, 2, 0, 3, 2, "@glass")
    if "E" not in open_dirs:
        t.fill(4, 1, 1, 4, 4, 3, "@wall")
        t.fill(4, 2, 2, 4, 3, 2, "@glass")
    return t


def build_twisted_spire_citadel() -> Build:
    # 1. Perceptual CIELAB Palette Solver (#4)
    pal = suggest_60_30_10_palette("tc_arcane_stone", mood="arcane")
    pal.update({
        "wall": "chisel_marble",
        "frame": "polished_blackstone_bricks",
        "foundation": "deepslate_bricks",
        "trim": "chiseled_blackstone",
        "accent": "chisel_voidstone_runic_purple",
        "floor": "smooth_stone_double_slab",
        "glass": "purple_stained_glass_pane",
    })
    spire_grad_stops = solve_gradient("#1a1426", "#9690b8", stops=5, max_noise=0.40)
    spire_brush = GradientBrush(spire_grad_stops, y_min=10, y_max=30, jitter=0.18)

    b = Build("gtnh_twisted_spire_citadel", palette=pal)

    # 2. CGA Split-Grammar Base Hall (#2): 15x15 base hall at x=0..14, z=0..14, y=0..10
    b.fill(0, 0, 0, 14, 0, 14, "@floor")
    b.fill(1, 10, 1, 13, 10, 13, "@frame")
    bands = (
        BandRule("plinth", height=2, material="@foundation", trim="@trim"),
        BandRule("story", height=0, weight=1.0, material="@wall", trim="@frame", glass="@glass", bay_width=4),
        BandRule("cornice", height=1, material="@frame", trim="@accent"),
        BandRule("parapet", height=1, material="@trim", trim="@frame"),
    )
    wrap_building_facades(b, 0, 0, 14, 14, 0, 10, bands=bands, portal_side="s", portal_width=4, with_stage2=True)

    # 3. SDF Sculpted Twisted & Tapered Arcane Spire + Smooth-Unioned Floating Halo Ring (#1)
    cx, cz = 7.0, 7.0
    tower_body = op_twist_y(
        op_taper_y(sd_octagonal_prism(cx, cz, 10.0, 26.0, 5.4), y_base=10.0, rate=0.025, cx=cx, cz=cz),
        deg_per_block=6.5, cx=cx, cz=cz, y_origin=10.0,
    )
    spire_cap = sd_cone(cx, 25.0, cz, 3.6, 8.0)
    ring_halo = sd_torus(cx, 19.0, cz, major_r=7.8, minor_r=1.15, axis="y")
    spire_sdf = op_shell(op_smooth_union(tower_body, spire_cap, k=1.5), thickness=1.5)

    voxelize_sdf(
        b, spire_sdf, (0, 11, 0, 14, 34, 14), spire_brush,
        fit_mode="carpenters", slope_cover="polished_blackstone_bricks",
    )
    voxelize_sdf(
        b, ring_halo, (-2, 17, -2, 16, 21, 16), "amethyst_block",
        fit_mode="blocks",
    )
    # Glowing Lapis Caelestis spire beacon tip
    b.pillar(7, 7, 33, 35, "lapis_caelestis_purple")

    # 4. WFC Modular Cloister Wing (#2) attached to the East (x=15..29, z=0..14)
    wfc_tiles = [
        WfcTile("straight", _make_cloister_tile("straight", "NS", pal), ("open", "wall", "open", "wall"), weight=1.6),
        WfcTile("corner", _make_cloister_tile("corner", "NE", pal), ("open", "open", "wall", "wall"), weight=1.6),
        WfcTile("tee", _make_cloister_tile("tee", "NEW", pal), ("open", "open", "wall", "open"), weight=1.2),
        WfcTile("cross", _make_cloister_tile("cross", "NESW", pal), ("open", "open", "open", "open"), weight=0.9, rotations=(0,)),
        WfcTile("end", _make_cloister_tile("end", "N", pal), ("open", "wall", "wall", "wall"), weight=0.5),
    ]
    solved = solve_wfc_grid(wfc_tiles, 3, 3, border_socket="wall", seed=2027)
    stamp_wfc_layout(b, solved, tile_size=5, origin=(15, 0, 0))
    # Connect base hall to WFC cloister with an open doorway
    b.clear(14, 1, 6, 16, 4, 8)

    # 5. L-System Arcane Tree, Crystal Clusters & Draped Vines (#2)
    grow_tree(b, 22, 1, 20, height=10, trunk_radius=1.1, wood="dark_oak_log_y", leaves="dark_oak_leaves", canopy_radius=3.2, seed=77)
    grow_crystal_cluster(b, 3, 1, 18, count=6, length=4.5, material="amethyst_block", tip_material="lapis_caelestis_purple", seed=19)
    grow_crystal_cluster(b, 12, 1, 18, count=5, length=3.8, material="amethyst_block", tip_material="lapis_caelestis_cyan", seed=23)
    drape_vines(b, 15, 2, 0, 29, 5, 14, leaf_material="spruce_leaves", density=0.14, max_drop=2, seed=55)

    # 6. Auto-light all dark interior floor tiles with flush EnderIO Painted Glowstone -> 0 dark spots!
    auto_light_dark_spots(b, mode="enderio_painted", max_lights=48)

    b.add_camera("hero_approach", pos=(-10.0, 12.0, 32.0), target=(11.0, 12.0, 8.0), fov=56)
    b.add_camera("hall_interior", pos=(7.0, 3.0, 12.5), target=(7.0, 4.5, 2.0), fov=74)
    return b


if __name__ == "__main__":
    out_dir = REPO_ROOT / "out" / "twisted_spire_citadel"
    b = build_twisted_spire_citadel()
    bundle = b.export_two_stage(out_dir)
    print(json.dumps({"lint": b.lint(), "bundle": bundle}, indent=2))
