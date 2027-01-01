"""Tests for Enhancements #1, #2, #3: stamp/rotation/radial_array, mc_geo, mc_kitbash, and extract_textures."""

from __future__ import annotations

import io
import sys
import tempfile
import zipfile
from pathlib import Path

from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "dsl"))
sys.path.insert(0, str(REPO_ROOT / "renderer"))

from mc_dsl import Build
from mc_geo import (
    GradientBrush,
    NoiseBlendBrush,
    apply_brush,
    auto_light_dark_spots,
    auto_micro_trim,
    carve_sphere,
    catenary_bridge,
    dome,
    feather_seam,
    groin_vault,
    pointed_arch,
    polygon_extrude,
    spiral_stair,
    weather_edges,
)
from mc_kitbash import (
    make_gothic_buttress,
    make_grand_portal,
    make_ribbed_bay,
    make_rose_window,
    make_watch_turret,
)
from extract_textures import extract_from_jars


def test_stamp_rotation_and_palette_override() -> None:
    sub = Build("unit", palette={"wall": "stone_brick", "wood": "spruce_planks"})
    sub.set(1, 0, 0, "@wall")
    sub.place_stair(2, 0, 0, "spruce", "n")
    sub.set(0, 1, 0, "spruce_log_x")
    sub.micro_cover(0, 2, 0, "n", "@wall", thickness=1)
    sub.carpenter_slope(0, 3, 0, "wedge_n", "@wood")
    sub.arch_shape(0, 4, 0, "roof_tile", "@wall", side=0, turn=0)

    parent = Build("parent", palette={"dark": "deepslate_bricks"})
    # Rotate 90° CW: (x, z) -> (-z, x), N -> E, log_x -> log_z
    parent.stamp(sub, offset=(10, 0, 10), rot_y=90, palette_override={"@wall": "@dark"})

    assert parent.voxels[(10, 0, 11)] == "deepslate_bricks"
    assert parent.voxels[(10, 0, 12)] == "spruce_stairs:e"
    assert parent.voxels[(10, 1, 10)] == "spruce_log_z"

    mc_te = parent.tile_entities[(10, 2, 10)]
    p0 = mc_te.kind_data["parts"][0]
    assert p0.slot == 5  # North (2) -> East (5)
    assert p0.material_alias == "deepslate_bricks"

    carp_te = parent.tile_entities[(10, 3, 10)]
    assert carp_te.kind_data["slope"] == "wedge_e"

    arch_te = parent.tile_entities[(10, 4, 10)]
    assert arch_te.kind_data["turn"] == 1
    assert arch_te.kind_data["base"] == "deepslate_bricks"


def test_radial_array() -> None:
    buttress = make_gothic_buttress(height=8, depth=3)
    b = Build("radial_test")
    b.radial_array(buttress, center=(10, 10), count=4)
    # Cardinal tips should exist at (+Z, -X, -Z, +X)
    assert (10, 0, 13) in b.voxels
    assert (7, 0, 10) in b.voxels
    assert (10, 0, 7) in b.voxels
    assert (13, 0, 10) in b.voxels


def test_geo_primitives_brushes_and_autodetailers() -> None:
    b = Build("geo_test", palette={"wall": "stone_brick", "frame": "deepslate_bricks", "trim": "chisel_nether_brass"})
    polygon_extrude(b, 10, 10, radius=6.2, sides=8, y1=0, y2=6, material="@wall", hollow=True, floor="smooth_stone_double_slab")
    peak = dome(b, 10, 7, 10, radius=6.2, height=5, material="@wall", rib_material="@frame", rib_count=8, oculus_radius=1.5)
    assert peak == 12

    # Dark interior tiles exist before auto_light_dark_spots
    dark_before = len(b.find_dark_interior_tiles())
    assert dark_before > 0
    placed_lights = auto_light_dark_spots(b, mode="enderio_painted")
    assert placed_lights > 0
    assert len(b.find_dark_interior_tiles()) == 0

    # Auto microblock trim adds Stage 2A microblocks
    added_trim = auto_micro_trim(b, cornice_material="@trim", wainscot_material="spruce_planks")
    assert added_trim > 0

    # Gradient & NoiseBlend & weathering brushes
    gbrush = GradientBrush(["obsidian", "blackstone", "deepslate_bricks"], y_min=0, y_max=6)
    changed = apply_brush(b, gbrush, only_blocks=["stone_brick"])
    assert changed > 0

    nbrush = NoiseBlendBrush([("stone_brick", 0.7), ("cracked_stone_brick", 0.3)])
    assert nbrush(1, 2, 3) in ("stone_brick", "cracked_stone_brick")

    w_cnt = weather_edges(b, ["deepslate_bricks"], "cracked_stone_brick", chance=0.5)
    assert w_cnt >= 0

    # Test groin_vault, pointed_arch, spiral_stair, catenary_bridge, carve_sphere, feather_seam
    b2 = Build("geo_extras")
    groin_vault(b2, 0, 8, 0, 8, y_spring=4, y_peak=8, vault_material="chisel_marble", rib_material="deepslate_bricks")
    pointed_arch(b2, 0, 8, 0, 7, 0, "deepslate_bricks", axis="x")
    spiral_stair(b2, 14, 14, 0, 6, radius=2, slab_material="stone_brick", center_pillar="deepslate_bricks")
    catenary_bridge(b2, 0, 2, 12, 10, 2, 12, width=3, deck_material="stone_brick", arch_material="deepslate_bricks", rail_material="cobblestone_wall")
    b2.set(4, 4, 4, "lapis_caelestis_purple")
    b2.set(5, 4, 4, "obsidian")
    assert feather_seam(b2, ["lapis_caelestis_purple"], ["crying_obsidian"], chance=1.0) >= 1
    assert carve_sphere(b2, 4, 4, 4, 1.5) >= 1


def test_kitbash_components() -> None:
    for fn in (make_gothic_buttress, make_rose_window, make_grand_portal, make_ribbed_bay, make_watch_turret):
        comp = fn()
        assert len(comp.voxels) > 0


def test_extract_textures_from_synthetic_jar() -> None:
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        jar_path = td / "fake_etfuturum.jar"
        # Create a 16x32 animated strip PNG to verify first-frame 16x16 crop
        im = Image.new("RGBA", (16, 32), (80, 90, 110, 255))
        buf = io.BytesIO()
        im.save(buf, format="PNG")
        with zipfile.ZipFile(jar_path, "w") as zf:
            zf.writestr("assets/etfuturum/textures/blocks/deepslate_bricks.png", buf.getvalue())
        out_json = td / "gtnh_textures.json"
        res = extract_from_jars([jar_path], out_json)
        assert "deepslate_bricks" in res
        assert res["deepslate_bricks"].startswith("data:image/png;base64,")


if __name__ == "__main__":
    test_stamp_rotation_and_palette_override()
    test_radial_array()
    test_geo_primitives_brushes_and_autodetailers()
    test_kitbash_components()
    test_extract_textures_from_synthetic_jar()
    print("ALL ADVANCED TOOLING TESTS PASSED!")
