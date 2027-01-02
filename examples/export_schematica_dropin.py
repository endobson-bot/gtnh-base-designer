"""Assemble a ready-to-drag-and-drop GTNH Schematica `schematics/` folder.

Copies all South A stage schematics, combined South A reference schematics, and
West Bee Train-Shed schematics into `designs/schematics/` and writes a matching
`Coordinates.json` (keyed by bare filename stem, no `.schematic` suffix) so
every schematic snaps into its exact world position automatically upon loading.

Usage:
    python3 examples/export_schematica_dropin.py \
        --worlds Reizor GTNH_Base_Preview_Bee_And_Thaumcraft
"""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path
from typing import Dict, List, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent


def _coord_entry(x: int, y: int, z: int) -> Dict[str, int]:
    return {
        "X": int(x),
        "Y": int(y),
        "Z": int(z),
        "RotationX": 0,
        "Rotation": 0,
        "RotationZ": 0,
        "FlipX": 0,
        "FlipY": 0,
        "FlipZ": 0,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--out-dir",
        type=Path,
        default=REPO_ROOT / "designs" / "schematics",
    )
    ap.add_argument(
        "--worlds",
        nargs="+",
        default=["Reizor", "GTNH_Base_Preview_Bee_And_Thaumcraft"],
        help="Top-level world/server names to populate in Coordinates.json",
    )
    args = ap.parse_args()

    out_dir: Path = args.out_dir
    # Preserve standalone hand-authored subfolders (like silverwood_grid) before rebuilding managed folders
    preserved_silverwood_tmp = None
    silverwood_dir = out_dir / "silverwood_grid"
    if silverwood_dir.exists():
        import tempfile
        preserved_silverwood_tmp = Path(tempfile.mkdtemp(prefix="silverwood_preserve_"))
        shutil.copytree(silverwood_dir, preserved_silverwood_tmp / "silverwood_grid")

    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    entries: Dict[str, Dict[str, int]] = {}

    def add_schematic(src: Path, subdir: str, origin: Tuple[int, int, int]) -> None:
        if not src.exists():
            raise FileNotFoundError(f"Missing schematic: {src}")
        dst_dir = out_dir / subdir
        dst_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst_dir / src.name)
        stem = src.stem
        if stem in entries:
            raise ValueError(f"Duplicate schematic stem '{stem}' across drop-in subfolders!")
        entries[stem] = _coord_entry(*origin)

    # 1. South A Thaumcraft Citadel — stage-sliced schematics
    south_a_root = REPO_ROOT / "designs" / "south_a_thaumcraft_citadel"
    stages_dir = south_a_root / "schematics" / "stages"
    stages_manifest = json.loads((stages_dir / "stages_manifest.json").read_text(encoding="utf-8"))
    for st in stages_manifest:
        ox, oy, oz = st["origin"]
        add_schematic(stages_dir / st["file"], "south_a_stages", (ox, oy, oz))

    # 2. South A Thaumcraft Citadel — combined full/stage reference schematics
    south_a_meta = json.loads((south_a_root / "paste_meta.json").read_text(encoding="utf-8"))
    sa_origin = tuple(south_a_meta["origin"])
    for fn in (
        "south_a_v2_full.schematic",
        "south_a_v2_stage1_shell.schematic",
        "south_a_v2_stage2_microblocks.schematic",
        "south_a_v2_stage2b_functional.schematic",
    ):
        add_schematic(south_a_root / "schematics" / fn, "south_a_full", sa_origin)

    # 3. West Bee Train-Shed schematics
    bee_root = REPO_ROOT / "designs" / "west_bee_trainshed"
    bee_meta = json.loads((bee_root / "paste_meta.json").read_text(encoding="utf-8"))
    bee_origin = tuple(bee_meta["schematic_paste_origin_world"])
    bee_bay_origin = tuple(bee_meta["next_west_bay_origin_world"])
    add_schematic(bee_root / "schematics" / "west_bee_trainshed.schematic", "west_bee_trainshed", bee_origin)
    add_schematic(bee_root / "schematics" / "west_bee_trainshed_16b_bay.schematic", "west_bee_trainshed", bee_bay_origin)

    # 4. NW Stone Lily Geological Gallery & Manicured Botanical Garden — 11 stage-sliced + 2 full schematics
    slg_root = REPO_ROOT / "designs" / "stone_lily_gallery"
    slg_stages_dir = slg_root / "schematics" / "stages"
    slg_manifest_path = slg_stages_dir / "stages_manifest.json"
    if slg_manifest_path.exists():
        slg_manifest = json.loads(slg_manifest_path.read_text(encoding="utf-8"))
        for st in slg_manifest:
            ox, oy, oz = st["origin"]
            add_schematic(slg_stages_dir / st["file"], "stone_lily_stages", (ox, oy, oz))
    slg_meta_path = slg_root / "paste_meta.json"
    if slg_meta_path.exists():
        slg_meta = json.loads(slg_meta_path.read_text(encoding="utf-8"))
        add_schematic(
            slg_root / "schematics" / "stone_lily_gallery.schematic",
            "stone_lily_full",
            tuple(slg_meta["gallery_origin"]),
        )
        add_schematic(
            slg_root / "schematics" / "stone_lily_garden_stage2.schematic",
            "stone_lily_full",
            tuple(slg_meta["garden_origin"]),
        )

    # 5. Restore preserved silverwood_grid schematics & register their coordinates
    if preserved_silverwood_tmp is not None:
        shutil.copytree(preserved_silverwood_tmp / "silverwood_grid", out_dir / "silverwood_grid")
        shutil.rmtree(preserved_silverwood_tmp)
        entries["silverwood_13x13_core"] = _coord_entry(-24, 180, 8)
        entries["silverwood_13x13_full"] = _coord_entry(-24, 180, -31)

    # Write root Coordinates.json for all target world/server keys
    coords_json: Dict[str, Dict[str, Dict[str, int]]] = {
        w: dict(entries) for w in args.worlds
    }
    coords_path = out_dir / "Coordinates.json"
    coords_path.write_text(json.dumps(coords_json, indent=2) + "\n", encoding="utf-8")

    print(f"Built drag-and-drop schematics folder at: {out_dir}")
    print(f"  Worlds in Coordinates.json : {args.worlds}")
    print(f"  Total schematics indexed   : {len(entries)}")


if __name__ == "__main__":
    main()
