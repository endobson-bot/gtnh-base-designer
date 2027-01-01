"""Pure-Python GTNH 1.7.10 Schematica (.schematic) NBT reader and writer.

Verified against GTNewHorizons/Schematica SchematicAlpha.java:
- Gzipped NBT root compound named "Schematic"
- Short Width (X), Height (Y), Length (Z)
- String Materials = "Alpha"
- ByteArray Blocks & ByteArray Data indexed as: x + (y * length + z) * width
- Compound SchematicaMapping mapping "<modid>:<name>" -> Int(block_id)
- Supports AddBlocks (12-bit) and AddBlocksHigh (24-bit EndlessIDs) + DataHigh (16-bit meta)
- Supports full TileEntities and Entities TAG_List serialization & deserialization
"""

from __future__ import annotations

import gzip
import io
import struct
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple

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


# ---------------------------------------------------------------------------
# Lightweight typed NBT wrappers for unambiguous binary serialization
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class NBTByte:
    value: int


@dataclass(frozen=True)
class NBTShort:
    value: int


@dataclass(frozen=True)
class NBTInt:
    value: int


@dataclass(frozen=True)
class NBTLong:
    value: int


@dataclass(frozen=True)
class NBTFloat:
    value: float


@dataclass(frozen=True)
class NBTDouble:
    value: float


@dataclass(frozen=True)
class NBTByteArray:
    value: bytes


@dataclass(frozen=True)
class NBTIntArray:
    value: Sequence[int]


@dataclass(frozen=True)
class NBTList:
    items: Sequence[Any]
    elem_type: Optional[int] = None


def infer_tag_type(val: Any) -> int:
    if isinstance(val, NBTByte) or isinstance(val, bool):
        return TAG_BYTE
    if isinstance(val, NBTShort):
        return TAG_SHORT
    if isinstance(val, NBTInt) or isinstance(val, int):
        return TAG_INT
    if isinstance(val, NBTLong):
        return TAG_LONG
    if isinstance(val, NBTFloat):
        return TAG_FLOAT
    if isinstance(val, NBTDouble) or isinstance(val, float):
        return TAG_DOUBLE
    if isinstance(val, (NBTByteArray, bytes, bytearray)):
        return TAG_BYTE_ARRAY
    if isinstance(val, str):
        return TAG_STRING
    if isinstance(val, (NBTList, list, tuple)):
        return TAG_LIST
    if isinstance(val, dict):
        return TAG_COMPOUND
    if isinstance(val, NBTIntArray):
        return TAG_INT_ARRAY
    raise TypeError(f"Unsupported NBT Python value: {type(val).__name__}")


def nbt_to_jsonable(val: Any) -> Any:
    """Convert typed NBT structures to plain JSON-serializable Python objects."""
    if isinstance(val, (NBTByte, NBTShort, NBTInt, NBTLong, NBTFloat, NBTDouble)):
        return val.value
    if isinstance(val, NBTByteArray):
        return list(val.value)
    if isinstance(val, (bytes, bytearray)):
        return list(val)
    if isinstance(val, NBTIntArray):
        return list(val.value)
    if isinstance(val, NBTList):
        return [nbt_to_jsonable(x) for x in val.items]
    if isinstance(val, (list, tuple)):
        return [nbt_to_jsonable(x) for x in val]
    if isinstance(val, dict):
        return {str(k): nbt_to_jsonable(v) for k, v in val.items()}
    return val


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
        self.buf.write(struct.pack(">b", int(val)))

    def write_short(self, name: str, val: int) -> None:
        self._header(TAG_SHORT, name)
        self.buf.write(struct.pack(">h", int(val)))

    def write_int(self, name: str, val: int) -> None:
        self._header(TAG_INT, name)
        self.buf.write(struct.pack(">i", int(val)))

    def write_long(self, name: str, val: int) -> None:
        self._header(TAG_LONG, name)
        self.buf.write(struct.pack(">q", int(val)))

    def write_float(self, name: str, val: float) -> None:
        self._header(TAG_FLOAT, name)
        self.buf.write(struct.pack(">f", float(val)))

    def write_double(self, name: str, val: float) -> None:
        self._header(TAG_DOUBLE, name)
        self.buf.write(struct.pack(">d", float(val)))

    def write_string(self, name: str, val: str) -> None:
        self._header(TAG_STRING, name)
        self._str(val)

    def write_byte_array(self, name: str, data: bytes) -> None:
        self._header(TAG_BYTE_ARRAY, name)
        self.buf.write(struct.pack(">i", len(data)))
        self.buf.write(data)

    def write_int_array(self, name: str, data: Sequence[int]) -> None:
        self._header(TAG_INT_ARRAY, name)
        self.buf.write(struct.pack(">i", len(data)))
        if data:
            self.buf.write(struct.pack(f">{len(data)}i", *(int(x) for x in data)))

    def write_empty_compound_list(self, name: str) -> None:
        self._header(TAG_LIST, name)
        self.buf.write(struct.pack(">Bi", TAG_COMPOUND, 0))

    def begin_compound(self, name: str) -> None:
        self._header(TAG_COMPOUND, name)

    def end_compound(self) -> None:
        self.buf.write(struct.pack(">B", TAG_END))

    def write_payload(self, tag_type: int, val: Any) -> None:
        if tag_type == TAG_BYTE:
            v = val.value if isinstance(val, NBTByte) else int(val)
            # Accept signed (-128..127) or unsigned byte bit-patterns (0..255)
            if v > 127:
                v -= 256
            self.buf.write(struct.pack(">b", v))
        elif tag_type == TAG_SHORT:
            v = val.value if isinstance(val, NBTShort) else int(val)
            if v > 32767:
                v -= 65536
            self.buf.write(struct.pack(">h", v))
        elif tag_type == TAG_INT:
            v = val.value if isinstance(val, NBTInt) else int(val)
            self.buf.write(struct.pack(">i", v))
        elif tag_type == TAG_LONG:
            v = val.value if isinstance(val, NBTLong) else int(val)
            self.buf.write(struct.pack(">q", v))
        elif tag_type == TAG_FLOAT:
            v = val.value if isinstance(val, NBTFloat) else float(val)
            self.buf.write(struct.pack(">f", v))
        elif tag_type == TAG_DOUBLE:
            v = val.value if isinstance(val, NBTDouble) else float(val)
            self.buf.write(struct.pack(">d", v))
        elif tag_type == TAG_BYTE_ARRAY:
            raw = val.value if isinstance(val, NBTByteArray) else bytes(val)
            self.buf.write(struct.pack(">i", len(raw)))
            self.buf.write(raw)
        elif tag_type == TAG_STRING:
            self._str(str(val))
        elif tag_type == TAG_LIST:
            if isinstance(val, NBTList):
                items = list(val.items)
                elem_type = val.elem_type
            else:
                items = list(val)
                elem_type = None
            if elem_type is None:
                elem_type = infer_tag_type(items[0]) if items else TAG_COMPOUND
            self.buf.write(struct.pack(">Bi", elem_type, len(items)))
            for item in items:
                self.write_payload(elem_type, item)
        elif tag_type == TAG_COMPOUND:
            for k, v in val.items():
                self.write_tag(str(k), v)
            self.end_compound()
        elif tag_type == TAG_INT_ARRAY:
            arr = list(val.value) if isinstance(val, NBTIntArray) else [int(x) for x in val]
            self.buf.write(struct.pack(">i", len(arr)))
            if arr:
                self.buf.write(struct.pack(f">{len(arr)}i", *arr))
        else:
            raise ValueError(f"Unsupported NBT tag type: {tag_type}")

    def write_tag(self, name: str, val: Any) -> None:
        tag_type = infer_tag_type(val)
        self._header(tag_type, name)
        self.write_payload(tag_type, val)


