"""Composite South A Natural Rock Spire + Grand F2 Variant 2B (Patterned Arcane + Forge Microblocks)
for live in-world GTNH 2.9.2 + Complementary Unbound rendering on the real server map at (104, 62, 136).

Exports:
  - Stage 1 schematic (spire + full-block Variant 2B shell/interiors, printer-ready)
  - Full Stage 1+2 schematic (spire + Variant 2B + Forge Microblocks trim)
  - Build JSON with real-world-aligned camera poses (from the real base terrace, lakefront, and microblock close-ups)
  - Paste origin JSON so daemon.py can paste directly into saves/south_a_world with --skip-air --no-clear
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "dsl"))
sys.path.insert(0, str(REPO_ROOT / "examples"))

from mc_dsl import Build
from south_a_rock_spire import CROWN_Y, WATER_Y, WORLD_ORIGIN_Y, build_south_a_rock_spire
from f2_2b_multicolor import (
    Y1_BOT,
    Y2_BOT,
    Y3_BOT,
    add_interior_details,
    add_microblock_details,
    build_2b_multicolor_shell,
)

# Real server world coordinates of South A site center
SITE_X = 104
SITE_Z = 136


def build_south_a_citadel_inworld(*, furnished: bool = True, microblocks: bool = True) -> Tuple[Build, Tuple[int, int, int]]:
    """Combine South A rock spire (no fake water ring) + Variant 2B citadel + optional microblocks."""
    spire = build_south_a_rock_spire(hollow=True, include_water_ring=False)
    tower = build_2b_multicolor_shell(include_stairs=True)
    if furnished:
        add_interior_details(tower)
    if microblocks:
        add_microblock_details(tower)

    y_offset = CROWN_Y + 1  # local y=33 -> world Y=88 (tower plinth y=0)
    for (tx, ty, tz), alias in tower.voxels.items():
        spire.voxels[(tx, ty + y_offset, tz)] = alias
    for (tx, ty, tz), te in tower.tile_entities.items():
        spire.tile_entities[(tx, ty + y_offset, tz)] = te

    # Compute normalized world paste origin:
    # Build.export_schematic() shifts (min_x, min_y, min_z) -> (0, 0, 0),
    # so world (SITE_X + lx, WORLD_ORIGIN_Y + ly, SITE_Z + lz) corresponds to:
    #   origin = (SITE_X + min_x, WORLD_ORIGIN_Y + min_y, SITE_Z + min_z)
    (min_x, min_y, min_z), _ = spire.bounds()
    origin = (SITE_X + min_x, WORLD_ORIGIN_Y + min_y, SITE_Z + min_z)

    def world_cam(wx: float, wy: float, wz: float) -> Tuple[float, float, float]:
        # Build.save_json() normalizes cameras by subtracting (min_x, min_y, min_z),
        # and daemon.py adds `origin` back! So passing build-local coords (wx - SITE_X, wy - WORLD_ORIGIN_Y, wz - SITE_Z)
        # maps to exact world coordinates (wx, wy, wz)!
        return (wx - SITE_X, wy - WORLD_ORIGIN_Y, wz - SITE_Z)

    tower_y0 = WORLD_ORIGIN_Y + y_offset  # World Y=88

    spire.name = "South A Rock Spire + Grand F2 2B (Patterned Arcane + Microblocks)"
    spire.cameras = {
        # 1. View directly from the real base terrace (NW hill) looking SE across the frozen lake!
        "from_base_terrace": {
            "pos": list(world_cam(46.0, 108.0, 76.0)),
            "target": list(world_cam(104.0, tower_y0 + 18.0, 136.0)),
            "fov": 58.0,
        },
        # 2. Hero lakefront view from SE looking NW (real base & snowy ridge behind the citadel!)
        "lake_hero_se": {
            "pos": list(world_cam(168.0, 88.0, 198.0)),
            "target": list(world_cam(104.0, tower_y0 + 14.0, 136.0)),
            "fov": 56.0,
        },
        # 3. Low dramatic view from SW frozen lake showing spire crags, skerries & rising tower
        "lake_low_sw": {
            "pos": list(world_cam(44.0, 74.0, 186.0)),
            "target": list(world_cam(104.0, tower_y0 + 10.0, 136.0)),
            "fov": 58.0,
        },
        # 4. Close-up of North portal arch, lancet mullion tracery & overhanging balcony cornice (microblocks!)
        "portal_micro_closeup": {
            "pos": list(world_cam(104.0 - 11.0, tower_y0 + Y1_BOT + 7.5, 136.0 - 29.0)),
            "target": list(world_cam(104.0 + 3.0, tower_y0 + Y1_BOT + 8.5, 136.0 - 15.0)),
            "fov": 56.0,
        },
        # 5. Floor 3 Infusion Arena close-up (2px octagonal altar dais step, pillar fluting, crown cornice + real valley!)
        "f3_arena_micro": {
            "pos": list(world_cam(104.0 - 6.5, tower_y0 + Y3_BOT + 2.6, 136.0 + 6.5)),
            "target": list(world_cam(104.0 + 2.0, tower_y0 + Y3_BOT + 3.2, 136.0 - 2.0)),
            "fov": 72.0,
        },
        # 6. Floor 1 Interior Hall (wainscoting, ceiling cornice & Essentia gallery)
        "f1_interior_micro": {
            "pos": list(world_cam(104.0 + 0.5, tower_y0 + Y1_BOT + 3.2, 136.0 + 12.5)),
            "target": list(world_cam(104.0 + 0.5, tower_y0 + Y1_BOT + 4.5, 136.0 - 8.0)),
            "fov": 76.0,
        },
    }
    return spire, origin


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, default=REPO_ROOT / "out" / "south_a_inworld")
    args = ap.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)

    combo, origin = build_south_a_citadel_inworld(furnished=True, microblocks=True)
    bundle = combo.export_two_stage(args.out_dir, prefix="south_a_f2_2b")
    meta = {
        "origin": list(origin),
        "voxels": len(combo.voxels),
        "tile_entities": len(combo.tile_entities),
        "bundle": bundle,
    }
    (args.out_dir / "paste_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
