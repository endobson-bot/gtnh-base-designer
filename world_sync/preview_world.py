#!/usr/bin/env python3
"""Build a lightweight, trimmed GTNH 2.9.x single-player Creative preview world.

Takes a full GTNH server backup (.zip, .tar.gz, or extracted world directory),
keeps only the Overworld chunks covering the base and pasted designs (so all
other chunks regenerate naturally from the original seed), stamps one or more
GTNH 1.7.10 Schematica (.schematic) builds with full EndlessIDs (24-bit block
IDs, 16-bit metadata) and lossless TileEntity/Forge Microblock NBT support,
configures level.dat for Creative single-player exploration, and writes a
ready-to-unzip saves/ archive.

Example:
  python3 world_sync/preview_world.py \\
    --source /tmp/gtnh_backup.zip \\
    --out /tmp/gtnh_base_preview.zip \\
    --name "GTNH Base Preview" \\
    --paste designs/south_a_thaumcraft_citadel/schematics/south_a_v2_full.schematic@68,55,72 \\
    --margin-chunks 8
"""

from __future__ import annotations

import argparse
import copy
import gzip
import io
import json
import math
import os
import shutil
import struct
import subprocess
import sys
import tarfile
import tempfile
import time
import zipfile
import zlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

_HERE = Path(__file__).resolve().parent
_REPO_ROOT = _HERE.parent
for _p in (_HERE, _REPO_ROOT / "dsl"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from anvil_reader import VANILLA_ID_TO_NAME, decode_section_blocks  # noqa: E402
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
    TAG_BYTE,
    TAG_BYTE_ARRAY,
    TAG_COMPOUND,
    TAG_DOUBLE,
    TAG_END,
    TAG_FLOAT,
    TAG_INT,
    TAG_INT_ARRAY,
    TAG_LIST,
    TAG_LONG,
    TAG_SHORT,
    TAG_STRING,
    _NBTWriter,
)

# ---------------------------------------------------------------------------
# Lossless Typed NBT Reader & Writer (preserves exact 1.7.10 tag types)
# ---------------------------------------------------------------------------


class TypedNBTReader:
    """Lossless binary NBT parser returning mc_schematic typed wrappers."""

    def __init__(self, data: bytes) -> None:
        self.buf = memoryview(data)
        self.pos = 0
        self.length = len(data)

    def _read_bytes(self, n: int) -> bytes:
        end = self.pos + n
        if end > self.length:
            raise EOFError(f"Unexpected EOF in NBT stream at {self.pos} (need {n} bytes)")
        out = self.buf[self.pos : end].tobytes()
        self.pos = end
        return out

    def _read_str(self) -> str:
        (n,) = struct.unpack_from(">H", self.buf, self.pos)
        self.pos += 2
        end = self.pos + n
        if end > self.length:
            raise EOFError("Unexpected EOF reading NBT string")
        s = self.buf[self.pos : end].tobytes().decode("utf-8", errors="replace")
        self.pos = end
        return s

    def read_payload(self, tag_type: int) -> Any:
        if tag_type == TAG_BYTE:
            (v,) = struct.unpack_from(">b", self.buf, self.pos)
            self.pos += 1
            return NBTByte(v)
        if tag_type == TAG_SHORT:
            (v,) = struct.unpack_from(">h", self.buf, self.pos)
            self.pos += 2
            return NBTShort(v)
        if tag_type == TAG_INT:
            (v,) = struct.unpack_from(">i", self.buf, self.pos)
            self.pos += 4
            return NBTInt(v)
        if tag_type == TAG_LONG:
            (v,) = struct.unpack_from(">q", self.buf, self.pos)
            self.pos += 8
            return NBTLong(v)
        if tag_type == TAG_FLOAT:
            (v,) = struct.unpack_from(">f", self.buf, self.pos)
            self.pos += 4
            return NBTFloat(v)
        if tag_type == TAG_DOUBLE:
            (v,) = struct.unpack_from(">d", self.buf, self.pos)
            self.pos += 8
            return NBTDouble(v)
        if tag_type == TAG_BYTE_ARRAY:
            (n,) = struct.unpack_from(">i", self.buf, self.pos)
            self.pos += 4
            return NBTByteArray(self._read_bytes(n))
        if tag_type == TAG_STRING:
            return self._read_str()
        if tag_type == TAG_LIST:
            elem_type, n = struct.unpack_from(">Bi", self.buf, self.pos)
            self.pos += 5
            if n <= 0:
                return NBTList([], elem_type)
            items = [self.read_payload(elem_type) for _ in range(n)]
            return NBTList(items, elem_type)
        if tag_type == TAG_COMPOUND:
            out: Dict[str, Any] = {}
            while True:
                t = self.buf[self.pos]
                self.pos += 1
                if t == TAG_END:
                    break
                name = self._read_str()
                out[name] = self.read_payload(t)
            return out
        if tag_type == TAG_INT_ARRAY:
            (n,) = struct.unpack_from(">i", self.buf, self.pos)
            self.pos += 4
            if n <= 0:
                return NBTIntArray(())
            vals = struct.unpack_from(f">{n}i", self.buf, self.pos)
            self.pos += 4 * n
            return NBTIntArray(vals)
        raise ValueError(f"Unsupported NBT tag type: {tag_type}")

    def read_root(self) -> Tuple[str, Dict[str, Any]]:
        t = self.buf[self.pos]
        self.pos += 1
        if t != TAG_COMPOUND:
            raise ValueError(f"Expected root TAG_COMPOUND (10), got {t}")
        name = self._read_str()
        return name, self.read_payload(TAG_COMPOUND)


def parse_typed_nbt(raw: bytes) -> Tuple[str, Dict[str, Any]]:
    """Parse raw or gzipped NBT bytes into (root_name, typed_compound)."""
    if len(raw) >= 2 and raw[0] == 0x1F and raw[1] == 0x8B:
        raw = gzip.decompress(raw)
    return TypedNBTReader(raw).read_root()


