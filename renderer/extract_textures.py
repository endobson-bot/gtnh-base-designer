"""Extract real 16x16 block textures from GTNH 2.9.x mod JARs & Minecraft 1.7.10 client jar.

Outputs `renderer/assets/gtnh_textures.json` mapping block aliases / mc_names to
base64-encoded PNG data URIs so `viewer_template.html` renders real GTNH textures
in the fast Three.js preview (falling back cleanly to procedural textures when absent).

Usage:
  python3 renderer/extract_textures.py [--mods-dir path/to/mods] [--mc-jar path/to/1.7.10.jar]
"""

from __future__ import annotations

import argparse
import base64
import io
import json
import sys
import zipfile
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "dsl"))

from mc_blocks import REGISTRY  # noqa: E402

# Curated path fragments for popular GTNH decorative blocks inside mod JARs
TEXTURE_HINTS: Dict[str, List[str]] = {
    "deepslate": ["etfuturum/textures/blocks/deepslate.png"],
    "deepslate_bricks": ["etfuturum/textures/blocks/deepslate_bricks.png"],
    "deepslate_tiles": ["etfuturum/textures/blocks/deepslate_tiles.png"],
    "polished_deepslate": ["etfuturum/textures/blocks/polished_deepslate.png"],
    "chiseled_deepslate": ["etfuturum/textures/blocks/chiseled_deepslate.png"],
    "blackstone": ["etfuturum/textures/blocks/blackstone.png"],
    "polished_blackstone": ["etfuturum/textures/blocks/polished_blackstone.png"],
    "polished_blackstone_bricks": ["etfuturum/textures/blocks/polished_blackstone_bricks.png"],
    "chiseled_blackstone": ["etfuturum/textures/blocks/chiseled_polished_blackstone.png"],
    "gilded_blackstone": ["etfuturum/textures/blocks/gilded_blackstone.png"],
    "crying_obsidian": ["etfuturum/textures/blocks/crying_obsidian.png"],
    "amethyst_block": ["etfuturum/textures/blocks/amethyst_block.png"],
    "calcite": ["etfuturum/textures/blocks/calcite.png"],
    "tuff": ["etfuturum/textures/blocks/tuff.png"],
    "tuff_bricks": ["etfuturum/textures/blocks/tuff_bricks.png"],
    "smooth_quartz": ["etfuturum/textures/blocks/quartz_block_bottom.png", "minecraft/textures/blocks/quartz_block_bottom.png"],
    "quartz_bricks": ["etfuturum/textures/blocks/quartz_bricks.png"],
    "chisel_marble": ["chisel/textures/blocks/marble/raw.png", "chisel/textures/blocks/marble/pillar-side.png"],
    "chisel_marble_brick": ["chisel/textures/blocks/marble/bricks-solid.png"],
    "chisel_voidstone": ["chisel/textures/blocks/voidstone/raw.png"],
    "chisel_voidstone_brick": ["chisel/textures/blocks/voidstone/bevel.png", "chisel/textures/blocks/voidstone/bricks-solid.png"],
    "chisel_tyrian_plate": ["chisel/textures/blocks/tyrian/futuristic.png"],
    "chisel_tyrian_dark": ["chisel/textures/blocks/tyrian/black.png"],
    "chisel_tyrian_blue": ["chisel/textures/blocks/tyrian/blueplating.png"],
    "chisel_nether_brass": ["chisel/textures/blocks/nether_brass/raw.png", "chisel/textures/blocks/metals/brass.png"],
    "chisel_lab_tile": ["chisel/textures/blocks/laboratory/wallpanel.png"],
    "tc_arcane_stone": ["thaumcraft/textures/blocks/arcane_stone.png"],
    "tc_arcane_brick": ["thaumcraft/textures/blocks/arcane_stone_bricks.png"],
    "tc_eldritch_stone": ["thaumcraft/textures/blocks/es_1.png"],
    "tc_amber_brick": ["thaumcraft/textures/blocks/amberbrick.png"],
    "stone_brick": ["minecraft/textures/blocks/stonebrick.png"],
    "chiseled_stone_brick": ["minecraft/textures/blocks/stonebrick_carved.png"],
    "cracked_stone_brick": ["minecraft/textures/blocks/stonebrick_cracked.png"],
    "obsidian": ["minecraft/textures/blocks/obsidian.png"],
    "quartz_block": ["minecraft/textures/blocks/quartz_block_side.png"],
    "glowstone": ["minecraft/textures/blocks/glowstone.png"],
    "spruce_planks": ["minecraft/textures/blocks/planks_spruce.png"],
    "dark_oak_planks": ["minecraft/textures/blocks/planks_big_oak.png"],
    "oak_planks": ["minecraft/textures/blocks/planks_oak.png"],
}


