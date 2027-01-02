"""Enrich a live GTNH block registry dump with real texture RGB/alpha from mod JARs.

Takes `block_registry_dump.json` (produced by `python3 gtnh_render/daemon.py dump-blocks`)
and scans the GTNH 2.9.x `mods/` directory + Minecraft 1.7.10 client JAR to resolve each
block variant's `icon_side` / `icon_top` texture to its true average `(r, g, b)` color
and `alpha`, producing a compact `dsl/gtnh_block_catalog.json` used by `dsl/mc_blocks.py`.

Usage:
  python3 dsl/build_catalog.py \\
    --dump .gtnh_runtime/block_registry_dump.json \\
    --mods-dir ".gtnh_runtime/instance/GT New Horizons 2.9.2/.minecraft/mods" \\
    --out dsl/gtnh_block_catalog.json
"""

from __future__ import annotations

import argparse
import io
import json
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent


def icon_name_to_relpath(icon_name: str) -> Optional[str]:
    """Convert a 1.7.10 IIcon.getIconName() string to an assets/<relpath> lowercase key."""
    if not icon_name:
        return None
    s = icon_name.strip().replace("\\", "/")
    if not s or s.lower() in ("null", "missingno"):
        return None
    if ":" in s:
        modid, path = s.split(":", 1)
    else:
        modid, path = "minecraft", s
    path = path.lstrip("/")
    if path.lower().endswith(".png"):
        path = path[:-4]
    if path.lower().startswith("textures/blocks/"):
        return f"{modid.lower()}/{path.lower()}.png"
    return f"{modid.lower()}/textures/blocks/{path.lower()}.png"


def index_jar_textures(jar_paths: List[Path]) -> Dict[str, Tuple[Path, str]]:
    """Index all `assets/<modid>/textures/blocks/**/*.png` entries across JARs."""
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
        except (zipfile.BadZipFile, OSError):
            continue
    return index


def sample_png_rgba(png_bytes: bytes) -> Tuple[Tuple[int, int, int], float]:
    """Compute representative (r, g, b) over visible pixels and mean alpha in [0, 1]."""
    im = Image.open(io.BytesIO(png_bytes)).convert("RGBA")
    w, h = im.size
    if h > w and w > 0:
        im = im.crop((0, 0, w, w))
    pixels = list(im.get_flattened_data() if hasattr(im, "get_flattened_data") else im.getdata())
    if not pixels:
        return (140, 140, 140), 1.0

    r_sum = g_sum = b_sum = 0
    vis_count = 0
    a_sum = 0
    for r, g, b, a in pixels:
        a_sum += a
        if a > 16:
            r_sum += r
            g_sum += g
            b_sum += b
            vis_count += 1

    mean_alpha = round(a_sum / (255.0 * len(pixels)), 2)
    if vis_count == 0:
        return (140, 140, 140), mean_alpha
    rgb = (
        int(round(r_sum / vis_count)),
        int(round(g_sum / vis_count)),
        int(round(b_sum / vis_count)),
    )
    return rgb, mean_alpha


_SURVIVAL_NON_ITEM_ALLOWLIST = {
    "minecraft:water",
    "minecraft:lava",
    "minecraft:double_stone_slab",
    "minecraft:double_wooden_slab",
    "minecraft:lit_redstone_lamp",
    "minecraft:farmland",
}

_UNUSABLE_NAME_SUBSTRINGS = (
    "command_block",
    "mob_spawner",
    "spawner",
    "barrier",
    "bedrock",
    "end_portal",
    "portal",
    "creative",
    "debug",
    "structure_block",
    "structure_void",
    "monster_egg",
    "unobtainable",
)


def is_survival_usable(row: Dict[str, Any]) -> bool:
    """Return False if a dumped block variant is unobtainable/creative-only/technical in survival."""
    mc_name = str(row.get("mc_name", ""))
    low_name = mc_name.lower()
    low_label = str(row.get("label", "")).lower()

    if mc_name == "minecraft:air":
        return True
    if bool(row.get("nei_hidden", False)):
        return False
    if bool(row.get("unbreakable", False)):
        return False

    has_item = bool(row.get("has_item", True))
    in_creative_tab = bool(row.get("in_creative_tab", True))
    has_recipe = bool(row.get("has_recipe", False))

    if mc_name not in _SURVIVAL_NON_ITEM_ALLOWLIST:
        if not has_item:
            return False
        if not in_creative_tab and not has_recipe:
            return False

    for bad in _UNUSABLE_NAME_SUBSTRINGS:
        if bad in low_name:
            return False
    if "creative" in low_label or "debug" in low_label or "unobtainable" in low_label:
        return False
    return True