def serialize_typed_nbt(root_name: str, compound: Dict[str, Any], *, gzipped: bool = False) -> bytes:
    """Serialize a typed NBT compound back to raw or gzipped binary NBT."""
    w = _NBTWriter()
    w.begin_compound(root_name)
    for k, v in compound.items():
        w.write_tag(str(k), v)
    w.end_compound()
    raw = w.buf.getvalue()
    return gzip.compress(raw) if gzipped else raw


def _nbt_val(v: Any) -> Any:
    """Unwrap a typed NBT scalar/array/list value to a plain Python value."""
    if isinstance(v, (NBTByte, NBTShort, NBTInt, NBTLong, NBTFloat, NBTDouble, NBTByteArray, NBTIntArray)):
        return v.value
    if isinstance(v, NBTList):
        return list(v.items)
    return v


# ---------------------------------------------------------------------------
# Typed Schematic Reader
# ---------------------------------------------------------------------------


@dataclass
class TypedSchematic:
    path: Path
    width: int
    height: int
    length: int
    block_ids: List[int]
    metadata: List[int]
    mapping: Dict[str, int]  # mc_name -> schematic local id
    id_to_name: Dict[int, str]  # schematic local id -> mc_name
    tile_entities: List[Dict[str, Any]]  # typed NBT compounds (local coords)
    entities: List[Dict[str, Any]]


def read_typed_schematic(path: Path) -> TypedSchematic:
    """Read a GTNH 1.7.10 .schematic preserving exact NBT types on TileEntities."""
    raw = path.read_bytes()
    _, root = parse_typed_nbt(raw)
    width = int(_nbt_val(root["Width"]))
    height = int(_nbt_val(root["Height"]))
    length = int(_nbt_val(root["Length"]))
    size = width * height * length

    blocks_raw: bytes = _nbt_val(root["Blocks"])
    meta_raw: bytes = _nbt_val(root["Data"])
    meta_high_raw: Optional[bytes] = _nbt_val(root["DataHigh"]) if "DataHigh" in root else None
    add_raw: Optional[bytes] = (
        _nbt_val(root["AddBlocks"])
        if "AddBlocks" in root
        else (_nbt_val(root["Add"]) if "Add" in root else None)
    )
    add_high_raw: Optional[bytes] = _nbt_val(root["AddBlocksHigh"]) if "AddBlocksHigh" in root else None

    block_ids = [0] * size
    metadata = [0] * size
    for i in range(size):
        bid = blocks_raw[i] & 0xFF
        if add_raw is not None:
            pair = add_raw[i >> 1]
            high = (pair >> 4) & 0x0F if (i & 1) == 0 else (pair & 0x0F)
            bid |= high << 8
        if add_high_raw is not None:
            bid |= (add_high_raw[i] & 0xFF) << 12
        block_ids[i] = bid

        m = meta_raw[i] & 0xFF
        if meta_high_raw is not None:
            m |= (meta_high_raw[i] & 0xFF) << 8
        metadata[i] = m

    mapping: Dict[str, int] = {}
    id_to_name: Dict[int, str] = {}
    if "SchematicaMapping" in root:
        for k, v in root["SchematicaMapping"].items():
            sid = int(_nbt_val(v))
            mapping[str(k)] = sid
            id_to_name[sid] = str(k)

    tes = list(_nbt_val(root.get("TileEntities", NBTList([], TAG_COMPOUND))))
    ents = list(_nbt_val(root.get("Entities", NBTList([], TAG_COMPOUND))))
    return TypedSchematic(
        path=path,
        width=width,
        height=height,
        length=length,
        block_ids=block_ids,
        metadata=metadata,
        mapping=mapping,
        id_to_name=id_to_name,
        tile_entities=tes,
        entities=ents,
    )


# ---------------------------------------------------------------------------
# EndlessIDs Section Encoding & Chunk Patching
# ---------------------------------------------------------------------------


def _set_nibble(arr: bytearray, idx: int, val: int) -> None:
    if (idx & 1) == 0:
        arr[idx >> 1] = (arr[idx >> 1] & 0xF0) | (val & 0x0F)
    else:
        arr[idx >> 1] = (arr[idx >> 1] & 0x0F) | ((val & 0x0F) << 4)


def _decode_typed_section(sec: Dict[str, Any]) -> Tuple[List[int], List[int], bytes, bytes]:
    """Unwrap a typed NBT section compound and decode via anvil_reader.decode_section_blocks."""
    plain = {k: _nbt_val(v) for k, v in sec.items()}
    return decode_section_blocks(plain)


def _encode_typed_section(
    sy: int,
    block_ids: Sequence[int],
    metas: Sequence[int],
    block_light: bytes,
    sky_light: bytes,
) -> Dict[str, Any]:
    """Encode a 16x16x16 section into compact FalsePattern/EndlessIDs typed NBT."""
    max_bid = max(block_ids) if block_ids else 0
    max_meta = max(metas) if metas else 0

    b1 = bytearray(4096)
    b2l = bytearray(2048) if max_bid > 255 else None
    b2h = bytearray(2048) if max_bid > 4095 else None
    b3 = bytearray(4096) if max_bid > 65535 else None

    m1l = bytearray(2048)
    m1h = bytearray(2048) if max_meta > 15 else None
    m2 = bytearray(4096) if max_meta > 255 else None

    for i in range(4096):
        bid = block_ids[i]
        b1[i] = bid & 0xFF
        if b2l is not None and bid > 255:
            _set_nibble(b2l, i, (bid >> 8) & 0x0F)
        if b2h is not None and bid > 4095:
            _set_nibble(b2h, i, (bid >> 12) & 0x0F)
        if b3 is not None and bid > 65535:
            b3[i] = (bid >> 16) & 0xFF

        m = metas[i]
        if m:
            _set_nibble(m1l, i, m & 0x0F)
            if m1h is not None and m > 15:
                _set_nibble(m1h, i, (m >> 4) & 0x0F)
            if m2 is not None and m > 255:
                m2[i] = (m >> 8) & 0xFF

    sec: Dict[str, Any] = {
        "Y": NBTByte(sy),
        "Blocks": NBTByteArray(bytes(b1)),
        "Data": NBTByteArray(bytes(m1l)),
        "BlockLight": NBTByteArray(block_light if len(block_light) == 2048 else b"\x00" * 2048),
        "SkyLight": NBTByteArray(sky_light if len(sky_light) == 2048 else b"\xff" * 2048),
    }
    if b2l is not None:
        sec["Add"] = NBTByteArray(bytes(b2l))
    if b2h is not None:
        sec["BlocksB2Hi"] = NBTByteArray(bytes(b2h))
    if b3 is not None:
        sec["BlocksB3"] = NBTByteArray(bytes(b3))
    if m1h is not None:
        sec["Data1High"] = NBTByteArray(bytes(m1h))
    if m2 is not None:
        sec["Data2"] = NBTByteArray(bytes(m2))
    return sec


