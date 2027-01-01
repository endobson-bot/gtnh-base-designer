#!/usr/bin/env python3
"""End-to-end test suite for GTNH EndlessIDs Anvil reader, exporter, and snapshot script."""

from __future__ import annotations

import gzip
import io
import json
import struct
import subprocess
import sys
import tarfile
import tempfile
import zlib
from pathlib import Path
from typing import Dict, List, Tuple

_HERE = Path(__file__).resolve().parent
_REPO_ROOT = _HERE.parent
sys.path.insert(0, str(_HERE))
sys.path.insert(0, str(_REPO_ROOT / "dsl"))

from anvil_reader import WorldSave  # noqa: E402
from mc_schematic import read_schematic  # noqa: E402


# Minimal NBT writer for building synthetic GTNH level.dat and .mca chunks
class _Writer:
    def __init__(self) -> None:
        self.buf = io.BytesIO()

    def _s(self, s: str) -> None:
        b = s.encode("utf-8")
        self.buf.write(struct.pack(">H", len(b)) + b)

    def _h(self, t: int, name: str) -> None:
        self.buf.write(struct.pack(">B", t))
        self._s(name)

    def byte(self, name: str, v: int) -> None:
        self._h(1, name)
        self.buf.write(struct.pack(">b", v))

    def int_(self, name: str, v: int) -> None:
        self._h(3, name)
        self.buf.write(struct.pack(">i", v))

    def long_(self, name: str, v: int) -> None:
        self._h(4, name)
        self.buf.write(struct.pack(">q", v))

    def string(self, name: str, v: str) -> None:
        self._h(8, name)
        self._s(v)

    def byte_array(self, name: str, b: bytes) -> None:
        self._h(7, name)
        self.buf.write(struct.pack(">i", len(b)) + b)

    def int_array(self, name: str, vals: List[int]) -> None:
        self._h(11, name)
        self.buf.write(struct.pack(f">i{len(vals)}i", len(vals), *vals))

    def begin_compound(self, name: str) -> None:
        self._h(10, name)

    def end_compound(self) -> None:
        self.buf.write(b"\x00")

    def begin_list(self, name: str, elem_type: int, count: int) -> None:
        self._h(9, name)
        self.buf.write(struct.pack(">Bi", elem_type, count))


def _set_nibble(arr: bytearray, idx: int, val: int) -> None:
    if (idx & 1) == 0:
        arr[idx >> 1] = (arr[idx >> 1] & 0xF0) | (val & 0x0F)
    else:
        arr[idx >> 1] = (arr[idx >> 1] & 0x0F) | ((val & 0x0F) << 4)


def _write_synthetic_level_dat(path: Path) -> None:
    w = _Writer()
    w.begin_compound("")
    w.begin_compound("Data")
    w.string("LevelName", "GTNH_Test_Server")
    w.int_("SpawnX", 8)
    w.int_("SpawnY", 65)
    w.int_("SpawnZ", 8)
    w.long_("Time", 123456)
    w.long_("DayTime", 6000)
    w.long_("RandomSeed", 42)
    w.int_("version", 19133)
    w.end_compound()

    fml_entries = [
        ("\x01minecraft:stone", 1),
        ("\x01minecraft:grass", 2),
        ("\x01minecraft:stonebrick", 98),
        ("\x01minecraft:torch", 50),
        ("\x01gregtech:gt.blockmachines", 5123),
        ("\x01chisel:factoryblock", 14520),
        ("\x01appliedenergistics2:tile.BlockController", 70000),
        ("\x02minecraft:iron_ingot", 265),  # item (must be ignored for block map)
    ]
    w.begin_compound("FML")
    w.begin_list("ItemData", 10, len(fml_entries))
    for k, v in fml_entries:
        w.string("K", k)
        w.int_("V", v)
        w.end_compound()
    w.end_compound()

    w.end_compound()
    path.write_bytes(gzip.compress(w.buf.getvalue()))