def write_schematic(
    path: str,
    width: int,
    height: int,
    length: int,
    block_ids: List[int],
    metadata: List[int],
    mapping: Dict[str, int],
    *,
    tile_entities: Optional[Sequence[Dict[str, Any]]] = None,
    entities: Optional[Sequence[Dict[str, Any]]] = None,
) -> None:
    """Write a GTNH 1.7.10 Schematica-compatible gzipped .schematic file."""
    size = width * height * length
    if len(block_ids) != size or len(metadata) != size:
        raise ValueError(f"Expected {size} entries, got {len(block_ids)} blocks / {len(metadata)} meta")

    low_blocks = bytearray(size)
    meta_bytes = bytearray(size)
    max_bid = max(block_ids) if block_ids else 0
    max_meta = max(metadata) if metadata else 0
    needs_add = max_bid > 255
    needs_add_high = max_bid > 4095
    needs_meta_high = max_meta > 255

    add_blocks = bytearray((size + 1) // 2) if needs_add else None
    add_blocks_high = bytearray(size) if needs_add_high else None
    meta_high = bytearray(size) if needs_meta_high else None

    for i in range(size):
        bid = block_ids[i]
        m = metadata[i]
        low_blocks[i] = bid & 0xFF
        meta_bytes[i] = m & 0xFF
        if meta_high is not None and m > 255:
            meta_high[i] = (m >> 8) & 0xFF
        if add_blocks is not None and bid > 255:
            high = (bid >> 8) & 0x0F
            if (i & 1) == 0:
                add_blocks[i >> 1] |= high << 4
            else:
                add_blocks[i >> 1] |= high
        if add_blocks_high is not None and bid > 4095:
            add_blocks_high[i] = (bid >> 12) & 0xFF

    w = _NBTWriter()
    w.begin_compound("Schematic")
    w.write_short("Width", width)
    w.write_short("Height", height)
    w.write_short("Length", length)
    w.write_string("Materials", "Alpha")
    w.write_byte_array("Blocks", bytes(low_blocks))
    w.write_byte_array("Data", bytes(meta_bytes))
    if meta_high is not None:
        w.write_byte_array("DataHigh", bytes(meta_high))
    if add_blocks is not None:
        w.write_byte_array("AddBlocks", bytes(add_blocks))
        if add_blocks_high is not None:
            w.write_byte_array("AddBlocksHigh", bytes(add_blocks_high))
            w.write_byte("BlockIdBytes", 3)
        else:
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

    if entities:
        w.write_tag("Entities", NBTList(list(entities), TAG_COMPOUND))
    else:
        w.write_empty_compound_list("Entities")

    if tile_entities:
        w.write_tag("TileEntities", NBTList(list(tile_entities), TAG_COMPOUND))
    else:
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
    """Read a 1.7.10 .schematic file and return dimensions, decoded block_ids, metadata, mapping, and TileEntities."""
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
    meta_high_raw: Optional[bytes] = root.get("DataHigh")
    add_raw: Optional[bytes] = root.get("AddBlocks") or root.get("Add")
    add_high_raw: Optional[bytes] = root.get("AddBlocksHigh")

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

    mapping = dict(root.get("SchematicaMapping", {}))
    tile_entities = list(root.get("TileEntities", []))
    entities = list(root.get("Entities", []))
    return {
        "width": width,
        "height": height,
        "length": length,
        "block_ids": block_ids,
        "metadata": metadata,
        "mapping": mapping,
        "tile_entities": tile_entities,
        "entities": entities,
    }