def _build_empty_chunk_nbt(cx: int, cz: int) -> Tuple[str, Dict[str, Any]]:
    """Create a minimal valid 1.7.10/EndlessIDs chunk NBT if pasting into an ungenerated chunk."""
    level: Dict[str, Any] = {
        "xPos": NBTInt(cx),
        "zPos": NBTInt(cz),
        "LastUpdate": NBTLong(0),
        "LightPopulated": NBTByte(0),
        "TerrainPopulated": NBTByte(1),
        "V": NBTByte(1),
        "InhabitedTime": NBTLong(0),
        "Biomes": NBTByteArray(bytes([1] * 256)),  # Plains fallback
        "HeightMap": NBTIntArray([0] * 256),
        "Sections": NBTList([], TAG_COMPOUND),
        "Entities": NBTList([], TAG_COMPOUND),
        "TileEntities": NBTList([], TAG_COMPOUND),
    }
    return "", {"Level": level}


def patch_chunk_nbt(
    raw_chunk_nbt: Optional[bytes],
    cx: int,
    cz: int,
    block_edits: Dict[Tuple[int, int, int], Tuple[int, int]],
    te_edits: Dict[Tuple[int, int, int], Optional[Dict[str, Any]]],
) -> bytes:
    """Apply block and TileEntity edits to a chunk NBT and return raw uncompressed NBT bytes.

    block_edits: {(lx, y, lz): (world_block_id, meta)} where 0 <= lx, lz < 16, 0 <= y < 256.
    te_edits:    {(wx, wy, wz): typed_te_compound_or_None}. None removes an existing TE at (wx, wy, wz).
    """
    if raw_chunk_nbt is None:
        root_name, root = _build_empty_chunk_nbt(cx, cz)
    else:
        root_name, root = parse_typed_nbt(raw_chunk_nbt)

    level = root["Level"]
    existing_secs_list: List[Dict[str, Any]] = list(_nbt_val(level.get("Sections", NBTList([], TAG_COMPOUND))))
    secs_by_y: Dict[int, Dict[str, Any]] = {int(_nbt_val(s["Y"])): s for s in existing_secs_list}

    # Group block edits by section Y
    edits_by_sy: Dict[int, List[Tuple[int, int, int, int, int]]] = {}
    for (lx, y, lz), (bid, meta) in block_edits.items():
        if not (0 <= y < 256):
            continue
        sy = y >> 4
        edits_by_sy.setdefault(sy, []).append((lx, y & 15, lz, bid, meta))

    # Decode only modified sections, apply edits, re-encode
    decoded_cache: Dict[int, Tuple[List[int], List[int], bytes, bytes]] = {}
    for sy, sec_edits in edits_by_sy.items():
        if sy in secs_by_y:
            bids, metas, bl, sl = _decode_typed_section(secs_by_y[sy])
        else:
            bids = [0] * 4096
            metas = [0] * 4096
            bl = b"\x00" * 2048
            sl = b"\xff" * 2048
        for lx, ly, lz, bid, meta in sec_edits:
            idx = (ly << 8) | (lz << 4) | lx
            bids[idx] = bid
            metas[idx] = meta
        decoded_cache[sy] = (bids, metas, bl, sl)
        secs_by_y[sy] = _encode_typed_section(sy, bids, metas, bl, sl)

    sorted_secs = [secs_by_y[sy] for sy in sorted(secs_by_y.keys())]
    level["Sections"] = NBTList(sorted_secs, TAG_COMPOUND)

    # Update HeightMap for touched columns so skylight relighting starts at the true roof
    hmap = list(_nbt_val(level.get("HeightMap", NBTIntArray([0] * 256))))
    if len(hmap) != 256:
        hmap = [0] * 256
    touched_cols = {(lx, lz) for (lx, _y, lz) in block_edits.keys()}
    if touched_cols:
        # Lazily decode any remaining sections needed to recompute touched columns
        all_sys = sorted(secs_by_y.keys(), reverse=True)
        for lx, lz in touched_cols:
            top_y = 0
            for sy in all_sys:
                if sy not in decoded_cache:
                    decoded_cache[sy] = _decode_typed_section(secs_by_y[sy])
                bids = decoded_cache[sy][0]
                for ly in range(15, -1, -1):
                    if bids[(ly << 8) | (lz << 4) | lx] != 0:
                        top_y = (sy << 4) + ly + 1
                        break
                if top_y > 0:
                    break
            hmap[(lz << 4) | lx] = top_y
        level["HeightMap"] = NBTIntArray(hmap)

    # Mark chunk for relighting by Minecraft on load
    level["LightPopulated"] = NBTByte(0)

    # Update TileEntities: drop any TE at overwritten block coords, then add pasted TEs
    overwritten_world_coords: Set[Tuple[int, int, int]] = {
        (cx * 16 + lx, y, cz * 16 + lz) for (lx, y, lz) in block_edits.keys()
    }
    overwritten_world_coords.update(te_edits.keys())

    old_tes = list(_nbt_val(level.get("TileEntities", NBTList([], TAG_COMPOUND))))
    new_tes: List[Dict[str, Any]] = []
    for te in old_tes:
        if "x" in te and "y" in te and "z" in te:
            pos = (int(_nbt_val(te["x"])), int(_nbt_val(te["y"])), int(_nbt_val(te["z"])))
            if pos in overwritten_world_coords:
                continue
        new_tes.append(te)

    for _pos, te in sorted(te_edits.items()):
        if te is not None:
            new_tes.append(te)

    level["TileEntities"] = NBTList(new_tes, TAG_COMPOUND)
    return serialize_typed_nbt(root_name, root, gzipped=False)