def _build_chunk_nbt(cx: int, cz: int, blocks: Dict[Tuple[int, int, int], Tuple[int, int]], biome_id: int) -> bytes:
    """Build a synthetic EndlessIDs chunk NBT compound for local coords (lx, y, lz)."""
    # Group blocks by section Y (sy = y >> 4)
    by_sec: Dict[int, Dict[Tuple[int, int, int], Tuple[int, int]]] = {}
    for (lx, y, lz), (bid, meta) in blocks.items():
        by_sec.setdefault(y >> 4, {})[(lx, y & 15, lz)] = (bid, meta)

    w = _Writer()
    w.begin_compound("")
    w.begin_compound("Level")
    w.int_("xPos", cx)
    w.int_("zPos", cz)
    w.long_("InhabitedTime", 144000 if (cx == 0 and cz == 0) else 100)
    w.int_array("HeightMap", [65] * 256)

    # EndlessIDs Biomes16v2 (little-endian 16-bit)
    biomes_bytes = struct.pack("<256H", *([biome_id] * 256))
    w.byte_array("Biomes16v2", biomes_bytes)

    w.begin_list("Sections", 10, len(by_sec))
    for sy, sec_blocks in sorted(by_sec.items()):
        b1 = bytearray(4096)
        b2l = bytearray(2048)
        b2h = bytearray(2048)
        b3 = bytearray(4096)
        m1l = bytearray(2048)
        m1h = bytearray(2048)
        m2 = bytearray(4096)
        bl = bytearray(2048)
        sl = bytearray(2048)

        # Default outdoor sky light = 15 everywhere except inside a dark roofed test spot
        for i in range(4096):
            _set_nibble(sl, i, 15)
            _set_nibble(bl, i, 12)

        for (lx, ly, lz), (bid, meta) in sec_blocks.items():
            idx = (ly << 8) | (lz << 4) | lx
            b1[idx] = bid & 0xFF
            _set_nibble(b2l, idx, (bid >> 8) & 0x0F)
            _set_nibble(b2h, idx, (bid >> 12) & 0x0F)
            b3[idx] = (bid >> 16) & 0xFF
            _set_nibble(m1l, idx, meta & 0x0F)
            _set_nibble(m1h, idx, (meta >> 4) & 0x0F)
            m2[idx] = (meta >> 8) & 0xFF

        # Make air block at (2, 1, 2) in sy=4 dark (bl=2, sl=0) to test dark_interior_walkable_tiles
        if sy == 4 and cx == 0 and cz == 0:
            dark_idx = (1 << 8) | (2 << 4) | 2
            _set_nibble(bl, dark_idx, 2)
            _set_nibble(sl, dark_idx, 0)

        w.byte("Y", sy)
        w.byte_array("Blocks", bytes(b1))
        w.byte_array("Add", bytes(b2l))
        w.byte_array("BlocksB2Hi", bytes(b2h))
        w.byte_array("BlocksB3", bytes(b3))
        w.byte_array("Data", bytes(m1l))
        w.byte_array("Data1High", bytes(m1h))
        w.byte_array("Data2", bytes(m2))
        w.byte_array("BlockLight", bytes(bl))
        w.byte_array("SkyLight", bytes(sl))
        w.end_compound()

    # Add a GregTech TileEntity in chunk (0, 0)
    if cx == 0 and cz == 0:
        w.begin_list("TileEntities", 10, 1)
        w.string("id", "BaseMetaTileEntity")
        w.int_("x", 4)
        w.int_("y", 65)
        w.int_("z", 4)
        w.int_("mID", 1154)
        w.end_compound()
    else:
        w.begin_list("TileEntities", 10, 0)

    w.end_compound()
    w.end_compound()
    return w.buf.getvalue()


def _write_mca_region(path: Path, chunks: Dict[Tuple[int, int], bytes]) -> None:
    locs = bytearray(4096)
    times = bytearray(4096)
    body = bytearray()
    next_sector = 2

    for (lx, lz), raw_nbt in chunks.items():
        compressed = zlib.compress(raw_nbt)
        entry = struct.pack(">IB", len(compressed) + 1, 2) + compressed
        sectors = (len(entry) + 4095) // 4096
        padded = entry + b"\x00" * (sectors * 4096 - len(entry))
        idx = (lx & 31) | ((lz & 31) << 5)
        struct.pack_into(">I", locs, idx * 4, (next_sector << 8) | sectors)
        struct.pack_into(">I", times, idx * 4, 1700000000)
        body.extend(padded)
        next_sector += sectors

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(bytes(locs) + bytes(times) + bytes(body))


