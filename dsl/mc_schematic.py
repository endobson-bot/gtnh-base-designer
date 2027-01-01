"""Pure-Python GTNH 1.7.10 Schematica (.schematic) NBT reader and writer.

Verified against GTNewHorizons/Schematica SchematicAlpha.java:
- Gzipped NBT root compound named "Schematic"
- Short Width (X), Height (Y), Length (Z)
- String Materials = "Alpha"
- ByteArray Blocks & ByteArray Data indexed as: x + (y * length + z) * width
- Compound SchematicaMapping mapping "minecraft:<name>" -> Int(block_id)
- Supports AddBlocks for block IDs > 255 (modded blocks)
"""

from __future__ import annotations

import gzip
import io
import struct
from typing import Any, Dict, List, Tuple

# NBT Tag Type IDs
TAG_END = 0
TAG_BYTE = 1
TAG_SHORT = 2
TAG_INT = 3
TAG_LONG = 4
TAG_FLOAT = 5
TAG_DOUBLE = 6
TAG_BYTE_ARRAY = 7
TAG_STRING = 8
TAG_LIST = 9
TAG_COMPOUND = 10
TAG_INT_ARRAY = 11


class _NBTWriter:
    def __init__(self) -> None:
        self.buf = io.BytesIO()

    def _str(self, s: str) -> None:
        b = s.encode("utf-8")
        self.buf.write(struct.pack(">H", len(b)))
        self.buf.write(b)

    def _header(self, tag_type: int, name: str) -> None:
        self.buf.write(struct.pack(">B", tag_type))
        self._str(name)

    def write_byte(self, name: str, val: int) -> None:
        self._header(TAG_BYTE, name)
        self.buf.write(struct.pack(">b", val))

    def write_short(self, name: str, val: int) -> None:
        self._header(TAG_SHORT, name)
        self.buf.write(struct.pack(">h", val))

    def write_int(self, name: str, val: int) -> None:
        self._header(TAG_INT, name)
        self.buf.write(struct.pack(">i", val))

    def write_string(self, name: str, val: str) -> None:
        self._header(TAG_STRING, name)
        self._str(val)

    def write_byte_array(self, name: str, data: bytes) -> None:
        self._header(TAG_BYTE_ARRAY, name)
        self.buf.write(struct.pack(">i", len(data)))
        self.buf.write(data)

    def write_empty_compound_list(self, name: str) -> None:
        self._header(TAG_LIST, name)
        self.buf.write(struct.pack(">Bi", TAG_COMPOUND, 0))

    def begin_compound(self, name: str) -> None:
        self._header(TAG_COMPOUND, name)

    def end_compound(self) -> None:
        self.buf.write(struct.pack(">B", TAG_END))


