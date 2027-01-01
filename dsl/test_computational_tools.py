"""Tests for mc_sdf.py (SDF + auto-normal fitting), mc_grammar.py (Split Grammar, L-Systems, WFC), and mc_palette.py (CIELAB)."""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "dsl"))

from mc_dsl import Build
from mc_grammar import (
    BandRule,
    WfcTile,
    build_facade,
    drape_vines,
    grow_crystal_cluster,
    grow_tree,
    lsystem_expand,
    solve_wfc_grid,
    stamp_wfc_layout,
    wrap_building_facades,
)
from mc_palette import nearest_blocks, rgb_to_lab, solve_gradient, suggest_60_30_10_palette
from mc_sdf import (
    op_shell,
    op_smooth_union,
    op_taper_y,
    op_twist_y,
    sd_cone,
    sd_octagonal_prism,
    sd_sphere,
    sd_torus,
    voxelize_sdf,
)


def test_sdf_and_auto_normal_fitting() -> None:
    # Smooth-unioned twisted octagonal spire + cone cap
    base = op_twist_y(op_taper_y(sd_octagonal_prism(0, 0, 0, 10, 4.0), y_base=0, rate=0.04), deg_per_block=8.0)
    cap = sd_cone(0, 9, 0, 3.2, 5.0)
    shape = op_shell(op_smooth_union(base, cap, k=1.2), thickness=1.5)

    # Test stair fitting
    b1 = Build("sdf_stairs")
    n1 = voxelize_sdf(b1, shape, (-6, 0, -6, 6, 15, 6), "deepslate_bricks", fit_mode="stairs", stair_material="deepslate_brick", slab_material="deepslate_brick")
    assert n1 > 50
    assert any("stairs:" in a for a in b1.voxels.values()), "Expected auto-normal fitted stairs"

    # Test Carpenter's slope fitting
    b2 = Build("sdf_carpenters")
    n2 = voxelize_sdf(b2, sd_sphere(0, 5, 0, 4.2), (-5, 0, -5, 5, 10, 5), "chisel_marble", fit_mode="carpenters")
    assert n2 > 50
    assert any(te.category == "carpenters" for te in b2.tile_entities.values()), "Expected Carpenter's slopes"

    # Test ArchitectureCraft roof_tile fitting
    b3 = Build("sdf_archcraft")
    n3 = voxelize_sdf(b3, sd_torus(0, 4, 0, 4.0, 1.5), (-6, 1, -6, 6, 7, 6), "chisel_marble", fit_mode="archcraft")
    assert n3 > 30
    assert any(te.category == "architecturecraft" for te in b3.tile_entities.values()), "Expected ArchCraft roof_tiles"


def test_split_grammar_lsystems_and_wfc() -> None:
    b = Build(
        "grammar_test",
        palette={
            "foundation": "deepslate_bricks",
            "wall": "chisel_marble",
            "frame": "polished_blackstone_bricks",
            "trim": "chiseled_blackstone",
            "accent": "chisel_nether_brass",
            "glass": "cyan_stained_glass_pane",
        },
    )
    wrap_building_facades(b, 0, 0, 14, 10, 0, 9, portal_side="s", portal_width=4, with_stage2=True)
    assert len(b.voxels) > 200
    assert len(b.tile_entities) > 0  # cornice microblock strips

    # L-System expansion & organic generators
    assert lsystem_expand("A", {"A": "AB", "B": "A"}, 4) == "ABAABABA"
    grow_tree(b, 20, 0, 5, height=9, seed=11)
    grow_crystal_cluster(b, 20, 0, 14, count=5, length=4.0, seed=22)
    b.fill(18, 8, 18, 22, 8, 22, "stone_brick")
    assert drape_vines(b, 18, 4, 18, 22, 8, 22, density=0.8, seed=33) > 0

    # WFC solver: 3x3 connected hallway/courtyard grid with border='wall'
    def make_tile(name: str, open_dirs: str) -> Build:
        t = Build(name)
        t.fill(0, 0, 0, 4, 0, 4, "smooth_stone_double_slab")
        for x in range(5):
            if "N" not in open_dirs:
                t.pillar(x, 0, 1, 3, "stone_brick")
            if "S" not in open_dirs:
                t.pillar(x, 4, 1, 3, "stone_brick")
        for z in range(5):
            if "W" not in open_dirs:
                t.pillar(0, z, 1, 3, "stone_brick")
            if "E" not in open_dirs:
                t.pillar(4, z, 1, 3, "stone_brick")
        return t

    tiles = [
        WfcTile("dead_end", make_tile("dead", "N"), ("open", "wall", "wall", "wall"), weight=0.6),
        WfcTile("straight", make_tile("straight", "NS"), ("open", "wall", "open", "wall"), weight=1.5),
        WfcTile("corner", make_tile("corner", "NE"), ("open", "open", "wall", "wall"), weight=1.5),
        WfcTile("tee", make_tile("tee", "NEW"), ("open", "open", "wall", "open"), weight=1.2),
        WfcTile("cross", make_tile("cross", "NESW"), ("open", "open", "open", "open"), weight=0.8, rotations=(0,)),
        WfcTile("solid", make_tile("solid", ""), ("wall", "wall", "wall", "wall"), weight=0.2, rotations=(0,)),
    ]
    solved = solve_wfc_grid(tiles, 3, 3, border_socket="wall", seed=7)
    assert len(solved) == 3 and len(solved[0]) == 3

    wfc_build = Build("wfc_out")
    stamp_wfc_layout(wfc_build, solved, tile_size=5, origin=(0, 0, 0))
    assert len(wfc_build.voxels) > 100


def test_cielab_palette_solver() -> None:
    L_dark, _, _ = rgb_to_lab((20, 18, 29))
    L_light, _, _ = rgb_to_lab((235, 232, 225))
    assert L_light > L_dark + 60

    near = nearest_blocks("#2a2630", k=5, max_noise=0.40, emissive=False)
    assert len(near) == 5
    assert near[0][1] < 15.0

    grad = solve_gradient("#1a1624", "#d8dce2", stops=5, max_noise=0.40)
    assert len(grad) == 5
    assert len(set(grad)) == 5

    pal = suggest_60_30_10_palette("#3a3448", mood="arcane")
    for key in ("wall", "frame", "foundation", "floor", "accent", "light", "glass"):
        assert key in pal


if __name__ == "__main__":
    test_sdf_and_auto_normal_fitting()
    test_split_grammar_lsystems_and_wfc()
    test_cielab_palette_solver()
    print("ALL COMPUTATIONAL DESIGN TOOL TESTS PASSED!")
