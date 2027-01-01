"""End-to-end tests for complex blocks, typed NBT TileEntities, mirroring, and two-stage export."""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

DSL_DIR = Path(__file__).resolve().parent
if str(DSL_DIR) not in sys.path:
    sys.path.insert(0, str(DSL_DIR))

from mc_dsl import Build
from mc_schematic import NBTByte, NBTInt, read_schematic


def test_microblocks_multipart_merge_and_roundtrip() -> None:
    b = Build("micro_test", palette={"trim": "deepslate_bricks", "wood": "spruce_planks"})
    b.fill(0, 0, 0, 3, 0, 3, "stone_brick")
    # Place 3 microblock parts into the SAME (1, 1, 1) voxel cell
    b.micro_cover(1, 1, 1, "n", "@trim", thickness=1)
    b.micro_strip(1, 1, 1, "top_n", "@wood", thickness=2)
    b.micro_corner(1, 1, 1, "bottom_se", "glowstone", thickness=1)
    # Hollow panel for cable pass-through
    b.micro_hollow(2, 1, 1, "d", "iron_block", thickness=2)
    # Center post
    b.micro_post(2, 2, 1, "y", "@wood", thickness=2)

    te = b.tile_entities[(1, 1, 1)]
    assert te.te_id == "savedMultipart"
    assert te.stage == "2a"
    assert te.light == 15  # glowstone corner lights up the cell!
    assert len(te.kind_data["parts"]) == 3
    assert len(te.primitives) == 3

    # Hollow panel should emit 4 frame bars
    hollow_te = b.tile_entities[(2, 1, 1)]
    assert len(hollow_te.primitives) == 4

    with tempfile.TemporaryDirectory() as td:
        bundle = b.export_two_stage(td)
        s1 = read_schematic(bundle["stage1_shell"]["path"])
        s2a = read_schematic(bundle["stage2_detail"]["path"])
        full = read_schematic(bundle["full"]["path"])

        assert len(s1["tile_entities"]) == 0
        assert len(s2a["tile_entities"]) == 3
        assert len(full["tile_entities"]) == 3

        # Verify exact NBT shape byte & material key on savedMultipart
        te_by_pos = {(t["x"], t["y"], t["z"]): t for t in full["tile_entities"]}
        t1 = te_by_pos[(1, 1, 1)]
        assert t1["id"] == "savedMultipart"
        assert len(t1["parts"]) == 3
        p0 = t1["parts"][0]
        assert p0["id"] == "mcr_face"
        assert p0["shape"] == ((1 << 4) | 2)  # thickness=1, North=2
        assert p0["material"] == "etfuturum:deepslate_bricks"

        # Round-trip import via Build.from_schematic
        b2 = Build.from_schematic(bundle["full"]["path"])
        assert (1, 1, 1) in b2.tile_entities
        assert len(b2.tile_entities[(1, 1, 1)].kind_data["parts"]) == 3
        assert len(b2.voxels) == 16  # 4x4 floor


def test_architecturecraft_carpenters_and_stage2b() -> None:
    b = Build("complex_mix")
    b.fill(0, 0, 0, 4, 0, 4, "stone_brick")
    b.arch_shape(1, 1, 0, "arch_d2", "chisel_marble", side=0, turn=1)
    b.arch_shape(2, 1, 0, "pillar", "chisel_marble", side=0, turn=0)
    b.carpenter_slope(3, 1, 0, "wedge_n", "deepslate_bricks", glowstone=True)
    b.enderio_painted(2, 0, 2, "glowstone", "smooth_stone_double_slab")
    b.tile_entity(
        1, 1, 2,
        mc_name="gregtech:gt.blockmachines",
        te_id="BaseMetaTileEntity",
        nbt={"mID": NBTInt(1154), "mFacing": NBTByte(2)},
        preview_like="iron_block",
        label="EBF Controller (mID=1154)",
    )

    lint = b.lint()
    assert lint["stage2a_tile_entities"] == 3
    assert lint["stage2b_tile_entities"] == 2

    # Mirror across X = 2.0 should mirror arch_shape & carpenter_slope
    b.mirror_x(2.0)
    assert (3, 1, 0) in b.tile_entities  # already occupied
    # (1, 1, 2) mirrored to (3, 1, 2)
    assert (3, 1, 2) in b.tile_entities

    # Stage-split BOM
    boms = b.bom_by_stage()
    assert len(boms["stage1"]) >= 1
    assert any("ArchitectureCraft" in x["item"] for x in boms["stage2a"])
    assert any("Carpenter's Slope" in x["item"] for x in boms["stage2a"])
    assert any("EnderIO Painted Glowstone" in x["item"] for x in boms["stage2b"])

    # Schematica-safe export excludes Stage 2B TEs, keeps Stage 1 + Stage 2A
    with tempfile.TemporaryDirectory() as td:
        safe_path = str(Path(td) / "safe.schematic")
        full_path = str(Path(td) / "full.schematic")
        r_safe = b.export_schematic(safe_path, stage="schematica_safe")
        r_full = b.export_schematic(full_path, stage="all")
        assert r_safe["tile_entities"] == 3
        assert r_full["tile_entities"] == 6  # 3 Stage2A + 2 Stage2B + 1 mirrored GT TE

        # Round-trip ArchitectureCraft & Carpenter's
        b_rt = Build.from_schematic(safe_path)
        assert b_rt.tile_entities[(1, 1, 0)].te_id == "gcewing.shape"
        assert b_rt.tile_entities[(3, 1, 0)].te_id == "TileEntityCarpentersBlock"
        assert b_rt.tile_entities[(3, 1, 0)].light == 15


def test_mirror_microblocks() -> None:
    b = Build("mirror_micro")
    b.micro_cover(0, 1, 0, "w", "stone_brick", thickness=1)
    b.micro_strip(0, 1, 0, "nw", "spruce_planks", thickness=1)
    b.mirror_x(1.5)
    mir = b.tile_entities[(3, 1, 0)]
    slots = [(p.part_type, p.slot) for p in mir.kind_data["parts"]]
    assert ("mcr_face", 5) in slots  # West (4) -> East (5)
    assert ("mcr_edge", 2) in slots  # NW (0) -> NE (2)


if __name__ == "__main__":
    test_microblocks_multipart_merge_and_roundtrip()
    test_architecturecraft_carpenters_and_stage2b()
    test_mirror_microblocks()
    print("ALL COMPLEX BLOCK TESTS PASSED!")