def write_schematic(
    path: str,
    width: int,
    height: int,
    length: int,
    block_ids: List[int],
    metadata: List[int],
    mapping: Dict[str, int],
) -> None:
    """Write a GTNH 1.7.10 Schematica-compatible gzipped .schematic file."""
    size = width * height * length
    if len(block_ids) != size or len(metadata) != size:
        raise ValueError(f"Expected {size} entries, got {len(block_ids)} blocks / {len(metadata)} meta")

    low_blocks = bytearray(size)
    meta_bytes = bytearray(size)
    needs_add = any(bid > 255 for bid in block_ids)
    add_blocks = bytearray((size + 1) // 2) if needs_add else None

    for i in range(size):
        bid = block_ids[i]
        low_blocks[i] = bid & 0xFF
        meta_bytes[i] = metadata[i] & 0xFF
        if add_blocks is not None and bid > 255:
            high = (bid >> 8) & 0x0F
            if (i & 1) == 0:
                add_blocks[i >> 1] |= high << 4
            else:
                add_blocks[i >> 1] |= high

    w = _NBTWriter()
    w.begin_compound("Schematic")
    w.write_short("Width", width)
    w.write_short("Height", height)
    w.write_short("Length", length)
    w.write_string("Materials", "Alpha")
    w.write_byte_array("Blocks", bytes(low_blocks))
    w.write_byte_array("Data", bytes(meta_bytes))
    if add_blocks is not None:
        w.write_byte_array("AddBlocks", bytes(add_blocks))
        w.write_byte("BlockIdBytes", 2)

    # Icon (grass block default)
    w.begin_compound("Icon")
    w.write_short("id", 2)
    w.write_short("Damage", 0)
    w.write_byte("Count", 1)
    w.end_compound()

    # SchematicaMapping: mc_name -> Int(block_id)
    w.begin_compound("SchematicaMapping")
    full_map = dict(mapping)
    full_map.setdefault("minecraft:air", 0)
    for mc_name, bid in sorted(full_map.items()):
        w.write_int(mc_name, bid)
    w.end_compound()

    w.write_empty_compound_list("Entities")
    w.write_empty_compound_list("TileEntities")
    w.end_compound()

    with gzip.open(path, "wb") as f:
        f.write(w.buf.getvalue())


class _NBTReader:
    def __init__(self, data: bytes) -> None:
        self.buf = io.BytesIO(data)

    def _read(self, n: int) -> bytes:
        b = self.buf.read(n)
        if len(b) != n:
            raise EOFError("Unexpected EOF in NBT stream")
        return b

    def _str(self) -> str:
        (n,) = struct.unpack(">H", self._read(2))
        return self._read(n).decode("utf-8")

    def read_payload(self, tag_type: int) -> Any:
        if tag_type == TAG_BYTE:
            return struct.unpack(">b", self._read(1))[0]
        if tag_type == TAG_SHORT:
            return struct.unpack(">h", self._read(2))[0]
        if tag_type == TAG_INT:
            return struct.unpack(">i", self._read(4))[0]
        if tag_type == TAG_LONG:
            return struct.unpack(">q", self._read(8))[0]
        if tag_type == TAG_FLOAT:
            return struct.unpack(">f", self._read(4))[0]
        if tag_type == TAG_DOUBLE:
            return struct.unpack(">d", self._read(8))[0]
        if tag_type == TAG_BYTE_ARRAY:
            (n,) = struct.unpack(">i", self._read(4))
            return self._read(n)
        if tag_type == TAG_STRING:
            return self._str()
        if tag_type == TAG_LIST:
            (elem_type, n) = struct.unpack(">Bi", self._read(5))
            return [self.read_payload(elem_type) for _ in range(n)]
        if tag_type == TAG_COMPOUND:
            out: Dict[str, Any] = {}
            while True:
                (t,) = struct.unpack(">B", self._read(1))
                if t == TAG_END:
                    break
                name = self._str()
                out[name] = self.read_payload(t)
            return out
        if tag_type == TAG_INT_ARRAY:
            (n,) = struct.unpack(">i", self._read(4))
            return list(struct.unpack(f">{n}i", self._read(4 * n)))
        raise ValueError(f"Unsupported NBT tag type: {tag_type}")

    def read_root(self) -> Tuple[str, Dict[str, Any]]:
        (t,) = struct.unpack(">B", self._read(1))
        if t != TAG_COMPOUND:
            raise ValueError(f"Expected root TAG_COMPOUND, got {t}")
        name = self._str()
        return name, self.read_payload(TAG_COMPOUND)


def read_schematic(path: str) -> Dict[str, Any]:
    """Read a 1.7.10 .schematic file and return dimensions, decoded block_ids, metadata, and mapping."""
    with open(path, "rb") as raw:
        magic = raw.read(2)
    if magic == b"\x1f\x8b":
        with gzip.open(path, "rb") as f:
            data = f.read()
    else:
        with open(path, "rb") as f:
            data = f.read()

    _, root = _NBTReader(data).read_root()
    width = int(root["Width"])
    height = int(root["Height"])
    length = int(root["Length"])
    size = width * height * length

    blocks_raw: bytes = root["Blocks"]
    meta_raw: bytes = root["Data"]
    add_raw: bytes | None = root.get("AddBlocks") or root.get("Add")

    block_ids = [0] * size
    metadata = [0] * size
    for i in range(size):
        bid = blocks_raw[i] & 0xFF
        if add_raw is not None:
            pair = add_raw[i >> 1]
            high = (pair >> 4) & 0x0F if (i & 1) == 0 else (pair & 0x0F)
            bid |= high << 8
        block_ids[i] = bid
        metadata[i] = meta_raw[i] & 0xFF

    mapping = dict(root.get("SchematicaMapping", {}))
    return {
        "width": width,
        "height": height,
        "length": length,
        "block_ids": block_ids,
        "metadata": metadata,
        "mapping": mapping,
    }