# ---------------------------------------------------------------------------
# Anvil .mca Region Reader / Writer (chunk-level trimming & repacking)
# ---------------------------------------------------------------------------


def read_mca_chunks(mca_bytes: bytes, keep_chunks: Optional[Set[Tuple[int, int]]] = None, rx: int = 0, rz: int = 0) -> Dict[Tuple[int, int], Tuple[bytes, int]]:
    """Extract chunks from an .mca region buffer.

    Returns {(lx_chunk, lz_chunk): (raw_uncompressed_nbt_bytes, timestamp)}.
    If keep_chunks is provided, only chunks whose global (rx*32 + lcx, rz*32 + lcz)
    are in keep_chunks are decompressed and returned.
    """
    if len(mca_bytes) < 8192:
        return {}
    out: Dict[Tuple[int, int], Tuple[bytes, int]] = {}
    for idx in range(1024):
        lcx = idx & 31
        lcz = idx >> 5
        if keep_chunks is not None and (rx * 32 + lcx, rz * 32 + lcz) not in keep_chunks:
            continue
        loc = struct.unpack_from(">I", mca_bytes, idx * 4)[0]
        if loc == 0:
            continue
        offset = (loc >> 8) * 4096
        if offset < 8192 or offset + 5 > len(mca_bytes):
            continue
        length, comp_type = struct.unpack_from(">IB", mca_bytes, offset)
        if length <= 1 or offset + 4 + length > len(mca_bytes):
            continue
        payload = mca_bytes[offset + 5 : offset + 4 + length]
        if comp_type == 1:
            raw = gzip.decompress(payload)
        elif comp_type == 2:
            raw = zlib.decompress(payload)
        elif comp_type == 3:
            raw = payload
        else:
            continue
        ts = struct.unpack_from(">I", mca_bytes, 4096 + idx * 4)[0]
        out[(lcx, lcz)] = (raw, ts)
    return out


def write_mca_chunks(chunks: Dict[Tuple[int, int], Tuple[bytes, int]]) -> bytes:
    """Pack {(lcx, lcz): (raw_uncompressed_nbt_bytes, timestamp)} into a compact .mca region."""
    locs = bytearray(4096)
    timestamps = bytearray(4096)
    body = bytearray()
    sector = 2
    for (lcx, lcz), (raw_nbt, ts) in sorted(chunks.items()):
        comp = zlib.compress(raw_nbt, level=6)
        entry = struct.pack(">IB", len(comp) + 1, 2) + comp
        sectors = (len(entry) + 4095) // 4096
        if sectors > 255:
            raise ValueError(f"Chunk ({lcx}, {lcz}) exceeds 255-sector Anvil limit ({sectors} sectors)")
        padded = entry + b"\x00" * (sectors * 4096 - len(entry))
        idx = (lcx & 31) | ((lcz & 31) << 5)
        struct.pack_into(">I", locs, idx * 4, (sector << 8) | sectors)
        struct.pack_into(">I", timestamps, idx * 4, ts & 0xFFFFFFFF)
        body.extend(padded)
        sector += sectors
    return bytes(locs) + bytes(timestamps) + bytes(body)


# ---------------------------------------------------------------------------
# Paste Specification & World Source Abstraction
# ---------------------------------------------------------------------------


@dataclass
class PasteSpec:
    schematic: Path
    origin: Tuple[int, int, int]
    skip_air: bool = True
    clear_box: Optional[Tuple[int, int, int, int, int, int]] = None  # world coords x1,y1,z1,x2,y2,z2
    clear_boxes: List[Tuple[int, int, int, int, int, int]] = field(default_factory=list)
    label: str = ""


class _WorldSource:
    """Unified read-only view over a GTNH backup .zip, .tar.gz, or extracted directory."""

    def __init__(self, source: Path) -> None:
        self.source = source
        self.kind: str = ""
        self.prefix: str = ""
        self._zf: Optional[zipfile.ZipFile] = None
        self._tf: Optional[tarfile.TarFile] = None
        self._tar_members: Dict[str, tarfile.TarInfo] = {}
        self._files: Set[str] = set()

        if source.is_dir():
            self.kind = "dir"
            root = self._find_world_dir(source)
            self.prefix = str(root)
            for p in root.rglob("*"):
                if p.is_file():
                    self._files.add(p.relative_to(root).as_posix())
        elif zipfile.is_zipfile(source):
            self.kind = "zip"
            self._zf = zipfile.ZipFile(source, "r")
            names = [i.filename for i in self._zf.infolist() if not i.is_dir()]
            self.prefix = self._find_level_prefix(names)
            plen = len(self.prefix)
            for n in names:
                if n.startswith(self.prefix):
                    self._files.add(n[plen:])
        elif tarfile.is_tarfile(source):
            self.kind = "tar"
            self._tf = tarfile.open(source, "r:*")
            members = [m for m in self._tf.getmembers() if m.isfile()]
            names = [m.name.lstrip("./") for m in members]
            self.prefix = self._find_level_prefix(names)
            plen = len(self.prefix)
            for m, norm in zip(members, names):
                if norm.startswith(self.prefix):
                    rel = norm[plen:]
                    self._files.add(rel)
                    self._tar_members[rel] = m
        else:
            raise ValueError(f"Unsupported world source: {source}")

    @staticmethod
    def _find_world_dir(root: Path) -> Path:
        if (root / "level.dat").is_file():
            return root
        for p in root.rglob("level.dat"):
            return p.parent
        raise FileNotFoundError(f"No level.dat found under {root}")

    @staticmethod
    def _find_level_prefix(names: Sequence[str]) -> str:
        candidates = [n for n in names if n == "level.dat" or n.endswith("/level.dat")]
        if not candidates:
            raise FileNotFoundError("No level.dat found in archive")
        best = min(candidates, key=len)
        return best[: -len("level.dat")]

    def has(self, rel: str) -> bool:
        return rel in self._files

    def list_files(self) -> Set[str]:
        return set(self._files)

    def read(self, rel: str) -> bytes:
        if self.kind == "dir":
            return (Path(self.prefix) / rel).read_bytes()
        if self.kind == "zip":
            assert self._zf is not None
            return self._zf.read(self.prefix + rel)
        if self.kind == "tar":
            assert self._tf is not None
            f = self._tf.extractfile(self._tar_members[rel])
            assert f is not None
            return f.read()
        raise RuntimeError("Closed or uninitialized _WorldSource")

    def close(self) -> None:
        if self._zf is not None:
            self._zf.close()
        if self._tf is not None:
            self._tf.close()

    def __enter__(self) -> "_WorldSource":
        return self

    def __exit__(self, *exc: Any) -> None:
        self.close()