def run_tests() -> None:
    with tempfile.TemporaryDirectory(prefix="gtnh_world_sync_test_") as tmp:
        root = Path(tmp)
        world_dir = root / "World"
        world_dir.mkdir()
        _write_synthetic_level_dat(world_dir / "level.dat")

        # Chunk (0, 0) in r.0.0.mca: stone floor at Y=64, EndlessIDs modded machines at Y=65
        c00_blocks: Dict[Tuple[int, int, int], Tuple[int, int]] = {}
        for x in range(8):
            for z in range(8):
                c00_blocks[(x, 64, z)] = (98, 0)  # minecraft:stonebrick
        c00_blocks[(4, 65, 4)] = (5123, 1)  # gregtech:gt.blockmachines (ID > 4095!)
        c00_blocks[(5, 65, 4)] = (14520, 7)  # chisel:factoryblock (ID > 4095!)
        c00_blocks[(6, 65, 4)] = (70000, 300)  # AE2 controller (ID > 65535 + extended meta > 255!)
        c00_blocks[(1, 65, 1)] = (50, 5)  # torch

        _write_mca_region(
            world_dir / "region" / "r.0.0.mca",
            {(0, 0): _build_chunk_nbt(0, 0, c00_blocks, biome_id=312)},
        )

        # Negative chunk (-1, -1) in r.-1.-1.mca (local coords 31, 31)
        cm1_blocks = {(15, 64, 15): (2, 0)}  # world (-1, 64, -1) = minecraft:grass
        _write_mca_region(
            world_dir / "region" / "r.-1.-1.mca",
            {(31, 31): _build_chunk_nbt(-1, -1, cm1_blocks, biome_id=1)},
        )

        # 1. Direct API test
        ws = WorldSave(world_dir)
        assert ws.level_info["level_name"] == "GTNH_Test_Server"
        assert ws.level_info["fml_block_entries"] == 7
        assert ws.resolve_block_name(5123) == "gregtech:gt.blockmachines"
        assert ws.resolve_block_name(14520) == "chisel:factoryblock"
        assert ws.resolve_block_name(70000) == "appliedenergistics2:tile.BlockController"

        reg = ws.extract_region(-1, 64, -1, 7, 68, 7, dim=0, name="test_base")
        assert reg.voxels[(-1, 64, -1)][0] == "minecraft:grass"
        assert reg.voxels[(4, 65, 4)][:2] == ("gregtech:gt.blockmachines", 1)
        assert reg.voxels[(5, 65, 4)][:2] == ("chisel:factoryblock", 7)
        assert reg.voxels[(6, 65, 4)][:2] == ("appliedenergistics2:tile.BlockController", 300)
        assert reg.biomes[(4, 4)] == 312
        assert reg.biomes[(-1, -1)] == 1

        survey = reg.survey_report()
        assert survey["lighting"]["dark_interior_walkable_tiles"] == 1
        assert survey["tile_entities"]["gregtech_mIDs"].get(1154) == 1

        # 2. Schematic export + round-trip verification (EndlessIDs > 4095 remapped cleanly)
        schem_path = root / "out" / "test_base.schematic"
        schem_info = reg.export_schematic(schem_path)
        assert schem_info["unique_block_types"] == 6
        raw_schem = read_schematic(str(schem_path))
        mapping = raw_schem["mapping"]
        assert "gregtech:gt.blockmachines" in mapping
        assert "appliedenergistics2:tile.BlockController" in mapping
        assert all(0 <= bid <= 4095 for bid in mapping.values())

        # 3. CLI inspect + survey + export
        cli = str(_HERE / "world_cli.py")
        ins = json.loads(subprocess.check_output([sys.executable, cli, "inspect", str(world_dir)], text=True))
        assert ins["populated_chunks"] == 2
        assert ins["most_inhabited_chunks"][0]["chunk"] == [0, 0]

        exp_dir = root / "cli_export"
        exp = json.loads(
            subprocess.check_output(
                [
                    sys.executable,
                    cli,
                    "export",
                    str(world_dir),
                    "--box",
                    "-1,64,-1,7,68,7",
                    "--out-dir",
                    str(exp_dir),
                    "--name",
                    "cli_test",
                    "--schematic",
                ],
                text=True,
            )
        )
        assert Path(exp["json"]).exists()
        assert Path(exp["schematic"]["path"]).exists()

        # 4. server_snapshot.sh packaging test
        snap_tar = root / "snap.tar.gz"
        subprocess.run(
            [
                "bash",
                str(_HERE / "server_snapshot.sh"),
                "--world",
                str(world_dir),
                "--center",
                "0,0",
                "--radius",
                "64",
                "--dims",
                "0",
                "--out",
                str(snap_tar),
            ],
            check=True,
        )
        assert snap_tar.exists()
        unpacked = root / "unpacked"
        unpacked.mkdir()
        with tarfile.open(snap_tar, "r:gz") as tf:
            tf.extractall(unpacked, filter="data")
        ws2 = WorldSave(unpacked)
        assert len(ws2.list_chunks(0)) == 2
        assert (unpacked / "snapshot_meta.json").exists()

        # 5. Optional Three.js renderer smoke test (if playwright is available)
        try:
            import playwright  # noqa: F401

            subprocess.run(
                [
                    sys.executable,
                    str(_REPO_ROOT / "renderer" / "render_build.py"),
                    str(exp["json"]),
                    "--out-dir",
                    str(exp_dir / "renders"),
                    "--html",
                    str(exp_dir / "viewer.html"),
                ],
                check=True,
            )
            assert (exp_dir / "renders" / "overview.png").exists()
            assert (exp_dir / "viewer.html").exists()
            print("PASS: All tests including Three.js renderer & HTML viewer passed!")
        except ImportError:
            print("PASS: All world_sync tests passed (playwright not installed, skipped render smoke test).")


if __name__ == "__main__":
    run_tests()