def _crop_first_frame_16x16(png_bytes: bytes) -> str:
    """Crop animated strip textures to their first square frame and resize to 16x16 base64 PNG."""
    im = Image.open(io.BytesIO(png_bytes)).convert("RGBA")
    w, h = im.size
    if h > w:
        im = im.crop((0, 0, w, w))
    if im.size != (16, 16):
        im = im.resize((16, 16), Image.Resampling.NEAREST)
    out = io.BytesIO()
    im.save(out, format="PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(out.getvalue()).decode("ascii")


def extract_from_jars(jar_paths: List[Path], out_path: Path) -> Dict[str, str]:
    """Scan all given JARs and extract matching 16x16 textures into `out_path`."""
    index: Dict[str, Tuple[Path, str]] = {}
    for jp in jar_paths:
        if not jp.exists() or not jp.is_file():
            continue
        try:
            with zipfile.ZipFile(jp, "r") as zf:
                for member in zf.namelist():
                    low = member.lower()
                    if low.startswith("assets/") and "/textures/blocks/" in low and low.endswith(".png"):
                        rel = low[len("assets/"):]
                        index.setdefault(rel, (jp, member))
        except zipfile.BadZipFile:
            continue

    extracted: Dict[str, str] = {}
    # 1. Explicit curated hints
    for alias, candidates in TEXTURE_HINTS.items():
        for cand in candidates:
            hit = index.get(cand.lower())
            if hit:
                jp, member = hit
                with zipfile.ZipFile(jp, "r") as zf:
                    extracted[alias] = _crop_first_frame_16x16(zf.read(member))
                break

    # 2. Match via gtnh_block_catalog.json exact icon_side metadata (covers both curated aliases and raw modid:name:meta)
    catalog_path = REPO_ROOT / "dsl" / "gtnh_block_catalog.json"
    catalog_blocks: Dict[str, Dict[str, str]] = {}
    if catalog_path.exists():
        try:
            catalog_blocks = json.loads(catalog_path.read_text(encoding="utf-8")).get("blocks", {})
        except Exception:
            catalog_blocks = {}

    def _icon_to_rel(icon_name: str) -> Optional[str]:
        if not icon_name:
            return None
        s = icon_name.strip().replace("\\", "/")
        if not s or s.lower() in ("null", "missingno"):
            return None
        modid, path = s.split(":", 1) if ":" in s else ("minecraft", s)
        path = path.lstrip("/")
        if path.lower().endswith(".png"):
            path = path[:-4]
        if path.lower().startswith("textures/blocks/"):
            return f"{modid.lower()}/{path.lower()}.png"
        return f"{modid.lower()}/textures/blocks/{path.lower()}.png"

    open_zips: Dict[Path, zipfile.ZipFile] = {}

    def _extract_rel(rel: Optional[str]) -> Optional[str]:
        if not rel:
            return None
        hit = index.get(rel)
        if not hit:
            return None
        jp, member = hit
        zf = open_zips.get(jp)
        if zf is None:
            zf = zipfile.ZipFile(jp, "r")
            open_zips[jp] = zf
        return _crop_first_frame_16x16(zf.read(member))

    try:
        for alias, spec in REGISTRY.items():
            if alias in extracted or ":" not in spec.mc_name:
                continue
            cat_rec = catalog_blocks.get(f"{spec.mc_name}:{spec.meta}") or catalog_blocks.get(f"{spec.mc_name}:0")
            tex_uri = _extract_rel(_icon_to_rel(cat_rec.get("i", ""))) if cat_rec else None
            if tex_uri is None:
                modid, bname = spec.mc_name.split(":", 1)
                tex_uri = _extract_rel(f"{modid.lower()}/textures/blocks/{bname.lower()}.png")
            if tex_uri is not None:
                extracted[alias] = tex_uri
    finally:
        for zf in open_zips.values():
            try:
                zf.close()
            except Exception:
                pass

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(extracted, separators=(",", ":")), encoding="utf-8")
    return extracted


def main() -> None:
    ap = argparse.ArgumentParser(description="Extract 16x16 GTNH textures from mod JARs for the Three.js viewer.")
    ap.add_argument("--mods-dir", type=Path, default=REPO_ROOT / ".gtnh_runtime" / "instance" / "GT New Horizons 2.9.2" / ".minecraft" / "mods")
    ap.add_argument("--mc-jar", type=Path, default=REPO_ROOT / ".gtnh_runtime" / "libraries" / "com" / "mojang" / "minecraft" / "1.7.10" / "minecraft-1.7.10-client.jar")
    ap.add_argument("--out", type=Path, default=REPO_ROOT / "renderer" / "assets" / "gtnh_textures.json")
    args = ap.parse_args()

    jars: List[Path] = []
    if args.mc_jar.exists():
        jars.append(args.mc_jar)
    if args.mods_dir.exists():
        jars.extend(sorted(args.mods_dir.rglob("*.jar")))
    if not jars:
        print(f"No JARs found in {args.mods_dir} or {args.mc_jar}. Run gtnh_render/setup_gtnh.py first or pass --mods-dir.", file=sys.stderr)
        sys.exit(1)

    res = extract_from_jars(jars, args.out)
    print(f"Extracted {len(res)} textures from {len(jars)} JAR(s) -> {args.out}")


if __name__ == "__main__":
    main()
