#!/usr/bin/env python3
"""Unit tests for world_sync/preview_world.py (lossless NBT, EndlessIDs pasting, chunk trimming)."""

from __future__ import annotations

import json
import sys
import tempfile
import zipfile
from pathlib import Path
from typing import Dict, Tuple

_HERE = Path(__file__).resolve().parent
_REPO_ROOT = _HERE.parent
for _p in (_HERE, _REPO_ROOT / "dsl"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from anvil_reader import WorldSave  # noqa: E402
from mc_schematic import (  # noqa: E402
    NBTByte,
    NBTByteArray,
    NBTDouble,
    NBTFloat,
    NBTInt,
    NBTIntArray,
    NBTList,
    NBTLong,
    NBTShort,
    TAG_COMPOUND,
    TAG_END,
    write_schematic,
)
from preview_world import (  # noqa: E402
    PasteSpec,
    build_preview_world,
    main as preview_main,
    parse_typed_nbt,
    serialize_typed_nbt,
)
from test_world_sync import (  # noqa: E402
    _build_chunk_nbt,
    _write_mca_region,
    _write_synthetic_level_dat,
)


def _make_synthetic_backup_zip(tmp: Path) -> Path:
    """Create a synthetic GTNH backup zip with multiple chunks, dims, and aux files."""
    world_dir = tmp / "World"
    (world_dir / "region").mkdir(parents=True)
    (world_dir / "DIM-1" / "region").mkdir(parents=True)
    (world_dir / "data").mkdir(parents=True)
    (world_dir / "AE2").mkdir(parents=True)
    (world_dir / "playerdata").mkdir(parents=True)
    (world_dir / "betterquesting").mkdir(parents=True)

    _write_synthetic_level_dat(world_dir / "level.dat")
    (world_dir / "multipart.dat").write_bytes(b"mp-data")
    (world_dir / "data" / "villages.dat").write_bytes(b"villages")
    (world_dir / "AE2" / "settings.cfg").write_bytes(b"ae2-cfg")
    (world_dir / "playerdata" / "abc.dat").write_bytes(b"should-not-copy")
    (world_dir / "betterquesting" / "QuestDatabase.json").write_text("{}", encoding="utf-8")
    (world_dir / "DIM-1" / "region" / "r.0.0.mca").write_bytes(b"\x00" * 8192)

    # Chunk (0, 0): ground stone at y=63, grass at y=64, GT TileEntity at (4, 65, 4)
    c00: Dict[Tuple[int, int, int], Tuple[int, int]] = {}
    for x in range(16):
        for z in range(16):
            c00[(x, 63, z)] = (1, 0)
            c00[(x, 64, z)] = (2, 0)
    c00[(4, 65, 4)] = (5123, 0)  # gregtech:gt.blockmachines

    # Chunk (1, 0): ground stone at y=63
    c10: Dict[Tuple[int, int, int], Tuple[int, int]] = {(x, 63, z): (1, 0) for x in range(16) for z in range(16)}

    # Distant chunk (20, 20): should be trimmed away!
    c20: Dict[Tuple[int, int, int], Tuple[int, int]] = {(0, 63, 0): (1, 0)}

    _write_mca_region(
        world_dir / "region" / "r.0.0.mca",
        {
            (0, 0): _build_chunk_nbt(0, 0, c00, biome_id=1),
            (1, 0): _build_chunk_nbt(1, 0, c10, biome_id=1),
            (20, 20): _build_chunk_nbt(20, 20, c20, biome_id=1),
        },
    )

    zip_path = tmp / "backup.zip"
    with zipfile.ZipFile(zip_path, "w") as zf:
        for p in sorted(world_dir.rglob("*")):
            if p.is_file():
                zf.write(p, f"World/{p.relative_to(world_dir).as_posix()}")
    return zip_path


def test_typed_nbt_lossless_roundtrip() -> None:
    compound = {
        "b": NBTByte(-5),
        "s": NBTShort(300),
        "i": NBTInt(123456),
        "l": NBTLong(-7997687909508375336),
        "f": NBTFloat(1.5),
        "d": NBTDouble(3.141592653589793),
        "ba": NBTByteArray(b"\x00\x01\xff"),
        "ia": NBTIntArray([10, -20, 30]),
        "str": "hello-gtnh",
        "empty_end_list": NBTList([], TAG_END),
        "nested": NBTList([{"id": "savedMultipart", "shape": NBTByte(19)}], TAG_COMPOUND),
    }
    raw1 = serialize_typed_nbt("Root", compound, gzipped=False)
    name, parsed = parse_typed_nbt(raw1)
    assert name == "Root"
    raw2 = serialize_typed_nbt(name, parsed, gzipped=False)
    assert raw1 == raw2, "Lossless NBT round-trip must be byte-identical"
    assert isinstance(parsed["nested"].items[0]["shape"], NBTByte)
    assert parsed["nested"].items[0]["shape"].value == 19
    assert parsed["empty_end_list"].elem_type == TAG_END


def test_preview_world_trim_and_endlessids_paste() -> None:
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        backup_zip = _make_synthetic_backup_zip(tmp)

        # Build a schematic with:
        # - local ID 1 -> minecraft:stonebrick (world ID 98)
        # - local ID 2 -> chisel:factoryblock (world ID 14520, meta 7)
        # - local ID 3 -> appliedenergistics2:tile.BlockController (world ID 70000, > 65535!)
        # - height = 90 so it extends into brand-new Y sections (up to Y=154)
        # - a Forge Microblocks savedMultipart TileEntity at local (1, 1, 1)
        W, H, L = 4, 90, 4
        size = W * H * L
        bids = [0] * size
        metas = [0] * size

        def set_v(x: int, y: int, z: int, sid: int, meta: int = 0) -> None:
            bids[x + (y * L + z) * W] = sid
            metas[x + (y * L + z) * W] = meta

        set_v(0, 0, 0, 1, 0)  # will overwrite (4, 65, 4) -> removes old GT TE!
        set_v(1, 1, 1, 2, 7)  # chisel:factoryblock meta 7 + savedMultipart TE
        set_v(2, 85, 2, 3, 270)  # > 65535 block ID AND > 255 metadata at world Y = 150!

        schem_path = tmp / "test_build.schematic"
        write_schematic(
            str(schem_path),
            W,
            H,
            L,
            bids,
            metas,
            {
                "minecraft:stonebrick": 1,
                "chisel:factoryblock": 2,
                "appliedenergistics2:tile.BlockController": 3,
            },
            tile_entities=[
                {
                    "id": "savedMultipart",
                    "x": NBTInt(1),
                    "y": NBTInt(1),
                    "z": NBTInt(1),
                    "parts": NBTList(
                        [{"id": "mcr_edge", "shape": NBTByte(19), "material": "minecraft:stonebrick_0"}],
                        TAG_COMPOUND,
                    ),
                }
            ],
        )

        out_zip = tmp / "preview.zip"
        report = build_preview_world(
            backup_zip,
            out_zip,
            world_name="Test_Preview",
            pastes=[PasteSpec(schematic=schem_path, origin=(4, 65, 4), skip_air=True)],
            margin_chunks=1,
            spawn=(4, 70, 0),
        )

        assert out_zip.is_file()
        assert report["kept_chunks"] == 2, f"Expected chunks (0,0) and (1,0) only, got {report}"
        assert report["modified_chunks"] == 1
        assert report["pastes"][0]["placed_blocks"] == 3
        assert report["pastes"][0]["placed_tile_entities"] == 1

        # Extract zip and verify with WorldSave + raw typed NBT
        extract_dir = tmp / "extracted"
        with zipfile.ZipFile(out_zip) as zf:
            names = set(zf.namelist())
            assert "Test_Preview/level.dat" in names
            assert "Test_Preview/multipart.dat" in names
            assert "Test_Preview/data/villages.dat" in names
            assert "Test_Preview/AE2/settings.cfg" in names
            assert not any("DIM-1" in n for n in names)
            assert not any("playerdata" in n for n in names)
            assert not any("betterquesting" in n for n in names)
            zf.extractall(extract_dir)

        world_root = extract_dir / "Test_Preview"
        _, lvl = parse_typed_nbt((world_root / "level.dat").read_bytes())
        assert lvl["Data"]["GameType"].value == 1
        assert lvl["Data"]["allowCommands"].value == 1
        assert lvl["Data"]["RandomSeed"].value == 42
        assert lvl["Data"]["SpawnX"].value == 4
        assert lvl["Data"]["SpawnY"].value == 70
        assert lvl["Data"]["SpawnZ"].value == 0
        assert lvl["Data"]["GameRules"]["doMobSpawning"] == "false"

        ws = WorldSave(world_root)
        chunks = ws.list_chunks(dim=0)
        assert set(chunks) == {(0, 0), (1, 0)}, f"Distant chunk (20,20) must be trimmed: {chunks}"

        ch = ws.read_chunk(0, 0, dim=0)
        assert ch is not None

        # Verify skip_air preserved untouched grass at (5, 64, 5)
        reg = ws.extract_region(4, 64, 4, 8, 152, 8, dim=0)
        v_by_pos = {pos: (vals[0], vals[1]) for pos, vals in reg.voxels.items()}
        assert v_by_pos[(4, 65, 4)] == ("minecraft:stonebrick", 0)
        assert v_by_pos[(5, 66, 5)] == ("chisel:factoryblock", 7)
        assert v_by_pos[(6, 150, 6)] == ("appliedenergistics2:tile.BlockController", 270)
        assert v_by_pos[(5, 64, 5)] == ("minecraft:grass", 0)

        # Verify TileEntities: old GT TE at (4,65,4) removed; savedMultipart translated to (5,66,5)
        te_ids = [(te.get("id"), te.get("x"), te.get("y"), te.get("z")) for te in ch.tile_entities]
        assert ("BaseMetaTileEntity", 4, 65, 4) not in te_ids
        assert ("savedMultipart", 5, 66, 5) in te_ids

        # Verify HeightMap updated for column (6, 6) to 151 (150 + 1)
        assert ch.height_map[(6 << 4) | 6] == 151


def test_manifest_cli() -> None:
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        backup_zip = _make_synthetic_backup_zip(tmp)
        schem_path = tmp / "tiny.schematic"
        write_schematic(str(schem_path), 1, 1, 1, [1], [0], {"minecraft:stone": 1})
        manifest_path = tmp / "manifest.json"
        manifest_path.write_text(
            json.dumps(
                {
                    "world_name": "Manifest_World",
                    "spawn": [10, 70, 10],
                    "keep_boxes": [[0, 0, 31, 15]],
                    "pastes": [{"schematic": str(schem_path), "origin": [16, 65, 0], "label": "tiny"}],
                }
            ),
            encoding="utf-8",
        )
        out_dir = tmp / "out_world"
        rc = preview_main(["--source", str(backup_zip), "--out", str(out_dir), "--manifest", str(manifest_path)])
        assert rc == 0
        assert (out_dir / "level.dat").is_file()
        assert (out_dir / "region" / "r.0.0.mca").is_file()


if __name__ == "__main__":
    test_typed_nbt_lossless_roundtrip()
    print("PASS: test_typed_nbt_lossless_roundtrip")
    test_preview_world_trim_and_endlessids_paste()
    print("PASS: test_preview_world_trim_and_endlessids_paste")
    test_manifest_cli()
    print("PASS: test_manifest_cli")
    print("ALL PREVIEW WORLD TESTS PASSED!")
