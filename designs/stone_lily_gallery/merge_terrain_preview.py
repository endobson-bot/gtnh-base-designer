"""Merge the Two-Story Geological Gallery into the live GTNH NW valley terrain at (-48, 57, -64)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO_ROOT / "world_sync"))

from anvil_reader import WorldSave

# Placement origin of stone_lily_gallery.schematic (32W x 30H x 48L)
ORIGIN_X, ORIGIN_Y, ORIGIN_Z = -48, 57, -64
GAL_W, GAL_H, GAL_L = 32, 30, 48

# Terrain extraction box (shows NW snowy valley + rising base hill to the SE)
X1, Y1, Z1 = -68, 56, -80
X2, Y2, Z2 = 12, 104, 16


def main() -> None:
    world_dir = Path("/tmp/gtnh_world/World")
    gallery_json = REPO_ROOT / "out" / "stone_lily_gallery" / "stone_lily_gallery.json"
    out_json = REPO_ROOT / "out" / "stone_lily_gallery" / "stone_lily_gallery_terrain_merged.json"

    print(f"Extracting Overworld terrain ({X1},{Y1},{Z1})..({X2},{Y2},{Z2})...")
    ws = WorldSave(str(world_dir))
    region = ws.extract_region(X1, Y1, Z1, X2, Y2, Z2, name="nw_valley_merged")

    # Trim buried solid rock below Y=62 outside the gallery footprint for fast Three.js rendering
    trimmed = {}
    for pos, val in region.voxels.items():
        wx, wy, wz = pos
        in_gal = (
            ORIGIN_X <= wx < ORIGIN_X + GAL_W
            and ORIGIN_Y <= wy < ORIGIN_Y + GAL_H
            and ORIGIN_Z <= wz < ORIGIN_Z + GAL_L
        )
        # Clear gallery box and graded South entrance apron
        in_apron = (
            ORIGIN_X + 10 <= wx <= ORIGIN_X + 21
            and ORIGIN_Y + 10 < wy <= ORIGIN_Y + 20
            and ORIGIN_Z + GAL_L <= wz <= ORIGIN_Z + GAL_L + 5
        )
        if in_gal or in_apron:
            continue
        # Keep only surface shell (Y >= 62) outside gallery to keep voxel count snappy
        if wy < 62:
            continue
        trimmed[pos] = val
    region.voxels = trimmed

    # Convert terrain to designer JSON (coords are 0-based relative to X1, Y1, Z1)
    terrain_data = region.to_designer_dict()
    gal_data = json.loads(gallery_json.read_text())

    # Merge palettes (append gallery palette entries after terrain palette)
    palette = list(terrain_data["palette"])
    gal_offset = len(palette)
    palette.extend(gal_data["palette"])

    # Shift gallery blocks into terrain's 0-based local coordinate space
    dx = ORIGIN_X - X1
    dy = ORIGIN_Y - Y1
    dz = ORIGIN_Z - Z1

    merged_voxels = list(terrain_data["voxels"])
    for gx, gy, gz, pidx in gal_data["voxels"]:
        merged_voxels.append([gx + dx, gy + dy, gz + dz, pidx + gal_offset])

    # Add cameras in local 0-based coords (world_coord - (X1, Y1, Z1))
    def loc(wx: float, wy: float, wz: float) -> list[float]:
        return [round(wx - X1, 2), round(wy - Y1, 2), round(wz - Z1, 2)]

    cameras = {
        "from_base_hill": {
            "pos": loc(8.0, 94.0, 12.0),
            "target": loc(-32.0, 72.0, -40.0),
            "fov": 52,
        },
        "nw_aerial": {
            "pos": loc(-66.0, 96.0, -76.0),
            "target": loc(-24.0, 70.0, -28.0),
            "fov": 54,
        },
        "south_entrance": {
            "pos": loc(-32.0, 73.0, 2.0),
            "target": loc(-32.0, 74.0, -20.0),
            "fov": 62,
        },
        "east_side": {
            "pos": loc(8.0, 84.0, -40.0),
            "target": loc(-32.0, 72.0, -40.0),
            "fov": 55,
        },
    }

    terrain_data["name"] = "Stone Lily Gallery @ (-48, 57, -64) in NW Valley"
    terrain_data["palette"] = palette
    terrain_data["voxels"] = merged_voxels
    terrain_data["cameras"] = cameras

    out_json.write_text(json.dumps(terrain_data))
    print(f"Wrote terrain-merged JSON: {out_json} ({len(merged_voxels)} voxels)")


if __name__ == "__main__":
    main()