# ---------------------------------------------------------------------------
# Core Preview World Builder
# ---------------------------------------------------------------------------


def _extract_fml_name_to_id(level_root: Dict[str, Any]) -> Dict[str, int]:
    """Build {mc_name: world_block_id} from level.dat's FML.ItemData + vanilla defaults."""
    name_to_id: Dict[str, int] = {name: bid for bid, name in VANILLA_ID_TO_NAME.items()}
    name_to_id["minecraft:air"] = 0
    fml = level_root.get("FML")
    if isinstance(fml, dict) and "ItemData" in fml:
        for entry in _nbt_val(fml["ItemData"]):
            k = entry.get("K")
            v = entry.get("V")
            if isinstance(k, str) and k.startswith("\x01") and v is not None:
                name_to_id[k[1:]] = int(_nbt_val(v))
    return name_to_id


def _patch_level_dat(
    raw_level_dat: bytes,
    *,
    world_name: str,
    spawn: Tuple[int, int, int],
    day_time: int = 6000,
    no_mobs: bool = True,
) -> bytes:
    """Patch level.dat for Creative single-player exploration while keeping seed & FML intact."""
    root_name, root = parse_typed_nbt(raw_level_dat)
    data = root["Data"]

    data["LevelName"] = world_name
    data["GameType"] = NBTInt(1)  # Creative
    data["allowCommands"] = NBTByte(1)  # Cheats ON
    data["hardcore"] = NBTByte(0)
    data["SpawnX"] = NBTInt(spawn[0])
    data["SpawnY"] = NBTInt(spawn[1])
    data["SpawnZ"] = NBTInt(spawn[2])
    data["DayTime"] = NBTLong(day_time)
    data["raining"] = NBTByte(0)
    data["thundering"] = NBTByte(0)
    data["rainTime"] = NBTInt(100000)
    data["thunderTime"] = NBTInt(100000)
    data["LastPlayed"] = NBTLong(int(time.time() * 1000))

    # Remove multiplayer/stale Player compound so SP spawns cleanly at SpawnX/Y/Z in Creative
    data.pop("Player", None)

    if no_mobs:
        rules = data.get("GameRules")
        if not isinstance(rules, dict):
            rules = {}
            data["GameRules"] = rules
        rules["doMobSpawning"] = "false"

    return serialize_typed_nbt(root_name, root, gzipped=True)


def _should_copy_aux_file(rel: str) -> bool:
    """Select small essential metadata files to preserve alongside Overworld region/."""
    if rel in ("multipart.dat", "forcedchunks.dat"):
        return True
    if rel.startswith("data/") and not rel.endswith(".bak"):
        return True
    if rel.startswith("AE2/"):
        return True
    return False