def build_catalog(
    dump_path: Path,
    jar_paths: List[Path],
    out_path: Path,
) -> Dict[str, Any]:
    dump = json.loads(dump_path.read_text(encoding="utf-8"))
    raw_entries: List[Dict[str, Any]] = dump.get("entries", [])
    tex_index = index_jar_textures(jar_paths)

    # Cache opened ZipFiles and decoded (rgb, alpha) per texture relpath for speed
    color_cache: Dict[str, Tuple[Tuple[int, int, int], float]] = {}
    open_zips: Dict[Path, zipfile.ZipFile] = {}

    def lookup_texture_color(rel: Optional[str]) -> Optional[Tuple[Tuple[int, int, int], float]]:
        if not rel:
            return None
        if rel in color_cache:
            return color_cache[rel]
        hit = tex_index.get(rel)
        if not hit:
            return None
        jp, member = hit
        try:
            zf = open_zips.get(jp)
            if zf is None:
                zf = zipfile.ZipFile(jp, "r")
                open_zips[jp] = zf
            res = sample_png_rgba(zf.read(member))
            color_cache[rel] = res
            return res
        except Exception:
            return None

    blocks_out: Dict[str, Dict[str, Any]] = {}
    matched_tex = 0
    te_count = 0
    unusable_count = 0
    craftable_count = 0

    try:
        for row in raw_entries:
            mc_name = str(row["mc_name"])
            meta = int(row.get("meta", 0))
            key = f"{mc_name}:{meta}"

            label = str(row.get("label") or mc_name)
            shape = str(row.get("shape") or "full")
            occludes = bool(row.get("occludes", True))
            light = int(row.get("light", 0))
            has_te = bool(row.get("has_tile_entity", False))
            has_recipe = bool(row.get("has_recipe", False))
            usable = is_survival_usable(row)
            icon_side = str(row.get("icon_side") or "")
            icon_top = str(row.get("icon_top") or "")

            if has_te:
                te_count += 1
            if not usable:
                unusable_count += 1
            if has_recipe:
                craftable_count += 1

            # Resolve texture color: icon_side -> icon_top -> <modid>/textures/blocks/<name>.png
            rel_side = icon_name_to_relpath(icon_side)
            rel_top = icon_name_to_relpath(icon_top)
            sample = lookup_texture_color(rel_side) or lookup_texture_color(rel_top)
            if sample is None and ":" in mc_name:
                modid, bname = mc_name.split(":", 1)
                sample = lookup_texture_color(f"{modid.lower()}/textures/blocks/{bname.lower()}.png")

            if sample is not None:
                rgb, alpha = sample
                matched_tex += 1
            else:
                rgb, alpha = (140, 140, 140), 1.0

            # Compact schema: omit default values to keep committed catalog small & fast to parse
            rec: Dict[str, Any] = {
                "l": label,
                "c": [rgb[0], rgb[1], rgb[2]],
            }
            if shape != "full":
                rec["s"] = shape
            if not occludes:
                rec["o"] = False
            if light > 0:
                rec["lt"] = light
            if has_te:
                rec["te"] = True
            if not usable:
                rec["u"] = False
            if has_recipe:
                rec["r"] = True
            if alpha < 0.99:
                rec["a"] = alpha
            if icon_side:
                rec["i"] = icon_side
            blocks_out[key] = rec
    finally:
        for zf in open_zips.values():
            try:
                zf.close()
            except Exception:
                pass

    catalog = {
        "format": "gtnh_block_catalog_v1",
        "total_variants": len(blocks_out),
        "usable_variants": len(blocks_out) - unusable_count,
        "unusable_variants": unusable_count,
        "craftable_variants": craftable_count,
        "matched_textures": matched_tex,
        "tile_entity_variants": te_count,
        "blocks": blocks_out,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(catalog, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
    return catalog


def main() -> None:
    ap = argparse.ArgumentParser(description="Build compact GTNH block catalog JSON from live dump + mod JARs.")
    ap.add_argument("--dump", type=Path, default=REPO_ROOT / ".gtnh_runtime" / "block_registry_dump.json")
    ap.add_argument("--mods-dir", type=Path, default=REPO_ROOT / ".gtnh_runtime" / "instance" / "GT New Horizons 2.9.2" / ".minecraft" / "mods")
    ap.add_argument("--mc-jar", type=Path, default=REPO_ROOT / ".gtnh_runtime" / "libraries" / "com" / "mojang" / "minecraft" / "1.7.10" / "minecraft-1.7.10-client.jar")
    ap.add_argument("--out", type=Path, default=REPO_ROOT / "dsl" / "gtnh_block_catalog.json")
    args = ap.parse_args()

    jars: List[Path] = []
    if args.mc_jar.exists():
        jars.append(args.mc_jar)
    if args.mods_dir.exists():
        jars.extend(sorted(args.mods_dir.rglob("*.jar")))
        jars.extend(sorted(args.mods_dir.rglob("*.zip")))

    cat = build_catalog(args.dump, jars, args.out)
    size_kb = args.out.stat().st_size / 1024.0
    print(
        f"Wrote {args.out} ({size_kb:.1f} KB): {cat['total_variants']} variants "
        f"({cat['usable_variants']} survival-usable, {cat['unusable_variants']} unusable, "
        f"{cat['craftable_variants']} with recipes), {cat['matched_textures']} matched textures, "
        f"{cat['tile_entity_variants']} TileEntity variants (scanned {len(jars)} JARs)."
    )


if __name__ == "__main__":
    main()
