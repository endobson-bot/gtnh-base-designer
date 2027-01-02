"""Combine Stage 1 Gallery + Stage 2 Manicured Garden & Thin Microblock Ivy into a single
studio bundle (JSON + .schematic) for headless GTNH 2.9.2 + Complementary Unbound beauty shots.
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO_ROOT / "dsl"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_gallery import build_gallery
from build_garden_stage2 import (
    GAL_X0, GAL_Y0, GAL_Z0,
    G_X0, G_Y0, G_Z0,
    build_garden,
)
from mc_dsl import Build


def main() -> None:
    out_dir = REPO_ROOT / "out" / "stone_lily_gallery"
    out_dir.mkdir(parents=True, exist_ok=True)

    gal = build_gallery()
    gar = build_garden()

    # Combined studio space: origin at (G_X0, GAL_Y0, G_Z0) = (-60, 57, -74)
    # Gallery sits at (+12, +0, +10), Garden sits at (+0, +7, +0)
    studio = Build("Stone Lily Gallery + Manicured Garden (GTNH Beauty Studio)")
    gdx, gdy, gdz = GAL_X0 - G_X0, 0, GAL_Z0 - G_Z0   # (12, 0, 10)
    rdx, rdy, rdz = 0, G_Y0 - GAL_Y0, 0                # (0, 7, 0)

    for (x, y, z), spec in gal.voxels.items():
        studio.voxels[(x + gdx, y + gdy, z + gdz)] = spec
    for (x, y, z), spec in gar.voxels.items():
        studio.voxels[(x + rdx, y + rdy, z + rdz)] = spec
    # Copy Forge Microblock 2px thin leaf ivy covers from Stage 2 Garden!
    for (x, y, z), entry in gar.tile_entities.items():
        studio.tile_entities[(x + rdx, y + rdy, z + rdz)] = entry

    # Beauty-shot cameras (in 0-based studio coordinates; Ground Floor surface is at Y=10)
    # Center of gallery is X=12+15.5=27.5, Z=10+24=34; South Portal at Z=57; Fountain at Z=66
    studio.add_camera("exterior_hero", pos=(58.0, 26.0, 82.0), target=(27.5, 16.0, 38.0), fov=52)
    studio.add_camera("garden_plaza", pos=(27.5, 13.8, 76.0), target=(27.5, 16.5, 52.0), fov=66)
    studio.add_camera("east_promenade", pos=(47.5, 13.6, 62.0), target=(42.0, 16.5, 22.0), fov=64)
    studio.add_camera("interior_gallery", pos=(27.5, 14.2, 53.0), target=(27.5, 16.5, 16.0), fov=74)
    studio.add_camera("interior_bay", pos=(26.0, 13.6, 35.0), target=(17.5, 13.4, 30.0), fov=66)

    studio_json = out_dir / "stone_lily_studio.json"
    studio_schem = out_dir / "stone_lily_studio.schematic"
    studio.save_json(studio_json)
    studio.export_schematic(studio_schem)
    print(f"Studio bundle ready: {len(studio.voxels)} blocks + {len(studio.tile_entities)} microblock ivy cells")
    print(f"  JSON:      {studio_json}")
    print(f"  Schematic: {studio_schem}")


if __name__ == "__main__":
    main()