def build_preview_world(
    source: Path,
    out_path: Path,
    *,
    world_name: str = "GTNH_Base_Preview",
    pastes: Sequence[PasteSpec] = (),
    keep_boxes: Sequence[Tuple[int, int, int, int]] = (),  # (x1, z1, x2, z2) block coords
    keep_center: Optional[Tuple[int, int]] = None,
    radius_chunks: int = 10,
    margin_chunks: int = 8,
    spawn: Optional[Tuple[int, int, int]] = None,
    day_time: int = 6000,
    no_mobs: bool = True,
    strict_mapping: bool = True,
) -> Dict[str, Any]:
    """Trim a GTNH world, paste schematics with EndlessIDs/TileEntities, and write zip or dir.

    If out_path ends with '.zip', writes a zip archive with `<world_name>/level.dat` at root.
    Otherwise writes the extracted world directory directly at out_path.
    """
    t0 = time.time()
    report: Dict[str, Any] = {
        "source": str(source),
        "output": str(out_path),
        "world_name": world_name,
        "pastes": [],
        "warnings": [],
    }

    with _WorldSource(source) as ws:
        raw_level_dat = ws.read("level.dat")
        _, level_root = parse_typed_nbt(raw_level_dat)
        name_to_id = _extract_fml_name_to_id(level_root)

        # 1. Load schematics and build per-chunk edit maps
        chunk_block_edits: Dict[Tuple[int, int], Dict[Tuple[int, int, int], Tuple[int, int]]] = {}
        chunk_te_edits: Dict[Tuple[int, int], Dict[Tuple[int, int, int], Optional[Dict[str, Any]]]] = {}
        keep_chunks: Set[Tuple[int, int]] = set()
        paste_centers: List[Tuple[int, int, int]] = []

        for spec in pastes:
            schem = read_typed_schematic(spec.schematic)
            ox, oy, oz = spec.origin

            # Resolve schematic local IDs -> world FML IDs
            sid_to_wid: Dict[int, int] = {0: 0}
            missing_blocks: List[str] = []
            for sid, mc_name in schem.id_to_name.items():
                wid = name_to_id.get(mc_name)
                if wid is None:
                    missing_blocks.append(mc_name)
                else:
                    sid_to_wid[sid] = wid

            if missing_blocks:
                msg = f"Schematic {spec.schematic.name} has {len(missing_blocks)} blocks not in level.dat FML registry: {missing_blocks}"
                if strict_mapping:
                    raise KeyError(msg)
                report["warnings"].append(msg)

            # Optional clear_box / clear_boxes before pasting
            cleared = 0
            boxes_to_clear: List[Tuple[int, int, int, int, int, int]] = []
            if spec.clear_box is not None:
                boxes_to_clear.append(spec.clear_box)
            boxes_to_clear.extend(spec.clear_boxes)
            for x1, y1, z1, x2, y2, z2 in boxes_to_clear:
                for wy in range(max(0, y1), min(255, y2) + 1):
                    for wz in range(z1, z2 + 1):
                        cz = wz >> 4
                        lz = wz & 15
                        for wx in range(x1, x2 + 1):
                            cx = wx >> 4
                            lx = wx & 15
                            chunk_block_edits.setdefault((cx, cz), {})[(lx, wy, lz)] = (0, 0)
                            cleared += 1

            # Stamp blocks
            W, H, L = schem.width, schem.height, schem.length
            placed_blocks = 0
            for y in range(H):
                wy = oy + y
                if not (0 <= wy < 256):
                    continue
                y_off = y * L
                for z in range(L):
                    wz = oz + z
                    cz = wz >> 4
                    lz = wz & 15
                    yz_off = (y_off + z) * W
                    for x in range(W):
                        idx = yz_off + x
                        sid = schem.block_ids[idx]
                        if sid == 0 and spec.skip_air:
                            continue
                        wid = sid_to_wid.get(sid)
                        if wid is None:
                            # Fallback to vanilla ID if unmapped in non-strict mode
                            wid = sid if sid in VANILLA_ID_TO_NAME else 0
                        meta = schem.metadata[idx]
                        wx = ox + x
                        cx = wx >> 4
                        lx = wx & 15
                        chunk_block_edits.setdefault((cx, cz), {})[(lx, wy, lz)] = (wid, meta)
                        placed_blocks += 1

            # Stamp TileEntities with translated world coordinates
            placed_tes = 0
            for te in schem.tile_entities:
                te_copy = copy.deepcopy(te)
                tx = ox + int(_nbt_val(te_copy["x"]))
                ty = oy + int(_nbt_val(te_copy["y"]))
                tz = oz + int(_nbt_val(te_copy["z"]))
                if not (0 <= ty < 256):
                    continue
                te_copy["x"] = NBTInt(tx)
                te_copy["y"] = NBTInt(ty)
                te_copy["z"] = NBTInt(tz)
                cx, cz = tx >> 4, tz >> 4
                chunk_te_edits.setdefault((cx, cz), {})[(tx, ty, tz)] = te_copy
                placed_tes += 1

            # Add chunks covering this schematic + margin
            min_cx = (ox >> 4) - margin_chunks
            max_cx = ((ox + W - 1) >> 4) + margin_chunks
            min_cz = (oz >> 4) - margin_chunks
            max_cz = ((oz + L - 1) >> 4) + margin_chunks
            for cx in range(min_cx, max_cx + 1):
                for cz in range(min_cz, max_cz + 1):
                    keep_chunks.add((cx, cz))

            paste_centers.append((ox + W // 2, oy + min(H // 2, 16), oz + L // 2))
            report["pastes"].append(
                {
                    "label": spec.label or spec.schematic.name,
                    "schematic": str(spec.schematic),
                    "origin": list(spec.origin),
                    "dimensions": [W, H, L],
                    "skip_air": spec.skip_air,
                    "cleared_blocks": cleared,
                    "placed_blocks": placed_blocks,
                    "placed_tile_entities": placed_tes,
                    "unique_blocks": len(schem.mapping),
                }
            )

        # 2. Add explicit keep_boxes and keep_center chunks
        for x1, z1, x2, z2 in keep_boxes:
            lo_x, hi_x = min(x1, x2), max(x1, x2)
            lo_z, hi_z = min(z1, z2), max(z1, z2)
            for cx in range(lo_x >> 4, (hi_x >> 4) + 1):
                for cz in range(lo_z >> 4, (hi_z >> 4) + 1):
                    keep_chunks.add((cx, cz))

        if keep_center is not None:
            ccx, ccz = keep_center[0] >> 4, keep_center[1] >> 4
            for cx in range(ccx - radius_chunks, ccx + radius_chunks + 1):
                for cz in range(ccz - radius_chunks, ccz + radius_chunks + 1):
                    keep_chunks.add((cx, cz))

        # Fallback if neither pastes nor keep_* specified: keep around level.dat spawn
        if not keep_chunks:
            sx = int(_nbt_val(level_root["Data"].get("SpawnX", NBTInt(0))))
            sz = int(_nbt_val(level_root["Data"].get("SpawnZ", NBTInt(0))))
            ccx, ccz = sx >> 4, sz >> 4
            for cx in range(ccx - radius_chunks, ccx + radius_chunks + 1):
                for cz in range(ccz - radius_chunks, ccz + radius_chunks + 1):
                    keep_chunks.add((cx, cz))

        # Ensure every edited chunk is definitely in keep_chunks
        keep_chunks.update(chunk_block_edits.keys())
        keep_chunks.update(chunk_te_edits.keys())

        # Determine spawn point
        if spawn is None:
            if paste_centers:
                spawn = paste_centers[0]
            elif keep_center is not None:
                spawn = (keep_center[0], 80, keep_center[1])
            else:
                d = level_root["Data"]
                spawn = (
                    int(_nbt_val(d.get("SpawnX", NBTInt(0)))),
                    int(_nbt_val(d.get("SpawnY", NBTInt(70)))),
                    int(_nbt_val(d.get("SpawnZ", NBTInt(0)))),
                )

        # 3. Group kept chunks by region (rx, rz) and process each needed .mca
        regions_to_chunks: Dict[Tuple[int, int], Set[Tuple[int, int]]] = {}
        for cx, cz in keep_chunks:
            regions_to_chunks.setdefault((cx >> 5, cz >> 5), set()).add((cx, cz))

        patched_regions: Dict[str, bytes] = {}
        total_kept_chunks = 0
        total_modified_chunks = 0
        for (rx, rz), reg_keep in sorted(regions_to_chunks.items()):
            rel_mca = f"region/r.{rx}.{rz}.mca"
            existing_chunks: Dict[Tuple[int, int], Tuple[bytes, int]] = {}
            if ws.has(rel_mca):
                existing_chunks = read_mca_chunks(ws.read(rel_mca), keep_chunks=reg_keep, rx=rx, rz=rz)

            # Patch any modified chunks in this region
            now_ts = int(time.time())
            for cx, cz in sorted(reg_keep):
                b_edits = chunk_block_edits.get((cx, cz))
                t_edits = chunk_te_edits.get((cx, cz))
                if not b_edits and not t_edits:
                    continue
                lcx, lcz = cx & 31, cz & 31
                prev_raw, prev_ts = existing_chunks.get((lcx, lcz), (None, now_ts))
                new_raw = patch_chunk_nbt(prev_raw, cx, cz, b_edits or {}, t_edits or {})
                existing_chunks[(lcx, lcz)] = (new_raw, now_ts if prev_ts == 0 else prev_ts)
                total_modified_chunks += 1

            if existing_chunks:
                patched_regions[rel_mca] = write_mca_chunks(existing_chunks)
                total_kept_chunks += len(existing_chunks)

        # 4. Patch level.dat
        patched_level_dat = _patch_level_dat(
            raw_level_dat,
            world_name=world_name,
            spawn=spawn,
            day_time=day_time,
            no_mobs=no_mobs,
        )

        # 5. Collect auxiliary files
        aux_files = sorted(rel for rel in ws.list_files() if _should_copy_aux_file(rel))

        # 6. Write output (zip or directory)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        if out_path.suffix.lower() == ".zip":
            safe_root = world_name.replace("/", "_").strip() or "GTNH_Base_Preview"
            with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zout:
                zout.writestr(f"{safe_root}/level.dat", patched_level_dat)
                for rel_mca, mca_bytes in sorted(patched_regions.items()):
                    zout.writestr(f"{safe_root}/{rel_mca}", mca_bytes)
                for rel in aux_files:
                    zout.writestr(f"{safe_root}/{rel}", ws.read(rel))
            out_bytes = out_path.stat().st_size
        else:
            if out_path.exists():
                shutil.rmtree(out_path)
            out_path.mkdir(parents=True, exist_ok=True)
            (out_path / "level.dat").write_bytes(patched_level_dat)
            for rel_mca, mca_bytes in sorted(patched_regions.items()):
                dest = out_path / rel_mca
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(mca_bytes)
            for rel in aux_files:
                dest = out_path / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(ws.read(rel))
            out_bytes = sum(p.stat().st_size for p in out_path.rglob("*") if p.is_file())

    report.update(
        {
            "spawn": list(spawn),
            "regions_written": sorted(patched_regions.keys()),
            "kept_chunks": total_kept_chunks,
            "modified_chunks": total_modified_chunks,
            "aux_files_copied": len(aux_files),
            "output_size_bytes": out_bytes,
            "output_size_mb": round(out_bytes / (1024 * 1024), 2),
            "elapsed_seconds": round(time.time() - t0, 2),
        }
    )
    return report


# ---------------------------------------------------------------------------
# CLI Parsing Helpers
# ---------------------------------------------------------------------------


def _parse_paste_arg(spec: str) -> PasteSpec:
    """Parse '<schematic_path>@X,Y,Z[:replace-air]'."""
    if "@" not in spec:
        raise argparse.ArgumentTypeError(f"Expected '<path>@X,Y,Z', got: {spec}")
    path_str, rest = spec.rsplit("@", 1)
    skip_air = True
    if ":" in rest:
        coords_str, flag = rest.split(":", 1)
        if flag == "replace-air":
            skip_air = False
        elif flag != "skip-air":
            raise argparse.ArgumentTypeError(f"Unknown paste flag '{flag}' (expected skip-air or replace-air)")
    else:
        coords_str = rest
    parts = [int(p.strip()) for p in coords_str.split(",")]
    if len(parts) != 3:
        raise argparse.ArgumentTypeError(f"Expected 3 coordinates X,Y,Z, got: {coords_str}")
    return PasteSpec(schematic=Path(path_str), origin=(parts[0], parts[1], parts[2]), skip_air=skip_air)


def _parse_paste_meta(meta_path: Path) -> PasteSpec:
    """Load a design's paste_meta.json and resolve its full schematic & origin."""
    data = json.loads(meta_path.read_text(encoding="utf-8"))
    ox, oy, oz = [int(v) for v in data["origin"]]
    # Prefer local designs/.../schematics/*_full.schematic if bundle path doesn't exist
    schem_path: Optional[Path] = None
    bundle_full = data.get("bundle", {}).get("full", {}).get("path")
    if bundle_full and Path(bundle_full).is_file():
        schem_path = Path(bundle_full)
    else:
        schem_dir = meta_path.parent / "schematics"
        if schem_dir.is_dir():
            full_matches = sorted(schem_dir.glob("*_full.schematic"))
            if full_matches:
                schem_path = full_matches[0]
    if schem_path is None:
        raise FileNotFoundError(f"Could not locate full .schematic for {meta_path}")
    return PasteSpec(schematic=schem_path, origin=(ox, oy, oz), skip_air=True, label=meta_path.parent.name)


def _load_manifest(manifest_path: Path) -> Tuple[List[PasteSpec], Dict[str, Any]]:
    """Load a JSON preview manifest containing pastes and optional keep/spawn settings."""
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    base_dir = manifest_path.parent
    pastes: List[PasteSpec] = []
    for item in data.get("pastes", []):
        if "paste_meta" in item:
            p = Path(item["paste_meta"])
            if not p.is_absolute():
                p = (base_dir / p).resolve()
            spec = _parse_paste_meta(p)
            if "skip_air" in item:
                spec.skip_air = bool(item["skip_air"])
            if "origin" in item:
                spec.origin = tuple(int(v) for v in item["origin"])  # type: ignore[assignment]
            if "clear_box" in item and item["clear_box"] is not None:
                spec.clear_box = tuple(int(v) for v in item["clear_box"])  # type: ignore[assignment]
            if "clear_boxes" in item and item["clear_boxes"]:
                spec.clear_boxes = [tuple(int(v) for v in b) for b in item["clear_boxes"]]  # type: ignore[misc]
            pastes.append(spec)
        else:
            p = Path(item["schematic"])
            if not p.is_absolute():
                p = (base_dir / p).resolve()
            ox, oy, oz = [int(v) for v in item["origin"]]
            cb = tuple(int(v) for v in item["clear_box"]) if item.get("clear_box") else None
            cbs = [tuple(int(v) for v in b) for b in item.get("clear_boxes", [])]
            pastes.append(
                PasteSpec(
                    schematic=p,
                    origin=(ox, oy, oz),
                    skip_air=bool(item.get("skip_air", True)),
                    clear_box=cb,  # type: ignore[arg-type]
                    clear_boxes=cbs,  # type: ignore[arg-type]
                    label=str(item.get("label", p.name)),
                )
            )
    return pastes, data


def _parse_int_tuple(spec: str, expected_len: int) -> Tuple[int, ...]:
    parts = [int(p.strip()) for p in spec.split(",")]
    if len(parts) != expected_len:
        raise argparse.ArgumentTypeError(f"Expected {expected_len} comma-separated integers, got: {spec}")
    return tuple(parts)


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build a trimmed GTNH 2.9.x Creative single-player preview world with pasted schematics."
    )
    parser.add_argument("--source", required=True, help="Input GTNH backup (.zip, .tar.gz, or extracted world dir)")
    parser.add_argument("--out", required=True, help="Output .zip path (for saves/) or output directory path")
    parser.add_argument("--name", default="GTNH_Base_Preview", help="Single-player world folder & LevelName")
    parser.add_argument(
        "--paste",
        action="append",
        default=[],
        help="Schematic to paste: '<path>@X,Y,Z' or '<path>@X,Y,Z:replace-air' (repeatable)",
    )
    parser.add_argument(
        "--paste-meta",
        action="append",
        default=[],
        help="Design paste_meta.json to paste automatically (repeatable)",
    )
    parser.add_argument("--manifest", help="JSON manifest specifying multiple pastes, keep_boxes, and spawn")
    parser.add_argument(
        "--keep-box",
        action="append",
        default=[],
        help="Extra Overworld block rectangle 'X1,Z1,X2,Z2' to keep intact (repeatable)",
    )
    parser.add_argument("--keep-center", help="Extra Overworld block center 'X,Z' to keep intact")
    parser.add_argument("--radius-chunks", type=int, default=10, help="Chunk radius around --keep-center (default: 10)")
    parser.add_argument(
        "--margin-chunks",
        type=int,
        default=8,
        help="Chunk margin kept around each pasted schematic (default: 8 = 128 blocks)",
    )
    parser.add_argument("--spawn", help="Creative player spawn point 'X,Y,Z'")
    parser.add_argument("--time", type=int, default=6000, help="Initial DayTime in ticks (default: 6000 = noon)")
    parser.add_argument("--allow-mobs", action="store_true", help="Do not set doMobSpawning=false")
    parser.add_argument("--non-strict", action="store_true", help="Warn instead of failing if a block isn't in level.dat")
    parser.add_argument("--upload-gdrive-folder", help="Optional Google Drive folder ID to upload the output .zip to")
    args = parser.parse_args(argv)

    pastes: List[PasteSpec] = []
    keep_boxes: List[Tuple[int, int, int, int]] = []
    keep_center: Optional[Tuple[int, int]] = None
    spawn: Optional[Tuple[int, int, int]] = None
    world_name = args.name

    if args.manifest:
        m_pastes, m_data = _load_manifest(Path(args.manifest))
        pastes.extend(m_pastes)
        for box in m_data.get("keep_boxes", []):
            keep_boxes.append(tuple(int(v) for v in box))  # type: ignore[arg-type]
        if "keep_center" in m_data and m_data["keep_center"]:
            keep_center = (int(m_data["keep_center"][0]), int(m_data["keep_center"][1]))
        if "spawn" in m_data and m_data["spawn"]:
            spawn = (int(m_data["spawn"][0]), int(m_data["spawn"][1]), int(m_data["spawn"][2]))
        if "world_name" in m_data and args.name == "GTNH_Base_Preview":
            world_name = str(m_data["world_name"])

    for pm in args.paste_meta:
        pastes.append(_parse_paste_meta(Path(pm)))
    for p in args.paste:
        pastes.append(_parse_paste_arg(p))
    for kb in args.keep_box:
        keep_boxes.append(_parse_int_tuple(kb, 4))  # type: ignore[arg-type]
    if args.keep_center:
        keep_center = _parse_int_tuple(args.keep_center, 2)  # type: ignore[assignment]
    if args.spawn:
        spawn = _parse_int_tuple(args.spawn, 3)  # type: ignore[assignment]

    report = build_preview_world(
        Path(args.source),
        Path(args.out),
        world_name=world_name,
        pastes=pastes,
        keep_boxes=keep_boxes,
        keep_center=keep_center,
        radius_chunks=args.radius_chunks,
        margin_chunks=args.margin_chunks,
        spawn=spawn,
        day_time=args.time,
        no_mobs=not args.allow_mobs,
        strict_mapping=not args.non_strict,
    )

    if args.upload_gdrive_folder:
        out_p = Path(args.out)
        if not out_p.is_file():
            raise ValueError("--upload-gdrive-folder requires --out to be a .zip file")
        cmd = ["gdrive", "mutate", "upload", str(out_p), "--parent", args.upload_gdrive_folder]
        res = subprocess.run(cmd, check=True, capture_output=True, text=True)
        report["gdrive_upload"] = res.stdout.strip()

    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
